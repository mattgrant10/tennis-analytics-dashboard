from __future__ import annotations

import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_matt_adjusted_visual_tables(
    matt_adjusted_summary: pd.DataFrame,
    matt_adjusted_components: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_matt_adjusted_visual_tables_start",
            message="Building Matt-adjusted visualization tables.",
            payload={
                "summary_rows": int(matt_adjusted_summary.shape[0]),
                "component_rows": int(matt_adjusted_components.shape[0]),
            },
        )

    summary = matt_adjusted_summary.copy()
    components = matt_adjusted_components.copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_matt_adjusted_visual_tables_finish",
            message="Matt-adjusted visualization tables built.",
            payload={
                "summary_rows": int(summary.shape[0]),
                "component_rows": int(components.shape[0]),
            },
        )

    return {
        "matt_adjusted_summary": summary,
        "matt_adjusted_components": components,
    }
