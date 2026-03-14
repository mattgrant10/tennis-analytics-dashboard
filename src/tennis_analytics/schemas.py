from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Player(BaseModel):
    player_id: str
    name: str
    nationality: str | None = None
    handedness: Literal["R", "L"] | None = None
    ranking: int | None = None


class Tournament(BaseModel):
    tournament_id: str
    name: str
    surface: str | None = None
    level: str | None = None
    location: str | None = None


class LiveMatchState(BaseModel):
    server_player_id: str | None = None
    score_display: str = "0-0"
    set_score: list[str] = Field(default_factory=list)
    game_score: str | None = None
    break_point: bool = False
    tiebreak: bool = False
    momentum_window: list[int] = Field(default_factory=list)


class Match(BaseModel):
    match_id: str
    tournament: Tournament
    player_a: Player
    player_b: Player
    status: str = "scheduled"
    surface: str | None = None
    round_name: str | None = None
    live_state: LiveMatchState = Field(default_factory=LiveMatchState)
    stats: dict[str, float | int | None] = Field(default_factory=dict)


class HistoricalMatchSummary(BaseModel):
    match_id: str
    winner_player_id: str | None = None
    loser_player_id: str | None = None
    surface: str | None = None
    completed: bool = True
    stats: dict[str, float | int | None] = Field(default_factory=dict)
