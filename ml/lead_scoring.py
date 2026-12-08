"""Lead scoring (step 2.5): chance that a lead that reached MQL becomes a won contract within 120 days.

    python -m ml.lead_scoring            # trains, evaluates and writes ml.lead_scores and ml.model_runs

The input is marts.ml_lead_features, where every feature is known at the moment of MQL. The split is by time (old
leads to train, recent ones to test), the model is chosen by cross-validation inside the training period, and the
test period is only used to report.
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from loader import db

SEED = 42
TEST_SHARE = 0.30
CATEGORICAL = ["lead_source", "company_type", "stores", "region", "contact"]
NUMERIC = ["log_hours_to_mql", "activities", "calls", "emails", "whatsapps", "meetings", "answered", "has_answer"]
FEATURES = CATEGORICAL + NUMERIC
BANDS = [("A", 0.80), ("B", 0.50), ("C", 0.0)]     # A: top 20% of the scored leads; B: next 30%; C: the rest

QUERY = """
select f.*,
    l.disqualified_at is null and coalesce(d.stage, 'opportunity') not in ('won', 'lost') as is_open
from marts.ml_lead_features f
join staging.stg_crm__leads l using (lead_id)
left join (select distinct on (lead_id) lead_id, stage from staging.stg_crm__deals order by lead_id, deal_id) d
    using (lead_id)
order by f.scored_at, f.lead_id
"""

DDL = """
create table if not exists ml.model_runs (
    run_id bigint generated always as identity primary key,
    task text not null, model_name text not null, trained_at timestamptz not null default now(),
    train_rows integer, test_rows integer, test_start date,
    auc double precision, pr_auc double precision, brier double precision, log_loss double precision,
    base_rate double precision, chosen boolean not null, details jsonb);
create table if not exists ml.lead_scores (
    lead_id bigint primary key, scored_at timestamptz not null, probability double precision not null,
    band text not null, is_open boolean not null, run_id bigint not null references ml.model_runs);
"""


def connect():
    """A connection that never prints the driver message, which can carry the credentials."""
    try:
        return db.connect()
    except Exception as error:
        raise SystemExit(f"database connection failed: {type(error).__name__}") from None


def load(conn) -> pd.DataFrame:
    with conn.cursor() as cur:
        cur.execute(QUERY)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Model columns, all derived from the features of ml_lead_features."""
    out = df.copy()
    response = pd.to_numeric(out["first_response_hours"])
    out["contact"] = np.where(response.isna(), "none", np.where(response <= 24, "within_24h", "after_24h"))
    out["stores"] = pd.to_numeric(out["store_count"]).map({1: "1", 2: "2-3", 3: "2-3"}).fillna("4+")
    out["log_hours_to_mql"] = np.log1p(pd.to_numeric(out["hours_to_mql"]).astype(float))
    for col in ["activities", "calls", "emails", "whatsapps", "meetings", "answered"]:
        out[col] = pd.to_numeric(out[col]).astype(float)
    out["has_answer"] = (out["answered"] > 0).astype(float)
    return out


def temporal_split(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Labelled leads, oldest first: the most recent share is the test set. Same day never falls on both sides."""
    labelled = data[data["has_full_window"]].sort_values(["scored_at", "lead_id"])
    day = pd.to_datetime(labelled["scored_at"], utc=True).dt.floor("D")
    cut = day.iloc[int(len(labelled) * (1 - TEST_SHARE))]
    return labelled[day < cut], labelled[day >= cut]


class BaseRate:
    """Baseline: every lead gets the win rate of the training period."""

    def fit(self, x, y):
        self.rate = float(np.mean(y))
        return self

    def predict_proba(self, x):
        p = np.full(len(x), self.rate)
        return np.column_stack([1 - p, p])


class OriginRate(BaseRate):
    """Baseline: the win rate of the lead's origin in the training period."""

    def fit(self, x, y):
        super().fit(x, y)
        self.by_origin = pd.Series(np.asarray(y, dtype=float), index=x.index).groupby(x["lead_source"]).mean()
        return self

    def predict_proba(self, x):
        p = x["lead_source"].map(self.by_origin).fillna(self.rate).to_numpy(dtype=float)
        return np.column_stack([1 - p, p])


class Platt:
    """A model with its probabilities recalibrated (Platt) on folds of its own training data. Uses 5 folds, or as many
    as the rarer class allows on a small sample."""

    def __init__(self, make):
        self.make = make

    def fit(self, x, y):
        folds = min(5, int(np.bincount(np.asarray(y, dtype=int), minlength=2).min()))
        self.model = CalibratedClassifierCV(self.make(), method="sigmoid", cv=folds) if folds >= 2 else self.make()
        self.model.fit(x, y)
        return self

    def predict_proba(self, x):
        return self.model.predict_proba(x)


def _encoder() -> ColumnTransformer:
    return ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
                              ("num", StandardScaler(), NUMERIC)], sparse_threshold=0)


def candidates() -> dict[str, callable]:
    boosting = lambda: Pipeline([("x", _encoder()), ("m", HistGradientBoostingClassifier(  # noqa: E731
        max_depth=2, learning_rate=0.03, max_iter=150, min_samples_leaf=100, early_stopping=False, random_state=SEED))])
    return {
        "baseline_base_rate": BaseRate,
        "baseline_origin": OriginRate,
        "logistic": lambda: Pipeline([("x", _encoder()), ("m", LogisticRegression(C=0.3, max_iter=2000))]),
        "gradient_boosting": boosting,
        "gradient_boosting_platt": lambda: Platt(boosting),
    }


def scores_of(model, data: pd.DataFrame) -> np.ndarray:
    return model.predict_proba(data[FEATURES])[:, 1]


def metrics(y, p) -> dict[str, float]:
    y = np.asarray(y, dtype=int)
    top = np.argsort(-p, kind="stable")[: max(1, len(p) // 5)]
    return {
        "auc": float(roc_auc_score(y, p)),
        "pr_auc": float(average_precision_score(y, p)),
        "brier": float(brier_score_loss(y, p)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "base_rate": float(y.mean()),
        "lift_top20": float(y[top].mean() / y.mean()),
    }


def calibration_table(y, p, bins: int = 5) -> pd.DataFrame:
    """Predicted against observed win rate in groups of equal size."""
    t = pd.DataFrame({"y": np.asarray(y, dtype=float), "p": p})
    t["group"] = pd.qcut(t["p"].rank(method="first"), bins, labels=False) + 1
    return t.groupby("group").agg(leads=("y", "size"), predicted=("p", "mean"), observed=("y", "mean")).reset_index()


def cross_validate(train: pd.DataFrame, folds: int = 4) -> pd.DataFrame:
    """Walk forward inside the training period: fit on the past, score the next block."""
    rows = []
    for name, make in candidates().items():
        y_all, p_all = [], []
        for past, future in TimeSeriesSplit(n_splits=folds).split(train):
            a, b = train.iloc[past], train.iloc[future]
            model = make().fit(a[FEATURES], a["won_within_120d"].astype(int))
            y_all.append(b["won_within_120d"].astype(int).to_numpy())
            p_all.append(scores_of(model, b))
        rows.append({"model": name, **metrics(np.concatenate(y_all), np.concatenate(p_all))})
    return pd.DataFrame(rows).set_index("model")


def auc_interval(y, p, rounds: int = 500) -> tuple[float, float]:
    """95% bootstrap interval of the AUC."""
    rng, y = np.random.default_rng(SEED), np.asarray(y, dtype=int)
    values = []
    for _ in range(rounds):
        i = rng.integers(0, len(y), len(y))
        if 0 < y[i].sum() < len(i):
            values.append(roc_auc_score(y[i], p[i]))
    return float(np.quantile(values, 0.025)), float(np.quantile(values, 0.975))


def evaluate(data: pd.DataFrame) -> dict:
    """Cross-validation on the training period, then every candidate once on the test period."""
    train, test = temporal_split(data)
    cv = cross_validate(train)
    chosen = cv.loc[[m for m in cv.index if not m.startswith("baseline")], "log_loss"].idxmin()
    fitted = {name: make().fit(train[FEATURES], train["won_within_120d"].astype(int))
              for name, make in candidates().items()}
    y = test["won_within_120d"].astype(int)
    results = pd.DataFrame({name: metrics(y, scores_of(m, test)) for name, m in fitted.items()}).T
    return {"train": train, "test": test, "cv": cv, "test_results": results, "chosen": chosen, "fitted": fitted}


def odds_ratios(model) -> pd.DataFrame:
    """How much each variable multiplies the odds in the logistic regression (one standard deviation for numbers)."""
    names = [n.split("__", 1)[1] for n in model.named_steps["x"].get_feature_names_out()]
    return (pd.DataFrame({"variable": names, "odds_ratio": np.exp(model.named_steps["m"].coef_[0])})
            .sort_values("odds_ratio", ascending=False).reset_index(drop=True))


def score_all(data: pd.DataFrame, chosen: str) -> pd.DataFrame:
    """Final model fitted on every labelled lead, applied to every lead that reached MQL."""
    labelled = data[data["has_full_window"]]
    model = candidates()[chosen]().fit(labelled[FEATURES], labelled["won_within_120d"].astype(int))
    p = scores_of(model, data)
    rank = pd.Series(p).rank(pct=True, method="first").to_numpy()
    band = np.select([rank > cut for _, cut in BANDS], [name for name, _ in BANDS], default="C")
    return pd.DataFrame({"lead_id": data["lead_id"].to_numpy(), "scored_at": data["scored_at"].to_numpy(),
                         "probability": p, "band": band, "is_open": data["is_open"].to_numpy()})


def save(conn, result: dict, scores: pd.DataFrame) -> int:
    """One row in ml.model_runs per candidate and the scores of the chosen one. Returns its run_id."""
    test = result["test"]
    with conn.cursor() as cur:
        cur.execute(DDL)
        chosen_run = None
        for name, row in result["test_results"].iterrows():
            details = {"cv_log_loss": result["cv"].loc[name, "log_loss"], "cv_auc": result["cv"].loc[name, "auc"],
                       "lift_top20": row["lift_top20"], "features": FEATURES, "seed": SEED}
            cur.execute(
                "insert into ml.model_runs (task, model_name, train_rows, test_rows, test_start, auc, pr_auc, brier,"
                " log_loss, base_rate, chosen, details) values ('lead_scoring', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,"
                " %s) returning run_id",
                (name, len(result["train"]), len(test), pd.Timestamp(test["scored_at"].iloc[0]).date(), row["auc"],
                 row["pr_auc"], row["brier"], row["log_loss"], row["base_rate"], name == result["chosen"],
                 json.dumps(details)))
            run_id = cur.fetchone()[0]
            if name == result["chosen"]:
                chosen_run = run_id
        cur.execute("truncate ml.lead_scores")
        with cur.copy("copy ml.lead_scores (lead_id, scored_at, probability, band, is_open, run_id) from stdin") as cp:
            for r in scores.itertuples(index=False):
                cp.write_row((int(r.lead_id), r.scored_at, float(r.probability), r.band, bool(r.is_open), chosen_run))
    conn.commit()
    return chosen_run


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = connect()
    data = prepare(load(conn))
    result = evaluate(data)
    scores = score_all(data, result["chosen"])
    run_id = save(conn, result, scores)
    conn.close()
    print(f"leads: {len(data)}; treino: {len(result['train'])}; teste: {len(result['test'])}")
    print("\nValidação dentro do treino:\n", result["cv"].round(4).to_string())
    print("\nTeste (leads mais recentes):\n", result["test_results"].round(4).to_string())
    print(f"\nescolhido: {result['chosen']} (run_id {run_id}); abertos por faixa:",
          scores[scores["is_open"]]["band"].value_counts().sort_index().to_dict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
