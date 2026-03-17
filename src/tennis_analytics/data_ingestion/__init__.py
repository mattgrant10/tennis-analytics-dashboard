"""Source acquisition layer."""
from tennis_analytics.data_ingestion.contracts import (
    IngestionIssue,
    IngestionResult,
    IssueSeverity,
    ResolutionLevel,
    SourceCategory,
    SourceRequest,
)
from tennis_analytics.data_ingestion.factory import (
    build_source_provider,
    build_source_request,
    fetch_source_bundle,
)

__all__ = [
    "IngestionIssue",
    "IngestionResult",
    "IssueSeverity",
    "ResolutionLevel",
    "SourceCategory",
    "SourceRequest",
    "build_source_provider",
    "build_source_request",
    "fetch_source_bundle",
]
