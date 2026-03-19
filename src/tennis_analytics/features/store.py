from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from tennis_analytics.utils.diagnostics import DiagnosticsCollector

DEFAULT_STORE_PATH = Path("data/processed/tennis_history.duckdb")

_DEFAULT_TABLES = (
    "player_entities",
    "match_entities",
    "historical_match_summary",
    "derived_metric_inputs",
    "player_form_summary",
    "surface_summary",
    "head_to_head_summary",
)


def _load_duckdb() -> Any | None:
    try:
        import duckdb
    except ModuleNotFoundError:
        return None
    return duckdb


def update_history_store(
    tables: dict[str, pd.DataFrame],
    diagnostics: DiagnosticsCollector | None = None,
    store_path: str | Path | None = None,
) -> Path:
    path = Path(store_path) if store_path is not None else DEFAULT_STORE_PATH
    duckdb = _load_duckdb()

    if duckdb is None:
        if diagnostics is not None:
            diagnostics.emit_event(
                stage="features",
                operation="update_history_store_skipped",
                message="Persistent history store skipped because optional dependency 'duckdb' is not installed.",
                payload={"path": str(path)},
                level="warning",
            )
        return path

    path.parent.mkdir(parents=True, exist_ok=True)

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="features",
            operation="update_history_store_start",
            message="Updating persistent history store.",
            payload={"path": str(path)},
        )

    con = duckdb.connect(str(path))
    try:
        for name in _DEFAULT_TABLES:
            df = tables.get(name)
            if df is None:
                continue
            con.register("df_view", df)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM df_view")
            con.unregister("df_view")

        metadata = pd.DataFrame(
            [
                {
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "table_count": len(_DEFAULT_TABLES),
                }
            ]
        )
        con.register("meta_view", metadata)
        con.execute("CREATE OR REPLACE TABLE history_store_metadata AS SELECT * FROM meta_view")
        con.unregister("meta_view")
    finally:
        con.close()

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="features",
            operation="update_history_store_finish",
            message="Persistent history store updated.",
            payload={"path": str(path)},
        )

    return path
