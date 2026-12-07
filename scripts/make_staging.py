"""Writes one staging model per raw table (step 1.4): same grain, same columns, the cleaning macros applied.

    python scripts/make_staging.py
Fixes 4 (dedupe) and 5 (test records) are filters; the others are column macros (dbt/macros/cleaning.sql).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from loader.ddl import contract  # noqa: E402

COLUMN_FIX = {
    "state": "clean_uf", "destination_state": None,
    "cnpj": "only_digits",
    "email": "clean_email",
    "full_name": "clean_name", "contact_name": "clean_name",
}
MONEY = {"list_monthly_price", "total_value", "monthly_amount", "amount_text"}
TIME_TEXT = {("orders", "created_at"), ("activities", "occurred_at")}
MONEY_TEXT = {("b2b_products", "list_monthly_price"), ("contracts", "total_value"),
              ("contract_items", "monthly_amount"), ("invoices", "amount")}
CHANNEL = {("orders", "utm_source"): "utm_source", ("campaigns", "channel"): "canal", ("leads", "lead_source"): "canal"}
STATE = {"customers", "leads", "accounts"}
TEST_CUSTOMERS = "(select customer_id from {{ source('raw_shop', 'customers') }} where lower(btrim(email)) like '%@teste.com')"


def expr(table: str, col: str) -> str:
    if (table, col) in TIME_TEXT:
        return f"{{{{ to_sao_paulo('{col}') }}}} as {col}"
    if (table, col) in MONEY_TEXT:
        return f"{{{{ parse_brl('{col}') }}}} as {col}"
    if (table, col) in CHANNEL:
        return f"{{{{ clean_channel('{col}', '{CHANNEL[(table, col)]}') }}}} as {col}"
    if col == "state" and table in STATE:
        return f"{{{{ clean_uf('{col}') }}}} as {col}"
    if col == "cnpj":
        return f"{{{{ only_digits('{col}') }}}} as {col}"
    if col == "email" and table in ("customers", "leads"):
        return f"{{{{ clean_email('{col}') }}}} as {col}"
    if col in ("full_name", "contact_name"):
        return f"{{{{ clean_name('{col}') }}}} as {col}"
    if (table, col) == ("google_ads_daily", "metrics_cost_micros"):
        return "metrics_cost_micros,\n    {{ from_micros('metrics_cost_micros') }} as cost"
    if (table, col) == ("freight_charges", "reference"):
        return "reference,\n    {{ order_number('reference') }} as order_id,\n    {{ invoice_number('reference') }} as invoice_id"
    return col


def model(schema: str, table: str, spec: dict) -> str:
    src = f"{{{{ source('{schema}', '{table}') }}}}"
    cols = ",\n    ".join(expr(table, c["name"]) for c in spec["columns"])
    where = ""
    if table == "customers":
        where = "\nwhere lower(btrim(email)) not like '%@teste.com'"                       # fix 5
    elif table in ("orders", "order_items", "payments"):
        key = "order_id" if table != "orders" else "order_id"
        test_orders = f"(select order_id from {{{{ source('raw_shop', 'orders') }}}} where customer_id in {TEST_CUSTOMERS})"
        where = f"\nwhere {key} not in {test_orders}"                                       # fix 5
    if table == "payments":                                                               # fix 4
        return (f"-- Fixes 4 (dedupe, keep the last export) and 5 (test orders). Raw is untouched.\n"
                f"with ranked as (\n  select *, row_number() over (partition by payment_id order by exported_at desc) as _rn\n"
                f"  from {src}{where.replace(chr(10), chr(10) + '  ')}\n)\n"
                f"select\n    {cols}\nfrom ranked\nwhere _rn = 1\n")
    return f"select\n    {cols}\nfrom {src}{where}\n"


def main() -> None:
    out = ROOT / "dbt" / "models" / "staging"
    out.mkdir(parents=True, exist_ok=True)
    for schema, src in contract()["sources"].items():
        for table, spec in src["tables"].items():
            name = f"stg_{schema.removeprefix('raw_')}__{table}"
            (out / f"{name}.sql").write_text(model(schema, table, spec), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
