from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

from tennis_analytics.data_ingestion.base import TennisDataSource
from tennis_analytics.data_ingestion.contracts import (
    IngestionIssue,
    IngestionResult,
    IssueSeverity,
    SourceCategory,
    SourceRequest,
)
from tennis_analytics.data_ingestion.validators import expected_columns_for
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def _env_flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class TypeScriptSofascoreDataSource(TennisDataSource):
    provider_name = "typescript_scrape"
    supported_categories = tuple(SourceCategory)

    @staticmethod
    def _category_map() -> dict[str, SourceCategory]:
        return {
            "raw_players": SourceCategory.PLAYER_CONTEXT,
            "raw_tournaments": SourceCategory.TOURNAMENT_METADATA,
            "raw_live_matches": SourceCategory.LIVE_MATCH_STATE,
            "raw_game_states": SourceCategory.LIVE_MATCH_STATE,
            "raw_point_events": SourceCategory.LIVE_MATCH_STATE,
            "raw_historical_player_matches": SourceCategory.HISTORICAL_MATCH_DATA,
            "raw_head_to_head": SourceCategory.ANALYTICAL_SUPPORT_DATA,
        }

    @staticmethod
    def _rows_to_frame(table_name: str, rows: list[dict[str, object]] | object) -> pd.DataFrame:
        expected = expected_columns_for(table_name)
        if not isinstance(rows, list) or not rows:
            return pd.DataFrame(columns=expected)

        frame = pd.DataFrame(rows)
        for column in expected:
            if column not in frame.columns:
                frame[column] = None
        return frame.reindex(columns=expected)

    @staticmethod
    def _truncate(value: str, limit: int = 800) -> str:
        if len(value) <= limit:
            return value
        return f"{value[:limit]}..."

    def _repo_root(self) -> Path:
        return Path(__file__).resolve().parents[3]

    def _workspace_dir(self) -> Path:
        configured = (
            os.getenv("TENNIS_ANALYTICS_TS_WORKSPACE_DIR")
            or self.settings.workspace_dir
            or "tools/sofascore-ts-scraper"
        )
        path = Path(configured)
        if path.is_absolute():
            return path
        return self._repo_root() / path

    def _fixture_dir(self) -> Path | None:
        configured = (
            os.getenv("TENNIS_ANALYTICS_TS_FIXTURE_DIR") or self.settings.fixture_dir
        )
        if not configured:
            return None
        path = Path(configured)
        if path.is_absolute():
            return path
        return self._repo_root() / path

    def _build_command(
        self,
        *,
        workspace_dir: Path,
        output_path: Path,
        request: SourceRequest,
    ) -> list[str]:
        dist_cli = workspace_dir / "dist" / "cli.js"
        if dist_cli.exists():
            command = [
                os.getenv("TENNIS_ANALYTICS_TS_NODE_COMMAND", self.settings.node_command),
                str(dist_cli),
                "--out",
                str(output_path),
            ]
        else:
            command = [
                os.getenv("TENNIS_ANALYTICS_TS_NPM_COMMAND", self.settings.npm_command),
                "run",
                self.settings.npm_script,
                "--",
                "--out",
                str(output_path),
            ]

        fixture_mode = _env_flag(
            "TENNIS_ANALYTICS_TS_FIXTURE_MODE",
            self.settings.fixture_mode,
        )
        browser_mode = _env_flag(
            "TENNIS_ANALYTICS_TS_BROWSER_MODE",
            self.settings.browser_mode,
        )
        browser_headless = _env_flag(
            "TENNIS_ANALYTICS_TS_BROWSER_HEADLESS",
            self.settings.browser_headless,
        )
        browser_wait_ms = int(
            os.getenv("TENNIS_ANALYTICS_TS_BROWSER_WAIT_MS")
            or self.settings.browser_wait_ms
        )

        if fixture_mode:
            command.append("--fixture-mode")
            fixture_dir = self._fixture_dir()
            if fixture_dir is not None:
                command.extend(["--fixtures-dir", str(fixture_dir)])

        if browser_mode:
            command.append("--browser-mode")
            if not browser_headless:
                command.append("--browser-headed")
            command.extend(["--browser-wait-ms", str(browser_wait_ms)])

        if not fixture_mode:
            for landing_url in self.settings.landing_urls:
                command.extend(["--landing-url", landing_url])
            for sitemap_url in self.settings.sitemap_urls:
                command.extend(["--sitemap-url", sitemap_url])
        for tour in request.tours:
            command.extend(["--tour", tour])

        command.extend(
            [
                "--max-tournament-urls",
                str(self.settings.max_tournament_urls),
                "--max-player-urls",
                str(self.settings.max_player_urls),
                "--max-match-urls",
                str(self.settings.max_match_urls),
            ]
        )
        return command

    def _run_scraper(
        self,
        *,
        request: SourceRequest,
        diagnostics: DiagnosticsCollector,
    ) -> tuple[dict[str, object], dict[str, object]]:
        workspace_dir = self._workspace_dir()
        if not workspace_dir.exists():
            raise FileNotFoundError(
                f"TypeScript scraper workspace does not exist: {workspace_dir}"
            )

        if self.settings.build_before_run:
            build_command = [
                os.getenv("TENNIS_ANALYTICS_TS_NPM_COMMAND", self.settings.npm_command),
                "run",
                "build",
            ]
            build_result = subprocess.run(
                build_command,
                cwd=str(workspace_dir),
                capture_output=True,
                text=True,
                check=False,
            )
            if build_result.returncode != 0:
                raise RuntimeError(
                    "TypeScript scraper build failed.\n"
                    f"stdout={self._truncate(build_result.stdout)}\n"
                    f"stderr={self._truncate(build_result.stderr)}"
                )

        with tempfile.NamedTemporaryFile(
            suffix=".json",
            prefix="tennis_ts_scrape_",
            delete=False,
        ) as handle:
            output_path = Path(handle.name)

        command = self._build_command(
            workspace_dir=workspace_dir,
            output_path=output_path,
            request=request,
        )
        diagnostics.emit_event(
            stage="ingestion",
            operation="typescript_scrape_command",
            message="Launching TypeScript SofaScore scraper.",
            payload={
                "provider_name": self.provider_name,
                "workspace_dir": str(workspace_dir),
                "command": command,
            },
        )

        try:
            result = subprocess.run(
                command,
                cwd=str(workspace_dir),
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError(
                    "TypeScript scraper execution failed.\n"
                    f"stdout={self._truncate(result.stdout)}\n"
                    f"stderr={self._truncate(result.stderr)}"
                )

            with output_path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        finally:
            output_path.unlink(missing_ok=True)

        if not isinstance(payload, dict):
            raise RuntimeError("TypeScript scraper returned a non-object JSON payload.")

        tables = payload.get("tables", {})
        metadata = payload.get("metadata", {})
        if not isinstance(tables, dict):
            raise RuntimeError("TypeScript scraper payload is missing a valid 'tables' object.")
        if not isinstance(metadata, dict):
            metadata = {}
        return tables, metadata

    def fetch(
        self,
        request: SourceRequest,
        diagnostics: DiagnosticsCollector,
    ) -> IngestionResult:
        diagnostics.emit_event(
            stage="ingestion",
            operation="typescript_scrape_provider_start",
            message="TypeScript SofaScore ingestion provider started.",
            payload={
                "request_id": request.request_id,
                "provider_name": self.provider_name,
                "requested_categories": [item.value for item in request.categories],
                "requested_tours": list(request.tours),
            },
        )

        issues: list[IngestionIssue] = []
        raw_tables: dict[str, object] = {}
        scraper_metadata: dict[str, object] = {}

        try:
            raw_tables, scraper_metadata = self._run_scraper(
                request=request,
                diagnostics=diagnostics,
            )
        except Exception as exc:
            message = str(exc)
            issues.append(
                IngestionIssue(
                    severity=IssueSeverity.ERROR,
                    category=SourceCategory.LIVE_MATCH_STATE,
                    provider_name=self.provider_name,
                    table_name="raw_live_matches",
                    code="PROVIDER_EXECUTION_FAILED",
                    message=message,
                    details={"workspace_dir": str(self._workspace_dir())},
                )
            )
            diagnostics.emit_event(
                stage="ingestion",
                operation="typescript_scrape_provider_failed",
                message="TypeScript SofaScore ingestion provider failed.",
                payload={
                    "provider_name": self.provider_name,
                    "error": message,
                    "workspace_dir": str(self._workspace_dir()),
                },
                level="error",
            )

        validated_tables: dict[str, pd.DataFrame] = {}
        for table_name, category in self._category_map().items():
            if category not in request.categories:
                continue

            validated_tables[table_name] = self._validate_and_capture(
                table_name=table_name,
                category=category,
                raw_obj=self._rows_to_frame(table_name, raw_tables.get(table_name, [])),
                diagnostics=diagnostics,
                issues=issues,
                notes=(
                    f"provider={self.provider_name} | "
                    "source_method=typescript_cli_json_bridge"
                ),
            )

        result = IngestionResult(
            provider_name=self.provider_name,
            request=request,
            tables=validated_tables,
            issues=issues,
            metadata={
                "provider_name": self.provider_name,
                "request_id": request.request_id,
                "requested_categories": [item.value for item in request.categories],
                "requested_tours": list(request.tours),
                "returned_tables": list(validated_tables.keys()),
                "error_count": sum(item.severity.value == "error" for item in issues),
                "warning_count": sum(item.severity.value == "warning" for item in issues),
                "workspace_dir": str(self._workspace_dir()),
                "scraper_metadata": scraper_metadata,
                "fixture_mode": _env_flag(
                    "TENNIS_ANALYTICS_TS_FIXTURE_MODE",
                    self.settings.fixture_mode,
                ),
                "browser_mode": _env_flag(
                    "TENNIS_ANALYTICS_TS_BROWSER_MODE",
                    self.settings.browser_mode,
                ),
            },
        )

        self._emit_fetch_summary(
            request=request,
            result=result,
            diagnostics=diagnostics,
        )
        return result
