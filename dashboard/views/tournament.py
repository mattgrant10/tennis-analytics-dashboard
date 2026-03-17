"""Placeholder tournament view for future view decomposition."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import html

from dashboard.components.scorecard import (
    build_match_scorecards,
    build_tournament_scorecards,
)
from dashboard.components.stat_panel import (
    build_dataframe_panel,
    build_figure_panel,
    build_metric_strip,
)


def render_tournament_view(
    *,
    selected_tour: str | None,
    selected_tournament_id: str | None,
    tournament_scorecards: pd.DataFrame,
    live_scorecards: pd.DataFrame,
    live_context_summary: pd.DataFrame,
):
    filtered_tournament_scorecards = tournament_scorecards.copy()
    filtered_live_scorecards = live_scorecards.copy()
    filtered_live_context = live_context_summary.copy()

    if selected_tour:
        if "tour" in filtered_tournament_scorecards.columns:
            filtered_tournament_scorecards = filtered_tournament_scorecards[
                filtered_tournament_scorecards["tour"] == selected_tour
            ].copy()
        if "tour" in filtered_live_scorecards.columns:
            filtered_live_scorecards = filtered_live_scorecards[
                filtered_live_scorecards["tour"] == selected_tour
            ].copy()
        if "tour" in filtered_live_context.columns:
            filtered_live_context = filtered_live_context[
                filtered_live_context["tour"] == selected_tour
            ].copy()

    if selected_tournament_id:
        if "tournament_id" in filtered_tournament_scorecards.columns:
            filtered_tournament_scorecards = filtered_tournament_scorecards[
                filtered_tournament_scorecards["tournament_id"] == selected_tournament_id
            ].copy()
        if "tournament_id" in filtered_live_scorecards.columns:
            filtered_live_scorecards = filtered_live_scorecards[
                filtered_live_scorecards["tournament_id"] == selected_tournament_id
            ].copy()
        if "tournament_id" in filtered_live_context.columns:
            filtered_live_context = filtered_live_context[
                filtered_live_context["tournament_id"] == selected_tournament_id
            ].copy()

    metrics = build_metric_strip(
        [
            ("Tournament rows", int(filtered_tournament_scorecards.shape[0])),
            ("Live matches", int(filtered_live_scorecards.shape[0])),
            (
                "Avg point coverage",
                (
                    f"{float(filtered_tournament_scorecards['point_resolution_share'].mean()):.1%}"
                    if not filtered_tournament_scorecards.empty
                    else "—"
                ),
            ),
            (
                "Avg game coverage",
                (
                    f"{float(filtered_tournament_scorecards['game_resolution_share'].mean()):.1%}"
                    if not filtered_tournament_scorecards.empty
                    else "—"
                ),
            ),
        ]
    )

    figure = go.Figure()
    if not filtered_live_context.empty:
        labels = (
            filtered_live_context["player_a_name"]
            + " vs "
            + filtered_live_context["player_b_name"]
        )
        figure.add_bar(
            x=labels,
            y=filtered_live_context["game_delta"],
            name="Game delta (A-B)",
        )
        figure.add_bar(
            x=labels,
            y=filtered_live_context["set_delta"],
            name="Set delta (A-B)",
        )
    figure.update_layout(
        template="plotly_white",
        barmode="group",
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Match",
        yaxis_title="Delta",
    )
    figure.add_hline(y=0.0)

    return html.Div(
        [
            metrics,
            html.Div(
                "Tournament cards",
                style={"fontSize": "22px", "fontWeight": "700", "marginBottom": "10px"},
            ),
            build_tournament_scorecards(filtered_tournament_scorecards, max_cards=4),
            html.Div(
                "Match cards",
                style={
                    "fontSize": "22px",
                    "fontWeight": "700",
                    "marginTop": "18px",
                    "marginBottom": "10px",
                },
            ),
            build_match_scorecards(filtered_live_scorecards, max_cards=8),
            build_figure_panel(
                "Tournament match deltas",
                figure,
                graph_id="tournament-match-delta-figure",
                subtitle="Set and game deltas across the tournament-filtered live matches.",
            ),
            build_dataframe_panel(
                "Tournament live context table",
                filtered_live_context,
                panel_id="tournament-live-context-table",
                subtitle="Tournament-filtered live context table.",
                height="300px",
            ),
        ],
        style={"paddingBottom": "24px"},
    )