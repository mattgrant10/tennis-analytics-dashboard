"""Placeholder filter component module for future Streamlit composition."""
from __future__ import annotations

from dash import dcc, html


def build_filter_bar(
    *,
    last_refresh_text: str,
    mode_label: str,
    refresh_seconds: int,
):
    card_style = {
        "backgroundColor": "#f8fafc",
        "border": "1px solid #e2e8f0",
        "borderRadius": "12px",
        "padding": "12px",
        "minWidth": "220px",
    }

    label_style = {
        "fontSize": "12px",
        "fontWeight": "600",
        "marginBottom": "6px",
        "color": "#334155",
    }

    return html.Div(
        [
            html.Div(
                [
                    html.Div("Tour", style=label_style),
                    dcc.Dropdown(
                        id="tour-filter",
                        options=[],
                        value=None,
                        placeholder="Select tour",
                        clearable=False,
                    ),
                ],
                style=card_style,
            ),
            html.Div(
                [
                    html.Div("Tournament", style=label_style),
                    dcc.Dropdown(
                        id="tournament-filter",
                        options=[],
                        value=None,
                        placeholder="Select tournament",
                        clearable=False,
                    ),
                ],
                style=card_style,
            ),
            html.Div(
                [
                    html.Div("Match", style=label_style),
                    dcc.Dropdown(
                        id="match-filter",
                        options=[],
                        value=None,
                        placeholder="Select match",
                        clearable=False,
                    ),
                ],
                style=card_style,
            ),
            html.Div(
                [
                    html.Div("Refresh Controls", style=label_style),
                    html.Div(
                        [
                            html.Button(
                                "Refresh now",
                                id="refresh-button",
                                n_clicks=0,
                                style={
                                    "padding": "10px 14px",
                                    "borderRadius": "10px",
                                    "border": "1px solid #cbd5e1",
                                    "backgroundColor": "#ffffff",
                                    "cursor": "pointer",
                                    "fontWeight": "600",
                                },
                            ),
                            html.Div(
                                [
                                    html.Div(f"Mode: {mode_label}", style={"fontWeight": "600"}),
                                    html.Div(
                                        f"Auto-refresh: every {refresh_seconds} seconds",
                                        style={"fontSize": "12px", "color": "#475569"},
                                    ),
                                    html.Div(
                                        last_refresh_text,
                                        id="refresh-status",
                                        style={
                                            "fontSize": "12px",
                                            "color": "#475569",
                                            "marginTop": "4px",
                                        },
                                    ),
                                ]
                            ),
                        ],
                        style={
                            "display": "flex",
                            "gap": "12px",
                            "alignItems": "center",
                        },
                    ),
                ],
                style={
                    **card_style,
                    "minWidth": "280px",
                    "flex": "1",
                },
            ),
        ],
        style={
            "display": "flex",
            "gap": "12px",
            "flexWrap": "wrap",
            "marginBottom": "16px",
        },
    )