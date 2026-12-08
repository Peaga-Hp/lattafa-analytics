"""Tests of the revenue forecast (step 2.6). They need no database; they are skipped without the ML packages."""

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("statsmodels")

from ml import forecast as fc  # noqa: E402

ORIGIN = pd.Timestamp("2026-04-01")


def _ts(value):
    return pd.Timestamp(value) if value else pd.NaT


@pytest.fixture
def data():
    contracts = pd.DataFrame([
        # id, signed, start, term, canceled, deal created, fee
        (1, "2025-11-10", "2025-12-01", 12, None, None, 1000.0),          # billed in the three months ahead
        (2, "2025-11-10", "2025-12-01", 5, None, None, 500.0),            # ends after April
        (3, "2025-11-10", "2025-12-01", 12, "2026-02-15", None, 700.0),   # canceled before the origin
        (4, "2026-04-10", "2026-05-01", 12, None, "2026-02-01", 900.0),   # signed after the origin: unknown
    ], columns=["contract_id", "signed_on", "start_month", "term_months", "canceled_on", "deal_created_on", "monthly_amount"])
    for col in ["signed_on", "start_month", "canceled_on", "deal_created_on"]:
        contracts[col] = [_ts(v) for v in contracts[col]]
    invoices = pd.DataFrame({"contract_id": [1] * 4 + [2] * 4 + [3] * 2,
                             "month": pd.to_datetime(["2025-12-01", "2026-01-01", "2026-02-01", "2026-03-01"] * 2
                                                     + ["2025-12-01", "2026-01-01"]),
                             "amount": 1.0})
    periods = pd.DataFrame([
        (1, 11, "opportunity", "2026-01-05", "2026-01-20", 100.0, 6),
        (1, 11, "won", "2026-01-20", None, 100.0, 6),
        (2, 12, "opportunity", "2026-02-05", "2026-02-25", 100.0, 6),
        (2, 12, "lost", "2026-02-25", None, 100.0, 6),
        (3, 13, "opportunity", "2026-03-22", "2026-04-09", 300.0, 8),     # open at the origin
        (3, 13, "won", "2026-04-09", None, 300.0, 8),                     # closes later: must not be seen
    ], columns=["deal_id", "lead_id", "stage", "valid_from", "valid_to", "monthly_amount", "term_months"])
    for col in ["valid_from", "valid_to"]:
        periods[col] = [_ts(v) for v in periods[col]]
    return {"contracts": contracts, "invoices": invoices, "periods": periods}


def test_portfolio_counts_only_what_was_known_and_still_running(data):
    fees = fc.portfolio_matrix(data, ORIGIN)
    assert fees.sum(axis=0).tolist() == [1500.0, 1000.0, 1000.0]


def test_cancel_rate_uses_events_before_the_origin(data):
    assert fc.cancel_rate(data, ORIGIN) == pytest.approx(1 / 10)


def test_a_deal_that_closes_after_the_origin_is_still_open(data):
    current, closed = fc.open_deals(data, ORIGIN)
    assert current["deal_id"].tolist() == [3] and current["age"].tolist() == [10]
    assert sorted(closed.index) == [1, 2] and current["win_chance"].iloc[0] == pytest.approx(0.5)


def test_lead_scores_move_deals_around_the_stage_rate():
    deals = pd.DataFrame({"lead_id": [1, 2], "win_chance": [0.3, 0.3]})
    out = fc.with_scores(deals, pd.DataFrame({"lead_id": [1, 2], "probability": [0.02, 0.06]}))
    assert out["win_chance"].tolist() == pytest.approx([0.15, 0.45])


def test_baselines_and_error_measures():
    history = pd.DataFrame({"date_day": pd.date_range("2026-01-01", "2026-03-31"), "revenue": 10.0,
                            "seasonal_event": None})
    months = fc.months_from(ORIGIN)
    assert fc.naive_28_days(history, months).tolist() == [300.0, 310.0, 300.0]
    assert fc.naive_week(history, months).tolist() == [300.0, 310.0, 300.0]
    assert fc.wape([100, 100], [90, 120]) == pytest.approx(0.15)
    assert fc.bias([100, 100], [90, 120]) == pytest.approx(0.05)


def test_the_backtest_origins_leave_three_months_of_actuals():
    daily = {"daily": pd.DataFrame({"date_day": pd.date_range("2025-12-01", "2026-11-30")})}
    found = fc.origins(daily)
    assert len(found) == 6 and found[0] == pd.Timestamp("2026-04-01") and found[-1] == pd.Timestamp("2026-09-01")


def test_the_event_calendar_knows_the_next_christmas():
    history = pd.DataFrame({"date_day": pd.date_range("2025-12-01", "2026-11-30"), "seasonal_event": None})
    history.loc[history["date_day"] == "2025-12-25", "seasonal_event"] = "christmas"
    calendar = fc.event_calendar(history, pd.Timestamp("2027-02-28"))
    gifts = calendar[calendar["holiday"] == "gift_date"]["ds"]
    assert pd.Timestamp("2026-12-25") in set(gifts) and np.isin(["gift_date", "holiday"], calendar["holiday"]).all()
