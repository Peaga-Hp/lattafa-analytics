"""Tests of the loader (step 1.2). The DDL tests need no database; the reload test needs the .env and skips without it."""

import os

import pytest

from loader import ddl, load


def test_ddl_has_every_contract_table_without_constraints():
    stmts = ddl.create_statements()
    creates = [s for s in stmts if s.startswith("create table")]
    assert len(creates) == len(ddl.tables())
    # every other statement adds a column a newer contract brought to an existing table (step 3.4)
    assert all(s.startswith("alter table") and "add column if not exists" in s for s in stmts if not s.startswith("create table"))
    assert not any("primary key" in s.lower() or "not null" in s.lower() for s in stmts)


def test_dirty_columns_are_text_in_the_ddl():
    cols = dict(ddl.tables()["raw_billing.invoices"])
    assert cols["amount"] == "text"


def _db():
    from loader import db
    if not (db.ROOT / ".env").exists() or not (load.RAW / "raw_shop" / "coupons.csv").exists():
        pytest.skip("needs .env and data/raw")
    return db.connect()


def test_reloading_a_table_does_not_duplicate():
    conn = _db()
    path = load.RAW / "raw_shop" / "coupons.csv"
    first = load.load_table(conn, "raw_shop.coupons", path)
    second = load.load_table(conn, "raw_shop.coupons", path)
    assert first[0] == second[0] == load.count_rows(path)
    assert first[2] == second[2]
    conn.close()
