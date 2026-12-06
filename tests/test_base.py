"""Tests of the base of the simulator (step 0.5), at sample scale so they run in seconds.

Run with `make test`. They check what the "done" rule of 0.5 asks for: the entities come
out with the volumes of the config, the contract holds, the same seed gives the same data,
and the identifiers that other systems will join on are valid and unique.
"""

import numpy as np
import pandas as pd
import pytest

from generator.base import MONTHS, build_base, contract_problems, volume_report
from generator.core import Sim
from generator.identity import cnpj_is_valid

SCALE = 0.05


@pytest.fixture(scope="module")
def sim():
    return Sim.create(scale=SCALE)


@pytest.fixture(scope="module")
def base(sim):
    return build_base(sim)


def test_volumes_match_config(sim, base):
    report = volume_report(sim, base)
    assert report["ok"].all(), report.to_string(index=False)


def test_tables_follow_the_contract(sim, base):
    assert contract_problems(sim, base) == []


def test_same_seed_gives_same_data():
    first = build_base(Sim.create(scale=SCALE))
    again = build_base(Sim.create(scale=SCALE))
    for name, df in first.tables.items():
        pd.testing.assert_frame_equal(df, again.tables[name], check_dtype=True)


def test_other_seed_changes_the_people(sim, base):
    other = build_base(Sim.create(seed=sim.seed + 1, scale=SCALE))
    assert not base.tables["raw_shop.customers"]["email"].equals(other.tables["raw_shop.customers"]["email"])


def test_cnpjs_are_unique_and_valid(base):
    cnpjs = pd.concat([base.tables["raw_crm.leads"]["_cnpj"], base.tables["raw_crm.accounts"]["cnpj"]])
    assert cnpjs.is_unique
    assert all(cnpj_is_valid(c) for c in cnpjs)
    assert all(len(c) == 14 and c.isdigit() for c in cnpjs)


def test_e_mails_are_unique_and_on_reserved_domains(base):
    customers = base.tables["raw_shop.customers"]["email"]
    leads = base.tables["raw_crm.leads"]["email"]
    assert customers.is_unique and leads.is_unique
    assert customers.str.endswith(".example").all()
    assert leads.str.endswith(".example").all()


def test_calendar_month_means_follow_seasonality(sim, base):
    cfg = sim.config["b2c"]["seasonality_monthly"]
    weights = np.array([cfg[m] for m in MONTHS], dtype=float)
    weights = weights / weights.mean()
    cal = base.calendar
    monthly = cal.groupby("month")["demand_index"].mean().to_numpy()
    expected = weights[cal.groupby("month")["date"].first().dt.month.to_numpy() - 1]
    assert np.allclose(monthly, expected, rtol=1e-9)


def test_strong_dates_peak_on_their_lead_day(sim, base):
    cal = base.calendar.set_index("date")
    for s in sim.config["b2c"]["strong_dates"]:
        peak = pd.Timestamp(s["date"]) - pd.Timedelta(days=s["lead_days"])
        if peak < sim.start or peak > sim.end:
            continue
        assert cal.loc[peak, "strong_factor"] == pytest.approx(s["lift"]), s["name"]


def test_launch_skus_keep_their_launch_date(base):
    products = base.tables["raw_shop.products"].set_index("sku")
    assert products.loc["LTF-EDP-015", "launched_on"] == pd.Timestamp("2026-03-02")
    assert products.loc["LTF-EDP-006", "launched_on"] == pd.Timestamp("2026-07-13")


def test_every_cost_is_positive_and_below_price(base):
    costs = base.tables["raw_finance.product_costs"]
    assert (costs["unit_cost_brl"] > 0).all()
    products = base.tables["raw_shop.products"].set_index("sku")["list_price_brl"]
    b2c = costs[costs["_business"] == "b2c"].set_index("product_code")
    assert (b2c["unit_cost_brl"] < products.reindex(b2c.index)).all()

