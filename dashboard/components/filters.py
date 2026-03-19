"""Placeholder filter component module for future Streamlit composition."""
from __future__ import annotations

from dash import dcc, html

from dashboard.theme import BUTTON_STYLE, FILTER_CARD_STYLE, FILTER_LABEL_STYLE, COLORS


def build_filter_bar(
    *,
    last_refresh_text: str,
    mode_label: str,
    refresh_seconds: int,
):
    card_style = FILTER_CARD_STYLE
    label_style = FILTER_LABEL_STYLE
    dropdown_style = {
        "backgroundColor": COLORS["panel_alt"],
        "color": COLORS["text_primary"],
        "borderRadius": "8px",
        "border": f"1px solid {COLORS['border']}",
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
                        style=dropdown_style,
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
                        style=dropdown_style,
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
                        style=dropdown_style,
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
                                style=BUTTON_STYLE,
                            ),
                            html.Div(
                                [
                                    html.Div(f"Mode: {mode_label}", style={"fontWeight": "600"}),
                                    html.Div(
                                        f"Auto-refresh: every {refresh_seconds} seconds",
                                        style={"fontSize": "12px", "color": COLORS["text_secondary"]},
                                    ),
                                    html.Div(
                                        last_refresh_text,
                                        id="refresh-status",
                                        style={
                                            "fontSize": "12px",
                                            "color": COLORS["text_secondary"],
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
