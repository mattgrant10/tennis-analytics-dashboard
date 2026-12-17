from tennis_analytics.data_processing.normalizers import normalize_live_match
from tennis_analytics.models.ratings import surface_adjusted_elo
from tennis_analytics.models.win_probability import estimate_live_win_probability


def test_live_win_probability_available_with_rankings() -> None:
    raw = {
        "match_id": "m-model",
        "tournament_id": "t-model",
        "tournament_name": "Model Open",
        "surface": "Grass",
        "player_a_id": "pa",
        "player_a_name": "A",
        "player_a_ranking": 3,
        "player_b_id": "pb",
        "player_b_name": "B",
        "player_b_ranking": 18,
        "server_player_id": "pa",
        "break_point": True,
        "momentum_window": [1, 1, 1],
    }
    match = normalize_live_match(raw)
    result = estimate_live_win_probability(match)

    assert result.available is True
    assert result.value is not None
    assert 0.0 < result.value < 1.0


def test_surface_adjusted_elo_handles_missing_input() -> None:
    result = surface_adjusted_elo("pa", None, 25.0)
    assert result.available is False
    assert result.rating is None


def test_large_negative_rank_gap_does_not_overflow():
    from types import SimpleNamespace as Record

    match = Record(
        player_a=Record(ranking=6000),
        player_b=Record(ranking=1),
        live_state=Record(momentum_window=[], break_point=False),
    )
    assert estimate_live_win_probability(match).value == 0.0
