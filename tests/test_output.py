"""Tests of the raw output (step 0.12): same seed gives identical files, internal columns stay out."""

import pandas as pd
import pytest

from generator.b2b import build_b2b
from generator.b2c import build_b2c
from generator.base import build_base
from generator.core import Sim, merge_tables
from generator.dirt import apply_dirt
from generator.output import estimated_db_mb, profile_markdown, write_raw


@pytest.fixture(scope="module")
def tables():
    sim = Sim.create(scale=0.02)
    base = build_base(sim)
    t = merge_tables(base.tables, build_b2c(sim, base), build_b2b(sim, base))
    return sim, apply_dirt(sim, t)


def test_two_writes_are_identical(tables, tmp_path):
    _, (dirty, _) = tables
    a = write_raw(dirty, tmp_path / "a")
    b = write_raw(dirty, tmp_path / "b")
    assert a["sha256"].tolist() == b["sha256"].tolist()


def test_internal_columns_are_not_written(tables, tmp_path):
    _, (dirty, _) = tables
    write_raw(dirty, tmp_path)
    header = (tmp_path / "raw_shop" / "orders.csv").read_text(encoding="utf-8").splitlines()[0]
    assert "_net_brl" not in header and "order_id" in header


def test_profile_lists_size_and_kpis(tables, tmp_path):
    sim, (dirty, report) = tables
    files = write_raw(dirty, tmp_path)
    text = profile_markdown(sim, files, {"share_pix": 0.5, "ciclo_mediana_dias": 99}, report)
    assert "| share_pix | 0.5 | 0.4 to 0.55 | B4 | ok |" in text and "| fora |" in text
    assert estimated_db_mb(files) > 0


def test_freight_has_both_b2c_and_b2b_references(tables):
    _, (dirty, _) = tables
    ref = dirty["raw_logistics.freight_charges"]["reference"].str[:3]
    assert {"PED", "NF-"} <= set(ref)
