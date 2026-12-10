"""Connection to Supabase (step 1.1): session pooler, credentials only from .env.

    python -m loader.db            # connects, creates the schemas, lists them and the free space

The password never appears in the output. Schemas: one per source (raw_*), plus ml and meta.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ["raw_shop", "raw_logistics", "raw_crm", "raw_billing", "raw_ads", "raw_finance", "raw_fx", "raw_retail", "raw_web", "ml", "meta"]
LIMIT_MB = 500
REQUIRED = ["SUPABASE_DB_HOST", "SUPABASE_DB_PORT", "SUPABASE_DB_NAME", "SUPABASE_DB_USER", "SUPABASE_DB_PASSWORD"]


def settings() -> dict[str, str]:
    load_dotenv(ROOT / ".env")
    missing = [k for k in REQUIRED if not os.environ.get(k)]
    if missing:
        raise SystemExit("Faltam no .env: " + ", ".join(missing))
    return {k: os.environ[k] for k in REQUIRED} | {"SUPABASE_DB_SSLMODE": os.environ.get("SUPABASE_DB_SSLMODE", "require")}


def connect() -> psycopg.Connection:
    s = settings()
    return psycopg.connect(host=s["SUPABASE_DB_HOST"], port=int(s["SUPABASE_DB_PORT"]), dbname=s["SUPABASE_DB_NAME"],
                           user=s["SUPABASE_DB_USER"], password=s["SUPABASE_DB_PASSWORD"],
                           sslmode=s["SUPABASE_DB_SSLMODE"], connect_timeout=15)


def ensure_schemas(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        for name in SCHEMAS:
            cur.execute(f'create schema if not exists "{name}"')
    conn.commit()


def database_mb(conn: psycopg.Connection) -> float:
    with conn.cursor() as cur:
        cur.execute("select pg_database_size(current_database()) / 1024.0 / 1024.0")
        return round(float(cur.fetchone()[0]), 1)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        conn = connect()
    except psycopg.OperationalError as e:
        print("Falha na conexão:", str(e).strip().splitlines()[0])
        return 1
    with conn:
        ensure_schemas(conn)
        with conn.cursor() as cur:
            cur.execute("select version()")
            print(cur.fetchone()[0].split(",")[0])
            cur.execute("select schema_name from information_schema.schemata where schema_name = any(%s) order by 1", (SCHEMAS,))
            found = [r[0] for r in cur.fetchall()]
        used = database_mb(conn)
    print("Schemas:", ", ".join(found))
    print(f"Banco: {used} MB usados de {LIMIT_MB} MB ({LIMIT_MB - used:.1f} MB livres)")
    return 0 if set(found) == set(SCHEMAS) else 1


if __name__ == "__main__":
    sys.exit(main())
