"""Step 0.5: base of the simulator.

Builds what every later step leans on:

- calendar: one row per day, with the B2C demand index (day of week, national
  holidays, strong retail dates, monthly seasonality), the business-day flag and the
  banking-day flag (no Carnaval or Corpus Christi, when the Banco Central publishes no PTAX);
- catalogs: the 40 B2C products, the 3 B2B plans and the unit cost of each one per month;
- entities: the commercial team (CRM users), the campaign registry, and the pools of
  B2C customers, B2B leads and legacy B2B accounts.

The pools carry who each person or store is (name, e-mail, state, CNPJ...). When things
happen to them (a new customer's signup, a lead's funnel dates) is filled by the B2C
step (0.6) and the B2B step (0.7). Those columns are listed in PENDING.

Usage:
    from generator.core import Sim
    from generator.base import build_base
    base = build_base(Sim.create(scale=0.05))
    base.tables["raw_shop.customers"].head()
"""

from __future__ import annotations

from dataclasses import dataclass

import holidays
import numpy as np
import pandas as pd

from generator.core import B2C_HOUR_WEIGHTS, TZ, Sim, check_frame, random_dates, random_timestamps
from generator.geo import STATES
from generator.identity import ascii_slug, cnpjs, person_names, personal_emails, store_emails
from generator.real_data import ptax_for_period, ptax_problems

BANK_CLOSED = ("Carnaval", "Corpus Christi")     # optional holidays on which the PTAX is not published
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

# B2B work happens in business hours (index 0 = midnight).
B2B_HOUR_WEIGHTS = np.array([0, 0, 0, 0, 0, 0, 0, 0.2, 0.8, 1.0, 1.0, 1.0,
                             0.6, 0.8, 1.0, 1.0, 1.0, 0.9, 0.5, 0.2, 0, 0, 0, 0], dtype=float)

# Core products were launched in past years; only the two launches of the period have a date in the config.
CATALOG_SINCE = pd.Timestamp("2021-01-01")

PLAN_CODES = {"essencial": "B2B-ESS", "vitrine": "B2B-VIT", "premium": "B2B-PRE"}

# Contract columns that later steps fill in. They may be missing or empty after the base.
PENDING = {
    "raw_shop.customers": ("created_at",),     # new customers: the 0.6 sets it at the first order
    "raw_crm.leads": ("created_at", "lead_source", "utm_campaign", "owner_user_id", "status",
                      "mql_at", "sql_at", "converted_at", "disqualified_at"),
}


@dataclass
class Base:
    calendar: pd.DataFrame
    tables: dict[str, pd.DataFrame]   # key: "schema.table", columns as in the contract (+ internal "_" columns)


# --------------------------------------------------------------------------- calendar

def _strong_date_factors(dates: pd.Series, strong_dates: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Multiplier and name of the strong date that touches each day (the larger one wins).

    Shape of one strong date: from `start` the demand ramps up to `lift` on the peak
    (date - lead_days), then falls back toward 1.0 until the date itself.
    """
    factor = np.ones(len(dates))
    name = np.full(len(dates), None, dtype=object)
    for s in strong_dates:
        date = pd.Timestamp(s["date"])
        peak = date - pd.Timedelta(days=s["lead_days"])
        start = peak - pd.Timedelta(days=s["run_up_days"])
        lift = s["lift"]
        f = np.ones(len(dates))
        since_start = (dates - start).dt.days.to_numpy()
        after_peak = (dates - peak).dt.days.to_numpy()
        rising = (since_start >= 0) & (after_peak <= 0)
        f[rising] = 1 + (lift - 1) * (since_start[rising] + 1) / (s["run_up_days"] + 1)
        falling = (after_peak > 0) & ((dates <= date).to_numpy())
        f[falling] = lift - (lift - 1) * after_peak[falling] / ((date - peak).days + 1)
        wins = f > factor
        factor = np.where(wins, f, factor)
        name = np.where(wins, s["name"], name)
    return factor, name


def build_calendar(sim: Sim) -> pd.DataFrame:
    cfg = sim.config["b2c"]
    cal = pd.DataFrame({"date": pd.date_range(sim.start, sim.end, freq="D")})
    cal["weekday"] = cal["date"].dt.day_of_week
    cal["month"] = cal["date"].dt.to_period("M").dt.to_timestamp()

    national = holidays.Brazil(years=sorted(set(cal["date"].dt.year)))
    cal["holiday"] = [national.get(d) for d in cal["date"].dt.date]
    cal["is_holiday"] = cal["holiday"].notna()
    cal["is_business_day"] = (cal["weekday"] < 5) & ~cal["is_holiday"]
    # The Banco Central also closes on the optional Carnaval and Corpus Christi days: no PTAX is published.
    optional = holidays.Brazil(years=sorted(set(cal["date"].dt.year)), categories=("optional",))
    closed = {pd.Timestamp(d) for d, name in optional.items() if name in BANK_CLOSED}
    cal["is_banking_day"] = cal["is_business_day"] & ~cal["date"].isin(closed)

    weekday_w = np.array([cfg["weekday_weights"][d] for d in WEEKDAYS])
    cal["weekday_factor"] = weekday_w[cal["weekday"]]
    cal["holiday_factor"] = np.where(cal["is_holiday"], cfg["holiday_factor"], 1.0)
    cal["strong_factor"], cal["strong_date"] = _strong_date_factors(cal["date"], cfg["strong_dates"])

    season = np.array([cfg["seasonality_monthly"][m] for m in MONTHS])
    season = season / season.mean()                                    # mean of the 12 months = 1.0
    cal["season_factor"] = season[cal["date"].dt.month - 1]

    # The daily factors only move demand between the days of a month: the month's mean
    # stays equal to its seasonality weight.
    shape = cal["weekday_factor"] * cal["holiday_factor"] * cal["strong_factor"]
    cal["demand_index"] = cal["season_factor"] * shape / shape.groupby(cal["month"]).transform("mean")
    return cal


# --------------------------------------------------------------------------- catalogs

def build_products(sim: Sim) -> pd.DataFrame:
    rng = sim.rng("base.products")
    raw = pd.DataFrame(sim.config["b2c"]["products"])
    past_launch = random_dates(rng, CATALOG_SINCE, sim.start - pd.Timedelta(days=180), len(raw))
    launch = pd.to_datetime(raw["launch_date"]) if "launch_date" in raw else pd.Series(pd.NaT, index=raw.index)
    return pd.DataFrame({
        "product_id": np.arange(1, len(raw) + 1),
        "sku": raw["sku"],
        "product_name": raw["name"],
        "category": raw["category"],
        "list_price_brl": raw["list_price_brl"].astype(float),
        "launched_on": launch.fillna(past_launch),
        "_role": raw["role"],
        "_weight": raw.get("weight"),
        "_gender": raw["gender"],
        "_size_ml": raw["size_ml"],
    })


def build_b2b_products(sim: Sim) -> pd.DataFrame:
    plans = pd.DataFrame(sim.config["b2b"]["plans"])
    return pd.DataFrame({
        "product_id": np.arange(1, len(plans) + 1),
        "product_code": plans["plan"].map(PLAN_CODES),
        "product_name": plans["plan"].str.capitalize(),
        "list_monthly_price": plans["monthly_fee_brl"].astype(float),   # the export writes it as text (0.11)
    })


def build_product_costs(sim: Sim, products: pd.DataFrame, b2b_products: pd.DataFrame) -> pd.DataFrame:
    """Unit cost of each product in each month: a base cost that creeps up every month."""
    rng = sim.rng("base.product_costs")
    fin = sim.config["finance"]
    spread = fin["unit_cost_sku_spread"]
    b2c_base = (products["list_price_brl"] * products["category"].map(fin["unit_cost_pct_of_list"])
                * rng.uniform(1 - spread, 1 + spread, size=len(products)))
    b2b_base = b2b_products["list_monthly_price"] * sim.config["b2b"]["box_cost_pct_of_fee"]
    base = pd.DataFrame({
        "product_code": pd.concat([products["sku"], b2b_products["product_code"]], ignore_index=True),
        "base_cost": pd.concat([b2c_base, b2b_base], ignore_index=True),
        "_business": ["b2c"] * len(products) + ["b2b"] * len(b2b_products),
    })
    months = pd.DataFrame({"cost_month": pd.date_range(sim.start, sim.end, freq="MS")})
    months["_m"] = np.arange(len(months))
    costs = base.merge(months, how="cross")
    costs["unit_cost_brl"] = (costs["base_cost"] * (1 + fin["monthly_cost_drift"]) ** costs["_m"]).round(2)
    return costs[["product_code", "cost_month", "unit_cost_brl", "_business"]]


# --------------------------------------------------------------------------- team

def build_users(sim: Sim) -> pd.DataFrame:
    """CRM users: the commercial team, plus the replacements of whoever leaves."""
    rng = sim.rng("base.users")
    team = sim.config["team"]
    roles = (["sales_manager"] * team["commercial"]["sales_manager"]
             + list(rng.permutation(["closer"] * team["commercial"]["closer"] + ["sdr"] * team["commercial"]["sdr"])))
    hired = random_dates(rng, pd.Timestamp(team["hired_since"]), sim.start - pd.Timedelta(days=30), len(roles))
    users = pd.DataFrame({"role": roles, "hired_on": hired.sort_values().to_numpy(), "terminated_on": pd.NaT})

    for leave in team["turnover"]:
        leaves_on = pd.Timestamp(leave["leaves_on"])
        candidates = users.index[(users["role"] == leave["role"]) & users["terminated_on"].isna()
                                 & (users["hired_on"] < leaves_on)]
        who = rng.choice(candidates)
        users.loc[who, "terminated_on"] = leaves_on
        replacement_start = (leaves_on + pd.offsets.MonthBegin(1)).normalize()
        users.loc[len(users)] = {"role": leave["role"], "hired_on": replacement_start, "terminated_on": pd.NaT}

    users = users.sort_values("hired_on", kind="stable").reset_index(drop=True)
    numbers = np.sort(rng.choice(np.arange(1000, 10000), size=len(users), replace=False))
    names = person_names(rng, np.full(len(users), "BR"))
    return pd.DataFrame({
        "user_id": np.arange(1, len(users) + 1),
        "employee_id": [f"MAT-{n}" for n in numbers],
        "full_name": names["full"],
        "role": users["role"],
        "hired_on": pd.to_datetime(users["hired_on"]),
        "terminated_on": pd.to_datetime(users["terminated_on"]),
    })


# --------------------------------------------------------------------------- campaigns

def build_campaigns(sim: Sim, products: pd.DataFrame) -> pd.DataFrame:
    """Campaign registry. The name follows <business>_<channel>_<theme> and is the UTM value."""
    mk = sim.config["marketing"]
    plan = mk["campaign_plan"]
    rows = []

    def add(channel: str, theme: str, start, end, kind: str) -> None:
        business = mk["channels"][channel]["business"]
        market = "us" if theme.endswith("_us") else "eu" if theme.endswith("_eu") else (
            "intl" if theme.startswith("intl") else "br")
        usd = market != "br" or channel in plan["usd_billed_channels"]
        rows.append({
            "campaign_name": f"{business}_{channel.removesuffix('_b2b')}_{theme}",
            "channel": channel,
            "business_line": business,
            "start_date": pd.Timestamp(start),
            "end_date": pd.Timestamp(end) if end is not None else pd.NaT,
            "_market": market,
            "_currency": "USD" if usd else "BRL",
            "_kind": kind,
        })

    for channel, themes in plan["always_on"].items():
        for theme in themes:
            add(channel, theme, plan["always_on_since"], None, "always_on")

    for s in sim.config["b2c"]["strong_dates"]:
        date = pd.Timestamp(s["date"])
        start = date - pd.Timedelta(days=s["lead_days"] + s["run_up_days"] + 3)
        for channel in plan["seasonal_channels"]:
            add(channel, f"{s['name']}_{date.year}", start, date, "seasonal")

    launches = products[products["_role"] == "launch"]
    for _, p in launches.iterrows():
        theme = "launch_" + ascii_slug(pd.Series([p["product_name"].replace(" ", "_")]), keep="_").iloc[0]
        for channel in plan["launch_channels"]:
            add(channel, theme, p["launched_on"] - pd.Timedelta(days=7), p["launched_on"] + pd.Timedelta(days=41), "launch")

    if plan["influencers_monthly"]:
        for month in pd.date_range(sim.start, sim.end, freq="MS"):
            add("influencers", month.strftime("%Y_%m"), month, month + pd.offsets.MonthEnd(0), "influencer_month")

    for item in plan["b2b_seasonal"]:
        start = pd.Timestamp(item["start"])
        for channel in item["channels"]:
            add(channel, f"{item['theme']}_{start.year}", start, item["end"], "b2b_seasonal")

    for show in mk["trade_shows"]:
        start = pd.Timestamp(show["start"])
        add("trade_shows", f"{show['theme']}_{start.year}", start, start + pd.Timedelta(days=show["days"] - 1), "trade_show")

    return pd.DataFrame(rows)


def expected_campaigns(sim: Sim) -> int:
    plan = sim.config["marketing"]["campaign_plan"]
    n_launch = sum(1 for p in sim.config["b2c"]["products"] if p.get("role") == "launch")
    n_months = len(pd.date_range(sim.start, sim.end, freq="MS"))
    return (sum(len(t) for t in plan["always_on"].values())
            + len(plan["seasonal_channels"]) * len(sim.config["b2c"]["strong_dates"])
            + len(plan["launch_channels"]) * n_launch
            + (n_months if plan["influencers_monthly"] else 0)
            + sum(len(item["channels"]) for item in plan["b2b_seasonal"])
            + len(sim.config["marketing"]["trade_shows"]))


# --------------------------------------------------------------------------- pools

def _br_states(sim: Sim, rng: np.random.Generator, n: int) -> np.ndarray:
    weights = sim.config["geography"]["br_state_weights"]
    ufs = np.array(list(weights))
    assert set(ufs) == set(STATES), "br_state_weights must list the 27 states"
    p = np.array(list(weights.values()), dtype=float)
    return rng.choice(ufs, size=n, p=p / p.sum())


def _weighted(rng: np.random.Generator, options: dict, n: int) -> np.ndarray:
    keys = np.array(list(options))
    p = np.array(list(options.values()), dtype=float)
    return rng.choice(keys, size=n, p=p / p.sum())


def build_customers(sim: Sim) -> pd.DataFrame:
    """B2C customers: those from before the period, then the new ones (signup filled in 0.6)."""
    rng = sim.rng("base.customers")
    vol = sim.config["volumes"]
    b2c = sim.config["b2c"]
    n_prior, n_new = sim.scaled(vol["b2c_prior_customers"]), sim.scaled(vol["b2c_new_customers"])
    n = n_prior + n_new

    intl = b2c["international"]
    countries = {"BR": 1 - intl["order_share"]}
    countries.update({c["iso2"]: intl["order_share"] * c["share"] for c in intl["countries"]})
    country = _weighted(rng, countries, n)
    state = np.where(country == "BR", _br_states(sim, rng, n), None)

    names = person_names(rng, country)
    email = personal_emails(rng, names)

    prior_signup = random_timestamps(rng, pd.Timestamp(b2c["prior_customers_since"]),
                                     sim.start - pd.Timedelta(days=1), n_prior, B2C_HOUR_WEIGHTS)
    created_at = pd.concat([prior_signup.sort_values(),
                            pd.Series(pd.NaT, index=range(n_new), dtype=f"datetime64[ns, {TZ}]")],
                           ignore_index=True)
    return pd.DataFrame({
        "customer_id": np.arange(1, n + 1),
        "email": email.to_numpy(),
        "full_name": names["full"].to_numpy(),
        "created_at": created_at,
        "country_code": country,
        "state": state,
        "_is_new": np.arange(n) >= n_prior,
    })


def build_leads(sim: Sim, cnpj_pool: np.ndarray) -> pd.DataFrame:
    """B2B leads: who the store and the contact are. The funnel (dates, owner, status) comes in 0.7."""
    rng = sim.rng("base.leads")
    b2b = sim.config["b2b"]
    n = len(cnpj_pool)
    company_type = pd.Series(_weighted(rng, {t["type"]: t["share"] for t in b2b["account_types"]}, n))
    names = person_names(rng, np.full(n, "BR"))
    return pd.DataFrame({
        "lead_id": np.arange(1, n + 1),
        "contact_name": names["full"],
        "email": store_emails(rng, names, company_type),
        "company_type": company_type,
        "store_count": _weighted(rng, b2b["store_count_weights"], n).astype(int),
        "state": _br_states(sim, rng, n),
        "_cnpj": cnpj_pool,              # becomes the account's CNPJ if the lead converts (0.7)
    })


def build_legacy_accounts(sim: Sim, cnpj_pool: np.ndarray) -> pd.DataFrame:
    """Accounts of the portfolio signed before the period (one legacy contract each, in 0.7)."""
    rng = sim.rng("base.legacy_accounts")
    b2b = sim.config["b2b"]
    n = len(cnpj_pool)
    created = random_timestamps(rng, pd.Timestamp(b2b["legacy_signed_since"]),
                                sim.start - pd.Timedelta(days=1), n, B2B_HOUR_WEIGHTS)
    return pd.DataFrame({
        "account_id": np.arange(1, n + 1),
        "cnpj": cnpj_pool,
        "account_type": _weighted(rng, {t["type"]: t["share"] for t in b2b["account_types"]}, n),
        "state": _br_states(sim, rng, n),
        "created_at": created.sort_values().to_numpy(),
        "_store_count": _weighted(rng, b2b["store_count_weights"], n).astype(int),
    })


# --------------------------------------------------------------------------- assembly

def build_base(sim: Sim) -> Base:
    calendar = build_calendar(sim)
    products = build_products(sim)
    b2b_products = build_b2b_products(sim)

    n_leads = sim.scaled(sim.config["volumes"]["leads"])
    n_legacy = sim.scaled(sim.config["volumes"]["b2b_legacy_contracts"])
    pool = cnpjs(sim.rng("base.cnpj"), n_leads + n_legacy)    # one draw, so no CNPJ repeats across pools

    tables = {
        "raw_shop.products": products,
        "raw_billing.b2b_products": b2b_products,
        "raw_finance.product_costs": build_product_costs(sim, products, b2b_products),
        "raw_crm.users": build_users(sim),
        "raw_ads.campaigns": build_campaigns(sim, products),
        "raw_shop.customers": build_customers(sim),
        "raw_fx.ptax_daily": ptax_for_period(sim),
        "raw_crm.leads": build_leads(sim, pool[:n_leads]),
        "raw_crm.accounts": build_legacy_accounts(sim, pool[n_leads:]),
    }
    return Base(calendar=calendar, tables=tables)


def volume_report(sim: Sim, base: Base) -> pd.DataFrame:
    """Generated volumes against what the config asks for (the "done" rule of step 0.5)."""
    cfg, vol, t = sim.config, sim.config["volumes"], base.tables
    customers = t["raw_shop.customers"]
    n_months = len(pd.date_range(sim.start, sim.end, freq="MS"))
    rows = [
        ("calendário (dias)", (sim.end - sim.start).days + 1, len(base.calendar)),
        ("produtos B2C", len(cfg["b2c"]["products"]), len(t["raw_shop.products"])),
        ("planos B2B", len(cfg["b2b"]["plans"]), len(t["raw_billing.b2b_products"])),
        ("custos produto × mês", (len(cfg["b2c"]["products"]) + len(cfg["b2b"]["plans"])) * n_months,
         len(t["raw_finance.product_costs"])),
        ("usuários do CRM", sum(cfg["team"]["commercial"].values()) + len(cfg["team"]["turnover"]),
         len(t["raw_crm.users"])),
        ("campanhas", expected_campaigns(sim), len(t["raw_ads.campaigns"])),
        ("clientes anteriores ao período", sim.scaled(vol["b2c_prior_customers"]), int((~customers["_is_new"]).sum())),
        ("clientes novos (cadastro na 0.6)", sim.scaled(vol["b2c_new_customers"]), int(customers["_is_new"].sum())),
        ("cotações PTAX (USD e EUR)", 2 * int(base.calendar["is_banking_day"].sum()), len(t["raw_fx.ptax_daily"])),
        ("leads", sim.scaled(vol["leads"]), len(t["raw_crm.leads"])),
        ("contas da carteira", sim.scaled(vol["b2b_legacy_contracts"]), len(t["raw_crm.accounts"])),
    ]
    report = pd.DataFrame(rows, columns=["entidade", "esperado", "gerado"])
    report["ok"] = report["esperado"] == report["gerado"]
    return report


def contract_problems(sim: Sim, base: Base) -> list[str]:
    problems = ptax_problems(sim, base.calendar)
    for table, df in base.tables.items():
        problems += check_frame(sim.contract, table, df, PENDING.get(table, ()))
    return problems
