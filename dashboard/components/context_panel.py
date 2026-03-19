from __future__ import annotations

import pandas as pd
from dash import html

from dashboard.components.stat_panel import build_metric_strip
from dashboard.theme import CARD_HIGHLIGHT_STYLE, COLORS, PILL_STYLE, SERIES


def _resolution_chip(label: str, enabled: bool) -> html.Span:
    return html.Span(
        label,
        style={
            **PILL_STYLE,
            "marginRight": "6px",
            "backgroundColor": COLORS["panel_alt"] if enabled else COLORS["panel"],
            "border": f"1px solid {SERIES['accent'] if enabled else COLORS['border']}",
            "color": COLORS["text_primary"] if enabled else COLORS["text_secondary"],
        },
    )


def build_live_context_panel(live_context_summary: pd.DataFrame):
    if live_context_summary is None or live_context_summary.empty:
        return html.Div(
            "Select a live match to pin context here.",
            style={
                "padding": "14px",
                "backgroundColor": COLORS["panel"],
                "border": f"1px solid {COLORS['border']}",
                "borderRadius": "14px",
                "color": COLORS["text_secondary"],
            },
        )

    row = live_context_summary.iloc[0]

    current_server_name = None
    if row.get("current_server_id") == row.get("player_a_id"):
        current_server_name = row.get("player_a_name")
    elif row.get("current_server_id") == row.get("player_b_id"):
        current_server_name = row.get("player_b_name")

    current_returner_name = None
    if row.get("current_returner_id") == row.get("player_a_id"):
        current_returner_name = row.get("player_a_name")
    elif row.get("current_returner_id") == row.get("player_b_id"):
        current_returner_name = row.get("player_b_name")

    metrics = build_metric_strip(
        [
            ("Leader", row.get("leader_name") or "Level"),
            ("Current set", row.get("current_set_no")),
            ("Current game", row.get("current_game_no")),
            ("Server", current_server_name),
            ("Returner", current_returner_name),
            ("Priority", row.get("context_priority")),
        ]
    )

    return html.Div(
        [
            html.Div(
                [
                    html.Div(
                        f"{row['player_a_name']} vs {row['player_b_name']}",
                        style={"fontSize": "20px", "fontWeight": "700"},
                    ),
                    html.Div(
                        f"{row['tour']} • {row['surface']} • {row['round']} • {row['status']}",
                        style={"fontSize": "12px", "color": COLORS["text_secondary"]},
                    ),
                ],
                style={"marginBottom": "12px"},
            ),
            metrics,
            html.Div(
                [
                    _resolution_chip("Snapshot", bool(row.get("resolution_available_match_snapshot", False))),
                    _resolution_chip("Game-level", bool(row.get("resolution_available_game", False))),
                    _resolution_chip("Point-level", bool(row.get("resolution_available_point", False))),
                    _resolution_chip(
                        "Pressure visible",
                        bool(row.get("pressure_score_visible", False)),
                    ),
                ],
                style={"marginBottom": "10px"},
            ),
            html.Div(
                [
                    html.Div(
                        f"Score: {row.get('score_snapshot')}",
                        style={"fontWeight": "700", "fontSize": "16px", "color": SERIES["accent"]},
                    ),
                    html.Div(
                        f"Latest point state: {row.get('latest_point_score_state') or '—'}",
                        style={"fontSize": "12px", "color": COLORS["text_secondary"]},
                    ),
                    html.Div(
                        f"Latest game state: {row.get('latest_game_score_state') or '—'}",
                        style={"fontSize": "12px", "color": COLORS["text_secondary"]},
                    ),
                ]
            ),
        ],
        style={**CARD_HIGHLIGHT_STYLE, "marginBottom": "16px"},
    )
