from __future__ import annotations

import json
from pathlib import Path

from tennis_analytics.compute.synthetic import build_synthetic_simulation_bundle


def _load_fixture(name: str) -> dict:
    path = Path(__file__).parent / "fixtures" / name
    return json.loads(path.read_text(encoding="utf-8"))


def test_synthetic_simulation_respects_expected_bounds(diagnostics) -> None:
    bounds = _load_fixture("synthetic_expected_bounds.json")

    bundle = build_synthetic_simulation_bundle(
        num_players=24,
        num_matches=12,
        seed=42,
        draws=5000,
        requested_backend="cpu_numpy",
        diagnostics=diagnostics,
    )

    results = bundle["synthetic_match_results"]
    summary = bundle["synthetic_summary_statistics"]
    backend_summary = bundle["synthetic_backend_summary"]

    assert results["player_a_win_probability"].between(
        bounds["player_a_win_probability_min"],
        bounds["player_a_win_probability_max"],
    ).all()

    ci_width = results["player_a_prob_ci_high"] - results["player_a_prob_ci_low"]
    assert (ci_width <= bounds["ci_width_max"]).all()

    assert set(results["probability_band"].unique()).issubset(
        set(bounds["allowed_probability_bands"])
    )
    assert backend_summary["selected_backend"].iloc[0] in bounds["allowed_backends"]
    assert summary["competitive_match_share"].between(
        bounds["competitive_match_share_min"],
        bounds["competitive_match_share_max"],
    ).all()


def test_synthetic_optional_apple_request_falls_back_cleanly_if_needed(diagnostics) -> None:
    bounds = _load_fixture("synthetic_expected_bounds.json")

    bundle = build_synthetic_simulation_bundle(
        num_players=16,
        num_matches=8,
        seed=7,
        draws=1000,
        requested_backend="apple_metal_mlx",
        diagnostics=diagnostics,
    )

    results = bundle["synthetic_match_results"]
    backend_summary = bundle["synthetic_backend_summary"]

    assert results["player_a_win_probability"].between(
        bounds["player_a_win_probability_min"],
        bounds["player_a_win_probability_max"],
    ).all()
    assert backend_summary["selected_backend"].iloc[0] in bounds["allowed_backends"]