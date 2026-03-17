from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _zscore_within_group(df: pd.DataFrame, value_col: str, group_col: str) -> pd.Series:
    grouped = df.groupby(group_col)[value_col]
    mean = grouped.transform("mean")
    std = grouped.transform("std").replace(0, np.nan)
    return ((df[value_col] - mean) / std).fillna(0.0)


def build_serve_return_ratings(
    service_return_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_serve_return_ratings_start",
            message="Building serve/return rating model outputs.",
            payload={"input_rows": int(service_return_summary.shape[0])},
        )

    ratings = service_return_summary.copy()

    ratings["serve_signal"] = (
        0.65 * pd.to_numeric(ratings["serve_points_won_pct"], errors="coerce").fillna(0)
        + 0.15 * pd.to_numeric(ratings["first_serve_pct"], errors="coerce").fillna(0)
        + 0.15 * pd.to_numeric(ratings["ace_rate"], errors="coerce").fillna(0)
        - 0.10 * pd.to_numeric(ratings["double_fault_rate"], errors="coerce").fillna(0)
        + 0.15 * pd.to_numeric(ratings["break_point_save_pct"], errors="coerce").fillna(0)
    )

    ratings["return_signal"] = (
        0.80 * pd.to_numeric(ratings["return_points_won_pct"], errors="coerce").fillna(0)
        + 0.20 * pd.to_numeric(ratings["break_point_conversion_pct"], errors="coerce").fillna(0)
    )

    ratings["serve_signal_z"] = _zscore_within_group(ratings, "serve_signal", "tour")
    ratings["return_signal_z"] = _zscore_within_group(ratings, "return_signal", "tour")

    ratings["serve_rating"] = (1500 + 120 * ratings["serve_signal_z"]).round(2)
    ratings["return_rating"] = (1500 + 120 * ratings["return_signal_z"]).round(2)
    ratings["combined_rating"] = (
        0.55 * ratings["serve_rating"] + 0.45 * ratings["return_rating"]
    ).round(2)

    ratings["rating_balance"] = (
        ratings["serve_rating"] - ratings["return_rating"]
    ).round(2)

    ratings["rating_profile"] = np.select(
        [
            ratings["rating_balance"] >= 50,
            ratings["rating_balance"] <= -50,
        ],
        [
            "serve_tilt",
            "return_tilt",
        ],
        default="balanced",
    )

    ratings = ratings[
        [
            "match_id",
            "player_id",
            "player_name",
            "tour",
            "serve_signal",
            "return_signal",
            "serve_rating",
            "return_rating",
            "combined_rating",
            "rating_balance",
            "rating_profile",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_serve_return_ratings_finish",
            message="Serve/return ratings built.",
            payload={"output_rows": int(ratings.shape[0])},
        )

    return ratings