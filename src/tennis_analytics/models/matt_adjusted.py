from __future__ import annotations

import math

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector

_COMPONENT_WEIGHTS = {
    "form_edge": 0.30,
    "surface_edge": 0.22,
    "h2h_edge": 0.20,
    "momentum_edge": 0.45,
    "pressure_edge": 0.28,
    "set_structure_edge": 0.30,
    "tiebreak_edge": 0.22,
    "break_pattern_edge": 0.22,
    "fatigue_edge": 0.20,
    "style_edge": 0.18,
}


def _logit(p: float) -> float:
    p = float(np.clip(p, 1e-4, 1.0 - 1e-4))
    return math.log(p / (1.0 - p))


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


def build_matt_adjusted_overlay(
    live_win_probability: pd.DataFrame,
    historical_comparison_summary: pd.DataFrame,
    momentum_summary: pd.DataFrame,
    pressure_summary: pd.DataFrame,
    set_structure_summary: pd.DataFrame,
    tiebreak_summary: pd.DataFrame,
    break_pattern_summary: pd.DataFrame,
    recent_workload_summary: pd.DataFrame,
    matchup_style_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_matt_adjusted_overlay_start",
            message="Building Matt-adjusted overlay outputs.",
            payload={"win_probability_rows": int(live_win_probability.shape[0])},
        )

    if live_win_probability.empty:
        empty_summary = pd.DataFrame(
            columns=[
                "match_id",
                "player_a_id",
                "player_a_name",
                "player_b_id",
                "player_b_name",
                "base_win_probability",
                "matt_adjusted_score",
                "matt_adjusted_probability",
                "probability_adjustment",
                "dominant_component",
                "confidence_label",
                "data_coverage",
            ]
        )
        empty_components = pd.DataFrame(
            columns=[
                "match_id",
                "component",
                "raw_value",
                "normalized_value",
                "weight",
                "contribution",
            ]
        )
        return {
            "matt_adjusted_summary": empty_summary,
            "matt_adjusted_components": empty_components,
        }

    base = live_win_probability[
        [
            "match_id",
            "player_a_id",
            "player_a_name",
            "player_b_id",
            "player_b_name",
            "player_a_win_probability",
        ]
    ].copy()

    comparison = historical_comparison_summary[
        [
            "match_id",
            "form_edge_a_minus_b",
            "surface_edge_a_minus_b",
            "h2h_edge_a_minus_b",
        ]
    ].copy()

    momentum = momentum_summary[
        ["match_id", "player_a_last_5_share"]
    ].copy()

    pressure = pressure_summary[
        ["match_id", "player_id", "overall_clutch_index"]
    ].copy()

    break_pattern = break_pattern_summary[
        ["match_id", "player_id", "break_conversion_pct"]
    ].copy()

    workload = recent_workload_summary.copy()

    summary = base.merge(comparison, on="match_id", how="left")
    summary = summary.merge(momentum, on="match_id", how="left")
    summary = summary.merge(set_structure_summary, on="match_id", how="left")
    summary = summary.merge(tiebreak_summary, on="match_id", how="left")
    summary = summary.merge(matchup_style_summary, on="match_id", how="left")

    pressure_a = pressure.rename(
        columns={
            "player_id": "player_a_id",
            "overall_clutch_index": "player_a_clutch_index",
        }
    )
    pressure_b = pressure.rename(
        columns={
            "player_id": "player_b_id",
            "overall_clutch_index": "player_b_clutch_index",
        }
    )
    summary = summary.merge(pressure_a, on=["match_id", "player_a_id"], how="left")
    summary = summary.merge(pressure_b, on=["match_id", "player_b_id"], how="left")

    break_a = break_pattern.rename(
        columns={
            "player_id": "player_a_id",
            "break_conversion_pct": "player_a_break_pct",
        }
    )
    break_b = break_pattern.rename(
        columns={
            "player_id": "player_b_id",
            "break_conversion_pct": "player_b_break_pct",
        }
    )
    summary = summary.merge(break_a, on=["match_id", "player_a_id"], how="left")
    summary = summary.merge(break_b, on=["match_id", "player_b_id"], how="left")

    workload_a = workload.rename(columns={"player_id": "player_a_id"})
    workload_b = workload.rename(columns={"player_id": "player_b_id"})
    summary = summary.merge(workload_a, on="player_a_id", how="left")
    summary = summary.merge(workload_b, on="player_b_id", how="left", suffixes=("_a", "_b"))

    summary["form_edge"] = (
        pd.to_numeric(summary["form_edge_a_minus_b"], errors="coerce").fillna(0.0) / 20.0
    )
    summary["surface_edge"] = pd.to_numeric(
        summary["surface_edge_a_minus_b"], errors="coerce"
    ).fillna(0.0)
    summary["h2h_edge"] = pd.to_numeric(
        summary["h2h_edge_a_minus_b"], errors="coerce"
    ).fillna(0.0)
    summary["momentum_edge"] = (
        pd.to_numeric(summary["player_a_last_5_share"], errors="coerce").fillna(0.5)
        - 0.5
    )
    summary["pressure_edge"] = (
        pd.to_numeric(summary["player_a_clutch_index"], errors="coerce").fillna(0.5)
        - pd.to_numeric(summary["player_b_clutch_index"], errors="coerce").fillna(0.5)
    )
    summary["set_structure_edge"] = pd.to_numeric(
        summary["set_structure_edge"], errors="coerce"
    ).fillna(0.0)
    summary["tiebreak_edge"] = pd.to_numeric(
        summary["tiebreak_signal"], errors="coerce"
    ).fillna(0.0)
    summary["break_pattern_edge"] = (
        pd.to_numeric(summary["player_a_break_pct"], errors="coerce").fillna(0.0)
        - pd.to_numeric(summary["player_b_break_pct"], errors="coerce").fillna(0.0)
    )

    fatigue_col = "matches_last_14d"
    if f"{fatigue_col}_a" not in summary.columns:
        summary[f"{fatigue_col}_a"] = 0
    if f"{fatigue_col}_b" not in summary.columns:
        summary[f"{fatigue_col}_b"] = 0
    summary["fatigue_edge"] = -(
        pd.to_numeric(summary[f"{fatigue_col}_a"], errors="coerce").fillna(0.0)
        - pd.to_numeric(summary[f"{fatigue_col}_b"], errors="coerce").fillna(0.0)
    ) / 10.0
    summary["style_edge"] = pd.to_numeric(
        summary["style_edge"], errors="coerce"
    ).fillna(0.0)

    component_columns = [
        "form_edge",
        "surface_edge",
        "h2h_edge",
        "momentum_edge",
        "pressure_edge",
        "set_structure_edge",
        "tiebreak_edge",
        "break_pattern_edge",
        "fatigue_edge",
        "style_edge",
    ]

    contributions = []
    summary["matt_adjusted_score"] = 0.0

    for row in summary.itertuples(index=True):
        base_prob = float(row.player_a_win_probability)
        base_score = _logit(base_prob)
        total = base_score
        match_components = []

        for component in component_columns:
            value = float(getattr(row, component, 0.0))
            weight = _COMPONENT_WEIGHTS[component]
            contribution = weight * value
            total += contribution
            match_components.append(
                {
                    "match_id": row.match_id,
                    "component": component,
                    "raw_value": value,
                    "normalized_value": value,
                    "weight": weight,
                    "contribution": contribution,
                }
            )

        contributions.extend(match_components)
        summary.at[row.Index, "matt_adjusted_score"] = round(total, 4)

    summary["matt_adjusted_probability"] = summary["matt_adjusted_score"].apply(_sigmoid)
    summary["probability_adjustment"] = (
        summary["matt_adjusted_probability"] - summary["player_a_win_probability"]
    ).round(4)

    components_df = pd.DataFrame(contributions)
    components_df["contribution"] = components_df["contribution"].round(4)
    components_df["normalized_value"] = components_df["normalized_value"].round(4)
    components_df["raw_value"] = components_df["raw_value"].round(4)

    if not components_df.empty:
        dominant = (
            components_df.assign(abs_contribution=lambda d: d["contribution"].abs())
            .sort_values(["match_id", "abs_contribution"], ascending=[True, False])
            .groupby("match_id")
            .head(1)[["match_id", "component"]]
        )
        summary = summary.merge(
            dominant.rename(columns={"component": "dominant_component"}),
            on="match_id",
            how="left",
        )
    else:
        summary["dominant_component"] = None

    coverage_counts = components_df.groupby("match_id")["normalized_value"].apply(
        lambda s: int(s.notna().sum())
    )
    summary = summary.merge(
        coverage_counts.rename("data_coverage"),
        on="match_id",
        how="left",
    )
    summary["data_coverage"] = summary["data_coverage"].fillna(0).astype(int)
    summary["confidence_label"] = np.select(
        [
            summary["data_coverage"] >= 8,
            summary["data_coverage"] >= 5,
        ],
        [
            "high",
            "medium",
        ],
        default="low",
    )

    output_summary = summary[
        [
            "match_id",
            "player_a_id",
            "player_a_name",
            "player_b_id",
            "player_b_name",
            "player_a_win_probability",
            "matt_adjusted_score",
            "matt_adjusted_probability",
            "probability_adjustment",
            "dominant_component",
            "confidence_label",
            "data_coverage",
        ]
    ].rename(columns={"player_a_win_probability": "base_win_probability"})

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="models",
            operation="build_matt_adjusted_overlay_finish",
            message="Matt-adjusted overlay outputs built.",
            payload={"output_rows": int(output_summary.shape[0])},
        )

    return {
        "matt_adjusted_summary": output_summary,
        "matt_adjusted_components": components_df,
    }
