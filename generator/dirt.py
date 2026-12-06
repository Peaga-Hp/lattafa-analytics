"""Cosmetic dirt of the exports (step 0.11).

The generator builds clean data and measures every KPI on it. This module then dirties a copy,
when the raw files are written (step 0.12), with the ten dirts of the contract (`dirt` in
generator/contract.yaml). Dirt 7 and 8 (the PED- prefix and the micros of Google Ads) are already
in the data from the start.

`apply_dirt` returns the dirty tables and a report of what was touched. `clean_reference` is the
answer key of the cleaning: the same fixes the staging models of Stage 1 make, written in
Python, so a test can prove that the dirt is reversible and the staging has a number to match.
"""

from __future__ import annotations

import zlib

import numpy as np
import pandas as pd

from generator.core import TZ, Sim
from generator.geo import STATES

TEST_DOMAIN = "@teste.com"
CHANNEL_COLUMNS = {"raw_shop.orders": ("utm_source", "utm_aliases"), "raw_crm.leads": ("lead_source", "channel_aliases"),
                   "raw_ads.campaigns": ("channel", "channel_aliases")}
CNPJ_COLUMNS = {"raw_crm.accounts": "cnpj", "raw_billing.contracts": "cnpj"}
MONEY_COLUMNS = {"raw_billing.b2b_products": "list_monthly_price", "raw_billing.contracts": "total_value",
                 "raw_billing.contract_items": "monthly_amount", "raw_billing.invoices": "amount"}
TIME_COLUMNS = {"raw_shop.orders": "created_at", "raw_crm.activities": "occurred_at"}
STATE_COLUMNS = {"raw_shop.customers": "state", "raw_crm.leads": "state", "raw_crm.accounts": "state"}
PERSON_COLUMNS = {"raw_shop.customers": ("email", "full_name"), "raw_crm.leads": ("email", "contact_name")}


def _stream(sim: Sim, name: str) -> np.random.Generator:
    """Fresh stream per call, so applying the dirt twice gives the same result."""
    return np.random.default_rng(np.random.SeedSequence([sim.seed, zlib.crc32(name.encode())]))


def _on(sim: Sim, n: int) -> bool:
    return bool(sim.config["dirt"][n]["enabled"])


def _rate(sim: Sim, n: int) -> float:
    return float(sim.config["dirt"][n]["rate"])


def _mask(rng: np.random.Generator, size: int, rate: float) -> np.ndarray:
    return rng.random(size) < rate


# --------------------------------------------------------------------------- the dirts

def _test_records(sim: Sim, rng, t: dict) -> None:
    """Dirt 5: test customers with an @teste e-mail and orders of R$ 0,01."""
    customers, orders = t["raw_shop.customers"], t["raw_shop.orders"]
    n = max(1, round(_rate(sim, 5) * len(customers)))
    cid = customers["customer_id"].max() + 1 + np.arange(n)
    oid = orders["order_id"].max() + 1 + np.arange(n)
    stamps = pd.Series(pd.Timestamp(sim.start).tz_localize(TZ)
                       + pd.to_timedelta(rng.integers(0, (sim.end - sim.start).days * 86400, n), unit="s"))
    new_c = pd.DataFrame({c: pd.Series([None] * n, dtype=customers[c].dtype) if c.startswith("_") else None
                          for c in customers.columns})
    new_c["customer_id"], new_c["email"] = cid, [f"teste{i}{TEST_DOMAIN}" for i in cid]
    new_c["full_name"], new_c["created_at"] = [f"Cliente Teste {i}" for i in cid], stamps
    new_c["country_code"], new_c["state"] = "BR", "SP"
    for c in customers.columns:
        if c.startswith("_"):
            new_c[c] = False
    t["raw_shop.customers"] = pd.concat([customers, new_c], ignore_index=True)

    new_o = pd.DataFrame({c: None for c in orders.columns}, index=range(n))
    new_o["order_id"], new_o["customer_id"], new_o["created_at"] = oid, cid, stamps
    new_o["status"], new_o["currency"] = "paid", "BRL"
    for c in ("items_amount", "total_amount", "_net_brl", "_total_brl"):
        new_o[c] = 0.01
    for c in ("coupon_discount", "payment_discount", "shipping_fee"):
        new_o[c] = 0.0
    t["raw_shop.orders"] = pd.concat([orders, new_o], ignore_index=True)

    items = t["raw_shop.order_items"]
    new_i = pd.DataFrame({"order_id": oid, "line_number": 1, "product_id": items["product_id"].iloc[0],
                          "quantity": 1, "unit_price": 0.01})
    t["raw_shop.order_items"] = pd.concat([items, new_i], ignore_index=True)
    pay = t["raw_shop.payments"]
    new_p = pd.DataFrame({"payment_id": pay["payment_id"].max() + 1 + np.arange(n), "order_id": oid, "attempt_number": 1,
                          "method": "pix", "installments": 1, "amount": 0.01, "status": "approved",
                          "created_at": stamps, "exported_at": stamps})
    t["raw_shop.payments"] = pd.concat([pay, new_p], ignore_index=True)


def _duplicate_payments(sim: Sim, rng, t: dict) -> int:
    """Dirt 4: the export sent some payments twice; the second copy is exported a little later."""
    pay = t["raw_shop.payments"]
    dup = pay[_mask(rng, len(pay), _rate(sim, 4))].copy()
    dup["exported_at"] = dup["exported_at"] + pd.to_timedelta(rng.integers(60, 1800, len(dup)), unit="s")
    t["raw_shop.payments"] = pd.concat([pay, dup], ignore_index=True).sort_values(
        ["payment_id", "exported_at"], kind="stable").reset_index(drop=True)
    return len(dup)


def _money_text(sim: Sim, rng, values: pd.Series) -> pd.Series:
    formatted = values.map(lambda v: "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    plain = values.map(lambda v: f"{v:.2f}")
    return plain.where(~_mask(rng, len(values), _rate(sim, 2)), formatted)


def _time_text(sim: Sim, rng, values: pd.Series) -> pd.Series:
    utc = _mask(rng, len(values), _rate(sim, 3))
    local = values.dt.strftime("%Y-%m-%d %H:%M:%S")
    zulu = values.dt.tz_convert("UTC").dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    return local.where(~utc, zulu)


def _state_variants(sim: Sim, rng, values: pd.Series) -> pd.Series:
    names = {uf: v[0] for uf, v in STATES.items()}
    out = values.copy()
    hit = values.notna() & _mask(rng, len(values), _rate(sim, 1))
    kind = rng.integers(0, 4, len(values))
    for k in range(4):
        sel = hit & (kind == k)
        base = values[sel]
        out[sel] = [base.str.lower, lambda: " " + base + " ", lambda: base.map(names), lambda: " " + base.map(names) + " "][k]() if k != 0 else base.str.lower()
    return out


def _person_variants(sim: Sim, rng, values: pd.Series, is_email: bool) -> pd.Series:
    hit = _mask(rng, len(values), _rate(sim, 9))
    kind = rng.integers(0, 3, len(values))
    upper = values.str.upper() if is_email else values.str.upper()
    messy = [upper, "  " + values + " ", values.str.replace(" ", "  ", regex=False) if not is_email else " " + values]
    out = values.copy()
    for k in range(3):
        sel = hit & (kind == k)
        out[sel] = messy[k][sel]
    return out


def _cnpj_punctuated(sim: Sim, rng, values: pd.Series) -> pd.Series:
    punct = values.map(lambda c: f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}")
    return values.where(~_mask(rng, len(values), _rate(sim, 6)), punct)


def _aliases(sim: Sim, rng, values: pd.Series, group: str) -> pd.Series:
    table = sim.config["dirt"][group]
    hit = values.notna() & _mask(rng, len(values), _rate(sim, 10)) & values.isin(table.keys())
    out = values.copy()
    out[hit] = [table[v][rng.integers(len(table[v]))] for v in values[hit]]
    return out


# --------------------------------------------------------------------------- entry points

def apply_dirt(sim: Sim, tables: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Dirty copies of the tables and a report (dirt, table, column, rows touched). The input is not changed."""
    t = dict(tables)
    for name in set(STATE_COLUMNS) | set(PERSON_COLUMNS) | set(CHANNEL_COLUMNS) | set(CNPJ_COLUMNS) \
            | set(MONEY_COLUMNS) | set(TIME_COLUMNS) | {"raw_shop.payments", "raw_shop.customers", "raw_shop.orders",
                                                        "raw_shop.order_items"}:
        t[name] = t[name].copy()
    rows = []

    def note(n: int, table: str, column: str, before: pd.Series, after: pd.Series) -> None:
        rows.append({"dirt": n, "table": table, "column": column,
                     "rows": int((before.astype(str).to_numpy() != after.astype(str).to_numpy()).sum())})

    if _on(sim, 5):
        before = len(t["raw_shop.customers"])
        _test_records(sim, _stream(sim, "dirt.5"), t)
        rows.append({"dirt": 5, "table": "raw_shop.customers", "column": "(rows)", "rows": len(t["raw_shop.customers"]) - before})
    if _on(sim, 4):
        rows.append({"dirt": 4, "table": "raw_shop.payments", "column": "(rows)", "rows": _duplicate_payments(sim, _stream(sim, "dirt.4"), t)})
    if _on(sim, 3):
        for table, col in TIME_COLUMNS.items():
            before = t[table][col]
            t[table][col] = _time_text(sim, _stream(sim, f"dirt.3.{table}"), before)
            note(3, table, col, before, t[table][col])
    if _on(sim, 2):
        for table, col in MONEY_COLUMNS.items():
            before = t[table][col]
            t[table][col] = _money_text(sim, _stream(sim, f"dirt.2.{table}"), before)
            note(2, table, col, before, t[table][col])
    if _on(sim, 1):
        for table, col in STATE_COLUMNS.items():
            before = t[table][col]
            t[table][col] = _state_variants(sim, _stream(sim, f"dirt.1.{table}"), before)
            note(1, table, col, before, t[table][col])
    if _on(sim, 9):
        for table, (email, name) in PERSON_COLUMNS.items():
            for col, is_email in ((email, True), (name, False)):
                before = t[table][col]
                t[table][col] = _person_variants(sim, _stream(sim, f"dirt.9.{table}.{col}"), before, is_email)
                note(9, table, col, before, t[table][col])
    if _on(sim, 6):
        for table, col in CNPJ_COLUMNS.items():
            before = t[table][col]
            t[table][col] = _cnpj_punctuated(sim, _stream(sim, f"dirt.6.{table}"), before)
            note(6, table, col, before, t[table][col])
    if _on(sim, 10):
        for table, (col, group) in CHANNEL_COLUMNS.items():
            before = t[table][col]
            t[table][col] = _aliases(sim, _stream(sim, f"dirt.10.{table}"), before, group)
            note(10, table, col, before, t[table][col])
    return t, pd.DataFrame(rows, columns=["dirt", "table", "column", "rows"])


def _parse_money(s: pd.Series) -> pd.Series:
    return s.str.replace("R$", "", regex=False).str.strip().str.replace(".", "", regex=False).where(
        s.str.startswith("R$"), s).str.replace(",", ".", regex=False).astype(float)


def _parse_time(s: pd.Series) -> pd.Series:
    zulu = s.str.endswith("Z")
    out = pd.to_datetime(s.where(~zulu), errors="coerce").dt.tz_localize(TZ)
    utc = pd.to_datetime(s.where(zulu).str.rstrip("Z"), errors="coerce").dt.tz_localize("UTC").dt.tz_convert(TZ)
    return out.fillna(utc)


def clean_reference(sim: Sim, dirty: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """The answer key: what the staging models of Stage 1 must produce from the dirty tables."""
    t = dict(dirty)
    uf = {v[0].lower(): k for k, v in STATES.items()}

    cust = t["raw_shop.customers"]
    test_ids = cust.loc[cust["email"].str.strip().str.lower().str.endswith(TEST_DOMAIN), "customer_id"]
    test_orders = t["raw_shop.orders"].loc[t["raw_shop.orders"]["customer_id"].isin(test_ids), "order_id"]
    t["raw_shop.customers"] = cust[~cust["customer_id"].isin(test_ids)]
    t["raw_shop.orders"] = t["raw_shop.orders"][~t["raw_shop.orders"]["customer_id"].isin(test_ids)]
    t["raw_shop.order_items"] = t["raw_shop.order_items"][~t["raw_shop.order_items"]["order_id"].isin(test_orders)]
    pay = t["raw_shop.payments"][~t["raw_shop.payments"]["order_id"].isin(test_orders)]
    t["raw_shop.payments"] = pay.sort_values("exported_at", kind="stable").drop_duplicates("payment_id", keep="last") \
        .sort_values("payment_id").reset_index(drop=True)

    for table, col in TIME_COLUMNS.items():
        t[table] = t[table].assign(**{col: _parse_time(t[table][col])})
    for table, col in MONEY_COLUMNS.items():
        t[table] = t[table].assign(**{col: _parse_money(t[table][col])})
    for table, col in STATE_COLUMNS.items():
        s = t[table][col]
        trimmed = s.str.strip()
        t[table] = t[table].assign(**{col: trimmed.str.lower().map(uf).fillna(trimmed.str.upper())})
    for table, (email, name) in PERSON_COLUMNS.items():
        t[table] = t[table].assign(**{email: t[table][email].str.strip().str.lower(),
                                      name: t[table][name].str.split().str.join(" ")})
    for table, col in CNPJ_COLUMNS.items():
        t[table] = t[table].assign(**{col: t[table][col].str.replace(r"\D", "", regex=True)})
    for table, (col, group) in CHANNEL_COLUMNS.items():
        reverse = {a.lower(): code for code, alts in sim.config["dirt"][group].items() for a in alts}
        s = t[table][col]
        t[table] = t[table].assign(**{col: s.str.strip().str.lower().map(reverse).fillna(s)})
    return t
