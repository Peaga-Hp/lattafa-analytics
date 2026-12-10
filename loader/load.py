"""Idempotent bulk load of the raw files into Supabase (step 1.2).

    python -m loader.load            # loads data/raw/*/*.csv with COPY

Each table is truncated and copied in one transaction, so reloading never duplicates. Every load is logged in
meta.load_runs (table, rows, seconds, sha256 of the file). At the end the row counts in the database are compared
with the file rows.
"""

from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

from loader import db, ddl

RAW = db.ROOT / "data" / "raw"


def count_rows(path: Path) -> int:
    import csv
    with open(path, newline="", encoding="utf-8") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def load_table(conn, name: str, path: Path) -> tuple[int, float, str]:
    started = time.perf_counter()
    with open(path, encoding="utf-8", newline="") as f:
        header = f.readline().strip().split(",")
    cols = ", ".join(f'"{c}"' for c in header)
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    with conn.cursor() as cur:
        cur.execute(f"truncate table {name}")
        with cur.copy(f"copy {name} ({cols}) from stdin with (format csv, header true)") as cp:
            with open(path, "rb") as f:
                while chunk := f.read(1 << 20):
                    cp.write(chunk)
        cur.execute(f"select count(*) from {name}")
        rows = cur.fetchone()[0]
        seconds = round(time.perf_counter() - started, 2)
        cur.execute("insert into meta.load_runs (table_name, rows_loaded, seconds, checksum) values (%s, %s, %s, %s)",
                    (name, rows, seconds, checksum))
    conn.commit()
    return rows, seconds, checksum


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    conn = db.connect()
    db.ensure_schemas(conn)
    with conn.cursor() as cur:
        cur.execute(ddl.META_DDL)
        for stmt in ddl.create_statements():
            cur.execute(stmt)
    conn.commit()
    bad = 0
    only = set(sys.argv[1:])   # optional: load only these tables (schema.table), e.g. after regenerating one source
    for name in sorted(ddl.tables()):
        if only and name not in only:
            continue
        schema, table = name.split(".")
        path = RAW / schema / f"{table}.csv"
        if not path.exists():
            print(f"FALTA {path}")
            bad += 1
            continue
        rows, seconds, _ = load_table(conn, name, path)
        want = count_rows(path)
        flag = "ok" if rows == want else f"DIFERENTE (arquivo {want})"
        bad += rows != want
        print(f"{name:42s} {rows:>9,} linhas  {seconds:>6.1f} s  {flag}")
    print(f"\nBanco: {db.database_mb(conn)} MB de {db.LIMIT_MB} MB")
    conn.close()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
