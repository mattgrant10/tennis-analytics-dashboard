from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_trend_visual_tables(
    player_form_summary: pd.DataFrame,
    surface_summary: pd.DataFrame,
    historical_match_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_trend_visual_tables_start",
            message="Building trend visualization tables.",
            payload={
                "form_rows": int(player_form_summary.shape[0]),
                "surface_rows": int(surface_summary.shape[0]),
                "historical_rows": int(historical_match_summary.shape[0]),
            },
        )

    form_trend_table = player_form_summary.copy()
    form_trend_table["form_rank_within_tour"] = (
        form_trend_table.groupby("tour")["form_index"]
        .rank(ascending=False, method="dense", na_option="bottom")
        .astype("Int64")
    )
    form_trend_table["streak_direction"] = np.select(
        [
            pd.to_numeric(form_trend_table["current_streak"], errors="coerce").fillna(0) > 0,
            pd.to_numeric(form_trend_table["current_streak"], errors="coerce").fillna(0) < 0,
        ],
        [
            "up",
            "down",
        ],
        default="flat",
    )
    form_trend_table = form_trend_table[
        [
            "player_id",
            "player_name",
            "tour",
            "recent_matches",
            "wins_last_n",
            "losses_last_n",
            "win_rate_last_n",
            "form_index",
            "current_streak",
            "streak_direction",
            "form_rank_within_tour",
            "last_match_date",
        ]
    ].copy()

    surface_trend_table = surface_summary.copy()
    surface_trend_table["surface_rank_within_tour_surface"] = (
        surface_trend_table.groupby(["tour", "surface"])["surface_win_rate"]
        .rank(ascending=False, method="dense", na_option="bottom")
        .astype("Int64")
    )
    surface_trend_table = surface_trend_table[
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
            "surface_rank_within_tour_surface",
        ]
    ].copy()

    player_lookup = player_form_summary[["player_id", "player_name", "tour"]].drop_duplicates()
    historical_timeline_table = (
        historical_match_summary.sort_values(["player_id", "match_date"])
        .merge(player_lookup, on=["player_id", "tour"], how="left")
        .copy()
    )

    historical_timeline_table["match_index"] = (
        historical_timeline_table.groupby("player_id").cumcount() + 1
    )
    historical_timeline_table["rolling_win_rate_3"] = (
        historical_timeline_table.groupby("player_id")["won"]
        .transform(lambda s: s.rolling(3, min_periods=1).mean())
        .round(3)
    )
    historical_timeline_table["rolling_first_serve_pct_3"] = (
        historical_timeline_table.groupby("player_id")["first_serve_pct"]
        .transform(lambda s: s.rolling(3, min_periods=1).mean())
        .round(3)
    )
    historical_timeline_table["rolling_aces_3"] = (
        historical_timeline_table.groupby("player_id")["aces"]
        .transform(lambda s: s.rolling(3, min_periods=1).mean())
        .round(3)
    )

    historical_timeline_table = historical_timeline_table[
        [
            "match_date",
            "match_index",
            "player_id",
            "player_name",
            "tour",
            "surface",
            "won",
            "aces",
            "double_faults",
            "first_serve_pct",
            "rolling_win_rate_3",
            "rolling_first_serve_pct_3",
            "rolling_aces_3",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_trend_visual_tables_finish",
            message="Trend visualization tables built.",
            payload={
                "form_trend_rows": int(form_trend_table.shape[0]),
                "surface_trend_rows": int(surface_trend_table.shape[0]),
                "timeline_rows": int(historical_timeline_table.shape[0]),
            },
        )

    return {
        "form_trend_table": form_trend_table,
        "surface_trend_table": surface_trend_table,
        "historical_timeline_table": historical_timeline_table,
    }
