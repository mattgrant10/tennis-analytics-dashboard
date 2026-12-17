from __future__ import annotations

import math
from dataclasses import dataclass

from tennis_analytics.schemas import Match


@dataclass(slots=True)
class ModelResult:
    available: bool
    name: str
    value: float | None
    detail: str


def estimate_live_win_probability(match: Match) -> ModelResult:
    ranking_a = match.player_a.ranking
    ranking_b = match.player_b.ranking
    if ranking_a is None or ranking_b is None:
        return ModelResult(
            available=False,
            name="live_win_probability",
            value=None,
            detail="Ranking inputs unavailable; returning controlled unavailable state.",
        )

    rating_gap = float(ranking_b - ranking_a)
    momentum = float(sum(match.live_state.momentum_window)) * 0.25
    pressure_bonus = 0.35 if match.live_state.break_point and match.live_state.server_player_id == match.player_a.player_id else 0.0
    logit = (rating_gap / 8.0) + momentum + pressure_bonus
    exp_term = math.exp(-abs(logit))
    probability = (1.0 if logit >= 0 else exp_term) / (1.0 + exp_term)
    return ModelResult(
        available=True,
        name="live_win_probability",
        value=round(probability, 4),
        detail="Scaffold logistic estimate using ranking gap, momentum, and live pressure context.",
    )
