from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import pandas as pd

from tennis_analytics.data_ingestion.config import ProviderSettings
from tennis_analytics.data_ingestion.contracts import (
    IngestionIssue,
    IngestionResult,
    IssueSeverity,
    SourceCategory,
    SourceRequest,
)
from tennis_analytics.data_ingestion.exceptions import SourceValidationError
from tennis_analytics.data_ingestion.validators import ensure_dataframe, validate_raw_table
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


class TennisDataSource(ABC):
    provider_name: str = "base"
    supported_categories: tuple[SourceCategory, ...] = tuple()

    def __init__(self, settings: ProviderSettings) -> None:
        self.settings = settings

    @abstractmethod
    def fetch(
        self,
        request: SourceRequest,
        diagnostics: DiagnosticsCollector,
    ) -> IngestionResult:
        raise NotImplementedError

    def _issue_from_finding(
        self,
        finding: dict[str, str],
        *,
        category: SourceCategory,
        table_name: str,
    ) -> IngestionIssue:
        severity_value = str(finding.get("severity", "warning")).lower()
        try:
            severity = IssueSeverity(severity_value)
        except ValueError:
            severity = IssueSeverity.WARNING

        details = {
            key: value
            for key, value in finding.items()
            if key not in {"severity", "code", "message"}
        }

        return IngestionIssue(
            severity=severity,
            category=category,
            provider_name=self.provider_name,
            table_name=table_name,
            code=finding.get("code", "UNKNOWN"),
            message=finding.get("message", ""),
            details=details,
        )

    def _validate_and_capture(
        self,
        *,
        table_name: str,
        category: SourceCategory,
        raw_obj: Any,
        diagnostics: DiagnosticsCollector,
        issues: list[IngestionIssue],
        notes: str | None = None,
    ) -> pd.DataFrame:
        try:
            df = ensure_dataframe(table_name, raw_obj)
        except SourceValidationError as exc:
            issues.append(
                IngestionIssue(
                    severity=IssueSeverity.ERROR,
                    category=category,
                    provider_name=self.provider_name,
                    table_name=table_name,
                    code="INVALID_TABLE",
                    message=str(exc),
                )
            )
            diagnostics.emit_event(
                stage="ingestion",
                operation="invalid_table",
                message="Raw ingestion table failed structural validation.",
                payload={
                    "provider_name": self.provider_name,
                    "table_name": table_name,
                    "category": category.value,
                    "error": str(exc),
                },
                level="error",
            )
            return pd.DataFrame()

        findings = validate_raw_table(table_name, df)
        for finding in findings:
            issues.append(
                self._issue_from_finding(
                    finding,
                    category=category,
                    table_name=table_name,
                )
            )

        diagnostics.capture_table(
            df,
            name=table_name,
            stage="ingestion",
            operation="raw_table_validation",
            notes=notes,
        )
        return df

    def _emit_fetch_summary(
        self,
        *,
        request: SourceRequest,
        result: IngestionResult,
        diagnostics: DiagnosticsCollector,
    ) -> None:
        error_count = sum(item.severity == IssueSeverity.ERROR for item in result.issues)
        warning_count = sum(
            item.severity == IssueSeverity.WARNING for item in result.issues
        )

        diagnostics.emit_event(
            stage="ingestion",
            operation="provider_fetch_complete",
            message="Ingestion provider completed.",
            payload={
                "provider_name": result.provider_name,
                "request_id": request.request_id,
                "table_count": len(result.tables),
                "error_count": error_count,
                "warning_count": warning_count,
            },
            level="error" if error_count else "info",
        )
