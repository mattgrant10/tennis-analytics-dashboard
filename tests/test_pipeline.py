from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _load_fixture(name: str) -> dict:
    path = Path(__file__).parent / "fixtures" / name
    return json.loads(path.read_text(encoding="utf-8"))


def test_pipeline_produces_required_tables(pipeline_artifacts) -> None:
    fixture = _load_fixture("pipeline_expected_tables.json")
    tables = pipeline_artifacts.tables

    required_tables = set(fixture["required_tables"])
    produced_tables = set(tables.keys())

    missing = sorted(required_tables - produced_tables)
    assert not missing, f"Pipeline is missing required tables: {missing}"


def test_pipeline_core_tables_have_required_columns(pipeline_artifacts) -> None:
    fixture = _load_fixture("pipeline_expected_tables.json")
    tables = pipeline_artifacts.tables

    for table_name, required_columns in fixture["required_columns"].items():
        assert table_name in tables, f"Expected table '{table_name}' was not produced."
        df = tables[table_name]
        missing_columns = [col for col in required_columns if col not in df.columns]
        assert not missing_columns, (
            f"Table '{table_name}' is missing required columns: {missing_columns}"
        )


def test_pipeline_outputs_are_internally_consistent(pipeline_artifacts) -> None:
    tables = pipeline_artifacts.tables

    live_context = tables["live_context_summary"]
    live_scorecards = tables["live_scorecards"]
    live_win_probability = tables["live_win_probability"]
    match_outcome_prediction = tables["match_outcome_prediction"]
    probability_scorecards = tables["probability_scorecards"]

    assert set(live_context["match_id"]) == set(live_scorecards["match_id"])
    assert set(live_context["match_id"]) == set(live_win_probability["match_id"])
    assert set(live_context["match_id"]) == set(match_outcome_prediction["match_id"])
    assert set(live_context["match_id"]) == set(probability_scorecards["match_id"])

    assert live_win_probability["player_a_win_probability"].between(0, 1).all()
    assert live_win_probability["player_b_win_probability"].between(0, 1).all()
    assert (
        (live_win_probability["player_a_win_probability"] + live_win_probability["player_b_win_probability"])
        .round(6)
        == 1.0
    ).all()


def test_pipeline_diagnostics_are_populated(pipeline_artifacts) -> None:
    summary = pipeline_artifacts.diagnostics.summary_frame()
    events = pipeline_artifacts.diagnostics.events_frame()

    assert isinstance(summary, pd.DataFrame)
    assert isinstance(events, pd.DataFrame)
    assert not summary.empty
    assert not events.empty
    assert "stage" in summary.columns
    assert "operation" in events.columns