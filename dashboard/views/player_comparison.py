from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import html

from dashboard.components.stat_panel import (
    build_dataframe_panel,
    build_figure_panel,
    build_metric_strip,
)


def _filter_match(df: pd.DataFrame, match_id: str | None) -> pd.DataFrame:
    if df is None or df.empty or not match_id:
        return pd.DataFrame(columns=df.columns if df is not None else [])
    if "match_id" not in df.columns:
        return pd.DataFrame(columns=df.columns)
    return df[df["match_id"] == match_id].copy()


def _build_edge_figure(comparison_matrix: pd.DataFrame):
    figure = go.Figure()
    if not comparison_matrix.empty:
        figure.add_bar(
            x=comparison_matrix["metric_name"],
            y=comparison_matrix["edge_to_player_a"],
            name="Edge to player A",
        )
    figure.update_layout(
        template="plotly_white",
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Metric",
        yaxis_title="Edge to player A",
        showlegend=False,
    )
    figure.add_hline(y=0.0)
    return figure


def render_player_comparison_view(
    *,
    selected_match_id: str | None,
    comparison_matrix: pd.DataFrame,
    style_matchup_summary: pd.DataFrame,
    head_to_head_display: pd.DataFrame,
):
    if not selected_match_id:
        return html.Div(
            "Select a match to open player comparison.",
            style={"padding": "16px", "color": "#475569"},
        )

    selected_comparison = _filter_match(comparison_matrix, selected_match_id)
    selected_style = _filter_match(style_matchup_summary, selected_match_id)

    selected_h2h = pd.DataFrame(columns=head_to_head_display.columns)
    if not selected_style.empty and not head_to_head_display.empty:
        style_row = selected_style.iloc[0]
        player_names = {
            style_row["player_a_name"],
            style_row["player_b_name"],
        }
        selected_h2h = head_to_head_display[
            head_to_head_display.apply(
                lambda row: {row["player_left_name"], row["player_right_name"]} == player_names,
                axis=1,
            )
        ].copy()

    edge_figure = _build_edge_figure(selected_comparison)

    style_metrics = []
    if not selected_style.empty:
        row = selected_style.iloc[0]
        style_metrics = [
            ("Player A style", row.get("player_a_style")),
            ("Player B style", row.get("player_b_style")),
            ("A style confidence", row.get("player_a_style_confidence")),
            ("B style confidence", row.get("player_b_style_confidence")),
        ]

    return html.Div(
        [
            html.Div(
                "Comparison overview",
                style={"fontSize": "22px", "fontWeight": "700", "marginBottom": "10px"},
            ),
            build_metric_strip(style_metrics) if style_metrics else html.Div(),
            build_figure_panel(
                "Metric edge comparison",
                edge_figure,
                graph_id=f"comparison-edge-figure-{selected_match_id}",
                subtitle="Positive values favour player A; negative values favour player B.",
            ),
            build_dataframe_panel(
                "Comparison matrix",
                selected_comparison,
                panel_id=f"comparison-matrix-{selected_match_id}",
                subtitle="Comparison-ready metric table for the selected match.",
                height="300px",
            ),
            build_dataframe_panel(
                "Style matchup summary",
                selected_style,
                panel_id=f"style-matchup-{selected_match_id}",
                subtitle="Model-derived style matchup state and availability.",
                height="220px",
            ),
            build_dataframe_panel(
                "Head-to-head display",
                selected_h2h,
                panel_id=f"h2h-display-{selected_match_id}",
                subtitle="Head-to-head display row aligned to the selected match pairing.",
                height="220px",
            ),
        ],
        style={"paddingBottom": "24px"},
    )