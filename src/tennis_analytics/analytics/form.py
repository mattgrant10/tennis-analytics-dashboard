from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _current_result_streak(group: pd.DataFrame) -> int:
    ordered = group.sort_values("match_date", ascending=False)
    outcomes = ordered["won"].dropna().astype(int).tolist()

    if not outcomes:
        return 0

    first = outcomes[0]
    streak = 1
    for value in outcomes[1:]:
        if value == first:
            streak += 1
        else:
            break

    return streak if first == 1 else -streak


def build_player_form_summary(
    historical_match_summary: pd.DataFrame,
    player_entities: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
    recent_window: int = 5,
) -> pd.DataFrame:
    output_columns = [
        "player_id",
        "player_name",
        "tour",
        "recent_matches",
        "wins_last_n",
        "losses_last_n",
        "win_rate_last_n",
        "avg_aces",
        "avg_double_faults",
        "avg_first_serve_pct",
        "current_streak",
        "last_match_date",
        "form_index",
    ]

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_player_form_summary_start",
            message="Building player form summaries.",
            payload={
                "historical_rows": int(historical_match_summary.shape[0]),
                "recent_window": recent_window,
            },
        )

    if historical_match_summary.empty:
        empty_form = pd.DataFrame(columns=output_columns)
        if diagnostics is not None:
            diagnostics.emit_event(
                stage="analytics",
                operation="build_player_form_summary_finish",
                message="Player form summaries built.",
                payload={"output_rows": 0},
            )
        return empty_form

    recent = (
        historical_match_summary.sort_values(["player_id", "match_date"])
        .groupby("player_id", group_keys=False)
        .tail(recent_window)
        .copy()
    )

    form = (
        recent.groupby("player_id", as_index=False)
        .agg(
            recent_matches=("won", "count"),
            wins_last_n=("won", "sum"),
            win_rate_last_n=("won", "mean"),
            avg_aces=("aces", "mean"),
            avg_double_faults=("double_faults", "mean"),
            avg_first_serve_pct=("first_serve_pct", "mean"),
            last_match_date=("match_date", "max"),
        )
    )

    streak_rows = []
    for player_id, group in recent.groupby("player_id", sort=False):
        streak_rows.append(
            {
                "player_id": player_id,
                "current_streak": _current_result_streak(group),
            }
        )
    streaks = pd.DataFrame(streak_rows)

    form = form.merge(streaks, on="player_id", how="left")
    form["losses_last_n"] = form["recent_matches"] - form["wins_last_n"]

    form["form_index"] = (
        100
        * (
            0.50 * form["win_rate_last_n"]
            + 0.25 * form["avg_first_serve_pct"]
            + 0.15 * np.clip(form["avg_aces"] / 10.0, 0.0, 1.0)
            + 0.10 * np.clip(1.0 - (form["avg_double_faults"] / 10.0), 0.0, 1.0)
        )
    ).round(2)

    form = form.merge(
        player_entities[["player_id", "player_name", "tour"]],
        on="player_id",
        how="left",
    )

    form = form[output_columns].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_player_form_summary_finish",
            message="Player form summaries built.",
            payload={"output_rows": int(form.shape[0])},
        )

    return form
