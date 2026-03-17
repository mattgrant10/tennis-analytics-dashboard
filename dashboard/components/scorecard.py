"""Placeholder scorecard component module for future Streamlit composition."""
from __future__ import annotations

import pandas as pd
from dash import html


_MATCH_CARD_STYLE = {
    "backgroundColor": "#ffffff",
    "border": "1px solid #e2e8f0",
    "borderRadius": "14px",
    "padding": "14px",
    "boxShadow": "0 1px 3px rgba(15, 23, 42, 0.08)",
    "minWidth": "260px",
    "flex": "1 1 280px",
}

_TOURNAMENT_CARD_STYLE = {
    "backgroundColor": "#ffffff",
    "border": "1px solid #e2e8f0",
    "borderRadius": "14px",
    "padding": "14px",
    "boxShadow": "0 1px 3px rgba(15, 23, 42, 0.08)",
    "minWidth": "240px",
    "flex": "1 1 260px",
}


def _pill(text: str) -> html.Span:
    return html.Span(
        text,
        style={
            "padding": "3px 8px",
            "borderRadius": "999px",
            "fontSize": "11px",
            "fontWeight": "600",
            "backgroundColor": "#eef2ff",
            "border": "1px solid #c7d2fe",
            "display": "inline-block",
            "marginRight": "6px",
            "marginBottom": "6px",
        },
    )


def build_match_scorecards(
    live_scorecards: pd.DataFrame,
    *,
    max_cards: int | None = None,
):
    if live_scorecards is None or live_scorecards.empty:
        return html.Div(
            "No live match scorecards available.",
            style={"padding": "12px", "color": "#475569"},
        )

    df = live_scorecards.copy()
    if max_cards is not None:
        df = df.head(max_cards)

    cards = []
    for _, row in df.iterrows():
        cards.append(
            html.Div(
                [
                    html.Div(
                        [
                            html.Div(
                                f"{row['player_a_name']} vs {row['player_b_name']}",
                                style={"fontSize": "18px", "fontWeight": "700"},
                            ),
                            html.Div(
                                f"{row['tour']} • {row['surface']} • {row['round']}",
                                style={"fontSize": "12px", "color": "#475569"},
                            ),
                        ],
                        style={"marginBottom": "8px"},
                    ),
                    html.Div(
                        row["scoreline_display"],
                        style={"fontSize": "20px", "fontWeight": "700", "marginBottom": "4px"},
                    ),
                    html.Div(
                        row["match_state_display"],
                        style={"fontSize": "12px", "color": "#475569", "marginBottom": "10px"},
                    ),
                    html.Div(
                        [
                            _pill(f"Leader: {row['leader_name'] or 'Level'}"),
                            _pill(f"Priority: {row['context_priority']}"),
                            _pill(
                                "Pressure visible"
                                if bool(row["pressure_score_visible"])
                                else "Stable score"
                            ),
                        ]
                    ),
                    html.Div(
                        [
                            html.Div(
                                f"Favorite: {row['favorite_name']}",
                                style={"fontWeight": "600"},
                            ),
                            html.Div(
                                f"Probability: {row['favorite_probability']:.1%}"
                                if pd.notna(row["favorite_probability"])
                                else "Probability unavailable",
                                style={"fontSize": "13px", "color": "#475569"},
                            ),
                            html.Div(
                                f"Prediction: {row['predicted_winner_name']} ({row['confidence_label']})",
                                style={"fontSize": "13px", "color": "#475569"},
                            ),
                        ],
                        style={"marginTop": "10px"},
                    ),
                ],
                style=_MATCH_CARD_STYLE,
            )
        )

    return html.Div(
        cards,
        style={"display": "flex", "gap": "12px", "flexWrap": "wrap"},
    )


def build_tournament_scorecards(
    tournament_scorecards: pd.DataFrame,
    *,
    max_cards: int | None = None,
):
    if tournament_scorecards is None or tournament_scorecards.empty:
        return html.Div(
            "No tournament scorecards available.",
            style={"padding": "12px", "color": "#475569"},
        )

    df = tournament_scorecards.copy()
    if max_cards is not None:
        df = df.head(max_cards)

    cards = []
    for _, row in df.iterrows():
        cards.append(
            html.Div(
                [
                    html.Div(
                        row["tournament_name"],
                        style={"fontSize": "18px", "fontWeight": "700"},
                    ),
                    html.Div(
                        f"{row['tour']} • {row['surface']} • {row['round']}",
                        style={"fontSize": "12px", "color": "#475569", "marginBottom": "8px"},
                    ),
                    html.Div(
                        [
                            _pill(f"Matches: {int(row['live_match_count'])}"),
                            _pill(f"Coverage: {row['coverage_label']}"),
                            _pill(f"Activity: {row['activity_label']}"),
                        ]
                    ),
                    html.Div(
                        [
                            html.Div(
                                f"Point coverage: {float(row['point_resolution_share']):.1%}"
                                if pd.notna(row["point_resolution_share"])
                                else "Point coverage: unavailable",
                                style={"fontSize": "13px"},
                            ),
                            html.Div(
                                f"Game coverage: {float(row['game_resolution_share']):.1%}"
                                if pd.notna(row["game_resolution_share"])
                                else "Game coverage: unavailable",
                                style={"fontSize": "13px", "color": "#475569"},
                            ),
                        ],
                        style={"marginTop": "10px"},
                    ),
                ],
                style=_TOURNAMENT_CARD_STYLE,
            )
        )

    return html.Div(
        cards,
        style={"display": "flex", "gap": "12px", "flexWrap": "wrap"},
    )