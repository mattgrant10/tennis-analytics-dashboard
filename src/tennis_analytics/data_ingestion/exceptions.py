from __future__ import annotations


class TennisAnalyticsError(Exception):
    """Base exception for the repository."""


class IngestionError(TennisAnalyticsError):
    """Raised when ingestion returns fatal validation findings or cannot proceed."""


class UnsupportedSourceProviderError(IngestionError):
    """Raised when a requested provider does not exist or is not enabled."""


class SourceValidationError(IngestionError):
    """Raised when a raw source artifact is not a valid tabular structure."""