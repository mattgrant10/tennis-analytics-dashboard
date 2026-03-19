from __future__ import annotations

from dashboard.components.context_panel import build_live_context_panel
from dashboard.components.filters import build_filter_bar
from dashboard.components.probability_panel import build_probability_panel
from dashboard.components.scorecard import (
    build_match_scorecards,
    build_tournament_scorecards,
)
from dashboard.views import (
    render_historical_view,
    render_home_view,
    render_live_match_view,
    render_player_comparison_view,
    render_tournament_view,
)


def test_core_dashboard_components_render_with_pipeline_data(pipeline_artifacts):
    tables = pipeline_artifacts.tables
    selected_match_id = tables["live_context_summary"]["match_id"].iloc[0]

    live_context = tables["live_context_summary"][
        tables["live_context_summary"]["match_id"] == selected_match_id
    ].copy()
    live_scorecards = tables["live_scorecards"][
        tables["live_scorecards"]["match_id"] == selected_match_id
    ].copy()
    probability_scorecards = tables["probability_scorecards"][
        tables["probability_scorecards"]["match_id"] == selected_match_id
    ].copy()
    probability_band_table = tables["probability_band_table"][
        tables["probability_band_table"]["match_id"] == selected_match_id
    ].copy()

    assert build_filter_bar(
        last_refresh_text="Last refresh: test",
        mode_label="test",
        refresh_seconds=15,
    ) is not None
    assert build_match_scorecards(live_scorecards, max_cards=1) is not None
    assert build_tournament_scorecards(tables["tournament_scorecards"], max_cards=2) is not None
    assert build_live_context_panel(live_context) is not None
    assert build_probability_panel(probability_scorecards, probability_band_table) is not None


def test_dashboard_views_render_with_pipeline_data(pipeline_artifacts):
    tables = pipeline_artifacts.tables
    selected_match_id = tables["live_context_summary"]["match_id"].iloc[0]
    selected_tour = tables["tournament_scorecards"]["tour"].iloc[0]
    selected_tournament_id = tables["tournament_scorecards"]["tournament_id"].iloc[0]

    home_view = render_home_view(
        tournament_scorecards=tables["tournament_scorecards"],
        live_scorecards=tables["live_scorecards"],
        compute_backend_status=tables["compute_backend_status"],
    )
    live_view = render_live_match_view(
        selected_match_id=selected_match_id,
        live_context_summary=tables["live_context_summary"],
        live_scorecards=tables["live_scorecards"],
        service_return_summary=tables["service_return_summary"],
        pressure_summary=tables["pressure_summary"],
        momentum_chart_data=tables["momentum_chart_data"],
        momentum_badges=tables["momentum_badges"],
        probability_scorecards=tables["probability_scorecards"],
        probability_band_table=tables["probability_band_table"],
        match_outcome_prediction=tables["match_outcome_prediction"],
        matt_adjusted_summary=tables["matt_adjusted_summary"],
        matt_adjusted_components=tables["matt_adjusted_components"],
    )
    comparison_view = render_player_comparison_view(
        selected_match_id=selected_match_id,
        comparison_matrix=tables["comparison_matrix"],
        style_matchup_summary=tables["style_matchup_summary"],
        head_to_head_display=tables["head_to_head_display"],
    )
    tournament_view = render_tournament_view(
        selected_tour=selected_tour,
        selected_tournament_id=selected_tournament_id,
        tournament_scorecards=tables["tournament_scorecards"],
        live_scorecards=tables["live_scorecards"],
        live_context_summary=tables["live_context_summary"],
    )
    historical_view = render_historical_view(
        selected_match_id=selected_match_id,
        live_context_summary=tables["live_context_summary"],
        form_trend_table=tables["form_trend_table"],
        surface_trend_table=tables["surface_trend_table"],
        historical_timeline_table=tables["historical_timeline_table"],
        historical_comparison_summary=tables["historical_comparison_summary"],
    )

    assert home_view is not None
    assert live_view is not None
    assert comparison_view is not None
    assert tournament_view is not None
    assert historical_view is not None
