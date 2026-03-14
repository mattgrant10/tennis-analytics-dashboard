from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class BackendResolution:
    mode: str
    engine: str
    available: bool
    reason: str
