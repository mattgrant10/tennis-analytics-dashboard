from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import html

from dashboard.components.stat_panel import build_figure_panel, build_metric_strip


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
                "backgroundColor": "#ffffff",
                "border": "1px solid #e2e8f0",
                "borderRadius": "14px",
                "color": "#475569",
            },
        )

    card = probability_scorecards.iloc[0]
    band_df = probability_band_table.copy()

    figure = go.Figure()
    figure.add_bar(
        x=band_df["win_probability"],
        y=band_df["player_name"],
        orientation="h",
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
        template="plotly_white",
        showlegend=False,
    )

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