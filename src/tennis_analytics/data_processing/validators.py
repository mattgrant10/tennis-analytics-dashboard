from __future__ import annotations

import pandas as pd

from tennis_analytics.data_processing.schemas import PROCESSED_TABLE_SCHEMAS


def validate_processed_table(table_name: str, df: pd.DataFrame) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    schema = PROCESSED_TABLE_SCHEMAS.get(table_name)

    if schema is None:
        findings.append(
            {
                "severity": "warning",
                "table_name": table_name,
                "code": "UNKNOWN_PROCESSED_SCHEMA",
                "message": f"No processed schema definition exists for table '{table_name}'.",
            }
        )
        return findings

    missing_columns = [
        column
        for column in schema.required_columns
        if column not in df.columns
    ]
    if missing_columns:
        findings.append(
            {
                "severity": "error",
                "table_name": table_name,
                "code": "MISSING_REQUIRED_COLUMNS",
                "message": f"Missing required columns: {missing_columns}",
            }
        )

    duplicate_columns = df.columns[df.columns.duplicated()].tolist()
    if duplicate_columns:
        findings.append(
            {
                "severity": "error",
                "table_name": table_name,
                "code": "DUPLICATE_COLUMNS",
                "message": f"Duplicate columns detected: {duplicate_columns}",
            }
        )

    if df.empty:
        findings.append(
            {
                "severity": "warning",
                "table_name": table_name,
                "code": "EMPTY_TABLE",
                "message": "Processed table is empty.",
            }
        )

    if schema.key_columns and set(schema.key_columns).issubset(df.columns):
        duplicated_keys = int(df.duplicated(subset=list(schema.key_columns)).sum())
        if duplicated_keys > 0:
            findings.append(
                {
                    "severity": "error",
                    "table_name": table_name,
                    "code": "DUPLICATE_KEYS",
                    "message": (
                        f"Found {duplicated_keys} duplicated key rows for "
                        f"key_columns={list(schema.key_columns)}"
                    ),
                }
            )

    if schema.key_columns and set(schema.key_columns).issubset(df.columns):
        key_null_rows = int(df[list(schema.key_columns)].isna().any(axis=1).sum())
        if key_null_rows > 0:
            findings.append(
                {
                    "severity": "error",
                    "table_name": table_name,
                    "code": "NULL_KEYS",
                    "message": (
                        f"Found {key_null_rows} rows with null values in "
                        f"key_columns={list(schema.key_columns)}"
                    ),
                }
            )

    return findings


def build_validation_issue_frame(processed_tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows: list[dict[str, str]] = []

    for table_name, df in processed_tables.items():
        rows.extend(validate_processed_table(table_name, df))

    if not rows:
        return pd.DataFrame(
            columns=["severity", "table_name", "code", "message"]
        )

    return pd.DataFrame(rows, columns=["severity", "table_name", "code", "message"])