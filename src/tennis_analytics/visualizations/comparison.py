from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _to_float(value: object) -> float | None:
    series = pd.to_numeric(pd.Series([value]), errors="coerce")
    if series.isna().all():
        return None
    return float(series.iloc[0])


def build_comparison_visual_tables(
    historical_comparison_summary: pd.DataFrame,
    head_to_head_summary: pd.DataFrame,
    style_classification: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_comparison_visual_tables_start",
            message="Building comparison visualization tables.",
            payload={
                "historical_comparison_rows": int(historical_comparison_summary.shape[0]),
                "head_to_head_rows": int(head_to_head_summary.shape[0]),
                "style_rows": int(style_classification.shape[0]),
            },
        )

    metric_map = [
        ("recent_win_rate", "player_a_recent_win_rate", "player_b_recent_win_rate"),
        ("form_index", "player_a_form_index", "player_b_form_index"),
        ("surface_win_rate", "player_a_surface_win_rate", "player_b_surface_win_rate"),
        ("h2h_win_pct", "player_a_h2h_win_pct", "player_b_h2h_win_pct"),
        ("current_streak", "player_a_current_streak", "player_b_current_streak"),
    ]

    rows: list[dict[str, object]] = []
    for _, row in historical_comparison_summary.iterrows():
        for metric_name, a_col, b_col in metric_map:
            a_val = _to_float(row.get(a_col))
            b_val = _to_float(row.get(b_col))
            edge = None
            if a_val is not None and b_val is not None:
                edge = round(a_val - b_val, 4)

            favored_side = None
            if edge is not None:
                if edge > 0:
                    favored_side = "player_a"
                elif edge < 0:
                    favored_side = "player_b"
                else:
                    favored_side = "even"

            rows.append(
                {
                    "match_id": row.get("match_id"),
                    "player_a_name": row.get("player_a_name"),
                    "player_b_name": row.get("player_b_name"),
                    "metric_name": metric_name,
                    "player_a_value": a_val,
                    "player_b_value": b_val,
                    "edge_to_player_a": edge,
                    "favored_side": favored_side,
                }
            )

    comparison_matrix = pd.DataFrame(
        rows,
        columns=[
            "match_id",
            "player_a_name",
            "player_b_name",
            "metric_name",
            "player_a_value",
            "player_b_value",
            "edge_to_player_a",
            "favored_side",
        ],
    )

    base = historical_comparison_summary[
        [
            "match_id",
            "player_a_id",
            "player_a_name",
            "player_b_id",
            "player_b_name",
        ]
    ].copy()

    style_base = style_classification[
        [
            "match_id",
            "player_id",
            "style_classification",
            "style_confidence",
            "availability_state",
        ]
    ].copy()

    style_matchup_summary = (
        base.merge(
            style_base.rename(
                columns={
                    "player_id": "player_a_id",
                    "style_classification": "player_a_style",
                    "style_confidence": "player_a_style_confidence",
                    "availability_state": "player_a_availability_state",
                }
            ),
            on=["match_id", "player_a_id"],
            how="left",
        )
        .merge(
            style_base.rename(
                columns={
                    "player_id": "player_b_id",
                    "style_classification": "player_b_style",
                    "style_confidence": "player_b_style_confidence",
                    "availability_state": "player_b_availability_state",
                }
            ),
            on=["match_id", "player_b_id"],
            how="left",
        )
    )

    style_matchup_summary = style_matchup_summary[
        [
            "match_id",
            "player_a_name",
            "player_b_name",
            "player_a_style",
            "player_b_style",
            "player_a_style_confidence",
            "player_b_style_confidence",
            "player_a_availability_state",
            "player_b_availability_state",
        ]
    ].copy()

    head_to_head_display = head_to_head_summary.copy()
    head_to_head_display["record_string"] = (
        head_to_head_display["player_left_wins"].astype(str)
        + "-"
        + head_to_head_display["player_right_wins"].astype(str)
    )
    head_to_head_display["rivalry_margin"] = (
        head_to_head_display["player_left_wins"]
        - head_to_head_display["player_right_wins"]
    ).abs()
    head_to_head_display["rivalry_state"] = np.select(
        [
            head_to_head_display["rivalry_margin"] <= 1,
            head_to_head_display["rivalry_margin"] >= 5,
        ],
        [
            "tight_rivalry",
            "one_sided",
        ],
        default="developing_rivalry",
    )

    head_to_head_display = head_to_head_display[
        [
            "tour",
            "pair_key",
            "player_left_name",
            "player_right_name",
            "matches_played",
            "record_string",
            "surface_focus",
            "favored_player_name",
            "rivalry_margin",
            "rivalry_state",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="visualizations",
            operation="build_comparison_visual_tables_finish",
            message="Comparison visualization tables built.",
            payload={
                "comparison_matrix_rows": int(comparison_matrix.shape[0]),
                "style_matchup_rows": int(style_matchup_summary.shape[0]),
                "head_to_head_display_rows": int(head_to_head_display.shape[0]),
            },
        )

    return {
        "comparison_matrix": comparison_matrix,
        "style_matchup_summary": style_matchup_summary,
        "head_to_head_display": head_to_head_display,
    }