from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


_STYLE_EDGE = {
    ("serve_dominant", "return_pressure"): 0.20,
    ("serve_dominant", "balanced_baseliner"): 0.10,
    ("return_pressure", "serve_dominant"): -0.20,
    ("return_pressure", "balanced_baseliner"): 0.05,
    ("aggressive_all_court", "balanced_baseliner"): 0.08,
}


def build_matchup_style_summary(
    live_context_summary: pd.DataFrame,
    style_classification: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_matchup_style_summary_start",
            message="Building matchup style analytics.",
            payload={
                "live_rows": int(live_context_summary.shape[0]),
                "style_rows": int(style_classification.shape[0]),
            },
        )

    if live_context_summary.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "player_a_style",
                "player_b_style",
                "style_edge",
            ]
        )

    style_lookup = style_classification[
        ["match_id", "player_id", "style_classification"]
    ].copy()

    records = []
    for _, row in live_context_summary.iterrows():
        match_id = row.get("match_id")
        match_style = style_lookup[style_lookup["match_id"] == match_id]

        a_style = match_style.loc[
            match_style["player_id"] == row.get("player_a_id"),
            "style_classification",
        ]
        b_style = match_style.loc[
            match_style["player_id"] == row.get("player_b_id"),
            "style_classification",
        ]
        a_style = a_style.iloc[0] if not a_style.empty else "unknown"
        b_style = b_style.iloc[0] if not b_style.empty else "unknown"

        edge = _STYLE_EDGE.get((a_style, b_style))
        if edge is None and (b_style, a_style) in _STYLE_EDGE:
            edge = -_STYLE_EDGE[(b_style, a_style)]
        if edge is None:
            edge = 0.0

        records.append(
            {
                "match_id": match_id,
                "player_a_style": a_style,
                "player_b_style": b_style,
                "style_edge": round(float(edge), 4),
            }
        )

    summary = pd.DataFrame(records)

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_matchup_style_summary_finish",
            message="Matchup style analytics built.",
            payload={"output_rows": int(summary.shape[0])},
        )

    return summary
