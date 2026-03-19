# Tennis Analytics Dashboard

A buildable Python repository for a local tennis analytics dashboard with a reusable analytical core and a browser-based dashboard layer.

## What this repository contains

This project is structured to keep data acquisition, normalization, analytics, models, compute routing, and dashboard rendering cleanly separated.

The intended execution flow is:

```text
source input -> ingestion -> validation -> normalization -> analytics/model execution -> visualization preparation -> dashboard rendering
```

## Repository structure

```text
tennis-analytics-dashboard/
├── README.md
├── pyproject.toml
├── scripture.py
├── requirements/
│   ├── base.txt
│   ├── analytics.txt
│   ├── dashboard.txt
│   └── dev.txt
├── config/
│   ├── app_config.yaml
│   ├── data_config.yaml
│   └── compute_config.yaml
├── data/
│   ├── raw/
│   ├── interim/
│   ├── processed/
│   └── cache/
├── src/
│   └── tennis_analytics/
│       ├── data_ingestion/
│       ├── data_processing/
│       ├── analytics/
│       ├── models/
│       ├── visualizations/
│       ├── compute/
│       └── utils/
├── dashboard/
│   ├── app.py
│   ├── components/
│   └── views/
├── tests/
└── docs/
```

## Baseline implementation choices

- Dashboard framework: **Dash**
- Packaging style: **src-layout Python package**
- Config format: **YAML + typed settings models**
- Default storage pattern: **filesystem-based raw/interim/processed/cache directories**
- Default compute path: **CPU**, with an optional Apple Metal-aware backend routed through the compute package
- Default ingestion provider for scaffold: **mock provider**, so the project runs without live credentials or scraping targets

## Quick start

### 1. Create and activate a virtual environment

macOS / Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements/base.txt
python -m pip install -r requirements/analytics.txt
python -m pip install -r requirements/dashboard.txt
python -m pip install -r requirements/dev.txt
python -m pip install -e .
```

### 3. Validate configuration

```bash
python scripture.py check
```

### 4. Run the dashboard locally

```bash
python scripture.py run-dashboard
```

Direct Dash command:

```bash
python dashboard/app.py
```

### 5. Run tests

```bash
pytest -q
```

## Configuration files

- `config/app_config.yaml`: application mode, dashboard defaults, refresh interval, UI behavior
- `config/data_config.yaml`: provider selection, data paths, cache policy, polling intervals
- `config/compute_config.yaml`: compute backend preferences, CPU fallback, Apple Metal-aware options

## Data directories

- `data/raw/`: direct source outputs
- `data/interim/`: cleaned but not yet fully standardized artifacts
- `data/processed/`: normalized, application-ready data
- `data/cache/`: refresh cache and temporary computational artifacts

## Current scaffold status

This repository already includes:

- installable package metadata
- separated dependency files
- configuration files
- data lifecycle directories
- a root CLI helper in `scripture.py`
- ingestion, processing, analytics, model, visualization, and compute scaffolding
- a minimal Dash dashboard entry point
- initial tests for ingestion, processing, analytics, models, and compute fallback behavior

## Next implementation steps

1. Replace mock ingestion with source adapters for live and historical tennis providers.
2. Expand normalization rules for tournament, match, player, and live state schemas.
3. Add richer analytical modules for pressure states, form, surface comparisons, and head-to-head context.
4. Expand model layer for Elo, form index, and scenario simulation.
5. Enrich dashboard components and page-level views.

## Developer documentation

See `docs/architecture.md` for architectural notes and `docs/output_plan.md` for a suggested multi-output delivery breakdown.

## TypeScript SofaScore scraper

A standalone TypeScript scraper workspace now lives under `tools/sofascore-ts-scraper/`. It targets `https://www.sofascore.com/tennis` discovery pages and emits the same raw table names used by the Python ingestion layer. The scraper can now also be selected as a first-class ingestion provider through the repository CLI and dashboard.

Quick start:

```bash
cd tools/sofascore-ts-scraper
npm install
npm run scrape -- --fixture-mode --fixtures-dir ../../tests/fixtures --out ../../data/raw/examples/sofascore_ts_scrape.json
```

Run the dashboard on the TypeScript provider:

```bash
python scripture.py --mode test --source-provider typescript_scrape run-dashboard
```

Use local fixtures instead of live requests:

```bash
python scripture.py --mode test --source-provider typescript_scrape --fixture-mode run-dashboard
```

Enable browser-assisted scraping for SofaScore's JS-heavy pages:

```bash
python scripture.py --mode test --source-provider typescript_scrape --browser-mode run-dashboard
```

For package-specific details, see `tools/sofascore-ts-scraper/README.md`.
