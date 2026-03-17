from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
from dash import Dash, Input, Output, State, callback_context, dcc, html

from dashboard.components import (
    build_dataframe_panel,
    build_filter_bar,
    build_live_context_panel,
    build_match_scorecards,
)
from dashboard.views import (
    render_historical_view,
    render_home_view,
    render_live_match_view,
    render_player_comparison_view,
    render_tournament_view,
)
from tennis_analytics.pipeline import run_pipeline
from tennis_analytics.utils.config import load_app_config
from tennis_analytics.utils.logging import configure_logging


APP_CONFIG = load_app_config()
LOGGER = configure_logging(APP_CONFIG)


def _utc_now_text() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _safe_id(name: str) -> str:
    safe = "".join(ch if ch.isalnum() else "-" for ch in str(name).lower())
    while "--" in safe:
        safe = safe.replace("--", "-")
    return safe.strip("-")


def _serialize_frame(df: pd.DataFrame) -> dict:
    return {
        "columns": [str(col) for col in df.columns],
        "records": df.where(pd.notna(df), None).to_dict(orient="records"),
    }


def _deserialize_frame(payload: dict | None) -> pd.DataFrame:
    if not payload:
        return pd.DataFrame()
    columns = payload.get("columns", [])
    records = payload.get("records", [])
    df = pd.DataFrame(records)
    if columns:
        df = df.reindex(columns=columns)
    return df


def _serialize_tables(tables: dict[str, pd.DataFrame]) -> dict[str, dict]:
    return {name: _serialize_frame(df) for name, df in tables.items()}


def _deserialize_tables(payload: dict | None) -> dict[str, pd.DataFrame]:
    if not payload:
        return {}
    tables_payload = payload.get("tables", {})
    return {
        name: _deserialize_frame(table_payload)
        for name, table_payload in tables_payload.items()
    }


def _run_pipeline_payload() -> dict:
    artifacts = run_pipeline(APP_CONFIG, LOGGER)
    return {
        "tables": _serialize_tables(artifacts.tables),
        "diagnostics_summary": _serialize_frame(artifacts.diagnostics.summary_frame()),
        "diagnostics_events": _serialize_frame(artifacts.diagnostics.events_frame()),
        "last_refresh": _utc_now_text(),
        "mode": APP_CONFIG.app.product_mode,
    }


def _option_list(values: list[tuple[str, str]]) -> list[dict]:
    return [{"label": label, "value": value} for label, value in values]


def _resolve_value(current_value, options: list[dict]) -> str | None:
    available = [item["value"] for item in options]
    if current_value in available:
        return current_value
    return available[0] if available else None


def _build_tabs():
    tabs = [
        dcc.Tab(label="Overview", value="overview"),
        dcc.Tab(label="Live Match", value="live"),
        dcc.Tab(label="Comparison", value="comparison"),
        dcc.Tab(label="Tournament", value="tournament"),
        dcc.Tab(label="Historical", value="historical"),
    ]
    if APP_CONFIG.app.dashboard.enable_diagnostics_panel or APP_CONFIG.app.product_mode == "test":
        tabs.append(dcc.Tab(label="Diagnostics", value="diagnostics"))
    return tabs


INITIAL_PAYLOAD = _run_pipeline_payload()

app = Dash(__name__, suppress_callback_exceptions=True)
app.title = "Tennis Analytics Dashboard"

app.layout = html.Div(
    [
        html.Div(
            [
                html.H1(
                    APP_CONFIG.app.name,
                    style={"marginBottom": "4px"},
                ),
                html.Div(
                    "Internal tennis analytics dashboard with preserved live match context, diagnostics, and compute-aware model execution.",
                    style={"fontSize": "14px", "color": "#475569"},
                ),
            ],
            style={"marginBottom": "18px"},
        ),
        build_filter_bar(
            last_refresh_text=f"Last refresh: {INITIAL_PAYLOAD['last_refresh']}",
            mode_label=APP_CONFIG.app.product_mode,
            refresh_seconds=APP_CONFIG.app.dashboard.refresh_interval_seconds,
        ),
        html.Div(
            [
                html.Div(
                    "Refresh cycle",
                    style={"fontSize": "12px", "fontWeight": "600", "color": "#475569"},
                ),
                html.Progress(
                    id="refresh-cycle-progress",
                    value=0,
                    max=max(APP_CONFIG.app.dashboard.refresh_interval_seconds, 1),
                    style={"width": "100%", "height": "18px"},
                ),
                html.Div(
                    id="refresh-cycle-label",
                    children=(
                        f"Next auto-refresh in "
                        f"{APP_CONFIG.app.dashboard.refresh_interval_seconds}s"
                    ),
                    style={"fontSize": "12px", "color": "#475569", "marginTop": "4px"},
                ),
            ],
            style={
                "backgroundColor": "#f8fafc",
                "border": "1px solid #e2e8f0",
                "borderRadius": "12px",
                "padding": "10px 12px",
                "marginBottom": "16px",
            },
        ),
        dcc.Store(id="table-store", data=INITIAL_PAYLOAD),
        dcc.Interval(
            id="refresh-interval",
            interval=APP_CONFIG.app.dashboard.refresh_interval_seconds * 1000,
            n_intervals=0,
        ),
        dcc.Interval(
            id="progress-interval",
            interval=1000,
            n_intervals=0,
        ),
        html.Div(id="selected-match-context-shell"),
        dcc.Tabs(
            id="main-tabs",
            value="overview",
            children=_build_tabs(),
        ),
        dcc.Loading(
            children=html.Div(id="tab-content", style={"marginTop": "16px"}),
            type="default",
        ),
    ],
    style={
        "padding": "24px",
        "fontFamily": "Arial, sans-serif",
        "backgroundColor": "#f1f5f9",
        "minHeight": "100vh",
    },
)


@app.callback(
    Output("table-store", "data"),
    Output("refresh-status", "children"),
    Input("refresh-button", "n_clicks"),
    Input("refresh-interval", "n_intervals"),
    State("table-store", "data"),
    prevent_initial_call=True,
)
def refresh_pipeline_data(_n_clicks, _n_intervals, current_payload):
    trigger = callback_context.triggered[0]["prop_id"].split(".")[0]

    try:
        payload = _run_pipeline_payload()
        status = f"Last refresh: {payload['last_refresh']} ({trigger})"
        return payload, status
    except Exception as exc:
        fallback_status = (
            f"Refresh failed at {_utc_now_text()} | using previous data | error={exc}"
        )
        return current_payload, fallback_status


@app.callback(
    Output("refresh-cycle-progress", "value"),
    Output("refresh-cycle-label", "children"),
    Input("progress-interval", "n_intervals"),
)
def update_refresh_cycle(n_intervals: int):
    interval_seconds = max(APP_CONFIG.app.dashboard.refresh_interval_seconds, 1)
    value = n_intervals % interval_seconds
    remaining = interval_seconds - value
    return value, f"Next auto-refresh in {remaining}s"


@app.callback(
    Output("tour-filter", "options"),
    Output("tour-filter", "value"),
    Output("tournament-filter", "options"),
    Output("tournament-filter", "value"),
    Output("match-filter", "options"),
    Output("match-filter", "value"),
    Input("table-store", "data"),
    State("tour-filter", "value"),
    State("tournament-filter", "value"),
    State("match-filter", "value"),
)
def sync_filter_options(store_data, selected_tour, selected_tournament_id, selected_match_id):
    tables = _deserialize_tables(store_data)
    live_scorecards = tables.get("live_scorecards", pd.DataFrame())
    tournament_scorecards = tables.get("tournament_scorecards", pd.DataFrame())

    if live_scorecards.empty and tournament_scorecards.empty:
        return [], None, [], None, [], None

    tour_values = sorted(
        set(
            live_scorecards["tour"].dropna().astype(str).tolist()
            + tournament_scorecards["tour"].dropna().astype(str).tolist()
        )
    )
    tour_options = _option_list([(value, value) for value in tour_values])
    selected_tour = _resolve_value(selected_tour, tour_options)

    tournament_source = tournament_scorecards.copy()
    if selected_tour and "tour" in tournament_source.columns:
        tournament_source = tournament_source[tournament_source["tour"] == selected_tour].copy()

    tournament_options = _option_list(
        [
            (
                f"{row['tournament_name']} ({row['round']})",
                row["tournament_id"],
            )
            for _, row in tournament_source.iterrows()
        ]
    )
    selected_tournament_id = _resolve_value(selected_tournament_id, tournament_options)

    match_source = live_scorecards.copy()
    if selected_tour and "tour" in match_source.columns:
        match_source = match_source[match_source["tour"] == selected_tour].copy()
    if selected_tournament_id and "tournament_id" in match_source.columns:
        match_source = match_source[
            match_source["tournament_id"] == selected_tournament_id
        ].copy()

    match_options = _option_list(
        [
            (
                f"{row['player_a_name']} vs {row['player_b_name']} | {row['scoreline_display']}",
                row["match_id"],
            )
            for _, row in match_source.iterrows()
        ]
    )
    selected_match_id = _resolve_value(selected_match_id, match_options)

    return (
        tour_options,
        selected_tour,
        tournament_options,
        selected_tournament_id,
        match_options,
        selected_match_id,
    )


@app.callback(
    Output("selected-match-context-shell", "children"),
    Input("table-store", "data"),
    Input("match-filter", "value"),
)
def update_selected_match_context(store_data, selected_match_id):
    tables = _deserialize_tables(store_data)
    live_context_summary = tables.get("live_context_summary", pd.DataFrame())
    live_scorecards = tables.get("live_scorecards", pd.DataFrame())

    if not selected_match_id:
        return html.Div(
            "Select a match to pin live context here.",
            style={
                "backgroundColor": "#ffffff",
                "border": "1px solid #e2e8f0",
                "borderRadius": "14px",
                "padding": "14px",
                "marginBottom": "16px",
                "color": "#475569",
            },
        )

    selected_context = live_context_summary[
        live_context_summary["match_id"] == selected_match_id
    ].copy()
    selected_scorecard = live_scorecards[
        live_scorecards["match_id"] == selected_match_id
    ].copy()

    return html.Div(
        [
            html.Div(
                "Pinned live match context",
                style={"fontSize": "22px", "fontWeight": "700", "marginBottom": "10px"},
            ),
            build_match_scorecards(selected_scorecard, max_cards=1),
            html.Div(style={"height": "12px"}),
            build_live_context_panel(selected_context),
        ],
        style={"marginBottom": "8px"},
    )


def _build_diagnostics_view(store_data: dict):
    tables = _deserialize_tables(store_data)
    diagnostics_summary = _deserialize_frame(store_data.get("diagnostics_summary"))
    diagnostics_events = _deserialize_frame(store_data.get("diagnostics_events"))

    sections = [
        build_dataframe_panel(
            "Diagnostics summary",
            diagnostics_summary,
            panel_id="diagnostics-summary-grid",
            subtitle="Every captured table and stage-level metadata recorded by the diagnostics collector.",
            height="260px",
        ),
        build_dataframe_panel(
            "Diagnostics event log",
            diagnostics_events,
            panel_id="diagnostics-events-grid",
            subtitle="Structured event log emitted during pipeline execution.",
            height="300px",
        ),
    ]

    for name, df in tables.items():
        safe = _safe_id(name)
        sections.append(
            html.Details(
                [
                    html.Summary(
                        f"{name} | rows={df.shape[0]} | cols={df.shape[1]}",
                        style={
                            "fontWeight": "700",
                            "cursor": "pointer",
                            "padding": "8px 0",
                        },
                    ),
                    build_dataframe_panel(
                        f"{name} — full table",
                        df,
                        panel_id=f"diagnostics-full-{safe}",
                        subtitle="Full table output.",
                        height="280px",
                    ),
                    build_dataframe_panel(
                        f"{name} — head",
                        df.head(8),
                        panel_id=f"diagnostics-head-{safe}",
                        subtitle="Beginning of the table.",
                        height="220px",
                    ),
                    build_dataframe_panel(
                        f"{name} — tail",
                        df.tail(8),
                        panel_id=f"diagnostics-tail-{safe}",
                        subtitle="End of the table.",
                        height="220px",
                    ),
                ],
                open=False,
                style={
                    "backgroundColor": "#ffffff",
                    "border": "1px solid #e2e8f0",
                    "borderRadius": "14px",
                    "padding": "10px 14px",
                    "marginBottom": "14px",
                },
            )
        )

    return html.Div(sections)


@app.callback(
    Output("tab-content", "children"),
    Input("main-tabs", "value"),
    Input("table-store", "data"),
    Input("tour-filter", "value"),
    Input("tournament-filter", "value"),
    Input("match-filter", "value"),
)
def render_tab_content(active_tab, store_data, selected_tour, selected_tournament_id, selected_match_id):
    tables = _deserialize_tables(store_data)

    tournament_scorecards = tables.get("tournament_scorecards", pd.DataFrame())
    live_scorecards = tables.get("live_scorecards", pd.DataFrame())
    compute_backend_status = tables.get("compute_backend_status", pd.DataFrame())
    live_context_summary = tables.get("live_context_summary", pd.DataFrame())
    service_return_summary = tables.get("service_return_summary", pd.DataFrame())
    pressure_summary = tables.get("pressure_summary", pd.DataFrame())
    momentum_chart_data = tables.get("momentum_chart_data", pd.DataFrame())
    momentum_badges = tables.get("momentum_badges", pd.DataFrame())
    probability_scorecards = tables.get("probability_scorecards", pd.DataFrame())
    probability_band_table = tables.get("probability_band_table", pd.DataFrame())
    match_outcome_prediction = tables.get("match_outcome_prediction", pd.DataFrame())
    comparison_matrix = tables.get("comparison_matrix", pd.DataFrame())
    style_matchup_summary = tables.get("style_matchup_summary", pd.DataFrame())
    head_to_head_display = tables.get("head_to_head_display", pd.DataFrame())
    form_trend_table = tables.get("form_trend_table", pd.DataFrame())
    surface_trend_table = tables.get("surface_trend_table", pd.DataFrame())
    historical_timeline_table = tables.get("historical_timeline_table", pd.DataFrame())
    historical_comparison_summary = tables.get("historical_comparison_summary", pd.DataFrame())

    if active_tab == "overview":
        return render_home_view(
            tournament_scorecards=tournament_scorecards,
            live_scorecards=live_scorecards,
            compute_backend_status=compute_backend_status,
        )

    if active_tab == "live":
        return render_live_match_view(
            selected_match_id=selected_match_id,
            live_context_summary=live_context_summary,
            live_scorecards=live_scorecards,
            service_return_summary=service_return_summary,
            pressure_summary=pressure_summary,
            momentum_chart_data=momentum_chart_data,
            momentum_badges=momentum_badges,
            probability_scorecards=probability_scorecards,
            probability_band_table=probability_band_table,
            match_outcome_prediction=match_outcome_prediction,
        )

    if active_tab == "comparison":
        return render_player_comparison_view(
            selected_match_id=selected_match_id,
            comparison_matrix=comparison_matrix,
            style_matchup_summary=style_matchup_summary,
            head_to_head_display=head_to_head_display,
        )

    if active_tab == "tournament":
        return render_tournament_view(
            selected_tour=selected_tour,
            selected_tournament_id=selected_tournament_id,
            tournament_scorecards=tournament_scorecards,
            live_scorecards=live_scorecards,
            live_context_summary=live_context_summary,
        )

    if active_tab == "historical":
        return render_historical_view(
            selected_match_id=selected_match_id,
            live_context_summary=live_context_summary,
            form_trend_table=form_trend_table,
            surface_trend_table=surface_trend_table,
            historical_timeline_table=historical_timeline_table,
            historical_comparison_summary=historical_comparison_summary,
        )

    if active_tab == "diagnostics":
        return _build_diagnostics_view(store_data)

    return html.Div("Unknown tab.", style={"padding": "16px", "color": "#475569"})


if __name__ == "__main__":
    app.run(
        host=APP_CONFIG.app.dashboard.host,
        port=APP_CONFIG.app.dashboard.port,
        debug=APP_CONFIG.app.product_mode != "prod",
    )