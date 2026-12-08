"""Marketing (step 0.8): media spend by platform, UTM attribution and the cost of trade shows.

B2C media is 16% of the paid revenue of each month (B13), split by channel (B14). Each day's share
follows the demand index. Every paid channel then takes the orders it "brought" until its attributed
revenue reaches spend x ROAS, so the paid channels explain about 62% of the revenue and the rest
comes from the unpaid origins. B2B media is 5% of the new contract value of each month (B15). Trade
shows take a fixed share of it, on their event days.

Amounts are in BRL inside this module. USD campaigns are converted on output with the sell PTAX of
the day (K7); revenue is read from the BRL columns of the orders (`_total_brl`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from generator.core import Sim, check_frame
from generator.real_data import rate_on

PAID_STATUS = ("paid", "refunded")
ATTRIBUTION_ORDER = ["meta_ads", "google_search", "google_shopping", "tiktok_ads", "influencers", "affiliates"]
DAILY_B2C = ["meta_ads", "google_search", "google_shopping", "tiktok_ads"]
DAILY_B2B = ["google_search_b2b", "linkedin_ads"]
GOOGLE_CHANNELS = ["google_search", "google_shopping", "google_search_b2b"]

CONTRACT_TABLES = [
    "raw_ads.meta_ads_daily", "raw_ads.google_ads_daily", "raw_ads.tiktok_ads_daily",
    "raw_ads.linkedin_ads_daily", "raw_ads.influencer_payments", "raw_ads.affiliate_commissions",
    "raw_ads.trade_show_costs",
]


# --------------------------------------------------------------------------- helpers

def _naive(s: pd.Series) -> pd.Series:
    """Datetimes without time zone, keeping the local (Brasília) wall time."""
    s = pd.to_datetime(s)
    return s.dt.tz_localize(None) if s.dt.tz is not None else s


def _month_index(sim: Sim, dates: pd.Series) -> np.ndarray:
    """0 for the first month of the period, 1 for the second, and so on."""
    return ((dates.dt.year - sim.start.year) * 12 + dates.dt.month - sim.start.month).to_numpy()


def period_contracts(sim: Sim, contracts: pd.DataFrame) -> pd.DataFrame:
    """Contracts signed inside the period. The legacy portfolio (signed before it) is not new revenue."""
    signed = _naive(contracts["signed_on"])
    return contracts[(signed >= sim.start) & (signed <= sim.end)]


def _active(sim: Sim, campaigns: pd.DataFrame, days: pd.DatetimeIndex) -> np.ndarray:
    """Campaign x day matrix: True where the campaign runs on that day."""
    d = days.to_numpy().astype("datetime64[D]")
    start = _naive(campaigns["start_date"]).to_numpy().astype("datetime64[D]")
    end = _naive(campaigns["end_date"]).fillna(sim.end + pd.Timedelta(days=400)).to_numpy().astype("datetime64[D]")
    return (d[None, :] >= start[:, None]) & (d[None, :] <= end[:, None])


def _allocate(sim: Sim, campaigns: pd.DataFrame, budget: dict[str, np.ndarray], weights: np.ndarray,
              days: pd.DatetimeIndex) -> pd.DataFrame:
    """Daily spend of each campaign: the month budget of its channel, spread by weights over the
    days and then shared by the campaigns of the channel that run that day."""
    month_of_day = _month_index(sim, pd.Series(days))
    month_weight = np.bincount(month_of_day, weights=weights)
    share = weights / month_weight[month_of_day]
    parts = []
    for channel, month_budget in budget.items():
        cs = campaigns[campaigns["channel"] == channel].reset_index(drop=True)
        active = _active(sim, cs, days)
        n_active = active.sum(axis=0)
        day_spend = month_budget[month_of_day] * share
        per_campaign = np.divide(day_spend, n_active, out=np.zeros(len(days)), where=n_active > 0)
        spend = active * per_campaign[None, :]
        ci, di = np.nonzero(spend > 0)
        parts.append(pd.DataFrame({
            "campaign_name": cs["campaign_name"].to_numpy()[ci],
            "date": days[di],
            "spend_brl": spend[ci, di],
        }))
    return pd.concat(parts, ignore_index=True)


# --------------------------------------------------------------------------- budgets

def _budgets(sim: Sim, orders: pd.DataFrame, contracts: pd.DataFrame) -> tuple[dict, dict]:
    """Monthly media budget (BRL) of each channel, for B2C and B2B."""
    mk = sim.config["marketing"]
    n_months = len(pd.date_range(sim.start, sim.end, freq="MS"))
    paid = orders[orders["status"].isin(PAID_STATUS)]
    paid_rev = np.bincount(_month_index(sim, _naive(paid["created_at"])), weights=paid["_total_brl"].to_numpy(float),
                           minlength=n_months)
    b2c_media = paid_rev * mk["b2c_media_pct_of_revenue"]
    b2c = {c: b2c_media * mk["channels"][c]["budget_share"] for c in ATTRIBUTION_ORDER}

    new = period_contracts(sim, contracts)
    new_rev = np.bincount(_month_index(sim, _naive(new["signed_on"])), weights=new["total_value"].to_numpy(float),
                          minlength=n_months)
    b2b_media = new_rev * mk["b2b_media_pct_of_new_revenue"]
    b2b = {c: b2b_media * mk["channels"][c]["budget_share"] for c in DAILY_B2B + ["trade_shows"]}
    return b2c, b2b


# --------------------------------------------------------------------------- attribution

def _attribute(sim: Sim, rng: np.random.Generator, orders: pd.DataFrame, campaigns: pd.DataFrame,
               days: pd.DatetimeIndex, budget: dict[str, np.ndarray]):
    """Which paid campaign brought each paid order. Each channel takes orders of each month until its
    attributed revenue reaches spend x ROAS; a campaign only takes orders placed while it runs."""
    mk = sim.config["marketing"]
    n = len(orders)
    status = orders["status"].to_numpy()
    total = orders["_total_brl"].to_numpy(float)
    br = (orders["currency"] == "BRL").to_numpy()
    day = (_naive(orders["created_at"]).dt.normalize() - days[0]).dt.days.to_numpy()
    month = _month_index(sim, _naive(orders["created_at"]))
    paid = np.isin(status, PAID_STATUS)

    campaign = np.full(n, None, dtype=object)
    channel = np.full(n, None, dtype=object)
    per_channel = {}
    for ch in ATTRIBUTION_ORDER:
        cs = campaigns[campaigns["channel"] == ch].reset_index(drop=True)
        per_channel[ch] = (cs["campaign_name"].to_numpy(), _active(sim, cs, days), (cs["_market"] == "br").to_numpy())

    for mi in range(len(budget["meta_ads"])):
        pool = rng.permutation(np.nonzero(paid & (month == mi))[0])
        for ch in ATTRIBUTION_ORDER:
            quota = budget[ch][mi] * mk["channels"][ch]["roas"]
            names, active, is_br_campaign = per_channel[ch]
            acc = 0.0
            for o in pool:
                if acc >= quota:
                    break
                if channel[o] is not None:
                    continue
                cand = np.nonzero(active[:, day[o]] & (is_br_campaign == br[o]))[0]
                if cand.size == 0:
                    continue
                k = cand[rng.integers(cand.size)]
                campaign[o] = names[k]
                channel[o] = ch
                acc += total[o]
    return campaign, channel, per_channel


def _utm_for_orders(sim: Sim, rng: np.random.Generator, channel: np.ndarray):
    """UTM source and medium of each order: the paid channel's, or one of the unpaid origins."""
    mk = sim.config["marketing"]
    n = len(channel)
    source = np.full(n, None, dtype=object)
    medium = np.full(n, None, dtype=object)
    for ch in ATTRIBUTION_ORDER:
        sel = channel == ch
        source[sel], medium[sel] = mk["utm"][ch][0], mk["utm"][ch][1]

    unpaid_cfg = mk["unpaid_origin_utm"]
    origins = list(unpaid_cfg)
    p = np.array([unpaid_cfg[o]["share"] for o in origins], dtype=float)
    p = p / p.sum()
    unpaid = np.nonzero(np.array([c is None for c in channel]))[0]
    pick = rng.choice(len(origins), size=unpaid.size, p=p)
    for k, origin in enumerate(origins):
        sel = unpaid[pick == k]
        source[sel] = unpaid_cfg[origin]["source"]
        medium[sel] = unpaid_cfg[origin]["medium"]
    return source, medium


# --------------------------------------------------------------------------- the build

def build_marketing(sim: Sim, base, b2c: dict, b2b: dict) -> dict[str, pd.DataFrame]:
    """Marketing tables. Returns the new tables and raw_shop.orders with its UTM columns filled.
    The inputs are not changed."""
    mk = sim.config["marketing"]
    rng = sim.rng("marketing")
    days = pd.date_range(sim.start, sim.end, freq="D")
    months = pd.date_range(sim.start, sim.end, freq="MS")
    campaigns = base.tables["raw_ads.campaigns"]
    orders = b2c["raw_shop.orders"].copy()
    contracts = b2b["raw_billing.contracts"]

    budget_b2c, budget_b2b = _budgets(sim, orders, contracts)

    # ---- B2C: daily spend by platform, weighted by the demand index
    calendar = base.calendar.set_index("date")["demand_index"]
    demand = calendar.reindex(days).to_numpy(float)
    daily_b2c = _allocate(sim, campaigns, {c: budget_b2c[c] for c in DAILY_B2C}, demand, days)

    # ---- B2B: daily spend, evenly spread over each month
    daily_b2b = _allocate(sim, campaigns, {c: budget_b2b[c] for c in DAILY_B2B}, np.ones(len(days)), days)

    # ---- attribution of the B2C orders (paid channels take the orders they brought)
    campaign, channel, per_channel = _attribute(sim, rng, orders, campaigns, days, budget_b2c)
    source, medium = _utm_for_orders(sim, rng, channel)
    orders["utm_source"] = source
    orders["utm_medium"] = medium
    orders["utm_campaign"] = campaign

    # ---- influencers: monthly payments, each on a day when an influencer campaign runs
    influencer_rows = []
    names, active, _ = per_channel["influencers"]
    n_pay = mk["influencer_payments_per_month"]
    for mi, month in enumerate(months):
        month_days = np.nonzero(_month_index(sim, pd.Series(days)) == mi)[0]
        amounts = budget_b2c["influencers"][mi] * rng.dirichlet(np.full(n_pay, 2.0))
        for amount in amounts:
            d = month_days[rng.integers(month_days.size)]
            cand = np.nonzero(active[:, d])[0]
            influencer_rows.append({"campaign_name": names[cand[rng.integers(cand.size)]],
                                    "paid_on": days[d], "amount_brl": round(float(amount), 2)})
    influencers = pd.DataFrame(influencer_rows)
    influencers.insert(0, "payment_id", np.arange(1, len(influencers) + 1))

    # ---- affiliates: commission of each attributed order, so that the commissions add up to the spend
    aff = np.nonzero(channel == "affiliates")[0]
    month_of_order = _month_index(sim, _naive(orders["created_at"]))
    total = orders["_total_brl"].to_numpy(float)
    aff_sales = np.bincount(month_of_order[aff], weights=total[aff], minlength=len(months))
    rate = np.divide(budget_b2c["affiliates"], aff_sales, out=np.zeros(len(months)), where=aff_sales > 0)
    affiliates = pd.DataFrame({
        "commission_id": np.arange(1, aff.size + 1),
        "order_id": orders["order_id"].to_numpy()[aff],
        "campaign_name": campaign[aff],
        "sale_date": _naive(orders["created_at"]).dt.normalize().to_numpy()[aff],
        "sale_amount_brl": total[aff],
        "commission_brl": np.round(total[aff] * rate[month_of_order[aff]], 2),
        "status": np.where(orders["status"].to_numpy()[aff] == "refunded", "reversed", "approved"),
    })

    # ---- trade shows: a share of the B2B media, split by event days; the cost lands on the first day
    shows = mk["trade_shows"]
    trade_total = budget_b2b["trade_shows"].sum()
    show_days = np.array([s["days"] for s in shows], dtype=float)
    trade_names = campaigns[campaigns["channel"] == "trade_shows"]["campaign_name"].to_numpy()
    trade = pd.DataFrame({
        "event_id": np.arange(1, len(shows) + 1),
        "campaign_name": trade_names,
        "event_date": [pd.Timestamp(s["start"]) for s in shows],
        "cost_brl": np.round(trade_total * show_days / show_days.sum(), 2),
    })

    # ---- platform reports, in the platform's own format and currency
    currency = campaigns.set_index("campaign_name")["_currency"]
    daily = pd.concat([daily_b2c, daily_b2b], ignore_index=True)
    daily["channel"] = daily["campaign_name"].map(campaigns.set_index("campaign_name")["channel"])
    daily["currency"] = daily["campaign_name"].map(currency)
    daily["spend"] = daily["spend_brl"] / rate_on(daily["currency"].to_numpy(), daily["date"].to_numpy(), "sell_rate")
    daily = daily.sort_values(["date", "campaign_name"], kind="stable").reset_index(drop=True)

    def platform(channels):
        return daily[daily["channel"].isin(channels)]

    meta = platform(["meta_ads"])
    google = platform(GOOGLE_CHANNELS)
    tiktok = platform(["tiktok_ads"])
    linkedin = platform(["linkedin_ads"])
    return {
        "raw_ads.meta_ads_daily": pd.DataFrame({
            "date_start": meta["date"].to_numpy(), "campaign_name": meta["campaign_name"].to_numpy(),
            "account_currency": meta["currency"].to_numpy(), "spend": meta["spend"].round(2).to_numpy()}),
        "raw_ads.google_ads_daily": pd.DataFrame({
            "segments_date": google["date"].to_numpy(), "campaign_name": google["campaign_name"].to_numpy(),
            "customer_currency_code": google["currency"].to_numpy(),
            "metrics_cost_micros": np.round(google["spend"].to_numpy() * 1_000_000).astype("int64")}),
        "raw_ads.tiktok_ads_daily": pd.DataFrame({
            "stat_time_day": tiktok["date"].to_numpy(), "campaign_name": tiktok["campaign_name"].to_numpy(),
            "spend": tiktok["spend"].round(2).to_numpy()}),
        "raw_ads.linkedin_ads_daily": pd.DataFrame({
            "date_range_start": linkedin["date"].to_numpy(), "campaign_name": linkedin["campaign_name"].to_numpy(),
            "cost_in_usd": (linkedin["spend_brl"].to_numpy()
                            / rate_on(np.full(len(linkedin), "USD"), linkedin["date"].to_numpy(), "sell_rate")).round(2)}),
        "raw_ads.influencer_payments": influencers,
        "raw_ads.affiliate_commissions": affiliates,
        "raw_ads.trade_show_costs": trade,
        "raw_shop.orders": orders,
    }


# --------------------------------------------------------------------------- one ledger for the rest

def spend_ledger(sim: Sim, campaigns: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Every real spend in BRL, one row per campaign and day, with its channel. It reads the platform
    reports (not the internal budgets), so it checks what was delivered."""
    channel = campaigns.set_index("campaign_name")["channel"]
    meta, google = tables["raw_ads.meta_ads_daily"], tables["raw_ads.google_ads_daily"]
    tiktok, linkedin = tables["raw_ads.tiktok_ads_daily"], tables["raw_ads.linkedin_ads_daily"]
    parts = [
        pd.DataFrame({"campaign_name": meta["campaign_name"], "date": meta["date_start"],
                      "spend_brl": meta["spend"] * rate_on(meta["account_currency"].to_numpy(), meta["date_start"].to_numpy(), "sell_rate")}),
        pd.DataFrame({"campaign_name": google["campaign_name"], "date": google["segments_date"],
                      "spend_brl": google["metrics_cost_micros"] / 1_000_000
                      * rate_on(google["customer_currency_code"].to_numpy(), google["segments_date"].to_numpy(), "sell_rate")}),
        pd.DataFrame({"campaign_name": tiktok["campaign_name"], "date": tiktok["stat_time_day"],
                      "spend_brl": tiktok["spend"]}),
        pd.DataFrame({"campaign_name": linkedin["campaign_name"], "date": linkedin["date_range_start"],
                      "spend_brl": linkedin["cost_in_usd"] * rate_on(np.full(len(linkedin), "USD"), linkedin["date_range_start"].to_numpy(), "sell_rate")}),
        pd.DataFrame({"campaign_name": tables["raw_ads.influencer_payments"]["campaign_name"],
                      "date": tables["raw_ads.influencer_payments"]["paid_on"],
                      "spend_brl": tables["raw_ads.influencer_payments"]["amount_brl"]}),
        pd.DataFrame({"campaign_name": tables["raw_ads.affiliate_commissions"]["campaign_name"],
                      "date": tables["raw_ads.affiliate_commissions"]["sale_date"],
                      "spend_brl": tables["raw_ads.affiliate_commissions"]["commission_brl"]}),
        pd.DataFrame({"campaign_name": tables["raw_ads.trade_show_costs"]["campaign_name"],
                      "date": tables["raw_ads.trade_show_costs"]["event_date"],
                      "spend_brl": tables["raw_ads.trade_show_costs"]["cost_brl"]}),
    ]
    ledger = pd.concat(parts, ignore_index=True)
    ledger["date"] = _naive(ledger["date"])
    ledger["channel"] = ledger["campaign_name"].map(channel)
    return ledger


# --------------------------------------------------------------------------- checks and benchmarks

def contract_problems(sim: Sim, tables: dict[str, pd.DataFrame]) -> list[str]:
    problems = []
    for name in CONTRACT_TABLES:
        problems += check_frame(sim.contract, name, tables[name])
    return problems


def first_purchases(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """The first paid order of each customer who signed up in the period: the denominator of the B2C CAC."""
    orders, customers = tables["raw_shop.orders"], tables["raw_shop.customers"]
    new_ids = customers.loc[customers["_is_new"], "customer_id"]
    paid = orders[orders["status"].isin(PAID_STATUS) & orders["customer_id"].isin(new_ids)]
    return paid.sort_values("created_at").drop_duplicates("customer_id")


def kpis(sim: Sim, tables: dict[str, pd.DataFrame], ledger: pd.DataFrame) -> dict[str, float]:
    """B13 to B15 of 0.8, measured on the output tables. `tables` holds the B2C and B2B outputs too."""
    orders = tables["raw_shop.orders"]
    paid = orders[orders["status"].isin(PAID_STATUS)]
    paid_rev = float(paid["_total_brl"].sum())
    b2c_spend = float(ledger.loc[ledger["channel"].isin(ATTRIBUTION_ORDER), "spend_brl"].sum())
    b2b_spend = float(ledger.loc[ledger["channel"].isin(DAILY_B2B + ["trade_shows"]), "spend_brl"].sum())
    attributed = paid[paid["utm_campaign"].notna()]
    new_rev = float(period_contracts(sim, tables["raw_billing.contracts"])["total_value"].sum())
    out = {
        "media_b2c_sobre_receita_paga": round(b2c_spend / paid_rev, 4),
        "roas_total_b2c": round(paid_rev / b2c_spend, 2),
        "receita_atribuida_paga": round(float(attributed["_total_brl"].sum()) / paid_rev, 4),
        "cac_b2c_brl": round(b2c_spend / len(first_purchases(tables)), 2),
        "media_b2b_brl": round(b2b_spend, 2),
    }
    campaign_channel = ledger.drop_duplicates("campaign_name").set_index("campaign_name")["channel"]
    attributed_by_channel = attributed.assign(channel=attributed["utm_campaign"].map(campaign_channel))
    for ch in ATTRIBUTION_ORDER:
        spend = float(ledger.loc[ledger["channel"] == ch, "spend_brl"].sum())
        sales = float(attributed_by_channel.loc[attributed_by_channel["channel"] == ch, "_total_brl"].sum())
        out[f"roas_{ch}"] = round(sales / spend, 2) if spend else float("nan")
    if new_rev:
        out["media_b2b_sobre_receita_nova"] = round(b2b_spend / new_rev, 4)
    return out
