from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True, slots=True)
class TableSchema:
    name: str
    description: str
    required_columns: tuple[str, ...]
    key_columns: tuple[str, ...] = tuple()
    nullable_columns: tuple[str, ...] = tuple()


PROCESSED_TABLE_SCHEMAS: dict[str, TableSchema] = {
    "player_entities": TableSchema(
        name="player_entities",
        description="Canonical player reference table used by downstream analytics and models.",
        required_columns=(
            "player_id",
            "player_name",
            "normalized_player_name",
            "canonical_player_slug",
            "tour",
            "ranking",
            "handedness",
            "source_player_id",
            "is_resolved",
            "quality_flag_count",
        ),
        key_columns=("player_id",),
        nullable_columns=("ranking",),
    ),
    "tournament_entities": TableSchema(
        name="tournament_entities",
        description="Canonical tournament reference table used across navigation and context.",
        required_columns=(
            "tournament_id",
            "tournament_name",
            "normalized_tournament_name",
            "canonical_tournament_slug",
            "tour",
            "surface",
            "round",
            "is_live",
            "source_tournament_id",
            "quality_flag_count",
        ),
        key_columns=("tournament_id",),
    ),
    "match_entities": TableSchema(
        name="match_entities",
        description="Canonical live match entity table with stable identifiers and score snapshot fields.",
        required_columns=(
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
            "set_score",
            "game_score",
            "score_snapshot",
            "status",
            "resolution_available_match_snapshot",
            "resolution_available_game",
            "resolution_available_point",
            "quality_flag_count",
        ),
        key_columns=("match_id",),
        nullable_columns=("set_score", "game_score"),
    ),
    "live_match_state": TableSchema(
        name="live_match_state",
        description="Aligned live state table combining snapshot score fields and latest point/game context.",
        required_columns=(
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
        ),
        key_columns=("match_id",),
        nullable_columns=(
            "current_set_no",
            "current_game_no",
            "current_server_id",
            "current_returner_id",
            "set_score",
            "game_score",
            "latest_point_score_state",
            "latest_game_score_state",
        ),
    ),
    "historical_match_summary": TableSchema(
        name="historical_match_summary",
        description="Historical player-match summary table normalized to stable naming and numeric formats.",
        required_columns=(
            "match_date",
            "player_id",
            "opponent_id",
            "tour",
            "surface",
            "won",
            "aces",
            "double_faults",
            "first_serve_pct",
            "record_origin",
            "quality_flag_count",
        ),
        key_columns=("player_id", "match_date", "opponent_id"),
    ),
    "derived_metric_inputs": TableSchema(
        name="derived_metric_inputs",
        description="Canonical point-level analytical input table used by analytics and model features.",
        required_columns=(
            "match_id",
            "point_id",
            "tournament_id",
            "tour",
            "surface",
            "round",
            "player_a_id",
            "player_b_id",
            "player_a_name",
            "player_b_name",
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
            "record_origin",
            "quality_flag_count",
        ),
        key_columns=("match_id", "point_id"),
        nullable_columns=(
            "first_serve_in",
            "is_ace",
            "is_double_fault",
            "break_point_server",
            "break_point_saved_by_server",
        ),
    ),
    "processing_quality_flags": TableSchema(
        name="processing_quality_flags",
        description="Quality flags raised during normalization to mark incompleteness or uncertainty explicitly.",
        required_columns=(
            "stage",
            "entity_type",
            "entity_id",
            "field_name",
            "flag_code",
            "severity",
            "message",
            "observed_value",
        ),
    ),
    "processing_validation_issues": TableSchema(
        name="processing_validation_issues",
        description="Validation findings raised after processed-table construction.",
        required_columns=(
            "severity",
            "table_name",
            "code",
            "message",
        ),
    ),
    "processing_schema_report": TableSchema(
        name="processing_schema_report",
        description="Tabular schema summary for internal diagnostics and developer inspection.",
        required_columns=(
            "table_name",
            "description",
            "required_columns",
            "key_columns",
            "nullable_columns",
        ),
    ),
}


def expected_processed_columns(table_name: str) -> list[str]:
    schema = PROCESSED_TABLE_SCHEMAS.get(table_name)
    return list(schema.required_columns) if schema else []


def build_schema_report_frame() -> pd.DataFrame:
    rows = []
    for table_name, schema in PROCESSED_TABLE_SCHEMAS.items():
        rows.append(
            {
                "table_name": table_name,
                "description": schema.description,
                "required_columns": list(schema.required_columns),
                "key_columns": list(schema.key_columns),
                "nullable_columns": list(schema.nullable_columns),
            }
        )
    return pd.DataFrame(rows)