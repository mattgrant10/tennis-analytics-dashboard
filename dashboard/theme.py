from __future__ import annotations

from tennis_analytics.visualizations.theme import (
    PLOT_FONT_FAMILY,
    SERIES_COLORS,
    TERMINAL_COLORS,
)

FONT_FAMILY = PLOT_FONT_FAMILY

COLORS = TERMINAL_COLORS
SERIES = SERIES_COLORS

PAGE_STYLE = {
    "backgroundColor": COLORS["background"],
    "color": COLORS["text_primary"],
    "fontFamily": FONT_FAMILY,
    "minHeight": "100vh",
    "padding": "20px 22px 28px",
}

HEADER_TITLE_STYLE = {
    "marginBottom": "4px",
    "marginTop": "0",
    "fontSize": "24px",
    "fontWeight": "800",
    "letterSpacing": "0.2px",
}

HEADER_SUBTITLE_STYLE = {
    "fontSize": "13px",
    "color": COLORS["text_secondary"],
}

SECTION_TITLE_STYLE = {
    "fontSize": "20px",
    "fontWeight": "700",
    "marginBottom": "10px",
    "color": COLORS["text_primary"],
}

PANEL_STYLE = {
    "backgroundColor": COLORS["panel"],
    "border": f"1px solid {COLORS['border']}",
    "borderRadius": "14px",
    "padding": "12px 14px",
    "boxShadow": "0 1px 0 rgba(15, 23, 42, 0.35)",
    "marginBottom": "14px",
}

PANEL_TITLE_STYLE = {
    "fontSize": "16px",
    "fontWeight": "700",
    "color": COLORS["text_primary"],
}

PANEL_SUBTITLE_STYLE = {
    "fontSize": "12px",
    "color": COLORS["text_secondary"],
}

METRIC_CARD_STYLE = {
    "backgroundColor": COLORS["panel_alt"],
    "border": f"1px solid {COLORS['border']}",
    "borderRadius": "12px",
    "padding": "10px 12px",
    "minWidth": "150px",
    "flex": "1 1 160px",
}

METRIC_LABEL_STYLE = {
    "fontSize": "11px",
    "color": COLORS["text_muted"],
    "marginBottom": "4px",
}

METRIC_VALUE_STYLE = {
    "fontSize": "22px",
    "fontWeight": "800",
    "color": COLORS["text_primary"],
}

CARD_STYLE = {
    "backgroundColor": COLORS["panel"],
    "border": f"1px solid {COLORS['border']}",
    "borderRadius": "14px",
    "padding": "14px",
    "boxShadow": "0 1px 2px rgba(0, 0, 0, 0.25)",
}

CARD_HIGHLIGHT_STYLE = {
    **CARD_STYLE,
    "border": f"1px solid {SERIES['accent']}",
    "boxShadow": "0 0 0 1px rgba(56, 189, 248, 0.2)",
}

PILL_STYLE = {
    "padding": "3px 8px",
    "borderRadius": "999px",
    "fontSize": "11px",
    "fontWeight": "600",
    "backgroundColor": COLORS["panel_alt"],
    "border": f"1px solid {COLORS['border']}",
    "display": "inline-block",
    "marginRight": "6px",
    "marginBottom": "6px",
    "color": COLORS["text_secondary"],
}

FILTER_CARD_STYLE = {
    "backgroundColor": COLORS["panel"],
    "border": f"1px solid {COLORS['border']}",
    "borderRadius": "12px",
    "padding": "12px",
    "minWidth": "220px",
}

FILTER_LABEL_STYLE = {
    "fontSize": "12px",
    "fontWeight": "600",
    "marginBottom": "6px",
    "color": COLORS["text_secondary"],
}

BUTTON_STYLE = {
    "padding": "10px 14px",
    "borderRadius": "10px",
    "border": f"1px solid {COLORS['border']}",
    "backgroundColor": COLORS["panel_alt"],
    "cursor": "pointer",
    "fontWeight": "600",
    "color": COLORS["text_primary"],
}

TABS_STYLE = {
    "backgroundColor": COLORS["background"],
    "border": f"1px solid {COLORS['border']}",
    "borderRadius": "12px",
    "padding": "4px",
}

TAB_STYLE = {
    "backgroundColor": "transparent",
    "border": "none",
    "color": COLORS["text_muted"],
    "fontWeight": "600",
    "padding": "8px 14px",
}

TAB_SELECTED_STYLE = {
    "backgroundColor": COLORS["panel"],
    "border": f"1px solid {COLORS['border']}",
    "color": COLORS["text_primary"],
    "fontWeight": "700",
    "padding": "8px 14px",
    "borderRadius": "10px",
}
