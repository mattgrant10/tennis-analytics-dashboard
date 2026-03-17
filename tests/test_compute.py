from __future__ import annotations

import numpy as np

from tennis_analytics.compute.router import (
    build_backend_status_frame,
    resolve_compute_backend,
)
from tennis_analytics.compute.simulation import (
    compute_sigmoid,
    simulate_probabilities,
)


def test_backend_status_frame_includes_cpu_backend() -> None:
    frame = build_backend_status_frame()
    assert "backend_name" in frame.columns
    assert "cpu_numpy" in frame["backend_name"].tolist()


def test_resolve_compute_backend_can_force_cpu_backend() -> None:
    backend, metadata = resolve_compute_backend(
        task_type="simulation",
        requested_backend="cpu_numpy",
        diagnostics=None,
    )
    assert backend.name == "cpu_numpy"
    assert metadata["selected_backend"] == "cpu_numpy"


def test_compute_sigmoid_returns_bounded_values() -> None:
    values = np.array([-2.0, 0.0, 2.0], dtype=float)
    result, metadata = compute_sigmoid(
        values,
        requested_backend="cpu_numpy",
        diagnostics=None,
    )
    assert result.shape == values.shape
    assert np.all(result >= 0.0)
    assert np.all(result <= 1.0)
    assert metadata["selected_backend"] == "cpu_numpy"


def test_simulate_probabilities_returns_expected_shape() -> None:
    probabilities = np.array([0.2, 0.5, 0.8], dtype=float)
    simulated, metadata = simulate_probabilities(
        probabilities,
        draws=500,
        seed=123,
        requested_backend="cpu_numpy",
        diagnostics=None,
    )
    assert simulated.shape == probabilities.shape
    assert np.all(simulated >= 0.0)
    assert np.all(simulated <= 1.0)
    assert metadata["selected_backend"] == "cpu_numpy"


def test_simulation_requested_on_optional_apple_backend_falls_back_cleanly_if_needed() -> None:
    probabilities = np.array([0.35, 0.65], dtype=float)
    simulated, metadata = simulate_probabilities(
        probabilities,
        draws=250,
        seed=123,
        requested_backend="apple_metal_mlx",
        diagnostics=None,
    )
    assert simulated.shape == probabilities.shape
    assert metadata["selected_backend"] in {"apple_metal_mlx", "cpu_numpy"}