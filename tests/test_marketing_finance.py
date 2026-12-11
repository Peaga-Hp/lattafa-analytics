"""Tests of the marketing and finance simulation (step 0.8).

The rule tests run at sample scale. The benchmark bands (B11, B13 to B15, B19) run at full scale,
as the B2B tests do, because the sample has too few orders and contracts for the ratios to settle.
Run with `make test`.
"""

import pandas as pd
import pytest

from generator.base import build_base
from generator.b2b import build_b2b
from generator.b2c import build_b2c
from generator.core import Sim, merge_tables
from generator.ecommerce import build_funnel
from generator.finance import build_finance, kpis as finance_kpis
from generator.marketing import PAID_STATUS, build_marketing, kpis as marketing_kpis, period_contracts
from generator.marketing import spend_ledger
from generator.marketing import contract_problems as marketing_problems
from generator.finance import contract_problems as finance_problems

SAMPLE = 0.05


def _build(scale):
    sim = Sim.create(scale=scale)
    base = build_base(sim)
    b2c = build_b2c(sim, base)
    b2b = build_b2b(sim, base)
    tables = merge_tables(base.tables, b2c, b2b)
    tables.update(build_marketing(sim, base, b2c, b2b))
    # the ad funnel (3.4) fills impressions and clicks in the ad platform reports, which the contract now has; the
    # benchmark bands of 0.8 are measured before the stores (3.3) move counter sales out of the e-commerce
    funnel = build_funnel(sim, tables)
    tables.update({k: v for k, v in funnel.items() if k.startswith("raw_ads.")})
    ledger = spend_ledger(sim, base.tables["raw_ads.campaigns"], tables)
    tables.update(build_finance(sim, tables, ledger))
    return sim, base, tables, ledger


@pytest.fixture(scope="module")
def sample():
    return _build(SAMPLE)


@pytest.fixture(scope="module")
def full():
    return _build(1.0)


def test_tables_follow_the_contract(sample):
    sim, _, tables, _ = sample
    assert marketing_problems(sim, tables) == []
    assert finance_problems(sim, tables) == []


def test_b2c_media_is_16_percent_of_paid_revenue(sample):
    sim, _, tables, ledger = sample
    orders = tables["raw_shop.orders"]
    paid = orders.loc[orders["status"].isin(PAID_STATUS), "_total_brl"].sum()
    b2c = ledger.loc[ledger["channel"].isin(["meta_ads", "google_search", "google_shopping", "tiktok_ads",
                                              "influencers", "affiliates"]), "spend_brl"].sum()
    assert b2c == pytest.approx(0.16 * paid, rel=1e-3)


def test_spend_happens_only_while_the_campaign_runs(sample):
    _, base, _, ledger = sample
    campaigns = base.tables["raw_ads.campaigns"].set_index("campaign_name")
    start = campaigns.loc[ledger["campaign_name"], "start_date"].to_numpy()
    end = campaigns.loc[ledger["campaign_name"], "end_date"].fillna(pd.Timestamp("2100-01-01")).to_numpy()
    day = ledger["date"].to_numpy()
    assert (day >= start).all()
    assert (day <= end).all()


def test_usd_campaigns_are_billed_in_usd(sample):
    _, base, tables, _ = sample
    meta = tables["raw_ads.meta_ads_daily"]
    intl = meta["campaign_name"].str.contains("_intl_")
    assert (meta.loc[intl, "account_currency"] == "USD").all()
    assert (meta.loc[~intl, "account_currency"] == "BRL").all()
    assert (tables["raw_ads.linkedin_ads_daily"]["cost_in_usd"] > 0).all()


def test_order_utm_matches_its_campaign(sample):
    _, base, tables, _ = sample
    orders = tables["raw_shop.orders"]
    campaigns = base.tables["raw_ads.campaigns"].set_index("campaign_name")
    attributed = orders[orders["utm_campaign"].notna()]
    channel = campaigns.loc[attributed["utm_campaign"], "channel"].to_numpy()
    expected_source = pd.Series(channel).map(
        lambda c: {"meta_ads": "meta", "google_search": "google", "google_shopping": "google",
                   "tiktok_ads": "tiktok", "influencers": "influencer", "affiliates": "affiliate"}[c]).to_numpy()
    assert (attributed["utm_source"].to_numpy() == expected_source).all()


def test_attributed_orders_were_paid_and_the_campaign_was_running(sample):
    sim, base, tables, _ = sample
    orders = tables["raw_shop.orders"]
    campaigns = base.tables["raw_ads.campaigns"].set_index("campaign_name")
    attributed = orders[orders["utm_campaign"].notna()]
    assert attributed["status"].isin(PAID_STATUS).all()
    day = attributed["created_at"].dt.tz_localize(None).dt.normalize()
    start = campaigns.loc[attributed["utm_campaign"], "start_date"].to_numpy()
    end = campaigns.loc[attributed["utm_campaign"], "end_date"].fillna(pd.Timestamp("2100-01-01")).to_numpy()
    assert (day.to_numpy() >= start).all()
    assert (day.to_numpy() <= end).all()


def test_unpaid_origins_carry_no_campaign(sample):
    _, _, tables, _ = sample
    orders = tables["raw_shop.orders"]
    unpaid = orders[~orders["status"].isin(PAID_STATUS)]
    assert unpaid["utm_campaign"].isna().all()


def test_affiliate_commissions_add_up_to_the_spend(sample):
    _, _, tables, ledger = sample
    commissions = tables["raw_ads.affiliate_commissions"]
    spend = ledger.loc[ledger["channel"] == "affiliates", "spend_brl"].sum()
    assert commissions["commission_brl"].sum() == pytest.approx(spend, rel=1e-4)
    assert set(commissions["status"]) <= {"approved", "reversed"}


def test_influencer_payments_are_fifty_a_month(sample):
    _, _, tables, _ = sample
    paid_on = pd.to_datetime(tables["raw_ads.influencer_payments"]["paid_on"])
    assert paid_on.dt.to_period("M").value_counts().eq(50).all()
    assert len(paid_on) == 600


def test_trade_show_costs_are_a_fifth_of_b2b_media(sample):
    sim, _, tables, ledger = sample
    b2b_media = ledger.loc[ledger["channel"].isin(["google_search_b2b", "linkedin_ads", "trade_shows"]), "spend_brl"].sum()
    trade = tables["raw_ads.trade_show_costs"]["cost_brl"].sum()
    assert trade == pytest.approx(0.20 * b2b_media, rel=1e-3)


def test_sdr_commission_is_a_fixed_amount_per_won_contract(sample):
    sim, _, tables, _ = sample
    payroll = tables["raw_finance.payroll_monthly"]
    contracts = period_contracts(sim, tables["raw_billing.contracts"])
    sdr_total = payroll.loc[payroll["job_title"] == "SDR", "commission"].sum()
    assert sdr_total == pytest.approx(150 * len(contracts), abs=1.0)


def test_closer_commission_is_4_percent_of_the_signed_value(sample):
    sim, _, tables, _ = sample
    payroll = tables["raw_finance.payroll_monthly"]
    contracts = period_contracts(sim, tables["raw_billing.contracts"])
    closer_total = payroll.loc[payroll["job_title"] == "Closer", "commission"].sum()
    assert closer_total == pytest.approx(0.04 * contracts["total_value"].sum(), rel=1e-4)


def test_payroll_covers_the_65_people_of_the_company(full):
    _, _, tables, _ = full
    payroll = tables["raw_finance.payroll_monthly"]
    people = payroll.groupby("area")["employee_id"].nunique().to_dict()
    assert people == {"commercial": 21, "marketing": 6, "operations": 14, "customer_service": 8,
                      "technology": 6, "finance_admin": 4, "executive": 6}
    assert payroll["payroll_month"].nunique() == 12
    assert payroll["employee_id"].nunique() == 65


def test_budget_has_one_row_per_kpi_channel_and_month(sample):
    _, _, tables, _ = sample
    budget = tables["raw_finance.budget_monthly"]
    assert set(budget["kpi"]) == {"receita_nova", "contratos_novos", "investimento_midia", "roas", "cac",
                                  "receita_liquida_nova", "lucro_novo", "receita_mensal", "lucro_mensal", "roi"}
    assert not budget.duplicated(["budget_month", "kpi", "business_line", "channel"]).any()


def test_marketing_and_finance_kpis_in_the_benchmark_bands(full):
    sim, _, tables, ledger = full
    mk = marketing_kpis(sim, tables, ledger)
    fin = finance_kpis(sim, tables, tables["raw_finance.payroll_monthly"], ledger)
    assert mk["media_b2c_sobre_receita_paga"] == pytest.approx(0.16, abs=1e-3)     # B13
    assert 5.5 <= mk["roas_total_b2c"] <= 7.0                                       # B13: ~6x
    assert 0.55 <= mk["receita_atribuida_paga"] <= 0.70                             # B14: ~62%
    for channel, target in {"meta_ads": 2.8, "google_search": 6.0, "google_shopping": 5.0,
                            "tiktok_ads": 2.0, "influencers": 1.6, "affiliates": 8.0}.items():
        assert mk[f"roas_{channel}"] == pytest.approx(target, rel=0.02), channel    # B14
    assert 60 <= mk["cac_b2c_brl"] <= 130                                           # B1 context: ~R$ 90
    assert 0.33 <= fin["cmv_sobre_receita_liquida_b2c"] <= 0.37                     # B11: ~35%
    ticket = fin["valor_medio_contrato_brl"]
    assert 0.12 <= fin["cac_b2b_brl"] / ticket <= 0.22                             # B19: ~15% of the contract


def test_same_seed_same_marketing_and_payroll():
    _, _, a, _ = _build(SAMPLE)
    _, _, b, _ = _build(SAMPLE)
    pd.testing.assert_frame_equal(a["raw_shop.orders"], b["raw_shop.orders"])
    pd.testing.assert_frame_equal(a["raw_finance.payroll_monthly"], b["raw_finance.payroll_monthly"])


def test_budget_targets_follow_the_metric_dictionary(full):
    sim, _, tables, _ = full
    orders, budget = tables["raw_shop.orders"], tables["raw_finance.budget_monthly"]
    kept = orders[orders["status"] == "paid"]
    realized = kept.groupby(kept["created_at"].dt.tz_localize(None).dt.to_period("M"))["_net_brl"].sum()
    rows = budget[(budget["kpi"] == "receita_nova") & (budget["business_line"] == "b2c")]
    target = rows.set_index(pd.to_datetime(rows["budget_month"]).dt.to_period("M"))["target_value"].astype(float)
    noise = sim.config["finance"]["budget_target_noise"]
    attainment = realized / target
    assert attainment.between(0.995 / (1 + noise), 1.005 / (1 - noise)).all()
    assert (attainment < 0.9).any() and (attainment >= 1).any()          # some months miss the target, some beat it
    roas = budget[(budget["kpi"] == "roas") & (budget["channel"] == "meta_ads")]["target_value"].astype(float)
    assert roas.nunique() == 1 and 0.92 * 2.8 < roas.iloc[0] < 0.97 * 2.8      # restated without shipping and refunds
