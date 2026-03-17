from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_match_outcome_prediction(
    live_win_probability: pd.DataFrame,
    clutch_performance_model: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_match_outcome_prediction_start",
            message="Building match outcome prediction outputs.",
            payload={
                "win_probability_rows": int(live_win_probability.shape[0]),
                "clutch_rows": int(clutch_performance_model.shape[0]),
            },
        )

    predictions = live_win_probability.copy()

    clutch_lookup = clutch_performance_model[
        ["match_id", "player_id", "clutch_rating"]
    ].copy()

    predictions = predictions.merge(
        clutch_lookup.rename(
            columns={
                "player_id": "player_a_id",
                "clutch_rating": "player_a_clutch_rating",
            }
        ),
        on=["match_id", "player_a_id"],
        how="left",
    )
    predictions = predictions.merge(
        clutch_lookup.rename(
            columns={
                "player_id": "player_b_id",
                "clutch_rating": "player_b_clutch_rating",
            }
        ),
        on=["match_id", "player_b_id"],
        how="left",
    )

    predictions["clutch_edge"] = (
        pd.to_numeric(predictions["player_a_clutch_rating"], errors="coerce").fillna(1500)
        - pd.to_numeric(predictions["player_b_clutch_rating"], errors="coerce").fillna(1500)
    ).round(2)

    predictions["predicted_winner_id"] = np.where(
        predictions["player_a_win_probability"] >= 0.5,
        predictions["player_a_id"],
        predictions["player_b_id"],
    )
    predictions["predicted_winner_name"] = np.where(
        predictions["player_a_win_probability"] >= 0.5,
        predictions["player_a_name"],
        predictions["player_b_name"],
    )

    distance_from_even = (
        pd.to_numeric(predictions["player_a_win_probability"], errors="coerce").fillna(0.5)
        - 0.5
    ).abs()

    predictions["confidence_label"] = np.select(
        [
            distance_from_even >= 0.20,
            distance_from_even >= 0.10,
        ],
        [
            "high",
            "medium",
        ],
        default="low",
    )

    predictions["volatility_label"] = np.select(
        [
            distance_from_even <= 0.05,
            predictions["fallback_used"] == True,  # noqa: E712
        ],
        [
            "high_volatility",
            "model_backend_fallback",
        ],
        default="normal",
    )

    predictions = predictions[
        [
            "match_id",
            "player_a_id",
            "player_a_name",
            "player_b_id",
            "player_b_name",
            "predicted_winner_id",
            "predicted_winner_name",
            "player_a_win_probability",
            "player_b_win_probability",
            "confidence_label",
            "volatility_label",
            "dominant_signal",
            "clutch_edge",
            "compute_backend",
            "compute_device_label",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_match_outcome_prediction_finish",
            message="Match outcome prediction outputs built.",
            payload={"output_rows": int(predictions.shape[0])},
        )

    return predictions