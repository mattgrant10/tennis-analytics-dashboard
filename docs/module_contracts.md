---

```markdown
# Module Contracts

## Purpose

This document records the major data contracts between layers.

The repository is intentionally tabular.  
Every major layer produces named `pandas.DataFrame` outputs.

---

## Ingestion contracts

### Input
- source request
- provider settings
- diagnostics collector

### Output
An `IngestionResult` with:
- `tables`
- `issues`
- `metadata`

### Guarantees
- tables are validated raw dataframes or controlled fallbacks
- issues are structured
- provider-specific volatility remains inside ingestion

---

## Processing contracts

### Input
Raw ingestion tables:
- `raw_players`
- `raw_tournaments`
- `raw_live_matches`
- `raw_game_states`
- `raw_point_events`
- `raw_historical_player_matches`

### Output
Canonical processed tables:
- `player_entities`
- `tournament_entities`
- `match_entities`
- `live_match_state`
- `historical_match_summary`
- `derived_metric_inputs`
- `processing_quality_flags`
- `processing_schema_report`
- `processing_validation_issues`

### Guarantees
- canonical names and normalized fields
- unresolved or incomplete fields are flagged, not fabricated
- processed schemas are checked after construction

---

## Analytics contracts

### Input
Canonical processed tables

### Output
Descriptive analytics tables such as:
- `live_context_summary`
- `service_return_summary`
- `pressure_summary`
- `momentum_summary`
- `player_form_summary`
- `surface_summary`
- `head_to_head_summary`
- `historical_comparison_summary`

### Guarantees
- no source fetching
- no dashboard rendering
- outputs remain tabular and display-ready

---

## Model contracts

### Input
Processed and analytics tables

### Output
Model tables such as:
- `serve_return_ratings`
- `expected_points_profile`
- `form_index_model`
- `surface_elo_summary`
- `clutch_performance_model`
- `style_classification`
- `live_win_probability`
- `match_outcome_prediction`

### Guarantees
- outputs are explicitly model-derived
- compute-intensive work routes through the compute layer
- insufficient data should return controlled availability states where appropriate

---

## Compute contracts

### Input
Numeric arrays plus compute configuration and optional backend request

### Output
- vector results
- simulation results
- backend metadata

### Guarantees
- backend resolution is explicit
- CPU fallback exists
- optional Apple backend is isolated behind backend routing

---

## Visualization-preparation contracts

### Input
Analytics and model tables

### Output
Dashboard-ready tables such as:
- scorecards
- momentum chart data
- probability display tables
- comparison tables
- trend tables

### Guarantees
- no raw source logic
- no layout responsibility
- transformation for charts happens before dashboard rendering

---

## Dashboard contracts

### Input
Pipeline output tables plus diagnostics

### Output
Rendered Dash UI

### Guarantees
- selected live match context remains visible
- dashboard does not re-implement ingestion, processing, analytics, or models
- diagnostics remain inspectable from the UI