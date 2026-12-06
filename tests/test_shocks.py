"""Tests of the shocks (step 0.10), at full scale: each one must be visible in the series, and
nothing in the data may mark them. Run with `make test`."""

import numpy as np
import pandas as pd
import pytest

from generator.b2b import build_b2b
from generator.b2c import build_b2c
from generator.base import build_base
from generator.core import Sim


@pytest.fixture(scope="module")
def world():
    sim = Sim.create()
    base = build_base(sim)
    return sim, base, build_b2c(sim, base), build_b2b(sim, base)


def _day(o):
    return o["created_at"].dt.tz_localize(None).dt.normalize()


def test_the_viral_campaign_spikes_the_daily_orders(world):
    _, _, b2c, _ = world
    daily = _day(b2c["raw_shop.orders"]).value_counts().sort_index()
    before = daily["2026-03-20":"2026-04-17"].median()
    assert daily["2026-04-20"] > 2.0 * before
    assert daily["2026-04-21":"2026-04-23"].min() > 1.1 * before
    assert daily["2026-04-27":"2026-05-03"].median() < 1.4 * before        # back to normal


def test_the_payment_outage_drops_card_approval(world):
    _, _, b2c, _ = world
    pay = b2c["raw_shop.payments"].query("attempt_number == 1 and method == 'card'")
    day = pay["created_at"].dt.tz_localize(None).dt.normalize()
    inside = pay[(day >= "2026-02-10") & (day <= "2026-02-11")]
    outside = pay[(day < "2026-02-10") | (day > "2026-02-11")]
    assert (outside["status"] == "approved").mean() > 0.85
    assert (inside["status"] == "approved").mean() < 0.65


def test_the_flagship_is_not_sold_during_the_stockout(world):
    _, base, b2c, _ = world
    pid = base.tables["raw_shop.products"].set_index("sku").loc["LTF-EDP-001", "product_id"]
    items = b2c["raw_shop.order_items"].query("product_id == @pid")
    day = _day(b2c["raw_shop.orders"].set_index("order_id").loc[items["order_id"]]).to_numpy()
    in_window = (day >= np.datetime64("2026-07-06")) & (day <= np.datetime64("2026-07-19"))
    before = (day >= np.datetime64("2026-06-22")) & (day <= np.datetime64("2026-07-05"))
    assert in_window.sum() == 0
    assert before.sum() > 100


def test_the_lead_source_delivers_fewer_marketing_qualified_leads(world):
    _, _, _, b2b = world
    leads = b2b["raw_crm.leads"]
    linkedin = leads[leads["lead_source"] == "linkedin_ads"]
    created = linkedin["created_at"].dt.tz_localize(None).dt.normalize()
    inside = (created >= "2026-04-27") & (created <= "2026-05-26")
    assert linkedin.loc[inside, "mql_at"].notna().mean() < 0.6 * linkedin.loc[~inside, "mql_at"].notna().mean()


def test_nothing_in_the_data_marks_a_shock(world):
    _, base, b2c, b2b = world
    for tables in (base.tables, b2c, b2b):
        for name, df in tables.items():
            for col in df.columns:
                assert "shock" not in col.lower() and "outage" not in col.lower(), (name, col)
    names = pd.concat([base.tables["raw_ads.campaigns"]["campaign_name"]])
    assert not names.str.contains("viral|outage|stockout", case=False).any()
