"""Tournament view for scorecards and live-context drill-down."""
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
from dashboard.theme import SECTION_TITLE_STYLE, SERIES, COLORS
from tennis_analytics.visualizations.theme import apply_terminal_theme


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
            marker_color=SERIES["player_b"],
        )
        figure.add_bar(
            x=labels,
            y=filtered_live_context["set_delta"],
            name="Set delta (A-B)",
            marker_color=SERIES["player_a"],
        )
    figure.update_layout(
        barmode="group",
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Match",
        yaxis_title="Delta",
    )
    figure.add_hline(y=0.0, line_color=COLORS["border"])
    apply_terminal_theme(figure)

    return html.Div(
        [
            metrics,
            html.Div(
                "Tournament cards",
                style=SECTION_TITLE_STYLE,
            ),
            build_tournament_scorecards(filtered_tournament_scorecards, max_cards=4),
            html.Div(
                "Match cards",
                style={
                    **SECTION_TITLE_STYLE,
                    "marginTop": "18px",
                },
            ),
            build_match_scorecards(filtered_live_scorecards, max_cards=8),
            build_figure_panel(
                "Tournament match deltas",
                figure,
                graph_id="tournament-match-delta-figure",
                subtitle="Set and game deltas across the tournament-filtered live matches.",
                height=340,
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
