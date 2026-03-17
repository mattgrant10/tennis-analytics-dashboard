from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_probability_visual_tables(
    live_win_probability: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_probability_visual_tables_start",
            message="Building probability visualization tables.",
            payload={"input_rows": int(live_win_probability.shape[0])},
        )

    probability_scorecards = live_win_probability.copy()
    probability_scorecards["favorite_name"] = np.where(
        probability_scorecards["player_a_win_probability"].fillna(0.5)
        >= probability_scorecards["player_b_win_probability"].fillna(0.5),
        probability_scorecards["player_a_name"],
        probability_scorecards["player_b_name"],
    )
    probability_scorecards["favorite_probability"] = probability_scorecards[
        ["player_a_win_probability", "player_b_win_probability"]
    ].max(axis=1).round(4)

    probability_scorecards = probability_scorecards[
        [
            "match_id",
            "player_a_name",
            "player_b_name",
            "favorite_name",
            "favorite_probability",
            "dominant_signal",
            "player_a_win_probability",
            "player_b_win_probability",
            "player_a_prob_ci_low",
            "player_a_prob_ci_high",
            "simulation_draws",
            "compute_backend",
            "compute_device_label",
            "fallback_used",
        ]
    ].copy()

    player_a_long = live_win_probability[
        [
            "match_id",
            "player_a_name",
            "player_a_win_probability",
            "player_a_prob_ci_low",
            "player_a_prob_ci_high",
            "compute_backend",
            "compute_device_label",
        ]
    ].copy()
    player_a_long["player_side"] = "A"
    player_a_long = player_a_long.rename(
        columns={
            "player_a_name": "player_name",
            "player_a_win_probability": "win_probability",
            "player_a_prob_ci_low": "ci_low",
            "player_a_prob_ci_high": "ci_high",
        }
    )

    player_b_long = live_win_probability[
        [
            "match_id",
            "player_b_name",
            "player_b_win_probability",
            "player_a_prob_ci_low",
            "player_a_prob_ci_high",
            "compute_backend",
            "compute_device_label",
        ]
    ].copy()
    player_b_long["player_side"] = "B"
    player_b_long = player_b_long.rename(
        columns={
            "player_b_name": "player_name",
            "player_b_win_probability": "win_probability",
        }
    )
    player_b_long["ci_low"] = (1.0 - player_b_long["player_a_prob_ci_high"]).round(4)
    player_b_long["ci_high"] = (1.0 - player_b_long["player_a_prob_ci_low"]).round(4)
    player_b_long = player_b_long.drop(
        columns=["player_a_prob_ci_low", "player_a_prob_ci_high"],
        errors="ignore",
    )

    probability_band_table = pd.concat(
        [player_a_long, player_b_long],
        ignore_index=True,
    )
    probability_band_table["is_favored"] = probability_band_table.groupby("match_id")[
        "win_probability"
    ].transform(lambda s: s == s.max())

    probability_band_table["probability_band"] = np.select(
        [
            probability_band_table["win_probability"] >= 0.70,
            probability_band_table["win_probability"] <= 0.30,
        ],
        [
            "strong_edge",
            "clear_underdog",
        ],
        default="competitive",
    )

    probability_band_table = probability_band_table[
        [
            "match_id",
            "player_side",
            "player_name",
            "win_probability",
            "ci_low",
            "ci_high",
            "is_favored",
            "probability_band",
            "compute_backend",
            "compute_device_label",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_probability_visual_tables_finish",
            message="Probability visualization tables built.",
            payload={
                "scorecard_rows": int(probability_scorecards.shape[0]),
                "band_rows": int(probability_band_table.shape[0]),
            },
        )

    return {
        "probability_scorecards": probability_scorecards,
        "probability_band_table": probability_band_table,
    }