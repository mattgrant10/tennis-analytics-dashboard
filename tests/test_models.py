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
    match_entities = processed["match_entities"]
    live_match_state = processed["live_match_state"]
    historical_match_summary = processed["historical_match_summary"]
    derived_metric_inputs = processed["derived_metric_inputs"]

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
    live_context_summary = build_live_context_summary(
        live_match_state=live_match_state,
        match_entities=match_entities,
        diagnostics=diagnostics,
    )

    return {
        "diagnostics": diagnostics,
        "player_entities": player_entities,
        "service_return_summary": service_return_summary,
        "pressure_summary": pressure_summary,
        "momentum_summary": momentum_tables["momentum_summary"],
        "player_form_summary": player_form_summary,
        "surface_summary": surface_summary,
        "historical_comparison_summary": historical_comparison_summary,
        "live_context_summary": live_context_summary,
    }


def test_rating_and_expected_points_models_build_cleanly(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    ratings = build_serve_return_ratings(
        service_return_summary=ctx["service_return_summary"],
        diagnostics=ctx["diagnostics"],
    )
    expected = build_expected_points_profile(
        service_return_summary=ctx["service_return_summary"],
        diagnostics=ctx["diagnostics"],
    )

    assert "combined_rating" in ratings.columns
    assert "expected_serve_points_won_pct" in expected.columns
    assert expected["expected_serve_points_won_pct"].between(0, 1).all()
    assert expected["expected_return_points_won_pct"].between(0, 1).all()


def test_form_surface_and_clutch_models_build_cleanly(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    form_model = build_form_index_model(
        player_form_summary=ctx["player_form_summary"],
        diagnostics=ctx["diagnostics"],
    )
    surface_elo = build_surface_elo_summary(
        surface_summary=ctx["surface_summary"],
        diagnostics=ctx["diagnostics"],
    )
    clutch = build_clutch_performance_model(
        pressure_summary=ctx["pressure_summary"],
        diagnostics=ctx["diagnostics"],
    )

    assert "adjusted_form_rating" in form_model.columns
    assert "surface_elo_rating" in surface_elo.columns
    assert "clutch_rating" in clutch.columns


def test_style_classification_returns_controlled_states(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    ratings = build_serve_return_ratings(
        service_return_summary=ctx["service_return_summary"],
        diagnostics=ctx["diagnostics"],
    )
    expected = build_expected_points_profile(
        service_return_summary=ctx["service_return_summary"],
        diagnostics=ctx["diagnostics"],
    )
    style = build_style_classification(
        service_return_summary=ctx["service_return_summary"],
        serve_return_ratings=ratings,
        expected_points_profile=expected,
        diagnostics=ctx["diagnostics"],
    )

    assert "style_classification" in style.columns
    assert "availability_state" in style.columns
    assert style["style_classification"].notna().all()


def test_live_win_probability_outputs_are_bounded_and_named(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    form_model = build_form_index_model(
        player_form_summary=ctx["player_form_summary"],
        diagnostics=ctx["diagnostics"],
    )
    surface_elo = build_surface_elo_summary(
        surface_summary=ctx["surface_summary"],
        diagnostics=ctx["diagnostics"],
    )

    live_win_probability = build_live_win_probability(
        live_context_summary=ctx["live_context_summary"],
        momentum_summary=ctx["momentum_summary"],
        historical_comparison_summary=ctx["historical_comparison_summary"],
        player_entities=ctx["player_entities"],
        form_index_model=form_model,
        surface_elo_summary=surface_elo,
        diagnostics=ctx["diagnostics"],
        requested_backend="cpu_numpy",
    )

    assert live_win_probability["player_a_win_probability"].between(0, 1).all()
    assert live_win_probability["player_b_win_probability"].between(0, 1).all()
    assert (live_win_probability["compute_backend"] == "cpu_numpy").all()
    assert "dominant_signal" in live_win_probability.columns


def test_match_outcome_prediction_builds_cleanly(tmp_path: Path) -> None:
    ctx = _prepared_context(tmp_path)

    form_model = build_form_index_model(
        player_form_summary=ctx["player_form_summary"],
        diagnostics=ctx["diagnostics"],
    )
    surface_elo = build_surface_elo_summary(
        surface_summary=ctx["surface_summary"],
        diagnostics=ctx["diagnostics"],
    )
    live_win_probability = build_live_win_probability(
        live_context_summary=ctx["live_context_summary"],
        momentum_summary=ctx["momentum_summary"],
        historical_comparison_summary=ctx["historical_comparison_summary"],
        player_entities=ctx["player_entities"],
        form_index_model=form_model,
        surface_elo_summary=surface_elo,
        diagnostics=ctx["diagnostics"],
        requested_backend="cpu_numpy",
    )
    clutch = build_clutch_performance_model(
        pressure_summary=ctx["pressure_summary"],
        diagnostics=ctx["diagnostics"],
    )

    prediction = build_match_outcome_prediction(
        live_win_probability=live_win_probability,
        clutch_performance_model=clutch,
        diagnostics=ctx["diagnostics"],
    )

    assert "predicted_winner_name" in prediction.columns
    assert "confidence_label" in prediction.columns
    assert prediction["predicted_winner_name"].notna().all()