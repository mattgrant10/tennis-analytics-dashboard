from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import html

from dashboard.components.stat_panel import build_figure_panel, build_metric_strip
from dashboard.theme import COLORS, SERIES
from tennis_analytics.visualizations.theme import apply_terminal_theme


def build_probability_panel(
    probability_scorecards: pd.DataFrame,
    probability_band_table: pd.DataFrame,
    *,
    panel_id_prefix: str = "probability-panel",
):
    if probability_scorecards is None or probability_scorecards.empty:
        return html.Div(
            "No probability data available.",
            style={
                "padding": "14px",
                "backgroundColor": COLORS["panel"],
                "border": f"1px solid {COLORS['border']}",
                "borderRadius": "14px",
                "color": COLORS["text_secondary"],
            },
        )

    card = probability_scorecards.iloc[0]
    band_df = probability_band_table.copy()

    figure = go.Figure()
    bar_colors = [
        SERIES["player_a"] if side == "A" else SERIES["player_b"]
        for side in band_df["player_side"].tolist()
    ]
    figure.add_bar(
        x=band_df["win_probability"],
        y=band_df["player_name"],
        orientation="h",
        marker_color=bar_colors,
        error_x={
            "type": "data",
            "symmetric": False,
            "array": (band_df["ci_high"] - band_df["win_probability"]).tolist(),
            "arrayminus": (band_df["win_probability"] - band_df["ci_low"]).tolist(),
        },
        name="Win probability",
    )
    figure.update_layout(
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Win probability",
        yaxis_title="Player",
        showlegend=False,
    )
    apply_terminal_theme(figure, showlegend=False)

    metrics = build_metric_strip(
        [
            ("Favorite", card.get("favorite_name")),
            ("Favorite probability", f"{float(card['favorite_probability']):.1%}"),
            ("Dominant signal", card.get("dominant_signal")),
            ("Simulation draws", int(card.get("simulation_draws", 0))),
            ("Backend", card.get("compute_backend")),
            ("Fallback used", bool(card.get("fallback_used"))),
        ]
    )

    return html.Div(
        [
            metrics,
            build_figure_panel(
                "Win probability",
                figure,
                graph_id=f"{panel_id_prefix}-figure",
                subtitle=(
                    f"Compute device: {card.get('compute_device_label')} | "
                    f"CI for player A: {card.get('player_a_prob_ci_low')} to {card.get('player_a_prob_ci_high')}"
                ),
                height=320,
            ),
        ]
    )
