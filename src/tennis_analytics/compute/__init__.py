"""Compute backend routing and hardware-aware execution."""
from tennis_analytics.compute.config import load_compute_config
from tennis_analytics.compute.router import (
    build_backend_status_frame,
    resolve_compute_backend,
)
from tennis_analytics.compute.simulation import (
    compute_sigmoid,
    simulate_probabilities,
)

__all__ = [
    "load_compute_config",
    "build_backend_status_frame",
    "resolve_compute_backend",
    "compute_sigmoid",
    "simulate_probabilities",
]