from __future__ import annotations

from typing import Iterable

import pandas as pd


def parse_set_score(set_score: object) -> list[tuple[int, int]]:
    if set_score is None or pd.isna(set_score):
        return []

    text = str(set_score).strip()
    if not text:
        return []

    segments = [segment.strip() for segment in text.split(",") if segment.strip()]
    parsed: list[tuple[int, int]] = []

    for segment in segments:
        if "-" not in segment:
            continue
        left, right = segment.split("-", 1)
        try:
            parsed.append((int(left.strip()), int(right.strip())))
        except ValueError:
            continue

    return parsed


def infer_current_set_number(set_score: object) -> int | None:
    parsed = parse_set_score(set_score)
    if not parsed:
        return None
    return len(parsed)


def infer_current_games(set_score: object) -> tuple[int | None, int | None]:
    parsed = parse_set_score(set_score)
    if not parsed:
        return None, None
    return parsed[-1]


def latest_point_context(raw_point_events: pd.DataFrame) -> pd.DataFrame:
    if raw_point_events.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "current_set_no",
                "current_game_no",
                "current_server_id",
                "current_returner_id",
                "latest_point_score_state",
            ]
        )

    latest = (
        raw_point_events.sort_values(["match_id", "point_id"])
        .groupby("match_id")
        .tail(1)
        .loc[
            :,
            [
                "match_id",
                "set_no",
                "game_no",
                "server",
                "returner",
                "score_state",
            ],
        ]
        .rename(
            columns={
                "set_no": "current_set_no",
                "game_no": "current_game_no",
                "server": "current_server_id",
                "returner": "current_returner_id",
                "score_state": "latest_point_score_state",
            }
        )
        .reset_index(drop=True)
    )
    return latest


def latest_game_context(raw_game_states: pd.DataFrame) -> pd.DataFrame:
    if raw_game_states.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "latest_game_score_state",
                "latest_game_server_id",
                "latest_game_returner_id",
                "latest_game_set_no",
                "latest_game_no",
            ]
        )

    latest = (
        raw_game_states.sort_values(["match_id", "set_no", "game_no"])
        .groupby("match_id")
        .tail(1)
        .loc[
            :,
            [
                "match_id",
                "set_no",
                "game_no",
                "server",
                "returner",
                "last_score_state",
            ],
        ]
        .rename(
            columns={
                "set_no": "latest_game_set_no",
                "game_no": "latest_game_no",
                "server": "latest_game_server_id",
                "returner": "latest_game_returner_id",
                "last_score_state": "latest_game_score_state",
            }
        )
        .reset_index(drop=True)
    )
    return latest


def build_live_match_state(
    match_entities: pd.DataFrame,
    raw_point_events: pd.DataFrame,
    raw_game_states: pd.DataFrame,
) -> pd.DataFrame:
    live_state = match_entities.copy()

    point_ctx = latest_point_context(raw_point_events)
    game_ctx = latest_game_context(raw_game_states)

    live_state = live_state.merge(point_ctx, on="match_id", how="left")
    live_state = live_state.merge(game_ctx, on="match_id", how="left")

    inferred_set_no = live_state["set_score"].map(infer_current_set_number)
    inferred_games = live_state["set_score"].map(infer_current_games)
    inferred_games_a = inferred_games.map(lambda item: item[0] if item else None)
    inferred_games_b = inferred_games.map(lambda item: item[1] if item else None)

    live_state["current_set_no"] = live_state["current_set_no"].fillna(inferred_set_no)
    live_state["current_game_no"] = live_state["current_game_no"].fillna(
        live_state["latest_game_no"]
    )
    live_state["current_server_id"] = live_state["current_server_id"].fillna(
        live_state["latest_game_server_id"]
    )
    live_state["current_returner_id"] = live_state["current_returner_id"].fillna(
        live_state["latest_game_returner_id"]
    )
    live_state["latest_point_score_state"] = live_state["latest_point_score_state"].where(
        live_state["latest_point_score_state"].notna(), None
    )
    live_state["latest_game_score_state"] = live_state["latest_game_score_state"].where(
        live_state["latest_game_score_state"].notna(), None
    )

    if "games_a" in live_state.columns:
        live_state["games_a"] = pd.to_numeric(
            live_state["games_a"], errors="coerce"
        ).fillna(inferred_games_a)
    if "games_b" in live_state.columns:
        live_state["games_b"] = pd.to_numeric(
            live_state["games_b"], errors="coerce"
        ).fillna(inferred_games_b)

    live_state = live_state[
        [
            "match_id",
            "tournament_id",
            "tour",
            "surface",
            "round",
            "player_a_id",
            "player_b_id",
            "player_a_name",
            "player_b_name",
            "sets_a",
            "sets_b",
            "games_a",
            "games_b",
            "current_set_no",
            "current_game_no",
            "current_server_id",
            "current_returner_id",
            "set_score",
            "game_score",
            "latest_point_score_state",
            "latest_game_score_state",
            "score_snapshot",
            "status",
            "quality_flag_count",
        ]
    ].copy()

    return live_state