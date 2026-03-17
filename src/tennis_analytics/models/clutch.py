from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_clutch_performance_model(
    pressure_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_clutch_performance_model_start",
            message="Building clutch-performance model outputs.",
            payload={"input_rows": int(pressure_summary.shape[0])},
        )

    if pressure_summary.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "player_id",
                "player_name",
                "tour",
                "serve_clutch_pct",
                "return_clutch_pct",
                "overall_clutch_index",
                "clutch_rating",
                "clutch_balance",
                "clutch_state",
            ]
        )

    df = pressure_summary.copy()

    grouped = df.groupby("tour")["overall_clutch_index"]
    tour_mean = grouped.transform("mean").fillna(0.5)

    df["clutch_rating"] = (
        1500 + 220 * (df["overall_clutch_index"].fillna(tour_mean) - tour_mean)
    ).round(2)

    df["clutch_balance"] = (
        pd.to_numeric(df["serve_clutch_pct"], errors="coerce").fillna(0)
        - pd.to_numeric(df["return_clutch_pct"], errors="coerce").fillna(0)
    ).round(3)

    df["clutch_state"] = np.select(
        [
            df["overall_clutch_index"] >= 0.67,
            df["overall_clutch_index"] <= 0.40,
        ],
        [
            "clutch_positive",
            "clutch_negative",
        ],
        default="clutch_neutral",
    )

    df = df[
        [
            "match_id",
            "player_id",
            "player_name",
            "tour",
            "serve_clutch_pct",
            "return_clutch_pct",
            "overall_clutch_index",
            "clutch_rating",
            "clutch_balance",
            "clutch_state",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_clutch_performance_model_finish",
            message="Clutch-performance model outputs built.",
            payload={"output_rows": int(df.shape[0])},
        )

    return df