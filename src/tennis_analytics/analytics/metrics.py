from __future__ import annotations

from math import fsum

from tennis_analytics.data_processing.schemas import DerivedMetricInputSet
from tennis_analytics.schemas import Match


def live_match_context(match: Match) -> dict[str, object]:
    return {
        "match_id": match.match_id,
        "status": match.status,
        "score_display": match.live_state.score_display,
        "game_score": match.live_state.game_score,
        "server_player_id": match.live_state.server_player_id,
        "break_point": match.live_state.break_point,
        "tiebreak": match.live_state.tiebreak,
        "round_name": match.round_name,
        "surface": match.surface,
    }


def service_return_summary(match: Match) -> dict[str, dict[str, float | int | None]]:
    stats = match.stats
    return {
        match.player_a.player_id: {
            "first_serve_pct": stats.get("player_a_first_serve_pct"),
            "aces": stats.get("player_a_aces"),
            "double_faults": stats.get("player_a_double_faults"),
            "break_points_won": stats.get("player_a_break_points_won"),
            "break_points_total": stats.get("player_a_break_points_total"),
        },
        match.player_b.player_id: {
            "first_serve_pct": stats.get("player_b_first_serve_pct"),
            "aces": stats.get("player_b_aces"),
            "double_faults": stats.get("player_b_double_faults"),
            "break_points_won": stats.get("player_b_break_points_won"),
            "break_points_total": stats.get("player_b_break_points_total"),
        },
    }


def pressure_summary(match: Match) -> dict[str, object]:
    stats = match.stats
    return {
        "break_point_active": match.live_state.break_point,
        "player_a_break_conversion": _safe_ratio(
            stats.get("player_a_break_points_won"),
            stats.get("player_a_break_points_total"),
        ),
        "player_b_break_conversion": _safe_ratio(
            stats.get("player_b_break_points_won"),
            stats.get("player_b_break_points_total"),
        ),
    }


def momentum_summary(metric_input: DerivedMetricInputSet) -> dict[str, float | int | str]:
    window = metric_input.momentum_window
    score = int(fsum(window)) if window else 0
    label = "neutral"
    if score >= 2:
        label = "player_a_up"
    elif score <= -2:
        label = "player_b_up"
    return {
        "window_size": len(window),
        "momentum_score": score,
        "momentum_label": label,
    }


def _safe_ratio(numerator: float | int | None, denominator: float | int | None) -> float | None:
    if numerator is None or denominator in (None, 0):
        return None
    return float(numerator) / float(denominator)
