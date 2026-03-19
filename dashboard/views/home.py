from __future__ import annotations

import pandas as pd
from dash import html

from dashboard.components.scorecard import (
    build_match_scorecards,
    build_tournament_scorecards,
)
from dashboard.components.stat_panel import (
    build_dataframe_panel,
    build_metric_strip,
)
from dashboard.theme import SECTION_TITLE_STYLE


def _build_live_fixtures_table(
    tournament_scorecards: pd.DataFrame,
    live_scorecards: pd.DataFrame,
    matt_adjusted_summary: pd.DataFrame,
) -> pd.DataFrame:
    if live_scorecards is None or live_scorecards.empty:
        return pd.DataFrame()

    fixtures = live_scorecards.copy()

    tournament_lookup = pd.DataFrame()
    if tournament_scorecards is not None and not tournament_scorecards.empty:
        tournament_lookup = tournament_scorecards[
            ["tournament_id", "tournament_name", "live_match_count", "coverage_label"]
        ].copy()

    matt_lookup = pd.DataFrame()
    if matt_adjusted_summary is not None and not matt_adjusted_summary.empty:
        matt_lookup = matt_adjusted_summary[
            [
                "match_id",
                "matt_adjusted_probability",
                "probability_adjustment",
                "dominant_component",
                "confidence_label",
                "risk_label",
            ]
        ].copy()

    if not tournament_lookup.empty:
        fixtures = fixtures.merge(tournament_lookup, on="tournament_id", how="left")
    if not matt_lookup.empty:
        fixtures = fixtures.merge(
            matt_lookup,
            on=["match_id", "confidence_label"],
            how="left",
        )

    fixtures["fixture"] = fixtures["player_a_name"] + " vs " + fixtures["player_b_name"]
    fixtures["base_probability"] = fixtures["favorite_probability"].map(
        lambda value: f"{float(value):.1%}" if pd.notna(value) else "—"
    )
    fixtures["matt_adjusted_probability_display"] = fixtures["matt_adjusted_probability"].map(
        lambda value: f"{float(value):.1%}" if pd.notna(value) else "—"
    )
    fixtures["adjustment_display"] = fixtures["probability_adjustment"].map(
        lambda value: f"{float(value):+.2%}" if pd.notna(value) else "—"
    )
    fixtures["priority_rank"] = fixtures["context_priority"].map(
        {"high": 0, "medium": 1, "low": 2}
    ).fillna(3)

    fixtures = fixtures.sort_values(
        ["priority_rank", "tour", "tournament_name", "fixture"],
        ascending=[True, True, True, True],
    )

    columns = [
        "tournament_name",
        "tour",
        "surface",
        "round",
        "fixture",
        "scoreline_display",
        "match_state_display",
        "leader_name",
        "favorite_name",
        "base_probability",
        "matt_adjusted_probability_display",
        "adjustment_display",
        "dominant_component",
        "confidence_label",
        "risk_label",
        "coverage_label",
    ]
    output = fixtures.reindex(columns=columns).copy()
    return output.rename(
        columns={
            "tournament_name": "Tournament",
            "tour": "Tour",
            "surface": "Surface",
            "round": "Round",
            "fixture": "Fixture",
            "scoreline_display": "Score",
            "match_state_display": "Live state",
            "leader_name": "Leader",
            "favorite_name": "Model favorite",
            "base_probability": "Base probability",
            "matt_adjusted_probability_display": "Matt adjusted probability",
            "adjustment_display": "Adjustment",
            "dominant_component": "Dominant driver",
            "confidence_label": "Confidence",
            "risk_label": "Risk",
            "coverage_label": "Coverage",
        }
    )


def render_home_view(
    tournament_scorecards: pd.DataFrame,
    live_scorecards: pd.DataFrame,
    matt_adjusted_summary: pd.DataFrame,
    compute_backend_status: pd.DataFrame,
):
    live_match_count = int(live_scorecards.shape[0]) if live_scorecards is not None else 0
    tournament_count = (
        int(tournament_scorecards["tournament_id"].nunique())
        if tournament_scorecards is not None and not tournament_scorecards.empty
        else 0
    )
    point_coverage_share = (
        float(tournament_scorecards["point_resolution_share"].mean())
        if tournament_scorecards is not None
        and not tournament_scorecards.empty
        and "point_resolution_share" in tournament_scorecards.columns
        else None
    )
    available_backends = (
        int(compute_backend_status["available"].sum())
        if compute_backend_status is not None and not compute_backend_status.empty
        else 0
    )

    metrics = build_metric_strip(
        [
            ("Live matches", live_match_count),
            ("Live tournaments", tournament_count),
            (
                "Avg point coverage",
                f"{point_coverage_share:.1%}" if point_coverage_share is not None else "—",
            ),
            ("Available compute backends", available_backends),
        ]
    )
    fixtures_table = _build_live_fixtures_table(
        tournament_scorecards=tournament_scorecards,
        live_scorecards=live_scorecards,
        matt_adjusted_summary=matt_adjusted_summary,
    )

    return html.Div(
        [
            metrics,
            html.Div(
                "Use the table to scan all live fixtures now. Use the card actions to jump directly into live, comparison, historical, or tournament analysis for the selected context.",
                style={"marginBottom": "14px", "fontSize": "13px", "opacity": 0.8},
            ),
            html.Div(
                "Live fixtures now",
                style=SECTION_TITLE_STYLE,
            ),
            build_dataframe_panel(
                "Live fixtures",
                fixtures_table,
                panel_id="home-live-fixtures-table",
                subtitle="All currently available live fixtures with tournament, score, model probability, and Matt-adjusted overlay context.",
                height="340px",
            ),
            html.Div(
                "Tournament overview",
                style={**SECTION_TITLE_STYLE, "marginTop": "20px"},
            ),
            build_tournament_scorecards(tournament_scorecards, max_cards=6),
            html.Div(
                "Live match overview",
                style={
                    **SECTION_TITLE_STYLE,
                    "marginTop": "20px",
                },
            ),
            build_match_scorecards(live_scorecards, max_cards=6),
            html.Div(style={"height": "16px"}),
            build_dataframe_panel(
                "Compute backend status",
                compute_backend_status,
                panel_id="home-compute-backend-status",
                subtitle="Configured and available compute execution paths.",
                height="260px",
            ),
        ],
        style={"paddingBottom": "24px"},
    )
