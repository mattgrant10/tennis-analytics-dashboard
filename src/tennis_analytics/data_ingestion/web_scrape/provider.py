from __future__ import annotations

import pandas as pd

from tennis_analytics.data_ingestion.base import TennisDataSource
from tennis_analytics.data_ingestion.contracts import (
    IngestionResult,
    SourceCategory,
    SourceRequest,
)
from tennis_analytics.data_ingestion.validators import expected_columns_for
from tennis_analytics.data_ingestion.web_scrape.adapters.sofascore_adapter import (
    SofascoreTennisAdapter,
)
from tennis_analytics.data_ingestion.web_scrape.client import WebScrapeClient
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


class WebScrapeTennisDataSource(TennisDataSource):
    provider_name = "web_scrape"
    supported_categories = tuple(SourceCategory)

    def _build_adapter(self):
        adapter_name = (self.settings.provider or "sofascore_tennis").strip().lower()
        if adapter_name == "sofascore_tennis":
            return SofascoreTennisAdapter(settings=self.settings)
        raise ValueError(f"Unknown web-scrape adapter '{adapter_name}'.")

    def fetch(
        self,
        request: SourceRequest,
        diagnostics: DiagnosticsCollector,
    ) -> IngestionResult:
        diagnostics.emit_event(
            stage="ingestion",
            operation="web_scrape_provider_start",
            message="Web-scrape ingestion provider started.",
            payload={
                "request_id": request.request_id,
                "provider_name": self.provider_name,
                "adapter_name": self.settings.provider or "sofascore_tennis",
                "requested_categories": [item.value for item in request.categories],
                "requested_tours": list(request.tours),
            },
        )

        client = WebScrapeClient(settings=self.settings)
        adapter = self._build_adapter()
        raw_tables, adapter_metadata = adapter.collect_tables(
            client=client,
            request=request,
            diagnostics=diagnostics,
        )

        issues = []
        category_map = {
            "raw_players": SourceCategory.PLAYER_CONTEXT,
            "raw_tournaments": SourceCategory.TOURNAMENT_METADATA,
            "raw_live_matches": SourceCategory.LIVE_MATCH_STATE,
            "raw_game_states": SourceCategory.LIVE_MATCH_STATE,
            "raw_point_events": SourceCategory.LIVE_MATCH_STATE,
            "raw_historical_player_matches": SourceCategory.HISTORICAL_MATCH_DATA,
            "raw_head_to_head": SourceCategory.ANALYTICAL_SUPPORT_DATA,
        }

        validated_tables: dict[str, pd.DataFrame] = {}

        for table_name, category in category_map.items():
            if category not in request.categories:
                continue

            raw_obj = raw_tables.get(
                table_name,
                pd.DataFrame(columns=expected_columns_for(table_name)),
            )

            validated_tables[table_name] = self._validate_and_capture(
                table_name=table_name,
                category=category,
                raw_obj=raw_obj,
                diagnostics=diagnostics,
                issues=issues,
                notes=(
                    f"provider={self.provider_name} | "
                    f"adapter={adapter_metadata['adapter_name']} | "
                    f"source_method=public_html_and_sitemaps"
                ),
            )

        result = IngestionResult(
            provider_name=self.provider_name,
            request=request,
            tables=validated_tables,
            issues=issues,
            metadata={
                "provider_name": self.provider_name,
                "adapter_name": adapter_metadata["adapter_name"],
                "request_id": request.request_id,
                "requested_categories": [item.value for item in request.categories],
                "requested_tours": list(request.tours),
                "returned_tables": list(validated_tables.keys()),
                "error_count": sum(item.severity.value == "error" for item in issues),
                "warning_count": sum(item.severity.value == "warning" for item in issues),
                "adapter_metadata": adapter_metadata,
            },
        )

        self._emit_fetch_summary(
            request=request,
            result=result,
            diagnostics=diagnostics,
        )
        return result