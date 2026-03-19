"""Live match view for probability, momentum, and Matt-adjusted analysis."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import html

from dashboard.components.context_panel import build_live_context_panel
from dashboard.components.probability_panel import build_probability_panel
from dashboard.components.scorecard import build_match_scorecards
from dashboard.components.stat_panel import (
    build_dataframe_panel,
    build_figure_panel,
    build_metric_strip,
)
from dashboard.theme import COLORS, SECTION_TITLE_STYLE, SERIES
from tennis_analytics.visualizations.theme import apply_terminal_theme


def _filter_match(df: pd.DataFrame, match_id: str | None) -> pd.DataFrame:
    if df is None or df.empty or not match_id:
        return pd.DataFrame(columns=df.columns if df is not None else [])
    if "match_id" not in df.columns:
        return pd.DataFrame(columns=df.columns)
    return df[df["match_id"] == match_id].copy()


def _build_momentum_figure(momentum_chart_data: pd.DataFrame):
    figure = go.Figure()
    if not momentum_chart_data.empty:
        figure.add_scatter(
            x=momentum_chart_data["chart_point_index"],
            y=momentum_chart_data["momentum_balance"],
            mode="lines+markers",
            name="Momentum balance",
            line={"color": SERIES["accent"]},
            marker={"color": SERIES["accent"]},
        )
        pressure_points = momentum_chart_data[
            momentum_chart_data["pressure_point"] == 1
        ].copy()
        if not pressure_points.empty:
            figure.add_scatter(
                x=pressure_points["chart_point_index"],
                y=pressure_points["momentum_balance"],
                mode="markers",
                name="Pressure points",
                marker={"color": SERIES["critical"], "size": 9, "symbol": "diamond"},
            )
    figure.update_layout(
        margin=dict(l=30, r=20, t=20, b=20),
        xaxis_title="Recent point index",
        yaxis_title="Momentum balance (player A minus baseline)",
        showlegend=True,
    )
    figure.add_hline(y=0.0, line_color=COLORS["border"])
    apply_terminal_theme(figure)
    return figure


def _build_service_return_figure(service_return_summary: pd.DataFrame):
    figure = go.Figure()
    if not service_return_summary.empty:
        figure.add_bar(
            x=service_return_summary["player_name"],
            y=service_return_summary["serve_points_won_pct"],
            name="Serve points won %",
            marker_color=SERIES["player_a"],
        )
        figure.add_bar(
            x=service_return_summary["player_name"],
            y=service_return_summary["return_points_won_pct"],
            name="Return points won %",
            marker_color=SERIES["player_b"],
        )
        figure.add_bar(
            x=service_return_summary["player_name"],
            y=service_return_summary["first_serve_pct"],
            name="First serve %",
            marker_color=SERIES["probability"],
        )
    figure.update_layout(
        barmode="group",
        margin=dict(l=30, r=20, t=20, b=20),
        yaxis_title="Rate",
        xaxis_title="Player",
    )
    apply_terminal_theme(figure)
    return figure


def _build_pressure_figure(pressure_summary: pd.DataFrame):
    figure = go.Figure()
    if not pressure_summary.empty:
        figure.add_bar(
            x=pressure_summary["player_name"],
            y=pressure_summary["overall_clutch_index"],
            name="Overall clutch index",
            marker_color=SERIES["accent"],
        )
        figure.add_bar(
            x=pressure_summary["player_name"],
            y=pressure_summary["serve_clutch_pct"],
            name="Serve clutch %",
            marker_color=SERIES["player_a"],
        )
        figure.add_bar(
            x=pressure_summary["player_name"],
            y=pressure_summary["return_clutch_pct"],
            name="Return clutch %",
            marker_color=SERIES["player_b"],
        )
    figure.update_layout(
        barmode="group",
        margin=dict(l=30, r=20, t=20, b=20),
        yaxis_title="Pressure metric",
        xaxis_title="Player",
    )
    apply_terminal_theme(figure)
    return figure


def render_live_match_view(
    *,
    selected_match_id: str | None,
    live_context_summary: pd.DataFrame,
    live_scorecards: pd.DataFrame,
    service_return_summary: pd.DataFrame,
    pressure_summary: pd.DataFrame,
    momentum_chart_data: pd.DataFrame,
    momentum_badges: pd.DataFrame,
    probability_scorecards: pd.DataFrame,
    probability_band_table: pd.DataFrame,
    match_outcome_prediction: pd.DataFrame,
    matt_adjusted_summary: pd.DataFrame,
    matt_adjusted_components: pd.DataFrame,
):
    if not selected_match_id:
        return html.Div(
            "Select a match to open the live match view.",
            style={"padding": "16px", "color": COLORS["text_secondary"]},
        )

    selected_live_context = _filter_match(live_context_summary, selected_match_id)
    selected_live_scorecard = _filter_match(live_scorecards, selected_match_id)
    selected_service_return = _filter_match(service_return_summary, selected_match_id)
    selected_pressure = _filter_match(pressure_summary, selected_match_id)
    selected_momentum_chart = _filter_match(momentum_chart_data, selected_match_id)
    selected_momentum_badges = _filter_match(momentum_badges, selected_match_id)
    selected_probability_scorecard = _filter_match(probability_scorecards, selected_match_id)
    selected_probability_band = _filter_match(probability_band_table, selected_match_id)
    selected_prediction = _filter_match(match_outcome_prediction, selected_match_id)
    selected_matt_summary = _filter_match(matt_adjusted_summary, selected_match_id)
    selected_matt_components = _filter_match(matt_adjusted_components, selected_match_id)

    momentum_figure = _build_momentum_figure(selected_momentum_chart)
    service_return_figure = _build_service_return_figure(selected_service_return)
    pressure_figure = _build_pressure_figure(selected_pressure)

    prediction_panel = build_dataframe_panel(
        "Outcome prediction",
        selected_prediction,
        panel_id=f"live-outcome-prediction-{selected_match_id}",
        subtitle="Predicted winner, confidence label, and compute backend context.",
        height="220px",
    )

    matt_metrics = []
    if not selected_matt_summary.empty:
        row = selected_matt_summary.iloc[0]
        matt_metrics = [
            ("Base probability", f"{float(row.get('base_win_probability', 0.0)):.1%}"),
            (
                "Matt adjusted probability",
                f"{float(row.get('matt_adjusted_probability', 0.0)):.1%}",
            ),
            (
                "Adjustment",
                f"{float(row.get('probability_adjustment', 0.0)):+.2%}",
            ),
            ("Direction", row.get("adjustment_direction")),
            ("Dominant driver", row.get("dominant_component")),
            ("Confidence", row.get("confidence_label")),
            ("Risk", row.get("risk_label")),
            (
                "Coverage",
                f"{int(row.get('data_coverage', 0))}/10",
            ),
        ]

    return html.Div(
        [
            html.Div(
                "Pinned match overview",
                style=SECTION_TITLE_STYLE,
            ),
            build_match_scorecards(selected_live_scorecard, max_cards=1, highlight_primary=True),
            html.Div(style={"height": "12px"}),
            build_live_context_panel(selected_live_context),
            build_probability_panel(
                selected_probability_scorecard,
                selected_probability_band,
                panel_id_prefix=f"live-probability-{selected_match_id}",
            ),
            html.Div(
                "Matt-adjusted overlay",
                style={**SECTION_TITLE_STYLE, "marginTop": "18px"},
            ),
            build_metric_strip(matt_metrics) if matt_metrics else html.Div(),
            build_dataframe_panel(
                "Matt-adjusted component breakdown",
                selected_matt_components,
                panel_id=f"matt-components-{selected_match_id}",
                subtitle="Per-component raw signal, normalized signal, and weighted contribution to MAS/MAP.",
                height="240px",
            ),
            prediction_panel,
            html.Div(
                [
                    html.Div(
                        [
                            build_figure_panel(
                                "Momentum",
                                momentum_figure,
                                graph_id=f"momentum-figure-{selected_match_id}",
                                subtitle=(
                                    selected_momentum_badges["momentum_display_label"].iloc[0]
                                    if not selected_momentum_badges.empty
                                    else "Recent point-sequence momentum."
                                ),
                                height=360,
                            ),
                            build_dataframe_panel(
                                "Momentum detail",
                                selected_momentum_chart,
                                panel_id=f"momentum-detail-{selected_match_id}",
                                subtitle="Recent point-level momentum table.",
                                height="220px",
                            ),
                        ],
                        style={"flex": "1 1 50%", "minWidth": "360px"},
                    ),
                    html.Div(
                        [
                            build_figure_panel(
                                "Service and return",
                                service_return_figure,
                                graph_id=f"service-return-figure-{selected_match_id}",
                                subtitle="Serve and return effectiveness for the selected live match.",
                                height=360,
                            ),
                            build_dataframe_panel(
                                "Service and return table",
                                selected_service_return,
                                panel_id=f"service-return-table-{selected_match_id}",
                                subtitle="Underlying service and return metrics.",
                                height="220px",
                            ),
                        ],
                        style={"flex": "1 1 50%", "minWidth": "360px"},
                    ),
                ],
                style={"display": "flex", "gap": "16px", "flexWrap": "wrap"},
            ),
            html.Div(
                [
                    html.Div(style={"height": "8px"}),
                    build_figure_panel(
                        "Pressure and clutch",
                        pressure_figure,
                        graph_id=f"pressure-figure-{selected_match_id}",
                        subtitle="Pressure-point and clutch profile for the selected live match.",
                        height=360,
                    ),
                    build_dataframe_panel(
                        "Pressure table",
                        selected_pressure,
                        panel_id=f"pressure-table-{selected_match_id}",
                        subtitle="Underlying pressure and clutch metrics.",
                        height="220px",
                    ),
                ]
            ),
        ],
        style={"paddingBottom": "24px"},
    )
