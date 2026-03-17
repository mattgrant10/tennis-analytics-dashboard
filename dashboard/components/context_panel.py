from __future__ import annotations

import pandas as pd
from dash import html

from dashboard.components.stat_panel import build_metric_strip


def _resolution_chip(label: str, enabled: bool) -> html.Span:
    return html.Span(
        label,
        style={
            "padding": "4px 8px",
            "borderRadius": "999px",
            "fontSize": "11px",
            "fontWeight": "600",
            "marginRight": "6px",
            "border": "1px solid #cbd5e1",
            "backgroundColor": "#ecfeff" if enabled else "#f8fafc",
        },
    )


def build_live_context_panel(live_context_summary: pd.DataFrame):
    if live_context_summary is None or live_context_summary.empty:
        return html.Div(
            "Select a live match to pin context here.",
            style={
                "padding": "14px",
                "backgroundColor": "#ffffff",
                "border": "1px solid #e2e8f0",
                "borderRadius": "14px",
                "color": "#475569",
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
                        style={"fontSize": "12px", "color": "#475569"},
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
                        style={"fontWeight": "600"},
                    ),
                    html.Div(
                        f"Latest point state: {row.get('latest_point_score_state') or '—'}",
                        style={"fontSize": "12px", "color": "#475569"},
                    ),
                    html.Div(
                        f"Latest game state: {row.get('latest_game_score_state') or '—'}",
                        style={"fontSize": "12px", "color": "#475569"},
                    ),
                ]
            ),
        ],
        style={
            "backgroundColor": "#ffffff",
            "border": "1px solid #e2e8f0",
            "borderRadius": "14px",
            "padding": "14px",
            "boxShadow": "0 1px 3px rgba(15, 23, 42, 0.08)",
            "marginBottom": "16px",
        },
    )