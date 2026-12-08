"""Tests of the dbt project files (step 1.3). They need no database."""

import csv
import re
import subprocess
import sys

import yaml

from generator.geo import STATES
from loader import ddl
from loader.db import ROOT

DBT = ROOT / "dbt"


def test_seeds_follow_the_generator():
    rows = list(csv.DictReader(open(DBT / "seeds" / "uf_regiao.csv", encoding="utf-8")))
    assert {r["uf"]: r["regiao"] for r in rows} == {uf: r for uf, (_, r) in STATES.items()}
    depara = {r["valor"]: r["uf"] for r in csv.DictReader(open(DBT / "seeds" / "uf_depara.csv", encoding="utf-8"))}
    assert depara["são paulo"] == "SP" and depara["sp"] == "SP"


def test_seeds_are_current():
    before = {p.name: p.read_bytes() for p in (DBT / "seeds").glob("*.csv")}
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_seeds.py")], check=True)
    assert before == {p.name: p.read_bytes() for p in (DBT / "seeds").glob("*.csv")}


def test_sources_cover_every_contract_table_and_column():
    doc = yaml.safe_load(open(DBT / "models" / "sources.yml", encoding="utf-8"))
    got = {f"{s['name']}.{t['name']}": [c["name"] for c in t["columns"]] for s in doc["sources"] for t in s["tables"]}
    assert got == {name: [c for c, _ in cols] for name, cols in ddl.tables().items()}


def test_profile_reads_credentials_from_the_environment():
    text = (DBT / "profiles.yml").read_text(encoding="utf-8")
    assert "env_var('SUPABASE_DB_PASSWORD')" in text and "supabase.com" not in text


def test_staging_has_one_model_per_raw_table():
    models = {p.stem for p in (DBT / "models" / "staging").glob("stg_*.sql")}
    assert models == {f"stg_{n.split('.')[0].removeprefix('raw_')}__{n.split('.')[1]}" for n in ddl.tables()}


def test_staging_models_are_current():
    folder = DBT / "models" / "staging"
    before = {p.name: p.read_bytes() for p in folder.glob("stg_*.sql")}
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_staging.py")], check=True)
    assert before == {p.name: p.read_bytes() for p in folder.glob("stg_*.sql")}


def test_every_cleaning_macro_is_used_by_staging():
    text = "".join(p.read_text(encoding="utf-8") for p in (DBT / "models" / "staging").glob("stg_*.sql"))
    for macro in ["clean_uf", "parse_brl", "to_sao_paulo", "only_digits", "order_number", "from_micros",
                  "invoice_number", "clean_email", "clean_name", "clean_channel", "row_number"]:
        assert macro in text


def test_intermediate_models_exist():
    names = {p.stem for p in (DBT / "models" / "intermediate").glob("int_*.sql")}
    assert names == {"int_fx_rates", "int_orders_enriched", "int_deals_contracts", "int_contracts_monthly",
                     "int_marketing_spend_unified", "int_acquisition_costs", "int_deal_stage_periods",
                     "int_order_costs", "int_contract_costs"}


def test_lead_features_declare_their_role_and_never_read_future_columns():
    folder = DBT / "models" / "ml"
    sql = (folder / "ml_lead_features.sql").read_text(encoding="utf-8")
    yml = yaml.safe_load((folder / "ml.yml").read_text(encoding="utf-8"))
    columns = next(m for m in yml["models"] if m["name"] == "ml_lead_features")["columns"]
    declared = {c["name"] for c in columns if c["meta"]["role"] == "feature"}
    block = sql.split("-- features")[1].split("-- audit")[0]
    selected = {line.strip().rstrip(",").split()[-1].split(".")[-1] for line in block.splitlines() if line.strip()}
    assert selected == declared                                  # no feature without a declared role
    code = " ".join(line for line in sql.splitlines() if not line.lstrip().startswith("--"))
    for future in ["status", "sql_at", "converted_at", "disqualified_at", "owner_user_id", "monthly_amount",
                   "discount_pct", "term_months"]:
        assert not re.search(rf"\b{future}\b", code), future


def test_marts_are_current_and_every_fact_has_a_grain_test():
    folder = DBT / "models" / "marts"
    before = {p.name: p.read_bytes() for p in folder.iterdir()}
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_marts.py")], check=True)
    assert before == {p.name: p.read_bytes() for p in folder.iterdir()}
    models = {m["name"]: m for m in yaml.safe_load((folder / "marts.yml").read_text(encoding="utf-8"))["models"]}
    facts = [n for n in models if n.startswith("fct_")]
    assert len(facts) == 12 and len(models) - len(facts) == 9
    assert all("data_tests" in models[n] for n in facts)


def test_architecture_doc_is_current_and_covers_every_mart():
    doc = ROOT / "docs" / "architecture.md"
    before = doc.read_bytes()
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_architecture.py")], check=True)
    assert before.splitlines() == doc.read_bytes().splitlines()
    text = doc.read_text(encoding="utf-8")
    for path in (DBT / "models" / "marts").glob("*.sql"):
        assert f"`{path.stem}`" in text
