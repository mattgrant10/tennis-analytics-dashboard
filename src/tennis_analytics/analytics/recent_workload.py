from __future__ import annotations

from datetime import timedelta

import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_recent_workload_summary(
    historical_match_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
    windows: tuple[int, ...] = (7, 14, 30),
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_recent_workload_summary_start",
            message="Building recent workload analytics.",
            payload={
                "historical_rows": int(historical_match_summary.shape[0]),
                "windows": list(windows),
            },
        )

    if historical_match_summary.empty:
        return pd.DataFrame(columns=["player_id"] + [f"matches_last_{w}d" for w in windows])

    history = historical_match_summary.copy()
    history["match_date"] = pd.to_datetime(history["match_date"], errors="coerce")
    reference_date = history["match_date"].max()
    if pd.isna(reference_date):
        return pd.DataFrame(columns=["player_id"] + [f"matches_last_{w}d" for w in windows])

    output = history[["player_id"]].drop_duplicates().copy()
    for window in windows:
        cutoff = reference_date - timedelta(days=int(window))
        recent = history[history["match_date"] >= cutoff]
        counts = recent.groupby("player_id")["match_date"].count().rename(
            f"matches_last_{window}d"
        )
        output = output.merge(counts, on="player_id", how="left")

    for window in windows:
        col = f"matches_last_{window}d"
        output[col] = output[col].fillna(0).astype(int)

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_recent_workload_summary_finish",
            message="Recent workload analytics built.",
            payload={"output_rows": int(output.shape[0])},
        )

    return output
