from __future__ import annotations

from typing import Any

import pandas as pd

from tennis_analytics.data_ingestion.exceptions import SourceValidationError

REQUIRED_COLUMNS: dict[str, list[str]] = {
    "raw_players": [
        "player_id",
        "player_name",
        "tour",
        "ranking",
        "handedness",
    ],
    "raw_tournaments": [
        "tournament_id",
        "tournament_name",
        "tour",
        "surface",
        "round",
        "is_live",
    ],
    "raw_live_matches": [
        "match_id",
        "tournament_id",
        "tour",
        "surface",
        "round",
        "player_a_id",
        "player_b_id",
        "sets_a",
        "sets_b",
        "games_a",
        "games_b",
        "set_score",
        "game_score",
        "status",
    ],
    "raw_game_states": [
        "match_id",
        "set_no",
        "game_no",
        "server",
        "returner",
        "points_in_game",
        "server_points_won",
        "aces",
        "double_faults",
        "break_points_faced",
        "break_points_saved",
        "last_score_state",
    ],
    "raw_point_events": [
        "match_id",
        "point_id",
        "server",
        "returner",
        "winner",
        "server_won_point",
        "first_serve_in",
        "is_ace",
        "is_double_fault",
        "break_point_server",
        "break_point_saved_by_server",
        "set_no",
        "game_no",
        "score_state",
    ],
    "raw_historical_player_matches": [
        "match_date",
        "player_id",
        "opponent_id",
        "tour",
        "surface",
        "won",
        "aces",
        "double_faults",
        "first_serve_pct",
    ],
    "raw_head_to_head": [
        "tour",
        "player_left_id",
        "player_right_id",
        "matches_played",
        "player_left_wins",
        "player_right_wins",
        "surface_focus",
    ],
}

BINARY_FLAG_COLUMNS: dict[str, list[str]] = {
    "raw_point_events": [
        "server_won_point",
        "first_serve_in",
        "is_ace",
        "is_double_fault",
        "break_point_server",
        "break_point_saved_by_server",
    ],
}

VALID_BINARY_VALUES = {0, 1, False, True}


def expected_columns_for(table_name: str) -> list[str]:
    return REQUIRED_COLUMNS.get(table_name, []).copy()


def ensure_dataframe(table_name: str, obj: Any) -> pd.DataFrame:
    if not isinstance(obj, pd.DataFrame):
        raise SourceValidationError(
            f"Table '{table_name}' is not a pandas.DataFrame. "
            f"Received type={type(obj).__name__}."
        )
    return obj.copy()


def validate_raw_table(table_name: str, df: pd.DataFrame) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS.get(table_name, [])
        if column not in df.columns
    ]
    if missing_columns:
        findings.append(
            {
                "severity": "error",
                "code": "MISSING_REQUIRED_COLUMNS",
                "message": f"Missing required columns: {missing_columns}",
            }
        )

    duplicate_columns = df.columns[df.columns.duplicated()].tolist()
    if duplicate_columns:
        findings.append(
            {
                "severity": "error",
                "code": "DUPLICATE_COLUMNS",
                "message": f"Duplicate columns detected: {duplicate_columns}",
            }
        )

    if df.empty:
        findings.append(
            {
                "severity": "warning",
                "code": "EMPTY_TABLE",
                "message": "Table is empty.",
            }
        )

    for column in BINARY_FLAG_COLUMNS.get(table_name, []):
        if column not in df.columns:
            continue
        values = set(df[column].dropna().tolist())
        if not values.issubset(VALID_BINARY_VALUES):
            findings.append(
                {
                    "severity": "warning",
                    "code": "INVALID_BINARY_FLAG_VALUES",
                    "message": (
                        f"Column '{column}' contains non-binary values: "
                        f"{sorted(values)}"
                    ),
                }
            )

    if table_name == "raw_point_events":
        key_columns = {"match_id", "point_id"}
        if key_columns.issubset(df.columns):
            duplicated_keys = int(df.duplicated(subset=["match_id", "point_id"]).sum())
            if duplicated_keys > 0:
                findings.append(
                    {
                        "severity": "error",
                        "code": "DUPLICATE_POINT_KEYS",
                        "message": (
                            f"Found {duplicated_keys} duplicated (match_id, point_id) keys."
                        ),
                    }
                )

    if table_name == "raw_game_states":
        key_columns = {"match_id", "set_no", "game_no"}
        if key_columns.issubset(df.columns):
            duplicated_keys = int(
                df.duplicated(subset=["match_id", "set_no", "game_no"]).sum()
            )
            if duplicated_keys > 0:
                findings.append(
                    {
                        "severity": "error",
                        "code": "DUPLICATE_GAME_KEYS",
                        "message": (
                            f"Found {duplicated_keys} duplicated "
                            f"(match_id, set_no, game_no) keys."
                        ),
                    }
                )

    if table_name == "raw_players" and {"player_id"}.issubset(df.columns):
        duplicated_players = int(df.duplicated(subset=["player_id"]).sum())
        if duplicated_players > 0:
            findings.append(
                {
                    "severity": "error",
                    "code": "DUPLICATE_PLAYER_KEYS",
                    "message": f"Found {duplicated_players} duplicated player_id keys.",
                }
            )

    if table_name == "raw_live_matches" and {"match_id"}.issubset(df.columns):
        duplicated_matches = int(df.duplicated(subset=["match_id"]).sum())
        if duplicated_matches > 0:
            findings.append(
                {
                    "severity": "error",
                    "code": "DUPLICATE_MATCH_KEYS",
                    "message": f"Found {duplicated_matches} duplicated match_id keys.",
                }
            )

    return findings