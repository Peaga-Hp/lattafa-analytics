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
