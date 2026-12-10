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
.PHONY: help setup setup-core check contract fetch-ptax test clean all dbt-base dbt-final models export ds-sync thumbs

help:
	@echo Lattafa Analytics - commands
	@echo make setup ....... create .venv and install every pinned dependency
	@echo make setup-core .. generator, loader, dbt and tests only
	@echo make all ......... generate, load, dbt build, models and final marts, from an empty database
	@echo                   (SCALE=0.05 runs a 5 percent sample, as the CI does)
	@echo make check ....... check Python, packages, the generator config and the data contract
	@echo make contract .... render docs/data_contract.md from generator/contract.yaml and check it
	@echo make fetch-ptax .. refresh the PTAX copy in generator/real_data/ (needs internet)
	@echo make test ........ run the tests (generator at sample scale)
	@echo make clean ....... remove .venv and caches
	@echo make generate .... write the synthetic data to data/raw
	@echo make db-check .... test the database connection
	@echo make load ........ load data/raw into the raw schemas
	@echo make dbt-deps .... install the dbt packages
	@echo make dbt-build ... seeds, models and tests, after the models ran once
	@echo make dbt-docs .... generate and serve the dbt catalog and lineage
	@echo make architecture  render docs/architecture.md
	@echo make dre-check ... compare one hand-calculated month with the DRE mart
	@echo make metrics-doc . render docs/metrics.md and the dbt exposures
	@echo make score ....... train the lead scoring and write the ml schema
	@echo make forecast .... backtest and forecast the next 3 months
	@echo make anomalies ... flag the days outside the expected range
	@echo make notebooks ... run the notebooks and save their outputs
	@echo make export ...... write the dashboard JSON in dashboard/data
	@echo make ds-sync ..... copy the design system CSS into dashboard/ds
	@echo make thumbs ...... product thumbnails for the charts (needs the local photos)

# The whole pipeline, in order. Needs `make setup` once and a database in .env (or in the environment).
# What reads source:ml can only be built after the Python models wrote the ml schema.
all:
	$(MAKE) generate
	$(MAKE) load
	$(MAKE) dbt-deps
	$(MAKE) dbt-base
	$(MAKE) dre-check
	$(MAKE) models
	$(MAKE) dbt-final
	$(MAKE) export

dbt-base:
	$(VENV_PY) scripts/dbt.py seed
	$(VENV_PY) scripts/dbt.py build --exclude resource_type:seed source:ml+

models:
	$(MAKE) score
	$(MAKE) forecast
	$(MAKE) anomalies

dbt-final:
	$(VENV_PY) scripts/dbt.py build --select source:ml+

export:
	$(VENV_PY) scripts/export_dashboard.py

ds-sync:
	$(VENV_PY) scripts/ds_sync.py

thumbs:
	$(VENV_PY) scripts/product_thumbs.py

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
	$(VENV_PY) -m generator $(if $(SCALE),--scale $(SCALE)) --write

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
