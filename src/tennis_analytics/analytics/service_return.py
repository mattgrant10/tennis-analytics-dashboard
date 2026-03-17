from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _safe_ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    numerator = pd.to_numeric(numerator, errors="coerce")
    denominator = pd.to_numeric(denominator, errors="coerce")
    return np.where(denominator > 0, numerator / denominator, np.nan)


def _return_points_won(series: pd.Series) -> int:
    valid = pd.to_numeric(series, errors="coerce").dropna()
    if valid.empty:
        return 0
    return int(len(valid) - valid.sum())


def build_service_return_summary(
    derived_metric_inputs: pd.DataFrame,
    player_entities: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_service_return_summary_start",
            message="Building service and return performance summaries.",
            payload={"point_rows": int(derived_metric_inputs.shape[0])},
        )

    points = derived_metric_inputs.copy()

    points["break_point_converted_for_returner"] = (
        (points["break_point_server"].fillna(0) == 1)
        & (points["break_point_saved_by_server"].fillna(0) == 0)
    ).astype(int)

    serving = (
        points.groupby(["match_id", "server"], as_index=False)
        .agg(
            points_served=("point_id", "count"),
            serve_points_won=("server_won_point", "sum"),
            first_serves_in=("first_serve_in", "sum"),
            aces=("is_ace", "sum"),
            double_faults=("is_double_fault", "sum"),
            break_points_faced=("break_point_server", "sum"),
            break_points_saved=("break_point_saved_by_server", "sum"),
        )
        .rename(columns={"server": "player_id"})
    )

    returning = (
        points.groupby(["match_id", "returner"], as_index=False)
        .agg(
            return_points_played=("point_id", "count"),
            return_points_won=("server_won_point", _return_points_won),
            break_points_earned=("break_point_server", "sum"),
            break_points_converted=("break_point_converted_for_returner", "sum"),
        )
        .rename(columns={"returner": "player_id"})
    )

    summary = serving.merge(
        returning,
        on=["match_id", "player_id"],
        how="outer",
    ).fillna(0)

    numeric_columns = [
        "points_served",
        "serve_points_won",
        "first_serves_in",
        "aces",
        "double_faults",
        "break_points_faced",
        "break_points_saved",
        "return_points_played",
        "return_points_won",
        "break_points_earned",
        "break_points_converted",
    ]
    for column in numeric_columns:
        summary[column] = pd.to_numeric(summary[column], errors="coerce").fillna(0)

    summary["first_serve_pct"] = _safe_ratio(
        summary["first_serves_in"],
        summary["points_served"],
    ).round(3)
    summary["serve_points_won_pct"] = _safe_ratio(
        summary["serve_points_won"],
        summary["points_served"],
    ).round(3)
    summary["return_points_won_pct"] = _safe_ratio(
        summary["return_points_won"],
        summary["return_points_played"],
    ).round(3)
    summary["ace_rate"] = _safe_ratio(
        summary["aces"],
        summary["points_served"],
    ).round(3)
    summary["double_fault_rate"] = _safe_ratio(
        summary["double_faults"],
        summary["points_served"],
    ).round(3)
    summary["break_point_save_pct"] = _safe_ratio(
        summary["break_points_saved"],
        summary["break_points_faced"],
    ).round(3)
    summary["break_point_conversion_pct"] = _safe_ratio(
        summary["break_points_converted"],
        summary["break_points_earned"],
    ).round(3)

    summary = summary.merge(
        player_entities[["player_id", "player_name", "tour"]],
        on="player_id",
        how="left",
    )

    summary = summary[
        [
            "match_id",
            "player_id",
            "player_name",
            "tour",
            "points_served",
            "serve_points_won",
            "first_serves_in",
            "aces",
            "double_faults",
            "break_points_faced",
            "break_points_saved",
            "return_points_played",
            "return_points_won",
            "break_points_earned",
            "break_points_converted",
            "first_serve_pct",
            "serve_points_won_pct",
            "return_points_won_pct",
            "ace_rate",
            "double_fault_rate",
            "break_point_save_pct",
            "break_point_conversion_pct",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_service_return_summary_finish",
            message="Service and return summaries built.",
            payload={"output_rows": int(summary.shape[0])},
        )

    return summary