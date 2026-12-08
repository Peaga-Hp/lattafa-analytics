# Lattafa Analytics

> **Fictional project, built for a portfolio.** Product names and reference prices are public. Sales, customers, operations and every figure of this Lattafa are invented. They do not represent Lattafa Perfumes, and the project has no affiliation with the company.

[Versão em português](README.md)

This is an end-to-end data pipeline for a perfume house with two businesses: e-commerce (B2C) and monthly contracts with retailers (B2B). The data flows through five stages:

1. Synthetic data, calibrated against the real market.
2. A Postgres database on Supabase.
3. A star schema built in dbt.
4. Predictive models.
5. An HTML dashboard.

## Architecture

```mermaid
flowchart LR
    gen["Python generator"] --> raw[("7 raw sources")]
    raw --> stg["staging<br/>cleaning"]
    stg --> int["intermediate<br/>joining sources"]
    int --> marts[("star schema<br/>9 dimensions, 12 facts")]
    stg --> marts
    marts --> ml["predictive models"]
    ml --> final[("final marts")]
    marts -.-> dash["dashboard"]
    final -.-> dash
```

Dashed arrows are not built yet. Lineage, star schema and bus matrix are in [docs/architecture.md](docs/architecture.md) (in Portuguese). Metric formulas are in [docs/metrics.md](docs/metrics.md), in Portuguese and English. Methods, results and limits of the three models are in [docs/ml.md](docs/ml.md) (in Portuguese). The lead scoring is narrated in [notebooks/lead_scoring.ipynb](notebooks/lead_scoring.ipynb), the revenue forecast in [notebooks/forecast.ipynb](notebooks/forecast.ipynb), and the alerts in [notebooks/anomalies.ipynb](notebooks/anomalies.ipynb) (all in Portuguese).

## Status

Work in progress. The full case study ships with v1.

| Stage | Content | Status |
|---|---|---|
| 0 | Synthetic data generation | done |
| 1 | Modeling and architecture (Supabase, dbt) | done |
| 2 | Refinement and predictive models | in progress |
| 3 | Design system and dashboard | to do |

## Layout

```
generator/   Stage 0: config.yaml, simulation, shocks, dirty data, real data
loader/      Stage 1: DDL and loading into Supabase
dbt/         Stages 1 and 2: staging, intermediate, marts, tests
ml/          Stage 2: lead scoring, forecasting and alerts
design/      Stage 3: design system tokens
export/      Stage 3: marts to the dashboard JSON
dashboard/   Stage 3: dashboard pages
docs/        premises, audit, data contract, cleaning log, metrics
scripts/     environment utilities
```

## Getting started

You need Python 3.13, Git and GNU Make. On Windows, install Make with `winget install ezwinports.make`.

```
make setup   # creates .venv and installs the pinned dependencies
make check   # checks Python, packages, the generator config and the data contract
make contract  # renders docs/data_contract.md from generator/contract.yaml
make fetch-ptax  # refreshes the PTAX copy in generator/real_data/ (needs internet)
make test      # runs the generator tests at sample scale
```

With a Postgres (Supabase) set in `.env`, copied from `.env.example`:

```
make all        # the whole path from an empty database: generate, load, dbt, models and final marts
make generate   # only writes the data to data/raw
make load       # only loads the raw sources
make dbt-build  # seeds, models and tests (after the models have run once)
make dbt-docs   # catalog and interactive lineage
```

The project runs at zero cost on Supabase Free, GitHub Actions and GitHub Pages.

## License

The code and the synthetic data are released under the MIT license. The Lattafa brand belongs to Lattafa Perfumes and is not covered by this license.
