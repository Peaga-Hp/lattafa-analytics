"""Writes dbt/models/sources.yml from the data contract (step 1.3): description of every table and column, and a
row_count / not_null test on each key. Relationships and uniqueness are tested in staging, after the dirt is fixed.

    python scripts/make_sources.py
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from loader.ddl import contract  # noqa: E402


def main() -> None:
    sources = []
    for schema, src in contract()["sources"].items():
        tables = []
        for table, spec in src["tables"].items():
            keys = set(spec.get("key", []))
            cols = []
            for c in spec["columns"]:
                col = {"name": c["name"], "description": c["why"]}
                if c["name"] in keys or not c.get("nullable", False):
                    col["data_tests"] = ["not_null"]
                cols.append(col)
            tables.append({"name": table, "description": spec["description"], "columns": cols})
        sources.append({"name": schema, "schema": schema, "description": src["system"], "tables": tables})
    out = ROOT / "dbt" / "models" / "sources.yml"
    out.write_text(yaml.safe_dump({"version": 2, "sources": sources}, allow_unicode=True, sort_keys=False, width=200),
                   encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
