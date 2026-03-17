from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_expected_points_profile(
    service_return_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_expected_points_profile_start",
            message="Building expected serve/return points profile model outputs.",
            payload={"input_rows": int(service_return_summary.shape[0])},
        )

    df = service_return_summary.copy()

    tour_baselines = (
        df.groupby("tour", as_index=False)
        .agg(
            tour_serve_baseline=("serve_points_won_pct", "mean"),
            tour_return_baseline=("return_points_won_pct", "mean"),
        )
    )

    df = df.merge(tour_baselines, on="tour", how="left")

    df["serve_shrinkage_weight"] = (
        pd.to_numeric(df["points_served"], errors="coerce").fillna(0)
        / (
            pd.to_numeric(df["points_served"], errors="coerce").fillna(0) + 25.0
        )
    )
    df["return_shrinkage_weight"] = (
        pd.to_numeric(df["return_points_played"], errors="coerce").fillna(0)
        / (
            pd.to_numeric(df["return_points_played"], errors="coerce").fillna(0) + 25.0
        )
    )

    df["expected_serve_points_won_pct"] = (
        df["serve_shrinkage_weight"]
        * pd.to_numeric(df["serve_points_won_pct"], errors="coerce").fillna(df["tour_serve_baseline"])
        + (1.0 - df["serve_shrinkage_weight"]) * df["tour_serve_baseline"]
    ).round(3)

    df["expected_return_points_won_pct"] = (
        df["return_shrinkage_weight"]
        * pd.to_numeric(df["return_points_won_pct"], errors="coerce").fillna(df["tour_return_baseline"])
        + (1.0 - df["return_shrinkage_weight"]) * df["tour_return_baseline"]
    ).round(3)

    df["expected_net_point_edge"] = (
        df["expected_serve_points_won_pct"] + df["expected_return_points_won_pct"] - 1.0
    ).round(3)

    df["expected_points_profile"] = np.select(
        [
            df["expected_net_point_edge"] >= 0.10,
            df["expected_net_point_edge"] <= -0.10,
        ],
        [
            "strong_edge",
            "weak_edge",
        ],
        default="balanced_edge",
    )

    df = df[
        [
            "match_id",
            "player_id",
            "player_name",
            "tour",
            "expected_serve_points_won_pct",
            "expected_return_points_won_pct",
            "expected_net_point_edge",
            "serve_shrinkage_weight",
            "return_shrinkage_weight",
            "expected_points_profile",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_expected_points_profile_finish",
            message="Expected points profile model outputs built.",
            payload={"output_rows": int(df.shape[0])},
        )

    return df