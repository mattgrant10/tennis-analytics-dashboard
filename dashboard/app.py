from __future__ import annotations

import pandas as pd
from dash import Dash, dcc, html
import dash_ag_grid as dag

from tennis_analytics.pipeline import run_pipeline
from tennis_analytics.utils.config import load_app_config
from tennis_analytics.utils.logging import configure_logging


def _records(df: pd.DataFrame) -> list[dict]:
    if df.empty:
        return []
    return df.where(pd.notna(df), None).to_dict(orient="records")


def _grid(df: pd.DataFrame, grid_id: str, height: str = "280px"):
    if df.empty and len(df.columns) == 0:
        return html.Div("Empty table.")

    return dag.AgGrid(
        id=grid_id,
        columnDefs=[{"field": col, "sortable": True, "filter": True, "resizable": True} for col in df.columns],
        rowData=_records(df),
        defaultColDef={
            "sortable": True,
            "filter": True,
            "resizable": True,
            "floatingFilter": True,
        },
        dashGridOptions={"pagination": True, "paginationPageSize": 10},
        className="ag-theme-alpine",
        style={"height": height, "width": "100%"},
    )


def _build_layout():
    config = load_app_config()
    logger = configure_logging(config)
    artifacts = run_pipeline(config, logger)

    diagnostics_summary = artifacts.diagnostics.summary_frame()
    diagnostics_events = artifacts.diagnostics.events_frame()

    table_sections = []
    for name, df in artifacts.tables.items():
        table_sections.append(
            html.Div(
                [
                    html.H3(name),
                    html.P(f"rows={df.shape[0]} | cols={df.shape[1]}"),
                    _grid(df, f"grid-{name}"),
                ],
                style={"marginBottom": "32px"},
            )
        )

    diagnostics_sections = [
        html.H3("Diagnostics Summary"),
        _grid(diagnostics_summary, "diagnostics-summary"),
        html.H3("Event Log"),
        _grid(diagnostics_events, "diagnostics-events"),
    ]

    if config.app.product_mode == "test" or config.app.dashboard.enable_diagnostics_panel:
        for idx, item in enumerate(artifacts.diagnostics.tables):
            head_df = pd.DataFrame(item.head, columns=item.columns)
            tail_df = pd.DataFrame(item.tail, columns=item.columns)

            diagnostics_sections.append(
                html.Details(
                    [
                        html.Summary(
                            f"{item.stage} :: {item.operation} :: {item.name} "
                            f"(rows={item.rows}, cols={item.cols})"
                        ),
                        html.P(f"notes={item.notes}"),
                        html.H4("Head"),
                        _grid(head_df, f"diag-head-{idx}", height="220px"),
                        html.H4("Tail"),
                        _grid(tail_df, f"diag-tail-{idx}", height="220px"),
                    ],
                    style={"marginBottom": "24px"},
                )
            )

    return html.Div(
        [
            html.H1(config.app.name),
            html.P(
                f"mode={config.app.product_mode} | framework={config.app.dashboard.framework}"
            ),
            html.Progress(
                value=100,
                max=100,
                style={"width": "100%", "height": "20px", "marginBottom": "12px"},
            ),
            html.Small(
                "Pipeline progress is shown live in the CLI; this bar represents the completed refresh state rendered in the dashboard."
            ),
            dcc.Tabs(
                [
                    dcc.Tab(label="Tables", children=table_sections),
                    dcc.Tab(label="Diagnostics", children=diagnostics_sections),
                ]
            ),
        ],
        style={"padding": "24px", "fontFamily": "Arial, sans-serif"},
    )


def create_app() -> Dash:
    app = Dash(__name__, suppress_callback_exceptions=True)
    app.title = "Tennis Analytics Dashboard"
    app.layout = dcc.Loading(children=_build_layout(), type="default")
    return app


app = create_app()

if __name__ == "__main__":
    config = load_app_config()
    app.run(
        host=config.app.dashboard.host,
        port=config.app.dashboard.port,
        debug=config.app.product_mode != "prod",
    )