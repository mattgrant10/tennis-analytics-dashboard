---

## File 9

- **File name:** `architecture.md`
- **Folder:** `docs`
- **Full path:** `docs/architecture.md`
- **Action:** Replace existing file
- **What this file does:** Documents the final runtime architecture, layer boundaries, and execution sequence.

```markdown
# Architecture

## Overview

The repository implements a layered internal tennis analytics system with strict separation between:

1. data ingestion
2. data processing and normalization
3. analytics
4. models
5. compute execution
6. visualization preparation
7. dashboard rendering
8. testing and diagnostics

This separation exists to keep source volatility from infecting the rest of the system.

---

## Layered execution path

```text
external source
→ data_ingestion
→ raw tables
→ data_processing
→ canonical processed tables
→ analytics
→ descriptive summaries
→ models
→ inferential outputs
→ visualizations
→ dashboard-ready tables
→ dashboard/app.py

----

# Architecture Notes

## Core design principles

1. External tennis data enters only through the ingestion package.
2. Raw provider fields are normalized before any analytics or model execution.
3. Descriptive analytics and inferential models remain separate.
4. Compute routing is centralized in the compute package.
5. Dashboard code stays thin and imports reusable package logic.

## Initial package responsibilities

- `data_ingestion`: provider-specific acquisition code and diagnostics
- `data_processing`: cleaning, schema normalization, derived input building
- `analytics`: descriptive metrics for live context, serve/return, pressure, and momentum
- `models`: win probability and rating scaffolds
- `visualizations`: chart-ready or card-ready payload builders
- `compute`: backend selection and hardware-aware routing
- `utils`: config loading, paths, logging

## Compute strategy

The scaffold resolves compute execution to:

- CPU / NumPy by default
- Apple Metal-aware MLX backend when requested or auto-detected and available

This keeps numerical routing separate from analytical logic so the same model code can later run under different execution backends.
