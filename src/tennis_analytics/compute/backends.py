from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import numpy as np


class ComputeBackend(ABC):
    name: str = "base"
    device_label: str = "unknown"

    @abstractmethod
    def is_available(self) -> tuple[bool, str]:
        raise NotImplementedError

    @abstractmethod
    def sigmoid(self, values: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    @abstractmethod
    def monte_carlo_probabilities(
        self,
        probabilities: np.ndarray,
        draws: int,
        seed: int | None = None,
    ) -> np.ndarray:
        raise NotImplementedError

    def status_row(self) -> dict[str, Any]:
        available, reason = self.is_available()
        return {
            "backend_name": self.name,
            "device_label": self.device_label,
            "available": available,
            "availability_reason": reason,
        }