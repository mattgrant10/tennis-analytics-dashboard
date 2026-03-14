from tennis_analytics.analytics.metrics import momentum_summary, pressure_summary, service_return_summary
from tennis_analytics.data_processing.normalizers import build_metric_input, normalize_live_match


def _sample_match():
    raw = {
        "match_id": "m-analytics",
        "tournament_id": "t-analytics",
        "tournament_name": "Analytics Open",
        "surface": "Hard",
        "player_a_id": "pa",
        "player_a_name": "A",
        "player_a_ranking": 5,
        "player_b_id": "pb",
        "player_b_name": "B",
        "player_b_ranking": 11,
        "score_display": "4-4",
        "stats": {
            "player_a_break_points_won": 2,
            "player_a_break_points_total": 4,
            "player_b_break_points_won": 1,
            "player_b_break_points_total": 5,
            "player_a_first_serve_pct": 0.67,
            "player_b_first_serve_pct": 0.58,
        },
        "momentum_window": [1, 1, -1, 1],
    }
    return normalize_live_match(raw)


def test_service_and_pressure_metrics() -> None:
    match = _sample_match()
    service = service_return_summary(match)
    pressure = pressure_summary(match)
    momentum = momentum_summary(build_metric_input(match))

    assert service["pa"]["first_serve_pct"] == 0.67
    assert pressure["player_a_break_conversion"] == 0.5
    assert momentum["momentum_label"] == "player_a_up"
