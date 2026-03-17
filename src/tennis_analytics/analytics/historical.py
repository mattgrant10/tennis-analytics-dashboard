from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _pair_key(left: object, right: object) -> str:
    parts = sorted([str(left), str(right)])
    return "__".join(parts)


def build_historical_comparison_summary(
    match_entities: pd.DataFrame,
    player_form_summary: pd.DataFrame,
    surface_summary: pd.DataFrame,
    head_to_head_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_historical_comparison_summary_start",
            message="Building historical comparison summaries for live matches.",
            payload={
                "match_rows": int(match_entities.shape[0]),
                "form_rows": int(player_form_summary.shape[0]),
                "surface_rows": int(surface_summary.shape[0]),
                "h2h_rows": int(head_to_head_summary.shape[0]),
            },
        )

    comparisons = match_entities[
        [
            "match_id",
            "tour",
            "surface",
            "player_a_id",
            "player_b_id",
            "player_a_name",
            "player_b_name",
        ]
    ].copy()

    comparisons["pair_key"] = comparisons.apply(
        lambda row: _pair_key(row["player_a_id"], row["player_b_id"]),
        axis=1,
    )

    form_left = player_form_summary[
        ["player_id", "win_rate_last_n", "form_index", "current_streak"]
    ].copy()
    comparisons = comparisons.merge(
        form_left.rename(
            columns={
                "player_id": "player_a_id",
                "win_rate_last_n": "player_a_recent_win_rate",
                "form_index": "player_a_form_index",
                "current_streak": "player_a_current_streak",
            }
        ),
        on="player_a_id",
        how="left",
    )
    comparisons = comparisons.merge(
        form_left.rename(
            columns={
                "player_id": "player_b_id",
                "win_rate_last_n": "player_b_recent_win_rate",
                "form_index": "player_b_form_index",
                "current_streak": "player_b_current_streak",
            }
        ),
        on="player_b_id",
        how="left",
    )

    surface_base = surface_summary[
        ["player_id", "surface", "surface_win_rate"]
    ].copy()
    comparisons = comparisons.merge(
        surface_base.rename(
            columns={
                "player_id": "player_a_id",
                "surface": "match_surface",
                "surface_win_rate": "player_a_surface_win_rate",
            }
        ),
        left_on=["player_a_id", "surface"],
        right_on=["player_a_id", "match_surface"],
        how="left",
    )
    comparisons = comparisons.drop(columns=["match_surface"], errors="ignore")

    comparisons = comparisons.merge(
        surface_base.rename(
            columns={
                "player_id": "player_b_id",
                "surface": "match_surface",
                "surface_win_rate": "player_b_surface_win_rate",
            }
        ),
        left_on=["player_b_id", "surface"],
        right_on=["player_b_id", "match_surface"],
        how="left",
    )
    comparisons = comparisons.drop(columns=["match_surface"], errors="ignore")

    comparisons = comparisons.merge(
        head_to_head_summary,
        on=["tour", "pair_key"],
        how="left",
    )

    comparisons["player_a_h2h_wins"] = np.where(
        comparisons["player_a_id"] == comparisons["player_left_id"],
        comparisons["player_left_wins"],
        comparisons["player_right_wins"],
    )
    comparisons["player_b_h2h_wins"] = np.where(
        comparisons["player_b_id"] == comparisons["player_left_id"],
        comparisons["player_left_wins"],
        comparisons["player_right_wins"],
    )

    comparisons["player_a_h2h_win_pct"] = np.where(
        comparisons["player_a_id"] == comparisons["player_left_id"],
        comparisons["player_left_win_pct"],
        comparisons["player_right_win_pct"],
    )
    comparisons["player_b_h2h_win_pct"] = np.where(
        comparisons["player_b_id"] == comparisons["player_left_id"],
        comparisons["player_left_win_pct"],
        comparisons["player_right_win_pct"],
    )

    comparisons["form_edge_a_minus_b"] = (
        pd.to_numeric(comparisons["player_a_form_index"], errors="coerce")
        - pd.to_numeric(comparisons["player_b_form_index"], errors="coerce")
    ).round(2)

    comparisons["surface_edge_a_minus_b"] = (
        pd.to_numeric(comparisons["player_a_surface_win_rate"], errors="coerce")
        - pd.to_numeric(comparisons["player_b_surface_win_rate"], errors="coerce")
    ).round(3)

    comparisons["h2h_edge_a_minus_b"] = (
        pd.to_numeric(comparisons["player_a_h2h_win_pct"], errors="coerce")
        - pd.to_numeric(comparisons["player_b_h2h_win_pct"], errors="coerce")
    ).round(3)

    comparisons = comparisons[
        [
            "match_id",
            "tour",
            "surface",
            "player_a_id",
            "player_a_name",
            "player_b_id",
            "player_b_name",
            "player_a_recent_win_rate",
            "player_b_recent_win_rate",
            "player_a_form_index",
            "player_b_form_index",
            "player_a_current_streak",
            "player_b_current_streak",
            "player_a_surface_win_rate",
            "player_b_surface_win_rate",
            "matches_played",
            "player_a_h2h_wins",
            "player_b_h2h_wins",
            "player_a_h2h_win_pct",
            "player_b_h2h_win_pct",
            "form_edge_a_minus_b",
            "surface_edge_a_minus_b",
            "h2h_edge_a_minus_b",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_historical_comparison_summary_finish",
            message="Historical comparison summaries built.",
            payload={"output_rows": int(comparisons.shape[0])},
        )

    return comparisons