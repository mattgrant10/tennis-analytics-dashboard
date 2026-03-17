from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from tennis_analytics.compute.simulation import compute_sigmoid, simulate_probabilities
from tennis_analytics.utils.diagnostics import DiagnosticsCollector

SURFACES = ("Hard", "Clay", "Grass")


def _clip_normal(
    rng: np.random.Generator,
    *,
    mean: float,
    std: float,
    low: float,
    high: float,
) -> float:
    return float(np.clip(rng.normal(mean, std), low, high))


def _tour_priors(tour: str) -> dict[str, tuple[float, float, float, float]]:
    tour = str(tour).upper()
    if tour == "ATP":
        return {
            "first_serve_pct": (0.63, 0.05, 0.48, 0.76),
            "serve_points_won_pct": (0.67, 0.05, 0.52, 0.82),
            "return_points_won_pct": (0.36, 0.05, 0.20, 0.48),
            "ace_rate": (0.09, 0.04, 0.01, 0.20),
            "double_fault_rate": (0.03, 0.015, 0.005, 0.10),
        }
    return {
        "first_serve_pct": (0.62, 0.05, 0.48, 0.76),
        "serve_points_won_pct": (0.61, 0.05, 0.48, 0.78),
        "return_points_won_pct": (0.41, 0.05, 0.25, 0.55),
        "ace_rate": (0.04, 0.03, 0.0, 0.15),
        "double_fault_rate": (0.05, 0.02, 0.005, 0.12),
    }


def generate_synthetic_player_profiles(
    *,
    num_players: int = 24,
    tours: Iterable[str] = ("ATP", "WTA"),
    seed: int = 42,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="synthetic",
            operation="generate_synthetic_player_profiles_start",
            message="Generating synthetic tennis player profiles.",
            payload={
                "num_players": num_players,
                "tours": list(tours),
                "seed": seed,
            },
        )

    rng = np.random.default_rng(seed)
    tours = tuple(str(tour).upper() for tour in tours)
    rows: list[dict[str, object]] = []

    for idx in range(num_players):
        tour = tours[idx % len(tours)]
        priors = _tour_priors(tour)

        hard_rating = float(np.clip(rng.normal(1500, 90), 1300, 1700))
        clay_rating = float(np.clip(rng.normal(1500, 90), 1300, 1700))
        grass_rating = float(np.clip(rng.normal(1500, 90), 1300, 1700))

        rows.append(
            {
                "player_id": f"synthetic_{tour.lower()}_{idx + 1:03d}",
                "player_name": f"Synthetic {tour} Player {idx + 1:03d}",
                "tour": tour,
                "ranking": int(rng.integers(1, 301)),
                "first_serve_pct": _clip_normal(
                    rng,
                    mean=priors["first_serve_pct"][0],
                    std=priors["first_serve_pct"][1],
                    low=priors["first_serve_pct"][2],
                    high=priors["first_serve_pct"][3],
                ),
                "serve_points_won_pct": _clip_normal(
                    rng,
                    mean=priors["serve_points_won_pct"][0],
                    std=priors["serve_points_won_pct"][1],
                    low=priors["serve_points_won_pct"][2],
                    high=priors["serve_points_won_pct"][3],
                ),
                "return_points_won_pct": _clip_normal(
                    rng,
                    mean=priors["return_points_won_pct"][0],
                    std=priors["return_points_won_pct"][1],
                    low=priors["return_points_won_pct"][2],
                    high=priors["return_points_won_pct"][3],
                ),
                "ace_rate": _clip_normal(
                    rng,
                    mean=priors["ace_rate"][0],
                    std=priors["ace_rate"][1],
                    low=priors["ace_rate"][2],
                    high=priors["ace_rate"][3],
                ),
                "double_fault_rate": _clip_normal(
                    rng,
                    mean=priors["double_fault_rate"][0],
                    std=priors["double_fault_rate"][1],
                    low=priors["double_fault_rate"][2],
                    high=priors["double_fault_rate"][3],
                ),
                "form_rating": float(np.clip(rng.normal(1500, 80), 1325, 1700)),
                "hard_rating": hard_rating,
                "clay_rating": clay_rating,
                "grass_rating": grass_rating,
            }
        )

    profiles = pd.DataFrame(rows).sort_values(
        ["tour", "ranking", "player_id"]
    ).reset_index(drop=True)

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="synthetic",
            operation="generate_synthetic_player_profiles_finish",
            message="Synthetic player profiles generated.",
            payload={"output_rows": int(profiles.shape[0])},
        )

    return profiles


def _surface_rating(row: pd.Series, surface: str) -> float:
    surface_key = surface.lower()
    return float(row[f"{surface_key}_rating"])


def build_synthetic_match_inputs(
    player_profiles: pd.DataFrame,
    *,
    num_matches: int = 12,
    seed: int = 42,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="synthetic",
            operation="build_synthetic_match_inputs_start",
            message="Building synthetic match inputs.",
            payload={
                "player_rows": int(player_profiles.shape[0]),
                "num_matches": num_matches,
                "seed": seed,
            },
        )

    rng = np.random.default_rng(seed + 1)
    rows: list[dict[str, object]] = []
    tours = sorted(player_profiles["tour"].dropna().astype(str).unique().tolist())

    for idx in range(num_matches):
        tour = str(rng.choice(tours))
        pool = player_profiles[player_profiles["tour"] == tour].copy()

        sampled = pool.sample(
            n=2,
            replace=False,
            random_state=int(rng.integers(0, 1_000_000)),
        ).reset_index(drop=True)

        player_a = sampled.iloc[0]
        player_b = sampled.iloc[1]
        surface = str(rng.choice(SURFACES))

        rank_signal = (float(player_b["ranking"]) - float(player_a["ranking"])) / 100.0
        serve_return_signal = (
            (float(player_a["serve_points_won_pct"]) - float(player_b["return_points_won_pct"]))
            - (float(player_b["serve_points_won_pct"]) - float(player_a["return_points_won_pct"]))
        )
        form_signal = (float(player_a["form_rating"]) - float(player_b["form_rating"])) / 400.0
        surface_signal = (
            _surface_rating(player_a, surface) - _surface_rating(player_b, surface)
        ) / 400.0
        ace_diff_signal = float(player_a["ace_rate"]) - float(player_b["ace_rate"])
        double_fault_signal = float(player_b["double_fault_rate"]) - float(player_a["double_fault_rate"])
        momentum_signal = float(np.clip(rng.normal(0.0, 0.12), -0.35, 0.35))
        score_signal = float(np.clip(rng.normal(0.0, 0.18), -0.60, 0.60))

        model_score = (
            0.30 * rank_signal
            + 1.15 * serve_return_signal
            + 0.35 * form_signal
            + 0.30 * surface_signal
            + 0.25 * ace_diff_signal
            + 0.20 * double_fault_signal
            + 0.65 * momentum_signal
            + 0.40 * score_signal
        )

        rows.append(
            {
                "synthetic_match_id": f"synthetic_match_{idx + 1:03d}",
                "tour": tour,
                "surface": surface,
                "player_a_id": player_a["player_id"],
                "player_a_name": player_a["player_name"],
                "player_a_ranking": int(player_a["ranking"]),
                "player_b_id": player_b["player_id"],
                "player_b_name": player_b["player_name"],
                "player_b_ranking": int(player_b["ranking"]),
                "rank_signal": round(rank_signal, 4),
                "serve_return_signal": round(float(serve_return_signal), 4),
                "form_signal": round(float(form_signal), 4),
                "surface_signal": round(float(surface_signal), 4),
                "ace_diff_signal": round(float(ace_diff_signal), 4),
                "double_fault_signal": round(float(double_fault_signal), 4),
                "momentum_signal": round(float(momentum_signal), 4),
                "score_signal": round(float(score_signal), 4),
                "model_score": round(float(model_score), 4),
            }
        )

    match_inputs = pd.DataFrame(rows)

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="synthetic",
            operation="build_synthetic_match_inputs_finish",
            message="Synthetic match inputs built.",
            payload={"output_rows": int(match_inputs.shape[0])},
        )

    return match_inputs


def run_synthetic_monte_carlo(
    match_inputs: pd.DataFrame,
    *,
    draws: int = 5000,
    seed: int = 42,
    requested_backend: str | None = None,
    diagnostics: DiagnosticsCollector | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="synthetic",
            operation="run_synthetic_monte_carlo_start",
            message="Running synthetic Monte Carlo match simulation.",
            payload={
                "input_rows": int(match_inputs.shape[0]),
                "draws": draws,
                "seed": seed,
                "requested_backend": requested_backend,
            },
        )

    probabilities, vector_meta = compute_sigmoid(
        match_inputs["model_score"].to_numpy(dtype=float),
        requested_backend=requested_backend,
        diagnostics=diagnostics,
    )
    simulated, simulation_meta = simulate_probabilities(
        probabilities,
        draws=draws,
        seed=seed,
        requested_backend=requested_backend,
        diagnostics=diagnostics,
    )

    out = match_inputs.copy()
    out["player_a_win_probability"] = np.round(probabilities, 4)
    out["player_b_win_probability"] = np.round(1.0 - probabilities, 4)
    out["simulated_player_a_win_probability"] = np.round(simulated, 4)
    out["simulated_player_b_win_probability"] = np.round(1.0 - simulated, 4)

    used_draws = int(simulation_meta["simulation_draws"])
    std_error = np.sqrt(probabilities * (1.0 - probabilities) / used_draws)
    ci_half = 1.96 * std_error

    out["player_a_prob_ci_low"] = np.round(
        np.clip(probabilities - ci_half, 0.0, 1.0),
        4,
    )
    out["player_a_prob_ci_high"] = np.round(
        np.clip(probabilities + ci_half, 0.0, 1.0),
        4,
    )

    out["predicted_winner_name"] = np.where(
        out["player_a_win_probability"] >= out["player_b_win_probability"],
        out["player_a_name"],
        out["player_b_name"],
    )

    out["probability_band"] = np.select(
        [
            out["player_a_win_probability"] >= 0.70,
            out["player_a_win_probability"] <= 0.30,
        ],
        [
            "clear_edge_player_a",
            "clear_edge_player_b",
        ],
        default="competitive_range",
    )

    out["compute_backend"] = simulation_meta["selected_backend"]
    out["compute_device_label"] = simulation_meta["device_label"]
    out["fallback_used"] = simulation_meta["fallback_used"]
    out["simulation_draws"] = used_draws

    metadata = {
        "vector_backend": vector_meta["selected_backend"],
        "simulation_backend": simulation_meta["selected_backend"],
        "device_label": simulation_meta["device_label"],
        "fallback_used": simulation_meta["fallback_used"],
        "draws": used_draws,
    }

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="synthetic",
            operation="run_synthetic_monte_carlo_finish",
            message="Synthetic Monte Carlo match simulation completed.",
            payload=metadata,
        )

    return out, metadata


def build_synthetic_simulation_bundle(
    *,
    num_players: int = 24,
    num_matches: int = 12,
    seed: int = 42,
    draws: int = 5000,
    requested_backend: str | None = None,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    players = generate_synthetic_player_profiles(
        num_players=num_players,
        seed=seed,
        diagnostics=diagnostics,
    )
    matches = build_synthetic_match_inputs(
        player_profiles=players,
        num_matches=num_matches,
        seed=seed,
        diagnostics=diagnostics,
    )
    results, metadata = run_synthetic_monte_carlo(
        match_inputs=matches,
        draws=draws,
        seed=seed,
        requested_backend=requested_backend,
        diagnostics=diagnostics,
    )

    backend_summary = pd.DataFrame(
        [
            {
                "requested_backend": requested_backend or "auto",
                "selected_backend": metadata["simulation_backend"],
                "device_label": metadata["device_label"],
                "fallback_used": metadata["fallback_used"],
                "num_players": num_players,
                "num_matches": num_matches,
                "simulation_draws": metadata["draws"],
            }
        ]
    )

    summary_statistics = (
        results.groupby(["tour", "surface"], as_index=False)
        .agg(
            match_count=("synthetic_match_id", "count"),
            avg_player_a_win_probability=("player_a_win_probability", "mean"),
            avg_ci_width=(
                "player_a_prob_ci_high",
                lambda s: float(s.mean()),
            ),
        )
    )

    ci_low_mean = (
        results.groupby(["tour", "surface"], as_index=False)["player_a_prob_ci_low"]
        .mean()
        .rename(columns={"player_a_prob_ci_low": "avg_ci_low"})
    )
    summary_statistics = summary_statistics.merge(
        ci_low_mean,
        on=["tour", "surface"],
        how="left",
    )
    summary_statistics["avg_ci_width"] = (
        summary_statistics["avg_ci_width"] - summary_statistics["avg_ci_low"]
    ).round(4)

    competitive_share = (
        results.assign(
            competitive_flag=(
                results["probability_band"] == "competitive_range"
            ).astype(int)
        )
        .groupby(["tour", "surface"], as_index=False)["competitive_flag"]
        .mean()
        .rename(columns={"competitive_flag": "competitive_match_share"})
    )
    summary_statistics = summary_statistics.merge(
        competitive_share,
        on=["tour", "surface"],
        how="left",
    )
    summary_statistics["avg_player_a_win_probability"] = summary_statistics[
        "avg_player_a_win_probability"
    ].round(4)
    summary_statistics["competitive_match_share"] = summary_statistics[
        "competitive_match_share"
    ].round(4)

    return {
        "synthetic_player_profiles": players,
        "synthetic_match_inputs": matches,
        "synthetic_match_results": results,
        "synthetic_backend_summary": backend_summary,
        "synthetic_summary_statistics": summary_statistics,
    }