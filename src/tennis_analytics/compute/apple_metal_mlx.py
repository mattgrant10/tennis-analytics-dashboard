from __future__ import annotations

import os
from importlib.util import find_spec

import numpy as np

from tennis_analytics.compute.backends import ComputeBackend


class AppleMetalMLXBackend(ComputeBackend):
    name = "apple_metal_mlx"
    device_label = "Apple Metal (MLX optional)"

    @staticmethod
    def _enabled() -> bool:
        return os.getenv("TENNIS_ANALYTICS_ENABLE_MLX", "").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

    def _import_mlx(self):
        try:
            import mlx.core as mx  # type: ignore
        except Exception as exc:  # pragma: no cover - environment dependent
            raise RuntimeError(f"MLX import failed: {exc}") from exc
        return mx

    def is_available(self) -> tuple[bool, str]:
        if not self._enabled():
            return (
                False,
                "MLX backend disabled by default. Set TENNIS_ANALYTICS_ENABLE_MLX=1 to opt in.",
            )

        try:
            mlx_spec = find_spec("mlx.core")
        except Exception as exc:  # pragma: no cover - environment dependent
            return False, f"MLX spec lookup failed: {exc}"

        if mlx_spec is None:
            return False, "MLX package not installed."

        return True, "MLX package detected and explicitly enabled."

    def sigmoid(self, values: np.ndarray) -> np.ndarray:
        mx = self._import_mlx()
        arr = mx.array(np.asarray(values, dtype=np.float32))
        result = 1.0 / (1.0 + mx.exp(-arr))
        return np.asarray(result)

    def monte_carlo_probabilities(
        self,
        probabilities: np.ndarray,
        draws: int,
        seed: int | None = None,
    ) -> np.ndarray:
        mx = self._import_mlx()
        probs = np.clip(np.asarray(probabilities, dtype=np.float32), 0.0, 1.0)

        try:  # pragma: no cover - environment dependent
            if seed is not None and hasattr(mx.random, "seed"):
                mx.random.seed(seed)
        except Exception:
            pass

        probs_arr = mx.array(probs.reshape(1, -1))
        uniforms = mx.random.uniform(shape=(draws, probs.shape[0]))
        samples = (uniforms < probs_arr).astype(mx.float32)
        estimates = mx.mean(samples, axis=0)
        return np.asarray(estimates)
