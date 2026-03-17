from __future__ import annotations

import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_surface_summary(
    historical_match_summary: pd.DataFrame,
    player_entities: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_surface_summary_start",
            message="Building surface-specific comparative summaries.",
            payload={"historical_rows": int(historical_match_summary.shape[0])},
        )

    summary = (
        historical_match_summary.groupby(["player_id", "surface"], as_index=False)
        .agg(
            surface_matches=("won", "count"),
            surface_wins=("won", "sum"),
            surface_win_rate=("won", "mean"),
            avg_aces_surface=("aces", "mean"),
            avg_double_faults_surface=("double_faults", "mean"),
            avg_first_serve_pct_surface=("first_serve_pct", "mean"),
        )
    )

    summary = summary.merge(
        player_entities[["player_id", "player_name", "tour"]],
        on="player_id",
        how="left",
    )

    summary = summary[
        [
            "player_id",
            "player_name",
            "tour",
            "surface",
            "surface_matches",
            "surface_wins",
            "surface_win_rate",
            "avg_aces_surface",
            "avg_double_faults_surface",
            "avg_first_serve_pct_surface",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_surface_summary_finish",
            message="Surface summaries built.",
            payload={"output_rows": int(summary.shape[0])},
        )

    return summary