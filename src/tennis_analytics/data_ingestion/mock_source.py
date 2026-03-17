from __future__ import annotations

from typing import Any

import pandas as pd

from tennis_analytics.data_ingestion.base import TennisDataSource
from tennis_analytics.data_ingestion.contracts import (
    IngestionResult,
    SourceCategory,
    SourceRequest,
)
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _point_rows(
    match_id: str,
    player_a: str,
    player_b: str,
    events: list[dict[str, object]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for point_id, event in enumerate(events, start=1):
        server = player_a if event["server"] == "A" else player_b
        winner = player_a if event["winner"] == "A" else player_b
        returner = player_b if server == player_a else player_a

        rows.append(
            {
                "match_id": match_id,
                "point_id": point_id,
                "server": server,
                "returner": returner,
                "winner": winner,
                "server_won_point": int(server == winner),
                "first_serve_in": int(event["first_serve_in"]),
                "is_ace": int(event["is_ace"]),
                "is_double_fault": int(event["is_double_fault"]),
                "break_point_server": int(event["break_point_server"]),
                "break_point_saved_by_server": int(event["break_point_saved_by_server"]),
                "set_no": int(event["set_no"]),
                "game_no": int(event["game_no"]),
                "score_state": str(event["score_state"]),
            }
        )
    return rows


class MockTennisDataSource(TennisDataSource):
    provider_name = "mock"
    supported_categories = tuple(SourceCategory)

    def fetch(
        self,
        request: SourceRequest,
        diagnostics: DiagnosticsCollector,
    ) -> IngestionResult:
        diagnostics.emit_event(
            stage="ingestion",
            operation="mock_provider_start",
            message="Mock ingestion provider started.",
            payload={
                "request_id": request.request_id,
                "tours": list(request.tours),
                "resolutions": [item.value for item in request.resolutions],
                "categories": [item.value for item in request.categories],
                "malformed_variant": self.settings.malformed_variant,
            },
        )

        raw_tables = self._build_tables()
        raw_tables = self._filter_by_tour(raw_tables, request.tours)
        raw_tables = self._apply_malformed_variant(raw_tables)

        category_map = {
            "raw_players": SourceCategory.PLAYER_CONTEXT,
            "raw_tournaments": SourceCategory.TOURNAMENT_METADATA,
            "raw_live_matches": SourceCategory.LIVE_MATCH_STATE,
            "raw_game_states": SourceCategory.LIVE_MATCH_STATE,
            "raw_point_events": SourceCategory.LIVE_MATCH_STATE,
            "raw_historical_player_matches": SourceCategory.HISTORICAL_MATCH_DATA,
            "raw_head_to_head": SourceCategory.ANALYTICAL_SUPPORT_DATA,
        }

        issues = []
        tables: dict[str, pd.DataFrame] = {}

        for table_name, category in category_map.items():
            if category not in request.categories:
                continue

            notes = (
                f"provider={self.provider_name} | "
                f"category={category.value} | "
                f"malformed_variant={self.settings.malformed_variant}"
            )
            tables[table_name] = self._validate_and_capture(
                table_name=table_name,
                category=category,
                raw_obj=raw_tables[table_name],
                diagnostics=diagnostics,
                issues=issues,
                notes=notes,
            )

        result = IngestionResult(
            provider_name=self.provider_name,
            request=request,
            tables=tables,
            issues=issues,
            metadata={
                "provider_name": self.provider_name,
                "request_id": request.request_id,
                "requested_tours": list(request.tours),
                "requested_resolutions": [item.value for item in request.resolutions],
                "requested_categories": [item.value for item in request.categories],
                "returned_tables": list(tables.keys()),
                "error_count": sum(item.severity.value == "error" for item in issues),
                "warning_count": sum(item.severity.value == "warning" for item in issues),
                "malformed_variant": self.settings.malformed_variant,
                "latency_ms": self.settings.latency_ms,
            },
        )
        self._emit_fetch_summary(request=request, result=result, diagnostics=diagnostics)
        return result

    def _build_tables(self) -> dict[str, pd.DataFrame]:
        players = pd.DataFrame(
            [
                {
                    "player_id": "atp_novak_djokovic",
                    "player_name": "Novak Djokovic",
                    "tour": "ATP",
                    "ranking": 1,
                    "handedness": "R",
                },
                {
                    "player_id": "atp_carlos_alcaraz",
                    "player_name": "Carlos Alcaraz",
                    "tour": "ATP",
                    "ranking": 2,
                    "handedness": "R",
                },
                {
                    "player_id": "wta_iga_swiatek",
                    "player_name": "Iga Swiatek",
                    "tour": "WTA",
                    "ranking": 1,
                    "handedness": "R",
                },
                {
                    "player_id": "wta_coco_gauff",
                    "player_name": "Coco Gauff",
                    "tour": "WTA",
                    "ranking": 3,
                    "handedness": "R",
                },
            ]
        )

        tournaments = pd.DataFrame(
            [
                {
                    "tournament_id": "iw_atp_2026",
                    "tournament_name": "Indian Wells Masters",
                    "tour": "ATP",
                    "surface": "hard",
                    "round": "QF",
                    "is_live": True,
                },
                {
                    "tournament_id": "iw_wta_2026",
                    "tournament_name": "Indian Wells WTA 1000",
                    "tour": "WTA",
                    "surface": "hard",
                    "round": "QF",
                    "is_live": True,
                },
            ]
        )

        live_matches = pd.DataFrame(
            [
                {
                    "match_id": "m_atp_001",
                    "tournament_id": "iw_atp_2026",
                    "tour": "ATP",
                    "surface": "hard",
                    "round": "QF",
                    "player_a_id": "atp_novak_djokovic",
                    "player_b_id": "atp_carlos_alcaraz",
                    "sets_a": 1,
                    "sets_b": 0,
                    "games_a": 4,
                    "games_b": 3,
                    "set_score": "6-4, 4-3",
                    "game_score": "30-15",
                    "status": "LIVE",
                },
                {
                    "match_id": "m_wta_001",
                    "tournament_id": "iw_wta_2026",
                    "tour": "WTA",
                    "surface": "hard",
                    "round": "QF",
                    "player_a_id": "wta_iga_swiatek",
                    "player_b_id": "wta_coco_gauff",
                    "sets_a": 0,
                    "sets_b": 1,
                    "games_a": 2,
                    "games_b": 5,
                    "set_score": "3-6, 2-5",
                    "game_score": "15-30",
                    "status": "LIVE",
                },
            ]
        )

        atp_events = [
            {"server": "A", "winner": "A", "first_serve_in": 1, "is_ace": 1, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "15-0"},
            {"server": "A", "winner": "B", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "15-15"},
            {"server": "A", "winner": "A", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "30-15"},
            {"server": "A", "winner": "A", "first_serve_in": 0, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "40-15"},
            {"server": "B", "winner": "B", "first_serve_in": 1, "is_ace": 1, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "15-0"},
            {"server": "B", "winner": "A", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "15-15"},
            {"server": "B", "winner": "A", "first_serve_in": 0, "is_ace": 0, "is_double_fault": 1, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "15-30"},
            {"server": "B", "winner": "B", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 1, "break_point_saved_by_server": 1, "set_no": 2, "game_no": 9, "score_state": "30-30"},
            {"server": "B", "winner": "A", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 1, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "30-40"},
            {"server": "B", "winner": "A", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 1, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "GAME"},
        ]

        wta_events = [
            {"server": "A", "winner": "B", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "0-15"},
            {"server": "A", "winner": "A", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "15-15"},
            {"server": "A", "winner": "B", "first_serve_in": 0, "is_ace": 0, "is_double_fault": 1, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "15-30"},
            {"server": "A", "winner": "B", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 1, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "15-40"},
            {"server": "A", "winner": "B", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 1, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 8, "score_state": "GAME"},
            {"server": "B", "winner": "B", "first_serve_in": 1, "is_ace": 1, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "15-0"},
            {"server": "B", "winner": "A", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "15-15"},
            {"server": "B", "winner": "B", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "30-15"},
            {"server": "B", "winner": "B", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "40-15"},
            {"server": "B", "winner": "B", "first_serve_in": 1, "is_ace": 0, "is_double_fault": 0, "break_point_server": 0, "break_point_saved_by_server": 0, "set_no": 2, "game_no": 9, "score_state": "GAME"},
        ]

        point_events = pd.DataFrame(
            _point_rows(
                "m_atp_001",
                "atp_novak_djokovic",
                "atp_carlos_alcaraz",
                atp_events,
            )
            + _point_rows(
                "m_wta_001",
                "wta_iga_swiatek",
                "wta_coco_gauff",
                wta_events,
            )
        )

        game_states = (
            point_events.sort_values(["match_id", "set_no", "game_no", "point_id"])
            .groupby(["match_id", "set_no", "game_no"], as_index=False)
            .agg(
                server=("server", "last"),
                returner=("returner", "last"),
                points_in_game=("point_id", "count"),
                server_points_won=("server_won_point", "sum"),
                aces=("is_ace", "sum"),
                double_faults=("is_double_fault", "sum"),
                break_points_faced=("break_point_server", "sum"),
                break_points_saved=("break_point_saved_by_server", "sum"),
                last_score_state=("score_state", "last"),
            )
        )

        historical_player_matches = pd.DataFrame(
            [
                {"match_date": "2026-03-01", "player_id": "atp_novak_djokovic", "opponent_id": "atp_carlos_alcaraz", "tour": "ATP", "surface": "Hard", "won": 1, "aces": 8, "double_faults": 2, "first_serve_pct": 0.66},
                {"match_date": "2026-02-24", "player_id": "atp_novak_djokovic", "opponent_id": "atp_daniil_medvedev", "tour": "ATP", "surface": "Hard", "won": 1, "aces": 10, "double_faults": 1, "first_serve_pct": 0.69},
                {"match_date": "2026-02-18", "player_id": "atp_carlos_alcaraz", "opponent_id": "atp_jannik_sinner", "tour": "ATP", "surface": "Hard", "won": 1, "aces": 5, "double_faults": 3, "first_serve_pct": 0.64},
                {"match_date": "2026-02-10", "player_id": "atp_carlos_alcaraz", "opponent_id": "atp_alexander_zverev", "tour": "ATP", "surface": "Clay", "won": 1, "aces": 7, "double_faults": 2, "first_serve_pct": 0.63},
                {"match_date": "2026-03-02", "player_id": "wta_iga_swiatek", "opponent_id": "wta_jessica_pegula", "tour": "WTA", "surface": "Hard", "won": 1, "aces": 4, "double_faults": 1, "first_serve_pct": 0.68},
                {"match_date": "2026-02-26", "player_id": "wta_iga_swiatek", "opponent_id": "wta_aryna_sabalenka", "tour": "WTA", "surface": "Hard", "won": 0, "aces": 2, "double_faults": 3, "first_serve_pct": 0.61},
                {"match_date": "2026-03-03", "player_id": "wta_coco_gauff", "opponent_id": "wta_jelena_ostapenko", "tour": "WTA", "surface": "Hard", "won": 1, "aces": 6, "double_faults": 4, "first_serve_pct": 0.62},
                {"match_date": "2026-02-20", "player_id": "wta_coco_gauff", "opponent_id": "wta_ons_jabeur", "tour": "WTA", "surface": "Hard", "won": 1, "aces": 5, "double_faults": 2, "first_serve_pct": 0.65},
            ]
        )

        head_to_head = pd.DataFrame(
            [
                {
                    "tour": "ATP",
                    "player_left_id": "atp_novak_djokovic",
                    "player_right_id": "atp_carlos_alcaraz",
                    "matches_played": 7,
                    "player_left_wins": 4,
                    "player_right_wins": 3,
                    "surface_focus": "Hard",
                },
                {
                    "tour": "WTA",
                    "player_left_id": "wta_iga_swiatek",
                    "player_right_id": "wta_coco_gauff",
                    "matches_played": 12,
                    "player_left_wins": 10,
                    "player_right_wins": 2,
                    "surface_focus": "Hard",
                },
            ]
        )

        return {
            "raw_players": players,
            "raw_tournaments": tournaments,
            "raw_live_matches": live_matches,
            "raw_game_states": game_states,
            "raw_point_events": point_events,
            "raw_historical_player_matches": historical_player_matches,
            "raw_head_to_head": head_to_head,
        }

    def _filter_by_tour(
        self,
        tables: dict[str, pd.DataFrame],
        tours: tuple[str, ...],
    ) -> dict[str, pd.DataFrame]:
        allowed = {tour.upper() for tour in tours}

        filtered = {key: value.copy() for key, value in tables.items()}

        filtered["raw_players"] = filtered["raw_players"][
            filtered["raw_players"]["tour"].str.upper().isin(allowed)
        ].reset_index(drop=True)

        filtered["raw_tournaments"] = filtered["raw_tournaments"][
            filtered["raw_tournaments"]["tour"].str.upper().isin(allowed)
        ].reset_index(drop=True)

        filtered["raw_live_matches"] = filtered["raw_live_matches"][
            filtered["raw_live_matches"]["tour"].str.upper().isin(allowed)
        ].reset_index(drop=True)

        allowed_match_ids = set(filtered["raw_live_matches"]["match_id"].tolist())

        filtered["raw_point_events"] = filtered["raw_point_events"][
            filtered["raw_point_events"]["match_id"].isin(allowed_match_ids)
        ].reset_index(drop=True)

        filtered["raw_game_states"] = filtered["raw_game_states"][
            filtered["raw_game_states"]["match_id"].isin(allowed_match_ids)
        ].reset_index(drop=True)

        filtered["raw_historical_player_matches"] = filtered["raw_historical_player_matches"][
            filtered["raw_historical_player_matches"]["tour"].str.upper().isin(allowed)
        ].reset_index(drop=True)

        filtered["raw_head_to_head"] = filtered["raw_head_to_head"][
            filtered["raw_head_to_head"]["tour"].str.upper().isin(allowed)
        ].reset_index(drop=True)

        return filtered

    def _apply_malformed_variant(
        self,
        tables: dict[str, pd.DataFrame],
    ) -> dict[str, pd.DataFrame]:
        variant = str(self.settings.malformed_variant or "none").strip().lower()
        mutated = {key: value.copy() for key, value in tables.items()}

        if variant == "none":
            return mutated

        if variant == "missing_player_tour":
            mutated["raw_players"] = mutated["raw_players"].drop(columns=["tour"])
            return mutated

        if variant == "null_live_scores":
            mutated["raw_live_matches"].loc[:, "set_score"] = None
            mutated["raw_live_matches"].loc[:, "game_score"] = None
            return mutated

        if variant == "bad_point_flags":
            mutated["raw_point_events"].loc[0, "server_won_point"] = 2
            mutated["raw_point_events"].loc[1, "first_serve_in"] = 7
            return mutated

        if variant == "empty_historical":
            mutated["raw_historical_player_matches"] = mutated[
                "raw_historical_player_matches"
            ].iloc[0:0].copy()
            return mutated

        return mutated