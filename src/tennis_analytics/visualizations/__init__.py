"""Visualization preparation helpers."""
from tennis_analytics.visualizations.comparison import build_comparison_visual_tables
from tennis_analytics.visualizations.matt_adjusted import build_matt_adjusted_visual_tables
from tennis_analytics.visualizations.momentum import build_momentum_visual_tables
from tennis_analytics.visualizations.probability import build_probability_visual_tables
from tennis_analytics.visualizations.scorecards import build_scorecard_tables
from tennis_analytics.visualizations.theme import (
    PLOTLY_TERMINAL_TEMPLATE,
    SERIES_COLORS,
    TERMINAL_COLORS,
    apply_terminal_theme,
    register_plotly_theme,
)
from tennis_analytics.visualizations.trends import build_trend_visual_tables

__all__ = [
    "build_scorecard_tables",
    "build_momentum_visual_tables",
    "build_matt_adjusted_visual_tables",
    "build_probability_visual_tables",
    "build_comparison_visual_tables",
    "build_trend_visual_tables",
    "PLOTLY_TERMINAL_TEMPLATE",
    "TERMINAL_COLORS",
    "SERIES_COLORS",
    "register_plotly_theme",
    "apply_terminal_theme",
]
