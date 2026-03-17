from __future__ import annotations

import numpy as np
import pandas as pd

from tennis_analytics.data_processing.entity_resolution import (
    canonicalize_surface,
    canonicalize_tour,
)
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _pair_key(left: object, right: object) -> str:
    parts = sorted([str(left), str(right)])
    return "__".join(parts)


def build_head_to_head_summary(
    raw_head_to_head: pd.DataFrame,
    player_entities: pd.DataFrame,
    diagnostics: DiagnosticsCollector | None = None,
) -> pd.DataFrame:
    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_head_to_head_summary_start",
            message="Building head-to-head comparison summaries.",
            payload={"input_rows": int(raw_head_to_head.shape[0])},
        )

    h2h = raw_head_to_head.copy()
    h2h["tour"] = h2h["tour"].map(canonicalize_tour)
    h2h["surface_focus"] = h2h["surface_focus"].map(canonicalize_surface)
    h2h["pair_key"] = h2h.apply(
        lambda row: _pair_key(row["player_left_id"], row["player_right_id"]),
        axis=1,
    )

    h2h["player_left_win_pct"] = np.where(
        h2h["matches_played"] > 0,
        h2h["player_left_wins"] / h2h["matches_played"],
        np.nan,
    ).round(3)

    h2h["player_right_win_pct"] = np.where(
        h2h["matches_played"] > 0,
        h2h["player_right_wins"] / h2h["matches_played"],
        np.nan,
    ).round(3)

    player_lookup = player_entities[["player_id", "player_name"]].copy()

    h2h = h2h.merge(
        player_lookup.rename(
            columns={"player_id": "player_left_id", "player_name": "player_left_name"}
        ),
        on="player_left_id",
        how="left",
    )
    h2h = h2h.merge(
        player_lookup.rename(
            columns={"player_id": "player_right_id", "player_name": "player_right_name"}
        ),
        on="player_right_id",
        how="left",
    )

    h2h["favored_player_id"] = np.where(
        h2h["player_left_wins"] >= h2h["player_right_wins"],
        h2h["player_left_id"],
        h2h["player_right_id"],
    )
    h2h["favored_player_name"] = np.where(
        h2h["player_left_wins"] >= h2h["player_right_wins"],
        h2h["player_left_name"],
        h2h["player_right_name"],
    )

    h2h = h2h[
        [
            "tour",
            "pair_key",
            "player_left_id",
            "player_left_name",
            "player_right_id",
            "player_right_name",
            "matches_played",
            "player_left_wins",
            "player_right_wins",
            "player_left_win_pct",
            "player_right_win_pct",
            "surface_focus",
            "favored_player_id",
            "favored_player_name",
        ]
    ].copy()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="analytics",
            operation="build_head_to_head_summary_finish",
            message="Head-to-head summaries built.",
            payload={"output_rows": int(h2h.shape[0])},
        )

    return h2h