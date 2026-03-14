from __future__ import annotations

from typing import Any

from tennis_analytics.data_processing.schemas import DerivedMetricInputSet
from tennis_analytics.schemas import LiveMatchState, Match, Player, Tournament


def _clean_numeric(value: Any) -> float | int | None:
    if value in (None, "", "NA", "N/A"):
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        if "." in str(value):
            return float(value)
        return int(value)
    except (ValueError, TypeError):
        return None


def normalize_live_match(raw: dict[str, Any]) -> Match:
    player_a = Player(
        player_id=str(raw["player_a_id"]),
        name=str(raw["player_a_name"]),
        ranking=_clean_numeric(raw.get("player_a_ranking")),
    )
    player_b = Player(
        player_id=str(raw["player_b_id"]),
        name=str(raw["player_b_name"]),
        ranking=_clean_numeric(raw.get("player_b_ranking")),
    )
    tournament = Tournament(
        tournament_id=str(raw["tournament_id"]),
        name=str(raw["tournament_name"]),
        surface=raw.get("surface"),
    )
    stats = {
        key: _clean_numeric(value)
        for key, value in (raw.get("stats") or {}).items()
    }
    live_state = LiveMatchState(
        server_player_id=raw.get("server_player_id"),
        score_display=raw.get("score_display", "0-0"),
        set_score=list(raw.get("set_score") or []),
        game_score=raw.get("game_score"),
        break_point=bool(raw.get("break_point", False)),
        tiebreak=bool(raw.get("tiebreak", False)),
        momentum_window=[int(x) for x in raw.get("momentum_window") or []],
    )
    return Match(
        match_id=str(raw["match_id"]),
        tournament=tournament,
        player_a=player_a,
        player_b=player_b,
        status=str(raw.get("status", "unknown")),
        surface=raw.get("surface"),
        round_name=raw.get("round_name"),
        live_state=live_state,
        stats=stats,
    )


def build_metric_input(match: Match) -> DerivedMetricInputSet:
    return DerivedMetricInputSet(
        match_id=match.match_id,
        surface=match.surface,
        player_a_id=match.player_a.player_id,
        player_b_id=match.player_b.player_id,
        live_score_display=match.live_state.score_display,
        stats=match.stats,
        momentum_window=match.live_state.momentum_window,
    )
