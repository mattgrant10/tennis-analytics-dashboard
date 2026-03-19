from __future__ import annotations

import re

import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector

_SET_PATTERN = re.compile(r"(?P<a>\d+)\s*-\s*(?P<b>\d+)")


def _has_tiebreak_set(score: object) -> bool:
    if score is None:
        return False
    text = str(score)
    if not text or text.lower() == "nan":
        return False
    for match in _SET_PATTERN.finditer(text):
        a_games = int(match.group("a"))
        b_games = int(match.group("b"))
        if (a_games, b_games) in {(7, 6), (6, 7)}:
            return True
    return False


def build_tiebreak_summary(
    live_context_summary: pd.DataFrame,
    service_return_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_tiebreak_summary_start",
            message="Building tiebreak propensity analytics.",
            payload={
                "live_rows": int(live_context_summary.shape[0]),
                "service_rows": int(service_return_summary.shape[0]),
            },
        )

    if live_context_summary.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "tiebreak_present",
                "serve_dominance_edge",
                "tiebreak_signal",
            ]
        )

    serve = service_return_summary[
        [
            "match_id",
            "player_id",
            "serve_points_won_pct",
            "return_points_won_pct",
        ]
    ].copy()
    serve["serve_dominance"] = (
        serve["serve_points_won_pct"] - serve["return_points_won_pct"]
    )

    records = []
    for _, row in live_context_summary.iterrows():
        match_id = row.get("match_id")
        match_serve = serve[serve["match_id"] == match_id]
        if match_serve.empty:
            dominance_edge = 0.0
        else:
            a_dom = match_serve.loc[
                match_serve["player_id"] == row.get("player_a_id"),
                "serve_dominance",
            ]
            b_dom = match_serve.loc[
                match_serve["player_id"] == row.get("player_b_id"),
                "serve_dominance",
            ]
            dominance_edge = float(a_dom.fillna(0.0).mean() - b_dom.fillna(0.0).mean())

        tiebreak_present = _has_tiebreak_set(row.get("set_score"))
        tiebreak_signal = 0.55 * dominance_edge - (0.10 if tiebreak_present else 0.0)

        records.append(
            {
                "match_id": match_id,
                "tiebreak_present": bool(tiebreak_present),
                "serve_dominance_edge": round(dominance_edge, 4),
                "tiebreak_signal": round(float(tiebreak_signal), 4),
            }
        )

    summary = pd.DataFrame(records)

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_tiebreak_summary_finish",
            message="Tiebreak propensity analytics built.",
            payload={"output_rows": int(summary.shape[0])},
        )

    return summary
