from __future__ import annotations

import numpy as np

from tennis_analytics.compute.backends import ComputeBackend


class AppleMetalMLXBackend(ComputeBackend):
    name = "apple_metal_mlx"
    device_label = "Apple Metal (MLX optional)"

    def _import_mlx(self):
        try:
            import mlx.core as mx  # type: ignore
        except Exception as exc:  # pragma: no cover - environment dependent
            raise RuntimeError(f"MLX import failed: {exc}") from exc
        return mx

    def is_available(self) -> tuple[bool, str]:
        try:
            self._import_mlx()
        except Exception as exc:  # pragma: no cover - environment dependent
            return False, str(exc)
        return True, "MLX backend import succeeded."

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