"""Raw DDL generated from the data contract (step 1.2). No constraints in raw: the dirt must be able to arrive."""

from __future__ import annotations

import yaml

from loader.db import ROOT

META_DDL = """create table if not exists meta.load_runs (
    run_id bigint generated always as identity primary key,
    loaded_at timestamptz not null default now(),
    table_name text not null,
    rows_loaded bigint not null,
    seconds numeric(8,2) not null,
    checksum text not null
)"""


def contract() -> dict:
    return yaml.safe_load(open(ROOT / "generator" / "contract.yaml", encoding="utf-8"))


def tables() -> dict[str, list[tuple[str, str]]]:
    """schema.table -> [(column, sql type)] in contract order."""
    out = {}
    for schema, src in contract()["sources"].items():
        for table, spec in src["tables"].items():
            out[f"{schema}.{table}"] = [(c["name"], c["type"]) for c in spec["columns"]]
    return out


def create_statements() -> list[str]:
    """Creates the missing tables and adds the columns a newer contract brought to a table that already exists
    (step 3.4 added impressions and clicks to the ad platform reports)."""
    out = []
    for name, cols in tables().items():
        out.append(f'create table if not exists {name} (' + ", ".join(f'"{c}" {t}' for c, t in cols) + ")")
        out += [f'alter table {name} add column if not exists "{c}" {t}' for c, t in cols]
    return out
