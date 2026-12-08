"""Tests of the metric dictionary (step 2.3). They need no database."""

import re
import subprocess
import sys

import yaml

from loader.db import ROOT

MODELS = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "dbt" / "models").rglob("*.sql")}
DOC = yaml.safe_load((ROOT / "dbt" / "metric_definitions.yml").read_text(encoding="utf-8"))


def test_every_metric_has_names_formulas_in_both_languages_and_a_page():
    ids = [m["id"] for m in DOC["metrics"]]
    assert len(ids) == len(set(ids))
    for m in DOC["metrics"]:
        assert set(m["name"]) == set(m["formula"]) == {"pt", "en"}, m["id"]
        assert m["pages"] and set(m["pages"]) <= set(DOC["pages"]), m["id"]
        assert ("from" in m) != ("planned" in m), m["id"]


def test_every_built_metric_points_to_existing_models_and_columns():
    for m in DOC["metrics"]:
        for model, columns in m.get("from", {}).items():
            assert model in MODELS and model in DOC["grains"], (m["id"], model)
            for column in columns:
                assert re.search(rf"\b{column}\b", MODELS[model]), (m["id"], model, column)


def test_metrics_doc_and_exposures_are_current():
    files = [ROOT / "docs" / "metrics.md", ROOT / "dbt" / "models" / "exposures.yml"]
    before = [f.read_bytes().splitlines() for f in files]
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_metrics_doc.py")], check=True)
    assert before == [f.read_bytes().splitlines() for f in files]
