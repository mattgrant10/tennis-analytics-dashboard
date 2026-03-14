from pathlib import Path

from tennis_analytics.data_ingestion.factory import build_source


def test_mock_source_returns_live_payload() -> None:
    source = build_source(Path(__file__).resolve().parents[1])
    result = source.fetch_live_match_state()
    assert result.ok is True
    assert isinstance(result.payload, list)
    assert result.payload[0]["match_id"] == "m1"
