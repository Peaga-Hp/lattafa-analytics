"""Export what the dashboard reads (step 3.2): one static JSON per tab in dashboard/data/.

The site never talks to the database. Every series has one value per day of the period (1 December 2025 to
30 November 2026), so the page can add up any date range. What only exists per month (targets, payroll, B2B invoices,
B2B product cost) is spread evenly over the days of its month: a range with 10 of the 31 days of a month gets 10/31
of it. Ratios (CAC, ROI, ticket) travel as numerator and denominator; ratio targets travel as the month's ratio on
each day, and the page averages them over the days of the range.

Before writing, the script checks that every KPI added up over each month equals the monthly actual of
marts.mart_kpi_targets, so the daily split never changes a number already approved.

Run: python scripts/export_dashboard.py   (reads the database in .env)
"""
from __future__ import annotations

import calendar
import json
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from loader import db  # noqa: E402

OUT = ROOT / "dashboard" / "data"
IMAGES = ROOT / "dashboard" / "img"
START = date(2025, 12, 1)
DAYS = [START + timedelta(days=i) for i in range(365)]
MONTHS = [date(2025, 12, 1)] + [date(2026, m, 1) for m in range(1, 12)]
LINES = ("b2c", "b2b", "total")
SUM_KPIS = ("receita_nova", "receita_liquida_nova", "receita_mensal", "lucro_novo", "lucro_mensal")
RATIO_KPIS = ("roi", "cac")


def series() -> list:
    return [0.0] * len(DAYS)


def day(value) -> int | None:
    value = value.date() if isinstance(value, datetime) else value
    i = (value - START).days
    return i if 0 <= i < len(DAYS) else None


def month_days(month: date) -> list[int]:
    """Indexes of the days of a month inside the period."""
    n = calendar.monthrange(month.year, month.month)[1]
    return [i for i in (day(month + timedelta(days=k)) for k in range(n)) if i is not None]


def spread(target: list, month, amount) -> None:
    """Spread a monthly amount evenly over the days of its month."""
    month = month.date() if isinstance(month, datetime) else month
    idx = month_days(month)
    for i in idx:
        target[i] += float(amount) / len(idx)


def repeat(target: list, month, value) -> None:
    month = month.date() if isinstance(month, datetime) else month
    for i in month_days(month):
        target[i] = float(value)


def rows(cur, sql: str, params: tuple = ()) -> list[tuple]:
    cur.execute(sql, params)
    return cur.fetchall()


def rounded(values: list, digits: int = 2) -> list:
    return [None if v is None else (round(v, digits) if v % 1 else int(v)) for v in values]


def tax_rates(cur) -> dict:
    """Rate in force per month (the tax_rate macro)."""
    out = {}
    for month in MONTHS:
        out[month] = float(rows(cur, "select aliquota from ref.aliquotas where vigencia_inicio <= %s "
                                     "order by vigencia_inicio desc limit 1", (month,))[0][0])
    return out


def month_of(i: int) -> date:
    return DAYS[i].replace(day=1)


# ---------------------------------------------------------------- components of the KPIs, per line and day
def components(cur) -> dict:
    c = {k: {"b2c": series(), "b2b": series()} for k in (
        "acq_rev", "acq_cogs", "acq_ship", "acq_fee", "mkt", "comm", "new", "sales",
        "adm_rev", "adm_cogs", "adm_ship", "adm_fee")}
    c["other_payroll"] = series()
    # Acquisition DRE (mart_acquisition_monthly), B2C by order date
    for d, rev, cogs, ship, fee, sales in rows(cur, """
        select o.order_date,
               coalesce(sum(o.net_revenue_brl) filter (where o.status = 'paid'), 0),
               coalesce(sum(c.cogs_brl) filter (where o.status = 'paid'), 0),
               coalesce(sum(o.freight_cost_brl), 0),
               coalesce(sum(round(o.shipping_fee * o.fx_rate_buy, 2)) filter (where o.status = 'paid'), 0),
               count(*) filter (where o.status = 'paid')
        from intermediate.int_orders_enriched o left join intermediate.int_order_costs c using (order_id)
        where o.status in ('paid', 'refunded') group by 1"""):
        i = day(d)
        if i is None:
            continue
        for k, v in (("acq_rev", rev), ("acq_cogs", cogs), ("acq_ship", ship), ("acq_fee", fee), ("sales", sales)):
            c[k]["b2c"][i] += float(v)
    # B2B by signing date, the whole contract
    for d, rev, cogs, ship, sales in rows(cur, """
        select k.signed_on, sum(k.total_value), sum(c.cogs_brl), sum(c.shipping_cost_brl), count(*)
        from intermediate.int_deals_contracts k join intermediate.int_contract_costs c using (contract_id)
        where not k.is_legacy group by 1"""):
        i = day(d)
        if i is None:
            continue
        for k, v in (("acq_rev", rev), ("acq_cogs", cogs), ("acq_ship", ship), ("sales", sales)):
            c[k]["b2b"][i] += float(v)
    for d, line, spend in rows(cur, """
        select spend_date, business_line, sum(spend_brl) from intermediate.int_marketing_spend_unified group by 1, 2"""):
        i = day(d)
        if i is not None:
            c["mkt"][line][i] += float(spend)
    # New customers: the CAC rule (first order of a customer who signed up in the period); in B2B every contract
    for d, n in rows(cur, """
        select order_date, count(*) from (
            select distinct on (o.customer_id) o.order_date
            from intermediate.int_orders_enriched o join staging.stg_shop__customers s using (customer_id)
            where o.status in ('paid', 'refunded') and s.created_at >= '2025-12-01'
            order by o.customer_id, o.created_at) f group by 1"""):
        i = day(d)
        if i is not None:
            c["new"]["b2c"][i] += n
    c["new"]["b2b"] = list(c["sales"]["b2b"])
    for month, area, amount in rows(cur, """
        select payroll_month, area = 'commercial', sum(base_salary + commission + employer_charges)
        from staging.stg_finance__payroll_monthly group by 1, 2"""):
        spread(c["comm"]["b2b"] if area else c["other_payroll"], month, amount)
    # Administrative DRE (mart_admin_monthly): B2C sales on the purchase day, refunds on the refund day
    for d, rev, cogs, fee in rows(cur, """
        select o.order_date, sum(o.net_revenue_brl), coalesce(sum(c.cogs_brl), 0), sum(round(o.shipping_fee * o.fx_rate_buy, 2))
        from intermediate.int_orders_enriched o left join intermediate.int_order_costs c using (order_id)
        where o.status in ('paid', 'refunded') group by 1"""):
        i = day(d)
        if i is not None:
            c["adm_rev"]["b2c"][i] += float(rev)
            c["adm_cogs"]["b2c"][i] += float(cogs)
            c["adm_fee"]["b2c"][i] += float(fee)
    for d, rev, cogs, fee in rows(cur, """
        select r.date_day, sum(r.net_revenue_reversed_brl), sum(c.cogs_brl * r.amount / o.total_amount), sum(r.shipping_fee_reversed_brl)
        from marts.fct_refunds r join intermediate.int_orders_enriched o using (order_id)
        join intermediate.int_order_costs c using (order_id) group by 1"""):
        i = day(d)
        if i is not None:
            c["adm_rev"]["b2c"][i] -= float(rev)
            c["adm_cogs"]["b2c"][i] -= float(cogs)
            c["adm_fee"]["b2c"][i] -= float(fee)
    for month, amount in rows(cur, "select competence_month, sum(amount) from staging.stg_billing__invoices group by 1"):
        spread(c["adm_rev"]["b2b"], month, amount)
    for month, cogs in rows(cur, """
        select v.competence_month, sum(i.quantity * c.unit_cost_brl)
        from staging.stg_billing__invoices v
        join staging.stg_billing__contract_items i using (contract_id)
        join staging.stg_billing__b2b_products p using (product_id)
        join staging.stg_finance__product_costs c on c.product_code = p.product_code and c.cost_month = v.competence_month
        group by 1"""):
        spread(c["adm_cogs"]["b2b"], month, cogs)
    for d, b2c, b2b in rows(cur, """
        select shipped_on, coalesce(sum(freight_cost_brl) filter (where order_id is not null), 0),
               coalesce(sum(freight_cost_brl) filter (where order_id is null), 0)
        from staging.stg_logistics__freight_charges group by 1"""):
        i = day(d)
        if i is not None:
            c["adm_ship"]["b2c"][i] += float(b2c)
            c["adm_ship"]["b2b"][i] += float(b2b)
    return c


def kpis(cur, c: dict, rate: dict) -> tuple[dict, dict]:
    """Daily actual and target of each KPI, and the parts of the ratios."""
    r = [rate[month_of(i)] for i in range(len(DAYS))]
    out = {k: {ln: {"actual": series(), "target": series()} for ln in LINES} for k in SUM_KPIS}
    out.update({k: {ln: {"target": series()} for ln in LINES} for k in RATIO_KPIS})
    parts = {n: {ln: {"num": series(), "den": series()} for ln in LINES} for n in ("roi", "cac", "ticket")}
    for i in range(len(DAYS)):
        cm_total = 0.0
        for ln in ("b2c", "b2b"):
            g = lambda k: c[k][ln][i]  # noqa: E731
            rev, tax = g("acq_rev"), g("acq_rev") * r[i]
            ship_net = g("acq_ship") - g("acq_fee")
            margin = rev - tax - g("acq_cogs") - ship_net - g("mkt") - g("comm")
            adm_margin = g("adm_rev") * (1 - r[i]) - g("adm_cogs") - (g("adm_ship") - g("adm_fee")) - g("mkt") - g("comm")
            cm_total += adm_margin
            values = {"receita_nova": rev, "receita_liquida_nova": rev - tax, "lucro_novo": margin,
                      "receita_mensal": g("adm_rev"), "lucro_mensal": adm_margin}
            pv = {"roi": (margin, g("mkt") + g("comm") + g("acq_cogs") + ship_net),
                  "cac": (g("mkt") + g("comm"), g("new")), "ticket": (rev, g("sales"))}
            for target_line in (ln, "total"):
                for k, v in values.items():
                    if not (k == "lucro_mensal" and target_line == "total"):
                        out[k][target_line]["actual"][i] += v
                for n, (a, b) in pv.items():
                    parts[n][target_line]["num"][i] += a
                    parts[n][target_line]["den"][i] += b
        out["lucro_mensal"]["total"]["actual"][i] = cm_total - c["other_payroll"][i]
    for month, kpi, line, target in rows(cur, """
        select month, kpi, business_line, target from marts.mart_kpi_targets
        where channel = 'all' and kpi = any(%s) and actual is not null""", (list(SUM_KPIS + RATIO_KPIS),)):
        if line in LINES:
            (spread if kpi in SUM_KPIS else repeat)(out[kpi][line]["target"], month, target)
    return out, parts


def check(cur, out: dict, parts: dict) -> None:
    """Every KPI added up over a month must equal the monthly actual of the mart."""
    bad = []
    for month, kpi, line, actual in rows(cur, """
        select month, kpi, business_line, actual from marts.mart_kpi_targets
        where channel = 'all' and kpi = any(%s) and actual is not null""", (list(SUM_KPIS + RATIO_KPIS),)):
        idx = month_days(month.date() if isinstance(month, datetime) else month)
        if kpi in SUM_KPIS:
            got = sum(out[kpi][line]["actual"][i] for i in idx)
        else:
            p = parts[kpi][line]
            got = sum(p["num"][i] for i in idx) / sum(p["den"][i] for i in idx)
        if abs(got - float(actual)) > max(1.0, abs(float(actual)) * 1e-6):
            bad.append((str(month)[:7], kpi, line, round(float(actual), 2), round(got, 2)))
    if bad:
        raise SystemExit("daily split does not add up to the monthly actual:\n" + "\n".join(map(str, bad[:20])))


def media(cur, c: dict) -> list[dict]:
    """Sales, revenue, spend and new customers by acquisition channel, per day. In B2C a sale is new when it is the first
    order of a customer who signed up in the period (the CAC rule); in B2B every contract is a new store. invest is
    the spend plus, for SDR prospecting, the SDRs' payroll."""
    out = {}

    def slot(line, channel):
        return out.setdefault((line, channel), {"line": line, "channel": channel, **{k: series() for k in (
            "sales_new", "sales_repeat", "revenue_new", "revenue_repeat", "spend", "invest", "new_customers")}})
    for d, channel, first, sales, revenue in rows(cur, """
        with ranked as (
            select o.status, o.order_date, o.net_revenue_brl, coalesce(o.campaign_channel, 'pdv_fisico') as channel,
                   s.created_at >= '2025-12-01'
                   and row_number() over (partition by o.customer_id order by o.created_at) = 1 as is_first
            from intermediate.int_orders_enriched o join staging.stg_shop__customers s using (customer_id)
            where o.status in ('paid', 'refunded')
        )
        select order_date, channel, is_first, count(*), sum(net_revenue_brl) from ranked where status = 'paid' group by 1, 2, 3"""):
        i = day(d)
        if i is not None:
            s = slot("b2c", channel)
            s["sales_new" if first else "sales_repeat"][i] += int(sales)
            s["revenue_new" if first else "revenue_repeat"][i] += float(revenue)
    for d, channel, first in rows(cur, """
        select order_date, channel, count(*) from (
            select distinct on (o.customer_id) o.order_date, coalesce(o.campaign_channel, 'pdv_fisico') as channel
            from intermediate.int_orders_enriched o join staging.stg_shop__customers s using (customer_id)
            where o.status in ('paid', 'refunded') and s.created_at >= '2025-12-01'
            order by o.customer_id, o.created_at) f group by 1, 2"""):
        i = day(d)
        if i is not None:
            slot("b2c", channel)["new_customers"][i] += first
    for d, channel, sales, revenue in rows(cur, """
        select signed_on, coalesce(lead_source, 'nao_informado'), count(*), sum(total_value)
        from intermediate.int_deals_contracts where not is_legacy group by 1, 2"""):
        i = day(d)
        if i is not None:
            s = slot("b2b", channel)
            s["sales_new"][i] += int(sales)
            s["revenue_new"][i] += float(revenue)
            s["new_customers"][i] += int(sales)
    for d, line, channel, spend in rows(cur, """
        select spend_date, business_line, channel, sum(spend_brl) from intermediate.int_marketing_spend_unified group by 1, 2, 3"""):
        i = day(d)
        if i is not None:
            slot(line, channel)["spend"][i] += float(spend)
            slot(line, channel)["invest"][i] += float(spend)
    for month, amount in rows(cur, """
        select payroll_month, sum(base_salary + commission + employer_charges) from staging.stg_finance__payroll_monthly
        where area = 'commercial' and job_title = 'SDR' group by 1"""):
        spread(slot("b2b", "outbound_sdr")["invest"], month, amount)
    for s in out.values():
        for k in ("sales_new", "sales_repeat", "revenue_new", "revenue_repeat", "spend", "invest", "new_customers"):
            s[k] = rounded(s[k])
    return sorted(out.values(), key=lambda s: (s["line"], s["channel"]))


def products(cur) -> list[dict]:
    """B2C products per day, and each product's revenue by origin per month (mix), for the stacked bars."""
    photos = {p.stem for p in (IMAGES / "products").glob("*.webp") if "@" not in p.stem}
    found = {}
    for sku, name, category, d, qty, revenue in rows(cur, """
        select p.sku, p.product_name, p.category, i.date_day, sum(i.quantity), sum(i.gross_amount_brl)
        from marts.fct_order_items i join marts.dim_product_b2c p using (product_key)
        where i.status = 'paid' group by 1, 2, 3, 4"""):
        p = found.setdefault(sku, {"sku": sku, "name": name, "category": category, "photo": sku in photos,
                                   "units": series(), "revenue": series(), "mix": {}})
        i = day(d)
        if i is not None:
            p["units"][i] += float(qty)
            p["revenue"][i] += float(revenue)
    for sku, month, channel, revenue in rows(cur, """
        select p.sku, date_trunc('month', i.date_day)::date, coalesce(o.campaign_channel, 'pdv_fisico'), sum(i.gross_amount_brl)
        from marts.fct_order_items i join marts.dim_product_b2c p using (product_key)
        join intermediate.int_orders_enriched o using (order_id)
        where i.status = 'paid' group by 1, 2, 3"""):
        if sku in found and month in MONTHS:
            found[sku]["mix"].setdefault(channel, [0.0] * 12)[MONTHS.index(month)] += float(revenue)
    for p in found.values():
        p["units"], p["revenue"] = rounded(p["units"]), rounded(p["revenue"])
        p["mix"] = {ch: rounded(v, 0) for ch, v in p["mix"].items()}
    return sorted(found.values(), key=lambda p: p["sku"])


def plans(cur) -> list[dict]:
    found = {}
    for name, d, channel, contracts, revenue in rows(cur, """
        with main_line as (
            select distinct on (contract_id) contract_id, product_id
            from staging.stg_billing__contract_items order by contract_id, monthly_amount desc, line_number
        )
        select p.product_name, k.signed_on, coalesce(k.lead_source, 'nao_informado'), count(*), sum(k.total_value)
        from intermediate.int_deals_contracts k
        join main_line m using (contract_id)
        join marts.dim_product_b2b p on p.product_id = m.product_id
        where not k.is_legacy group by 1, 2, 3"""):
        p = found.setdefault(name, {"name": name, "units": series(), "revenue": series(), "by_channel": {}})
        i = day(d)
        if i is not None:
            p["units"][i] += contracts
            p["revenue"][i] += float(revenue)
            p["by_channel"].setdefault(channel, series())[i] += float(revenue)
    for p in found.values():
        p["units"], p["revenue"] = rounded(p["units"]), rounded(p["revenue"])
        p["by_channel"] = {ch: rounded(v) for ch, v in p["by_channel"].items()}
    return list(found.values())


def sellers(cur) -> list[dict]:
    photos = {p.stem for p in (IMAGES / "sellers").glob("*.webp") if "@" not in p.stem}
    found = {}
    for uid, name, role, hired, left in rows(cur, """
        select user_id, full_name, role, hired_on, terminated_on from marts.dim_seller where user_id > 0"""):
        found[uid] = {"id": uid, "name": name, "role": role, "photo": f"seller-{uid:02d}" in photos,
                      "left": left is not None, "units": series(), "revenue": series()}
    for uid, d, contracts, revenue in rows(cur, """
        select closer_user_id, signed_on, count(*), sum(total_value)
        from intermediate.int_deals_contracts where not is_legacy group by 1, 2"""):
        i = day(d)
        if i is not None and uid in found:
            found[uid]["units"][i] += contracts
            found[uid]["revenue"][i] += float(revenue)
    for s in found.values():
        s["units"], s["revenue"] = rounded(s["units"]), rounded(s["revenue"])
    return sorted(found.values(), key=lambda s: s["id"])


def status(cur) -> dict:
    out = {"b2c": {"paid": series(), "canceled": series(), "refunded": series()},
           "b2b": {"active": series(), "canceled": series()}}
    for d, st, n in rows(cur, "select date_day, status, count(*) from marts.fct_orders group by 1, 2"):
        i = day(d)
        if i is not None and st in out["b2c"]:
            out["b2c"][st][i] += n
    for d, canceled, n in rows(cur, """
        select signed_on, canceled_on is not null, count(*)
        from intermediate.int_deals_contracts where not is_legacy group by 1, 2"""):
        i = day(d)
        if i is not None:
            out["b2b"]["canceled" if canceled else "active"][i] += n
    return {ln: {k: rounded(v) for k, v in g.items()} for ln, g in out.items()}


def stores(cur) -> dict:
    """Physical stores (PDV, step 3.3) for the map: location from marts.dim_pdv, paid counter sales and net revenue per
    day, and units per product per month (the best seller of any period comes from these). The real retailer behind
    each location stays out of the file: the dashboard shows the neutral name only."""
    found = {}
    for pid, name, cc, uf, city, hood, address, lat, lon, level, maps_url in rows(cur, """
        select pdv_id, pdv_nome, country_code, state, cidade, bairro, endereco, latitude, longitude, nivel_confianca, maps_url
        from marts.dim_pdv order by pdv_id"""):
        found[pid] = {"id": pid, "name": name, "country": cc, "state": uf, "city": city, "district": hood, "address": address,
                      "lat": float(lat), "lon": float(lon), "level": level, "maps_url": maps_url,
                      "orders": series(), "revenue": series(), "units": {},
                      "stock_open": [0] * len(DAYS), "stock_close": [0] * len(DAYS), "units_in": [0] * len(DAYS), "units_sold": [0] * len(DAYS),
                      "refunded": [0] * len(DAYS)}
    for pid, d, orders, revenue in rows(cur, """
        select p.pdv_id, o.date_day, count(*), sum(o.net_revenue_brl)
        from marts.fct_orders o join marts.dim_channel c using (channel_key) join marts.dim_pdv p using (geography_key)
        where c.channel = 'pdv_fisico' and o.status = 'paid' group by 1, 2"""):
        i = day(d)
        if i is not None:
            found[pid]["orders"][i] += int(orders)
            found[pid]["revenue"][i] += float(revenue)
    for pid, sku, month, units in rows(cur, """
        select p.pdv_id, b.sku, date_trunc('month', i.date_day)::date, sum(i.quantity)
        from marts.fct_order_items i join marts.dim_channel c using (channel_key)
        join marts.dim_pdv p using (geography_key) join marts.dim_product_b2c b using (product_key)
        where c.channel = 'pdv_fisico' and i.status = 'paid' group by 1, 2, 3"""):
        if month in MONTHS:
            found[pid]["units"].setdefault(sku, [0] * 12)[MONTHS.index(month)] += int(units)
    # Stock and refunds (3.3, part 2): opening and closing stock, units in and sold, refunded counter orders per day.
    for pid, d, s_open, s_close, u_in, u_sold, refunded in rows(cur, """
        select pdv_id, date_day, stock_open, stock_close, units_in, units_sold, orders_refunded
        from marts.fct_pdv_daily"""):
        i = day(d)
        if i is not None:
            st = found[pid]
            st["stock_open"][i], st["stock_close"][i] = int(s_open), int(s_close)
            st["units_in"][i], st["units_sold"][i], st["refunded"][i] = int(u_in), int(u_sold), int(refunded)
    for s in found.values():
        s["revenue"] = rounded(s["revenue"])
    return {"start": START.isoformat(), "days": len(DAYS), "months": [m.strftime("%Y-%m") for m in MONTHS],
            "stores": list(found.values())}


def ecommerce(cur) -> dict:
    """E-commerce tab (step 3.4): the distribution centre stock of each SKU per day (closing stock, units sold online,
    units received, units on the way and the day of the next arrival, as a day index that can pass the last day), the
    paid media funnel per channel and day, and the parts of each channel's ROI (contribution margin over its costs,
    monthly in marts.mart_acquisition_monthly, spread over the days like the other monthly values)."""
    photos = {p.stem for p in (IMAGES / "products").glob("*.webp") if "@" not in p.stem}
    found = {}
    for sku, name, category in rows(cur, "select sku, product_name, category from marts.dim_product_b2c order by sku"):
        found[sku] = {"sku": sku, "name": name, "category": category, "photo": sku in photos, "open": 0,
                      **{k: [0] * len(DAYS) for k in ("stock", "sold", "received", "on_order")}, "next": [None] * len(DAYS)}
    for sku, d, opening, close, sold, received, on_order, nxt in rows(cur, """
        select sku, date_day, stock_open, stock_close, units_sold, units_in, units_on_order, next_arrival_on
        from marts.fct_ecom_stock_daily order by sku, date_day"""):
        i = day(d)
        if i is None or sku not in found:
            continue
        p = found[sku]
        if i == 0:
            p["open"] = int(opening)
        p["stock"][i], p["sold"][i], p["received"][i], p["on_order"][i] = int(close), int(sold), int(received), int(on_order)
        p["next"][i] = (nxt - START).days if nxt else None
    items = [p for p in found.values() if any(p["stock"]) or any(p["sold"])]
    funnel = {}
    steps = ("impressions", "clicks", "sessions", "add_to_cart", "begin_checkout", "orders_placed", "orders_paid")
    for r in rows(cur, f"select date_day, channel, {', '.join(steps)} from marts.mart_ecom_funnel_daily"):
        i = day(r[0])
        if i is None:
            continue
        f = funnel.setdefault(r[1], {k: [0] * len(DAYS) for k in steps})
        for k, v in zip(steps, r[2:]):
            f[k][i] = int(v)
    roi = {}
    for month, channel, num, den in rows(cur, """
        select month, channel, contribution_margin, marketing + commercial_team + cogs + shipping_net
        from marts.mart_acquisition_monthly where business_line = 'b2c'"""):
        g = roi.setdefault(channel, {"num": series(), "den": series()})
        spread(g["num"], month, num)
        spread(g["den"], month, den)
    for g in roi.values():
        g["num"], g["den"] = rounded(g["num"]), rounded(g["den"])
    return {"start": START.isoformat(), "days": len(DAYS), "products": items, "funnel": funnel, "roi": roi}


def comercial(cur) -> dict:
    """Commercial tab (step 3.5): the B2B funnel per origin and campaign per day (clicks, leads, MQL, SAL, won) and each
    closer per day (deals received, contracts, LTV, monthly value, term months)."""
    steps = ("clicks", "leads", "mqls", "sals", "wins")
    funnel = {}
    for r in rows(cur, f"select date_day, origin, campaign, {', '.join(steps)} from marts.mart_b2b_funnel_daily"):
        i = day(r[0])
        if i is None:
            continue
        f = funnel.setdefault((r[1], r[2]), {"origin": r[1], "campaign": r[2], **{k: [0] * len(DAYS) for k in steps}})
        for k, v in zip(steps, r[3:]):
            f[k][i] = int(v)
    photos = {p.stem for p in (IMAGES / "sellers").glob("*.webp") if "@" not in p.stem}
    closers = {}
    for uid, name, left in rows(cur, "select user_id, full_name, terminated_on from marts.dim_seller where role = 'closer'"):
        closers[uid] = {"id": uid, "name": name, "photo": f"seller-{uid:02d}" in photos, "left": left is not None,
                        **{k: [0] * len(DAYS) for k in ("deals", "contracts", "ltv", "monthly", "term")}}
    for uid, d, deals, contracts, ltv, monthly, term in rows(cur, """
        select user_id, date_day, deals, contracts, ltv, monthly_value, term_months from marts.mart_closer_daily"""):
        i = day(d)
        if i is None or uid not in closers:
            continue
        c = closers[uid]
        c["deals"][i], c["contracts"][i], c["term"][i] = int(deals), int(contracts), int(term)
        c["ltv"][i], c["monthly"][i] = round(float(ltv), 2), round(float(monthly), 2)
    sdrs = {}
    for uid, name, left in rows(cur, "select user_id, full_name, terminated_on from marts.dim_seller where role = 'sdr'"):
        sdrs[uid] = {"id": uid, "name": name, "photo": f"seller-{uid:02d}" in photos, "left": left is not None,
                     **{k: [0] * len(DAYS) for k in ("leads", "mqls", "sals", "wins")}}
    for uid, d, leads, mqls, sals, wins in rows(cur, "select user_id, date_day, leads, mqls, sals, wins from marts.mart_sdr_daily"):
        i = day(d)
        if i is None or uid not in sdrs:
            continue
        s_ = sdrs[uid]
        s_["leads"][i], s_["mqls"][i], s_["sals"][i], s_["wins"][i] = int(leads), int(mqls), int(sals), int(wins)
    return {"start": START.isoformat(), "days": len(DAYS),
            "funnel": sorted(funnel.values(), key=lambda f: (f["origin"], f["campaign"])),
            "closers": sorted(closers.values(), key=lambda c: c["id"]),
            "sdrs": sorted(sdrs.values(), key=lambda c: c["id"])}


def admin(cur, c: dict, rate: dict, kpi: dict) -> dict:
    """Administrativo tab (step 3.6). Each cost category per day comes from the same daily components as the KPIs, so
    the waterfall ends exactly at the operating profit (Lucro real); it is split into its components by the month's mix
    of marts.mart_admin_costs_monthly. Areas: the payroll of each area (salary, commission, charges), the media and
    trade shows of marketing and commercial, the freight of operations. Origins: the acquisition DRE of each origin (the
    regime of Lucro Novo and ROI), with the commercial team's payroll split by the contracts of each origin."""
    r = [rate[month_of(i)] for i in range(len(DAYS))]
    both = lambda k: [c[k]["b2c"][i] + c[k]["b2b"][i] for i in range(len(DAYS))]  # noqa: E731
    rev, cogs, ship, fee, mkt = both("adm_rev"), both("adm_cogs"), both("adm_ship"), both("adm_fee"), both("mkt")
    total = {
        "impostos": [rev[i] * r[i] for i in range(len(DAYS))],
        "cmv": cogs,
        "frete": [ship[i] - fee[i] for i in range(len(DAYS))],
        "marketing": mkt,
        "folha": [c["comm"]["b2b"][i] + c["other_payroll"][i] for i in range(len(DAYS))],
    }
    mix, area_mix = {}, {}
    for month, category, component, area, kind, amount in rows(cur, """
        select month, category, component, area, kind, amount from marts.mart_admin_costs_monthly"""):
        month = month.date() if isinstance(month, datetime) else month
        m = mix.setdefault((month, category), {})
        m[component] = m.get(component, 0.0) + float(amount)
        if area:
            a = area_mix.setdefault((month, category), {})
            a[(area, kind)] = a.get((area, kind), 0.0) + float(amount)
    costs = {k: {} for k in total}
    areas = {}
    for i in range(len(DAYS)):
        m = month_of(i)
        for cat, values in total.items():
            parts = mix.get((m, cat), {})
            whole = sum(parts.values())
            for comp, amount in parts.items():
                costs[cat].setdefault(comp, series())[i] += values[i] * amount / whole if whole else 0.0
            ap = area_mix.get((m, cat), {})
            awhole = sum(ap.values())
            for (area, kind), amount in ap.items():
                areas.setdefault(area, {}).setdefault(kind, series())[i] += values[i] * amount / awhole if awhole else 0.0
    # every category must add up, day by day, to the total the KPIs use
    for cat, values in total.items():
        got = sum(sum(s) for s in costs[cat].values())
        if abs(got - sum(values)) > 5:
            raise SystemExit(f"admin costs: {cat} adds up to {got:.2f}, expected {sum(values):.2f}")
    revenue = [round(v, 2) for v in rev]
    profit = kpi["lucro_mensal"]["total"]["actual"]
    check_profit = [rev[i] - sum(total[k][i] for k in total) for i in range(len(DAYS))]
    if abs(sum(check_profit) - sum(profit)) > 5:
        raise SystemExit(f"admin: the waterfall ends at {sum(check_profit):.2f}, Lucro real is {sum(profit):.2f}")

    # ---- origins: acquisition DRE of each origin, per day
    org = {}

    def slot(line, ch):
        return org.setdefault((line, ch), {"line": line, "channel": ch, **{k: series() for k in ("revenue", "cogs", "ship", "invest")}})
    for d, ch, revenue_, cogs_, ship_, fee_ in rows(cur, """
        select o.order_date, coalesce(o.campaign_channel, 'pdv_fisico'),
               coalesce(sum(o.net_revenue_brl) filter (where o.status = 'paid'), 0),
               coalesce(sum(k.cogs_brl) filter (where o.status = 'paid'), 0),
               coalesce(sum(o.freight_cost_brl), 0),
               coalesce(sum(round(o.shipping_fee * o.fx_rate_buy, 2)) filter (where o.status = 'paid'), 0)
        from intermediate.int_orders_enriched o left join intermediate.int_order_costs k using (order_id)
        where o.status in ('paid', 'refunded') group by 1, 2"""):
        i = day(d)
        if i is not None:
            s = slot("b2c", ch)
            s["revenue"][i] += float(revenue_)
            s["cogs"][i] += float(cogs_)
            s["ship"][i] += float(ship_) - float(fee_)
    contracts = {}
    for d, ch, revenue_, cogs_, ship_, n in rows(cur, """
        select k.signed_on, coalesce(k.lead_source, 'nao_informado'), sum(k.total_value), sum(c.cogs_brl), sum(c.shipping_cost_brl), count(*)
        from intermediate.int_deals_contracts k join intermediate.int_contract_costs c using (contract_id)
        where not k.is_legacy group by 1, 2"""):
        i = day(d)
        if i is not None:
            s = slot("b2b", ch)
            s["revenue"][i] += float(revenue_)
            s["cogs"][i] += float(cogs_)
            s["ship"][i] += float(ship_)
            m = contracts.setdefault(month_of(i), {})
            m[ch] = m.get(ch, 0) + int(n)
    for d, line, ch, spend in rows(cur, """
        select spend_date, business_line, channel, sum(spend_brl) from intermediate.int_marketing_spend_unified group by 1, 2, 3"""):
        i = day(d)
        if i is not None:
            slot(line, ch)["invest"][i] += float(spend)
    sdr = series()
    for month, amount in rows(cur, """
        select payroll_month, sum(base_salary + commission + employer_charges) from staging.stg_finance__payroll_monthly
        where area = 'commercial' and job_title = 'SDR' group by 1"""):
        spread(sdr, month, amount)
    out_sdr = slot("b2b", "outbound_sdr")
    for i in range(len(DAYS)):
        out_sdr["invest"][i] += sdr[i]
        rest = c["comm"]["b2b"][i] - sdr[i]               # closers and the sales manager, by the month's contracts
        share = contracts.get(month_of(i), {})
        n = sum(share.values())
        for ch, k in share.items():
            slot("b2b", ch)["invest"][i] += rest * k / n if n else 0.0
    origins = []
    for s in sorted(org.values(), key=lambda s: (s["line"], s["channel"])):
        profit_o = [s["revenue"][i] * (1 - r[i]) - s["cogs"][i] - s["ship"][i] - s["invest"][i] for i in range(len(DAYS))]
        origins.append({"line": s["line"], "channel": s["channel"], "revenue": rounded(s["revenue"]), "invest": rounded(s["invest"]),
                        "cost": rounded([s["cogs"][i] + s["ship"][i] + s["invest"][i] for i in range(len(DAYS))]),
                        "profit": rounded(profit_o)})
    got = sum(sum(o["profit"]) for o in origins)
    want = sum(kpi["lucro_novo"]["total"]["actual"])
    if abs(got - want) > max(50, abs(want) * 1e-5):
        raise SystemExit(f"admin origins: profit adds up to {got:.2f}, Lucro Novo is {want:.2f}")

    liquidity = [{k: (float(v) if isinstance(v, Decimal) else v) for k, v in zip(
        ("month", "cash", "receivables", "stock", "current_assets", "suppliers", "taxes_payable", "payroll_payable",
         "other_payables", "loans", "current_liabilities", "current_ratio"), row)}
        for row in rows(cur, "select * from marts.mart_admin_liquidity_monthly order by month")]
    for x in liquidity:
        x["month"] = x["month"].strftime("%Y-%m")
    headcount = [0] * len(MONTHS)
    for month, n in rows(cur, "select payroll_month, count(distinct employee_id) from staging.stg_finance__payroll_monthly group by 1"):
        month = month.date() if isinstance(month, datetime) else month
        if month in MONTHS:
            headcount[MONTHS.index(month)] = int(n)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "revenue": revenue, "tax_rate": [round(x, 4) for x in r],
        "costs": {cat: {comp: rounded(v, 0) for comp, v in comps.items()} for cat, comps in costs.items()},
        "areas": {a: {k: rounded(v, 0) for k, v in kinds.items()} for a, kinds in areas.items()},
        "origins": origins, "liquidity": liquidity, "headcount": headcount,
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = db.connect()
    with conn.cursor() as cur:
        comp = components(cur)
        rates = tax_rates(cur)
        kpi, parts = kpis(cur, comp, rates)
        check(cur, kpi, parts)
        adm = admin(cur, comp, rates, kpi)
        for k in kpi.values():
            for g in k.values():
                for name in g:
                    g[name] = rounded(g[name])
        for p in parts.values():
            for g in p.values():
                for name in g:
                    g[name] = rounded(g[name])
        data = {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "start": START.isoformat(), "days": len(DAYS), "months": [m.strftime("%Y-%m") for m in MONTHS],
            "kpi": kpi, "parts": parts, "media": media(cur, comp),
            "products": products(cur), "plans": plans(cur), "sellers": sellers(cur), "status": status(cur),
        }
        pdv = stores(cur)
        ecom = ecommerce(cur)
        com = comercial(cur)
    conn.close()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "vendas.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KB; daily split checked against the monthly mart")
    path = OUT / "pdv.json"
    path.write_text(json.dumps(pdv, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KB; {len(pdv['stores'])} stores")
    path = OUT / "comercial.json"
    path.write_text(json.dumps(com, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KB; {len(com['funnel'])} origins x campaigns, {len(com['closers'])} closers, {len(com['sdrs'])} SDRs")
    path = OUT / "ecommerce.json"
    path.write_text(json.dumps(ecom, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KB; {len(ecom['products'])} SKUs, {len(ecom['funnel'])} funnel channels")
    path = OUT / "admin.json"
    path.write_text(json.dumps(adm, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KB; {sum(len(v) for v in adm['costs'].values())} cost components, {len(adm['origins'])} origins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
