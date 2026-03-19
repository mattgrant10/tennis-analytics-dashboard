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

_COMPONENT_LABELS = {
    "form_edge": "Recent form",
    "surface_edge": "Surface profile",
    "h2h_edge": "Head-to-head",
    "momentum_edge": "Momentum",
    "pressure_edge": "Pressure and clutch",
    "set_structure_edge": "Set structure",
    "tiebreak_edge": "Tiebreak profile",
    "break_pattern_edge": "Break pattern",
    "fatigue_edge": "Workload and fatigue",
    "style_edge": "Style matchup",
}


def _logit(p: float) -> float:
    p = float(np.clip(p, 1e-4, 1.0 - 1e-4))
    return math.log(p / (1.0 - p))


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


def _numeric_column(df: pd.DataFrame, column: str) -> pd.Series:
    if column not in df.columns:
        return pd.Series(np.nan, index=df.index, dtype=float)
    return pd.to_numeric(df[column], errors="coerce")


def _direction_label(value: float) -> str:
    if value > 0:
        return "toward player A"
    if value < 0:
        return "toward player B"
    return "neutral"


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
                "dominant_component_key",
                "confidence_label",
                "risk_label",
                "data_coverage",
                "data_coverage_share",
                "adjustment_direction",
            ]
        )
        empty_components = pd.DataFrame(
            columns=[
                "match_id",
                "component",
                "component_label",
                "raw_value",
                "normalized_value",
                "weight",
                "contribution",
                "abs_contribution",
                "direction",
                "is_observed",
                "rank_within_match",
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

    form_raw = _numeric_column(summary, "form_edge_a_minus_b")
    surface_raw = _numeric_column(summary, "surface_edge_a_minus_b")
    h2h_raw = _numeric_column(summary, "h2h_edge_a_minus_b")
    momentum_raw = _numeric_column(summary, "player_a_last_5_share")
    pressure_a_raw = _numeric_column(summary, "player_a_clutch_index")
    pressure_b_raw = _numeric_column(summary, "player_b_clutch_index")
    set_structure_raw = _numeric_column(summary, "set_structure_edge")
    tiebreak_raw = _numeric_column(summary, "tiebreak_signal")
    break_a_raw = _numeric_column(summary, "player_a_break_pct")
    break_b_raw = _numeric_column(summary, "player_b_break_pct")
    fatigue_a_raw = _numeric_column(summary, "matches_last_14d_a")
    fatigue_b_raw = _numeric_column(summary, "matches_last_14d_b")
    style_raw = _numeric_column(summary, "style_edge")

    summary["form_edge_raw_value"] = form_raw.fillna(0.0)
    summary["form_edge_available"] = form_raw.notna()
    summary["form_edge"] = summary["form_edge_raw_value"] / 20.0

    summary["surface_edge_raw_value"] = surface_raw.fillna(0.0)
    summary["surface_edge_available"] = surface_raw.notna()
    summary["surface_edge"] = summary["surface_edge_raw_value"]

    summary["h2h_edge_raw_value"] = h2h_raw.fillna(0.0)
    summary["h2h_edge_available"] = h2h_raw.notna()
    summary["h2h_edge"] = summary["h2h_edge_raw_value"]

    summary["momentum_edge_raw_value"] = momentum_raw.fillna(0.5)
    summary["momentum_edge_available"] = momentum_raw.notna()
    summary["momentum_edge"] = summary["momentum_edge_raw_value"] - 0.5

    pressure_diff_raw = pressure_a_raw.fillna(0.5) - pressure_b_raw.fillna(0.5)
    summary["pressure_edge_raw_value"] = pressure_diff_raw
    summary["pressure_edge_available"] = pressure_a_raw.notna() & pressure_b_raw.notna()
    summary["pressure_edge"] = summary["pressure_edge_raw_value"]

    summary["set_structure_edge_raw_value"] = set_structure_raw.fillna(0.0)
    summary["set_structure_edge_available"] = set_structure_raw.notna()
    summary["set_structure_edge"] = summary["set_structure_edge_raw_value"]

    summary["tiebreak_edge_raw_value"] = tiebreak_raw.fillna(0.0)
    summary["tiebreak_edge_available"] = tiebreak_raw.notna()
    summary["tiebreak_edge"] = summary["tiebreak_edge_raw_value"]

    break_diff_raw = break_a_raw.fillna(0.0) - break_b_raw.fillna(0.0)
    summary["break_pattern_edge_raw_value"] = break_diff_raw
    summary["break_pattern_edge_available"] = break_a_raw.notna() & break_b_raw.notna()
    summary["break_pattern_edge"] = summary["break_pattern_edge_raw_value"]

    fatigue_diff_raw = fatigue_a_raw.fillna(0.0) - fatigue_b_raw.fillna(0.0)
    summary["fatigue_edge_raw_value"] = fatigue_diff_raw
    summary["fatigue_edge_available"] = fatigue_a_raw.notna() & fatigue_b_raw.notna()
    summary["fatigue_edge"] = -(summary["fatigue_edge_raw_value"] / 10.0)

    summary["style_edge_raw_value"] = style_raw.fillna(0.0)
    summary["style_edge_available"] = style_raw.notna()
    summary["style_edge"] = summary["style_edge_raw_value"]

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
            raw_value = float(getattr(row, f"{component}_raw_value", 0.0))
            observed = bool(getattr(row, f"{component}_available", False))
            weight = _COMPONENT_WEIGHTS[component]
            contribution = weight * value
            total += contribution
            match_components.append(
                {
                    "match_id": row.match_id,
                    "component": component,
                    "component_label": _COMPONENT_LABELS[component],
                    "raw_value": raw_value,
                    "normalized_value": value,
                    "weight": weight,
                    "contribution": contribution,
                    "abs_contribution": abs(contribution),
                    "direction": _direction_label(contribution),
                    "is_observed": observed,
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
            components_df[components_df["is_observed"]]
            .sort_values(["match_id", "abs_contribution"], ascending=[True, False])
            .groupby("match_id")
            .head(1)[["match_id", "component", "component_label"]]
        )
        summary = summary.merge(
            dominant.rename(
                columns={
                    "component": "dominant_component_key",
                    "component_label": "dominant_component",
                }
            ),
            on="match_id",
            how="left",
        )
    else:
        summary["dominant_component"] = None
        summary["dominant_component_key"] = None

    coverage_counts = components_df.groupby("match_id")["is_observed"].sum().astype(int)
    summary = summary.merge(
        coverage_counts.rename("data_coverage"),
        on="match_id",
        how="left",
    )
    summary["data_coverage"] = summary["data_coverage"].fillna(0).astype(int)
    summary["data_coverage_share"] = (
        summary["data_coverage"] / max(len(component_columns), 1)
    ).round(2)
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
    summary["adjustment_direction"] = np.select(
        [
            summary["probability_adjustment"] > 0.01,
            summary["probability_adjustment"] < -0.01,
        ],
        [
            "toward player A",
            "toward player B",
        ],
        default="neutral",
    )
    summary["risk_label"] = np.select(
        [
            (summary["confidence_label"] == "low")
            | (summary["probability_adjustment"].abs() >= 0.08),
            (summary["confidence_label"] == "medium")
            | (summary["probability_adjustment"].abs() >= 0.04),
        ],
        [
            "elevated",
            "watch",
        ],
        default="stable",
    )

    if not components_df.empty:
        components_df["rank_within_match"] = (
            components_df.sort_values(["match_id", "abs_contribution"], ascending=[True, False])
            .groupby("match_id")
            .cumcount()
            .add(1)
        )
        components_df = components_df.sort_values(
            ["match_id", "abs_contribution", "component_label"],
            ascending=[True, False, True],
        ).reset_index(drop=True)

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
            "dominant_component_key",
            "confidence_label",
            "risk_label",
            "data_coverage",
            "data_coverage_share",
            "adjustment_direction",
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
