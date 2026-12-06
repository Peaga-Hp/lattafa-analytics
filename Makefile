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
.PHONY: help setup setup-core check clean

help:
	@echo Lattafa Analytics - commands
	@echo make setup ....... create .venv and install every pinned dependency
	@echo make setup-core .. generator, loader, dbt and tests only (used by CI)
	@echo make check ....... check Python, packages and the generator config
	@echo make clean ....... remove .venv and caches

setup: setup-core
	$(VENV_PY) -m pip install --disable-pip-version-check -r requirements-ml.txt
	$(VENV_PY) scripts/check_env.py

setup-core:
	$(PYTHON) -m venv .venv
	$(VENV_PY) -m pip install --disable-pip-version-check -r requirements.txt

check:
	$(VENV_PY) scripts/check_env.py

clean:
	$(PYTHON) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('.venv', '.pytest_cache')]"
