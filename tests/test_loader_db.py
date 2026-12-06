"""Tests of the connection module (step 1.1) that need no database."""

import pytest

from loader import db


def test_schemas_cover_the_sources():
    import yaml
    contract = yaml.safe_load(open(db.ROOT / "generator" / "contract.yaml", encoding="utf-8"))
    assert set(contract["sources"]) | {"ml", "meta"} == set(db.SCHEMAS)
    assert {"ml", "meta"} <= set(db.SCHEMAS)


def test_missing_settings_stop_with_a_clear_message(monkeypatch):
    for k in db.REQUIRED:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(db, "load_dotenv", lambda *_: None)
    with pytest.raises(SystemExit) as e:
        db.settings()
    assert "SUPABASE_DB_HOST" in str(e.value)
