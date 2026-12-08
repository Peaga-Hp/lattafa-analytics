"""Alerts on the daily revenue (step 2.7), on a synthetic series where the answer is known."""

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sklearn")

from ml import anomalies as an  # noqa: E402

SPIKE, DROP = 150, 200


def series(days: int = 260, seed: int = 7, events: dict | None = None) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    date_day = pd.date_range("2025-12-01", periods=days)
    weekly = np.array([1.15, 1.10, 1.0, 0.95, 0.95, 0.85, 1.0])[date_day.day_of_week]
    out = pd.DataFrame({"date_day": date_day, "revenue": 100_000 * weekly * np.exp(rng.normal(0, 0.08, days)),
                        "seasonal_event": None})
    for position, name in (events or {}).items():
        out.loc[position, "seasonal_event"] = name
    return out


def shocked() -> pd.DataFrame:
    daily = series()
    daily.loc[SPIKE, "revenue"] *= 2.5
    daily.loc[DROP, "revenue"] *= 0.4
    return daily


def test_a_spike_and_a_drop_become_alerts_with_direction_and_severity():
    found = an.detect(shocked())
    alerts = found["alerts"].set_index("date_day")
    days = shocked()["date_day"]
    assert alerts.loc[days[SPIKE], "direction"] == "above"
    assert alerts.loc[days[SPIKE], "severity"] == "high"
    assert alerts.loc[days[DROP], "direction"] == "below"
    assert alerts.loc[days[DROP], "severity"] == "high"


def test_ordinary_days_rarely_alert():
    found = an.detect(series())
    assert len(found["alerts"]) <= 0.10 * len(found["band"])
    assert found["coverage"] >= 0.90


def test_the_forecast_of_a_day_never_reads_that_day_or_later():
    daily = series()
    changed = daily.copy()
    changed.loc[DROP:, "revenue"] *= 3
    for name, method in an.METHODS.items():
        before, after = an.expected(daily, *_filled(method(daily))), an.expected(changed, *_filled(method(changed)))
        until = DROP - an.WARMUP_DAYS + 1                  # the day of the change included: its band is set before it
        columns = ["expected", "lower_band", "upper_band"]
        np.testing.assert_allclose(before[columns][:until], after[columns][:until], err_msg=name)


def _filled(output):
    forecast, inside = output
    return forecast, np.full(len(forecast), 0.1) if inside is None else inside


def test_the_method_is_chosen_by_error_and_beats_the_baselines():
    found = an.detect(series())
    scores = found["scores"]["wape"]
    assert not found["chosen"].startswith("baseline")
    assert scores[found["chosen"]] < scores[[m for m in scores.index if m.startswith("baseline")]].min()


def test_a_date_with_no_earlier_occurrence_is_marked_as_first_time():
    daily = series(events={100: "mothers_day", 180: "fathers_day", 230: "black_friday"})
    daily.loc[[100, 180, 230], "revenue"] *= 3
    alerts = an.detect(daily)["alerts"].set_index("date_day")
    days = daily["date_day"]
    assert alerts.loc[days[100], "calendar_event"] == "mothers_day"
    assert not alerts.loc[days[180], "first_time_event"]          # an earlier gift date exists
    assert alerts.loc[days[230], "first_time_event"]              # no earlier Black Friday


def test_consecutive_days_in_the_same_direction_are_one_episode():
    daily = series()
    daily.loc[[SPIKE, SPIKE + 1], "revenue"] *= [2.5, 5.0]
    alerts = an.detect(daily)["alerts"].set_index("date_day")
    days = daily["date_day"]
    assert alerts.loc[days[SPIKE], "episode"] == alerts.loc[days[SPIKE + 1], "episode"]
