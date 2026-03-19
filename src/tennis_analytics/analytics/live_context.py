from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _safe_number(value: object) -> float:
    numeric = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    if pd.isna(numeric):
        return 0.0
    return float(numeric)


def _leader_name(row: pd.Series) -> str | None:
    set_delta = _safe_number(row.get("sets_a")) - _safe_number(row.get("sets_b"))
    game_delta = _safe_number(row.get("games_a")) - _safe_number(row.get("games_b"))

    if set_delta > 0:
        return row.get("player_a_name")
    if set_delta < 0:
        return row.get("player_b_name")
    if game_delta > 0:
        return row.get("player_a_name")
    if game_delta < 0:
        return row.get("player_b_name")
    return None


def build_tournament_context(
    match_entities: pd.DataFrame,
    tournament_entities: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_tournament_context_start",
            message="Building tournament context analytics.",
            payload={
                "match_rows": int(match_entities.shape[0]),
                "tournament_rows": int(tournament_entities.shape[0]),
            },
        )

    tournament_context = (
        match_entities.groupby(
            ["tournament_id", "tour", "surface", "round"], as_index=False
        )
        .agg(
            live_match_count=("match_id", "count"),
            point_resolution_match_count=("resolution_available_point", "sum"),
            game_resolution_match_count=("resolution_available_game", "sum"),
        )
        .merge(
            tournament_entities[
                ["tournament_id", "tournament_name", "canonical_tournament_slug", "is_live"]
            ],
            on="tournament_id",
            how="left",
        )
    )

    tournament_context["point_resolution_share"] = np.where(
        tournament_context["live_match_count"] > 0,
        tournament_context["point_resolution_match_count"]
        / tournament_context["live_match_count"],
        np.nan,
    ).round(3)
    tournament_context["game_resolution_share"] = np.where(
        tournament_context["live_match_count"] > 0,
        tournament_context["game_resolution_match_count"]
        / tournament_context["live_match_count"],
        np.nan,
    ).round(3)

    tournament_context = tournament_context[
        [
            "tournament_id",
            "tournament_name",
            "canonical_tournament_slug",
            "tour",
            "surface",
            "round",
            "is_live",
            "live_match_count",
            "point_resolution_match_count",
            "game_resolution_match_count",
            "point_resolution_share",
            "game_resolution_share",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_tournament_context_finish",
            message="Tournament context analytics built.",
            payload={"output_rows": int(tournament_context.shape[0])},
        )

    return tournament_context


def build_live_context_summary(
    live_match_state: pd.DataFrame,
    match_entities: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_live_context_summary_start",
            message="Building live match context summaries.",
            payload={
                "live_match_rows": int(live_match_state.shape[0]),
            },
        )

    resolution_context = match_entities[
        [
            "match_id",
            "resolution_available_match_snapshot",
            "resolution_available_game",
            "resolution_available_point",
        ]
    ].copy()

    live_context = live_match_state.merge(
        resolution_context,
        on="match_id",
        how="left",
    )

    live_context["set_delta"] = (
        pd.to_numeric(live_context["sets_a"], errors="coerce").fillna(0)
        - pd.to_numeric(live_context["sets_b"], errors="coerce").fillna(0)
    )
    live_context["game_delta"] = (
        pd.to_numeric(live_context["games_a"], errors="coerce").fillna(0)
        - pd.to_numeric(live_context["games_b"], errors="coerce").fillna(0)
    )
    live_context["leader_name"] = live_context.apply(_leader_name, axis=1)
    live_context["is_level"] = (
        (live_context["set_delta"] == 0) & (live_context["game_delta"] == 0)
    )
    live_context["pressure_score_visible"] = (
        live_context["latest_point_score_state"]
        .fillna("")
        .astype(str)
        .str.contains("40")
    ) | (
        live_context["latest_game_score_state"]
        .fillna("")
        .astype(str)
        .str.contains("40")
    )

    live_context["context_priority"] = np.select(
        [
            live_context["pressure_score_visible"],
            live_context["resolution_available_point"] == True,  # noqa: E712
            live_context["resolution_available_game"] == True,  # noqa: E712
        ],
        [
            "critical",
            "high",
            "medium",
        ],
        default="baseline",
    )

    live_context = live_context[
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
            "leader_name",
            "set_delta",
            "game_delta",
            "is_level",
            "pressure_score_visible",
            "resolution_available_match_snapshot",
            "resolution_available_game",
            "resolution_available_point",
            "context_priority",
            "quality_flag_count",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_live_context_summary_finish",
            message="Live match context summaries built.",
            payload={"output_rows": int(live_context.shape[0])},
        )

    return live_context
