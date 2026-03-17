from __future__ import annotations

from pathlib import Path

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
from tennis_analytics.models import (
    build_clutch_performance_model,
    build_expected_points_profile,
    build_form_index_model,
    build_live_win_probability,
    build_match_outcome_prediction,
    build_serve_return_ratings,
    build_style_classification,
    build_surface_elo_summary,
)
from tennis_analytics.utils.config import AppConfig
from tennis_analytics.utils.diagnostics import DiagnosticsCollector
from tennis_analytics.utils.logging import configure_logging
from tennis_analytics.visualizations import (
    build_comparison_visual_tables,
    build_momentum_visual_tables,
    build_probability_visual_tables,
    build_scorecard_tables,
    build_trend_visual_tables,
)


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


def _prepared_context(tmp_path: Path):
    config = _config(tmp_path)
    logger = configure_logging(config)
    diagnostics = DiagnosticsCollector(config=config, logger=logger)

    ingestion_result = fetch_source_bundle(config, diagnostics, provider_name="mock")
    processing_result = process_ingested_tables(ingestion_result.tables, diagnostics)

    processed = processing_result.tables
    player_entities = processed["player_entities"]
    tournament_entities = processed["tournament_entities"]
    match_entities = processed["match_entities"]
    live_match_state = processed["live_match_state"]
    historical_match_summary = processed["historical_match_summary"]
    derived_metric_inputs = processed["derived_metric_inputs"]

    tournament_context = build_tournament_context(
        match_entities=match_entities,
        tournament_entities=tournament_entities,
        diagnostics=diagnostics,
    )
    live_context_summary = build_live_context_summary(
        live_match_state=live_match_state,
        match_entities=match_entities,
        diagnostics=diagnostics,
    )
    service_return_summary = build_service_return_summary(
        derived_metric_inputs=derived_metric_inputs,
        player_entities=player_entities,
        diagnostics=diagnostics,
    )
    pressure_summary = build_pressure_summary(
        derived_metric_inputs=derived_metric_inputs,
        player_entities=player_entities,
        diagnostics=diagnostics,
    )
    momentum_tables = build_momentum_tables(
        derived_metric_inputs=derived_metric_inputs,
        diagnostics=diagnostics,
    )
    player_form_summary = build_player_form_summary(
        historical_match_summary=historical_match_summary,
        player_entities=player_entities,
        diagnostics=diagnostics,
        recent_window=5,
    )
    surface_summary = build_surface_summary(
        historical_match_summary=historical_match_summary,
        player_entities=player_entities,
        diagnostics=diagnostics,
    )
    head_to_head_summary = build_head_to_head_summary(
        raw_head_to_head=ingestion_result.tables["raw_head_to_head"],
        player_entities=player_entities,
        diagnostics=diagnostics,
    )
    historical_comparison_summary = build_historical_comparison_summary(
        match_entities=match_entities,
        player_form_summary=player_form_summary,
        surface_summary=surface_summary,
        head_to_head_summary=head_to_head_summary,
        diagnostics=diagnostics,
    )
    serve_return_ratings = build_serve_return_ratings(
        service_return_summary=service_return_summary,
        diagnostics=diagnostics,
    )
    expected_points_profile = build_expected_points_profile(
        service_return_summary=service_return_summary,
        diagnostics=diagnostics,
    )
    form_index_model = build_form_index_model(
        player_form_summary=player_form_summary,
        diagnostics=diagnostics,
    )
    surface_elo_summary = build_surface_elo_summary(
        surface_summary=surface_summary,
        diagnostics=diagnostics,
    )
    clutch_performance_model = build_clutch_performance_model(
        pressure_summary=pressure_summary,
        diagnostics=diagnostics,
    )
    style_classification = build_style_classification(
        service_return_summary=service_return_summary,
        serve_return_ratings=serve_return_ratings,
        expected_points_profile=expected_points_profile,
        diagnostics=diagnostics,
    )
    live_win_probability = build_live_win_probability(
        live_context_summary=live_context_summary,
        momentum_summary=momentum_tables["momentum_summary"],
        historical_comparison_summary=historical_comparison_summary,
        player_entities=player_entities,
        form_index_model=form_index_model,
        surface_elo_summary=surface_elo_summary,
        diagnostics=diagnostics,
        requested_backend="cpu_numpy",
    )
    match_outcome_prediction = build_match_outcome_prediction(
        live_win_probability=live_win_probability,
        clutch_performance_model=clutch_performance_model,
        diagnostics=diagnostics,
    )

    return {
        "diagnostics": diagnostics,
        "historical_match_summary": historical_match_summary,
        "tournament_context": tournament_context,
        "live_context_summary": live_context_summary,
        "momentum_tables": momentum_tables,
        "player_form_summary": player_form_summary,
        "surface_summary": surface_summary,
        "head_to_head_summary": head_to_head_summary,
        "historical_comparison_summary": historical_comparison_summary,
        "live_win_probability": live_win_probability,
        "match_outcome_prediction": match_outcome_prediction,
        "style_classification": style_classification,
    }


def test_scorecard_visual_tables_build_cleanly(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    tables = build_scorecard_tables(
        live_context_summary=ctx["live_context_summary"],
        tournament_context=ctx["tournament_context"],
        live_win_probability=ctx["live_win_probability"],
        match_outcome_prediction=ctx["match_outcome_prediction"],
        diagnostics=ctx["diagnostics"],
    )

    assert "live_scorecards" in tables
    assert "tournament_scorecards" in tables
    assert "favorite_name" in tables["live_scorecards"].columns
    assert "coverage_label" in tables["tournament_scorecards"].columns


def test_momentum_visual_tables_build_cleanly(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    tables = build_momentum_visual_tables(
        momentum_detail=ctx["momentum_tables"]["momentum_detail"],
        momentum_summary=ctx["momentum_tables"]["momentum_summary"],
        diagnostics=ctx["diagnostics"],
    )

    assert "momentum_chart_data" in tables
    assert "momentum_badges" in tables
    assert "chart_point_index" in tables["momentum_chart_data"].columns
    assert "momentum_display_label" in tables["momentum_badges"].columns


def test_probability_visual_tables_build_cleanly(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    tables = build_probability_visual_tables(
        live_win_probability=ctx["live_win_probability"],
        diagnostics=ctx["diagnostics"],
    )

    assert "probability_scorecards" in tables
    assert "probability_band_table" in tables
    assert tables["probability_band_table"]["win_probability"].between(0, 1).all()


def test_comparison_visual_tables_build_cleanly(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    tables = build_comparison_visual_tables(
        historical_comparison_summary=ctx["historical_comparison_summary"],
        head_to_head_summary=ctx["head_to_head_summary"],
        style_classification=ctx["style_classification"],
        diagnostics=ctx["diagnostics"],
    )

    assert "comparison_matrix" in tables
    assert "style_matchup_summary" in tables
    assert "head_to_head_display" in tables
    assert "metric_name" in tables["comparison_matrix"].columns
    assert "record_string" in tables["head_to_head_display"].columns


def test_trend_visual_tables_build_cleanly(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    tables = build_trend_visual_tables(
        player_form_summary=ctx["player_form_summary"],
        surface_summary=ctx["surface_summary"],
        historical_match_summary=ctx["historical_match_summary"],
        diagnostics=ctx["diagnostics"],
    )

    assert "form_trend_table" in tables
    assert "surface_trend_table" in tables
    assert "historical_timeline_table" in tables
    assert "form_rank_within_tour" in tables["form_trend_table"].columns
    assert "rolling_win_rate_3" in tables["historical_timeline_table"].columns