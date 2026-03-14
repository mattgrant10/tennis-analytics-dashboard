from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DerivedMetricInputSet(BaseModel):
    match_id: str
    surface: str | None = None
    player_a_id: str
    player_b_id: str
    live_score_display: str = "0-0"
    stats: dict[str, Any] = Field(default_factory=dict)
    momentum_window: list[int] = Field(default_factory=list)
