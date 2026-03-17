from __future__ import annotations

from pathlib import Path

import pandas as pd

from tennis_analytics.data_ingestion.factory import fetch_source_bundle
from tennis_analytics.data_processing.normalizers import process_ingested_tables
from tennis_analytics.utils.config import AppConfig
from tennis_analytics.utils.diagnostics import DiagnosticsCollector
from tennis_analytics.utils.logging import configure_logging


def _config(tmp_path: Path, mode: str = "test") -> AppConfig:
    return AppConfig.model_validate(
        {
            "app": {
                "name": "tennis-analytics-dashboard-test",
                "environment": "test",
                "product_mode": mode,
                "diagnostics_dir": str(tmp_path / "diagnostics"),
                "dashboard": {
                    "framework": "dash",
                    "host": "127.0.0.1",
                    "port": 8050,
                    "refresh_interval_seconds": 15,
                    "enable_diagnostics_panel": True,
                    "show_loading_bars": True,
                },
            },
            "modes": {
                "dev": {
                    "log_level": "DEBUG",
                    "diagnostics_level": "detailed",
                    "emit_table_previews": True,
                    "preview_head_rows": 5,
                    "preview_tail_rows": 5,
                    "show_shape": True,
                    "show_columns": True,
                    "show_dtypes": True,
                    "show_nulls": True,
                    "show_samples": True,
                    "echo_transform_results": True,
                    "persist_diagnostics": False,
                    "fail_fast": False,
                    "show_progress": False,
                },
                "test": {
                    "log_level": "DEBUG",
                    "diagnostics_level": "exhaustive",
                    "emit_table_previews": True,
                    "preview_head_rows": 5,
                    "preview_tail_rows": 5,
                    "show_shape": True,
                    "show_columns": True,
                    "show_dtypes": True,
                    "show_nulls": True,
                    "show_samples": True,
                    "echo_transform_results": True,
                    "persist_diagnostics": False,
                    "fail_fast": True,
                    "show_progress": False,
                },
                "prod": {
                    "log_level": "INFO",
                    "diagnostics_level": "standard",
                    "emit_table_previews": False,
                    "preview_head_rows": 3,
                    "preview_tail_rows": 3,
                    "show_shape": True,
                    "show_columns": False,
                    "show_dtypes": False,
                    "show_nulls": False,
                    "show_samples": False,
                    "echo_transform_results": False,
                    "persist_diagnostics": False,
                    "fail_fast": False,
                    "show_progress": False,
                },
            },
        }
    )


def test_processing_bundle_returns_expected_processed_tables(tmp_path: Path) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    ingestion_result = fetch_source_bundle(config, diagnostics, provider_name="mock")
    processing_result = process_ingested_tables(ingestion_result.tables, diagnostics)

    expected = {
        "player_entities",
        "tournament_entities",
        "match_entities",
        "live_match_state",
        "historical_match_summary",
        "derived_metric_inputs",
        "processing_quality_flags",
        "processing_validation_issues",
        "processing_schema_report",
    }
    assert expected.issubset(processing_result.tables.keys())


def test_player_entities_are_canonicalized(tmp_path: Path) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    ingestion_result = fetch_source_bundle(config, diagnostics, provider_name="mock")
    processing_result = process_ingested_tables(ingestion_result.tables, diagnostics)

    players = processing_result.tables["player_entities"]

    assert "canonical_player_slug" in players.columns
    assert "normalized_player_name" in players.columns
    assert players["tour"].isin(["ATP", "WTA"]).all()
    assert players["canonical_player_slug"].str.len().gt(0).all()


def test_live_match_state_aligns_current_context(tmp_path: Path) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    ingestion_result = fetch_source_bundle(config, diagnostics, provider_name="mock")
    processing_result = process_ingested_tables(ingestion_result.tables, diagnostics)

    live_state = processing_result.tables["live_match_state"]

    assert "current_set_no" in live_state.columns
    assert "current_game_no" in live_state.columns
    assert "current_server_id" in live_state.columns
    assert live_state["current_set_no"].notna().all()
    assert live_state["current_game_no"].notna().all()


def test_missing_score_strings_create_quality_flags_without_fabricating_completeness(
    tmp_path: Path,
) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    ingestion_result = fetch_source_bundle(
        config,
        diagnostics,
        provider_name="mock",
        malformed_variant="null_live_scores",
    )
    processing_result = process_ingested_tables(ingestion_result.tables, diagnostics)

    match_entities = processing_result.tables["match_entities"]
    quality_flags = processing_result.tables["processing_quality_flags"]

    assert match_entities["set_score"].isna().any()
    assert match_entities["game_score"].isna().any()
    assert (match_entities["score_snapshot"].str.contains("NA")).any()

    flagged_fields = set(quality_flags["field_name"].dropna().tolist())
    assert "set_score" in flagged_fields
    assert "game_score" in flagged_fields


def test_bad_binary_point_flags_are_coerced_to_nullable_not_invented(
    tmp_path: Path,
) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    ingestion_result = fetch_source_bundle(
        config,
        diagnostics,
        provider_name="mock",
        malformed_variant="bad_point_flags",
    )
    processing_result = process_ingested_tables(ingestion_result.tables, diagnostics)

    derived = processing_result.tables["derived_metric_inputs"]

    assert derived["server_won_point"].isna().any() or derived["first_serve_in"].isna().any()
    assert str(derived["server_won_point"].dtype) == "Int64"
    assert str(derived["first_serve_in"].dtype) == "Int64"


def test_processing_validation_issue_table_is_tabular_even_when_empty(
    tmp_path: Path,
) -> None:
    config = _config(tmp_path, mode="test")
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    ingestion_result = fetch_source_bundle(config, diagnostics, provider_name="mock")
    processing_result = process_ingested_tables(ingestion_result.tables, diagnostics)

    validation_issues = processing_result.tables["processing_validation_issues"]

    assert isinstance(validation_issues, pd.DataFrame)
    assert set(["severity", "table_name", "code", "message"]).issubset(validation_issues.columns)