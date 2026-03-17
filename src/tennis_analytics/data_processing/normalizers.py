from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from tennis_analytics.data_processing.entity_resolution import (
    canonicalize_round,
    canonicalize_status,
    canonicalize_surface,
    canonicalize_tour,
    resolve_player_entities,
    resolve_tournament_entities,
)
from tennis_analytics.data_processing.quality_flags import (
    collect_boolean_false_flags,
    collect_negative_value_flags,
    collect_null_value_flags,
    concat_quality_flags,
    empty_quality_flags,
    summarize_quality_flags,
)
from tennis_analytics.data_processing.schemas import build_schema_report_frame
from tennis_analytics.data_processing.score_state import build_live_match_state
from tennis_analytics.data_processing.validators import build_validation_issue_frame
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


@dataclass(slots=True)
class ProcessingResult:
    tables: dict[str, pd.DataFrame]


def _coerce_nullable_int(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    out = df.copy()
    for column in columns:
        if column in out.columns:
            out[column] = pd.to_numeric(out[column], errors="coerce").astype("Int64")
    return out


def _coerce_binary_flag_column(series: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    numeric = numeric.where(numeric.isin([0, 1]), pd.NA)
    return numeric.astype("Int64")


def _attach_quality_counts(
    df: pd.DataFrame,
    flags: pd.DataFrame,
    *,
    entity_type: str,
    entity_id_col: str,
) -> pd.DataFrame:
    out = df.copy()
    summary = summarize_quality_flags(
        flags,
        entity_type=entity_type,
        entity_id_col_name=entity_id_col,
    )
    out = out.merge(summary, on=entity_id_col, how="left")
    out["quality_flag_count"] = (
        pd.to_numeric(out["quality_flag_count"], errors="coerce")
        .fillna(0)
        .astype(int)
    )
    return out


def normalize_player_entities(
    raw_players: pd.DataFrame,
    diagnostics: DiagnosticsCollector,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    diagnostics.emit_event(
        stage="processing",
        operation="normalize_player_entities_start",
        message="Normalizing canonical player entities.",
        payload={"input_rows": int(raw_players.shape[0])},
    )

    players = resolve_player_entities(raw_players)

    flags = concat_quality_flags(
        collect_null_value_flags(
            players,
            stage="processing",
            entity_type="player",
            entity_id_col="player_id",
            fields=["player_name", "normalized_player_name", "canonical_player_slug", "tour"],
        ),
        collect_boolean_false_flags(
            players,
            stage="processing",
            entity_type="player",
            entity_id_col="player_id",
            field_name="is_resolved",
            flag_code="UNRESOLVED_PLAYER_ENTITY",
            message="Player entity could not be fully resolved to a canonical normalized form.",
        ),
        collect_negative_value_flags(
            players,
            stage="processing",
            entity_type="player",
            entity_id_col="player_id",
            fields=["ranking"],
        ),
    )

    players = _attach_quality_counts(
        players,
        flags,
        entity_type="player",
        entity_id_col="player_id",
    )

    players = players[
        [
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
        ]
    ].copy()

    diagnostics.capture_table(
        players,
        name="player_entities",
        stage="processing",
        operation="normalize_player_entities",
        notes="Canonical player entity table resolved from raw player context.",
        input_df=raw_players,
    )
    return players, flags


def normalize_tournament_entities(
    raw_tournaments: pd.DataFrame,
    diagnostics: DiagnosticsCollector,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    diagnostics.emit_event(
        stage="processing",
        operation="normalize_tournament_entities_start",
        message="Normalizing canonical tournament entities.",
        payload={"input_rows": int(raw_tournaments.shape[0])},
    )

    tournaments = resolve_tournament_entities(raw_tournaments)

    flags = collect_null_value_flags(
        tournaments,
        stage="processing",
        entity_type="tournament",
        entity_id_col="tournament_id",
        fields=[
            "tournament_name",
            "normalized_tournament_name",
            "canonical_tournament_slug",
            "tour",
            "surface",
            "round",
        ],
    )

    tournaments = _attach_quality_counts(
        tournaments,
        flags,
        entity_type="tournament",
        entity_id_col="tournament_id",
    )

    tournaments = tournaments[
        [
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
        ]
    ].copy()

    diagnostics.capture_table(
        tournaments,
        name="tournament_entities",
        stage="processing",
        operation="normalize_tournament_entities",
        notes="Canonical tournament entity table resolved from raw tournament metadata.",
        input_df=raw_tournaments,
    )
    return tournaments, flags


def normalize_match_entities(
    raw_live_matches: pd.DataFrame,
    player_entities: pd.DataFrame,
    raw_game_states: pd.DataFrame,
    raw_point_events: pd.DataFrame,
    diagnostics: DiagnosticsCollector,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    diagnostics.emit_event(
        stage="processing",
        operation="normalize_match_entities_start",
        message="Normalizing canonical live match entities.",
        payload={"input_rows": int(raw_live_matches.shape[0])},
    )

    matches = raw_live_matches.copy()
    matches["tour"] = matches["tour"].map(canonicalize_tour)
    matches["surface"] = matches["surface"].map(canonicalize_surface)
    matches["round"] = matches["round"].map(canonicalize_round)
    matches["status"] = matches["status"].map(canonicalize_status)

    matches = _coerce_nullable_int(
        matches,
        columns=["sets_a", "sets_b", "games_a", "games_b"],
    )

    matches["set_score"] = matches["set_score"].where(matches["set_score"].notna(), None)
    matches["game_score"] = matches["game_score"].where(matches["game_score"].notna(), None)
    matches["score_snapshot"] = (
        matches["set_score"].fillna("NA")
        + " | "
        + matches["game_score"].fillna("NA")
    )

    point_resolution = set(raw_point_events["match_id"].tolist()) if not raw_point_events.empty else set()
    game_resolution = set(raw_game_states["match_id"].tolist()) if not raw_game_states.empty else set()

    matches["resolution_available_match_snapshot"] = True
    matches["resolution_available_game"] = matches["match_id"].isin(game_resolution)
    matches["resolution_available_point"] = matches["match_id"].isin(point_resolution)

    player_lookup = player_entities[["player_id", "player_name"]].copy()
    matches = matches.merge(
        player_lookup.rename(columns={"player_id": "player_a_id", "player_name": "player_a_name"}),
        on="player_a_id",
        how="left",
    )
    matches = matches.merge(
        player_lookup.rename(columns={"player_id": "player_b_id", "player_name": "player_b_name"}),
        on="player_b_id",
        how="left",
    )

    flags = concat_quality_flags(
        collect_null_value_flags(
            matches,
            stage="processing",
            entity_type="match",
            entity_id_col="match_id",
            fields=[
                "tournament_id",
                "tour",
                "surface",
                "round",
                "player_a_id",
                "player_b_id",
                "player_a_name",
                "player_b_name",
                "set_score",
                "game_score",
                "status",
            ],
        ),
        collect_negative_value_flags(
            matches,
            stage="processing",
            entity_type="match",
            entity_id_col="match_id",
            fields=["sets_a", "sets_b", "games_a", "games_b"],
        ),
        collect_boolean_false_flags(
            matches,
            stage="processing",
            entity_type="match",
            entity_id_col="match_id",
            field_name="resolution_available_point",
            flag_code="POINT_RESOLUTION_UNAVAILABLE",
            message="Point-level resolution is unavailable for this live match.",
        ),
        collect_boolean_false_flags(
            matches,
            stage="processing",
            entity_type="match",
            entity_id_col="match_id",
            field_name="resolution_available_game",
            flag_code="GAME_RESOLUTION_UNAVAILABLE",
            message="Game-level resolution is unavailable for this live match.",
        ),
    )

    matches = _attach_quality_counts(
        matches,
        flags,
        entity_type="match",
        entity_id_col="match_id",
    )

    matches = matches[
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
            "set_score",
            "game_score",
            "score_snapshot",
            "status",
            "resolution_available_match_snapshot",
            "resolution_available_game",
            "resolution_available_point",
            "quality_flag_count",
        ]
    ].copy()

    diagnostics.capture_table(
        matches,
        name="match_entities",
        stage="processing",
        operation="normalize_match_entities",
        notes="Canonical match entity table with score snapshot and resolution availability flags.",
        input_df=raw_live_matches,
    )
    return matches, flags


def normalize_historical_match_summary(
    raw_historical_player_matches: pd.DataFrame,
    diagnostics: DiagnosticsCollector,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    diagnostics.emit_event(
        stage="processing",
        operation="normalize_historical_match_summary_start",
        message="Normalizing historical player-match summaries.",
        payload={"input_rows": int(raw_historical_player_matches.shape[0])},
    )

    historical = raw_historical_player_matches.copy()
    historical["match_date"] = pd.to_datetime(historical["match_date"], errors="coerce")
    historical["tour"] = historical["tour"].map(canonicalize_tour)
    historical["surface"] = historical["surface"].map(canonicalize_surface)
    historical["won"] = pd.to_numeric(historical["won"], errors="coerce").astype("Int64")
    historical["aces"] = pd.to_numeric(historical["aces"], errors="coerce").astype("Int64")
    historical["double_faults"] = pd.to_numeric(
        historical["double_faults"], errors="coerce"
    ).astype("Int64")
    historical["first_serve_pct"] = pd.to_numeric(
        historical["first_serve_pct"], errors="coerce"
    )
    historical["record_origin"] = "historical_match"

    flags = concat_quality_flags(
        collect_null_value_flags(
            historical,
            stage="processing",
            entity_type="historical_match",
            entity_id_col="player_id",
            fields=[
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
        ),
        collect_negative_value_flags(
            historical,
            stage="processing",
            entity_type="historical_match",
            entity_id_col="player_id",
            fields=["aces", "double_faults"],
        ),
    )

    historical = _attach_quality_counts(
        historical,
        flags,
        entity_type="historical_match",
        entity_id_col="player_id",
    )

    historical = historical[
        [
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
        ]
    ].copy()

    diagnostics.capture_table(
        historical,
        name="historical_match_summary",
        stage="processing",
        operation="normalize_historical_match_summary",
        notes="Historical player-match summary table standardized to canonical names and numeric types.",
        input_df=raw_historical_player_matches,
    )
    return historical, flags


def build_derived_metric_inputs(
    raw_point_events: pd.DataFrame,
    match_entities: pd.DataFrame,
    diagnostics: DiagnosticsCollector,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    diagnostics.emit_event(
        stage="processing",
        operation="build_derived_metric_inputs_start",
        message="Building canonical derived metric inputs from point-level events.",
        payload={"input_rows": int(raw_point_events.shape[0])},
    )

    points = raw_point_events.copy()

    for column in [
        "server_won_point",
        "first_serve_in",
        "is_ace",
        "is_double_fault",
        "break_point_server",
        "break_point_saved_by_server",
    ]:
        if column in points.columns:
            points[column] = _coerce_binary_flag_column(points[column])

    points["set_no"] = pd.to_numeric(points["set_no"], errors="coerce").astype("Int64")
    points["game_no"] = pd.to_numeric(points["game_no"], errors="coerce").astype("Int64")
    points["point_id"] = pd.to_numeric(points["point_id"], errors="coerce").astype("Int64")
    points["record_origin"] = "live_point"

    match_context = match_entities[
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
        ]
    ].copy()

    points = points.merge(match_context, on="match_id", how="left")

    points = points[
        [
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
        ]
    ].copy()

    flags = concat_quality_flags(
        collect_null_value_flags(
            points,
            stage="processing",
            entity_type="derived_metric_input",
            entity_id_col="match_id",
            fields=[
                "point_id",
                "tournament_id",
                "tour",
                "surface",
                "round",
                "server",
                "returner",
                "winner",
                "set_no",
                "game_no",
                "score_state",
            ],
        ),
        collect_null_value_flags(
            points,
            stage="processing",
            entity_type="derived_metric_input",
            entity_id_col="match_id",
            fields=[
                "first_serve_in",
                "is_ace",
                "is_double_fault",
                "break_point_server",
                "break_point_saved_by_server",
            ],
        ),
    )

    points = _attach_quality_counts(
        points,
        flags,
        entity_type="derived_metric_input",
        entity_id_col="match_id",
    )

    diagnostics.capture_table(
        points,
        name="derived_metric_inputs",
        stage="processing",
        operation="build_derived_metric_inputs",
        notes="Canonical point-level feature table for downstream analytics and models.",
        input_df=raw_point_events,
    )
    return points, flags


def process_ingested_tables(
    raw_tables: dict[str, pd.DataFrame],
    diagnostics: DiagnosticsCollector,
) -> ProcessingResult:
    diagnostics.emit_event(
        stage="processing",
        operation="start",
        message="Processing and normalization started.",
        payload={"input_tables": list(raw_tables.keys())},
    )

    raw_players = raw_tables["raw_players"]
    raw_tournaments = raw_tables["raw_tournaments"]
    raw_live_matches = raw_tables["raw_live_matches"]
    raw_game_states = raw_tables["raw_game_states"]
    raw_point_events = raw_tables["raw_point_events"]
    raw_historical = raw_tables["raw_historical_player_matches"]

    player_entities, player_flags = normalize_player_entities(raw_players, diagnostics)
    tournament_entities, tournament_flags = normalize_tournament_entities(
        raw_tournaments, diagnostics
    )
    match_entities, match_flags = normalize_match_entities(
        raw_live_matches,
        player_entities,
        raw_game_states,
        raw_point_events,
        diagnostics,
    )
    historical_match_summary, historical_flags = normalize_historical_match_summary(
        raw_historical,
        diagnostics,
    )
    derived_metric_inputs, derived_flags = build_derived_metric_inputs(
        raw_point_events,
        match_entities,
        diagnostics,
    )

    quality_flags = concat_quality_flags(
        player_flags,
        tournament_flags,
        match_flags,
        historical_flags,
        derived_flags,
    )

    diagnostics.capture_table(
        quality_flags,
        name="processing_quality_flags",
        stage="processing",
        operation="build_processing_quality_flags",
        notes="All quality flags raised during normalization, emitted as a first-class table.",
    )

    player_entities = _attach_quality_counts(
        player_entities.drop(columns=["quality_flag_count"], errors="ignore"),
        quality_flags,
        entity_type="player",
        entity_id_col="player_id",
    )
    tournament_entities = _attach_quality_counts(
        tournament_entities.drop(columns=["quality_flag_count"], errors="ignore"),
        quality_flags,
        entity_type="tournament",
        entity_id_col="tournament_id",
    )
    match_entities = _attach_quality_counts(
        match_entities.drop(columns=["quality_flag_count"], errors="ignore"),
        quality_flags,
        entity_type="match",
        entity_id_col="match_id",
    )
    historical_match_summary = _attach_quality_counts(
        historical_match_summary.drop(columns=["quality_flag_count"], errors="ignore"),
        quality_flags,
        entity_type="historical_match",
        entity_id_col="player_id",
    )
    derived_metric_inputs = _attach_quality_counts(
        derived_metric_inputs.drop(columns=["quality_flag_count"], errors="ignore"),
        quality_flags,
        entity_type="derived_metric_input",
        entity_id_col="match_id",
    )

    live_match_state = build_live_match_state(
        match_entities=match_entities,
        raw_point_events=raw_point_events,
        raw_game_states=raw_game_states,
    )

    live_flags = concat_quality_flags(
        collect_null_value_flags(
            live_match_state,
            stage="processing",
            entity_type="live_match_state",
            entity_id_col="match_id",
            fields=[
                "current_set_no",
                "current_game_no",
                "current_server_id",
                "current_returner_id",
                "set_score",
                "game_score",
                "latest_point_score_state",
                "latest_game_score_state",
            ],
        )
    )
    quality_flags = concat_quality_flags(quality_flags, live_flags)
    live_match_state = _attach_quality_counts(
        live_match_state.drop(columns=["quality_flag_count"], errors="ignore"),
        quality_flags,
        entity_type="live_match_state",
        entity_id_col="match_id",
    )

    diagnostics.capture_table(
        live_match_state,
        name="live_match_state",
        stage="processing",
        operation="build_live_match_state",
        notes="Aligned live match state built from snapshot, game-level, and point-level context.",
    )

    schema_report = build_schema_report_frame()
    diagnostics.capture_table(
        schema_report,
        name="processing_schema_report",
        stage="processing",
        operation="build_processing_schema_report",
        notes="Developer-facing schema report for normalized tables.",
    )

    processed_tables = {
        "player_entities": player_entities,
        "tournament_entities": tournament_entities,
        "match_entities": match_entities,
        "live_match_state": live_match_state,
        "historical_match_summary": historical_match_summary,
        "derived_metric_inputs": derived_metric_inputs,
        "processing_quality_flags": quality_flags,
        "processing_schema_report": schema_report,
    }

    validation_issues = build_validation_issue_frame(processed_tables)
    diagnostics.capture_table(
        validation_issues,
        name="processing_validation_issues",
        stage="processing",
        operation="build_processing_validation_issues",
        notes="Post-normalization validation findings for canonical processed tables.",
    )

    processed_tables["processing_validation_issues"] = validation_issues

    diagnostics.emit_event(
        stage="processing",
        operation="finish",
        message="Processing and normalization completed.",
        payload={"output_tables": list(processed_tables.keys())},
    )

    return ProcessingResult(tables=processed_tables)