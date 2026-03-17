from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.compute.simulation import compute_sigmoid, simulate_probabilities
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _dominant_signal_label(row: pd.Series) -> str:
    candidates = {
        "rank_signal": abs(row.get("rank_signal", 0.0)),
        "score_signal": abs(row.get("score_signal", 0.0)),
        "momentum_signal": abs(row.get("momentum_signal", 0.0)),
        "form_signal": abs(row.get("form_signal", 0.0)),
        "surface_signal": abs(row.get("surface_signal", 0.0)),
        "h2h_signal": abs(row.get("h2h_signal", 0.0)),
    }
    return max(candidates, key=candidates.get)


def build_live_win_probability(
    live_context_summary: pd.DataFrame,
    momentum_summary: pd.DataFrame,
    historical_comparison_summary: pd.DataFrame,
    player_entities: pd.DataFrame,
    form_index_model: pd.DataFrame,
    surface_elo_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
    requested_backend: str | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_live_win_probability_start",
            message="Building live win-probability model outputs.",
            payload={
                "live_rows": int(live_context_summary.shape[0]),
                "momentum_rows": int(momentum_summary.shape[0]),
                "historical_comparison_rows": int(historical_comparison_summary.shape[0]),
            },
        )

    winp = live_context_summary.copy()

    player_rank = player_entities[["player_id", "ranking"]].copy()
    winp = winp.merge(
        player_rank.rename(columns={"player_id": "player_a_id", "ranking": "player_a_ranking"}),
        on="player_a_id",
        how="left",
    )
    winp = winp.merge(
        player_rank.rename(columns={"player_id": "player_b_id", "ranking": "player_b_ranking"}),
        on="player_b_id",
        how="left",
    )

    winp = winp.merge(
        momentum_summary[["match_id", "player_a_last_5_share", "current_streak_length"]],
        on="match_id",
        how="left",
    )

    form_lookup = form_index_model[
        ["player_id", "adjusted_form_rating", "form_state"]
    ].copy()
    winp = winp.merge(
        form_lookup.rename(
            columns={
                "player_id": "player_a_id",
                "adjusted_form_rating": "player_a_form_rating",
                "form_state": "player_a_form_state",
            }
        ),
        on="player_a_id",
        how="left",
    )
    winp = winp.merge(
        form_lookup.rename(
            columns={
                "player_id": "player_b_id",
                "adjusted_form_rating": "player_b_form_rating",
                "form_state": "player_b_form_state",
            }
        ),
        on="player_b_id",
        how="left",
    )

    surface_lookup = surface_elo_summary[
        ["player_id", "surface", "surface_elo_rating"]
    ].copy()
    winp = winp.merge(
        surface_lookup.rename(
            columns={
                "player_id": "player_a_id",
                "surface": "surface_key",
                "surface_elo_rating": "player_a_surface_elo",
            }
        ),
        left_on=["player_a_id", "surface"],
        right_on=["player_a_id", "surface_key"],
        how="left",
    )
    winp = winp.drop(columns=["surface_key"], errors="ignore")

    winp = winp.merge(
        surface_lookup.rename(
            columns={
                "player_id": "player_b_id",
                "surface": "surface_key",
                "surface_elo_rating": "player_b_surface_elo",
            }
        ),
        left_on=["player_b_id", "surface"],
        right_on=["player_b_id", "surface_key"],
        how="left",
    )
    winp = winp.drop(columns=["surface_key"], errors="ignore")

    winp = winp.merge(
        historical_comparison_summary[
            [
                "match_id",
                "h2h_edge_a_minus_b",
            ]
        ],
        on="match_id",
        how="left",
    )

    winp["rank_signal"] = (
        pd.to_numeric(winp["player_b_ranking"], errors="coerce").fillna(999)
        - pd.to_numeric(winp["player_a_ranking"], errors="coerce").fillna(999)
    ) / 100.0

    winp["score_signal"] = (
        1.25 * pd.to_numeric(winp["set_delta"], errors="coerce").fillna(0)
        + 0.35 * pd.to_numeric(winp["game_delta"], errors="coerce").fillna(0)
    )

    winp["momentum_signal"] = (
        pd.to_numeric(winp["player_a_last_5_share"], errors="coerce").fillna(0.5) - 0.5
    )

    winp["form_signal"] = (
        pd.to_numeric(winp["player_a_form_rating"], errors="coerce").fillna(1500)
        - pd.to_numeric(winp["player_b_form_rating"], errors="coerce").fillna(1500)
    ) / 400.0

    winp["surface_signal"] = (
        pd.to_numeric(winp["player_a_surface_elo"], errors="coerce").fillna(1500)
        - pd.to_numeric(winp["player_b_surface_elo"], errors="coerce").fillna(1500)
    ) / 400.0

    winp["h2h_signal"] = pd.to_numeric(
        winp["h2h_edge_a_minus_b"], errors="coerce"
    ).fillna(0.0)

    winp["model_score"] = (
        0.40 * winp["rank_signal"]
        + 0.45 * winp["score_signal"]
        + 1.10 * winp["momentum_signal"]
        + 0.35 * winp["form_signal"]
        + 0.25 * winp["surface_signal"]
        + 0.20 * winp["h2h_signal"]
    )

    probabilities, vector_meta = compute_sigmoid(
        winp["model_score"].to_numpy(dtype=float),
        requested_backend=requested_backend,
        diagnostics=diagnostics,
    )

    winp["player_a_win_probability"] = np.round(probabilities, 4)
    winp["player_b_win_probability"] = np.round(1.0 - probabilities, 4)

    simulated, simulation_meta = simulate_probabilities(
        probabilities,
        requested_backend=requested_backend,
        diagnostics=diagnostics,
    )

    draws = int(simulation_meta["simulation_draws"])
    std_error = np.sqrt(probabilities * (1.0 - probabilities) / draws)
    ci_half_width = 1.96 * std_error

    winp["simulated_player_a_win_probability"] = np.round(simulated, 4)
    winp["simulated_player_b_win_probability"] = np.round(1.0 - simulated, 4)
    winp["player_a_prob_ci_low"] = np.round(
        np.clip(probabilities - ci_half_width, 0.0, 1.0), 4
    )
    winp["player_a_prob_ci_high"] = np.round(
        np.clip(probabilities + ci_half_width, 0.0, 1.0), 4
    )

    winp["compute_backend"] = simulation_meta["selected_backend"]
    winp["compute_device_label"] = simulation_meta["device_label"]
    winp["simulation_draws"] = draws
    winp["fallback_used"] = simulation_meta["fallback_used"]
    winp["dominant_signal"] = winp.apply(_dominant_signal_label, axis=1)

    winp = winp[
        [
            "match_id",
            "player_a_id",
            "player_a_name",
            "player_b_id",
            "player_b_name",
            "rank_signal",
            "score_signal",
            "momentum_signal",
            "form_signal",
            "surface_signal",
            "h2h_signal",
            "model_score",
            "dominant_signal",
            "player_a_win_probability",
            "player_b_win_probability",
            "simulated_player_a_win_probability",
            "simulated_player_b_win_probability",
            "player_a_prob_ci_low",
            "player_a_prob_ci_high",
            "simulation_draws",
            "compute_backend",
            "compute_device_label",
            "fallback_used",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_live_win_probability_finish",
            message="Live win-probability model outputs built.",
            payload={
                "output_rows": int(winp.shape[0]),
                "vector_backend": vector_meta["selected_backend"],
                "simulation_backend": simulation_meta["selected_backend"],
            },
        )

    return winp