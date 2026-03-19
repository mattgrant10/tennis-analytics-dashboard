from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_break_pattern_summary(
    derived_metric_inputs: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_break_pattern_summary_start",
            message="Building break-pattern analytics.",
            payload={"point_rows": int(derived_metric_inputs.shape[0])},
        )

    if derived_metric_inputs.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "player_id",
                "player_name",
                "break_points_on_return",
                "breaks_converted",
                "break_conversion_pct",
            ]
        )

    points = derived_metric_inputs.copy()
    points["break_point_server"] = pd.to_numeric(
        points["break_point_server"], errors="coerce"
    ).fillna(0)
    points["server_won_point"] = pd.to_numeric(
        points["server_won_point"], errors="coerce"
    ).fillna(0)

    break_points = points[points["break_point_server"] == 1].copy()
    break_points["returner_won_point"] = 1 - break_points["server_won_point"]

    break_points["returner_name"] = np.where(
        break_points["returner"] == break_points["player_a_id"],
        break_points["player_a_name"],
        break_points["player_b_name"],
    )

    summary = (
        break_points.groupby(["match_id", "returner", "returner_name"], as_index=False)
        .agg(
            break_points_on_return=("point_id", "count"),
            breaks_converted=("returner_won_point", "sum"),
        )
        .rename(columns={"returner": "player_id", "returner_name": "player_name"})
    )

    if summary.empty:
        summary = pd.DataFrame(
            columns=[
                "match_id",
                "player_id",
                "player_name",
                "break_points_on_return",
                "breaks_converted",
                "break_conversion_pct",
            ]
        )
    else:
        summary["break_conversion_pct"] = np.where(
            summary["break_points_on_return"] > 0,
            summary["breaks_converted"] / summary["break_points_on_return"],
            np.nan,
        ).round(3)

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_break_pattern_summary_finish",
            message="Break-pattern analytics built.",
            payload={"output_rows": int(summary.shape[0])},
        )

    return summary
