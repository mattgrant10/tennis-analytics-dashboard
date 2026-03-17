from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_momentum_visual_tables(
    momentum_detail: pd.DataFrame,
    momentum_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_momentum_visual_tables_start",
            message="Building momentum visualization tables.",
            payload={
                "momentum_detail_rows": int(momentum_detail.shape[0]),
                "momentum_summary_rows": int(momentum_summary.shape[0]),
            },
        )

    chart_data = momentum_detail.sort_values(["match_id", "point_id"]).copy()
    chart_data["chart_point_index"] = chart_data.groupby("match_id").cumcount() + 1
    chart_data["momentum_balance"] = (
        pd.to_numeric(chart_data["player_a_last_5_share"], errors="coerce").fillna(0.5)
        - 0.5
    ).round(3)

    chart_data["momentum_side"] = np.select(
        [
            chart_data["momentum_balance"] >= 0.15,
            chart_data["momentum_balance"] <= -0.15,
        ],
        [
            "player_a",
            "player_b",
        ],
        default="balanced",
    )

    chart_data["winner_display"] = np.where(
        chart_data["winner_side"] == "A",
        chart_data["player_a_name"],
        chart_data["player_b_name"],
    )

    chart_data = chart_data[
        [
            "match_id",
            "chart_point_index",
            "point_id",
            "player_a_name",
            "player_b_name",
            "winner_display",
            "server",
            "score_state",
            "pressure_point",
            "player_a_last_3_share",
            "player_a_last_5_share",
            "player_a_last_10_share",
            "momentum_balance",
            "momentum_side",
        ]
    ].copy()

    badges = momentum_summary.copy()
    badges["current_streak_owner"] = np.select(
        [
            badges["current_streak_side"] == "A",
            badges["current_streak_side"] == "B",
        ],
        [
            badges["player_a_name"],
            badges["player_b_name"],
        ],
        default=None,
    )

    badges["momentum_display_label"] = np.select(
        [
            badges["momentum_label"] == "player_a_up",
            badges["momentum_label"] == "player_b_up",
        ],
        [
            badges["player_a_name"] + " gaining momentum",
            badges["player_b_name"] + " gaining momentum",
        ],
        default="Momentum balanced",
    )

    badges = badges[
        [
            "match_id",
            "player_a_name",
            "player_b_name",
            "player_a_last_3_share",
            "player_a_last_5_share",
            "player_a_last_10_share",
            "current_streak_side",
            "current_streak_owner",
            "current_streak_length",
            "pressure_points_last_10",
            "momentum_label",
            "momentum_display_label",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_momentum_visual_tables_finish",
            message="Momentum visualization tables built.",
            payload={
                "chart_rows": int(chart_data.shape[0]),
                "badge_rows": int(badges.shape[0]),
            },
        )

    return {
        "momentum_chart_data": chart_data,
        "momentum_badges": badges,
    }