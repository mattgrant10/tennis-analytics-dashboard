from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class SurfaceAdjustedEloResult:
    available: bool
    player_id: str
    rating: float | None
    detail: str


def surface_adjusted_elo(player_id: str, base_elo: float | None, surface_delta: float | None) -> SurfaceAdjustedEloResult:
    if base_elo is None:
        return SurfaceAdjustedEloResult(
            available=False,
            player_id=player_id,
            rating=None,
            detail="Base Elo unavailable.",
        )
    delta = surface_delta or 0.0
    return SurfaceAdjustedEloResult(
        available=True,
        player_id=player_id,
        rating=round(base_elo + delta, 2),
        detail="Scaffold surface-adjusted Elo calculation.",
    )
