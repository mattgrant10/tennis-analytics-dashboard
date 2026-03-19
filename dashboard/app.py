from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
from dash import ALL, Dash, Input, Output, State, callback_context, dcc, html

from dashboard.components import (
    build_filter_bar,
    build_live_context_panel,
    build_match_scorecards,
)
from dashboard.theme import (
    COLORS,
    HEADER_SUBTITLE_STYLE,
    HEADER_TITLE_STYLE,
    PAGE_STYLE,
    TAB_SELECTED_STYLE,
    TAB_STYLE,
    TABS_STYLE,
)
from dashboard.views import (
    render_historical_view,
    render_home_view,
    render_live_match_view,
    render_player_comparison_view,
    render_synthetic_lab_view,
    render_tournament_view,
)
from tennis_analytics.compute.synthetic import build_synthetic_simulation_bundle
from tennis_analytics.data_ingestion.config import load_data_config
from tennis_analytics.pipeline import run_pipeline
from tennis_analytics.utils.config import load_app_config
from tennis_analytics.utils.diagnostics import DiagnosticsCollector
from tennis_analytics.utils.logging import configure_logging
from tennis_analytics.visualizations.theme import register_plotly_theme


APP_CONFIG = load_app_config()
LOGGER = configure_logging(APP_CONFIG)


def _utc_now_text() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _safe_id(name: str) -> str:
    safe = "".join(ch if ch.isalnum() else "-" for ch in str(name).lower())
    while "--" in safe:
        safe = safe.replace("--", "-")
    return safe.strip("-")


def _current_source_mode() -> str:
    return os.getenv("TENNIS_ANALYTICS_DASHBOARD_SOURCE", "pipeline").strip().lower()


def _current_ingestion_provider() -> str:
    configured = load_data_config().data.default_source
    return os.getenv("TENNIS_ANALYTICS_SOURCE_PROVIDER", configured).strip().lower()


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
    provider_name = _current_ingestion_provider()
    artifacts = run_pipeline(APP_CONFIG, LOGGER, provider_name=provider_name)
    return {
        "tables": _serialize_tables(artifacts.tables),
        "diagnostics_summary": _serialize_frame(artifacts.diagnostics.summary_frame()),
        "diagnostics_events": _serialize_frame(artifacts.diagnostics.events_frame()),
        "last_refresh": _utc_now_text(),
        "mode": APP_CONFIG.app.product_mode,
        "source_mode": "pipeline",
        "provider_name": provider_name,
    }


def _run_synthetic_payload() -> dict:
    diagnostics = DiagnosticsCollector(config=APP_CONFIG, logger=LOGGER)
    backend = os.getenv("TENNIS_ANALYTICS_SYNTHETIC_BACKEND")
    bundle = build_synthetic_simulation_bundle(
        num_players=24,
        num_matches=12,
        seed=42,
        draws=5000,
        requested_backend=backend,
        diagnostics=diagnostics,
    )
    return {
        "tables": _serialize_tables(bundle),
        "diagnostics_summary": _serialize_frame(diagnostics.summary_frame()),
        "diagnostics_events": _serialize_frame(diagnostics.events_frame()),
        "last_refresh": _utc_now_text(),
        "mode": APP_CONFIG.app.product_mode,
        "source_mode": "synthetic",
        "provider_name": "synthetic",
    }


def _build_payload() -> dict:
    source_mode = _current_source_mode()
    if source_mode == "synthetic":
        return _run_synthetic_payload()
    return _run_pipeline_payload()


def _option_list(values: list[tuple[str, str]]) -> list[dict]:
    return [{"label": label, "value": value} for label, value in values]


def _resolve_value(current_value, options: list[dict]) -> str | None:
    available = [item["value"] for item in options]
    if current_value in available:
        return current_value
    return available[0] if available else None


def _build_tabs():
    tabs = [
        dcc.Tab(label="Overview", value="overview", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
        dcc.Tab(label="Live Match", value="live", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
        dcc.Tab(label="Comparison", value="comparison", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
        dcc.Tab(label="Tournament", value="tournament", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
        dcc.Tab(label="Historical", value="historical", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
        dcc.Tab(label="Synthetic Lab", value="synthetic", style=TAB_STYLE, selected_style=TAB_SELECTED_STYLE),
    ]
    if APP_CONFIG.app.dashboard.enable_diagnostics_panel or APP_CONFIG.app.product_mode == "test":
        tabs.append(
            dcc.Tab(
                label="Diagnostics",
                value="diagnostics",
                style=TAB_STYLE,
                selected_style=TAB_SELECTED_STYLE,
            )
        )
    return tabs


INITIAL_PAYLOAD = _build_payload()

app = Dash(__name__, suppress_callback_exceptions=True)
app.title = "Tennis Analytics Dashboard"
register_plotly_theme()

app.layout = html.Div(
    [
        html.Div(
            [
                html.Div(
                    [
                        html.H1(
                            APP_CONFIG.app.name,
                            style=HEADER_TITLE_STYLE,
                        ),
                        html.Div(
                            "Internal tennis analytics dashboard with preserved live match context, diagnostics, and compute-aware model execution.",
                            style=HEADER_SUBTITLE_STYLE,
                        ),
                    ]
                ),
                html.Div(
                    [
                        html.Div(
                            "Source",
                            style={"fontSize": "11px", "color": COLORS["text_muted"]},
                        ),
                        html.Div(
                            _current_source_mode().upper(),
                            style={
                                "fontSize": "16px",
                                "fontWeight": "800",
                                "padding": "6px 10px",
                                "borderRadius": "999px",
                                "backgroundColor": COLORS["panel_alt"],
                                "border": f"1px solid {COLORS['border']}",
                                "color": COLORS["text_primary"],
                            },
                        ),
                        html.Div(
                            _current_ingestion_provider().replace("_", " ").upper(),
                            style={
                                "fontSize": "11px",
                                "color": COLORS["text_muted"],
                            },
                        ),
                    ],
                    style={
                        "display": "flex",
                        "flexDirection": "column",
                        "alignItems": "flex-end",
                        "gap": "4px",
                    },
                ),
            ],
            style={
                "display": "flex",
                "justifyContent": "space-between",
                "alignItems": "flex-start",
                "marginBottom": "18px",
            },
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
                    style={"fontSize": "12px", "fontWeight": "600", "color": COLORS["text_secondary"]},
                ),
                html.Progress(
                    id="refresh-cycle-progress",
                    value="0",
                    max=str(max(APP_CONFIG.app.dashboard.refresh_interval_seconds, 1)),
                    style={
                        "width": "100%",
                        "height": "18px",
                        "accentColor": COLORS["accent"],
                        "backgroundColor": COLORS["panel_alt"],
                    },
                ),
                html.Div(
                    id="refresh-cycle-label",
                    children=(
                        f"Next auto-refresh in "
                        f"{APP_CONFIG.app.dashboard.refresh_interval_seconds}s"
                    ),
                    style={
                        "fontSize": "12px",
                        "color": COLORS["text_secondary"],
                        "marginTop": "4px",
                    },
                ),
            ],
            style={
                "backgroundColor": COLORS["panel"],
                "border": f"1px solid {COLORS['border']}",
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
            style=TABS_STYLE,
            colors={
                "border": COLORS["border"],
                "primary": COLORS["accent"],
                "background": COLORS["background"],
            },
        ),
        dcc.Loading(
            children=html.Div(id="tab-content", style={"marginTop": "16px"}),
            type="default",
            color=COLORS["accent"],
        ),
    ],
    style=PAGE_STYLE,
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
        payload = _build_payload()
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
    return str(value), f"Next auto-refresh in {remaining}s"


@app.callback(
    Output("tour-filter", "options"),
    Output("tour-filter", "value"),
    Output("tournament-filter", "options"),
    Output("tournament-filter", "value"),
    Output("match-filter", "options"),
    Output("match-filter", "value"),
    Output("main-tabs", "value"),
    Input("table-store", "data"),
    Input(
        {
            "type": "match-select-button",
            "match_id": ALL,
            "tour": ALL,
            "tournament_id": ALL,
            "target_tab": ALL,
        },
        "n_clicks",
    ),
    Input(
        {
            "type": "tournament-select-button",
            "tour": ALL,
            "tournament_id": ALL,
            "target_tab": ALL,
        },
        "n_clicks",
    ),
    State("tour-filter", "value"),
    State("tournament-filter", "value"),
    State("match-filter", "value"),
    State("main-tabs", "value"),
)
def sync_filter_options(
    store_data,
    _match_button_clicks,
    _tournament_button_clicks,
    selected_tour,
    selected_tournament_id,
    selected_match_id,
    active_tab,
):
    source_mode = (store_data or {}).get("source_mode", "pipeline")
    if source_mode != "pipeline":
        return [], None, [], None, [], None, active_tab

    tables = _deserialize_tables(store_data)
    live_scorecards = tables.get("live_scorecards", pd.DataFrame())
    tournament_scorecards = tables.get("tournament_scorecards", pd.DataFrame())

    if live_scorecards.empty and tournament_scorecards.empty:
        return [], None, [], None, [], None, active_tab

    triggered = callback_context.triggered_id
    if isinstance(triggered, dict):
        selected_tour = triggered.get("tour", selected_tour)
        selected_tournament_id = triggered.get("tournament_id", selected_tournament_id)
        active_tab = triggered.get("target_tab", active_tab)
        if triggered.get("type") == "match-select-button":
            selected_match_id = triggered.get("match_id", selected_match_id)
        elif triggered.get("type") == "tournament-select-button":
            selected_match_id = None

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
        active_tab,
    )


@app.callback(
    Output("selected-match-context-shell", "children"),
    Input("table-store", "data"),
    Input("match-filter", "value"),
)
def update_selected_match_context(store_data, selected_match_id):
    source_mode = (store_data or {}).get("source_mode", "pipeline")
    if source_mode != "pipeline":
        return html.Div(
            [
                html.Div(
                    "Synthetic source active",
                    style={"fontSize": "22px", "fontWeight": "800", "marginBottom": "8px"},
                ),
                html.Div(
                    "The dashboard is currently showing the synthetic Monte Carlo harness. Open the Synthetic Lab tab for the full view.",
                    style={"fontSize": "13px", "color": COLORS["text_secondary"]},
                ),
            ],
            style={
                "backgroundColor": COLORS["panel"],
                "border": f"1px solid {COLORS['border']}",
                "borderRadius": "14px",
                "padding": "14px",
                "marginBottom": "16px",
            },
        )

    tables = _deserialize_tables(store_data)
    live_context_summary = tables.get("live_context_summary", pd.DataFrame())
    live_scorecards = tables.get("live_scorecards", pd.DataFrame())

    if not selected_match_id:
        return html.Div(
            "Select a match to pin live context here.",
            style={
                "backgroundColor": COLORS["panel"],
                "border": f"1px solid {COLORS['border']}",
                "borderRadius": "14px",
                "padding": "14px",
                "marginBottom": "16px",
                "color": COLORS["text_secondary"],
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
                style={"fontSize": "22px", "fontWeight": "800", "marginBottom": "10px"},
            ),
            build_match_scorecards(selected_scorecard, max_cards=1, highlight_primary=True),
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
                    "backgroundColor": COLORS["panel"],
                    "border": f"1px solid {COLORS['border']}",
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
    source_mode = (store_data or {}).get("source_mode", "pipeline")

    if source_mode == "synthetic":
        if active_tab == "synthetic":
            return render_synthetic_lab_view(
                synthetic_player_profiles=tables.get("synthetic_player_profiles", pd.DataFrame()),
                synthetic_match_inputs=tables.get("synthetic_match_inputs", pd.DataFrame()),
                synthetic_match_results=tables.get("synthetic_match_results", pd.DataFrame()),
                synthetic_backend_summary=tables.get("synthetic_backend_summary", pd.DataFrame()),
                synthetic_summary_statistics=tables.get("synthetic_summary_statistics", pd.DataFrame()),
            )
        if active_tab == "diagnostics":
            return _build_diagnostics_view(store_data)
        return html.Div(
            "Synthetic source is active. Open the Synthetic Lab tab to inspect synthetic inputs, probabilities, and backend behavior.",
            style={
                "padding": "16px",
                "backgroundColor": COLORS["panel"],
                "border": f"1px solid {COLORS['border']}",
                "borderRadius": "14px",
                "color": COLORS["text_secondary"],
            },
        )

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
    matt_adjusted_summary = tables.get("matt_adjusted_summary", pd.DataFrame())
    matt_adjusted_components = tables.get("matt_adjusted_components", pd.DataFrame())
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
            matt_adjusted_summary=matt_adjusted_summary,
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
            matt_adjusted_summary=matt_adjusted_summary,
            matt_adjusted_components=matt_adjusted_components,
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

    if active_tab == "synthetic":
        return html.Div(
            "Synthetic Lab is only populated when TENNIS_ANALYTICS_DASHBOARD_SOURCE=synthetic is set.",
            style={
                "padding": "16px",
                "backgroundColor": COLORS["panel"],
                "border": f"1px solid {COLORS['border']}",
                "borderRadius": "14px",
                "color": COLORS["text_secondary"],
            },
        )

    return html.Div(
        "Unknown tab.",
        style={"padding": "16px", "color": COLORS["text_secondary"]},
    )


if __name__ == "__main__":
    app.run(
        host=APP_CONFIG.app.dashboard.host,
        port=APP_CONFIG.app.dashboard.port,
        debug=APP_CONFIG.app.product_mode != "prod",
    )
