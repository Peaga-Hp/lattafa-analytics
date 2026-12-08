# Lattafa Analytics: project commands.
# Fictional portfolio project; see README.md.
# Windows needs GNU Make: winget install ezwinports.make

ifeq ($(OS),Windows_NT)
    SHELL := cmd.exe
    PYTHON ?= python
    VENV_PY := .venv\Scripts\python.exe
else
    PYTHON ?= python3
    VENV_PY := .venv/bin/python
endif

.DEFAULT_GOAL := help
.PHONY: help setup setup-core check contract fetch-ptax test clean

help:
	@echo Lattafa Analytics - commands
	@echo make setup ....... create .venv and install every pinned dependency
	@echo make setup-core .. generator, loader, dbt and tests only (used by CI)
	@echo make check ....... check Python, packages, the generator config and the data contract
	@echo make contract .... render docs/data_contract.md from generator/contract.yaml and check it
	@echo make fetch-ptax .. refresh the PTAX copy in generator/real_data/ (needs internet)
	@echo make test ........ run the tests (generator at sample scale)
	@echo make clean ....... remove .venv and caches
	@echo make generate .... write the synthetic data to data/raw
	@echo make db-check .... test the database connection
	@echo make load ........ load data/raw into the raw schemas
	@echo make dbt-deps .... install the dbt packages
	@echo make dbt-build ... seeds, models and tests
	@echo make dbt-docs .... generate and serve the dbt catalog and lineage
	@echo make architecture  render docs/architecture.md
	@echo make dre-check ... compare one hand-calculated month with the DRE mart
	@echo make metrics-doc . render docs/metrics.md and the dbt exposures
	@echo make score ....... train the lead scoring and write the ml schema
	@echo make forecast .... backtest and forecast the next 3 months
	@echo make anomalies ... flag the days outside the expected range
	@echo make notebooks ... run the notebooks and save their outputs

setup: setup-core
	$(VENV_PY) -m pip install --disable-pip-version-check -r requirements-ml.txt
	$(VENV_PY) scripts/check_env.py

setup-core:
	$(PYTHON) -m venv .venv
	$(VENV_PY) -m pip install --disable-pip-version-check -r requirements.txt

check:
	$(VENV_PY) scripts/check_env.py
	$(VENV_PY) scripts/contract.py check

contract:
	$(VENV_PY) scripts/contract.py render
	$(VENV_PY) scripts/contract.py check

fetch-ptax:
	$(VENV_PY) scripts/fetch_ptax.py

test:
	$(VENV_PY) -m pytest -q tests

clean:
	$(PYTHON) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('.venv', '.pytest_cache')]"

db-check:
	$(VENV_PY) -m loader.db

load:
	$(VENV_PY) -m loader.load

dbt-debug:
	$(VENV_PY) scripts/dbt.py debug

dbt-deps:
	$(VENV_PY) scripts/dbt.py deps

dbt-seed:
	$(VENV_PY) scripts/dbt.py seed

dbt-test:
	$(VENV_PY) scripts/dbt.py test

dbt-run:
	$(VENV_PY) scripts/dbt.py run

cleaning-log:
	$(VENV_PY) scripts/cleaning_check.py

dbt-build:
	$(VENV_PY) scripts/dbt.py build

generate:
	$(VENV_PY) -m generator --write

architecture:
	$(VENV_PY) scripts/make_architecture.py

dbt-docs:
	$(VENV_PY) scripts/dbt.py docs generate
	$(VENV_PY) scripts/dbt.py docs serve

dre-check:
	$(VENV_PY) scripts/dre_check.py

metrics-doc:
	$(VENV_PY) scripts/make_metrics_doc.py

score:
	$(VENV_PY) -m ml.lead_scoring

forecast:
	$(VENV_PY) -m ml.forecast

anomalies:
	$(VENV_PY) -m ml.anomalies

notebooks:
	$(VENV_PY) scripts/run_notebook.py notebooks/lead_scoring.ipynb
	$(VENV_PY) scripts/run_notebook.py notebooks/forecast.ipynb
	$(VENV_PY) scripts/run_notebook.py notebooks/anomalies.ipynb
