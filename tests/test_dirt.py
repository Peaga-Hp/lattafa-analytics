"""Tests of the export dirt (step 0.11): it must be applied, reversible, and leave the input alone."""

import pandas as pd
import pytest

from generator.b2b import build_b2b
from generator.b2c import build_b2c
from generator.base import build_base
from generator.core import Sim, merge_tables
from generator.dirt import TEST_DOMAIN, apply_dirt, clean_reference
from generator.finance import build_finance
from generator.marketing import build_marketing, spend_ledger


@pytest.fixture(scope="module")
def world():
    sim = Sim.create(scale=0.05)
    base = build_base(sim)
    b2c, b2b = build_b2c(sim, base), build_b2b(sim, base)
    t = merge_tables(base.tables, b2c, b2b)
    t.update(build_marketing(sim, base, b2c, b2b))
    t.update(build_finance(sim, t, spend_ledger(sim, base.tables["raw_ads.campaigns"], t)))
    dirty, report = apply_dirt(sim, t)
    return sim, t, dirty, report


def test_every_enabled_dirt_touches_rows(world):
    _, _, _, report = world
    assert set(report["dirt"]) == {1, 2, 3, 4, 5, 6, 9, 10}
    assert (report["rows"] > 0).all()


def test_input_tables_are_not_changed(world):
    _, t, dirty, _ = world
    assert t["raw_shop.orders"]["created_at"].dtype != object
    assert len(dirty["raw_shop.payments"]) > len(t["raw_shop.payments"])


def test_dirty_columns_are_text(world):
    _, _, dirty, _ = world
    assert dirty["raw_billing.invoices"]["amount"].map(type).eq(str).all()
    assert dirty["raw_shop.orders"]["created_at"].map(type).eq(str).all()


def test_cleaning_recovers_the_original(world):
    sim, t, dirty, _ = world
    clean = clean_reference(sim, dirty)
    for name, col in [("raw_shop.customers", "email"),
                      ("raw_shop.customers", "state"), ("raw_crm.leads", "state"), ("raw_crm.accounts", "cnpj"),
                      ("raw_billing.contracts", "cnpj"), ("raw_shop.orders", "utm_source"),
                      ("raw_crm.leads", "lead_source"), ("raw_ads.campaigns", "channel")]:
        pd.testing.assert_series_equal(clean[name][col].reset_index(drop=True), t[name][col].reset_index(drop=True),
                                       check_names=False, check_dtype=False, obj=f"{name}.{col}")
    names = lambda d: d["raw_shop.customers"]["full_name"].str.lower().reset_index(drop=True)
    assert (names(clean) == names(t)).all()                  # case of names is not restorable, only spaces
    for name, col in [("raw_billing.invoices", "amount"), ("raw_billing.contracts", "total_value")]:
        assert (clean[name][col].reset_index(drop=True) - t[name][col].reset_index(drop=True)).abs().max() < 0.005
    assert len(clean["raw_shop.payments"]) == len(t["raw_shop.payments"])
    assert len(clean["raw_shop.customers"]) == len(t["raw_shop.customers"])
    assert len(clean["raw_shop.orders"]) == len(t["raw_shop.orders"])
    assert not clean["raw_shop.customers"]["email"].str.endswith(TEST_DOMAIN).any()


def test_times_return_to_the_same_instants(world):
    sim, t, dirty, _ = world
    clean = clean_reference(sim, dirty)
    got = clean["raw_shop.orders"]["created_at"].reset_index(drop=True)
    want = t["raw_shop.orders"]["created_at"].reset_index(drop=True)
    assert (got.dt.floor("s") == want.dt.floor("s")).all()


def test_same_seed_same_dirt(world):
    sim, t, dirty, _ = world
    again, _ = apply_dirt(sim, t)
    pd.testing.assert_frame_equal(again["raw_shop.customers"], dirty["raw_shop.customers"])
