"""Tests of the B2B simulation (step 0.7).

The rules (stage order, contract copies, invoices, carrier lines, legacy portfolio) are checked at
sample scale. The funnel, cycle and cancellation bands use full scale, because the sample has too
few contracts for them. Run with `make test`.
"""

import pandas as pd
import pytest

from generator.b2b import build_b2b, contract_problems
from generator.b2b import kpis as b2b_kpis
from generator.b2b import volume_report as b2b_volume_report
from generator.base import build_base
from generator.core import Sim


@pytest.fixture(scope="module")
def sim():
    return Sim.create()


@pytest.fixture(scope="module")
def base(sim):
    return build_base(sim)


@pytest.fixture(scope="module")
def t(sim, base):
    return build_b2b(sim, base)


@pytest.fixture(scope="module")
def stats(sim, t):
    return b2b_kpis(sim, t)


def _mi(ts):
    ts = pd.Series(pd.to_datetime(ts))
    return ts.dt.year * 12 + ts.dt.month - 1


# ------------------------------------------------------------------ contract and volumes

def test_volumes_match_config(sim, t):
    report = b2b_volume_report(sim, t)
    assert report["ok"].all(), report.to_string(index=False)


def test_tables_follow_the_contract(sim, t):
    assert contract_problems(sim, t) == []


# ------------------------------------------------------------------ funnel

def test_funnel_dates_are_ordered_and_match_the_status(t):
    leads = t["raw_crm.leads"]
    mql, sql = leads["mql_at"], leads["sql_at"]
    conv, disq = leads["converted_at"], leads["disqualified_at"]
    assert (mql.isna() | (mql >= leads["created_at"])).all()
    assert (sql.isna() | (sql >= mql)).all()
    assert (conv.isna() | (conv >= sql)).all()
    assert (disq.isna() | (disq >= leads["created_at"])).all()
    assert not (conv.notna() & disq.notna()).any()
    assert (leads.loc[conv.notna(), "status"] == "converted").all()
    assert (leads.loc[disq.notna(), "status"] == "disqualified").all()
    assert set(leads["status"].unique()) <= {"new", "mql", "sql", "converted", "disqualified"}


def test_every_converted_lead_has_one_deal(t):
    leads, deals = t["raw_crm.leads"], t["raw_crm.deals"]
    converted = leads.loc[leads["converted_at"].notna(), "lead_id"]
    assert set(converted) == set(deals["lead_id"])
    assert deals["lead_id"].is_unique


def test_lead_origins_have_their_campaigns(sim, t):
    leads = t["raw_crm.leads"]
    assert set(leads["lead_source"]) <= set(sim.config["b2b"]["lead_origin_share"])
    paid = leads["lead_source"].isin(["google_search_b2b", "linkedin_ads", "trade_shows"])
    assert leads.loc[paid, "utm_campaign"].notna().all()
    assert leads.loc[~paid, "utm_campaign"].isna().all()
    shows = leads["lead_source"] == "trade_shows"
    assert leads.loc[shows, "utm_campaign"].str.contains("feira_").all()


# ------------------------------------------------------------------ deals and the stage log

def test_deals_close_after_the_meeting_and_end_in_a_final_stage(t):
    deals = t["raw_crm.deals"]
    closed = deals["closed_at"].notna()
    assert (deals.loc[closed, "closed_at"] > deals.loc[closed, "created_at"]).all()
    assert deals.loc[closed, "stage"].isin(["won", "lost"]).all()
    assert deals.loc[~closed, "stage"].isin(["opportunity", "proposal", "negotiation"]).all()
    assert deals.loc[deals["stage"] == "lost", "lost_reason"].notna().all()
    assert deals.loc[deals["stage"] == "won", "lost_reason"].isna().all()


def test_stage_log_chains_and_ends_at_the_deal_stage(t):
    deals, log = t["raw_crm.deals"], t["raw_crm.deal_stage_changes"]
    log = log.sort_values(["deal_id", "changed_at", "change_id"]).reset_index(drop=True)
    previous = log.groupby("deal_id")["to_stage"].shift()
    assert (log["from_stage"].fillna("-") == previous.fillna("-")).all()
    last = log.groupby("deal_id")["to_stage"].last()
    assert (last.reindex(deals["deal_id"]).to_numpy() == deals["stage"].to_numpy()).all()
    assert log.groupby("deal_id").size().reindex(deals["deal_id"]).notna().all()
    first = log.groupby("deal_id").head(1)
    assert (first["to_stage"] == "opportunity").all() and first["from_stage"].isna().all()


def test_deal_amounts_follow_plan_stores_and_discount(sim, t):
    deals = t["raw_crm.deals"]
    fee = {p["plan"]: p["monthly_fee_brl"] for p in sim.config["b2b"]["plans"]}
    expected = deals["_plan"].map(fee) * deals["_store_count"] * (1 - deals["discount_pct"])
    assert (deals["monthly_amount"] - expected).abs().max() < 0.01
    assert deals["term_months"].between(6, 12).all()
    assert deals["discount_pct"].between(0, 0.15).all()


# ------------------------------------------------------------------ contracts and invoices

def test_new_contracts_copy_their_deals(t):
    contracts, deals, accounts = t["raw_billing.contracts"], t["raw_crm.deals"], t["raw_crm.accounts"]
    new = contracts[contracts["deal_id"].notna()].merge(deals, on="deal_id", suffixes=("", "_deal"))
    assert (new["stage"] == "won").all()
    assert (new["_monthly_amount"] - new["monthly_amount"]).abs().max() < 0.01
    assert (new["term_months"] == new["term_months_deal"]).all()
    assert (new["_account_id"] == new["account_id"]).all()
    cnpj = accounts.set_index("account_id")["cnpj"]
    assert (new["cnpj"].to_numpy() == cnpj.reindex(new["_account_id"]).to_numpy()).all()
    signed = pd.to_datetime(new["signed_on"])
    assert (signed == pd.to_datetime(new["closed_at"]).dt.tz_localize(None).dt.normalize()).all()
    assert (new["start_month"] > signed).all() and (new["start_month"].dt.day == 1).all()


def test_contract_totals_and_cancellations_make_sense(t):
    c = t["raw_billing.contracts"]
    assert ((c["total_value"] - c["_monthly_amount"] * c["term_months"]).abs() < 0.02).all()
    canceled = c["canceled_on"].notna()
    assert (c.loc[canceled, "canceled_on"] >= c.loc[canceled, "start_month"]).all()
    end_mi = _mi(c["start_month"]) + c["term_months"]
    assert (_mi(c.loc[canceled, "canceled_on"]) < end_mi[canceled]).all()


def test_legacy_portfolio_is_active_on_the_first_day(sim, t):
    c = t["raw_billing.contracts"]
    legacy = c[c["deal_id"].isna()]
    first_day = (sim.start.year * 12 + sim.start.month - 1)
    start = _mi(legacy["start_month"]).to_numpy()
    last = start + legacy["term_months"].to_numpy() - 1
    assert (start <= first_day).all() and (last >= first_day).all()
    assert (pd.to_datetime(legacy["signed_on"]) < sim.start).all()
    assert (legacy["canceled_on"].isna() | (legacy["canceled_on"] >= sim.start)).all()


def test_invoices_cover_each_active_month_once(sim, t):
    c, inv = t["raw_billing.contracts"], t["raw_billing.invoices"]
    counts = inv.groupby("contract_id").size().reindex(c["contract_id"]).fillna(0).to_numpy()
    start = _mi(c["start_month"]).to_numpy()
    first = pd.Series(start).clip(lower=sim.start.year * 12 + sim.start.month - 1).to_numpy()
    last = pd.Series(start + c["term_months"].to_numpy() - 1).clip(upper=sim.end.year * 12 + sim.end.month - 1)
    canceled = c["canceled_on"].notna().to_numpy()
    cancel_mi = _mi(c["canceled_on"].fillna(pd.Timestamp("2100-01-01"))).to_numpy()
    last = pd.Series(last.to_numpy()).where(~canceled, pd.Series(cancel_mi - 1)).clip(upper=None).to_numpy()
    expected = pd.Series(last - first + 1).clip(lower=0).to_numpy()
    assert (counts == expected).all()
    merged = inv.merge(c[["contract_id", "_monthly_amount"]], on="contract_id")
    assert (merged["amount"] - merged["_monthly_amount"]).abs().max() < 0.01
    assert (pd.to_datetime(inv["competence_month"]).dt.day == 1).all()


def test_each_invoice_has_one_carrier_line_priced_per_box(sim, t):
    inv, c = t["raw_billing.invoices"], t["raw_billing.contracts"]
    freight = t["raw_logistics.freight_charges"]
    b2b = freight[freight["reference"].str.startswith("NF-")].copy()
    assert len(b2b) == len(inv)
    assert set(b2b["reference"]) == {f"NF-{i:06d}" for i in inv["invoice_id"]}
    rate = sim.config["finance"]["shipping_cost_brl"]
    stores = inv.merge(c[["contract_id", "_store_count", "_state"]], on="contract_id")
    stores["reference"] = stores["invoice_id"].map(lambda i: f"NF-{i:06d}")
    m = stores.merge(b2b, on="reference")
    from generator.geo import STATES
    per_box = m["_state"].map(lambda s: rate[STATES[s][1]])
    assert ((m["freight_cost_brl"] - per_box * m["_store_count"]).abs() < 0.01).all()


# ------------------------------------------------------------------ activities and targets

def test_activities_come_after_the_lead_and_by_someone_employed(base, t):
    acts, leads, users = t["raw_crm.activities"], t["raw_crm.leads"], base.tables["raw_crm.users"]
    j = acts.merge(leads[["lead_id", "created_at"]], on="lead_id")
    assert (j["occurred_at"] >= j["created_at"]).all()
    deals = t["raw_crm.deals"].set_index("deal_id")
    with_deal = acts[acts["deal_id"].notna()]
    assert (with_deal["occurred_at"] >= deals.loc[with_deal["deal_id"].astype(int), "created_at"].to_numpy()).all()
    u = users.set_index("user_id")
    hired = u.loc[acts["user_id"], "hired_on"].to_numpy()
    term = u.loc[acts["user_id"], "terminated_on"].to_numpy()
    when = acts["occurred_at"].dt.tz_localize(None).to_numpy()
    assert (hired <= when).all()
    assert (pd.isna(term) | (term > when)).all()


def test_activities_before_mql_do_not_reveal_the_future():
    """With the lead signal switched off, the touches up to MQL must look the same for leads that later advance and
    leads that do not: any difference would be the future leaking into the count."""
    sim = Sim.create()
    signal = sim.config["b2b"]["lead_signal"]
    for key in ("origin", "company_type", "store_count"):
        signal[key] = {k: 1.0 for k in signal[key]}
    for key in ("contact_within_24h", "no_contact_before_mql", "lead_answered"):
        signal[key] = 1.0
    t = build_b2b(sim, build_base(sim))
    leads, deals, acts = t["raw_crm.leads"], t["raw_crm.deals"], t["raw_crm.activities"]
    mql = leads.dropna(subset=["mql_at"])[["lead_id", "mql_at"]]
    joined = acts.merge(mql, on="lead_id")
    before = joined[joined["occurred_at"] <= joined["mql_at"]].groupby("lead_id").size()
    counts = mql["lead_id"].map(before).fillna(0)
    advanced = mql["lead_id"].isin(deals["lead_id"])
    assert 0.9 < counts[advanced].mean() / counts[~advanced].mean() < 1.1


def test_the_lead_signal_changes_who_wins(sim, t):
    leads, deals = t["raw_crm.leads"], t["raw_crm.deals"]
    mql = leads.dropna(subset=["mql_at"])
    won = mql["lead_id"].isin(deals.loc[deals["stage"] == "won", "lead_id"])
    by_origin = won.groupby(mql["lead_source"]).mean()
    assert by_origin["referral"] > 1.7 * by_origin["outbound_sdr"]


def test_sales_targets_cover_each_seller_month_once(sim, t):
    s = t["raw_crm.sales_targets"]
    assert set(s["kpi"]) == {"sqls", "contracts_won", "new_revenue"}
    assert not s.duplicated(["user_id", "target_month", "kpi"]).any()


def test_closer_targets_agree_with_each_other(sim, t):
    """The revenue target counts whole contracts, so per closing it must be close to the average contract value."""
    targets = sim.config["b2b"]["sales_targets"]
    contracts = t["raw_billing.contracts"]
    new = contracts[pd.to_datetime(contracts["signed_on"]) >= sim.start]
    per_closing = targets["closer_new_revenue_brl_per_month"] / targets["closer_contracts_won_per_month"]
    assert 0.8 < per_closing / new["total_value"].astype(float).mean() < 1.2


# ------------------------------------------------------------------ benchmarks (full scale)

def test_funnel_follows_b16(sim, stats):
    f = sim.config["b2b"]["funnel_conversion"]
    assert abs(stats["lead_para_mql"] - f["lead_to_mql"]) < 0.01
    assert abs(stats["mql_para_sql"] - f["mql_to_sql"]) < 0.02
    assert abs(stats["sql_para_oportunidade"] - f["sql_to_opportunity"]) < 0.02
    assert abs(stats["oportunidade_para_ganho"] - f["opportunity_to_won"]) < 0.02


def test_won_contracts_are_in_the_premise_range(stats):
    assert 1000 <= stats["contratos_novos"] <= 1500


def test_sales_cycle_follows_b17(stats):
    assert 25 <= stats["ciclo_mediana_dias"] <= 35
    assert 65 <= stats["ciclo_p90_dias"] <= 85


def test_early_cancellation_follows_b18(stats):
    assert 0.12 <= stats["cancelamento_antecipado"] <= 0.25


def test_same_seed_same_b2b_tables():
    small = Sim.create(scale=0.05)
    a = build_b2b(small, build_base(small))
    other = Sim.create(scale=0.05)
    b = build_b2b(other, build_base(other))
    pd.testing.assert_frame_equal(a["raw_crm.deals"], b["raw_crm.deals"])
    pd.testing.assert_frame_equal(a["raw_billing.invoices"], b["raw_billing.invoices"])
