from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(slots=True)
class IngestionDiagnostic:
    category: str
    message: str
    severity: str = "warning"


@dataclass(slots=True)
class IngestionResult:
    payload: Any
    diagnostics: list[IngestionDiagnostic] = field(default_factory=list)
    ok: bool = True


class TennisSource(Protocol):
    def fetch_live_match_state(self) -> IngestionResult: ...
    def fetch_tournament_metadata(self) -> IngestionResult: ...
    def fetch_player_context(self) -> IngestionResult: ...
    def fetch_historical_matches(self) -> IngestionResult: ...
    def fetch_comparative_support(self) -> IngestionResult: ...
