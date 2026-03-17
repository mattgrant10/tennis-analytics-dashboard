from __future__ import annotations

from pathlib import Path

import pandas as pd

from tennis_analytics.analytics import (
    build_head_to_head_summary,
    build_historical_comparison_summary,
    build_live_context_summary,
    build_momentum_tables,
    build_player_form_summary,
    build_pressure_summary,
    build_service_return_summary,
    build_surface_summary,
    build_tournament_context,
)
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


def _prepared_tables(tmp_path: Path) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], DiagnosticsCollector]:
    config = _config(tmp_path)
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    ingestion_result = fetch_source_bundle(config, diagnostics, provider_name="mock")
    processing_result = process_ingested_tables(ingestion_result.tables, diagnostics)

    return ingestion_result.tables, processing_result.tables, diagnostics


def test_live_context_and_tournament_context_build_cleanly(tmp_path: Path) -> None:
    raw, processed, diagnostics = _prepared_tables(tmp_path)

    tournament_context = build_tournament_context(
        match_entities=processed["match_entities"],
        tournament_entities=processed["tournament_entities"],
        diagnostics=diagnostics,
    )
    live_context = build_live_context_summary(
        live_match_state=processed["live_match_state"],
        match_entities=processed["match_entities"],
        diagnostics=diagnostics,
    )

    assert not tournament_context.empty
    assert not live_context.empty
    assert "tournament_name" in tournament_context.columns
    assert "leader_name" in live_context.columns
    assert "context_priority" in live_context.columns


def test_service_return_and_pressure_summaries_have_expected_columns(tmp_path: Path) -> None:
    raw, processed, diagnostics = _prepared_tables(tmp_path)

    service_return = build_service_return_summary(
        derived_metric_inputs=processed["derived_metric_inputs"],
        player_entities=processed["player_entities"],
        diagnostics=diagnostics,
    )
    pressure = build_pressure_summary(
        derived_metric_inputs=processed["derived_metric_inputs"],
        player_entities=processed["player_entities"],
        diagnostics=diagnostics,
    )

    assert "first_serve_pct" in service_return.columns
    assert "return_points_won_pct" in service_return.columns
    assert "overall_clutch_index" in pressure.columns
    assert pressure["overall_clutch_index"].notna().any()


def test_momentum_tables_return_detail_and_summary(tmp_path: Path) -> None:
    raw, processed, diagnostics = _prepared_tables(tmp_path)

    momentum_tables = build_momentum_tables(
        derived_metric_inputs=processed["derived_metric_inputs"],
        diagnostics=diagnostics,
    )

    assert "momentum_detail" in momentum_tables
    assert "momentum_summary" in momentum_tables
    assert "player_a_last_5_share" in momentum_tables["momentum_summary"].columns
    assert "current_streak_length" in momentum_tables["momentum_summary"].columns


def test_form_and_surface_analytics_return_expected_outputs(tmp_path: Path) -> None:
    raw, processed, diagnostics = _prepared_tables(tmp_path)

    form = build_player_form_summary(
        historical_match_summary=processed["historical_match_summary"],
        player_entities=processed["player_entities"],
        diagnostics=diagnostics,
        recent_window=5,
    )
    surface = build_surface_summary(
        historical_match_summary=processed["historical_match_summary"],
        player_entities=processed["player_entities"],
        diagnostics=diagnostics,
    )

    assert "form_index" in form.columns
    assert "surface_win_rate" in surface.columns
    assert set(surface["surface"].dropna().unique()).issubset({"Hard", "Clay"})


def test_head_to_head_and_historical_comparison_align_to_live_matches(tmp_path: Path) -> None:
    raw, processed, diagnostics = _prepared_tables(tmp_path)

    form = build_player_form_summary(
        historical_match_summary=processed["historical_match_summary"],
        player_entities=processed["player_entities"],
        diagnostics=diagnostics,
        recent_window=5,
    )
    surface = build_surface_summary(
        historical_match_summary=processed["historical_match_summary"],
        player_entities=processed["player_entities"],
        diagnostics=diagnostics,
    )
    h2h = build_head_to_head_summary(
        raw_head_to_head=raw["raw_head_to_head"],
        player_entities=processed["player_entities"],
        diagnostics=diagnostics,
    )
    historical_comparison = build_historical_comparison_summary(
        match_entities=processed["match_entities"],
        player_form_summary=form,
        surface_summary=surface,
        head_to_head_summary=h2h,
        diagnostics=diagnostics,
    )

    assert not h2h.empty
    assert not historical_comparison.empty
    assert "player_a_h2h_wins" in historical_comparison.columns
    assert "form_edge_a_minus_b" in historical_comparison.columns
    assert set(historical_comparison["match_id"]) == set(processed["match_entities"]["match_id"])