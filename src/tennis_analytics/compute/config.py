from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field


class BackendSettings(BaseModel):
    enabled: bool = True
    device_label: str = ""


class ComputeSection(BaseModel):
    preferred_backend: str = "auto"
    fallback_backend: str = "cpu_numpy"

    enable_gpu: bool = True
    allow_optional_metal_backend: bool = True
    fail_on_backend_error: bool = False

    monte_carlo_draws: int = 4000
    random_seed: int | None = 42
    diagnostics_verbose: bool = True

    backend_preference_by_task: dict[str, str] = Field(
        default_factory=lambda: {
            "vector_math": "auto",
            "simulation": "auto",
        }
    )

    backends: dict[str, BackendSettings] = Field(
        default_factory=lambda: {
            "cpu_numpy": BackendSettings(
                enabled=True,
                device_label="CPU (NumPy)",
            ),
            "apple_metal_mlx": BackendSettings(
                enabled=True,
                device_label="Apple Metal (MLX optional)",
            ),
        }
    )


class ComputeConfig(BaseModel):
    model_config = ConfigDict(extra="allow")
    compute: ComputeSection


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def load_compute_config(path: str | Path = "config/compute_config.yaml") -> ComputeConfig:
    payload = _read_yaml(Path(path))
    return ComputeConfig.model_validate(payload)