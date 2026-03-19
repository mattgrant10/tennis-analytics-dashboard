from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import html

from dashboard.components.stat_panel import (
    build_dataframe_panel,
    build_figure_panel,
    build_metric_strip,
)
from dashboard.theme import COLORS, SECTION_TITLE_STYLE, SERIES
from tennis_analytics.visualizations.theme import apply_terminal_theme


def _probability_histogram(results: pd.DataFrame):
    fig = go.Figure()
    if not results.empty:
        fig.add_histogram(
            x=results["player_a_win_probability"],
            nbinsx=12,
            name="Player A win probability",
            marker_color=SERIES["probability"],
        )
    fig.update_layout(
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Player A win probability",
        yaxis_title="Count",
        showlegend=False,
    )
    apply_terminal_theme(fig, showlegend=False)
    return fig


def _model_score_scatter(results: pd.DataFrame):
    fig = go.Figure()
    if not results.empty:
        fig.add_scatter(
            x=results["model_score"],
            y=results["simulated_player_a_win_probability"],
            mode="markers",
            text=results["synthetic_match_id"],
            name="Synthetic matches",
            marker={"color": SERIES["player_a"], "size": 8, "opacity": 0.85},
        )
    fig.update_layout(
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Model score",
        yaxis_title="Simulated player A win probability",
        showlegend=False,
    )
    apply_terminal_theme(fig, showlegend=False)
    return fig


def render_synthetic_lab_view(
    *,
    synthetic_player_profiles: pd.DataFrame,
    synthetic_match_inputs: pd.DataFrame,
    synthetic_match_results: pd.DataFrame,
    synthetic_backend_summary: pd.DataFrame,
    synthetic_summary_statistics: pd.DataFrame,
):
    backend = None
    device = None
    draws = None
    if synthetic_backend_summary is not None and not synthetic_backend_summary.empty:
        row = synthetic_backend_summary.iloc[0]
        backend = row.get("selected_backend")
        device = row.get("device_label")
        draws = row.get("simulation_draws")

    avg_prob = None
    if synthetic_match_results is not None and not synthetic_match_results.empty:
        avg_prob = float(synthetic_match_results["player_a_win_probability"].mean())

    metrics = build_metric_strip(
        [
            ("Synthetic players", int(synthetic_player_profiles.shape[0])),
            ("Synthetic matches", int(synthetic_match_results.shape[0])),
            ("Avg player A win prob", f"{avg_prob:.1%}" if avg_prob is not None else "—"),
            ("Backend", backend),
            ("Device", device),
            ("Monte Carlo draws", draws),
        ]
    )

    return html.Div(
        [
            html.Div(
                "Synthetic Lab",
                style={**SECTION_TITLE_STYLE, "fontSize": "24px"},
            ),
            html.Div(
                "This page is driven by the synthetic Monte Carlo harness rather than the normal live pipeline source.",
                style={"fontSize": "13px", "color": COLORS["text_secondary"], "marginBottom": "12px"},
            ),
            metrics,
            html.Div(
                [
                    html.Div(
                        build_figure_panel(
                            "Synthetic probability distribution",
                            _probability_histogram(synthetic_match_results),
                            graph_id="synthetic-probability-histogram",
                            subtitle="Distribution of simulated player A win probabilities.",
                            height=340,
                        ),
                        style={"flex": "1 1 50%", "minWidth": "360px"},
                    ),
                    html.Div(
                        build_figure_panel(
                            "Model score vs simulated probability",
                            _model_score_scatter(synthetic_match_results),
                            graph_id="synthetic-model-score-scatter",
                            subtitle="Relationship between raw model score and simulated outcome probability.",
                            height=340,
                        ),
                        style={"flex": "1 1 50%", "minWidth": "360px"},
                    ),
                ],
                style={"display": "flex", "gap": "16px", "flexWrap": "wrap"},
            ),
            build_dataframe_panel(
                "Synthetic backend summary",
                synthetic_backend_summary,
                panel_id="synthetic-backend-summary",
                subtitle="Backend selection and Monte Carlo execution context.",
                height="200px",
            ),
            build_dataframe_panel(
                "Synthetic summary statistics",
                synthetic_summary_statistics,
                panel_id="synthetic-summary-statistics",
                subtitle="Grouped synthetic aggregate outputs by tour and surface.",
                height="240px",
            ),
            build_dataframe_panel(
                "Synthetic match results",
                synthetic_match_results,
                panel_id="synthetic-match-results",
                subtitle="Full synthetic match result table with simulated probabilities.",
                height="300px",
            ),
            build_dataframe_panel(
                "Synthetic match inputs",
                synthetic_match_inputs,
                panel_id="synthetic-match-inputs",
                subtitle="Underlying synthetic model inputs before simulation.",
                height="260px",
            ),
            build_dataframe_panel(
                "Synthetic player profiles",
                synthetic_player_profiles,
                panel_id="synthetic-player-profiles",
                subtitle="Synthetic player priors used to generate match inputs.",
                height="260px",
            ),
        ],
        style={"paddingBottom": "24px"},
    )
