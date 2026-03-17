from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _safe_ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    numerator = pd.to_numeric(numerator, errors="coerce")
    denominator = pd.to_numeric(denominator, errors="coerce")
    return np.where(denominator > 0, numerator / denominator, np.nan)


def _return_pressure_wins(server_won_point: pd.Series) -> int:
    valid = pd.to_numeric(server_won_point, errors="coerce").dropna()
    if valid.empty:
        return 0
    return int(len(valid) - valid.sum())


def build_pressure_summary(
    derived_metric_inputs: pd.DataFrame,
    player_entities: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_pressure_summary_start",
            message="Building pressure-point and clutch summaries.",
            payload={"point_rows": int(derived_metric_inputs.shape[0])},
        )

    pressure_points = derived_metric_inputs[
        derived_metric_inputs["break_point_server"].fillna(0) == 1
    ].copy()

    if pressure_points.empty:
        empty = pd.DataFrame(
            columns=[
                "match_id",
                "player_id",
                "player_name",
                "tour",
                "pressure_points_on_serve",
                "pressure_points_won_on_serve",
                "pressure_points_on_return",
                "pressure_points_won_on_return",
                "serve_clutch_pct",
                "return_clutch_pct",
                "overall_clutch_index",
                "pressure_profile",
            ]
        )
        return empty

    serve_pressure = (
        pressure_points.groupby(["match_id", "server"], as_index=False)
        .agg(
            pressure_points_on_serve=("point_id", "count"),
            pressure_points_won_on_serve=("server_won_point", "sum"),
        )
        .rename(columns={"server": "player_id"})
    )

    return_pressure = (
        pressure_points.groupby(["match_id", "returner"], as_index=False)
        .agg(
            pressure_points_on_return=("point_id", "count"),
            pressure_points_won_on_return=("server_won_point", _return_pressure_wins),
        )
        .rename(columns={"returner": "player_id"})
    )

    pressure = serve_pressure.merge(
        return_pressure,
        on=["match_id", "player_id"],
        how="outer",
    ).fillna(0)

    pressure["serve_clutch_pct"] = _safe_ratio(
        pressure["pressure_points_won_on_serve"],
        pressure["pressure_points_on_serve"],
    ).round(3)

    pressure["return_clutch_pct"] = _safe_ratio(
        pressure["pressure_points_won_on_return"],
        pressure["pressure_points_on_return"],
    ).round(3)

    pressure["overall_clutch_index"] = (
        pd.DataFrame(
            {
                "serve": pressure["serve_clutch_pct"],
                "return": pressure["return_clutch_pct"],
            }
        )
        .mean(axis=1, skipna=True)
        .round(3)
    )

    pressure["pressure_profile"] = np.select(
        [
            pressure["overall_clutch_index"] >= 0.67,
            pressure["overall_clutch_index"] >= 0.50,
        ],
        [
            "strong",
            "neutral",
        ],
        default="under_pressure",
    )

    pressure = pressure.merge(
        player_entities[["player_id", "player_name", "tour"]],
        on="player_id",
        how="left",
    )

    pressure = pressure[
        [
            "match_id",
            "player_id",
            "player_name",
            "tour",
            "pressure_points_on_serve",
            "pressure_points_won_on_serve",
            "pressure_points_on_return",
            "pressure_points_won_on_return",
            "serve_clutch_pct",
            "return_clutch_pct",
            "overall_clutch_index",
            "pressure_profile",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_pressure_summary_finish",
            message="Pressure summaries built.",
            payload={"output_rows": int(pressure.shape[0])},
        )

    return pressure