from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import html

from dashboard.components.stat_panel import (
    build_dataframe_panel,
    build_figure_panel,
    build_metric_strip,
)
from dashboard.theme import COLORS, SERIES
from tennis_analytics.visualizations.theme import apply_terminal_theme


def _filter_match(df: pd.DataFrame, match_id: str | None) -> pd.DataFrame:
    if df is None or df.empty or not match_id:
        return pd.DataFrame(columns=df.columns if df is not None else [])
    if "match_id" not in df.columns:
        return pd.DataFrame(columns=df.columns)
    return df[df["match_id"] == match_id].copy()


def render_historical_view(
    *,
    selected_match_id: str | None,
    live_context_summary: pd.DataFrame,
    form_trend_table: pd.DataFrame,
    surface_trend_table: pd.DataFrame,
    historical_timeline_table: pd.DataFrame,
    historical_comparison_summary: pd.DataFrame,
):
    if not selected_match_id:
        return html.Div(
            "Select a match to open the historical view.",
            style={"padding": "16px", "color": COLORS["text_secondary"]},
        )

    selected_live_context = _filter_match(live_context_summary, selected_match_id)
    selected_historical_comparison = _filter_match(
        historical_comparison_summary, selected_match_id
    )

    if selected_live_context.empty:
        return html.Div(
            "No live match context is available for the selected match.",
            style={"padding": "16px", "color": COLORS["text_secondary"]},
        )

    match_row = selected_live_context.iloc[0]
    player_ids = [match_row["player_a_id"], match_row["player_b_id"]]

    filtered_form = form_trend_table[
        form_trend_table["player_id"].isin(player_ids)
    ].copy()
    filtered_surface = surface_trend_table[
        surface_trend_table["player_id"].isin(player_ids)
    ].copy()
    filtered_timeline = historical_timeline_table[
        historical_timeline_table["player_id"].isin(player_ids)
    ].copy()

    metrics = []
    if not selected_historical_comparison.empty:
        comp = selected_historical_comparison.iloc[0]
        metrics = [
            ("Form edge A-B", comp.get("form_edge_a_minus_b")),
            ("Surface edge A-B", comp.get("surface_edge_a_minus_b")),
            ("H2H edge A-B", comp.get("h2h_edge_a_minus_b")),
            ("H2H matches", comp.get("matches_played")),
        ]

    win_rate_figure = go.Figure()
    for idx, (player_name, group) in enumerate(filtered_timeline.groupby("player_name")):
        color = SERIES["player_a"] if idx == 0 else SERIES["player_b"]
        win_rate_figure.add_scatter(
            x=group["match_index"],
            y=group["rolling_win_rate_3"],
            mode="lines+markers",
            name=str(player_name),
            line={"color": color},
            marker={"color": color},
        )
    win_rate_figure.update_layout(
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Historical match index",
        yaxis_title="Rolling win rate (3-match window)",
    )
    apply_terminal_theme(win_rate_figure)

    serve_trend_figure = go.Figure()
    for idx, (player_name, group) in enumerate(filtered_timeline.groupby("player_name")):
        color = SERIES["player_a"] if idx == 0 else SERIES["player_b"]
        serve_trend_figure.add_scatter(
            x=group["match_index"],
            y=group["rolling_first_serve_pct_3"],
            mode="lines+markers",
            name=str(player_name),
            line={"color": color},
            marker={"color": color},
        )
    serve_trend_figure.update_layout(
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Historical match index",
        yaxis_title="Rolling first-serve % (3-match window)",
    )
    apply_terminal_theme(serve_trend_figure)

    return html.Div(
        [
            build_metric_strip(metrics) if metrics else html.Div(),
            build_figure_panel(
                "Rolling win-rate trend",
                win_rate_figure,
                graph_id=f"historical-win-rate-{selected_match_id}",
                subtitle="3-match rolling win-rate trend for the selected players.",
                height=340,
            ),
            build_figure_panel(
                "Rolling first-serve trend",
                serve_trend_figure,
                graph_id=f"historical-serve-trend-{selected_match_id}",
                subtitle="3-match rolling first-serve trend for the selected players.",
                height=340,
            ),
            build_dataframe_panel(
                "Form trend table",
                filtered_form,
                panel_id=f"historical-form-table-{selected_match_id}",
                subtitle="Recent-form summary for the selected players.",
                height="220px",
            ),
            build_dataframe_panel(
                "Surface trend table",
                filtered_surface,
                panel_id=f"historical-surface-table-{selected_match_id}",
                subtitle="Surface-specific summaries for the selected players.",
                height="220px",
            ),
            build_dataframe_panel(
                "Historical timeline table",
                filtered_timeline,
                panel_id=f"historical-timeline-table-{selected_match_id}",
                subtitle="Underlying historical timeline rows used by the trend charts.",
                height="260px",
            ),
        ],
        style={"paddingBottom": "24px"},
    )
