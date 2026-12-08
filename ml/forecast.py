"""Forecast of the Monthly Revenue for the next 3 months (step 2.6).

    python -m ml.forecast            # backtests, simulates and writes ml.forecast_monthly and ml.model_runs

B2C: daily models compared with two baselines in a rolling-origin backtest. B2B: built bottom-up from the contracts
still to be billed, the open deals and the new business that does not exist yet. 10,000 scenarios give the band
(p10, p50, p90) and the chance of hitting the target of the quarter.

The data holds a single year, so the yearly season cannot be backtested. For the months ahead, the B2C level is the
same month of last year; the daily models are only trusted for the shape they could be tested on.
"""

from __future__ import annotations

import json
import logging
import sys
import warnings

import holidays
import numpy as np
import pandas as pd

from ml.lead_scoring import DDL as RUNS_DDL
from ml.lead_scoring import connect

SEED = 42
SCENARIOS = 10_000
HORIZON = 3
TARGET_GROWTH = 0.10             # quarter target: same months of last year + 10% (premise, open to change)
MIN_B2C_SIGMA = 0.15             # floor of the B2C uncertainty ahead: one year of season is a single observation
OPEN_STAGES = ("opportunity", "proposal", "negotiation")
BACKTEST_MONTHS = 6              # origins: the last 6 months that still have 3 months of actuals
GIFT_DATES = ("christmas", "womens_day", "consumer_day", "mothers_day", "valentines_day_br", "fathers_day")
FUTURE_EVENTS = [("christmas", "2026-12-25")]

DDL = """
create table if not exists ml.forecast_monthly (
    run_id bigint not null references ml.model_runs, month date not null, component text not null,
    p10 double precision not null, p50 double precision not null, p90 double precision not null,
    target double precision, probability_of_target double precision,
    primary key (month, component));
"""


# --------------------------------------------------------------------------- data

def load(conn) -> dict[str, pd.DataFrame]:
    queries = {
        "daily": "select date_day, revenue, seasonal_event from marts.ml_b2c_daily order by date_day",
        "contracts": """select c.contract_id, c.signed_on, c.start_month, c.term_months, c.canceled_on,
                c.deal_created_at::date as deal_created_on, f.monthly_amount
            from intermediate.int_deals_contracts c
            join (select contract_id, sum(monthly_amount) as monthly_amount
                  from staging.stg_billing__contract_items group by 1) f using (contract_id)
            order by c.contract_id""",
        "invoices": "select contract_id, competence_month as month, amount from staging.stg_billing__invoices",
        "periods": """select deal_id, lead_id, stage, valid_from::date as valid_from, valid_to::date as valid_to,
                monthly_amount, term_months from intermediate.int_deal_stage_periods order by deal_id, stage_order""",
        "scores": "select lead_id, probability from ml.lead_scores",
    }
    out = {}
    with conn.cursor() as cur:
        for name, sql in queries.items():
            cur.execute(sql)
            out[name] = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    for name, columns in {"daily": ["date_day"], "contracts": ["signed_on", "start_month", "canceled_on", "deal_created_on"],
                          "invoices": ["month"], "periods": ["valid_from", "valid_to"]}.items():
        for col in columns:
            out[name][col] = pd.to_datetime(out[name][col])
    out["daily"]["revenue"] = out["daily"]["revenue"].astype(float)
    for name, col in [("contracts", "monthly_amount"), ("invoices", "amount"), ("periods", "monthly_amount")]:
        out[name][col] = out[name][col].astype(float)
    return out


def monthly_actuals(data: dict) -> pd.DataFrame:
    b2c = data["daily"].groupby(data["daily"]["date_day"].dt.to_period("M").dt.to_timestamp())["revenue"].sum()
    b2b = data["invoices"].groupby("month")["amount"].sum()
    out = pd.DataFrame({"b2c": b2c, "b2b": b2b.reindex(b2c.index).fillna(0)})
    out["total"] = out["b2c"] + out["b2b"]
    return out


def months_from(origin: pd.Timestamp, horizon: int = HORIZON) -> list[pd.Timestamp]:
    return [origin + pd.DateOffset(months=h) for h in range(horizon)]


# --------------------------------------------------------------------------- B2C

def _by_month(days: pd.DatetimeIndex, values, months) -> np.ndarray:
    s = pd.Series(np.maximum(values, 0), index=days)
    return np.array([s[(s.index >= m) & (s.index < m + pd.DateOffset(months=1))].sum() for m in months])


def _future_days(history: pd.DataFrame, months) -> pd.DatetimeIndex:
    return pd.date_range(history["date_day"].max() + pd.Timedelta(days=1), months[-1] + pd.offsets.MonthEnd(0))


def naive_28_days(history: pd.DataFrame, months) -> np.ndarray:
    """Baseline: the daily mean of the last 28 days."""
    days = _future_days(history, months)
    return _by_month(days, np.full(len(days), history["revenue"].tail(28).mean()), months)


def naive_week(history: pd.DataFrame, months) -> np.ndarray:
    """Baseline: the last week repeated."""
    days = _future_days(history, months)
    return _by_month(days, np.resize(history["revenue"].tail(7).to_numpy(), len(days)), months)


def ets(history: pd.DataFrame, months) -> np.ndarray:
    """Exponential smoothing with a damped trend and a weekly season."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    days = _future_days(history, months)
    series = history.set_index("date_day")["revenue"].asfreq("D")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = ExponentialSmoothing(series, trend="add", damped_trend=True, seasonal="add", seasonal_periods=7).fit()
        values = fit.forecast(len(days))
    return _by_month(days, values.to_numpy(), months)


def event_calendar(history: pd.DataFrame, last_day: pd.Timestamp) -> pd.DataFrame:
    """Gift dates and Black Friday with their run-up, and the national holidays: all known in advance."""
    events = history.dropna(subset=["seasonal_event"])[["seasonal_event", "date_day"]].values.tolist()
    events += [[name, pd.Timestamp(day)] for name, day in FUTURE_EVENTS]
    rows = [{"holiday": "gift_date", "ds": d, "lower_window": -7, "upper_window": 0} for n, d in events if n in GIFT_DATES]
    rows += [{"holiday": "black_friday", "ds": d, "lower_window": -3, "upper_window": 0}
             for n, d in events if n == "black_friday"]
    national = holidays.Brazil(years=range(history["date_day"].min().year, last_day.year + 1))
    rows += [{"holiday": "holiday", "ds": pd.Timestamp(d), "lower_window": 0, "upper_window": 0} for d in national]
    return pd.DataFrame(rows)


def prophet(history: pd.DataFrame, months, calendar: pd.DataFrame | None = None) -> np.ndarray:
    from prophet import Prophet
    logging.getLogger("cmdstanpy").disabled = True
    days = _future_days(history, months)
    if calendar is None:
        calendar = event_calendar(history, days[-1])
    model = Prophet(yearly_seasonality=False, daily_seasonality=False, weekly_seasonality=True, holidays=calendar,
                    seasonality_mode="multiplicative", uncertainty_samples=0)
    model.fit(history.rename(columns={"date_day": "ds", "revenue": "y"})[["ds", "y"]])
    return _by_month(days, model.predict(pd.DataFrame({"ds": days}))["yhat"].to_numpy(), months)


B2C_MODELS = {"baseline_28_days": naive_28_days, "baseline_week": naive_week, "ets": ets, "prophet": prophet}


# --------------------------------------------------------------------------- B2B

def cancel_rate(data: dict, origin: pd.Timestamp) -> float:
    """Monthly chance of an early cancellation, from what happened before the origin."""
    canceled = data["contracts"]["canceled_on"]
    events = ((canceled >= data["invoices"]["month"].min()) & (canceled < origin)).sum()
    return float(events / (data["invoices"]["month"] < origin).sum())


def portfolio_matrix(data: dict, origin: pd.Timestamp) -> np.ndarray:
    """Fee of every contract known at the origin (rows) in each month ahead (columns), if it is not canceled."""
    c = data["contracts"]
    alive = c[(c["signed_on"] < origin) & ~(c["canceled_on"] < origin)]
    end = np.array([s + pd.DateOffset(months=int(t)) for s, t in zip(alive["start_month"], alive["term_months"])],
                   dtype="datetime64[ns]")
    billed = [(alive["start_month"].to_numpy() <= np.datetime64(m)) & (end > np.datetime64(m)) for m in months_from(origin)]
    return np.column_stack(billed) * alive["monthly_amount"].to_numpy()[:, None]


def open_deals(data: dict, origin: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Deals open the day before the origin, and the ones already closed (the history to learn from)."""
    p = data["periods"][data["periods"]["valid_from"] < origin]
    opened = p.groupby("deal_id")["valid_from"].min()
    ended = p[p["stage"].isin(["won", "lost"])].set_index("deal_id")
    closed = pd.DataFrame({"won": ended["stage"] == "won", "days": (ended["valid_from"] - opened.loc[ended.index]).dt.days})
    current = p[p["stage"].isin(OPEN_STAGES) & ~p["deal_id"].isin(ended.index)].groupby("deal_id").tail(1)
    current = current.assign(age=(origin - opened.loc[current["deal_id"]]).dt.days.to_numpy())
    passed = p[p["stage"].isin(OPEN_STAGES) & p["deal_id"].isin(ended.index)]
    win_rate = closed["won"].reindex(passed["deal_id"]).groupby(passed["stage"].to_numpy()).mean()
    current["win_chance"] = current["stage"].map(win_rate).fillna(closed["won"].mean())
    return current.reset_index(drop=True), closed


def with_scores(deals: pd.DataFrame, scores: pd.DataFrame) -> pd.DataFrame:
    """The lead score moves each deal around the win rate of its stage, keeping the average."""
    p = deals["lead_id"].map(scores.set_index("lead_id")["probability"].astype(float))
    factor = (p / p.mean()).fillna(1.0)
    return deals.assign(win_chance=np.clip(deals["win_chance"] * factor, 0, 0.95))


def new_business(data: dict, origin: pd.Timestamp) -> tuple[np.ndarray, np.ndarray]:
    """Mean and spread, by month ahead, of the billing that came from deals that did not exist yet at past origins."""
    c, invoices = data["contracts"], data["invoices"]
    start = invoices["month"].min() + pd.DateOffset(months=1)       # the first month of the CRM is still ramping up
    mean, spread = np.zeros(HORIZON), np.zeros(HORIZON)
    for h in range(HORIZON):
        values = []
        past = start
        while past + pd.DateOffset(months=h) < origin:
            ids = c.loc[c["deal_created_on"] >= past, "contract_id"]
            month = past + pd.DateOffset(months=h)
            values.append(invoices.loc[(invoices["month"] == month) & invoices["contract_id"].isin(ids), "amount"].sum())
            past += pd.DateOffset(months=1)
        recent = np.array(values[-4:] or [0.0])
        mean[h], spread[h] = recent.mean(), recent.std()
    return mean, spread


def simulate_b2b(data: dict, origin: pd.Timestamp, rng: np.random.Generator, scores: pd.DataFrame | None = None,
                 n: int = SCENARIOS) -> dict[str, np.ndarray]:
    """Scenarios (rows) x months ahead of each B2B component."""
    months = months_from(origin)
    hazard = cancel_rate(data, origin)
    keep = lambda size: np.cumprod(np.column_stack(                  # noqa: E731  alive in month 1, 2, 3
        [np.ones(size, dtype=bool)] + [rng.random(size) >= hazard for _ in range(HORIZON - 1)]), axis=1)

    fees = portfolio_matrix(data, origin)
    portfolio = np.zeros((n, HORIZON))
    alive = np.ones((n, len(fees)), dtype=bool)
    for h in range(HORIZON):
        if h:
            alive &= rng.random(alive.shape) >= hazard
        portfolio[:, h] = alive @ fees[:, h]

    deals, closed = open_deals(data, origin)
    if scores is not None and len(scores):
        deals = with_scores(deals, scores)
    pipeline = np.zeros((n, HORIZON))
    durations = np.sort(closed["days"].to_numpy())
    day_of_month = np.array([(m - origin).days for m in months] + [(months[-1] + pd.DateOffset(months=1) - origin).days])
    for deal in deals.itertuples():
        longer = durations[durations > deal.age]
        if not len(longer):
            continue
        won = rng.random(n) < deal.win_chance
        remaining = rng.choice(longer, size=n) - deal.age
        close_month = np.searchsorted(day_of_month, remaining, side="right") - 1     # 0 = first month ahead
        survives = keep(n)
        for h in range(1, HORIZON):                                   # billing starts the month after signing
            billed = won & (close_month < h) & (h - close_month <= deal.term_months)
            pipeline[:, h] += billed * survives[:, h] * deal.monthly_amount

    mean, spread = new_business(data, origin)
    new = np.maximum(rng.normal(mean, spread, size=(n, HORIZON)), 0)
    return {"b2b_portfolio": portfolio, "b2b_pipeline": pipeline, "b2b_new": new}


# --------------------------------------------------------------------------- backtest

def origins(data: dict) -> list[pd.Timestamp]:
    last = data["daily"]["date_day"].max().to_period("M").to_timestamp()
    final = last - pd.DateOffset(months=HORIZON - 1)
    return [final - pd.DateOffset(months=k) for k in range(BACKTEST_MONTHS - 1, -1, -1)]


def wape(actual, forecast) -> float:
    return float(np.abs(np.asarray(forecast) - np.asarray(actual)).sum() / np.asarray(actual).sum())


def bias(actual, forecast) -> float:
    return float((np.asarray(forecast) - np.asarray(actual)).sum() / np.asarray(actual).sum())


def backtest(data: dict) -> dict:
    """At each origin, only what was known then; the forecast of each method against what happened."""
    actual = monthly_actuals(data)
    rng = np.random.default_rng(SEED)
    rows = []
    for origin in origins(data):
        history = data["daily"][data["daily"]["date_day"] < origin]
        months = months_from(origin)
        b2c = {name: model(history, months) for name, model in B2C_MODELS.items()}
        b2b = sum(simulate_b2b(data, origin, rng, n=2000).values())
        before = actual[actual.index < origin]
        for h, month in enumerate(months):
            row = {"origin": origin, "month": month, "ahead": h + 1,
                   **{f"b2c_{k}": v[h] for k, v in b2c.items()}, "b2b_bottom_up": float(np.median(b2b[:, h])),
                   "b2b_baseline_last_month": before["b2b"].iloc[-1],
                   "total_baseline_last_month": before["total"].iloc[-1],
                   "total_baseline_3_months": before["total"].tail(3).mean(),
                   "b2b_low": float(np.quantile(b2b[:, h], 0.1)), "b2b_high": float(np.quantile(b2b[:, h], 0.9)),
                   "actual_b2c": actual.loc[month, "b2c"], "actual_b2b": actual.loc[month, "b2b"],
                   "actual_total": actual.loc[month, "total"]}
            rows.append(row)
    table = pd.DataFrame(rows)

    b2c_scores = pd.DataFrame({name: {"wape": wape(table["actual_b2c"], table[f"b2c_{name}"]),
                                      "bias": bias(table["actual_b2c"], table[f"b2c_{name}"])} for name in B2C_MODELS}).T
    chosen = b2c_scores.loc[[m for m in B2C_MODELS if not m.startswith("baseline")], "wape"].idxmin()
    table["total_forecast"] = table[f"b2c_{chosen}"] + table["b2b_bottom_up"]
    b2b_scores = pd.DataFrame({name: {"wape": wape(table["actual_b2b"], table[col]), "bias": bias(table["actual_b2b"], table[col])}
                               for name, col in [("bottom_up", "b2b_bottom_up"), ("baseline_last_month", "b2b_baseline_last_month")]}).T
    total_scores = pd.DataFrame({name: {"wape": wape(table["actual_total"], table[col]), "bias": bias(table["actual_total"], table[col])}
                                 for name, col in [("forecast", "total_forecast"),
                                                   ("baseline_last_month", "total_baseline_last_month"),
                                                   ("baseline_3_months", "total_baseline_3_months")]}).T

    # Coverage of the 80% band: the B2C error spread of each origin comes from the other origins only.
    error = np.log(table["actual_b2c"] / table[f"b2c_{chosen}"])
    inside = []
    for origin, block in table.groupby("origin"):
        sigma = float(np.sqrt(np.mean(error[table["origin"] != origin] ** 2)))
        for row in block.itertuples():
            b2c = getattr(row, f"b2c_{chosen}") * np.exp(rng.normal(0, sigma, 4000))
            b2b_sigma = (row.b2b_high - row.b2b_low) / 2.563
            total = b2c + rng.normal(row.b2b_bottom_up, b2b_sigma, 4000)
            low, high = np.quantile(total, [0.1, 0.9])
            inside.append(low <= row.actual_total <= high)
    sigma_by_horizon = np.array([np.sqrt(np.mean(error[table["ahead"] == h] ** 2)) for h in range(1, HORIZON + 1)])
    return {"table": table, "b2c": b2c_scores, "b2b": b2b_scores, "total": total_scores, "chosen": chosen,
            "coverage": float(np.mean(inside)), "coverage_points": len(inside), "sigma": sigma_by_horizon}


# --------------------------------------------------------------------------- the months ahead

def forecast(data: dict, tested: dict, growth: float = TARGET_GROWTH) -> dict:
    actual = monthly_actuals(data)
    origin = data["daily"]["date_day"].max() + pd.Timedelta(days=1)
    months = months_from(origin)
    last_year = [m - pd.DateOffset(years=1) for m in months]
    if not set(last_year) <= set(actual.index):
        raise ValueError("the same months of last year are needed for the B2C level and the target")
    rng = np.random.default_rng(SEED + 1)

    level = actual.loc[last_year, "b2c"].to_numpy()
    sigma = np.maximum(tested["sigma"], MIN_B2C_SIGMA)
    shock = rng.normal(0, 1, size=(SCENARIOS, 1))                     # a good or bad quarter moves the months together
    noise = np.sqrt(0.5) * shock + np.sqrt(0.5) * rng.normal(0, 1, size=(SCENARIOS, HORIZON))
    parts = {"b2c": level * np.exp(noise * sigma), **simulate_b2b(data, origin, rng, data["scores"])}
    parts["total"] = sum(parts.values())
    parts["b2b"] = parts["b2b_portfolio"] + parts["b2b_pipeline"] + parts["b2b_new"]

    target = actual.loc[last_year, "total"].to_numpy() * (1 + growth)
    rows = []
    for name, sims in parts.items():
        for h, month in enumerate(months):
            p10, p50, p90 = np.quantile(sims[:, h], [0.1, 0.5, 0.9])
            is_total = name == "total"
            rows.append({"month": month, "component": name, "p10": p10, "p50": p50, "p90": p90,
                         "target": target[h] if is_total else None,
                         "probability_of_target": float((sims[:, h] >= target[h]).mean()) if is_total else None})
    quarter = parts["total"].sum(axis=1)
    p10, p50, p90 = np.quantile(quarter, [0.1, 0.5, 0.9])
    rows.append({"month": months[0], "component": "quarter_total", "p10": p10, "p50": p50, "p90": p90,
                 "target": target.sum(), "probability_of_target": float((quarter >= target.sum()).mean())})

    model = B2C_MODELS[tested["chosen"]]
    alternative = model(data["daily"], months)                        # what the daily model alone would say
    return {"table": pd.DataFrame(rows), "months": months, "daily_model_b2c": alternative, "last_year_b2c": level,
            "cancel_rate": cancel_rate(data, origin), "growth": growth}


def save(conn, tested: dict, ahead: dict) -> int:
    with conn.cursor() as cur:
        cur.execute(RUNS_DDL)
        cur.execute(DDL)
        details = {"chosen_b2c_model": tested["chosen"], "b2c": tested["b2c"].round(4).to_dict(),
                   "b2b": tested["b2b"].round(4).to_dict(), "total": tested["total"].round(4).to_dict(),
                   "coverage_80": round(tested["coverage"], 3), "coverage_points": tested["coverage_points"],
                   "cancel_rate": round(ahead["cancel_rate"], 4), "target_growth": ahead["growth"], "seed": SEED}
        cur.execute("insert into ml.model_runs (task, model_name, test_rows, test_start, chosen, details) values "
                    "('revenue_forecast', %s, %s, %s, true, %s) returning run_id",
                    (f"{tested['chosen']}+b2b_bottom_up", tested["coverage_points"],
                     tested["table"]["month"].min().date(), json.dumps(details)))
        run_id = cur.fetchone()[0]
        cur.execute("truncate ml.forecast_monthly")
        for r in ahead["table"].itertuples():
            cur.execute("insert into ml.forecast_monthly values (%s, %s, %s, %s, %s, %s, %s, %s)",
                        (run_id, r.month.date(), r.component, float(r.p10), float(r.p50), float(r.p90),
                         None if pd.isna(r.target) else float(r.target),
                         None if pd.isna(r.probability_of_target) else float(r.probability_of_target)))
    conn.commit()
    return run_id


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = connect()
    data = load(conn)
    tested = backtest(data)
    ahead = forecast(data, tested)
    run_id = save(conn, tested, ahead)
    conn.close()
    print("B2C no backtest:\n", tested["b2c"].round(4).to_string())
    print("B2B no backtest:\n", tested["b2b"].round(4).to_string())
    print("Total no backtest:\n", tested["total"].round(4).to_string())
    print(f"cobertura da faixa de 80%: {tested['coverage']:.0%} em {tested['coverage_points']} pontos")
    print(ahead["table"].round({"p10": 0, "p50": 0, "p90": 0, "target": 0, "probability_of_target": 3}).to_string(index=False))
    print("B2C pelo modelo diário:", [round(float(v)) for v in ahead["daily_model_b2c"]],
          "| mesmo mês do ano anterior:", [round(float(v)) for v in ahead["last_year_b2c"]])
    print(f"cancelamento mensal: {ahead['cancel_rate']:.2%}; run_id {run_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
