from __future__ import annotations

from typing import Iterable

import pandas as pd
from dash import dcc, html, dash_table

from dashboard.theme import (
    COLORS,
    METRIC_CARD_STYLE,
    METRIC_LABEL_STYLE,
    METRIC_VALUE_STYLE,
    PANEL_STYLE,
    PANEL_SUBTITLE_STYLE,
    PANEL_TITLE_STYLE,
)


_PANEL_STYLE = PANEL_STYLE
_SUBTITLE_STYLE = PANEL_SUBTITLE_STYLE
_TITLE_STYLE = PANEL_TITLE_STYLE

try:
    import dash_ag_grid as dag
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    dag = None


def _records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    return df.where(pd.notna(df), None).to_dict(orient="records")


def _grid(
    df: pd.DataFrame,
    *,
    grid_id: str,
    height: str = "300px",
    page_size: int = 10,
):
    if df is None:
        df = pd.DataFrame()

    if df.empty and len(df.columns) == 0:
        return html.Div(
            "No data available.",
            style={"color": PANEL_SUBTITLE_STYLE["color"], "padding": "8px 0"},
        )

    if dag is None:
        return dash_table.DataTable(
            id=grid_id,
            columns=[{"name": str(col), "id": str(col)} for col in df.columns],
            data=_records(df),
            page_size=page_size,
            sort_action="native",
            filter_action="native",
            style_table={
                "height": height,
                "overflowX": "auto",
                "overflowY": "auto",
                "border": f"1px solid {COLORS['border']}",
                "borderRadius": "12px",
            },
            style_header={
                "backgroundColor": COLORS["panel_alt"],
                "color": COLORS["text_primary"],
                "fontWeight": "700",
                "border": f"1px solid {COLORS['border']}",
            },
            style_cell={
                "backgroundColor": COLORS["panel"],
                "color": COLORS["text_primary"],
                "border": f"1px solid {COLORS['border']}",
                "fontFamily": "inherit",
                "fontSize": "12px",
                "padding": "8px",
                "textAlign": "left",
                "minWidth": "110px",
                "maxWidth": "320px",
                "whiteSpace": "normal",
                "height": "auto",
            },
        )

    return dag.AgGrid(
        id=grid_id,
        columnDefs=[
            {
                "field": str(col),
                "sortable": True,
                "filter": True,
                "resizable": True,
                "wrapText": True,
                "autoHeight": True,
            }
            for col in df.columns
        ],
        rowData=_records(df),
        defaultColDef={
            "sortable": True,
            "filter": True,
            "resizable": True,
            "floatingFilter": True,
        },
        dashGridOptions={
            "pagination": True,
            "paginationPageSize": page_size,
            "domLayout": "normal",
            "rowHeight": 30,
            "headerHeight": 32,
        },
        className="ag-theme-alpine-dark",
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
    row_count = int(df.shape[0]) if df is not None else 0
    col_count = int(df.shape[1]) if df is not None else 0

    return html.Div(
        [
            html.Div(
                [
                    html.Div(title, style=_TITLE_STYLE),
                    html.Div(
                        subtitle or f"rows={row_count} | cols={col_count}",
                        style=_SUBTITLE_STYLE,
                    ),
                ],
                style={"marginBottom": "8px"},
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
                    html.Div(label, style=METRIC_LABEL_STYLE),
                    html.Div(
                        "—" if value is None else str(value),
                        style=METRIC_VALUE_STYLE,
                    ),
                ],
                style=METRIC_CARD_STYLE,
            )
        )

    return html.Div(
        cards,
        style={
            "display": "flex",
            "gap": "10px",
            "flexWrap": "wrap",
            "marginBottom": "14px",
        },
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
                    html.Div(title, style=_TITLE_STYLE),
                    html.Div(subtitle or "", style=_SUBTITLE_STYLE),
                ],
                style={"marginBottom": "8px"},
            ),
            dcc.Graph(
                id=graph_id,
                figure=figure,
                style={"height": f"{height}px"},
                config={
                    "displayModeBar": "hover",
                    "displaylogo": False,
                    "responsive": True,
                },
            ),
        ],
        style=_PANEL_STYLE,
    )
