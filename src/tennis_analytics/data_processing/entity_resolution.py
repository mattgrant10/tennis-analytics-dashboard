from __future__ import annotations

import re

import pandas as pd


_WHITESPACE_RE = re.compile(r"\s+")
_SLUG_RE = re.compile(r"[^a-z0-9]+")


def normalize_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    text = _WHITESPACE_RE.sub(" ", text)
    return text


def slugify(value: object) -> str | None:
    text = normalize_text(value)
    if text is None:
        return None
    slug = _SLUG_RE.sub("_", text.lower()).strip("_")
    return slug or None


def canonicalize_tour(value: object) -> str | None:
    text = normalize_text(value)
    if text is None:
        return None
    return text.upper()


def canonicalize_surface(value: object) -> str | None:
    text = normalize_text(value)
    if text is None:
        return None
    return text.title()


def canonicalize_status(value: object) -> str | None:
    text = normalize_text(value)
    if text is None:
        return None
    return text.upper()


def canonicalize_round(value: object) -> str | None:
    text = normalize_text(value)
    if text is None:
        return None
    return text.upper()


def canonicalize_handedness(value: object) -> str | None:
    text = normalize_text(value)
    if text is None:
        return None
    return text.upper()


def resolve_player_entities(raw_players: pd.DataFrame) -> pd.DataFrame:
    df = raw_players.copy()

    df["source_player_id"] = df["player_id"]
    df["player_name"] = df["player_name"].map(normalize_text)
    df["normalized_player_name"] = df["player_name"]
    df["canonical_player_slug"] = df["player_name"].map(slugify)
    df["tour"] = df["tour"].map(canonicalize_tour)
    df["handedness"] = df["handedness"].map(canonicalize_handedness)
    df["ranking"] = pd.to_numeric(df["ranking"], errors="coerce").astype("Int64")
    df["is_resolved"] = (
        df["player_id"].notna()
        & df["normalized_player_name"].notna()
        & df["canonical_player_slug"].notna()
    )
    return df


def resolve_tournament_entities(raw_tournaments: pd.DataFrame) -> pd.DataFrame:
    df = raw_tournaments.copy()

    df["source_tournament_id"] = df["tournament_id"]
    df["tournament_name"] = df["tournament_name"].map(normalize_text)
    df["normalized_tournament_name"] = df["tournament_name"]
    df["canonical_tournament_slug"] = df["tournament_name"].map(slugify)
    df["tour"] = df["tour"].map(canonicalize_tour)
    df["surface"] = df["surface"].map(canonicalize_surface)
    df["round"] = df["round"].map(canonicalize_round)
    df["is_live"] = df["is_live"].astype(bool)
    return df