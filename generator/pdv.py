"""Step 3.3: B2C orders without a paid campaign are sales at a physical store (PDV).

The attribution step (0.8) leaves `utm_campaign` empty on the orders no paid channel brought. From 3.3 on those
orders are counter sales at the store of the customer's state (or country): the customer takes the bottle home, so
there is no shipping fee and no carrier freight. Everything else (items, discounts, payment method, outcome) stays as
drawn, so no random stream changes and the other orders are the same as before.

Changes, on the merged tables, before the finance step reads them:
- raw_shop.orders: shipping_fee = 0 and total_amount (and `_total_brl`) without it.
- raw_shop.payments and raw_shop.refunds: amount = the new order total.
- raw_logistics.freight_charges: the B2C line of the order is removed.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def in_store_orders(orders: pd.DataFrame) -> np.ndarray:
    """Order ids of the PDV sales: B2C orders with no paid campaign."""
    return orders.loc[orders["utm_campaign"].isna(), "order_id"].to_numpy()


def apply_pdv(tables: dict[str, pd.DataFrame]) -> dict[str, float]:
    """Turn the no-campaign orders into counter sales. Changes `tables` in place and returns a short report."""
    orders = tables["raw_shop.orders"].copy()
    pdv = orders["utm_campaign"].isna()
    ids = orders.loc[pdv, "order_id"]

    fee = orders["shipping_fee"].to_numpy(float)
    rate = np.where(orders["total_amount"].to_numpy(float) > 0,
                    orders["_total_brl"].to_numpy(float) / orders["total_amount"].to_numpy(float), 1.0)
    fee_brl = np.round(fee * rate, 2)
    removed_fee = float(fee_brl[pdv.to_numpy()].sum())
    orders.loc[pdv, "total_amount"] = np.round(orders.loc[pdv, "total_amount"] - orders.loc[pdv, "shipping_fee"], 2)
    orders.loc[pdv, "_total_brl"] = np.round(orders.loc[pdv, "_total_brl"] - fee_brl[pdv.to_numpy()], 2)
    orders.loc[pdv, "shipping_fee"] = 0.0
    tables["raw_shop.orders"] = orders

    total = orders.set_index("order_id")["total_amount"]
    for name in ("raw_shop.payments", "raw_shop.refunds"):
        df = tables[name].copy()
        hit = df["order_id"].isin(ids)
        df.loc[hit, "amount"] = df.loc[hit, "order_id"].map(total).to_numpy(float)
        tables[name] = df

    freight = tables["raw_logistics.freight_charges"]
    refs = {f"PED-{o:06d}" for o in ids}
    drop = freight["reference"].isin(refs)
    removed_freight = float(freight.loc[drop, "freight_cost_brl"].sum())
    tables["raw_logistics.freight_charges"] = freight[~drop].reset_index(drop=True)

    return {"pedidos_pdv": int(pdv.sum()), "frete_removido_brl": round(removed_freight, 2),
            "taxa_de_entrega_removida_brl": round(removed_fee, 2)}


# ---------------------------------------------------------------------------------------------------------- stock
# Step 3.3, part 2: the store stock system. Each PDV carries the SKUs it sells. It opens the period with about six weeks
# of stock, and every Monday it orders up to six weeks of cover, based on the last four weeks of sales. The delivery
# arrives 2 to 9 days later (7 to 14 abroad) and the supplier sometimes ships short (fill rate 80% to 100%).
# When a day's sales would take the stock below zero, a same-day transfer from the distribution center covers it.
# The system records only what comes in. Units leave on the sales (orders paid or later refunded, on the order date)
# and come back on full refunds (refund_type refund, the bottle is returned; a chargeback returns nothing).
# The dbt model rebuilds the daily stock from the entries, the sales and the returns.

STOCK = "raw_retail.stock_moves"
SEED = Path(__file__).resolve().parents[1] / "dbt" / "seeds" / "pdv_lojas.csv"
COVER_WEEKS = 6


def store_of_customer(customers: pd.DataFrame) -> pd.Series:
    """customer_id -> pdv_id, by the customer's state in Brazil or country abroad (the seed is one store per place)."""
    seed = pd.read_csv(SEED, dtype=str)
    by_place = {(r.country_code, r.state if isinstance(r.state, str) else "--"): r.pdv_id for r in seed.itertuples()}
    place = list(zip(customers["country_code"], customers["state"].fillna("--")))
    return pd.Series([by_place.get(p) for p in place], index=customers["customer_id"].to_numpy())


def build_stock(sim, tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    rng = sim.rng("pdv.stock")
    tz = "America/Sao_Paulo"
    orders = tables["raw_shop.orders"]
    pdv = orders[orders["utm_campaign"].isna() & orders["status"].isin(["paid", "refunded"])]
    store = store_of_customer(tables["raw_shop.customers"])
    sku = tables["raw_shop.products"].set_index("product_id")["sku"]
    launch = tables["raw_shop.products"].set_index("sku")["launched_on"].map(pd.Timestamp)
    days = pd.date_range(sim.start, sim.end, freq="D")
    n = len(days)

    head = pd.DataFrame({"order_id": pdv["order_id"].to_numpy(), "pdv_id": pdv["customer_id"].map(store).to_numpy(),
                         "day": pd.to_datetime(pdv["created_at"]).dt.tz_convert(tz).dt.tz_localize(None).dt.normalize().to_numpy()})
    items = tables["raw_shop.order_items"].merge(head, on="order_id")
    items["sku"] = items["product_id"].map(sku)
    items["d"] = ((items["day"] - days[0]).dt.days).astype(int)
    sold = items.groupby(["pdv_id", "sku", "d"])["quantity"].sum()

    refunds = tables["raw_shop.refunds"]
    back = refunds[(refunds["refund_type"] == "refund") & refunds["order_id"].isin(
        orders.loc[orders["status"] == "refunded", "order_id"])][["order_id", "refunded_at"]]
    back = back.sort_values("refunded_at").drop_duplicates("order_id")   # the bottle comes back once, on the first refund
    back = back.merge(items[["order_id", "pdv_id", "sku", "quantity"]], on="order_id")
    back["d"] = (pd.to_datetime(back["refunded_at"]).dt.tz_convert(tz).dt.tz_localize(None).dt.normalize() - days[0]).dt.days
    returned = back[back["d"] < n].groupby(["pdv_id", "sku", "d"])["quantity"].sum()

    abroad = set(pd.read_csv(SEED, dtype=str).query("country_code != 'BR'")["pdv_id"])
    mondays_set = set(np.flatnonzero(days.dayofweek == 0).tolist())
    rows = []
    for (pid, code), s in sold.groupby(level=[0, 1]):
        out = np.zeros(n, int)
        out[s.index.get_level_values(2)] = s.to_numpy()
        ret = np.zeros(n, int)
        if (pid, code) in returned.index:
            r = returned.loc[(pid, code)]
            ret[r.index.to_numpy()] = r.to_numpy()
        first = int(np.flatnonzero(out)[0])
        start = max(0, int((launch[code] - days[0]).days)) if launch[code] > days[0] else 0
        start = min(start, first)
        weekly = out.sum() / max(1, (n - start) / 7)
        incoming = np.zeros(n + 20, int)
        opening = int(np.ceil(weekly * COVER_WEEKS * rng.uniform(0.9, 1.2))) or 1
        rows.append((pid, code, start, "abertura", opening))
        stock, lead = 0, (7, 15) if pid in abroad else (2, 10)
        for d in range(n):
            stock += incoming[d] + (opening if d == start else 0)
            if d >= start and d in mondays_set and d > start:
                recent = out[max(start, d - 28):d].sum() / max(1, min(28, d - start)) * 7
                pipeline = incoming[d + 1:].sum()
                want = int(np.ceil(max(recent, weekly * 0.5) * COVER_WEEKS)) - stock - pipeline
                if want > 0:
                    arrive = d + int(rng.integers(*lead))
                    qty = max(1, int(round(want * rng.uniform(0.8, 1.0))))
                    if arrive < n:
                        incoming[arrive] += qty
                        rows.append((pid, code, arrive, "reposicao", qty))
            if stock < out[d]:
                need = int(out[d] - stock + np.ceil(weekly))
                stock += need
                rows.append((pid, code, d, "transferencia", need))
            stock += ret[d] - out[d]
    moves = pd.DataFrame(rows, columns=["store_code", "sku", "d", "move_type", "quantity"])
    moves = moves.groupby(["store_code", "sku", "d", "move_type"], as_index=False)["quantity"].sum()
    moves = moves.sort_values(["d", "store_code", "sku", "move_type"]).reset_index(drop=True)
    moves.insert(0, "move_id", np.arange(1, len(moves) + 1))
    moves["moved_on"] = (days[0] + pd.to_timedelta(moves.pop("d"), unit="D")).dt.date
    moves["quantity"] = moves["quantity"].astype("int32")
    return {STOCK: moves[["move_id", "store_code", "sku", "moved_on", "move_type", "quantity"]]}


def stock_kpis(tables: dict[str, pd.DataFrame]) -> dict[str, float]:
    moves = tables[STOCK]
    by = moves.groupby("move_type")["quantity"].sum()
    return {"estoque_entradas_un": int(by.sum()), "estoque_transferencias_un": int(by.get("transferencia", 0)),
            "estoque_reposicoes": int((moves["move_type"] == "reposicao").sum())}
