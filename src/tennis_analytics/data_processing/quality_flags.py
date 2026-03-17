from __future__ import annotations

from typing import Iterable

import pandas as pd

QUALITY_FLAG_COLUMNS = [
    "stage",
    "entity_type",
    "entity_id",
    "field_name",
    "flag_code",
    "severity",
    "message",
    "observed_value",
]


def empty_quality_flags() -> pd.DataFrame:
    return pd.DataFrame(columns=QUALITY_FLAG_COLUMNS)


def _flag_row(
    *,
    stage: str,
    entity_type: str,
    entity_id: object,
    field_name: str,
    flag_code: str,
    severity: str,
    message: str,
    observed_value: object,
) -> dict[str, object]:
    return {
        "stage": stage,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "field_name": field_name,
        "flag_code": flag_code,
        "severity": severity,
        "message": message,
        "observed_value": observed_value,
    }


def collect_null_value_flags(
    df: pd.DataFrame,
    *,
    stage: str,
    entity_type: str,
    entity_id_col: str,
    fields: Iterable[str],
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []

    for field_name in fields:
        if field_name not in df.columns:
            continue

        subset = df[df[field_name].isna()]
        for _, row in subset.iterrows():
            rows.append(
                _flag_row(
                    stage=stage,
                    entity_type=entity_type,
                    entity_id=row.get(entity_id_col),
                    field_name=field_name,
                    flag_code="NULL_VALUE",
                    severity="warning",
                    message=f"Field '{field_name}' is null after normalization.",
                    observed_value=None,
                )
            )

    if not rows:
        return empty_quality_flags()
    return pd.DataFrame(rows, columns=QUALITY_FLAG_COLUMNS)


def collect_boolean_false_flags(
    df: pd.DataFrame,
    *,
    stage: str,
    entity_type: str,
    entity_id_col: str,
    field_name: str,
    flag_code: str,
    message: str,
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []

    if field_name not in df.columns:
        return empty_quality_flags()

    subset = df[df[field_name] == False]  # noqa: E712
    for _, row in subset.iterrows():
        rows.append(
            _flag_row(
                stage=stage,
                entity_type=entity_type,
                entity_id=row.get(entity_id_col),
                field_name=field_name,
                flag_code=flag_code,
                severity="warning",
                message=message,
                observed_value=row.get(field_name),
            )
        )

    if not rows:
        return empty_quality_flags()
    return pd.DataFrame(rows, columns=QUALITY_FLAG_COLUMNS)


def collect_negative_value_flags(
    df: pd.DataFrame,
    *,
    stage: str,
    entity_type: str,
    entity_id_col: str,
    fields: Iterable[str],
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []

    for field_name in fields:
        if field_name not in df.columns:
            continue

        numeric_series = pd.to_numeric(df[field_name], errors="coerce")
        subset = df[numeric_series < 0]
        for _, row in subset.iterrows():
            rows.append(
                _flag_row(
                    stage=stage,
                    entity_type=entity_type,
                    entity_id=row.get(entity_id_col),
                    field_name=field_name,
                    flag_code="NEGATIVE_VALUE",
                    severity="error",
                    message=f"Field '{field_name}' has a negative value.",
                    observed_value=row.get(field_name),
                )
            )

    if not rows:
        return empty_quality_flags()
    return pd.DataFrame(rows, columns=QUALITY_FLAG_COLUMNS)


def concat_quality_flags(*frames: pd.DataFrame) -> pd.DataFrame:
    valid_frames = [
        frame.copy()
        for frame in frames
        if frame is not None and not frame.empty
    ]
    if not valid_frames:
        return empty_quality_flags()
    return pd.concat(valid_frames, ignore_index=True)


def summarize_quality_flags(
    flags: pd.DataFrame,
    *,
    entity_type: str,
    entity_id_col_name: str = "entity_id",
) -> pd.DataFrame:
    if flags.empty:
        return pd.DataFrame(columns=[entity_id_col_name, "quality_flag_count"])

    subset = flags[flags["entity_type"] == entity_type].copy()
    if subset.empty:
        return pd.DataFrame(columns=[entity_id_col_name, "quality_flag_count"])

    summary = (
        subset.groupby("entity_id", as_index=False)
        .size()
        .rename(columns={"entity_id": entity_id_col_name, "size": "quality_flag_count"})
    )
    return summary