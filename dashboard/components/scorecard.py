from __future__ import annotations

import pandas as pd
from dash import html

from dashboard.theme import (
    BUTTON_STYLE,
    CARD_HIGHLIGHT_STYLE,
    CARD_STYLE,
    COLORS,
    PILL_STYLE,
    SERIES,
)


_MATCH_CARD_STYLE = {
    **CARD_STYLE,
    "minWidth": "260px",
    "flex": "1 1 280px",
}

_MATCH_CARD_HIGHLIGHT_STYLE = {
    **CARD_HIGHLIGHT_STYLE,
    "minWidth": "260px",
    "flex": "1 1 280px",
}

_TOURNAMENT_CARD_STYLE = {
    **CARD_STYLE,
    "minWidth": "240px",
    "flex": "1 1 260px",
}


def _pill(text: str) -> html.Span:
    return html.Span(
        text,
        style=PILL_STYLE,
    )


def _action_button(text: str, button_id: dict) -> html.Button:
    return html.Button(
        text,
        id=button_id,
        n_clicks=0,
        style={
            **BUTTON_STYLE,
            "padding": "8px 12px",
            "fontSize": "12px",
        },
    )


def build_match_scorecards(
    live_scorecards: pd.DataFrame,
    *,
    max_cards: int | None = None,
    highlight_primary: bool = False,
):
    if live_scorecards is None or live_scorecards.empty:
        return html.Div(
            "No live match scorecards available.",
            style={"padding": "12px", "color": COLORS["text_secondary"]},
        )

    df = live_scorecards.copy()
    if max_cards is not None:
        df = df.head(max_cards)

    cards = []
    for idx, row in df.iterrows():
        is_highlighted = highlight_primary and idx == df.index[0]
        cards.append(
            html.Div(
                [
                    html.Div(
                        [
                            html.Div(
                                f"{row['player_a_name']} vs {row['player_b_name']}",
                                style={"fontSize": "20px", "fontWeight": "800"},
                            ),
                            html.Div(
                                f"{row['tour']} • {row['surface']} • {row['round']}",
                                style={"fontSize": "12px", "color": COLORS["text_secondary"]},
                            ),
                        ],
                        style={"marginBottom": "10px"},
                    ),
                    html.Div(
                        row["scoreline_display"],
                        style={
                            "fontSize": "34px",
                            "fontWeight": "800",
                            "lineHeight": "1.1",
                            "marginBottom": "4px",
                            "color": SERIES["accent"],
                        },
                    ),
                    html.Div(
                        row["match_state_display"],
                        style={
                            "fontSize": "13px",
                            "color": COLORS["text_secondary"],
                            "marginBottom": "10px",
                        },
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
                                style={"fontWeight": "700", "fontSize": "15px"},
                            ),
                            html.Div(
                                f"Probability: {row['favorite_probability']:.1%}"
                                if pd.notna(row["favorite_probability"])
                                else "Probability unavailable",
                                style={"fontSize": "13px", "color": COLORS["text_secondary"]},
                            ),
                            html.Div(
                                f"Prediction: {row['predicted_winner_name']} ({row['confidence_label']})",
                                style={"fontSize": "13px", "color": COLORS["text_secondary"]},
                            ),
                        ],
                        style={"marginTop": "8px"},
                    ),
                    html.Div(
                        [
                            _action_button(
                                "Open Live",
                                {
                                    "type": "match-select-button",
                                    "match_id": row["match_id"],
                                    "tour": row["tour"],
                                    "tournament_id": row["tournament_id"],
                                    "target_tab": "live",
                                },
                            ),
                            _action_button(
                                "Comparison",
                                {
                                    "type": "match-select-button",
                                    "match_id": row["match_id"],
                                    "tour": row["tour"],
                                    "tournament_id": row["tournament_id"],
                                    "target_tab": "comparison",
                                },
                            ),
                            _action_button(
                                "Historical",
                                {
                                    "type": "match-select-button",
                                    "match_id": row["match_id"],
                                    "tour": row["tour"],
                                    "tournament_id": row["tournament_id"],
                                    "target_tab": "historical",
                                },
                            ),
                        ],
                        style={
                            "display": "flex",
                            "gap": "8px",
                            "flexWrap": "wrap",
                            "marginTop": "12px",
                        },
                    ),
                ],
                style=_MATCH_CARD_HIGHLIGHT_STYLE if is_highlighted else _MATCH_CARD_STYLE,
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
            style={"padding": "12px", "color": COLORS["text_secondary"]},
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
                        style={"fontSize": "20px", "fontWeight": "800"},
                    ),
                    html.Div(
                        f"{row['tour']} • {row['surface']} • {row['round']}",
                        style={
                            "fontSize": "12px",
                            "color": COLORS["text_secondary"],
                            "marginBottom": "8px",
                        },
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
                                style={"fontSize": "13px", "color": COLORS["text_secondary"]},
                            ),
                        ],
                        style={"marginTop": "10px"},
                    ),
                    html.Div(
                        [
                            _action_button(
                                "Open Tournament",
                                {
                                    "type": "tournament-select-button",
                                    "tour": row["tour"],
                                    "tournament_id": row["tournament_id"],
                                    "target_tab": "tournament",
                                },
                            )
                        ],
                        style={"marginTop": "12px"},
                    ),
                ],
                style=_TOURNAMENT_CARD_STYLE,
            )
        )

    return html.Div(
        cards,
        style={"display": "flex", "gap": "12px", "flexWrap": "wrap"},
    )
