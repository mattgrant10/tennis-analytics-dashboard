from __future__ import annotations

import re

import numpy as np
import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector

_SET_PATTERN = re.compile(r"(?P<a>\d+)\s*-\s*(?P<b>\d+)")


def _parse_set_score(score: object) -> list[tuple[int, int]]:
    if score is None:
        return []
    text = str(score)
    if not text or text.lower() == "nan":
        return []
    pairs = []
    for match in _SET_PATTERN.finditer(text):
        pairs.append((int(match.group("a")), int(match.group("b"))))
    return pairs


def build_set_structure_summary(
    live_context_summary: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_set_structure_summary_start",
            message="Building set-structure analytics.",
            payload={"input_rows": int(live_context_summary.shape[0])},
        )

    if live_context_summary.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "set_score",
                "set_delta",
                "game_delta",
                "set_margin_avg",
                "blowout_sets_a",
                "blowout_sets_b",
                "tiebreak_sets_a",
                "tiebreak_sets_b",
                "set_structure_edge",
            ]
        )

    records = []
    for _, row in live_context_summary.iterrows():
        set_pairs = _parse_set_score(row.get("set_score"))
        blowout_a = 0
        blowout_b = 0
        tiebreak_a = 0
        tiebreak_b = 0
        margins = []

        for a_games, b_games in set_pairs:
            margins.append(abs(a_games - b_games))
            if max(a_games, b_games) >= 6 and min(a_games, b_games) <= 1:
                if a_games > b_games:
                    blowout_a += 1
                elif b_games > a_games:
                    blowout_b += 1
            if (a_games, b_games) in {(7, 6), (6, 7)}:
                if a_games > b_games:
                    tiebreak_a += 1
                else:
                    tiebreak_b += 1

        set_margin_avg = float(np.mean(margins)) if margins else np.nan

        set_delta = pd.to_numeric(row.get("set_delta"), errors="coerce")
        game_delta = pd.to_numeric(row.get("game_delta"), errors="coerce")
        set_delta = float(set_delta) if pd.notna(set_delta) else 0.0
        game_delta = float(game_delta) if pd.notna(game_delta) else 0.0

        set_structure_edge = (
            0.20 * set_delta
            + 0.04 * game_delta
            + 0.25 * (blowout_a - blowout_b)
            - 0.15 * (tiebreak_a - tiebreak_b)
        )

        records.append(
            {
                "match_id": row.get("match_id"),
                "set_score": row.get("set_score"),
                "set_delta": set_delta,
                "game_delta": game_delta,
                "set_margin_avg": round(set_margin_avg, 3) if pd.notna(set_margin_avg) else None,
                "blowout_sets_a": blowout_a,
                "blowout_sets_b": blowout_b,
                "tiebreak_sets_a": tiebreak_a,
                "tiebreak_sets_b": tiebreak_b,
                "set_structure_edge": round(float(set_structure_edge), 4),
            }
        )

    summary = pd.DataFrame(records)

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_set_structure_summary_finish",
            message="Set-structure analytics built.",
            payload={"output_rows": int(summary.shape[0])},
        )

    return summary
