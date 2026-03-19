from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_form_index_model(
    player_form_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_form_index_model_start",
            message="Building form index model outputs.",
            payload={"input_rows": int(player_form_summary.shape[0])},
        )

    df = player_form_summary.copy()
    if df.empty:
        return pd.DataFrame(
            columns=[
                "player_id",
                "player_name",
                "tour",
                "form_index",
                "current_streak",
                "form_index_z",
                "streak_bonus",
                "adjusted_form_rating",
                "form_state",
            ]
        )

    df["form_index"] = pd.to_numeric(df["form_index"], errors="coerce")
    df["current_streak"] = pd.to_numeric(df["current_streak"], errors="coerce")

    grouped = df.groupby("tour")["form_index"]
    tour_mean = grouped.transform("mean")
    tour_std = grouped.transform("std").replace(0, np.nan)

    df["form_index_z"] = ((df["form_index"] - tour_mean) / tour_std).fillna(0.0)
    df["streak_bonus"] = (
        pd.to_numeric(df["current_streak"], errors="coerce")
        .fillna(0)
        .clip(-3, 3)
        * 10.0
    )

    df["adjusted_form_rating"] = (
        1500 + 140 * df["form_index_z"] + df["streak_bonus"]
    ).round(2)

    df["form_state"] = np.select(
        [
            df["adjusted_form_rating"] >= 1560,
            df["adjusted_form_rating"] <= 1440,
        ],
        [
            "hot",
            "cold",
        ],
        default="steady",
    )

    df = df[
        [
            "player_id",
            "player_name",
            "tour",
            "form_index",
            "current_streak",
            "form_index_z",
            "streak_bonus",
            "adjusted_form_rating",
            "form_state",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_form_index_model_finish",
            message="Form index model outputs built.",
            payload={"output_rows": int(df.shape[0])},
        )

    return df
