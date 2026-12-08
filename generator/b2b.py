"""Step 0.7: B2B simulation (lead funnel, deals, contracts, monthly invoices, box freight, activities, targets).

The funnel follows B16 (45,000 leads -> ~1,250 won contracts), the sales cycle follows B17 (SQL to
close: median 30 days, p90 75) and the early cancellations follow B18 (2.5% a month). The legacy
portfolio (contracts signed before the period) is active on the first day of the period.

An event is written only when it happens inside the period. Events that would fall after its last
day leave the record open, as it would be in the CRM on that day. Money is numeric here; the export
writes some of it as text (dirt 2, step 0.11).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from generator.base import B2B_HOUR_WEIGHTS, PLAN_CODES, Base
from generator.core import TZ, Sim, check_frame, contract_table, random_timestamps
from generator.shocks import lead_conversion_factor
from generator.geo import STATES

Z90 = 1.2816                      # 90th percentile of the standard normal
LOST_REASONS = (["preco", "concorrente", "sem_orcamento", "timing"], [0.35, 0.30, 0.20, 0.15])
ANSWERED = ("connected", "replied", "held")     # outcomes in which the lead answered
ACTIVITY_OUTCOMES = {             # outcome of each activity type: (values, probabilities)
    "call": (["connected", "no_answer"], [0.35, 0.65]),
    "email": (["replied", "sent"], [0.20, 0.80]),
    "whatsapp": (["replied", "sent"], [0.35, 0.65]),
    "meeting": (["held", "no_show"], [0.75, 0.25]),
}


# --------------------------------------------------------------------------- time helpers
# Dates are numpy datetime64 (naive, Brasília wall time) inside the module; they become
# timezone-aware only when they are written to a table.

def _np(x) -> np.ndarray:
    return np.asarray(x).astype("datetime64[ns]")


def _add_days(t, days) -> np.ndarray:
    ns = np.round(np.asarray(days, dtype=float) * 86_400e9).astype("int64")
    return _np(t) + ns.astype("timedelta64[ns]")


def _frac(a, b, f: float) -> np.ndarray:
    a_i, b_i = _np(a).astype("int64"), _np(b).astype("int64")
    return (a_i + ((b_i - a_i) * f).astype("int64")).astype("datetime64[ns]")


def _aware(t) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(_np(t)).tz_localize(TZ, ambiguous="NaT", nonexistent="shift_forward")


def _pick(rng: np.random.Generator, options: dict, n: int) -> np.ndarray:
    names = np.array(list(options))
    p = np.array(list(options.values()), dtype=float)
    return names[rng.choice(len(names), size=n, p=p / p.sum())]


def _month_index(t) -> np.ndarray:
    """Year × 12 + month - 1, so that month arithmetic becomes integer arithmetic."""
    ts = pd.DatetimeIndex(_np(t))
    return np.asarray(ts.year) * 12 + np.asarray(ts.month) - 1


def _month_start(mi) -> pd.DatetimeIndex:
    mi = np.asarray(mi)
    return pd.to_datetime(pd.DataFrame({"year": mi // 12, "month": mi % 12 + 1, "day": 1}))


def _employed(users: pd.DataFrame, user_ids, t) -> np.ndarray:
    """Whether each user (by id) is employed at each moment t."""
    i = np.asarray(user_ids) - 1
    hired = users["hired_on"].to_numpy(dtype="datetime64[ns]")[i]
    term = users["terminated_on"].to_numpy(dtype="datetime64[ns]")[i]
    return (hired <= _np(t)) & (np.isnat(term) | (term > _np(t)))


def _pick_active(rng: np.random.Generator, users: pd.DataFrame, role: str, when) -> np.ndarray:
    """A random user of the role who is employed at each moment in `when`."""
    pool = users[users["role"] == role]
    ids = pool["user_id"].to_numpy()
    hired = pool["hired_on"].to_numpy(dtype="datetime64[ns]")
    term = pool["terminated_on"].to_numpy(dtype="datetime64[ns]")
    out = np.empty(len(when), dtype=np.int64)
    for i, t in enumerate(_np(when)):
        cand = ids[(hired <= t) & (np.isnat(term) | (term > t))]
        out[i] = cand[rng.integers(cand.size)]
    return out


# --------------------------------------------------------------------------- leads

def _active_campaign(rng: np.random.Generator, campaigns: pd.DataFrame, channel: str, when) -> np.ndarray:
    """A campaign of the channel that is running on each day (any of them if none is)."""
    cands = campaigns[campaigns["channel"] == channel]
    start = cands["start_date"].to_numpy(dtype="datetime64[ns]")
    end = cands["end_date"].fillna(pd.Timestamp("2100-01-01")).to_numpy(dtype="datetime64[ns]")
    d = _np(when)[:, None]
    ok = (start[None, :] <= d) & (d <= end[None, :])
    ok[~ok.any(axis=1)] = True
    choice = np.argmax(rng.random(ok.shape) * ok, axis=1)
    return cands["campaign_name"].to_numpy()[choice]


def _lead_origins(sim: Sim, rng: np.random.Generator, campaigns: pd.DataFrame, n: int):
    """Created date, origin and campaign of every lead (paid leads carry the UTM of their campaign)."""
    origin = _pick(rng, sim.config["b2b"]["lead_origin_share"], n)
    created = _np(random_timestamps(rng, sim.start, sim.end, n, B2B_HOUR_WEIGHTS).dt.tz_localize(None))
    campaign = np.full(n, None, dtype=object)

    for channel in ("google_search_b2b", "linkedin_ads"):
        pick = origin == channel
        if pick.any():
            campaign[pick] = _active_campaign(rng, campaigns, channel, created[pick])

    shows = campaigns[campaigns["channel"] == "trade_shows"].reset_index(drop=True)
    pick = np.flatnonzero(origin == "trade_shows")
    which = rng.integers(0, len(shows), size=pick.size)
    for k in range(len(shows)):
        idx = pick[which == k]
        if idx.size == 0:
            continue
        show = shows.iloc[k]
        when = random_timestamps(rng, show["start_date"], show["end_date"], idx.size, B2B_HOUR_WEIGHTS)
        created[idx] = _np(when.dt.tz_localize(None))
        campaign[idx] = show["campaign_name"]
    return created, origin, campaign


def _touch_rate(sim: Sim) -> float:
    """Touches per second of lead life: the mean per lead over the expected life of a lead, both from the config."""
    b2b = sim.config["b2b"]
    f, lag = b2b["funnel_conversion"], b2b["lag_days"]
    meeting = (lag["meeting"]["min"] + lag["meeting"]["max"]) / 2
    after_mql = (1 - f["mql_to_sql"]) * lag["stall_mean"] + f["mql_to_sql"] * (lag["sql_mean"] + meeting)
    life = (1 - f["lead_to_mql"]) * lag["disqualify_mean"] + f["lead_to_mql"] * (lag["mql_mean"] + after_mql)
    return b2b["activities"]["per_lead_mean"] / (life * 86400)


def _touches(sim: Sim, rng: np.random.Generator, start: np.ndarray, stop: np.ndarray):
    """Touches at a constant rate between start and stop: lead position and moment of each one. A constant rate means
    that the count up to any moment depends only on the time elapsed until then, never on what happens later."""
    life = (stop - start).astype("timedelta64[s]").astype(float)
    pos = np.repeat(np.arange(start.size), rng.poisson(_touch_rate(sim) * life))
    a, b = start.astype("int64")[pos], stop.astype("int64")[pos]
    return pos, (a + (rng.random(pos.size) * (b - a)).astype("int64")).astype("datetime64[ns]")


def _activity_kinds(sim: Sim, rng: np.random.Generator, n: int):
    """Type and outcome of n activities."""
    share = sim.config["b2b"]["activities"]["types"]
    p = np.array(list(share.values()), dtype=float)
    types = rng.choice(list(share), size=n, p=p / p.sum())
    outcome = np.empty(n, dtype=object)
    for t in share:
        m = types == t
        values, probs = ACTIVITY_OUTCOMES[t]
        outcome[m] = rng.choice(values, size=m.sum(), p=probs)
    return types, outcome


def _lead_signal(sim: Sim, leads: pd.DataFrame, origin: np.ndarray, created: np.ndarray, touches: dict) -> np.ndarray:
    """Relative chance of winning of each lead, from what is known at MQL (config b2b.lead_signal)."""
    s = sim.config["b2b"]["lead_signal"]
    pos, when = touches["pos"], touches["when"]
    first = np.full(created.size, np.inf)
    np.minimum.at(first, pos, (when - created[pos]).astype("timedelta64[s]").astype(float))
    answered = np.zeros(created.size, dtype=bool)
    answered[pos[np.isin(touches["outcome"], ANSWERED)]] = True

    signal = np.array([s["origin"][o] for o in origin], dtype=float)
    signal *= leads["company_type"].map(s["company_type"]).to_numpy(dtype=float)
    signal *= leads["store_count"].map(s["store_count"]).to_numpy(dtype=float)
    signal *= np.where(np.isinf(first), s["no_contact_before_mql"],
                       np.where(first <= 86400, s["contact_within_24h"], 1.0))
    signal *= np.where(answered, s["lead_answered"], 1.0)
    return signal


def _stage_chances(sim: Sim, signal: np.ndarray, is_mql: np.ndarray) -> dict[str, np.ndarray]:
    """Chance of passing each stage after MQL. The average of every stage stays at the B16 rate, and between two leads
    the chance of going all the way is proportional to their signal."""
    b2b = sim.config["b2b"]
    split = b2b["lead_signal"]["stage_split"]
    reach = is_mql.astype(float)                       # chance of each lead being at the stage
    out = {}
    for stage, rate in b2b["funnel_conversion"].items():
        if stage not in split:
            continue
        factor = signal ** split[stage]
        out[stage] = np.clip(rate * factor / np.average(factor, weights=reach), 0, 0.95)
        reach = reach * out[stage]
    return out


def _funnel(sim: Sim, rng: np.random.Generator, leads: pd.DataFrame, created: np.ndarray,
            origin: np.ndarray) -> dict[str, np.ndarray]:
    """Lead stages (B16) with the lags between them. Returns the visible dates and statuses."""
    b2b = sim.config["b2b"]
    f, lag, cyc = b2b["funnel_conversion"], b2b["lag_days"], b2b["sales_cycle_days"]
    n = created.size
    nat = np.full(n, np.datetime64("NaT", "ns"), dtype="datetime64[ns]")
    end = (sim.end + pd.Timedelta(days=1)).to_datetime64()          # first instant after the period

    mql_plan = rng.random(n) < f["lead_to_mql"] * lead_conversion_factor(sim, created, origin)   # shocks (0.10)
    to_sql, to_meeting, to_won = rng.random(n), rng.random(n), rng.random(n)

    mql = _add_days(created, rng.exponential(lag["mql_mean"], n))
    sql = _add_days(mql, rng.exponential(lag["sql_mean"], n))
    meeting = _add_days(sql, rng.uniform(lag["meeting"]["min"], lag["meeting"]["max"], n))
    sigma = np.log(cyc["p90"] / cyc["median"]) / Z90
    closed = np.maximum(_add_days(sql, cyc["median"] * np.exp(sigma * rng.standard_normal(n))),
                        _add_days(meeting, 1))

    disq_top = _add_days(created, rng.exponential(lag["disqualify_mean"], n))
    stall_days = rng.exponential(lag["stall_mean"], n)

    mql_ok = mql_plan & (mql < end)

    # Touches until the score moment (MQL), or until a lead that never becomes one is dropped. They come before the
    # later stages because what happened in them changes the chance of winning.
    touch_rng = sim.rng("b2b.touches")
    # A lead still open on the last day is alive until then, so it keeps being touched.
    first_stop = np.where(mql_ok, mql, np.minimum(np.where(mql_plan, end, disq_top), end))
    pos, when = _touches(sim, touch_rng, created, first_stop)
    types, outcome = _activity_kinds(sim, touch_rng, pos.size)
    touches = {"pos": pos, "when": when, "type": types, "outcome": outcome}
    chance = _stage_chances(sim, _lead_signal(sim, leads, origin, created, touches), mql_ok)
    sql_plan = mql_plan & (to_sql < chance["mql_to_sql"])
    held = sql_plan & (to_meeting < chance["sql_to_opportunity"])
    won = held & (to_won < chance["opportunity_to_won"])
    disq_stall = _add_days(mql, stall_days)
    disq = np.where(~mql_plan, disq_top, np.where(mql_plan & ~sql_plan, disq_stall, meeting))
    alive_until = np.minimum(disq, end)              # dropped, or turned into an opportunity (meeting held)

    sql_ok = sql_plan & mql_ok & (sql < end)
    meet_ok = held & sql_ok & (meeting < end)
    disq_ok = np.where(~mql_plan, disq_top < end,
                       np.where(mql_plan & ~sql_plan, mql_ok & (disq_stall < end),
                                sql_ok & ~held & (meeting < end)))
    status = np.select([meet_ok, disq_ok, sql_ok, mql_ok], ["converted", "disqualified", "sql", "mql"],
                       default="new")
    return {
        "mql_at": np.where(mql_ok, mql, nat), "sql_at": np.where(sql_ok, sql, nat),
        "converted_at": np.where(meet_ok, meeting, nat), "disqualified_at": np.where(disq_ok, disq, nat),
        "status": status, "held": held, "won": won, "closed_plan": closed,
        "meeting": meeting, "sql": sql, "mql_ok": mql_ok, "touches": touches, "alive_until": alive_until,
    }


# --------------------------------------------------------------------------- deals

def _deals(sim: Sim, rng: np.random.Generator, leads: pd.DataFrame, funnel: dict, users: pd.DataFrame,
           first_account_id: int):
    """One deal per opportunity, its stage log and the account it belongs to."""
    b2b = sim.config["b2b"]
    plans = b2b["plans"]
    end = (sim.end + pd.Timedelta(days=1)).to_datetime64()
    idx = np.flatnonzero(~np.isnat(funnel["converted_at"]))
    d = idx.size

    created = funnel["converted_at"][idx]
    closed = funnel["closed_plan"][idx]
    won = funnel["won"][idx]
    closed_ok = closed < end

    plan_pos = rng.choice(len(plans), size=d, p=np.array([p["share"] for p in plans]) / sum(p["share"] for p in plans))
    fee = np.array([p["monthly_fee_brl"] for p in plans], dtype=float)[plan_pos]
    discount = np.round(rng.uniform(b2b["negotiated_discount"]["min"], b2b["negotiated_discount"]["max"], d), 3)
    term = rng.integers(b2b["term_months"]["min"], b2b["term_months"]["max"] + 1, size=d)
    stores = leads["store_count"].to_numpy()[idx]
    monthly = np.round(fee * stores * (1 - discount), 2)
    reasons = rng.choice(LOST_REASONS[0], size=d, p=LOST_REASONS[1])

    owner = _pick_active(rng, users, "closer", created)
    deals = pd.DataFrame({
        "deal_id": np.arange(1, d + 1),
        "lead_id": leads["lead_id"].to_numpy()[idx],
        "account_id": np.arange(first_account_id, first_account_id + d),
        "owner_user_id": owner,
        "created_at": created,
        "monthly_amount": monthly,
        "term_months": term,
        "discount_pct": discount,
        "_plan": np.array([p["plan"] for p in plans])[plan_pos],
        "_store_count": stores,
        "_account_pos": idx,
    })

    # Stage log (SCD2 source): opportunity, then proposal and negotiation for most deals, then the end.
    stages = []
    for order, (flag, stage, when) in enumerate([
        (np.ones(d, dtype=bool), np.full(d, "opportunity"), created),
        (rng.random(d) < 0.9, np.full(d, "proposal"), _frac(created, closed, 0.35)),
        (rng.random(d) < 0.7, np.full(d, "negotiation"), _frac(created, closed, 0.65)),
        (closed_ok, np.where(won, "won", "lost"), closed),
    ]):
        pos = np.flatnonzero(flag & (when < end))
        stages.append(pd.DataFrame({"deal_pos": pos, "order": order, "to_stage": stage[pos],
                                    "changed_at": when[pos]}))
    changes = pd.concat(stages).sort_values(["deal_pos", "order"], kind="stable").reset_index(drop=True)
    changes["from_stage"] = changes.groupby("deal_pos")["to_stage"].shift()
    changes["change_id"] = np.arange(1, len(changes) + 1)
    last_stage = changes.groupby("deal_pos")["to_stage"].last()
    deals["stage"] = last_stage.reindex(np.arange(d)).to_numpy()

    deals["closed_at"] = np.where(closed_ok, closed, np.datetime64("NaT", "ns"))
    deals["lost_reason"] = np.where(closed_ok & ~won, reasons, None)
    return deals, changes


# --------------------------------------------------------------------------- contracts

def _contracts(sim: Sim, rng: np.random.Generator, deals: pd.DataFrame, legacy: pd.DataFrame,
               plans: list[dict]) -> pd.DataFrame:
    """Signed contracts: won deals of the period, then the legacy portfolio. Cancellation at 2.5% a month."""
    b2b = sim.config["b2b"]
    won = deals[deals["stage"] == "won"]
    new = pd.DataFrame({
        "deal_id": won["deal_id"].to_numpy(),
        "cnpj": None,
        "signed_on": pd.DatetimeIndex(_np(won["closed_at"].to_numpy())).normalize(),
        "term_months": won["term_months"].to_numpy(),
        "discount_pct": won["discount_pct"].to_numpy(),
        "monthly_amount": won["monthly_amount"].to_numpy(),
        "_account_id": won["account_id"].to_numpy(),
        "_store_count": won["_store_count"].to_numpy(),
        "_plan": won["_plan"].to_numpy(),
        "_account_pos": won["_account_pos"].to_numpy(),
    })

    n_legacy = len(legacy)
    legacy_signed = legacy["created_at"].dt.tz_localize(None).dt.normalize()
    start_legacy = (legacy_signed.dt.to_period("M") + 1).dt.to_timestamp()
    gap = (sim.start.year - start_legacy.dt.year) * 12 + (sim.start.month - start_legacy.dt.month)
    need = (gap + 1).to_numpy()                                   # months to cover up to the first day
    term_legacy = rng.integers(np.maximum(b2b["term_months"]["min"], need), b2b["term_months"]["max"] + 1)
    discount_legacy = np.round(rng.uniform(b2b["negotiated_discount"]["min"], b2b["negotiated_discount"]["max"],
                                           n_legacy), 3)
    plan_legacy = _pick(rng, {p["plan"]: p["share"] for p in plans}, n_legacy)
    fee = {p["plan"]: p["monthly_fee_brl"] for p in plans}
    stores_legacy = legacy["_store_count"].to_numpy()
    monthly_legacy = np.round(np.array([fee[p] for p in plan_legacy]) * stores_legacy * (1 - discount_legacy), 2)
    legacy_df = pd.DataFrame({
        "deal_id": np.nan,
        "cnpj": legacy["cnpj"].to_numpy(),
        "signed_on": legacy_signed.to_numpy(),
        "term_months": term_legacy,
        "discount_pct": discount_legacy,
        "monthly_amount": monthly_legacy,
        "_account_id": legacy["account_id"].to_numpy(),
        "_store_count": stores_legacy,
        "_plan": plan_legacy,
        "_account_pos": np.nan,
    })
    contracts = pd.concat([new, legacy_df], ignore_index=True)
    contracts["start_month"] = (pd.DatetimeIndex(contracts["signed_on"]).to_period("M") + 1).to_timestamp()
    contracts["total_value"] = np.round(contracts["monthly_amount"] * contracts["term_months"], 2)

    # Cancellation: a monthly hazard from the first month of the period (or from the start, if later).
    start_mi = _month_index(contracts["start_month"])
    first_hazard = np.maximum(start_mi, _month_index([sim.start])[0])
    cancel_mi = first_hazard + rng.geometric(b2b["early_cancellation_monthly"], len(contracts)) - 1
    canceled = (cancel_mi < start_mi + contracts["term_months"].to_numpy()) & \
               (cancel_mi <= _month_index([sim.end])[0])
    day = rng.integers(0, 28, len(contracts))
    canceled_on = _month_start(cancel_mi) + pd.to_timedelta(day, unit="D")
    contracts["canceled_on"] = pd.Series(canceled_on).where(canceled).to_numpy()
    contracts["_cancel_mi"] = np.where(canceled, cancel_mi, np.iinfo(np.int64).max)
    contracts["_start_mi"] = start_mi
    return contracts


def _invoices(sim: Sim, contracts: pd.DataFrame) -> pd.DataFrame:
    """One invoice per contract and month while it is active inside the period."""
    first = np.maximum(contracts["_start_mi"].to_numpy(), _month_index([sim.start])[0])
    last = np.minimum(contracts["_start_mi"].to_numpy() + contracts["term_months"].to_numpy() - 1,
                      _month_index([sim.end])[0])
    last = np.minimum(last, contracts["_cancel_mi"].to_numpy() - 1)
    counts = np.clip(last - first + 1, 0, None)
    rep = np.repeat(np.arange(len(contracts)), counts)
    offset = np.arange(counts.sum()) - np.repeat(np.cumsum(counts) - counts, counts)
    mi = first[rep] + offset
    order = np.lexsort((rep, mi))
    rep, mi = rep[order], mi[order]
    return pd.DataFrame({
        "invoice_id": np.arange(1, rep.size + 1),
        "contract_pos": rep,
        "competence_month": _month_start(mi),
        "amount": contracts["monthly_amount"].to_numpy()[rep],
    })


def _freight(sim: Sim, rng: np.random.Generator, invoices: pd.DataFrame, contracts: pd.DataFrame) -> pd.DataFrame:
    """Carrier line of each invoice: one box per store, priced by region as in B12."""
    pos = invoices["contract_pos"].to_numpy()
    state = contracts["_state"].to_numpy()[pos]
    region = np.array([STATES[s][1] for s in state])
    rate = sim.config["finance"]["shipping_cost_brl"]
    per_box = np.array([rate[r] for r in region], dtype=float)
    shipped = invoices["competence_month"] + pd.to_timedelta(rng.integers(0, 7, len(invoices)), unit="D")
    return pd.DataFrame({
        "shipment_id": [f"TRKB{i:08d}" for i in invoices["invoice_id"]],
        "reference": [f"NF-{i:06d}" for i in invoices["invoice_id"]],
        "shipped_on": shipped.to_numpy(),
        "destination_country": "BR",
        "destination_state": state,
        "freight_cost_brl": np.round(per_box * contracts["_store_count"].to_numpy()[pos], 2),
    })


# --------------------------------------------------------------------------- activities and targets

def _activities(sim: Sim, rng: np.random.Generator, leads: pd.DataFrame, funnel: dict, deals: pd.DataFrame,
                users: pd.DataFrame) -> pd.DataFrame:
    """Calls, e-mails, WhatsApp and meetings on leads (SDR) and on deals after the meeting (closer)."""
    act = sim.config["b2b"]["activities"]
    n = len(leads)
    end = (sim.end + pd.Timedelta(days=1)).to_datetime64()
    touch_rng = sim.rng("b2b.touches")

    # Lead touches: the ones up to MQL were drawn with the funnel; here, the ones after it, at the same rate.
    early = funnel["touches"]
    alive_until = funnel["alive_until"]
    after = np.where(funnel["mql_ok"], funnel["mql_at"], alive_until)
    late_pos, late_when = _touches(sim, touch_rng, after, alive_until)
    late_type, late_outcome = _activity_kinds(sim, touch_rng, late_pos.size)
    lead_pos = np.concatenate([early["pos"], late_pos])
    t_lead = np.concatenate([early["when"], late_when])

    conv_at = funnel["converted_at"]
    deal_of_lead = np.full(n, -1)
    deal_of_lead[np.flatnonzero(~np.isnat(conv_at))] = np.arange(len(deals))
    lead_deal = deal_of_lead[lead_pos]
    post = (lead_deal >= 0) & (t_lead >= np.where(lead_deal >= 0, conv_at[lead_pos], np.datetime64("NaT", "ns")))

    # Deal activities: after the meeting, until the close (or the end of the period).
    d_closed = deals["closed_at"].to_numpy()
    upper = np.where(np.isnat(d_closed), end, d_closed)
    d_pos = np.repeat(np.arange(len(deals)), rng.poisson(act["per_deal_mean"], len(deals)))
    c2 = deals["created_at"].to_numpy().astype("int64")[d_pos]
    u2 = upper.astype("int64")[d_pos]
    t_deal = (c2 + (rng.random(d_pos.size) * (u2 - c2)).astype("int64")).astype("datetime64[ns]")

    lead_id = np.concatenate([leads["lead_id"].to_numpy()[lead_pos], deals["lead_id"].to_numpy()[d_pos]])
    when = np.concatenate([t_lead, t_deal])
    deal_id = np.concatenate([np.where(post, lead_deal + 1, 0), d_pos + 1])
    is_closer = np.concatenate([post, np.ones(d_pos.size, dtype=bool)])
    owner_sdr = np.concatenate([leads["owner_user_id"].to_numpy()[lead_pos],
                                np.zeros(d_pos.size, dtype=np.int64)])
    owner_closer = np.concatenate([np.where(post, deals["owner_user_id"].to_numpy()[np.maximum(lead_deal, 0)], 0),
                                   deals["owner_user_id"].to_numpy()[d_pos]])
    owner = np.where(is_closer, owner_closer, owner_sdr)

    # The owner, if still employed at the moment; otherwise someone of the same role who is.
    user = owner.copy()
    ok = _employed(users, owner, when) & (owner > 0)
    for role, flag in (("sdr", ~is_closer), ("closer", is_closer)):
        need = np.flatnonzero(~ok & flag)
        if need.size:
            user[need] = _pick_active(rng, users, role, when[need])

    deal_type, deal_outcome = _activity_kinds(sim, rng, d_pos.size)
    types_arr = np.concatenate([early["type"], late_type, deal_type])
    outcome = np.concatenate([early["outcome"], late_outcome, deal_outcome])

    order = np.argsort(when, kind="stable")
    out = pd.DataFrame({
        "activity_id": np.arange(1, order.size + 1),
        "lead_id": lead_id[order],
        "deal_id": np.where(deal_id[order] > 0, deal_id[order], np.nan),
        "user_id": user[order],
        "activity_type": types_arr[order],
        "outcome": outcome[order],
        "occurred_at": _aware(when[order]),
    })
    out["deal_id"] = out["deal_id"].astype("Int64")
    return out


def _sales_targets(sim: Sim, users: pd.DataFrame) -> pd.DataFrame:
    tgt = sim.config["b2b"]["sales_targets"]
    months = pd.date_range(sim.start, sim.end, freq="MS")
    kpis_by_role = {
        "sdr": [("sqls", tgt["sdr_sqls_per_month"])],
        "closer": [("contracts_won", tgt["closer_contracts_won_per_month"]),
                   ("new_revenue", tgt["closer_new_revenue_brl_per_month"])],
    }
    rows = []
    for _, u in users.iterrows():
        for month in months:
            month_end = month + pd.offsets.MonthEnd(0)
            if u["hired_on"] > month_end or (pd.notna(u["terminated_on"]) and u["terminated_on"] <= month):
                continue
            for kpi, value in kpis_by_role.get(u["role"], []):
                rows.append({"user_id": u["user_id"], "target_month": month, "kpi": kpi, "target_value": float(value)})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- assembly

def build_b2b(sim: Sim, base: Base) -> dict[str, pd.DataFrame]:
    """The B2B tables of the period (CRM, billing, freight). Returns full tables; the base is not changed."""
    rng = sim.rng("b2b")
    t = base.tables
    users = t["raw_crm.users"]
    campaigns = t["raw_ads.campaigns"]
    legacy = t["raw_crm.accounts"]
    plans = sim.config["b2b"]["plans"]

    # Leads stay in naive wall time until the output: the activities and the contracts compare dates.
    leads = t["raw_crm.leads"].copy()
    created, origin, campaign = _lead_origins(sim, rng, campaigns, len(leads))
    funnel = _funnel(sim, rng, leads, created, origin)
    leads["created_at"] = created
    leads["lead_source"] = origin
    leads["utm_campaign"] = campaign
    leads["owner_user_id"] = _pick_active(rng, users, "sdr", created)
    leads["status"] = funnel["status"]
    for key in ("mql_at", "sql_at", "converted_at", "disqualified_at"):
        leads[key] = funnel[key]

    deals, changes = _deals(sim, rng, leads, funnel, users, first_account_id=len(legacy) + 1)

    accounts_new = pd.DataFrame({
        "account_id": deals["account_id"].to_numpy(),
        "cnpj": leads["_cnpj"].to_numpy()[deals["_account_pos"].to_numpy()],
        "account_type": leads["company_type"].to_numpy()[deals["_account_pos"].to_numpy()],
        "state": leads["state"].to_numpy()[deals["_account_pos"].to_numpy()],
        "created_at": _aware(deals["created_at"].to_numpy()),
        "_store_count": deals["_store_count"].to_numpy(),
    })
    accounts = pd.concat([legacy, accounts_new], ignore_index=True)
    state_of = dict(zip(accounts["account_id"], accounts["state"]))
    cnpj_of = dict(zip(accounts["account_id"], accounts["cnpj"]))

    contracts = _contracts(sim, rng, deals, legacy, plans)
    contracts["cnpj"] = contracts["_account_id"].map(cnpj_of)
    contracts["_state"] = contracts["_account_id"].map(state_of)
    contracts["contract_id"] = np.arange(1, len(contracts) + 1)
    invoices = _invoices(sim, contracts)
    freight = _freight(sim, rng, invoices, contracts)
    invoices["contract_id"] = contracts["contract_id"].to_numpy()[invoices["contract_pos"].to_numpy()]

    product_id = dict(zip(t["raw_billing.b2b_products"]["product_code"], t["raw_billing.b2b_products"]["product_id"]))
    items = pd.DataFrame({
        "contract_id": contracts["contract_id"],
        "line_number": 1,
        "product_id": contracts["_plan"].map(lambda p: product_id[PLAN_CODES[p]]),
        "quantity": contracts["_store_count"],
        "monthly_amount": contracts["monthly_amount"],
    })

    contracts_out = pd.DataFrame({
        "contract_id": contracts["contract_id"],
        "deal_id": contracts["deal_id"].astype("Int64"),
        "cnpj": contracts["cnpj"],
        "signed_on": contracts["signed_on"],
        "start_month": contracts["start_month"],
        "term_months": contracts["term_months"],
        "discount_pct": contracts["discount_pct"],
        "total_value": contracts["total_value"],
        "canceled_on": contracts["canceled_on"],
        "_account_id": contracts["_account_id"],
        "_store_count": contracts["_store_count"],
        "_state": contracts["_state"],
        "_plan": contracts["_plan"],
        "_monthly_amount": contracts["monthly_amount"],
        "_start_mi": contracts["_start_mi"],
        "_cancel_mi": contracts["_cancel_mi"],
    })

    activities = _activities(sim, rng, leads, funnel, deals, users)     # naive dates still

    leads_out = leads.copy()
    for col in ("created_at", "mql_at", "sql_at", "converted_at", "disqualified_at"):
        leads_out[col] = _aware(leads[col].to_numpy())
    accounts_out = accounts

    deals_out = deals.drop(columns=["_account_pos"]).copy()
    deals_out["created_at"] = _aware(deals["created_at"].to_numpy())
    deals_out["closed_at"] = _aware(deals["closed_at"].to_numpy())
    changes_out = pd.DataFrame({
        "change_id": changes["change_id"],
        "deal_id": changes["deal_pos"] + 1,
        "from_stage": changes["from_stage"],
        "to_stage": changes["to_stage"],
        "changed_at": _aware(changes["changed_at"].to_numpy()),
    })
    return {
        "raw_crm.leads": leads_out,
        "raw_crm.accounts": accounts_out,
        "raw_crm.deals": deals_out,
        "raw_crm.deal_stage_changes": changes_out,
        "raw_crm.activities": activities,
        "raw_crm.sales_targets": _sales_targets(sim, users),
        "raw_billing.contracts": contracts_out,
        "raw_billing.contract_items": items,
        "raw_billing.invoices": invoices[["invoice_id", "contract_id", "competence_month", "amount"]],
        "raw_logistics.freight_charges": freight,
    }


# --------------------------------------------------------------------------- checks and reports

def contract_problems(sim: Sim, tables: dict[str, pd.DataFrame]) -> list[str]:
    problems = []
    for name, df in tables.items():
        problems += check_frame(sim.contract, name, df)
    return problems


def kpis(sim: Sim, tables: dict[str, pd.DataFrame]) -> dict[str, float]:
    """B2B benchmarks of 0.7. The funnel uses the leads created at least 120 days before the end,
    so that their deals are closed inside the period."""
    leads, deals = tables["raw_crm.leads"], tables["raw_crm.deals"]
    contracts, invoices = tables["raw_billing.contracts"], tables["raw_billing.invoices"]
    acts = tables["raw_crm.activities"]

    cutoff = sim.end - pd.Timedelta(days=120)
    cohort = leads[leads["created_at"].dt.tz_localize(None) <= cutoff]
    n_mql = cohort["mql_at"].notna().sum()
    n_sql = cohort["sql_at"].notna().sum()
    n_conv = cohort["converted_at"].notna().sum()
    closed = deals[deals["lead_id"].isin(cohort["lead_id"]) & deals["closed_at"].notna()]
    m = closed.merge(leads[["lead_id", "sql_at"]], on="lead_id")
    cycle = (m["closed_at"] - m["sql_at"]).dt.total_seconds() / 86400

    new = contracts[contracts["deal_id"].notna()]
    observed = new["_start_mi"] + new["term_months"] <= _month_index([sim.end])[0]
    early = observed & new["canceled_on"].notna()

    return {
        "lead_para_mql": n_mql / len(cohort),
        "mql_para_sql": n_sql / n_mql,
        "sql_para_oportunidade": n_conv / n_sql,
        "oportunidade_para_ganho": (closed["stage"] == "won").sum() / len(closed),
        "ciclo_mediana_dias": float(cycle.median()),
        "ciclo_p90_dias": float(cycle.quantile(0.9)),
        "cancelamento_antecipado": float(early.sum() / observed.sum()),
        "contratos_novos": int(len(new)),
        "contratos_carteira": int(contracts["deal_id"].isna().sum()),
        "mensalidade_media_brl": float(contracts["_monthly_amount"].mean()),
        "faturamento_b2b_brl": float(invoices["amount"].sum()),
        "atividades_por_lead": float(len(acts) / len(leads)),
    }


def volume_report(sim: Sim, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Generated B2B volumes against the config. Counts that come from the funnel are random,
    so they have a tolerance; the others are exact."""
    vol, f = sim.config["volumes"], sim.config["b2b"]["funnel_conversion"]
    leads, deals = tables["raw_crm.leads"], tables["raw_crm.deals"]
    contracts = tables["raw_billing.contracts"]
    n_leads = sim.scaled(vol["leads"])
    opp_rate = f["lead_to_mql"] * f["mql_to_sql"] * f["sql_to_opportunity"]
    rows = [
        ("leads", n_leads, len(leads), 0.0),
        ("oportunidades (negócios)", n_leads * opp_rate, len(deals), 0.10),
        # 1,250 with no censoring; the deals still open on the last day are not won yet (premise: 1,000 to 1,500)
        ("contratos novos", sim.scaled(vol["b2b_new_contracts"]),
         int(contracts["deal_id"].notna().sum()), 0.20),
        ("contas da carteira", sim.scaled(vol["b2b_legacy_contracts"]), int(contracts["deal_id"].isna().sum()), 0.0),
        ("contas (carteira + oportunidades)", sim.scaled(vol["b2b_legacy_contracts"]) + len(deals),
         len(tables["raw_crm.accounts"]), 0.0),
        ("mudanças de etapa (≈3,5 por negócio)", 3.5 * len(deals), len(tables["raw_crm.deal_stage_changes"]), 0.05),
        # lead touches come at a constant rate while the lead is open, so their count is random and a little below the
        # mean where the end of the period cuts leads short
        ("atividades (≈3 por lead + ≈4 por negócio)",
         sim.config["b2b"]["activities"]["per_lead_mean"] * n_leads
         + sim.config["b2b"]["activities"]["per_deal_mean"] * len(deals),
         len(tables["raw_crm.activities"]), 0.05),
        ("faturas (sem meta no config)", np.nan, len(tables["raw_billing.invoices"]), np.nan),
        ("linhas de frete B2B (uma por fatura)", len(tables["raw_billing.invoices"]),
         len(tables["raw_logistics.freight_charges"]), 0.0),
    ]
    report = pd.DataFrame(rows, columns=["entidade", "esperado", "gerado", "tolerancia"])
    report["ok"] = [True if pd.isna(tol) else abs(g - esp) <= tol * esp
                    for esp, g, tol in zip(report["esperado"], report["gerado"], report["tolerancia"])]
    return report
