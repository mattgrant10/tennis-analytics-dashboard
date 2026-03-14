from tennis_analytics.data_processing.normalizers import build_metric_input, normalize_live_match


def test_normalize_live_match_cleans_numeric_fields() -> None:
    raw = {
        "match_id": "m-test",
        "tournament_id": "t-test",
        "tournament_name": "Test Open",
        "surface": "Clay",
        "player_a_id": "pa",
        "player_a_name": "A",
        "player_a_ranking": "12",
        "player_b_id": "pb",
        "player_b_name": "B",
        "player_b_ranking": "25",
        "score_display": "6-4 1-0",
        "set_score": ["6-4", "1-0"],
        "stats": {"player_a_aces": "7", "player_b_double_faults": "N/A"},
    }
    match = normalize_live_match(raw)
    metric_input = build_metric_input(match)

    assert match.player_a.ranking == 12
    assert match.stats["player_a_aces"] == 7
    assert match.stats["player_b_double_faults"] is None
    assert metric_input.match_id == "m-test"
