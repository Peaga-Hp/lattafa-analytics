"""Tests of the real data (step 0.9): the versioned PTAX copy and the holiday calendar.

Run with `make test`. They need no internet: the PTAX comes from generator/real_data/.
"""

import holidays
import numpy as np
import pandas as pd
import pytest

from generator.base import build_base
from generator.core import Sim
from generator.real_data import (copy_matches_manifest, load_ptax, manifest, ptax_for_period, ptax_problems,
                                 rate_on)


@pytest.fixture(scope="module")
def sim():
    return Sim.create(scale=0.05)


@pytest.fixture(scope="module")
def base(sim):
    return build_base(sim)


def test_the_copy_is_the_one_the_manifest_describes():
    assert copy_matches_manifest()
    info = manifest()
    assert info["rows"] == len(load_ptax())
    assert pd.Timestamp(info["extracted_on"]) >= pd.Timestamp("2026-12-01")
    assert "Banco Central" in info["source"]


def test_every_banking_day_of_the_period_has_a_quote(sim, base):
    assert ptax_problems(sim, base.calendar) == []
    table = ptax_for_period(sim)
    banking = base.calendar["is_banking_day"].sum()
    assert table.groupby("currency").size().to_dict() == {"EUR": banking, "USD": banking}


def test_carnaval_and_corpus_christi_are_business_days_without_a_quote(base):
    cal = base.calendar.set_index("date")
    for day in ("2026-02-16", "2026-02-17", "2026-06-04"):
        assert cal.loc[day, "is_business_day"]
        assert not cal.loc[day, "is_banking_day"]
    assert cal.loc["2026-02-18", "is_banking_day"]            # Ash Wednesday: the PTAX is published


def test_national_holidays_come_from_the_library(base):
    national = holidays.Brazil(years=[2025, 2026])
    flagged = base.calendar.loc[base.calendar["is_holiday"], "date"]
    assert set(flagged.dt.date) == {d for d in national if pd.Timestamp("2025-12-01") <= pd.Timestamp(d) <= pd.Timestamp("2026-11-30")}


def test_quotes_are_plausible():
    ptax = load_ptax()
    assert (ptax["sell_rate"] >= ptax["buy_rate"]).all()
    usd = ptax[ptax["currency"] == "USD"]["buy_rate"]
    eur = ptax[ptax["currency"] == "EUR"]["buy_rate"]
    assert usd.between(4.0, 7.5).all()
    assert eur.between(4.5, 8.5).all()
    assert eur.mean() > usd.mean()


def test_a_weekend_uses_the_last_published_quote():
    ptax = load_ptax()
    friday = ptax[(ptax["currency"] == "USD") & (ptax["quote_date"] == pd.Timestamp("2025-12-05"))]["buy_rate"].iloc[0]
    got = rate_on(np.array(["USD", "USD"]), np.array(["2025-12-06", "2025-12-07"], dtype="datetime64[D]"), "buy_rate")
    assert got.tolist() == [friday, friday]


def test_brl_has_a_rate_of_one_and_buy_differs_from_sell():
    days = np.array(["2026-03-10"], dtype="datetime64[D]")
    assert rate_on(np.array(["BRL"]), days, "buy_rate").tolist() == [1.0]
    assert rate_on(np.array(["USD"]), days, "sell_rate")[0] > rate_on(np.array(["USD"]), days, "buy_rate")[0]


def test_a_date_before_the_first_quote_is_an_error():
    with pytest.raises(ValueError):
        rate_on(np.array(["USD"]), np.array(["2020-01-01"], dtype="datetime64[D]"), "buy_rate")
