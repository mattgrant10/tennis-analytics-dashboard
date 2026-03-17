from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _current_streak_side(group: pd.DataFrame) -> pd.Series:
    winner_side = group["winner_side"].tolist()
    if not winner_side:
        return pd.Series(
            {"current_streak_side": None, "current_streak_length": 0}
        )

    last_side = winner_side[-1]
    streak = 1
    for item in reversed(winner_side[:-1]):
        if item == last_side:
            streak += 1
        else:
            break

    return pd.Series(
        {
            "current_streak_side": last_side,
            "current_streak_length": streak,
        }
    )


def build_momentum_tables(
    derived_metric_inputs: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> dict[str, pd.DataFrame]:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_momentum_tables_start",
            message="Building momentum detail and momentum summary tables.",
            payload={"point_rows": int(derived_metric_inputs.shape[0])},
        )

    points = derived_metric_inputs.sort_values(["match_id", "point_id"]).copy()
    points["winner_side"] = np.where(
        points["winner"] == points["player_a_id"],
        "A",
        "B",
    )
    points["winner_is_player_a"] = (points["winner"] == points["player_a_id"]).astype(int)
    points["pressure_point"] = points["break_point_server"].fillna(0).astype(int)

    points["player_a_last_3_share"] = (
        points.groupby("match_id")["winner_is_player_a"]
        .transform(lambda s: s.rolling(3, min_periods=1).mean())
        .round(3)
    )
    points["player_a_last_5_share"] = (
        points.groupby("match_id")["winner_is_player_a"]
        .transform(lambda s: s.rolling(5, min_periods=1).mean())
        .round(3)
    )
    points["player_a_last_10_share"] = (
        points.groupby("match_id")["winner_is_player_a"]
        .transform(lambda s: s.rolling(10, min_periods=1).mean())
        .round(3)
    )

    momentum_detail = points.groupby("match_id").tail(10)[
        [
            "match_id",
            "point_id",
            "player_a_name",
            "player_b_name",
            "winner",
            "winner_side",
            "server",
            "score_state",
            "pressure_point",
            "player_a_last_3_share",
            "player_a_last_5_share",
            "player_a_last_10_share",
        ]
    ].copy()

    streaks = (
        points.groupby("match_id", group_keys=False)
        .apply(_current_streak_side)
        .reset_index()
    )

    latest = (
        points.groupby("match_id")
        .tail(1)[
            [
                "match_id",
                "player_a_name",
                "player_b_name",
                "player_a_last_3_share",
                "player_a_last_5_share",
                "player_a_last_10_share",
            ]
        ]
        .copy()
    )

    pressure_recent = (
        points.groupby("match_id")
        .tail(10)
        .groupby("match_id", as_index=False)
        .agg(pressure_points_last_10=("pressure_point", "sum"))
    )

    momentum_summary = (
        latest.merge(streaks, on="match_id", how="left")
        .merge(pressure_recent, on="match_id", how="left")
    )

    momentum_summary["momentum_label"] = np.select(
        [
            momentum_summary["player_a_last_5_share"] >= 0.65,
            momentum_summary["player_a_last_5_share"] <= 0.35,
        ],
        [
            "player_a_up",
            "player_b_up",
        ],
        default="balanced",
    )

    momentum_summary = momentum_summary[
        [
            "match_id",
            "player_a_name",
            "player_b_name",
            "player_a_last_3_share",
            "player_a_last_5_share",
            "player_a_last_10_share",
            "current_streak_side",
            "current_streak_length",
            "pressure_points_last_10",
            "momentum_label",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_momentum_tables_finish",
            message="Momentum detail and summary tables built.",
            payload={
                "detail_rows": int(momentum_detail.shape[0]),
                "summary_rows": int(momentum_summary.shape[0]),
            },
        )

    return {
        "momentum_detail": momentum_detail,
        "momentum_summary": momentum_summary,
    }