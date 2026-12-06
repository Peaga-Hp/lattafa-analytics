"""Step 0.6: B2C simulation (orders, items, payments, refunds, coupons, carrier freight).

Built on the base of step 0.5. The order flow has three kinds of orders:

- first orders of the new customers (one per customer, drawn from the daily demand);
- repeat orders of the new customers (B8: 28% buy again in the period, and a decant
  starter buys again at 35% as a full-size item);
- orders of the customers from before the period (the rest of the yearly volume).

Each order gets its items (1.6 per order on average, B3), a payment with the approval
rates of B5 and B6, and a coupon or Pix discount when the rules apply. Paid orders get
a carrier invoice line (freight_charges). Refunds and chargebacks follow B7.

The simulation prices everything in BRL. Orders of international customers are then
converted to their currency (USD or EUR) with the buy PTAX of the order day (K7, step 0.9).
The orders keep `_net_brl` and `_total_brl`, the same amounts in BRL, for every later step
that adds revenue up (the "_" columns are internal and not written to the raw files).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from generator.base import Base
from generator.core import B2C_HOUR_WEIGHTS, TZ, Sim, check_frame
from generator.geo import STATES
from generator.real_data import rate_on
from generator.shocks import demand_multiplier, payment_factors, stockouts

CAT_ORDER = ["edp", "premium", "body", "kit", "decant"]

# Columns that later steps fill. Empty now: the UTM columns of the orders are filled by the marketing step (0.8).
B2C_PENDING: dict[str, tuple[str, ...]] = {}


class _Catalog:
    """Product arrays used by the item sampler, built once."""

    def __init__(self, sim: Sim, products: pd.DataFrame):
        cfg = sim.config["b2c"]
        self.pid = products["product_id"].to_numpy()
        self.cat = products["category"].to_numpy(dtype=str)
        self.price = products["list_price_brl"].to_numpy(float)
        role = products["_role"].to_numpy(dtype=str)
        flagship = role == "flagship"
        flag_w = products["_weight"].to_numpy(float)
        flag_share = cfg["flagship_share_of_edp_units"]

        # Relative popularity inside each category. EDP: flagships keep their weights and
        # the core SKUs (launches included) split the rest. Other categories: equal weights.
        weight = np.zeros(len(products))
        for c in CAT_ORDER:
            members = self.cat == c
            if c == "edp":
                flag = members & flagship
                core = members & ~flagship
                assert abs(flag_w[flag].sum() - flag_share) < 1e-9, "flagship weights must sum to flagship_share"
                weight[flag] = flag_w[flag]
                weight[core] = (1 - flag_share) / core.sum()
            else:
                weight[members] = 1.0 / members.sum()
        self.weight = weight

        # Launch curve: no sales before the launch date, then a peak that settles.
        curve = cfg["launch_curve"]
        self.launch_idx = np.flatnonzero(role == "launch")
        self.launch = pd.to_datetime(products["launched_on"]).to_numpy().astype("datetime64[D]")
        self.m1, self.m2 = curve["weeks_1_2"], curve["weeks_3_6"]
        self.steady_days = (curve["steady_from_week"] - 1) * 7

        shares = cfg["categories"]
        p_all = np.array([shares[c]["item_share"] for c in CAT_ORDER], dtype=float)
        self.p_all = p_all / p_all.sum()
        sku = products["sku"].tolist()
        self.stockouts = [(sku.index(s), b, e) for s, b, e in stockouts(sim)]
        p_nd = p_all.copy()
        p_nd[CAT_ORDER.index("decant")] = 0.0
        self.p_no_decant = p_nd / p_nd.sum()


def _items(rng: np.random.Generator, cat: _Catalog, lam: float,
           order_days: np.ndarray, no_decant: np.ndarray) -> pd.DataFrame:
    """Items of a batch of orders. `order_days` are datetime64[D]; `no_decant` marks full-size repeats."""
    n_orders = order_days.size
    per = 1 + rng.poisson(lam - 1.0, size=n_orders)
    pos = np.repeat(np.arange(n_orders), per)
    days = np.repeat(order_days, per)
    flagged = np.repeat(no_decant, per)
    n = pos.size

    cats = np.where(flagged,
                    rng.choice(CAT_ORDER, size=n, p=cat.p_no_decant),
                    rng.choice(CAT_ORDER, size=n, p=cat.p_all))
    w = np.where(cats[:, None] == cat.cat[None, :], cat.weight[None, :], 0.0)
    for j in cat.launch_idx:
        since = (days - cat.launch[j]).astype(int)
        w[:, j] *= np.select([since < 0, since < 14, since < cat.steady_days],
                             [0.0, cat.m1, cat.m2], default=1.0)
    for j, begin, end in cat.stockouts:
        w[(days >= begin) & (days <= end), j] = 0.0
    cum = w.cumsum(axis=1)
    u = rng.random(n) * cum[:, -1]
    idx = np.minimum((cum < u[:, None]).sum(axis=1), len(cat.pid) - 1)

    qty = np.where(rng.random(n) < 0.02, 2, 1)
    starts = np.concatenate([[0], np.cumsum(per)[:-1]])
    return pd.DataFrame({
        "_pos": pos,
        "line_number": np.arange(n) - starts[pos] + 1,
        "product_id": cat.pid[idx],
        "quantity": qty,
        "unit_price": cat.price[idx],
        "_category": cat.cat[idx],
    })


def _stamps(rng: np.random.Generator, days: np.ndarray) -> pd.DatetimeIndex:
    """One Brasília timestamp per day, with the hour of the day following B2C_HOUR_WEIGHTS."""
    n = days.size
    hours = rng.choice(24, size=n, p=B2C_HOUR_WEIGHTS / B2C_HOUR_WEIGHTS.sum())
    secs = rng.integers(0, 3600, size=n)
    naive = days.astype("datetime64[s]") + (hours * 3600 + secs).astype("timedelta64[s]")
    return pd.DatetimeIndex(naive).tz_localize(TZ, ambiguous="NaT", nonexistent="shift_forward")


def _coupons(sim: Sim) -> pd.DataFrame:
    """The 30 coupons of the period: 12 fixed R$ 10 and 9 each of 5% and 10%."""
    rng = sim.rng("b2c.coupons")
    cfg = sim.config["b2c"]["pricing"]
    mix = cfg["coupon_count"]
    rows = []
    for i in range(mix["fixed"]):
        rows.append(("fixed", float(cfg["coupons"][0]["value_brl"]), f"CUPOM-R{int(cfg['coupons'][0]['value_brl'])}-{i + 1:02d}"))
    pct_values = cfg["coupons"][1]["values"]
    for v in pct_values:
        for k in range(mix["pct_per_value"]):
            rows.append(("percent", round(v * 100, 2), f"CUPOM-{int(round(v * 100))}PCT-{k + 1:02d}"))
    start0 = sim.start
    last = sim.end
    out = []
    for kind, value, code in rows:
        begin = start0 + pd.Timedelta(days=int(rng.integers(0, 330)))
        length = int(rng.integers(15, 61))
        out.append({"coupon_code": code, "discount_type": kind, "discount_value": value,
                    "valid_from": begin.normalize(),
                    "valid_to": min(begin + pd.Timedelta(days=length), last).normalize()})
    return pd.DataFrame(out)


def expected_paid_share(b2c: dict) -> float:
    """Share of orders that end paid, from the payment mix and the outcomes (B4 to B6)."""
    mix, outc = b2c["payment_mix"], b2c["payment_outcomes"]
    card = outc["card_approval"] + (1 - outc["card_approval"]) * outc["card_retry_success"]
    return mix["pix"] * outc["pix_paid"] + mix["card"] * card + mix["boleto"] * outc["boleto_paid"]


def build_b2c(sim: Sim, base: Base) -> dict[str, pd.DataFrame]:
    rng = sim.rng("b2c.orders")
    cfg = sim.config
    b2c = cfg["b2c"]
    rep = b2c["repurchase"]
    outc = b2c["payment_outcomes"]
    pricing = b2c["pricing"]
    cal = base.calendar
    day_dates = cal["date"].to_numpy("datetime64[D]")
    n_days = len(cal)
    last_day = n_days - 1
    demand = cal["demand_index"].to_numpy(float) * demand_multiplier(sim, day_dates)   # shocks (0.10)
    p_day = demand / demand.sum()

    customers = base.tables["raw_shop.customers"].copy()
    is_new = customers["_is_new"].to_numpy(bool)
    new_ids = customers["customer_id"].to_numpy()[is_new]
    prior_ids = customers["customer_id"].to_numpy()[~is_new]
    total = sim.scaled(cfg["volumes"]["b2c_orders"])
    lam = b2c["items_per_order_mean"]
    cat = _Catalog(sim, base.tables["raw_shop.products"])
    n_new = new_ids.size

    # --- A: the first order of each new customer
    day_a = rng.choice(n_days, size=n_new, p=p_day)
    items_a = _items(rng, cat, lam, day_dates[day_a], np.zeros(n_new, bool))
    decant_first = np.zeros(n_new, bool)
    decant_first[items_a.loc[items_a["_category"] == "decant", "_pos"].to_numpy()] = True

    # --- B: repeat orders. A decant starter buys a full-size item next (35%, B8); the other
    # starters get the rate that makes the overall repeat rate hit 28% (B8).
    share_decant = decant_first.mean()
    p_other = (rep["repeat_within_12m"] - share_decant * rep["decant_to_full_size"]) / (1 - share_decant)
    p_rep = np.where(decant_first, rep["decant_to_full_size"], p_other)
    gap = np.maximum(1, np.round(rng.lognormal(np.log(rep["median_days_between_orders"]), 0.6, size=n_new))).astype(int)
    day_b_all = day_a + gap
    fits = day_b_all <= last_day
    # A repeat that falls after the period is not in the data, so the rate is scaled to the in-period count.
    # The benchmark counts purchases that are paid, so the target is raised by the expected paid share.
    scale = (rep["repeat_within_12m"] / expected_paid_share(b2c)) / np.mean(p_rep * fits)
    is_rep = (rng.random(n_new) < np.clip(p_rep * scale, 0, 1)) & fits
    day_b = day_b_all[is_rep]
    cust_b = new_ids[is_rep]
    items_b = _items(rng, cat, lam, day_dates[day_b], decant_first[is_rep])

    # --- C: orders of the customers from before the period, filling the yearly volume
    n_b = day_b.size
    n_c = total - n_new - n_b
    if n_c < 0:
        raise ValueError("volume too small for the new customers and their repeat orders")
    day_c = rng.choice(n_days, size=n_c, p=p_day)
    cust_c = rng.choice(prior_ids, size=n_c)
    items_c = _items(rng, cat, lam, day_dates[day_c], np.zeros(n_c, bool))

    # --- assemble orders and items; order ids follow the time of the order
    order = pd.DataFrame({
        "customer_id": np.concatenate([new_ids, cust_b, cust_c]),
        "_day": np.concatenate([day_a, day_b, day_c]),
    })
    order["_ts"] = _stamps(rng, day_dates[order["_day"].to_numpy()])

    # Signup comes 1 to 15 minutes before the customer's first order.
    first_ts = order["_ts"].iloc[:n_new].reset_index(drop=True)
    signup = first_ts - pd.to_timedelta(rng.integers(60, 900, size=n_new), unit="s")
    signup.index = new_ids
    cid = customers["customer_id"]
    customers.loc[is_new, "created_at"] = cid.map(signup)[is_new].to_numpy()

    items_b["_pos"] += n_new
    items_c["_pos"] += n_new + n_b
    items = pd.concat([items_a, items_b, items_c], ignore_index=True)

    order["_old"] = np.arange(len(order))
    order = order.sort_values("_ts", kind="stable").reset_index(drop=True)
    old_to_new = np.empty(len(order), dtype=int)
    old_to_new[order["_old"].to_numpy()] = np.arange(len(order))
    order["order_id"] = np.arange(1, len(order) + 1)
    items["order_id"] = old_to_new[items["_pos"].to_numpy()] + 1
    order = order.drop(columns="_old")

    country = customers.set_index("customer_id")["country_code"]
    state = customers.set_index("customer_id")["state"]
    order["_country"] = order["customer_id"].map(country).to_numpy()
    order["_state"] = order["customer_id"].map(state).to_numpy()
    order["currency"] = order["_country"].map({"BR": "BRL", "US": "USD"}).fillna("EUR")

    items["line_amount"] = (items["unit_price"] * items["quantity"]).round(2)
    items_amount = items.groupby("order_id")["line_amount"].sum().round(2)
    order["items_amount"] = order["order_id"].map(items_amount).to_numpy(float)
    n = len(order)
    items_amt = order["items_amount"].to_numpy(float)

    # --- coupons: each coupon hits a small share of the orders inside its validity window
    coupons = _coupons(sim)
    rng_c = sim.rng("b2c.coupon_use")
    coupon_idx = np.full(n, -1)
    ts_day = order["_ts"].dt.tz_localize(None).dt.normalize().to_numpy("datetime64[D]")
    for k, c in coupons.iterrows():
        begin = np.datetime64(c["valid_from"], "D")
        end = np.datetime64(c["valid_to"], "D")
        elig = (coupon_idx < 0) & (ts_day >= begin) & (ts_day <= end)
        coupon_idx[elig & (rng_c.random(n) < b2c["pricing"]["coupon_use_probability"])] = k
    has_coupon = coupon_idx >= 0
    safe_idx = np.maximum(coupon_idx, 0)
    ctype = np.where(has_coupon, coupons["discount_type"].to_numpy()[safe_idx], "")
    cvalue = np.where(has_coupon, coupons["discount_value"].to_numpy(float)[safe_idx], 0.0)
    coupon_disc = np.where(ctype == "fixed", np.minimum(cvalue, items_amt),
                           np.where(ctype == "percent", np.round(items_amt * cvalue / 100, 2), 0.0))
    order["coupon_code"] = np.where(has_coupon, coupons["coupon_code"].to_numpy()[safe_idx], None)
    order["coupon_discount"] = coupon_disc

    # --- payment method, Pix discount, shipping, total
    rng_p = sim.rng("b2c.payments")
    mix = b2c["payment_mix"]
    method = rng_p.choice(["pix", "card", "boleto"], size=n, p=[mix["pix"], mix["card"], mix["boleto"]])
    order["_method"] = method
    pm = pricing["pix_discount"]
    pix_rate = rng_p.triangular(pm["min"], pm["mode"], pm["max"], size=n)
    pix_disc = np.where(method == "pix", np.round((items_amt - coupon_disc) * pix_rate, 2), 0.0)
    order["payment_discount"] = pix_disc

    shipping = cfg["finance"]["shipping_cost_brl"]
    region = np.array([STATES[s][1] if isinstance(s, str) else "international" for s in order["_state"]])
    base_cost = np.array([shipping[r] for r in region], dtype=float)
    carrier_cost = np.round(base_cost * rng_p.lognormal(0.0, 0.15, size=n), 2)
    fee = np.where(items_amt >= pricing["free_shipping_threshold_brl"], 0.0, carrier_cost)
    order["shipping_fee"] = fee
    order["total_amount"] = np.round(items_amt - coupon_disc - pix_disc + fee, 2)

    # --- international orders: every amount in the order currency, at the buy PTAX of the order day.
    # BRL orders have a rate of 1.0 and are not changed.
    order["_net_brl"] = np.round(items_amt - coupon_disc - pix_disc, 2)
    order["_total_brl"] = order["total_amount"].to_numpy(float)
    rate = rate_on(order["currency"].to_numpy(), ts_day, "buy_rate")
    order_rate = pd.Series(rate, index=order["order_id"].to_numpy())
    items["unit_price"] = np.round(items["unit_price"].to_numpy(float) / items["order_id"].map(order_rate).to_numpy(), 2)
    items["line_amount"] = (items["unit_price"] * items["quantity"]).round(2)
    items_amt = order["order_id"].map(items.groupby("order_id")["line_amount"].sum().round(2)).to_numpy(float)
    coupon_disc = np.minimum(np.round(coupon_disc / rate, 2), items_amt)
    pix_disc = np.round(pix_disc / rate, 2)
    fee = np.round(fee / rate, 2)
    order["items_amount"] = items_amt
    order["coupon_discount"] = coupon_disc
    order["payment_discount"] = pix_disc
    order["shipping_fee"] = fee
    order["total_amount"] = np.round(items_amt - coupon_disc - pix_disc + fee, 2)

    # --- payment outcomes (B5, B6): one attempt, or a second one after a card decline
    card = method == "card"
    pix = method == "pix"
    p_first = np.select([card, pix], [outc["card_approval"], outc["pix_paid"]], default=outc["boleto_paid"])
    card_f, pix_f = payment_factors(sim, ts_day)
    p_first = p_first * np.where(card, card_f, np.where(pix, pix_f, 1.0))
    first_ok = rng_p.random(n) < p_first
    retry = card & ~first_ok
    retry_ok = retry & (rng_p.random(n) < outc["card_retry_success"])
    paid = first_ok | retry_ok
    order["status"] = np.where(paid, "paid", "canceled")

    max_inst = np.clip(np.floor(order["_total_brl"].to_numpy() / pricing["card_installments"]["min_installment_brl"]),
                       1, pricing["card_installments"]["max"]).astype(int)
    inst = np.where(card & (rng_p.random(n) >= 0.35), rng_p.integers(1, max_inst + 1), 1)

    first_status = np.where(first_ok, "approved", np.where(card, "declined", "expired"))
    pay1 = pd.DataFrame({
        "order_id": order["order_id"], "attempt_number": 1, "method": method,
        "installments": inst, "amount": order["total_amount"], "status": first_status,
        "created_at": order["_ts"],
    })
    pay2 = pd.DataFrame({
        "order_id": order.loc[retry, "order_id"].to_numpy(), "attempt_number": 2,
        "method": "card", "installments": inst[retry], "amount": order.loc[retry, "total_amount"].to_numpy(),
        "status": np.where(retry_ok[retry], "approved", "declined"),
        "created_at": order.loc[retry, "_ts"] + pd.Timedelta(minutes=5),
    })
    payments = pd.concat([pay1, pay2], ignore_index=True).sort_values(["order_id", "attempt_number"], kind="stable")
    payments = payments.reset_index(drop=True)
    payments.insert(0, "payment_id", np.arange(1, len(payments) + 1))
    payments["exported_at"] = payments["created_at"]

    # --- refunds (B7): 3% refunds and 0.4% chargebacks, among paid orders
    rng_r = sim.rng("b2c.refunds")
    r = rng_r.random(n)
    chargeback = paid & (r < b2c["refunds"]["chargeback_rate"])
    refund = paid & (r >= b2c["refunds"]["chargeback_rate"]) & (
        r < b2c["refunds"]["chargeback_rate"] + b2c["refunds"]["refund_rate"])
    flagged = chargeback | refund
    order.loc[flagged, "status"] = "refunded"
    end_ts = pd.Timestamp(sim.end).tz_localize(TZ) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
    delay = rng_r.integers(2, 41, size=n)
    refund_at = (order["_ts"] + pd.to_timedelta(delay, unit="D")).clip(upper=end_ts)
    refunds = pd.DataFrame({
        "order_id": order.loc[flagged, "order_id"].to_numpy(),
        "refund_type": np.where(chargeback[flagged], "chargeback", "refund"),
        "amount": order.loc[flagged, "total_amount"].to_numpy(),
        "refunded_at": refund_at[flagged].to_numpy(),
    })
    refunds.insert(0, "refund_id", np.arange(1, len(refunds) + 1))

    # --- carrier invoice: one line per shipped (paid) order, with the cost of the company
    shipped = paid
    ship_day = (order["_ts"].dt.tz_localize(None).dt.normalize() + pd.Timedelta(days=1)).clip(upper=pd.Timestamp(sim.end))
    freight = pd.DataFrame({
        "shipment_id": [f"TRK{o:08d}" for o in order.loc[shipped, "order_id"]],
        "reference": [f"PED-{o:06d}" for o in order.loc[shipped, "order_id"]],
        "shipped_on": ship_day[shipped].to_numpy(),
        "destination_country": order.loc[shipped, "_country"].to_numpy(),
        "destination_state": order.loc[shipped, "_state"].to_numpy(),
        "freight_cost_brl": carrier_cost[shipped],
    })

    # --- output tables, in contract column order
    order["created_at"] = order["_ts"]
    order["customer_id"] = order["customer_id"].astype(int)
    for col in ("utm_source", "utm_medium", "utm_campaign"):
        order[col] = None
    orders_out = order[["order_id", "customer_id", "created_at", "status", "currency", "items_amount",
                        "coupon_discount", "payment_discount", "shipping_fee", "total_amount",
                        "coupon_code", "utm_source", "utm_medium", "utm_campaign", "_net_brl", "_total_brl"]].reset_index(drop=True)
    items_out = items.sort_values(["order_id", "line_number"], kind="stable")[
        ["order_id", "line_number", "product_id", "quantity", "unit_price"]].reset_index(drop=True)
    coupons_out = coupons[["coupon_code", "discount_type", "discount_value", "valid_from", "valid_to"]]

    return {
        "raw_shop.customers": customers,
        "raw_shop.orders": orders_out,
        "raw_shop.order_items": items_out,
        "raw_shop.payments": payments,
        "raw_shop.refunds": refunds,
        "raw_shop.coupons": coupons_out,
        "raw_logistics.freight_charges": freight,
    }


def contract_problems(sim: Sim, tables: dict[str, pd.DataFrame]) -> list[str]:
    problems: list[str] = []
    for table, df in tables.items():
        if table == "raw_shop.customers":
            pending = ()
        else:
            pending = B2C_PENDING.get(table, ())
        problems += check_frame(sim.contract, table, df, pending)
    return problems


def kpis(tables: dict[str, pd.DataFrame]) -> dict[str, float]:
    """The numbers that step 0.6 is judged on (B1, B4 to B8). Revenue lines follow the DRE: no shipping."""
    orders = tables["raw_shop.orders"]
    payments = tables["raw_shop.payments"]
    refunds = tables["raw_shop.refunds"]
    customers = tables["raw_shop.customers"]
    items = tables["raw_shop.order_items"]
    paid = orders[orders["status"].isin(["paid", "refunded"])].copy()
    paid["_net"] = paid["_net_brl"]
    first = payments[payments["attempt_number"] == 1]
    card_first = first[first["method"] == "card"]

    new = customers[customers["_is_new"]]["customer_id"]
    new_paid = paid[paid["customer_id"].isin(new)].sort_values(["customer_id", "created_at"])
    counts = new_paid.groupby("customer_id").size()
    buyers = counts.index                                      # new customers whose first purchase was paid
    repeaters = (counts >= 2).mean()
    gaps = (new_paid.groupby("customer_id")["created_at"].diff().dt.total_seconds().dropna() / 86400)
    gaps = gaps[new_paid.loc[gaps.index, "customer_id"].isin(buyers)]
    return {
        "ticket_medio_sem_frete_brl": round(paid["_net"].mean(), 2),
        "itens_por_pedido": round(items.groupby("order_id").size().mean(), 3),
        "share_pix": round((first["method"] == "pix").mean(), 4),
        "share_cartao": round((first["method"] == "card").mean(), 4),
        "share_boleto": round((first["method"] == "boleto").mean(), 4),
        "aprovacao_cartao_1a": round((card_first["status"] == "approved").mean(), 4),
        "recompra_novos_12m": round(float(repeaters), 4),
        "mediana_dias_entre_pedidos": round(float(gaps.median()), 1),
        "estorno_sobre_pagos": round((refunds["refund_type"] == "refund").sum() / len(paid), 4),
        "chargeback_sobre_pagos": round((refunds["refund_type"] == "chargeback").sum() / len(paid), 4),
        "share_pedidos_com_cupom": round(orders["coupon_code"].notna().mean(), 4),
    }


def volume_report(sim: Sim, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Generated volumes against the config (exact where the config is exact, +-3% for items)."""
    vol = sim.config["volumes"]
    orders = tables["raw_shop.orders"]
    items = tables["raw_shop.order_items"]
    n_orders = sim.scaled(vol["b2c_orders"])
    n_items = sim.scaled(vol["b2c_order_items"])
    rows = [
        ("pedidos", n_orders, len(orders), 0.0),
        ("itens", n_items, len(items), 0.03),
        ("cupons", sim.config["b2c"]["pricing"]["coupon_count"]["fixed"]
         + 2 * sim.config["b2c"]["pricing"]["coupon_count"]["pct_per_value"], len(tables["raw_shop.coupons"]), 0.0),
        ("fretes (pedidos pagos)", int(orders["status"].isin(["paid", "refunded"]).sum()),
         len(tables["raw_logistics.freight_charges"]), 0.0),
    ]
    report = pd.DataFrame(rows, columns=["entidade", "esperado", "gerado", "tolerancia"])
    report["ok"] = (report["gerado"] - report["esperado"]).abs() <= report["tolerancia"] * report["esperado"]
    return report
