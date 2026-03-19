from __future__ import annotations

import os

from tennis_analytics.data_ingestion.config import load_data_config
from tennis_analytics.data_ingestion.contracts import (
    IngestionResult,
    ResolutionLevel,
    SourceCategory,
    SourceRequest,
)
from tennis_analytics.data_ingestion.exceptions import UnsupportedSourceProviderError
from tennis_analytics.data_ingestion.mock_source import MockTennisDataSource
from tennis_analytics.data_ingestion.typescript_source import (
    TypeScriptSofascoreDataSource,
)
from tennis_analytics.data_ingestion.web_scrape.provider import WebScrapeTennisDataSource
from tennis_analytics.utils.config import AppConfig
from tennis_analytics.utils.diagnostics import DiagnosticsCollector


def build_source_provider(
    provider_name: str | None = None,
    malformed_variant: str | None = None,
):
    data_config = load_data_config()
    source_name = (
        provider_name
        or os.getenv("TENNIS_ANALYTICS_SOURCE_PROVIDER")
        or data_config.data.default_source
    )

    if source_name not in data_config.data.sources:
        raise UnsupportedSourceProviderError(
            f"Unknown source provider '{source_name}'. "
            f"Available providers={list(data_config.data.sources.keys())}"
        )

    settings = data_config.data.sources[source_name]
    if not settings.enabled:
        raise UnsupportedSourceProviderError(
            f"Provider '{source_name}' exists but is disabled."
        )

    if malformed_variant is not None:
        settings = settings.model_copy(update={"malformed_variant": malformed_variant})

    if source_name == "mock":
        return MockTennisDataSource(settings=settings)

    if source_name == "web_scrape":
        return WebScrapeTennisDataSource(settings=settings)

    if source_name == "typescript_scrape":
        return TypeScriptSofascoreDataSource(settings=settings)

    raise UnsupportedSourceProviderError(
        f"Provider '{source_name}' is declared but not yet implemented."
    )


def build_source_request(app_config: AppConfig) -> SourceRequest:
    data_config = load_data_config()

    categories = tuple(
        SourceCategory(item) for item in data_config.data.source_categories
    )
    resolutions = tuple(
        ResolutionLevel(item) for item in data_config.data.supported_resolutions
    )

    return SourceRequest(
        categories=categories,
        tours=tuple(tour.upper() for tour in data_config.data.supported_tours),
        resolutions=resolutions,
        force_refresh=True,
        use_cache=False,
        product_mode=app_config.app.product_mode,
    )


def fetch_source_bundle(
    app_config: AppConfig,
    diagnostics: DiagnosticsCollector,
    provider_name: str | None = None,
    malformed_variant: str | None = None,
) -> IngestionResult:
    provider = build_source_provider(
        provider_name=provider_name,
        malformed_variant=malformed_variant,
    )
    request = build_source_request(app_config)

    diagnostics.emit_event(
        stage="ingestion",
        operation="provider_resolved",
        message="Ingestion provider resolved.",
        payload={
            "provider_name": provider.provider_name,
            "request": request.as_dict(),
            "malformed_variant": getattr(provider.settings, "malformed_variant", "none"),
        },
    )

    return provider.fetch(request=request, diagnostics=diagnostics)
