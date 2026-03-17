from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_style_classification(
    service_return_summary: pd.DataFrame,
    serve_return_ratings: pd.DataFrame,
    expected_points_profile: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_style_classification_start",
            message="Building player style classification outputs.",
            payload={
                "service_rows": int(service_return_summary.shape[0]),
                "ratings_rows": int(serve_return_ratings.shape[0]),
                "expected_rows": int(expected_points_profile.shape[0]),
            },
        )

    df = service_return_summary.merge(
        serve_return_ratings[
            [
                "match_id",
                "player_id",
                "serve_rating",
                "return_rating",
                "rating_balance",
            ]
        ],
        on=["match_id", "player_id"],
        how="left",
    ).merge(
        expected_points_profile[
            [
                "match_id",
                "player_id",
                "expected_net_point_edge",
            ]
        ],
        on=["match_id", "player_id"],
        how="left",
    )

    sufficient_data = (
        pd.to_numeric(df["points_served"], errors="coerce").fillna(0) >= 5
    ) & (
        pd.to_numeric(df["return_points_played"], errors="coerce").fillna(0) >= 5
    )

    df["style_classification"] = np.select(
        [
            ~sufficient_data,
            (df["ace_rate"].fillna(0) >= 0.10) & (df["rating_balance"].fillna(0) >= 50),
            (df["return_points_won_pct"].fillna(0) >= 0.45) & (df["rating_balance"].fillna(0) <= -40),
            (df["expected_net_point_edge"].fillna(0) >= 0.08),
        ],
        [
            "unavailable",
            "serve_dominant",
            "return_pressure",
            "aggressive_all_court",
        ],
        default="balanced_baseliner",
    )

    df["style_confidence"] = np.select(
        [
            ~sufficient_data,
            df["style_classification"].isin(["serve_dominant", "return_pressure"]),
        ],
        [
            "unavailable",
            "medium",
        ],
        default="low",
    )

    df["availability_state"] = np.where(
        sufficient_data,
        "available",
        "insufficient_match_evidence",
    )

    df = df[
        [
            "match_id",
            "player_id",
            "player_name",
            "tour",
            "style_classification",
            "style_confidence",
            "availability_state",
            "rating_balance",
            "expected_net_point_edge",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_style_classification_finish",
            message="Player style classification outputs built.",
            payload={"output_rows": int(df.shape[0])},
        )

    return df