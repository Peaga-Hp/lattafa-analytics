"""Tests of the lead scoring (step 2.5). They need no database; they are skipped without the ML packages."""

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sklearn")

from ml import lead_scoring as ls  # noqa: E402


@pytest.fixture(scope="module")
def data():
    """Leads with one real effect: referrals win far more often than outbound leads."""
    rng, n = np.random.default_rng(1), 4000
    source = rng.choice(["referral", "outbound_sdr"], n)
    response = np.where(rng.random(n) < 0.5, np.nan, rng.exponential(20, n))
    raw = pd.DataFrame({
        "lead_id": np.arange(n), "scored_at": pd.date_range("2026-01-01", periods=n, freq="h", tz="UTC"),
        "lead_source": source, "company_type": rng.choice(["revenda", "perfumaria"], n),
        "store_count": rng.integers(1, 6, n), "region": rng.choice(["SE", "S"], n),
        "hours_to_mql": rng.exponential(40, n), "first_response_hours": response,
        "activities": rng.poisson(1, n), "calls": rng.poisson(0.4, n), "emails": rng.poisson(0.2, n),
        "whatsapps": rng.poisson(0.2, n), "meetings": rng.poisson(0.1, n), "answered": rng.poisson(0.5, n),
        "has_full_window": np.arange(n) < n - 500, "is_open": rng.random(n) < 0.2,
    })
    raw["won_within_120d"] = np.where(raw["has_full_window"],
                                      (rng.random(n) < np.where(source == "referral", 0.30, 0.05)).astype(float), np.nan)
    return ls.prepare(raw)


def test_prepare_names_the_leads_without_contact(data):
    assert set(data["contact"]) == {"none", "within_24h", "after_24h"}
    assert (data.loc[data["first_response_hours"].isna(), "contact"] == "none").all()
    assert not data[ls.FEATURES].isna().any().any()


def test_the_test_set_is_later_than_the_training_set(data):
    train, test = ls.temporal_split(data)
    assert train["scored_at"].max() < test["scored_at"].min()
    assert train["has_full_window"].all() and test["has_full_window"].all()


def test_the_chosen_model_beats_the_base_rate(data):
    result = ls.evaluate(data)
    assert not result["chosen"].startswith("baseline")
    scores = result["test_results"]
    assert scores.loc[result["chosen"], "auc"] > 0.65
    assert scores.loc[result["chosen"], "log_loss"] < scores.loc["baseline_base_rate", "log_loss"]


def test_every_lead_gets_a_probability_and_a_band(data):
    scores = ls.score_all(data, "logistic")
    assert len(scores) == len(data) and scores["probability"].between(0, 1).all()
    share = scores["band"].value_counts(normalize=True)
    assert share["A"] == pytest.approx(0.20, abs=0.01) and share["B"] == pytest.approx(0.30, abs=0.01)
    assert scores.loc[scores["band"] == "A", "probability"].min() >= scores.loc[scores["band"] == "C", "probability"].max()
