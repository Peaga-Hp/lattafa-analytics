"""Export what the dashboard reads (step 3.2): one static JSON per tab in dashboard/data/.

The site never talks to the database. Each series has one value per month of the period (December 2025 to
November 2026); the page adds months up for the quarter and the year. Ratios (CAC, ROI, ticket) travel as numerator
and denominator so they can be added up again.

Run: python scripts/export_dashboard.py   (reads the database in .env)
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from loader import db  # noqa: E402

OUT = ROOT / "dashboard" / "data"
IMAGES = ROOT / "dashboard" / "img"
MONTHS = [date(2025, 12, 1)] + [date(2026, m, 1) for m in range(1, 12)]
LINES = ("b2c", "b2b", "total")
KPIS = ("receita_nova", "receita_liquida_nova", "receita_mensal", "lucro_novo", "lucro_mensal", "roi", "cac")


def num(value) -> float | None:
    if value is None:
        return None
    return round(float(value), 4) if isinstance(value, (Decimal, float)) else value


def series() -> list:
    return [0.0] * len(MONTHS)


def idx(month) -> int | None:
    month = month.date() if isinstance(month, datetime) else month
    return MONTHS.index(month) if month in MONTHS else None


def rows(cur, sql: str, params: tuple = ()) -> list[tuple]:
    cur.execute(sql, params)
    return cur.fetchall()


def kpis(cur) -> dict:
    out = {k: {line: {"actual": [None] * 12, "target": [None] * 12} for line in LINES} for k in KPIS}
    for month, kpi, line, actual, target in rows(cur, """
        select month, kpi, business_line, actual, target from marts.mart_kpi_targets
        where channel = 'all' and kpi = any(%s) and actual is not null""", (list(KPIS),)):
        i = idx(month)
        if i is not None and line in LINES:
            out[kpi][line]["actual"][i] = num(actual)
            out[kpi][line]["target"][i] = num(target)
    return out


def parts(cur) -> dict:
    """Numerators and denominators to add the ratios up over a quarter or a year."""
    out = {name: {line: {"num": series(), "den": series()} for line in LINES} for name in ("roi", "cac", "ticket")}
    for month, line, cm, costs, acq, new, rev, sales in rows(cur, """
        select month, business_line, sum(contribution_margin), sum(marketing + commercial_team + cogs + shipping_net),
               sum(marketing + commercial_team), sum(new_count), sum(new_revenue), sum(sales_count)
        from marts.mart_acquisition_monthly group by 1, 2"""):
        i = idx(month)
        if i is None:
            continue
        for target_line in (line, "total"):
            for name, a, b in (("roi", cm, costs), ("cac", acq, new), ("ticket", rev, sales)):
                out[name][target_line]["num"][i] += float(a)
                out[name][target_line]["den"][i] += float(b)
    return out


def media(cur) -> list[dict]:
    """Sales, revenue and new customers by acquisition channel. In B2C a sale is new when it is the first order of a
    customer who signed up in the period, the same rule as the CAC (int_acquisition_costs); in B2B every contract is
    a new store."""
    out = {}
    def slot(line, channel):
        return out.setdefault((line, channel), {"line": line, "channel": channel, "sales_new": series(),
                                                "sales_repeat": series(), "revenue_new": series(),
                                                "revenue_repeat": series(), "spend": series(),
                                                "new_customers": series()})
    for month, channel, first, sales, revenue in rows(cur, """
        with ranked as (
            select o.status, o.order_date, o.net_revenue_brl, coalesce(o.campaign_channel, 'sem_custo') as channel,
                   c.created_at >= '2025-12-01'
                   and row_number() over (partition by o.customer_id order by o.created_at) = 1 as is_first
            from intermediate.int_orders_enriched o join staging.stg_shop__customers c using (customer_id)
            where o.status in ('paid', 'refunded')
        ),
        paid as (select * from ranked where status = 'paid')
        select date_trunc('month', order_date)::date, channel, is_first, count(*), sum(net_revenue_brl)
        from paid group by 1, 2, 3"""):
        i = idx(month)
        if i is None:
            continue
        s = slot("b2c", channel)
        s["sales_new" if first else "sales_repeat"][i] += int(sales)
        s["revenue_new" if first else "revenue_repeat"][i] += float(revenue)
    for month, channel, sales, revenue in rows(cur, """
        select date_trunc('month', signed_on)::date, coalesce(lead_source, 'nao_informado'), count(*), sum(total_value)
        from intermediate.int_deals_contracts where not is_legacy group by 1, 2"""):
        i = idx(month)
        if i is not None:
            s = slot("b2b", channel)
            s["sales_new"][i] += int(sales)
            s["revenue_new"][i] += float(revenue)
    # New customers come from the CAC denominator, so the chart and the CAC count the same people.
    for month, line, channel, spend, new in rows(cur, """
        select month, business_line, channel, sum(marketing), sum(new_count) from marts.mart_acquisition_monthly
        group by 1, 2, 3"""):
        i = idx(month)
        if i is not None:
            slot(line, channel)["spend"][i] += float(spend)
            slot(line, channel)["new_customers"][i] += int(new)
    for s in out.values():
        for k in ("revenue_new", "revenue_repeat", "spend"):
            s[k] = [round(v, 2) for v in s[k]]
    return sorted(out.values(), key=lambda s: (s["line"], s["channel"]))


def products(cur) -> list[dict]:
    photos = {p.stem for p in (IMAGES / "products").glob("*.webp") if "@" not in p.stem}
    found = {}
    for sku, name, category, month, qty, revenue in rows(cur, """
        select p.sku, p.product_name, p.category, date_trunc('month', i.date_day)::date, sum(i.quantity), sum(i.gross_amount_brl)
        from marts.fct_order_items i join marts.dim_product_b2c p using (product_key)
        where i.status = 'paid' group by 1, 2, 3, 4"""):
        p = found.setdefault(sku, {"sku": sku, "name": name, "category": category, "photo": sku in photos,
                                   "units": series(), "revenue": series()})
        i = idx(month)
        if i is not None:
            p["units"][i] += qty
            p["revenue"][i] += float(revenue)
    for p in found.values():
        p["revenue"] = [round(v, 2) for v in p["revenue"]]
    return sorted(found.values(), key=lambda p: p["sku"])


def plans(cur) -> list[dict]:
    found = {}
    for name, month, contracts, revenue in rows(cur, """
        with main_line as (
            select distinct on (contract_id) contract_id, product_id
            from staging.stg_billing__contract_items order by contract_id, monthly_amount desc, line_number
        )
        select p.product_name, date_trunc('month', k.signed_on)::date, count(*), sum(k.total_value)
        from intermediate.int_deals_contracts k
        join main_line m using (contract_id)
        join marts.dim_product_b2b p on p.product_id = m.product_id
        where not k.is_legacy group by 1, 2"""):
        p = found.setdefault(name, {"name": name, "units": series(), "revenue": series()})
        i = idx(month)
        if i is not None:
            p["units"][i] += contracts
            p["revenue"][i] += float(revenue)
    return list(found.values())


def sellers(cur) -> list[dict]:
    photos = {p.stem for p in (IMAGES / "sellers").glob("*.webp") if "@" not in p.stem}
    found = {}
    for uid, name, role, hired, left in rows(cur, """
        select user_id, full_name, role, hired_on, terminated_on from marts.dim_seller where user_id > 0"""):
        found[uid] = {"id": uid, "name": name, "role": role, "photo": f"seller-{uid:02d}" in photos,
                      "left": left is not None, "units": series(), "revenue": series()}
    for uid, month, contracts, revenue in rows(cur, """
        select closer_user_id, date_trunc('month', signed_on)::date, count(*), sum(total_value)
        from intermediate.int_deals_contracts where not is_legacy group by 1, 2"""):
        i = idx(month)
        if i is not None and uid in found:
            found[uid]["units"][i] += contracts
            found[uid]["revenue"][i] += float(revenue)
    return sorted(found.values(), key=lambda s: s["id"])


def status(cur) -> dict:
    out = {"b2c": {"paid": series(), "canceled": series(), "refunded": series()},
           "b2b": {"active": series(), "canceled": series()}}
    for month, st, n in rows(cur, "select date_trunc('month', date_day)::date, status, count(*) from marts.fct_orders group by 1, 2"):
        i = idx(month)
        if i is not None and st in out["b2c"]:
            out["b2c"][st][i] += n
    for month, canceled, n in rows(cur, """
        select date_trunc('month', signed_on)::date, canceled_on is not null, count(*)
        from intermediate.int_deals_contracts where not is_legacy group by 1, 2"""):
        i = idx(month)
        if i is not None:
            out["b2b"]["canceled" if canceled else "active"][i] += n
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = db.connect()
    with conn.cursor() as cur:
        data = {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "months": [m.strftime("%Y-%m") for m in MONTHS],
            "kpi": kpis(cur), "parts": parts(cur), "media": media(cur),
            "products": products(cur), "plans": plans(cur), "sellers": sellers(cur), "status": status(cur),
        }
    conn.close()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "vendas.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
