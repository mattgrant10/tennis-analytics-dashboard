from __future__ import annotations

from typing import Iterable

import dash_ag_grid as dag
import pandas as pd
from dash import dcc, html


_PANEL_STYLE = {
    "backgroundColor": "#ffffff",
    "border": "1px solid #e2e8f0",
    "borderRadius": "14px",
    "padding": "14px",
    "boxShadow": "0 1px 3px rgba(15, 23, 42, 0.08)",
    "marginBottom": "16px",
}


def _records(df: pd.DataFrame) -> list[dict]:
    if df.empty:
        return []
    return df.where(pd.notna(df), None).to_dict(orient="records")


def _grid(
    df: pd.DataFrame,
    *,
    grid_id: str,
    height: str = "300px",
    page_size: int = 10,
):
    if df.empty and len(df.columns) == 0:
        return html.Div("No data available.", style={"color": "#475569"})

    return dag.AgGrid(
        id=grid_id,
        columnDefs=[
            {"field": str(col), "sortable": True, "filter": True, "resizable": True}
            for col in df.columns
        ],
        rowData=_records(df),
        defaultColDef={
            "sortable": True,
            "filter": True,
            "resizable": True,
            "floatingFilter": True,
            "wrapText": True,
            "autoHeight": True,
        },
        dashGridOptions={
            "pagination": True,
            "paginationPageSize": page_size,
            "domLayout": "normal",
        },
        className="ag-theme-alpine",
        style={"height": height, "width": "100%"},
    )


def build_dataframe_panel(
    title: str,
    df: pd.DataFrame,
    *,
    panel_id: str,
    subtitle: str | None = None,
    height: str = "300px",
):
    return html.Div(
        [
            html.Div(
                [
                    html.Div(title, style={"fontSize": "18px", "fontWeight": "700"}),
                    html.Div(
                        subtitle or f"rows={df.shape[0]} | cols={df.shape[1]}",
                        style={"fontSize": "12px", "color": "#475569"},
                    ),
                ],
                style={"marginBottom": "10px"},
            ),
            _grid(df, grid_id=panel_id, height=height),
        ],
        style=_PANEL_STYLE,
    )


def build_metric_strip(items: Iterable[tuple[str, object]]):
    cards = []
    for label, value in items:
        cards.append(
            html.Div(
                [
                    html.Div(
                        label,
                        style={"fontSize": "12px", "color": "#475569", "marginBottom": "4px"},
                    ),
                    html.Div(
                        "—" if value is None else str(value),
                        style={"fontSize": "20px", "fontWeight": "700"},
                    ),
                ],
                style={
                    "backgroundColor": "#f8fafc",
                    "border": "1px solid #e2e8f0",
                    "borderRadius": "12px",
                    "padding": "12px",
                    "minWidth": "140px",
                    "flex": "1 1 160px",
                },
            )
        )

    return html.Div(
        cards,
        style={"display": "flex", "gap": "12px", "flexWrap": "wrap", "marginBottom": "16px"},
    )


def build_figure_panel(
    title: str,
    figure,
    *,
    graph_id: str,
    subtitle: str | None = None,
    height: int = 320,
):
    return html.Div(
        [
            html.Div(
                [
                    html.Div(title, style={"fontSize": "18px", "fontWeight": "700"}),
                    html.Div(
                        subtitle or "",
                        style={"fontSize": "12px", "color": "#475569"},
                    ),
                ],
                style={"marginBottom": "8px"},
            ),
            dcc.Graph(
                id=graph_id,
                figure=figure,
                style={"height": f"{height}px"},
                config={"displayModeBar": False},
            ),
        ],
        style=_PANEL_STYLE,
    )