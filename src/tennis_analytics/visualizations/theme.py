from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

PLOTLY_TERMINAL_TEMPLATE = "terminal_dark"

PLOT_FONT_FAMILY = "IBM Plex Sans, Segoe UI, Helvetica Neue, Arial, sans-serif"

TERMINAL_COLORS = {
    "background": "#0f141b",
    "panel": "#151c24",
    "panel_alt": "#11161d",
    "border": "#253041",
    "grid": "#223040",
    "text_primary": "#e2e8f0",
    "text_secondary": "#94a3b8",
    "text_muted": "#64748b",
    "accent": "#38bdf8",
}

SERIES_COLORS = {
    "player_a": "#22d3ee",
    "player_b": "#f97316",
    "neutral": "#94a3b8",
    "critical": "#f43f5e",
    "probability": "#34d399",
    "accent": TERMINAL_COLORS["accent"],
}


def _build_terminal_template() -> go.layout.Template:
    grid_color = TERMINAL_COLORS["grid"]
    border_color = TERMINAL_COLORS["border"]
    text_primary = TERMINAL_COLORS["text_primary"]
    text_secondary = TERMINAL_COLORS["text_secondary"]
    text_muted = TERMINAL_COLORS["text_muted"]

    return go.layout.Template(
        layout=go.Layout(
            paper_bgcolor=TERMINAL_COLORS["panel"],
            plot_bgcolor=TERMINAL_COLORS["panel_alt"],
            font=dict(color=text_primary, family=PLOT_FONT_FAMILY),
            colorway=[
                SERIES_COLORS["player_a"],
                SERIES_COLORS["player_b"],
                SERIES_COLORS["probability"],
                SERIES_COLORS["accent"],
                SERIES_COLORS["neutral"],
                SERIES_COLORS["critical"],
            ],
            xaxis=dict(
                showgrid=True,
                gridcolor=grid_color,
                zerolinecolor=border_color,
                linecolor=border_color,
                tickcolor=text_muted,
                title=dict(font=dict(color=text_secondary)),
                tickfont=dict(color=text_secondary),
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor=grid_color,
                zerolinecolor=border_color,
                linecolor=border_color,
                tickcolor=text_muted,
                title=dict(font=dict(color=text_secondary)),
                tickfont=dict(color=text_secondary),
            ),
            legend=dict(
                bgcolor="rgba(0,0,0,0)",
                bordercolor=border_color,
                borderwidth=0,
                font=dict(color=text_secondary),
            ),
            hoverlabel=dict(
                bgcolor=TERMINAL_COLORS["background"],
                bordercolor=border_color,
                font=dict(color=text_primary),
            ),
            margin=dict(l=36, r=20, t=24, b=32),
        )
    )


def register_plotly_theme() -> str:
    if PLOTLY_TERMINAL_TEMPLATE not in pio.templates:
        pio.templates[PLOTLY_TERMINAL_TEMPLATE] = _build_terminal_template()
    return PLOTLY_TERMINAL_TEMPLATE


def apply_terminal_theme(figure: go.Figure, *, showlegend: bool | None = None) -> go.Figure:
    template_name = register_plotly_theme()
    figure.update_layout(template=template_name)
    if showlegend is not None:
        figure.update_layout(showlegend=showlegend)
    return figure
