from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_scorecard_tables(
    live_context_summary: pd.DataFrame,
    tournament_context: pd.DataFrame,
    live_win_probability: pd.DataFrame,
    match_outcome_prediction: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_scorecard_tables_start",
            message="Building scorecard visualization tables.",
            payload={
                "live_context_rows": int(live_context_summary.shape[0]),
                "tournament_context_rows": int(tournament_context.shape[0]),
                "win_probability_rows": int(live_win_probability.shape[0]),
                "prediction_rows": int(match_outcome_prediction.shape[0]),
            },
        )

    live_scorecards = (
        live_context_summary.merge(
            live_win_probability[
                [
                    "match_id",
                    "player_a_win_probability",
                    "player_b_win_probability",
                    "dominant_signal",
                ]
            ],
            on="match_id",
            how="left",
        )
        .merge(
            match_outcome_prediction[
                [
                    "match_id",
                    "predicted_winner_name",
                    "confidence_label",
                    "volatility_label",
                ]
            ],
            on="match_id",
            how="left",
        )
    )

    live_scorecards["favorite_name"] = np.where(
        live_scorecards["player_a_win_probability"].fillna(0.5)
        >= live_scorecards["player_b_win_probability"].fillna(0.5),
        live_scorecards["player_a_name"],
        live_scorecards["player_b_name"],
    )
    live_scorecards["favorite_probability"] = (
        live_scorecards[
            ["player_a_win_probability", "player_b_win_probability"]
        ].max(axis=1)
    ).round(4)

    live_scorecards["scoreline_display"] = live_scorecards["score_snapshot"]
    live_scorecards["match_state_display"] = (
        "Set "
        + live_scorecards["current_set_no"].fillna(0).astype(int).astype(str)
        + " | Game "
        + live_scorecards["current_game_no"].fillna(0).astype(int).astype(str)
    )

    live_scorecards = live_scorecards[
        [
            "match_id",
            "tournament_id",
            "tour",
            "surface",
            "round",
            "player_a_name",
            "player_b_name",
            "scoreline_display",
            "match_state_display",
            "leader_name",
            "context_priority",
            "pressure_score_visible",
            "favorite_name",
            "favorite_probability",
            "predicted_winner_name",
            "confidence_label",
            "volatility_label",
            "dominant_signal",
            "player_a_win_probability",
            "player_b_win_probability",
        ]
    ].copy()

    tournament_scorecards = tournament_context.copy()
    tournament_scorecards["coverage_label"] = np.select(
        [
            tournament_scorecards["point_resolution_share"].fillna(0) >= 0.99,
            tournament_scorecards["point_resolution_share"].fillna(0) >= 0.50,
            tournament_scorecards["game_resolution_share"].fillna(0) >= 0.50,
        ],
        [
            "point_coverage",
            "mixed_coverage",
            "game_coverage",
        ],
        default="snapshot_only",
    )
    tournament_scorecards["activity_label"] = np.where(
        tournament_scorecards["live_match_count"].fillna(0) >= 2,
        "busy",
        "focused",
    )

    tournament_scorecards = tournament_scorecards[
        [
            "tournament_id",
            "tournament_name",
            "canonical_tournament_slug",
            "tour",
            "surface",
            "round",
            "is_live",
            "live_match_count",
            "point_resolution_share",
            "game_resolution_share",
            "coverage_label",
            "activity_label",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_scorecard_tables_finish",
            message="Scorecard visualization tables built.",
            payload={
                "live_scorecards_rows": int(live_scorecards.shape[0]),
                "tournament_scorecards_rows": int(tournament_scorecards.shape[0]),
            },
        )

    return {
        "live_scorecards": live_scorecards,
        "tournament_scorecards": tournament_scorecards,
    }