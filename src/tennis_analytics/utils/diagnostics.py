from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from rich.console import Console
from rich.panel import Panel

from tennis_analytics.utils.config import AppConfig


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class DiagnosticEvent:
    timestamp: str
    stage: str
    operation: str
    message: str
    level: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class TableDiagnostic:
    timestamp: str
    stage: str
    operation: str
    name: str
    rows: int
    cols: int
    columns: list[str]
    dtypes: dict[str, str]
    null_counts: dict[str, int]
    head: list[dict[str, Any]]
    tail: list[dict[str, Any]]
    notes: str | None = None
    delta_rows: int | None = None
    added_columns: list[str] = field(default_factory=list)
    removed_columns: list[str] = field(default_factory=list)


class DiagnosticsCollector:
    def __init__(self, config: AppConfig, logger: logging.Logger) -> None:
        self.config = config
        self.mode = config.active_mode
        self.logger = logger
        self.console = Console()
        self.events: list[DiagnosticEvent] = []
        self.tables: list[TableDiagnostic] = []

        self.diagnostics_dir = Path(config.app.diagnostics_dir)
        self.diagnostics_dir.mkdir(parents=True, exist_ok=True)

    def emit_event(
        self,
        stage: str,
        operation: str,
        message: str,
        payload: dict[str, Any] | None = None,
        level: str = "info",
    ) -> DiagnosticEvent:
        payload = payload or {}

        event = DiagnosticEvent(
            timestamp=_utc_now(),
            stage=stage,
            operation=operation,
            message=message,
            level=level,
            payload=payload,
        )
        self.events.append(event)

        log_fn = getattr(self.logger, level, self.logger.info)
        log_fn(
            "[%s] %s | operation=%s | payload=%s",
            stage.upper(),
            message,
            operation,
            json.dumps(payload, default=str, ensure_ascii=False),
        )

        if self.mode.persist_diagnostics:
            self._write_jsonl(self.diagnostics_dir / "events.jsonl", asdict(event))

        return event

    def capture_table(
        self,
        df: pd.DataFrame,
        *,
        name: str,
        stage: str,
        operation: str,
        notes: str | None = None,
        input_df: pd.DataFrame | None = None,
    ) -> TableDiagnostic:
        delta_rows = None
        added_columns: list[str] = []
        removed_columns: list[str] = []

        if input_df is not None:
            delta_rows = int(df.shape[0] - input_df.shape[0])
            added_columns = sorted(set(df.columns) - set(input_df.columns))
            removed_columns = sorted(set(input_df.columns) - set(df.columns))

        head_rows = self.mode.preview_head_rows
        tail_rows = self.mode.preview_tail_rows

        table_diag = TableDiagnostic(
            timestamp=_utc_now(),
            stage=stage,
            operation=operation,
            name=name,
            rows=int(df.shape[0]),
            cols=int(df.shape[1]),
            columns=[str(col) for col in df.columns.tolist()],
            dtypes={str(k): str(v) for k, v in df.dtypes.astype(str).to_dict().items()},
            null_counts={str(k): int(v) for k, v in df.isna().sum().to_dict().items()},
            head=df.head(head_rows).to_dict(orient="records"),
            tail=df.tail(tail_rows).to_dict(orient="records"),
            notes=notes,
            delta_rows=delta_rows,
            added_columns=added_columns,
            removed_columns=removed_columns,
        )
        self.tables.append(table_diag)

        self._log_table(df, table_diag)

        if self.mode.persist_diagnostics:
            safe_base = f"{stage}_{operation}_{name}".replace("/", "_").replace(" ", "_")
            self._write_jsonl(self.diagnostics_dir / "tables.jsonl", asdict(table_diag))
            df.to_csv(self.diagnostics_dir / f"{safe_base}.csv", index=False)

        return table_diag

    def _log_table(self, df: pd.DataFrame, table_diag: TableDiagnostic) -> None:
        meta = {
            "rows": table_diag.rows,
            "cols": table_diag.cols,
            "delta_rows": table_diag.delta_rows,
            "added_columns": table_diag.added_columns,
            "removed_columns": table_diag.removed_columns,
            "notes": table_diag.notes,
        }

        self.logger.info(
            "[%s] table captured | name=%s | operation=%s | meta=%s",
            table_diag.stage.upper(),
            table_diag.name,
            table_diag.operation,
            json.dumps(meta, default=str, ensure_ascii=False),
        )

        if self.mode.show_columns:
            self.logger.debug(
                "[%s] columns | table=%s | columns=%s",
                table_diag.stage.upper(),
                table_diag.name,
                json.dumps(table_diag.columns, ensure_ascii=False),
            )

        if self.mode.show_dtypes:
            self.logger.debug(
                "[%s] dtypes | table=%s | dtypes=%s",
                table_diag.stage.upper(),
                table_diag.name,
                json.dumps(table_diag.dtypes, ensure_ascii=False),
            )

        if self.mode.show_nulls:
            self.logger.debug(
                "[%s] null_counts | table=%s | nulls=%s",
                table_diag.stage.upper(),
                table_diag.name,
                json.dumps(table_diag.null_counts, ensure_ascii=False),
            )

        if self.mode.emit_table_previews:
            self.console.print(
                Panel.fit(
                    f"{table_diag.stage} :: {table_diag.operation} :: {table_diag.name}",
                    title="TABLE DIAGNOSTIC",
                )
            )
            self.console.print("[bold]HEAD[/bold]")
            self.console.print(df.head(self.mode.preview_head_rows).to_string(index=False))
            self.console.print()
            self.console.print("[bold]TAIL[/bold]")
            self.console.print(df.tail(self.mode.preview_tail_rows).to_string(index=False))
            self.console.print()

    def summary_frame(self) -> pd.DataFrame:
        if not self.tables:
            return pd.DataFrame(
                columns=[
                    "timestamp",
                    "stage",
                    "operation",
                    "name",
                    "rows",
                    "cols",
                    "delta_rows",
                    "notes",
                ]
            )

        return pd.DataFrame(
            [
                {
                    "timestamp": item.timestamp,
                    "stage": item.stage,
                    "operation": item.operation,
                    "name": item.name,
                    "rows": item.rows,
                    "cols": item.cols,
                    "delta_rows": item.delta_rows,
                    "notes": item.notes,
                }
                for item in self.tables
            ]
        )

    def events_frame(self) -> pd.DataFrame:
        if not self.events:
            return pd.DataFrame(
                columns=["timestamp", "stage", "operation", "message", "level", "payload"]
            )

        return pd.DataFrame([asdict(item) for item in self.events])

    @staticmethod
    def _write_jsonl(path: Path, row: dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, default=str, ensure_ascii=False) + "\n")