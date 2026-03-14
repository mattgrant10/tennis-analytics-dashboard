from __future__ import annotations

import importlib.util
import platform
from pathlib import Path

from tennis_analytics.compute.backends import BackendResolution
from tennis_analytics.utils.config import load_all_configs


def _mlx_available() -> bool:
    return importlib.util.find_spec("mlx") is not None


def resolve_backend(repo_root: Path) -> BackendResolution:
    configs = load_all_configs(repo_root)
    requested = configs["compute"]["compute"]["backend"]
    allow_gpu = bool(configs["compute"]["compute"].get("allow_gpu", True))
    cpu_fallback = bool(configs["compute"]["compute"].get("cpu_fallback", True))
    is_mac = platform.system() == "Darwin"
    is_arm = platform.machine().lower() in {"arm64", "aarch64"}

    if requested in {"apple_metal", "auto"} and allow_gpu and is_mac and is_arm and _mlx_available():
        return BackendResolution(
            mode="apple_metal",
            engine="mlx",
            available=True,
            reason="MLX detected on Apple Silicon; using Apple Metal-aware path.",
        )

    if requested == "apple_metal" and not cpu_fallback:
        return BackendResolution(
            mode="apple_metal",
            engine="unavailable",
            available=False,
            reason="Apple Metal requested but no compatible MLX backend was found and CPU fallback is disabled.",
        )

    return BackendResolution(
        mode="cpu",
        engine="numpy",
        available=True,
        reason="Using CPU fallback path.",
    )


def describe_backend(backend: BackendResolution) -> dict[str, object]:
    return {
        "mode": backend.mode,
        "engine": backend.engine,
        "available": backend.available,
        "reason": backend.reason,
    }
