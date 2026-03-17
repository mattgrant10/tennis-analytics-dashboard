from __future__ import annotations

from typing import Any

import numpy as np

from tennis_analytics.compute.config import ComputeConfig, load_compute_config
from tennis_analytics.compute.router import resolve_compute_backend
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _fallback_backend_name(config: ComputeConfig) -> str:
    return config.compute.fallback_backend or "cpu_numpy"


def compute_sigmoid(
    values: np.ndarray,
    *,
    requested_backend: str | None = None,
    diagnostics: DiagnosticsCollector | None = None,
    config: ComputeConfig | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    config = config or load_compute_config()
    backend, metadata = resolve_compute_backend(
        task_type="vector_math",
        requested_backend=requested_backend,
        diagnostics=diagnostics,
        config=config,
    )

    try:
        result = backend.sigmoid(np.asarray(values, dtype=np.float64))
        metadata = {
            **metadata,
            "fallback_used": False,
        }
        return result, metadata
    except Exception as exc:
        if config.compute.fail_on_backend_error:
            raise

        fallback_name = _fallback_backend_name(config)
        fallback_backend, fallback_metadata = resolve_compute_backend(
            task_type="vector_math",
            requested_backend=fallback_name,
            diagnostics=diagnostics,
            config=config,
        )
        result = fallback_backend.sigmoid(np.asarray(values, dtype=np.float64))
        fallback_metadata = {
            **fallback_metadata,
            "fallback_used": True,
            "primary_backend_failed": getattr(backend, "name", "unknown"),
            "failure_reason": str(exc),
        }

        if diagnostics is not None:
            diagnostics.emit_event(
                stage="compute",
                operation="compute_sigmoid_fallback",
                message="Primary vector backend failed; fallback backend used.",
                payload=fallback_metadata,
                level="warning",
            )

        return result, fallback_metadata


def simulate_probabilities(
    probabilities: np.ndarray,
    *,
    draws: int | None = None,
    seed: int | None = None,
    requested_backend: str | None = None,
    diagnostics: DiagnosticsCollector | None = None,
    config: ComputeConfig | None = None,
) -> tuple[np.ndarray, dict[str, Any]]:
    config = config or load_compute_config()
    draws = draws or config.compute.monte_carlo_draws
    seed = config.compute.random_seed if seed is None else seed

    backend, metadata = resolve_compute_backend(
        task_type="simulation",
        requested_backend=requested_backend,
        diagnostics=diagnostics,
        config=config,
    )

    try:
        result = backend.monte_carlo_probabilities(
            np.asarray(probabilities, dtype=np.float64),
            draws=draws,
            seed=seed,
        )
        metadata = {
            **metadata,
            "simulation_draws": draws,
            "simulation_seed": seed,
            "fallback_used": False,
        }
        return result, metadata
    except Exception as exc:
        if config.compute.fail_on_backend_error:
            raise

        fallback_name = _fallback_backend_name(config)
        fallback_backend, fallback_metadata = resolve_compute_backend(
            task_type="simulation",
            requested_backend=fallback_name,
            diagnostics=diagnostics,
            config=config,
        )

        result = fallback_backend.monte_carlo_probabilities(
            np.asarray(probabilities, dtype=np.float64),
            draws=draws,
            seed=seed,
        )
        fallback_metadata = {
            **fallback_metadata,
            "simulation_draws": draws,
            "simulation_seed": seed,
            "fallback_used": True,
            "primary_backend_failed": getattr(backend, "name", "unknown"),
            "failure_reason": str(exc),
        }

        if diagnostics is not None:
            diagnostics.emit_event(
                stage="compute",
                operation="simulate_probabilities_fallback",
                message="Primary simulation backend failed; fallback backend used.",
                payload=fallback_metadata,
                level="warning",
            )

        return result, fallback_metadata