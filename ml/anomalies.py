"""Alerts on the daily B2C revenue (step 2.7): days that left the range expected the day before.

    python -m ml.anomalies           # compares the methods and writes ml.b2c_expected, ml.anomalies and ml.model_runs

Every day is forecast one day ahead with only what was known then: the calendar and the revenue of earlier days. The
model is trained again every 7 days on a growing window. The band is 95%, measured on the errors made before that day,
and the severity is the size of the deviation. The method is chosen by forecast error, never by what it flags.
"""

from __future__ import annotations

import json
import sys

import holidays
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from ml.lead_scoring import DDL as RUNS_DDL
from ml.lead_scoring import connect

WARMUP_DAYS = 56                 # 8 weeks of history before the first day that can be judged
RETRAIN_DAYS = 7
BAND_Z = 1.96                    # 95% band
SEVERITY = [("high", 4.0), ("medium", 3.0), ("low", BAND_Z)]     # fixed before the first run
MIN_PAST_ERRORS = 28             # until there are this many, the band comes from the errors inside the training window
GIFT_DATES = ("christmas", "womens_day", "consumer_day", "mothers_day", "valentines_day_br", "fathers_day")
RUN_UP_DAYS = {"gift_date": 7, "black_friday": 3, "cyber_monday": 0}    # the days before a date that it moves

DDL = """
create table if not exists ml.b2c_expected (
    date_day date primary key, run_id bigint not null references ml.model_runs,
    expected double precision not null, lower_band double precision not null, upper_band double precision not null,
    actual double precision not null, z double precision not null);
create table if not exists ml.anomalies (
    date_day date primary key, run_id bigint not null references ml.model_runs,
    direction text not null, severity text not null,
    expected double precision not null, lower_band double precision not null, upper_band double precision not null,
    actual double precision not null, deviation double precision not null, z double precision not null,
    episode integer not null, calendar_event text, first_time_event boolean not null);
"""


def load(conn) -> pd.DataFrame:
    with conn.cursor() as cur:
        cur.execute("select date_day, revenue, seasonal_event from marts.ml_b2c_daily order by date_day")
        out = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    out["date_day"] = pd.to_datetime(out["date_day"])
    out["revenue"] = out["revenue"].astype(float)
    return out


# --------------------------------------------------------------------------- calendar

def calendar(daily: pd.DataFrame) -> tuple[pd.DataFrame, list[str | None], list[str | None]]:
    """Features of each day, the date it is close to (for the alert) and the family of that date."""
    days = daily["date_day"]
    events = daily.dropna(subset=["seasonal_event"])[["seasonal_event", "date_day"]].values.tolist()
    national = holidays.Brazil(years=sorted(set(days.dt.year)), language="pt_BR")

    names: list[str | None] = []
    families: list[str | None] = []
    for day in days:
        near = [(name, "gift_date" if name in GIFT_DATES else name) for name, when in events
                if 0 <= (when - day).days <= RUN_UP_DAYS.get("gift_date" if name in GIFT_DATES else name, -1)]
        if near:
            names.append(near[0][0])
            families.append(near[0][1])
        else:
            holiday = day.date() in national
            names.append("holiday" if holiday else None)
            families.append("holiday" if holiday else None)

    features = pd.DataFrame({f"weekday_{k}": (days.dt.day_of_week == k).astype(float) for k in range(7)})
    for family in ("gift_date", "black_friday", "holiday"):
        features[family] = [float(f == family) for f in families]
    features["early_month"] = days.dt.day.between(5, 10).astype(float)       # around payday
    return features, names, families


# --------------------------------------------------------------------------- one day ahead

def _log_revenue(daily: pd.DataFrame) -> np.ndarray:
    return np.log(np.maximum(daily["revenue"].to_numpy(), 1.0))


def baseline_same_weekday(daily: pd.DataFrame) -> tuple[np.ndarray, None]:
    """Baseline: the same day of last week."""
    y = _log_revenue(daily)
    return y[WARMUP_DAYS - 7:len(y) - 7], None


def baseline_median_28(daily: pd.DataFrame) -> tuple[np.ndarray, None]:
    """Baseline: the median of the last 28 days."""
    y = _log_revenue(daily)
    return np.array([np.median(y[t - 28:t]) for t in range(WARMUP_DAYS, len(y))]), None


def calendar_model(daily: pd.DataFrame, window: int, correct: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Recent level (median of the last `window` days with the calendar effect removed) plus the calendar effect.

    With `correct`, part of yesterday's error is added: demand that ran high or low yesterday tends to stay so.
    Returns the forecast of each day after the warm-up and the error spread inside the training window of its model.
    """
    y = _log_revenue(daily)
    X = calendar(daily)[0].to_numpy()
    forecasts, inside = [], []
    for start in range(WARMUP_DAYS, len(y), RETRAIN_DAYS):
        coef = np.zeros(X.shape[1])
        for _ in range(3):                                    # level and calendar effect are estimated in turns
            adjusted = y - X @ coef
            level = np.array([np.median(adjusted[max(0, i - window):i]) if i else adjusted[0] for i in range(start)])
            model = Ridge(alpha=1.0).fit(X[7:start], y[7:start] - level[7:])
            coef = model.coef_
        adjusted = y - X @ coef
        level = np.array([np.median(adjusted[max(0, i - window):i]) if i else adjusted[0] for i in range(len(y))])
        fitted = level + model.predict(X)           # fitted[i] reads revenue only before day i
        error = y - fitted
        before, after = error[7:start - 1], error[8:start]
        carry = float(before @ after / (before @ before)) if correct else 0.0
        spread = robust_spread(after - carry * before)
        for t in range(start, min(start + RETRAIN_DAYS, len(y))):
            forecasts.append(fitted[t] + carry * error[t - 1])
            inside.append(spread)
    return np.array(forecasts), np.array(inside)


METHODS = {
    "baseline_same_weekday": baseline_same_weekday,
    "baseline_median_28": baseline_median_28,
    "calendar_level_7": lambda daily: calendar_model(daily, 7),
    "calendar_level_14": lambda daily: calendar_model(daily, 14),
    "calendar_level_7_carry": lambda daily: calendar_model(daily, 7, correct=True),
    "calendar_level_14_carry": lambda daily: calendar_model(daily, 14, correct=True),
}


def compare(daily: pd.DataFrame) -> tuple[pd.DataFrame, str, dict]:
    """Forecast error of each method on the days after the warm-up."""
    actual = daily["revenue"].to_numpy()[WARMUP_DAYS:]
    outputs = {name: method(daily) for name, method in METHODS.items()}
    rows = {}
    for name, (forecast, _) in outputs.items():
        error = np.exp(forecast) - actual
        rows[name] = {"wape": float(np.abs(error).sum() / actual.sum()), "bias": float(error.sum() / actual.sum())}
    table = pd.DataFrame(rows).T
    chosen = table.loc[[m for m in METHODS if not m.startswith("baseline")], "wape"].idxmin()
    return table, chosen, outputs


# --------------------------------------------------------------------------- band and alerts

def robust_spread(errors: np.ndarray) -> float:
    """Standard deviation estimated from the median error, so that past outliers do not widen the band."""
    return float(1.4826 * np.median(np.abs(errors)))


def expected(daily: pd.DataFrame, forecast: np.ndarray, inside: np.ndarray) -> pd.DataFrame:
    """Expected value and 95% band of each day; the width uses only errors made before the day."""
    y = _log_revenue(daily)[WARMUP_DAYS:]
    errors = y - forecast
    spread = np.array([robust_spread(errors[:i]) if i >= MIN_PAST_ERRORS else inside[i] for i in range(len(errors))])
    out = daily.iloc[WARMUP_DAYS:][["date_day"]].reset_index(drop=True)
    out["expected"] = np.exp(forecast)
    out["lower_band"] = np.exp(forecast - BAND_Z * spread)
    out["upper_band"] = np.exp(forecast + BAND_Z * spread)
    out["actual"] = daily["revenue"].to_numpy()[WARMUP_DAYS:]
    out["z"] = errors / spread
    return out


def severity(z: float) -> str | None:
    return next((name for name, limit in SEVERITY if abs(z) > limit), None)


def _first_occurrence(families: list, day: int) -> bool:
    """True when the run-up this day belongs to is the first of its family: the model had nothing to learn it from."""
    start = day
    while start and families[start - 1] == families[day]:
        start -= 1
    return families[day] not in families[:start]


def anomalies(daily: pd.DataFrame, band: pd.DataFrame) -> pd.DataFrame:
    """Days outside the band. Consecutive days in the same direction share an episode."""
    _, names, families = calendar(daily)
    rows, episode, previous = [], 0, (None, None)
    for i, row in enumerate(band.itertuples()):
        level = severity(row.z)
        if level is None:
            continue
        day = i + WARMUP_DAYS
        direction = "above" if row.z > 0 else "below"
        if previous != (day - 1, direction):
            episode += 1
        previous = (day, direction)
        family = families[day]
        new = family is not None and _first_occurrence(families, day)
        rows.append({"date_day": row.date_day, "direction": direction, "severity": level, "expected": row.expected,
                     "lower_band": row.lower_band, "upper_band": row.upper_band, "actual": row.actual,
                     "deviation": row.actual / row.expected - 1, "z": row.z, "episode": episode,
                     "calendar_event": names[day], "first_time_event": bool(new)})
    return pd.DataFrame(rows, columns=["date_day", "direction", "severity", "expected", "lower_band", "upper_band",
                                       "actual", "deviation", "z", "episode", "calendar_event", "first_time_event"])


def detect(daily: pd.DataFrame) -> dict:
    scores, chosen, outputs = compare(daily)
    band = expected(daily, *outputs[chosen])
    alerts = anomalies(daily, band)
    inside = float(((band["actual"] >= band["lower_band"]) & (band["actual"] <= band["upper_band"])).mean())
    return {"scores": scores, "chosen": chosen, "band": band, "alerts": alerts, "coverage": inside}


# --------------------------------------------------------------------------- output

def save(conn, found: dict) -> int:
    band, alerts = found["band"], found["alerts"]
    with conn.cursor() as cur:
        cur.execute(RUNS_DDL)
        cur.execute(DDL)
        details = {"methods": found["scores"].round(4).to_dict(), "coverage_95": round(found["coverage"], 3),
                   "alerts": alerts["severity"].value_counts().to_dict(), "warmup_days": WARMUP_DAYS,
                   "retrain_days": RETRAIN_DAYS, "severity_z": dict(SEVERITY)}
        cur.execute("insert into ml.model_runs (task, model_name, test_rows, test_start, chosen, details) values "
                    "('anomaly_detection', %s, %s, %s, true, %s) returning run_id",
                    (found["chosen"], len(band), band["date_day"].min().date(), json.dumps(details)))
        run_id = cur.fetchone()[0]
        cur.execute("truncate ml.b2c_expected, ml.anomalies")
        cur.executemany(
            "insert into ml.b2c_expected values (%s, %s, %s, %s, %s, %s, %s)",
            [(r.date_day.date(), run_id, float(r.expected), float(r.lower_band), float(r.upper_band), float(r.actual),
              float(r.z)) for r in band.itertuples()])
        cur.executemany(
            "insert into ml.anomalies values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            [(r.date_day.date(), run_id, r.direction, r.severity, float(r.expected), float(r.lower_band),
              float(r.upper_band), float(r.actual), float(r.deviation), float(r.z), int(r.episode),
              r.calendar_event if isinstance(r.calendar_event, str) else None, bool(r.first_time_event))
             for r in alerts.itertuples()])
    conn.commit()
    return run_id


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = connect()
    found = detect(load(conn))
    run_id = save(conn, found)
    conn.close()
    print("Erro de 1 dia à frente:\n", found["scores"].round(4).to_string())
    print(f"método: {found['chosen']}; dias julgados: {len(found['band'])}; dentro da faixa: {found['coverage']:.1%}")
    alerts = found["alerts"]
    print(f"alertas: {len(alerts)} dias em {alerts['episode'].nunique()} episódios",
          alerts["severity"].value_counts().to_dict())
    columns = ["date_day", "direction", "severity", "deviation", "z", "episode", "calendar_event", "first_time_event"]
    print(alerts[columns].round({"deviation": 2, "z": 1}).to_string(index=False))
    print(f"run_id {run_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
