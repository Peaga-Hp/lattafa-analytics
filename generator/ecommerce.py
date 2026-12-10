"""E-commerce operations (step 3.4): the stock of the e-commerce's distribution centre and the online funnel.

Three things the sales tables do not have:

* Distribution centre (CD) stock. An inventory count on the first day, then the purchase orders to the brand: placed
  on Mondays when the stock plus what is on the way falls below the target cover, imported by sea (25 to 45 days),
  so some orders are still on the way when the period ends (received_on empty). When the shelf would run out before a
  shipment lands, an emergency air order arrives the same week. Each SKU has its own target cover, so at the end some
  are short, some healthy and some with too much stock. The CD ships the online orders (paid or refunded, on the
  order date) and takes back the refunded bottles; the PDV counters have their own stock (raw_retail).
* Impressions and clicks of the ad platforms, written into the platform reports. They are built from the orders each
  campaign brought, with each channel's usual click-to-order rate and click-through rate, so the cost per click and
  the funnel come out plausible.
* The site's daily events (GA4 export, paid media only): sessions, add to cart, begin checkout and purchase. purchase
  is the online orders placed that day (any status); the approved ones come from the orders table.

Deterministic: own random streams ("ecom.stock", "ecom.funnel").
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PO = "raw_logistics.purchase_orders"
COUNT = "raw_logistics.inventory_counts"
WEB = "raw_web.ga4_daily"
TZ = "America/Sao_Paulo"

# ad platform report: (table, date column, impressions column, clicks column)
PLATFORMS = {
    "meta": ("raw_ads.meta_ads_daily", "date_start", "impressions", "clicks"),
    "google": ("raw_ads.google_ads_daily", "segments_date", "metrics_impressions", "metrics_clicks"),
    "tiktok": ("raw_ads.tiktok_ads_daily", "stat_time_day", "impressions", "clicks"),
    "linkedin": ("raw_ads.linkedin_ads_daily", "date_range_start", "impressions", "clicks"),
}
# click -> placed order rate and click-through rate of each channel (orders of magnitude of retail benchmarks)
CLICK_TO_ORDER = {"google_search": 0.030, "google_shopping": 0.022, "meta_ads": 0.012, "tiktok_ads": 0.008}
CTR = {"google_search": 0.045, "google_shopping": 0.011, "meta_ads": 0.013, "tiktok_ads": 0.009,
       "google_search_b2b": 0.035, "linkedin_ads": 0.005}
CPC_B2B = {"google_search_b2b": 7.5, "linkedin_ads": 11.0}   # BRL; B2B leads are not online orders
COVER_WEEKS = (6.5, 13.0)      # target cover of each SKU (stock plus what is on the way), drawn once: some lean, some heavy
LEAD = (25, 46)                # sea freight from the brand, days
AIR = (3, 7)                   # emergency air order, days


def _local_day(ts: pd.Series) -> pd.Series:
    return pd.to_datetime(ts).dt.tz_convert(TZ).dt.tz_localize(None).dt.normalize()


def online_orders(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """B2C orders that came through a campaign: the e-commerce, shipped from the CD."""
    o = tables["raw_shop.orders"]
    return o[o["utm_campaign"].notna()]


# ------------------------------------------------------------------------------------------------ stock
def build_stock(sim, tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    rng = sim.rng("ecom.stock")
    days = pd.date_range(sim.start, sim.end, freq="D")
    n = len(days)
    orders = online_orders(tables)
    shipped = orders[orders["status"].isin(["paid", "refunded"])]
    sku_of = tables["raw_shop.products"].set_index("product_id")["sku"]
    launch = tables["raw_shop.products"].set_index("sku")["launched_on"].map(pd.Timestamp)

    head = pd.DataFrame({"order_id": shipped["order_id"].to_numpy(), "day": _local_day(shipped["created_at"]).to_numpy()})
    items = tables["raw_shop.order_items"].merge(head, on="order_id")
    items["sku"] = items["product_id"].map(sku_of)
    items["d"] = (items["day"] - days[0]).dt.days.astype(int)
    sold = items.groupby(["sku", "d"])["quantity"].sum()

    refunds = tables["raw_shop.refunds"]
    back = refunds[(refunds["refund_type"] == "refund") & refunds["order_id"].isin(
        orders.loc[orders["status"] == "refunded", "order_id"])][["order_id", "refunded_at"]]
    back = back.sort_values("refunded_at").drop_duplicates("order_id")
    back = back.merge(items[["order_id", "sku", "quantity"]], on="order_id")
    back["d"] = (_local_day(back["refunded_at"]) - days[0]).dt.days
    returned = back[back["d"] < n].groupby(["sku", "d"])["quantity"].sum()

    mondays = set(np.flatnonzero(days.dayofweek == 0).tolist())
    pos, counts = [], []
    for code in sorted(sold.index.get_level_values(0).unique()):
        out = np.zeros(n, int)
        s = sold.loc[code]
        out[s.index.to_numpy()] = s.to_numpy()
        ret = np.zeros(n, int)
        if code in returned.index.get_level_values(0):
            r = returned.loc[code]
            ret[r.index.to_numpy()] = r.to_numpy()
        start = max(0, int((launch[code] - days[0]).days)) if launch[code] > days[0] else 0
        start = min(start, int(np.flatnonzero(out)[0]))
        weekly = out.sum() / max(1, (n - start) / 7)
        cover = rng.uniform(*COVER_WEEKS)
        opening = int(np.ceil(weekly * cover * rng.uniform(0.9, 1.15))) or 1
        if start == 0:
            counts.append((code, days[0].date(), opening))
        else:   # launched in the period: the launch shipment is the first purchase order, received on the launch day
            pos.append((code, start - int(rng.integers(*LEAD)), start, start, opening, "importacao"))
        incoming = np.zeros(n + 60, int)
        stock = 0
        for d in range(n):
            stock += incoming[d] + (opening if d == start else 0)
            if d > start and d in mondays:
                recent = out[max(start, d - 28):d].sum() / max(1, min(28, d - start)) * 7
                pipeline = incoming[d + 1:].sum()
                # The buyer plans on the forecast, not on the last weeks: the demand from now until this order lands
                # plus the cover after it, seasonal peaks (Black Friday, Christmas, Mother's Day) included. The forecast
                # is the actual demand with an error of up to 15%; past the last day it runs at the recent pace.
                lead = int(rng.integers(*LEAD))
                horizon = lead + int(round(cover * 7))
                ahead = out[d:min(n, d + horizon)].sum() + max(0, d + horizon - n) * recent / 7
                need_ahead = max(ahead, weekly * 0.5 * horizon / 7) * rng.uniform(0.9, 1.15)
                want = int(np.ceil(need_ahead)) - stock - pipeline
                if want > max(1, recent):   # orders in lots of at least a week of sales
                    qty = max(1, int(round(want * rng.uniform(0.85, 1.05))))
                    incoming[d + lead] += qty
                    pos.append((code, d, d + lead, d + lead if d + lead < n else None, qty, "importacao"))
            if stock < out[d]:   # the shelf would run out today: an air order placed a few days ago lands
                need = int(out[d] - stock + np.ceil(weekly))
                stock += need
                pos.append((code, d - int(rng.integers(*AIR)), d, d, need, "emergencia"))
            stock += ret[d] - out[d]

    po = pd.DataFrame(pos, columns=["sku", "o", "e", "r", "quantity", "po_type"])
    po = po.sort_values(["o", "sku", "po_type"], kind="stable").reset_index(drop=True)
    base = days[0]
    po.insert(0, "po_id", [f"PC-{k:05d}" for k in range(1, len(po) + 1)])
    po["ordered_on"] = (base + pd.to_timedelta(po.pop("o"), unit="D")).dt.date
    po["expected_on"] = (base + pd.to_timedelta(po.pop("e"), unit="D")).dt.date
    r = po.pop("r")
    po["received_on"] = [None if pd.isna(v) else (base + pd.Timedelta(days=int(v))).date() for v in r]
    po["quantity"] = po["quantity"].astype("int32")
    cnt = pd.DataFrame(counts, columns=["sku", "counted_on", "quantity"])
    cnt.insert(0, "count_id", np.arange(1, len(cnt) + 1))
    cnt["quantity"] = cnt["quantity"].astype("int32")
    return {PO: po[["po_id", "sku", "po_type", "ordered_on", "expected_on", "received_on", "quantity"]],
            COUNT: cnt[["count_id", "sku", "counted_on", "quantity"]]}


# ------------------------------------------------------------------------------------------------ funnel
def _round(rng: np.random.Generator, x: np.ndarray) -> np.ndarray:
    """Stochastic rounding: the totals stay right without a bias to round numbers."""
    x = np.maximum(x, 0)
    fl = np.floor(x)
    return (fl + (rng.random(len(x)) < x - fl)).astype("int64")


def build_funnel(sim, tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Fills impressions and clicks in the platform reports and builds the GA4 daily table."""
    rng = sim.rng("ecom.funnel")
    camp = tables["raw_ads.campaigns"].set_index("campaign_name")["channel"]
    orders = online_orders(tables)
    placed = pd.DataFrame({"campaign_name": orders["utm_campaign"].to_numpy(),
                           "date": _local_day(orders["created_at"]).dt.date.to_numpy()})
    placed = placed.groupby(["campaign_name", "date"]).size().rename("orders")
    out: dict[str, pd.DataFrame] = {}
    web = []
    for key, (table, dcol, icol, ccol) in PLATFORMS.items():
        rep = tables[table].copy()
        rep["_date"] = pd.to_datetime(rep[dcol]).dt.date
        rep["_channel"] = rep["campaign_name"].map(camp).to_numpy()
        spend = {"meta": "spend", "google": "metrics_cost_micros", "tiktok": "spend", "linkedin": "cost_in_usd"}[key]
        rep["_w"] = rep[spend].astype(float).clip(lower=0) + 1e-9
        rep = rep.merge(placed.reset_index().rename(columns={"date": "_date"}), on=["campaign_name", "_date"], how="left")
        rep["orders"] = rep["orders"].fillna(0)
        rep["_month"] = pd.to_datetime(rep["_date"]).dt.to_period("M")
        clicks = np.zeros(len(rep))
        for (cname, _), g in rep.groupby(["campaign_name", "_month"]):
            ch = camp.get(cname)
            share = g["_w"] / g["_w"].sum()
            if ch in CLICK_TO_ORDER:   # B2C: clicks that explain the month's orders, spread like the spend
                total = g["orders"].sum() / (CLICK_TO_ORDER[ch] * rng.uniform(0.85, 1.15))
                if total == 0:
                    total = g["_w"].sum() / (1e6 if key == "google" else 1) / 1.4
            else:                      # B2B: cost per click
                total = g["_w"].sum() / (1e6 if key == "google" else 1) / CPC_B2B.get(ch, 9.0) * (5.6 if key == "linkedin" else 1)
            clicks[g.index] = total * share * rng.lognormal(0, 0.12, len(g))
        rep[ccol] = _round(rng, clicks)
        ctr = rep["_channel"].map(CTR).fillna(0.01).to_numpy() * rng.lognormal(0, 0.15, len(rep))
        rep[icol] = np.maximum(rep[ccol], _round(rng, rep[ccol] / ctr))
        b2c = rep["_channel"].isin(list(CLICK_TO_ORDER))
        if b2c.any():
            w = rep[b2c]
            m = len(w)
            purchase = w["orders"].to_numpy().astype(int)
            # checkout -> order 45-65% (worse on unstable payment days, seen as cancellations later); cart -> checkout
            # 38-55%; the cart never above 18% of the sessions; sessions are 82-92% of the clicks
            sessions = _round(rng, w[ccol].to_numpy() * rng.uniform(0.82, 0.92, m))
            checkout = np.maximum(purchase, _round(rng, purchase / rng.uniform(0.45, 0.65, m)))
            cart = np.maximum(checkout, _round(rng, checkout / rng.uniform(0.38, 0.55, m)))
            sessions = np.maximum(sessions, np.ceil(cart / 0.18).astype("int64"))
            web.append(pd.DataFrame({"event_date": w["_date"].to_numpy(), "utm_campaign": w["campaign_name"].to_numpy(),
                                     "sessions": sessions, "add_to_cart": cart, "begin_checkout": checkout,
                                     "purchase": purchase}))
        rep[icol] = rep[icol].astype("int64")
        out[table] = rep.drop(columns=[c for c in rep.columns if c.startswith("_")] + ["orders"])
    ga = pd.concat(web, ignore_index=True).groupby(["event_date", "utm_campaign"], as_index=False).sum()
    ga = ga.sort_values(["event_date", "utm_campaign"]).reset_index(drop=True)
    out[WEB] = ga
    return out


def ecommerce_kpis(tables: dict[str, pd.DataFrame]) -> dict[str, float]:
    po, ga = tables[PO], tables[WEB]
    meta = tables["raw_ads.meta_ads_daily"]
    return {"pedidos_de_compra": len(po), "pedidos_emergencia": int((po["po_type"] == "emergencia").sum()),
            "pedidos_a_caminho_no_fim": int(po["received_on"].isna().sum()),
            "ga4_carrinho_por_sessao": round(ga["add_to_cart"].sum() / ga["sessions"].sum(), 3),
            "ga4_compra_por_checkout": round(ga["purchase"].sum() / ga["begin_checkout"].sum(), 3),
            "meta_ctr": round(meta["clicks"].sum() / meta["impressions"].sum(), 4)}
