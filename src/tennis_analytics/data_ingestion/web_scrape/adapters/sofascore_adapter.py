from __future__ import annotations

import pandas as pd

from tennis_analytics.data_ingestion.validators import expected_columns_for
from tennis_analytics.data_ingestion.web_scrape.discovery import discover_sofascore_targets
from tennis_analytics.data_ingestion.web_scrape.parsers.sofascore_tennis import (
    parse_match_page,
    parse_player_page,
    parse_tournament_page,
)


class SofascoreTennisAdapter:
    adapter_name = "sofascore_tennis"

    def __init__(self, settings) -> None:
        self.settings = settings

    @staticmethod
    def _tour_allowed(row_tour: str | None, requested_tours: tuple[str, ...]) -> bool:
        if not row_tour:
            return True
        return row_tour.upper() in {tour.upper() for tour in requested_tours}

    @staticmethod
    def _rows_to_frame(table_name: str, rows: list[dict[str, object]]) -> pd.DataFrame:
        expected = expected_columns_for(table_name)
        if not rows:
            return pd.DataFrame(columns=expected)

        frame = pd.DataFrame(rows)
        for column in expected:
            if column not in frame.columns:
                frame[column] = None
        return frame.reindex(columns=expected)

    @staticmethod
    def _dedupe(df: pd.DataFrame, subset: list[str]) -> pd.DataFrame:
        valid_subset = [column for column in subset if column in df.columns]
        if not valid_subset or df.empty:
            return df
        return df.drop_duplicates(subset=valid_subset).reset_index(drop=True)

    def collect_tables(self, client, request, diagnostics=None) -> tuple[dict[str, pd.DataFrame], dict[str, object]]:
        discovered = discover_sofascore_targets(
            client=client,
            settings=self.settings,
            request=request,
            diagnostics=diagnostics,
        )

        tournament_rows: list[dict[str, object]] = []
        player_rows: list[dict[str, object]] = []
        match_rows: list[dict[str, object]] = []
        historical_rows: list[dict[str, object]] = []
        game_state_rows: list[dict[str, object]] = []
        point_event_rows: list[dict[str, object]] = []
        head_to_head_rows: list[dict[str, object]] = []

        for target in discovered["tournament"]:
            response = client.fetch_text(target.url)
            row = parse_tournament_page(response.text or "", target.url)
            if row and self._tour_allowed(str(row.get("tour") or ""), request.tours):
                tournament_rows.append(row)

        for target in discovered["player"]:
            response = client.fetch_text(target.url)
            parsed = parse_player_page(response.text or "", target.url)
            player_row = parsed["player_row"]
            if self._tour_allowed(str(player_row.get("tour") or ""), request.tours):
                player_rows.append(player_row)
                historical_rows.extend(parsed["historical_rows"])

        for target in discovered["match"]:
            response = client.fetch_text(target.url)
            parsed = parse_match_page(response.text or "", target.url)
            live_match_row = parsed["live_match_row"]
            if self._tour_allowed(str(live_match_row.get("tour") or ""), request.tours):
                match_rows.append(live_match_row)
                game_state_rows.extend(parsed["game_state_rows"])
                point_event_rows.extend(parsed["point_event_rows"])
                head_to_head_rows.extend(parsed["head_to_head_rows"])

        tables = {
            "raw_players": self._dedupe(
                self._rows_to_frame("raw_players", player_rows),
                subset=["player_id"],
            ),
            "raw_tournaments": self._dedupe(
                self._rows_to_frame("raw_tournaments", tournament_rows),
                subset=["tournament_id"],
            ),
            "raw_live_matches": self._dedupe(
                self._rows_to_frame("raw_live_matches", match_rows),
                subset=["match_id"],
            ),
            "raw_game_states": self._dedupe(
                self._rows_to_frame("raw_game_states", game_state_rows),
                subset=["match_id", "set_no", "game_no"],
            ),
            "raw_point_events": self._dedupe(
                self._rows_to_frame("raw_point_events", point_event_rows),
                subset=["match_id", "point_id"],
            ),
            "raw_historical_player_matches": self._dedupe(
                self._rows_to_frame("raw_historical_player_matches", historical_rows),
                subset=["player_id", "opponent_id", "match_date"],
            ),
            "raw_head_to_head": self._dedupe(
                self._rows_to_frame("raw_head_to_head", head_to_head_rows),
                subset=["player_left_id", "player_right_id", "surface_focus"],
            ),
        }

        metadata = {
            "adapter_name": self.adapter_name,
            "discovered_target_counts": {
                key: len(value) for key, value in discovered.items()
            },
            "returned_table_row_counts": {
                key: int(df.shape[0]) for key, df in tables.items()
            },
        }

        return tables, metadata