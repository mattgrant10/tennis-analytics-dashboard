from __future__ import annotations

import pandas as pd
from dash import html

from dashboard.components.scorecard import (
    build_match_scorecards,
    build_tournament_scorecards,
)
from dashboard.components.stat_panel import (
    build_dataframe_panel,
    build_metric_strip,
)


def render_home_view(
    tournament_scorecards: pd.DataFrame,
    live_scorecards: pd.DataFrame,
    compute_backend_status: pd.DataFrame,
):
    live_match_count = int(live_scorecards.shape[0]) if live_scorecards is not None else 0
    tournament_count = (
        int(tournament_scorecards["tournament_id"].nunique())
        if tournament_scorecards is not None and not tournament_scorecards.empty
        else 0
    )
    point_coverage_share = (
        float(tournament_scorecards["point_resolution_share"].mean())
        if tournament_scorecards is not None
        and not tournament_scorecards.empty
        and "point_resolution_share" in tournament_scorecards.columns
        else None
    )
    available_backends = (
        int(compute_backend_status["available"].sum())
        if compute_backend_status is not None and not compute_backend_status.empty
        else 0
    )

    metrics = build_metric_strip(
        [
            ("Live matches", live_match_count),
            ("Live tournaments", tournament_count),
            (
                "Avg point coverage",
                f"{point_coverage_share:.1%}" if point_coverage_share is not None else "—",
            ),
            ("Available compute backends", available_backends),
        ]
    )

    return html.Div(
        [
            metrics,
            html.Div(
                "Tournament overview",
                style={"fontSize": "22px", "fontWeight": "700", "marginBottom": "10px"},
            ),
            build_tournament_scorecards(tournament_scorecards, max_cards=6),
            html.Div(
                "Live match overview",
                style={
                    "fontSize": "22px",
                    "fontWeight": "700",
                    "marginTop": "20px",
                    "marginBottom": "10px",
                },
            ),
            build_match_scorecards(live_scorecards, max_cards=6),
            html.Div(style={"height": "16px"}),
            build_dataframe_panel(
                "Compute backend status",
                compute_backend_status,
                panel_id="home-compute-backend-status",
                subtitle="Configured and available compute execution paths.",
                height="260px",
            ),
        ],
        style={"paddingBottom": "24px"},
    )