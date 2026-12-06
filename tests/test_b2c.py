"""Tests of the B2C simulation (step 0.6), at sample scale.

They check the rules of the order flow (payments, totals, refunds, launches, coupons,
carrier invoices) and that the benchmark KPIs of B1 and B4 to B8 land in their bands.
Run with `make test`.
"""

import numpy as np
import pandas as pd
import pytest

from generator.b2c import build_b2c, expected_paid_share, kpis, volume_report
from generator.b2c import contract_problems as b2c_contract_problems
from generator.base import build_base
from generator.core import Sim
from generator.real_data import rate_on

SCALE = 0.05


@pytest.fixture(scope="module")
def sim():
    return Sim.create(scale=SCALE)


@pytest.fixture(scope="module")
def base(sim):
    return build_base(sim)


@pytest.fixture(scope="module")
def tables(sim, base):
    return build_b2c(sim, base)


@pytest.fixture(scope="module")
def stats(tables):
    return kpis(tables)


def test_volumes_match_config(sim, tables):
    report = volume_report(sim, tables)
    assert report["ok"].all(), report.to_string(index=False)


def test_tables_follow_the_contract(tables, sim):
    assert b2c_contract_problems(sim, tables) == []


def test_every_order_has_a_first_payment_attempt(tables):
    orders = tables["raw_shop.orders"]
    first = tables["raw_shop.payments"].query("attempt_number == 1")
    assert set(first["order_id"]) == set(orders["order_id"])


def test_paid_orders_have_an_approved_payment_and_canceled_do_not(tables):
    orders = tables["raw_shop.orders"].set_index("order_id")
    approved = tables["raw_shop.payments"].query("status == 'approved'")["order_id"].unique()
    paid = orders.index[orders["status"].isin(["paid", "refunded"])]
    assert set(paid) <= set(approved)
    canceled = orders.index[orders["status"] == "canceled"]
    assert not set(canceled) & set(approved)


def test_second_attempt_only_after_a_card_decline(tables):
    payments = tables["raw_shop.payments"]
    second = payments.query("attempt_number == 2")
    first = payments.query("attempt_number == 1").set_index("order_id")
    assert (second["method"] == "card").all()
    assert (first.loc[second["order_id"], "status"] == "declined").all()


def test_order_totals_add_up(tables):
    o = tables["raw_shop.orders"]
    expected = o["items_amount"] - o["coupon_discount"] - o["payment_discount"] + o["shipping_fee"]
    assert (o["total_amount"] - expected).abs().max() < 0.011


def test_items_sum_to_the_order_amount(tables):
    items = tables["raw_shop.order_items"]
    sums = (items["unit_price"] * items["quantity"]).groupby(items["order_id"]).sum().round(2)
    orders = tables["raw_shop.orders"].set_index("order_id")
    assert (sums - orders.loc[sums.index, "items_amount"]).abs().max() < 0.011


def test_refunds_only_touch_paid_orders(tables):
    orders = tables["raw_shop.orders"].set_index("order_id")
    refunds = tables["raw_shop.refunds"]
    assert set(orders.loc[refunds["order_id"], "status"]) == {"refunded"}
    assert (refunds["amount"].to_numpy() == orders.loc[refunds["order_id"], "total_amount"].to_numpy()).all()


def test_no_sale_before_a_launch_date(tables, base):
    products = base.tables["raw_shop.products"].set_index("product_id")
    orders = tables["raw_shop.orders"].set_index("order_id")
    items = tables["raw_shop.order_items"]
    for sku in ("LTF-EDP-015", "LTF-EDP-006"):          # Yara Elixir, Asad Elixir
        pid = products.index[products["sku"] == sku][0]
        when = orders.loc[items.loc[items["product_id"] == pid, "order_id"], "created_at"]
        launch = pd.Timestamp(products.loc[pid, "launched_on"]).tz_localize("America/Sao_Paulo")
        assert when.min() >= launch, sku


def test_coupons_are_used_inside_their_window(tables):
    orders = tables["raw_shop.orders"].dropna(subset=["coupon_code"])
    coupons = tables["raw_shop.coupons"].set_index("coupon_code")
    day = orders["created_at"].dt.tz_localize(None).dt.normalize()
    assert (day.to_numpy() >= coupons.loc[orders["coupon_code"], "valid_from"].to_numpy()).all()
    assert (day.to_numpy() <= coupons.loc[orders["coupon_code"], "valid_to"].to_numpy()).all()


def test_new_customers_sign_up_before_their_first_order(tables):
    customers = tables["raw_shop.customers"]
    orders = tables["raw_shop.orders"]
    first = orders.groupby("customer_id")["created_at"].min()
    new = customers[customers["_is_new"]].set_index("customer_id")
    assert new["created_at"].notna().all()
    assert (new["created_at"] <= first.reindex(new.index)).all()


def test_one_carrier_line_per_paid_order(tables):
    orders = tables["raw_shop.orders"]
    freight = tables["raw_logistics.freight_charges"]
    paid = orders[orders["status"].isin(["paid", "refunded"])]
    assert len(freight) == len(paid)
    assert (freight["reference"] == paid["order_id"].map(lambda o: f"PED-{o:06d}").to_numpy()).all()


def test_payment_mix_follows_b4(sim, stats):
    mix = sim.config["b2c"]["payment_mix"]
    assert abs(stats["share_pix"] - mix["pix"]) < 0.02
    assert abs(stats["share_cartao"] - mix["card"]) < 0.02
    assert abs(stats["share_boleto"] - mix["boleto"]) < 0.01


def test_card_first_attempt_approval_follows_b5(sim, stats):
    assert abs(stats["aprovacao_cartao_1a"] - sim.config["b2c"]["payment_outcomes"]["card_approval"]) < 0.02


def test_repeat_rate_follows_b8(stats):
    assert 0.23 <= stats["recompra_novos_12m"] <= 0.33


def test_expected_paid_share_matches_the_payment_outcomes(sim):
    assert 0.90 <= expected_paid_share(sim.config["b2c"]) <= 0.93


def test_ticket_is_in_the_expected_band(stats):
    """B1: the config expects ~R$ 315. The gap is explained in docs/benchmarks.md (0.6)."""
    assert 300 <= stats["ticket_medio_sem_frete_brl"] <= 350


def test_refund_rates_follow_b7(stats):
    assert 0.02 <= stats["estorno_sobre_pagos"] <= 0.04
    assert stats["chargeback_sobre_pagos"] <= 0.01


def test_same_seed_same_orders():
    a = build_b2c(Sim.create(scale=SCALE), build_base(Sim.create(scale=SCALE)))
    b = build_b2c(Sim.create(scale=SCALE), build_base(Sim.create(scale=SCALE)))
    pd.testing.assert_frame_equal(a["raw_shop.orders"], b["raw_shop.orders"])
    pd.testing.assert_frame_equal(a["raw_shop.order_items"], b["raw_shop.order_items"])

def test_international_orders_are_in_their_currency(tables):
    """K7 (0.9): amounts in USD or EUR at the buy PTAX of the day; BRL orders are not changed."""
    o = tables["raw_shop.orders"]
    brl = o[o["currency"] == "BRL"]
    assert (brl["total_amount"] == brl["_total_brl"]).all()
    for currency, low, high in (("USD", 4.5, 6.5), ("EUR", 5.0, 7.0)):
        sub = o[o["currency"] == currency]
        assert len(sub) > 0
        implied = sub["_total_brl"] / sub["total_amount"]
        assert implied.between(low, high).all(), currency


def test_international_totals_follow_the_ptax_of_the_order_day(tables):
    o = tables["raw_shop.orders"]
    foreign = o[o["currency"] != "BRL"]
    day = foreign["created_at"].dt.tz_localize(None).dt.normalize().to_numpy("datetime64[D]")
    rate = rate_on(foreign["currency"].to_numpy(), day, "buy_rate")
    implied = (foreign["_total_brl"] / foreign["total_amount"]).to_numpy()
    assert np.abs(implied / rate - 1).max() < 0.01          # rounding to cents of the foreign amount
