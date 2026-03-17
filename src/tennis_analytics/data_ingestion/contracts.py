from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

import pandas as pd


class SourceCategory(str, Enum):
    LIVE_MATCH_STATE = "live_match_state"
    TOURNAMENT_METADATA = "tournament_metadata"
    PLAYER_CONTEXT = "player_context"
    HISTORICAL_MATCH_DATA = "historical_match_data"
    ANALYTICAL_SUPPORT_DATA = "analytical_support_data"


class ResolutionLevel(str, Enum):
    MATCH_SNAPSHOT = "match_snapshot"
    GAME = "game"
    POINT = "point"


class IssueSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class SourceRequest:
    categories: tuple[SourceCategory, ...]
    tours: tuple[str, ...] = ("ATP", "WTA")
    resolutions: tuple[ResolutionLevel, ...] = (
        ResolutionLevel.MATCH_SNAPSHOT,
        ResolutionLevel.GAME,
        ResolutionLevel.POINT,
    )
    force_refresh: bool = True
    use_cache: bool = False
    product_mode: str = "dev"
    as_of: datetime | None = None
    request_id: str = field(default_factory=lambda: str(uuid4()))

    def as_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "categories": [item.value for item in self.categories],
            "tours": list(self.tours),
            "resolutions": [item.value for item in self.resolutions],
            "force_refresh": self.force_refresh,
            "use_cache": self.use_cache,
            "product_mode": self.product_mode,
            "as_of": self.as_of.isoformat() if self.as_of else None,
        }


@dataclass(slots=True)
class IngestionIssue:
    severity: IssueSeverity
    category: SourceCategory
    provider_name: str
    table_name: str
    code: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity.value,
            "category": self.category.value,
            "provider_name": self.provider_name,
            "table_name": self.table_name,
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


@dataclass(slots=True)
class IngestionResult:
    provider_name: str
    request: SourceRequest
    tables: dict[str, pd.DataFrame]
    issues: list[IngestionIssue] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def has_errors(self) -> bool:
        return any(item.severity == IssueSeverity.ERROR for item in self.issues)

    @property
    def warning_count(self) -> int:
        return sum(item.severity == IssueSeverity.WARNING for item in self.issues)

    @property
    def error_count(self) -> int:
        return sum(item.severity == IssueSeverity.ERROR for item in self.issues)

    def issue_frame(self) -> pd.DataFrame:
        columns = [
            "severity",
            "category",
            "provider_name",
            "table_name",
            "code",
            "message",
            "details",
        ]
        if not self.issues:
            return pd.DataFrame(columns=columns)

        return pd.DataFrame([item.as_dict() for item in self.issues], columns=columns)