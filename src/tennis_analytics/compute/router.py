from __future__ import annotations

from typing import Any

import pandas as pd

from tennis_analytics.compute.apple_metal_mlx import AppleMetalMLXBackend
from tennis_analytics.compute.config import ComputeConfig, load_compute_config
from tennis_analytics.compute.cpu_numpy import CpuNumpyBackend
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _backend_registry() -> dict[str, object]:
    return {
        "cpu_numpy": CpuNumpyBackend(),
        "apple_metal_mlx": AppleMetalMLXBackend(),
    }


def build_backend_status_frame(
    config: ComputeConfig | None = None,
) -> pd.DataFrame:
    config = config or load_compute_config()
    registry = _backend_registry()

    rows: list[dict[str, Any]] = []
    for name, backend in registry.items():
        settings = config.compute.backends.get(name)
        enabled = settings.enabled if settings is not None else True
        available, reason = backend.is_available()
        rows.append(
            {
                "backend_name": name,
                "configured_enabled": enabled,
                "available": available,
                "device_label": getattr(backend, "device_label", ""),
                "availability_reason": reason,
                "preferred_backend": config.compute.preferred_backend,
                "fallback_backend": config.compute.fallback_backend,
            }
        )

    return pd.DataFrame(rows)


def resolve_compute_backend(
    *,
    task_type: str,
    requested_backend: str | None = None,
    diagnostics: DiagnosticsCollector | None = None,
    config: ComputeConfig | None = None,
):
    config = config or load_compute_config()
    registry = _backend_registry()

    task_preference = config.compute.backend_preference_by_task.get(
        task_type,
        config.compute.preferred_backend,
    )
    primary = requested_backend or task_preference or config.compute.preferred_backend

    candidates: list[str] = []

    if primary == "auto":
        if config.compute.enable_gpu and config.compute.allow_optional_metal_backend:
            candidates.append("apple_metal_mlx")
        candidates.append(config.compute.fallback_backend)
        if "cpu_numpy" not in candidates:
            candidates.append("cpu_numpy")
    else:
        candidates.append(primary)
        if config.compute.fallback_backend not in candidates:
            candidates.append(config.compute.fallback_backend)
        if "cpu_numpy" not in candidates:
            candidates.append("cpu_numpy")

    availability_log: list[dict[str, Any]] = []

    for candidate in candidates:
        backend = registry.get(candidate)
        if backend is None:
            availability_log.append(
                {
                    "backend_name": candidate,
                    "configured_enabled": None,
                    "available": False,
                    "availability_reason": "Backend not implemented.",
                }
            )
            continue

        settings = config.compute.backends.get(candidate)
        enabled = settings.enabled if settings is not None else True
        if not enabled:
            availability_log.append(
                {
                    "backend_name": candidate,
                    "configured_enabled": enabled,
                    "available": False,
                    "availability_reason": "Backend disabled in compute config.",
                }
            )
            continue

        available, reason = backend.is_available()
        availability_log.append(
            {
                "backend_name": candidate,
                "configured_enabled": enabled,
                "available": available,
                "availability_reason": reason,
            }
        )

        if available:
            metadata = {
                "task_type": task_type,
                "requested_backend": requested_backend,
                "selected_backend": candidate,
                "device_label": getattr(backend, "device_label", ""),
                "availability_log": availability_log,
            }

            if diagnostics is not None and config.compute.diagnostics_verbose:
                diagnostics.emit_event(
                    stage="compute",
                    operation="resolve_compute_backend",
                    message="Compute backend resolved.",
                    payload=metadata,
                )

            return backend, metadata

    raise RuntimeError(
        f"No compute backend could be resolved for task_type='{task_type}'. "
        f"Availability log={availability_log}"
    )