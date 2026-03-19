from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


_DETAIL_COLUMNS = [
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

_SUMMARY_COLUMNS = [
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

_STREAK_COLUMNS = [
    "match_id",
    "current_streak_side",
    "current_streak_length",
]

_LATEST_COLUMNS = [
    "match_id",
    "player_a_name",
    "player_b_name",
    "player_a_last_3_share",
    "player_a_last_5_share",
    "player_a_last_10_share",
]

_PRESSURE_COLUMNS = ["match_id", "pressure_points_last_10"]


def _empty_frame(columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame(columns=columns)


def _current_streak_side(group: pd.DataFrame) -> pd.Series:
    winner_side = group.get("winner_side", pd.Series(dtype="object")).tolist()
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
            "current_streak_length": int(streak),
        }
    )


def _safe_streaks(points: pd.DataFrame) -> pd.DataFrame:
    if points.empty or "match_id" not in points.columns:
        return _empty_frame(_STREAK_COLUMNS)

    streak_rows = []
    for match_id, group in points.groupby("match_id", sort=False):
        streak = _current_streak_side(group)
        streak_rows.append(
            {
                "match_id": match_id,
                "current_streak_side": streak.get("current_streak_side"),
                "current_streak_length": streak.get("current_streak_length", 0),
            }
        )
    streaks = pd.DataFrame(streak_rows)

    if "match_id" not in streaks.columns:
        streaks["match_id"] = None
    if "current_streak_side" not in streaks.columns:
        streaks["current_streak_side"] = None
    if "current_streak_length" not in streaks.columns:
        streaks["current_streak_length"] = 0

    streaks = streaks[_STREAK_COLUMNS].copy()
    streaks["current_streak_length"] = (
        pd.to_numeric(streaks["current_streak_length"], errors="coerce")
        .fillna(0)
        .astype(int)
    )
    return streaks


def _safe_latest(points: pd.DataFrame) -> pd.DataFrame:
    if points.empty or "match_id" not in points.columns:
        return _empty_frame(_LATEST_COLUMNS)

    latest = (
        points.groupby("match_id")
        .tail(1)[_LATEST_COLUMNS]
        .copy()
    )

    for column in _LATEST_COLUMNS:
        if column not in latest.columns:
            latest[column] = None

    return latest[_LATEST_COLUMNS].copy()


def _safe_pressure_recent(points: pd.DataFrame) -> pd.DataFrame:
    if points.empty or "match_id" not in points.columns:
        return _empty_frame(_PRESSURE_COLUMNS)

    pressure_recent = (
        points.groupby("match_id")
        .tail(10)
        .groupby("match_id", as_index=False)
        .agg(pressure_points_last_10=("pressure_point", "sum"))
    )

    if "match_id" not in pressure_recent.columns:
        pressure_recent["match_id"] = None
    if "pressure_points_last_10" not in pressure_recent.columns:
        pressure_recent["pressure_points_last_10"] = 0

    pressure_recent = pressure_recent[_PRESSURE_COLUMNS].copy()
    pressure_recent["pressure_points_last_10"] = (
        pd.to_numeric(pressure_recent["pressure_points_last_10"], errors="coerce")
        .fillna(0)
        .astype(int)
    )
    return pressure_recent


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

    if derived_metric_inputs.empty:
        momentum_detail = _empty_frame(_DETAIL_COLUMNS)
        momentum_summary = _empty_frame(_SUMMARY_COLUMNS)

        if diagnostics is not None:
            diagnostics.emit_event(
                stage="analytics",
                operation="build_momentum_tables_finish",
                message="Momentum detail and summary tables built from empty inputs.",
                payload={
                    "detail_rows": 0,
                    "summary_rows": 0,
                },
            )

        return {
            "momentum_detail": momentum_detail,
            "momentum_summary": momentum_summary,
        }

    points = derived_metric_inputs.sort_values(["match_id", "point_id"]).copy()
    points["winner_side"] = np.where(
        points["winner"] == points["player_a_id"],
        "A",
        "B",
    )
    points["winner_is_player_a"] = (
        points["winner"] == points["player_a_id"]
    ).astype(int)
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

    momentum_detail = points.groupby("match_id").tail(10)[_DETAIL_COLUMNS].copy()

    streaks = _safe_streaks(points)
    latest = _safe_latest(points)
    pressure_recent = _safe_pressure_recent(points)

    momentum_summary = latest.merge(streaks, on="match_id", how="left").merge(
        pressure_recent,
        on="match_id",
        how="left",
    )

    momentum_summary["current_streak_length"] = (
        pd.to_numeric(momentum_summary["current_streak_length"], errors="coerce")
        .fillna(0)
        .astype(int)
    )
    momentum_summary["pressure_points_last_10"] = (
        pd.to_numeric(momentum_summary["pressure_points_last_10"], errors="coerce")
        .fillna(0)
        .astype(int)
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

    momentum_summary = momentum_summary[_SUMMARY_COLUMNS].copy()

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
