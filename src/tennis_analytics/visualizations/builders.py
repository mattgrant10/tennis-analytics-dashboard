from __future__ import annotations

from tennis_analytics.data_processing.schemas import DerivedMetricInputSet
from tennis_analytics.models.win_probability import ModelResult
from tennis_analytics.schemas import Match


def build_live_scorecard(match: Match) -> dict[str, object]:
    return {
        "title": f"{match.player_a.name} vs {match.player_b.name}",
        "subtitle": f"{match.tournament.name} | {match.round_name or 'Round TBD'}",
        "score": match.live_state.score_display,
        "game_score": match.live_state.game_score,
        "surface": match.surface,
        "status": match.status,
    }


def build_momentum_series(metric_input: DerivedMetricInputSet) -> dict[str, list[int]]:
    x = list(range(1, len(metric_input.momentum_window) + 1))
    y = list(metric_input.momentum_window)
    return {"x": x, "y": y}


def build_win_probability_card(result: ModelResult) -> dict[str, object]:
    return {
        "model": result.name,
        "available": result.available,
        "value": result.value,
        "detail": result.detail,
    }
