from __future__ import annotations

from pathlib import Path

from tennis_analytics.analytics.metrics import (
    live_match_context,
    momentum_summary,
    pressure_summary,
    service_return_summary,
)
from tennis_analytics.data_ingestion.factory import build_source
from tennis_analytics.data_processing.normalizers import build_metric_input, normalize_live_match
from tennis_analytics.models.win_probability import estimate_live_win_probability
from tennis_analytics.visualizations.builders import (
    build_live_scorecard,
    build_momentum_series,
    build_win_probability_card,
)


def load_dashboard_payload(repo_root: Path) -> dict[str, object]:
    source = build_source(repo_root)
    raw_live = source.fetch_live_match_state().payload
    matches = [normalize_live_match(item) for item in raw_live]

    match_payloads: list[dict[str, object]] = []
    for match in matches:
        metric_input = build_metric_input(match)
        win_prob = estimate_live_win_probability(match)
        match_payloads.append(
            {
                "match": match,
                "scorecard": build_live_scorecard(match),
                "live_context": live_match_context(match),
                "service_return": service_return_summary(match),
                "pressure": pressure_summary(match),
                "momentum": momentum_summary(metric_input),
                "momentum_series": build_momentum_series(metric_input),
                "win_probability": build_win_probability_card(win_prob),
            }
        )

    return {"matches": match_payloads}
