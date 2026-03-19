from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd

from tennis_analytics.analytics import (
    build_break_pattern_summary,
    build_head_to_head_summary,
    build_historical_comparison_summary,
    build_live_context_summary,
    build_matchup_style_summary,
    build_momentum_tables,
    build_player_form_summary,
    build_pressure_summary,
    build_recent_workload_summary,
    build_service_return_summary,
    build_set_structure_summary,
    build_surface_summary,
    build_tiebreak_summary,
    build_tournament_context,
)
from tennis_analytics.compute.router import build_backend_status_frame
from tennis_analytics.data_ingestion.exceptions import IngestionError
from tennis_analytics.data_ingestion.factory import fetch_source_bundle
from tennis_analytics.data_processing.normalizers import process_ingested_tables
from tennis_analytics.models import (
    build_clutch_performance_model,
    build_expected_points_profile,
    build_form_index_model,
    build_live_win_probability,
    build_matt_adjusted_overlay,
    build_match_outcome_prediction,
    build_serve_return_ratings,
    build_style_classification,
    build_surface_elo_summary,
)
from tennis_analytics.features import update_history_store
from tennis_analytics.utils.config import AppConfig
from tennis_analytics.utils.diagnostics import DiagnosticsCollector
from tennis_analytics.utils.logging import log_stage
from tennis_analytics.utils.progress import PipelineProgress
from tennis_analytics.visualizations import (
    build_comparison_visual_tables,
    build_matt_adjusted_visual_tables,
    build_momentum_visual_tables,
    build_probability_visual_tables,
    build_scorecard_tables,
    build_trend_visual_tables,
)


@dataclass(slots=True)
class PipelineArtifacts:
    tables: dict[str, pd.DataFrame]
    diagnostics: DiagnosticsCollector


def run_pipeline(
    config: AppConfig,
    logger: logging.Logger,
    provider_name: str | None = None,
    malformed_variant: str | None = None,
) -> PipelineArtifacts:
    diagnostics = DiagnosticsCollector(config=config, logger=logger)
    tables: dict[str, pd.DataFrame] = {}

    diagnostics.emit_event(
        stage="pipeline",
        operation="start",
        message="Pipeline execution started.",
        payload={
            "mode": config.app.product_mode,
            "provider_name": provider_name or "default",
            "malformed_variant": malformed_variant or "none",
        },
    )

    with PipelineProgress(
        total=27,
        description="Tennis analytics pipeline",
        enabled=config.active_mode.show_progress,
    ) as progress:
        progress.step("Acquiring raw tables through ingestion layer")
        ingestion_result = fetch_source_bundle(
            app_config=config,
            diagnostics=diagnostics,
            provider_name=provider_name,
            malformed_variant=malformed_variant,
        )

        raw = ingestion_result.tables
        tables.update(raw)

        issues_frame = ingestion_result.issue_frame()
        diagnostics.capture_table(
            issues_frame,
            name="ingestion_issues",
            stage="ingestion",
            operation="issue_frame_build",
            notes="Structured ingestion issues generated during source validation.",
        )
        tables["ingestion_issues"] = issues_frame

        metadata_frame = pd.DataFrame([ingestion_result.metadata])
        diagnostics.capture_table(
            metadata_frame,
            name="ingestion_metadata",
            stage="ingestion",
            operation="metadata_frame_build",
            notes="Provider request and response metadata emitted by ingestion.",
        )
        tables["ingestion_metadata"] = metadata_frame

        log_stage(
            logger,
            "ingestion",
            "Ingestion bundle received by pipeline.",
            provider=ingestion_result.provider_name,
            raw_table_count=len(raw),
            error_count=ingestion_result.error_count,
            warning_count=ingestion_result.warning_count,
        )

        if ingestion_result.has_errors:
            diagnostics.emit_event(
                stage="pipeline",
                operation="stop_after_ingestion",
                message=(
                    "Pipeline stopped after ingestion because error-level validation "
                    "findings were detected."
                ),
                payload={
                    "error_count": ingestion_result.error_count,
                    "warning_count": ingestion_result.warning_count,
                },
                level="error" if config.active_mode.fail_fast else "warning",
            )

            if config.active_mode.fail_fast:
                raise IngestionError(
                    "Ingestion returned error-level findings.\n"
                    f"{issues_frame.to_string(index=False)}"
                )

            diagnostics.emit_event(
                stage="pipeline",
                operation="return_partial_artifacts",
                message=(
                    "Returning partial artifacts only. Downstream processing was skipped "
                    "to prevent invalid raw inputs from leaking into analytics."
                ),
                payload={"returned_tables": list(tables.keys())},
                level="warning",
            )
            return PipelineArtifacts(tables=tables, diagnostics=diagnostics)

        progress.step("Normalizing ingested tables into canonical processed schemas")
        processing_result = process_ingested_tables(raw, diagnostics)
        tables.update(processing_result.tables)

        player_entities = processing_result.tables["player_entities"]
        tournament_entities = processing_result.tables["tournament_entities"]
        match_entities = processing_result.tables["match_entities"]
        live_match_state = processing_result.tables["live_match_state"]
        historical_match_summary = processing_result.tables["historical_match_summary"]
        derived_metric_inputs = processing_result.tables["derived_metric_inputs"]

        progress.step("Inspecting compute backend availability")
        compute_backend_status = build_backend_status_frame()
        diagnostics.capture_table(
            compute_backend_status,
            name="compute_backend_status",
            stage="compute",
            operation="build_backend_status_frame",
            notes="Available compute backends and current configuration visibility.",
        )
        tables["compute_backend_status"] = compute_backend_status

        progress.step("Building live and tournament context analytics")
        tournament_context = build_tournament_context(
            match_entities=match_entities,
            tournament_entities=tournament_entities,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            tournament_context,
            name="tournament_context",
            stage="analytics",
            operation="build_tournament_context",
            notes="Tournament-level navigation context built from canonical entities.",
        )
        tables["tournament_context"] = tournament_context

        live_context_summary = build_live_context_summary(
            live_match_state=live_match_state,
            match_entities=match_entities,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            live_context_summary,
            name="live_context_summary",
            stage="analytics",
            operation="build_live_context_summary",
            notes="Central live match context table.",
        )
        tables["live_context_summary"] = live_context_summary

        progress.step("Building service and return analytics")
        service_return_summary = build_service_return_summary(
            derived_metric_inputs=derived_metric_inputs,
            player_entities=player_entities,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            service_return_summary,
            name="service_return_summary",
            stage="analytics",
            operation="build_service_return_summary",
            notes="Service and return performance analytics.",
        )
        tables["service_return_summary"] = service_return_summary

        progress.step("Building pressure analytics")
        pressure_summary = build_pressure_summary(
            derived_metric_inputs=derived_metric_inputs,
            player_entities=player_entities,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            pressure_summary,
            name="pressure_summary",
            stage="analytics",
            operation="build_pressure_summary",
            notes="Pressure-point and clutch analytics.",
        )
        tables["pressure_summary"] = pressure_summary

        progress.step("Building set-structure analytics")
        set_structure_summary = build_set_structure_summary(
            live_context_summary=live_context_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            set_structure_summary,
            name="set_structure_summary",
            stage="analytics",
            operation="build_set_structure_summary",
            notes="Set-score structure analytics for live matches.",
        )
        tables["set_structure_summary"] = set_structure_summary

        progress.step("Building tiebreak analytics")
        tiebreak_summary = build_tiebreak_summary(
            live_context_summary=live_context_summary,
            service_return_summary=service_return_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            tiebreak_summary,
            name="tiebreak_summary",
            stage="analytics",
            operation="build_tiebreak_summary",
            notes="Tiebreak propensity analytics for live matches.",
        )
        tables["tiebreak_summary"] = tiebreak_summary

        progress.step("Building break-pattern analytics")
        break_pattern_summary = build_break_pattern_summary(
            derived_metric_inputs=derived_metric_inputs,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            break_pattern_summary,
            name="break_pattern_summary",
            stage="analytics",
            operation="build_break_pattern_summary",
            notes="Break-pattern analytics derived from point-level inputs.",
        )
        tables["break_pattern_summary"] = break_pattern_summary

        progress.step("Building momentum analytics")
        momentum_tables = build_momentum_tables(
            derived_metric_inputs=derived_metric_inputs,
            diagnostics=diagnostics,
        )
        for name, df in momentum_tables.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="analytics",
                operation="build_momentum_tables",
                notes="Momentum analytics derived from point sequences.",
            )
            tables[name] = df

        progress.step("Building player form analytics")
        player_form_summary = build_player_form_summary(
            historical_match_summary=historical_match_summary,
            player_entities=player_entities,
            diagnostics=diagnostics,
            recent_window=5,
        )
        diagnostics.capture_table(
            player_form_summary,
            name="player_form_summary",
            stage="analytics",
            operation="build_player_form_summary",
            notes="Recent form summaries derived from historical match summaries.",
        )
        tables["player_form_summary"] = player_form_summary

        progress.step("Building recent workload analytics")
        recent_workload_summary = build_recent_workload_summary(
            historical_match_summary=historical_match_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            recent_workload_summary,
            name="recent_workload_summary",
            stage="analytics",
            operation="build_recent_workload_summary",
            notes="Recent workload summaries for rolling windows.",
        )
        tables["recent_workload_summary"] = recent_workload_summary

        progress.step("Building surface analytics")
        surface_summary = build_surface_summary(
            historical_match_summary=historical_match_summary,
            player_entities=player_entities,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            surface_summary,
            name="surface_summary",
            stage="analytics",
            operation="build_surface_summary",
            notes="Surface-specific comparative summaries.",
        )
        tables["surface_summary"] = surface_summary

        progress.step("Building head-to-head analytics")
        head_to_head_summary = build_head_to_head_summary(
            raw_head_to_head=raw["raw_head_to_head"],
            player_entities=player_entities,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            head_to_head_summary,
            name="head_to_head_summary",
            stage="analytics",
            operation="build_head_to_head_summary",
            notes="Head-to-head comparison summary.",
        )
        tables["head_to_head_summary"] = head_to_head_summary

        progress.step("Building historical comparison analytics")
        historical_comparison_summary = build_historical_comparison_summary(
            match_entities=match_entities,
            player_form_summary=player_form_summary,
            surface_summary=surface_summary,
            head_to_head_summary=head_to_head_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            historical_comparison_summary,
            name="historical_comparison_summary",
            stage="analytics",
            operation="build_historical_comparison_summary",
            notes="Live-match historical comparison analytics.",
        )
        tables["historical_comparison_summary"] = historical_comparison_summary

        progress.step("Updating historical feature store")
        update_history_store(tables=tables, diagnostics=diagnostics)

        progress.step("Building serve and return rating models")
        serve_return_ratings = build_serve_return_ratings(
            service_return_summary=service_return_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            serve_return_ratings,
            name="serve_return_ratings",
            stage="models",
            operation="build_serve_return_ratings",
            notes="Model-derived serve and return ratings.",
        )
        tables["serve_return_ratings"] = serve_return_ratings

        progress.step("Building expected points and form models")
        expected_points_profile = build_expected_points_profile(
            service_return_summary=service_return_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            expected_points_profile,
            name="expected_points_profile",
            stage="models",
            operation="build_expected_points_profile",
            notes="Expected serve/return point model outputs.",
        )
        tables["expected_points_profile"] = expected_points_profile

        form_index_model = build_form_index_model(
            player_form_summary=player_form_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            form_index_model,
            name="form_index_model",
            stage="models",
            operation="build_form_index_model",
            notes="Model-style form ratings.",
        )
        tables["form_index_model"] = form_index_model

        progress.step("Building surface, clutch, and style models")
        surface_elo_summary = build_surface_elo_summary(
            surface_summary=surface_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            surface_elo_summary,
            name="surface_elo_summary",
            stage="models",
            operation="build_surface_elo_summary",
            notes="Surface-adjusted Elo-style rating outputs.",
        )
        tables["surface_elo_summary"] = surface_elo_summary

        clutch_performance_model = build_clutch_performance_model(
            pressure_summary=pressure_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            clutch_performance_model,
            name="clutch_performance_model",
            stage="models",
            operation="build_clutch_performance_model",
            notes="Clutch-performance rating outputs.",
        )
        tables["clutch_performance_model"] = clutch_performance_model

        style_classification = build_style_classification(
            service_return_summary=service_return_summary,
            serve_return_ratings=serve_return_ratings,
            expected_points_profile=expected_points_profile,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            style_classification,
            name="style_classification",
            stage="models",
            operation="build_style_classification",
            notes="Model-derived player style classifications.",
        )
        tables["style_classification"] = style_classification

        progress.step("Building matchup style analytics")
        matchup_style_summary = build_matchup_style_summary(
            live_context_summary=live_context_summary,
            style_classification=style_classification,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            matchup_style_summary,
            name="matchup_style_summary",
            stage="analytics",
            operation="build_matchup_style_summary",
            notes="Matchup style analytics derived from live style classifications.",
        )
        tables["matchup_style_summary"] = matchup_style_summary

        progress.step("Building live win probability and outcome models")
        live_win_probability = build_live_win_probability(
            live_context_summary=live_context_summary,
            momentum_summary=momentum_tables["momentum_summary"],
            historical_comparison_summary=historical_comparison_summary,
            player_entities=player_entities,
            form_index_model=form_index_model,
            surface_elo_summary=surface_elo_summary,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            live_win_probability,
            name="live_win_probability",
            stage="models",
            operation="build_live_win_probability",
            notes="Live win-probability model outputs using routed compute backends.",
        )
        tables["live_win_probability"] = live_win_probability

        matt_adjusted_outputs = build_matt_adjusted_overlay(
            live_win_probability=live_win_probability,
            historical_comparison_summary=historical_comparison_summary,
            momentum_summary=momentum_tables["momentum_summary"],
            pressure_summary=pressure_summary,
            set_structure_summary=set_structure_summary,
            tiebreak_summary=tiebreak_summary,
            break_pattern_summary=break_pattern_summary,
            recent_workload_summary=recent_workload_summary,
            matchup_style_summary=matchup_style_summary,
            diagnostics=diagnostics,
        )
        for name, df in matt_adjusted_outputs.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="models",
                operation="build_matt_adjusted_overlay",
                notes="Matt-adjusted overlay probability outputs and component contributions.",
            )
            tables[name] = df

        match_outcome_prediction = build_match_outcome_prediction(
            live_win_probability=live_win_probability,
            clutch_performance_model=clutch_performance_model,
            diagnostics=diagnostics,
        )
        diagnostics.capture_table(
            match_outcome_prediction,
            name="match_outcome_prediction",
            stage="models",
            operation="build_match_outcome_prediction",
            notes="Match outcome prediction outputs derived from win probability and clutch context.",
        )
        tables["match_outcome_prediction"] = match_outcome_prediction

        progress.step("Building scorecard visualization tables")
        scorecard_tables = build_scorecard_tables(
            live_context_summary=live_context_summary,
            tournament_context=tournament_context,
            live_win_probability=live_win_probability,
            match_outcome_prediction=match_outcome_prediction,
            diagnostics=diagnostics,
        )
        for name, df in scorecard_tables.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="visualizations",
                operation="build_scorecard_tables",
                notes="Scorecard-ready dashboard input table.",
            )
            tables[name] = df

        progress.step("Building momentum visualization tables")
        momentum_visual_tables = build_momentum_visual_tables(
            momentum_detail=momentum_tables["momentum_detail"],
            momentum_summary=momentum_tables["momentum_summary"],
            diagnostics=diagnostics,
        )
        for name, df in momentum_visual_tables.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="visualizations",
                operation="build_momentum_visual_tables",
                notes="Momentum chart-ready dashboard input table.",
            )
            tables[name] = df

        progress.step("Building probability visualization tables")
        probability_visual_tables = build_probability_visual_tables(
            live_win_probability=live_win_probability,
            diagnostics=diagnostics,
        )
        for name, df in probability_visual_tables.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="visualizations",
                operation="build_probability_visual_tables",
                notes="Probability display-ready dashboard input table.",
            )
            tables[name] = df

        progress.step("Building Matt-adjusted visualization tables")
        matt_adjusted_visual_tables = build_matt_adjusted_visual_tables(
            matt_adjusted_summary=tables["matt_adjusted_summary"],
            matt_adjusted_components=tables["matt_adjusted_components"],
            diagnostics=diagnostics,
        )
        for name, df in matt_adjusted_visual_tables.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="visualizations",
                operation="build_matt_adjusted_visual_tables",
                notes="Matt-adjusted dashboard input tables.",
            )
            tables[name] = df

        progress.step("Building comparison visualization tables")
        comparison_visual_tables = build_comparison_visual_tables(
            historical_comparison_summary=historical_comparison_summary,
            head_to_head_summary=head_to_head_summary,
            style_classification=style_classification,
            diagnostics=diagnostics,
        )
        for name, df in comparison_visual_tables.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="visualizations",
                operation="build_comparison_visual_tables",
                notes="Comparison-ready dashboard input table.",
            )
            tables[name] = df

        progress.step("Building trend visualization tables")
        trend_visual_tables = build_trend_visual_tables(
            player_form_summary=player_form_summary,
            surface_summary=surface_summary,
            historical_match_summary=historical_match_summary,
            diagnostics=diagnostics,
        )
        for name, df in trend_visual_tables.items():
            diagnostics.capture_table(
                df,
                name=name,
                stage="visualizations",
                operation="build_trend_visual_tables",
                notes="Trend-ready dashboard input table.",
            )
            tables[name] = df

    diagnostics.emit_event(
        stage="pipeline",
        operation="finish",
        message="Pipeline execution completed.",
        payload={
            "mode": config.app.product_mode,
            "table_count": len(tables),
        },
    )

    return PipelineArtifacts(tables=tables, diagnostics=diagnostics)
