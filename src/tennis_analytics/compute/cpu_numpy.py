from __future__ import annotations

import numpy as np

from tennis_analytics.compute.backends import ComputeBackend


class CpuNumpyBackend(ComputeBackend):
    name = "cpu_numpy"
    device_label = "CPU (NumPy)"

    def is_available(self) -> tuple[bool, str]:
        return True, "NumPy CPU backend is always available."

    def sigmoid(self, values: np.ndarray) -> np.ndarray:
        arr = np.asarray(values, dtype=np.float64)
        return 1.0 / (1.0 + np.exp(-arr))

    def monte_carlo_probabilities(
        self,
        probabilities: np.ndarray,
        draws: int,
        seed: int | None = None,
    ) -> np.ndarray:
        probs = np.clip(np.asarray(probabilities, dtype=np.float64), 0.0, 1.0)
        rng = np.random.default_rng(seed)
        samples = rng.random((draws, probs.shape[0])) < probs[None, :]
        return samples.mean(axis=0)