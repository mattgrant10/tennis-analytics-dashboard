from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_surface_elo_summary(
    surface_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_surface_elo_summary_start",
            message="Building surface-adjusted Elo-style rating outputs.",
            payload={"input_rows": int(surface_summary.shape[0])},
        )

    df = surface_summary.copy()
    df["surface_shrinkage_weight"] = (
        pd.to_numeric(df["surface_matches"], errors="coerce").fillna(0)
        / (
            pd.to_numeric(df["surface_matches"], errors="coerce").fillna(0) + 8.0
        )
    )
    df["surface_win_rate_shrunk"] = (
        df["surface_shrinkage_weight"]
        * pd.to_numeric(df["surface_win_rate"], errors="coerce").fillna(0.5)
        + (1.0 - df["surface_shrinkage_weight"]) * 0.5
    ).round(3)

    df["surface_elo_rating"] = (
        1500 + 400 * (df["surface_win_rate_shrunk"] - 0.5)
    ).round(2)

    df["surface_elo_band"] = np.select(
        [
            df["surface_elo_rating"] >= 1580,
            df["surface_elo_rating"] <= 1420,
        ],
        [
            "strong_surface_fit",
            "weak_surface_fit",
        ],
        default="neutral_surface_fit",
    )

    df = df[
        [
            "player_id",
            "player_name",
            "tour",
            "surface",
            "surface_matches",
            "surface_wins",
            "surface_win_rate",
            "surface_win_rate_shrunk",
            "surface_shrinkage_weight",
            "surface_elo_rating",
            "surface_elo_band",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_surface_elo_summary_finish",
            message="Surface-adjusted Elo-style rating outputs built.",
            payload={"output_rows": int(df.shape[0])},
        )

    return df