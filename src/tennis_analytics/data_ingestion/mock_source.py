from __future__ import annotations

from tennis_analytics.data_ingestion.base import IngestionDiagnostic, IngestionResult


class MockTennisSource:
    """Scaffold data source so the repository runs before live providers exist."""

    def fetch_live_match_state(self) -> IngestionResult:
        payload = [
            {
                "match_id": "m1",
                "tournament_id": "t1",
                "tournament_name": "Example Open",
                "surface": "Hard",
                "round_name": "Quarterfinal",
                "status": "live",
                "player_a_id": "p1",
                "player_a_name": "Player A",
                "player_a_ranking": 12,
                "player_b_id": "p2",
                "player_b_name": "Player B",
                "player_b_ranking": 18,
                "server_player_id": "p1",
                "score_display": "6-4 3-2",
                "set_score": ["6-4", "3-2"],
                "game_score": "30-15",
                "break_point": False,
                "tiebreak": False,
                "momentum_window": [1, 1, -1, 1, 1],
                "stats": {
                    "player_a_first_serve_pct": 0.64,
                    "player_b_first_serve_pct": 0.59,
                    "player_a_aces": 5,
                    "player_b_aces": 3,
                    "player_a_double_faults": 1,
                    "player_b_double_faults": 3,
                    "player_a_break_points_won": 2,
                    "player_a_break_points_total": 5,
                    "player_b_break_points_won": 1,
                    "player_b_break_points_total": 2,
                },
            }
        ]
        return IngestionResult(payload=payload)

    def fetch_tournament_metadata(self) -> IngestionResult:
        return IngestionResult(payload=[{"tournament_id": "t1", "name": "Example Open", "surface": "Hard"}])

    def fetch_player_context(self) -> IngestionResult:
        return IngestionResult(payload=[{"player_id": "p1", "name": "Player A"}, {"player_id": "p2", "name": "Player B"}])

    def fetch_historical_matches(self) -> IngestionResult:
        return IngestionResult(
            payload=[
                {
                    "match_id": "h1",
                    "winner_player_id": "p1",
                    "loser_player_id": "p2",
                    "surface": "Hard",
                    "completed": True,
                    "stats": {"duration_minutes": 108},
                }
            ]
        )

    def fetch_comparative_support(self) -> IngestionResult:
        return IngestionResult(
            payload={"head_to_head": {"p1_vs_p2": {"p1_wins": 3, "p2_wins": 2}}},
            diagnostics=[
                IngestionDiagnostic(
                    category="comparative_support",
                    message="Using scaffold mock comparative dataset.",
                    severity="info",
                )
            ],
        )
