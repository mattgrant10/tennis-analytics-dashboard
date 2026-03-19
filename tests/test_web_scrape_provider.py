from __future__ import annotations

from pathlib import Path

from tennis_analytics.data_ingestion.config import ProviderSettings
from tennis_analytics.data_ingestion.contracts import (
    ResolutionLevel,
    SourceCategory,
    SourceRequest,
)
from tennis_analytics.data_ingestion.web_scrape.discovery import _extract_sitemaps_from_robots
from tennis_analytics.data_ingestion.web_scrape.models import ScrapeResponse
from tennis_analytics.data_ingestion.web_scrape.parsers.sofascore_tennis import (
    parse_match_page,
    parse_player_page,
    parse_tournament_page,
)
from tennis_analytics.data_ingestion.web_scrape.provider import WebScrapeTennisDataSource


def _fixture_text(name: str) -> str:
    path = Path(__file__).parent / "fixtures" / name
    return path.read_text(encoding="utf-8")


def _fixture_bytes(name: str) -> bytes:
    path = Path(__file__).parent / "fixtures" / name
    return path.read_bytes()


def test_robots_fixture_exposes_sitemap_url() -> None:
    robots_text = _fixture_text("sofascore_robots.txt")
    sitemaps = _extract_sitemaps_from_robots(robots_text)
    assert sitemaps == ["https://www.sofascore.com/sitemaps/en_sitemap_tennis_test.xml"]


def test_parse_tournament_page_fixture() -> None:
    html = _fixture_text("sofascore_tournament_page.html")
    row = parse_tournament_page(
        html,
        "https://www.sofascore.com/tennis/tournament/atp/indian-wells/2487",
    )
    assert row is not None
    assert row["tour"] == "ATP"
    assert row["surface"] == "hard"
    assert row["tournament_id"] == "sofascore_tournament_2487"


def test_parse_player_page_fixture() -> None:
    html = _fixture_text("sofascore_player_page.html")
    parsed = parse_player_page(
        html,
        "https://www.sofascore.com/tennis/player/rybakina-elena/186312",
    )
    assert parsed["player_row"]["tour"] == "WTA"
    assert parsed["player_row"]["ranking"] == 2
    assert parsed["historical_rows"]
    assert parsed["historical_rows"][0]["won"] == 0


def test_parse_match_page_fixture() -> None:
    html = _fixture_text("sofascore_match_page.html")
    parsed = parse_match_page(
        html,
        "https://www.sofascore.com/tennis/match/elena-rybakina-elina-svitolina/TAvsmBzb",
    )
    row = parsed["live_match_row"]
    assert row["tour"] == "WTA"
    assert row["surface"] == "hard"
    assert row["set_score"] == "7-5, 6-4"
    assert row["sets_a"] == 2
    assert row["sets_b"] == 0
    assert parsed["game_state_rows"]


def test_web_scrape_provider_with_monkeypatched_fixtures(monkeypatch, diagnostics) -> None:
    robots_url = "https://www.sofascore.com/robots.txt"
    sitemap_url = "https://www.sofascore.com/sitemaps/en_sitemap_tennis_test.xml"
    tournament_url = "https://www.sofascore.com/tennis/tournament/atp/indian-wells/2487"
    player_url = "https://www.sofascore.com/tennis/player/rybakina-elena/186312"
    match_url = "https://www.sofascore.com/tennis/match/elena-rybakina-elina-svitolina/TAvsmBzb"

    text_map = {
        robots_url: _fixture_text("sofascore_robots.txt"),
        tournament_url: _fixture_text("sofascore_tournament_page.html"),
        player_url: _fixture_text("sofascore_player_page.html"),
        match_url: _fixture_text("sofascore_match_page.html"),
    }
    bytes_map = {
        sitemap_url: _fixture_bytes("sofascore_sitemap.xml"),
    }

    def fake_fetch_text(self, url: str, force_refresh: bool = False):
        return ScrapeResponse(
            url=url,
            status_code=200,
            content_type="text/html",
            text=text_map[url],
            from_cache=False,
        )

    def fake_fetch_bytes(self, url: str, force_refresh: bool = False):
        return ScrapeResponse(
            url=url,
            status_code=200,
            content_type="application/xml",
            content=bytes_map[url],
            from_cache=False,
        )

    monkeypatch.setattr(
        "tennis_analytics.data_ingestion.web_scrape.client.WebScrapeClient.fetch_text",
        fake_fetch_text,
    )
    monkeypatch.setattr(
        "tennis_analytics.data_ingestion.web_scrape.client.WebScrapeClient.fetch_bytes",
        fake_fetch_bytes,
    )

    settings = ProviderSettings(
        enabled=True,
        provider="sofascore_tennis",
        robots_url=robots_url,
        landing_urls=[],
        sitemap_urls=[sitemap_url],
        prefer_sitemaps=True,
        max_sitemap_children=1,
        max_tournament_urls=4,
        max_player_urls=4,
        max_match_urls=4,
        cache_enabled=False,
        request_timeout_seconds=5,
        rate_limit_per_minute=60,
        user_agent="tennis-analytics-dashboard-test",
    )

    provider = WebScrapeTennisDataSource(settings=settings)
    request = SourceRequest(
        categories=tuple(SourceCategory),
        tours=("ATP", "WTA"),
        resolutions=(
            ResolutionLevel.MATCH_SNAPSHOT,
            ResolutionLevel.GAME,
            ResolutionLevel.POINT,
        ),
        product_mode="test",
    )

    result = provider.fetch(request=request, diagnostics=diagnostics)

    assert "raw_tournaments" in result.tables
    assert "raw_players" in result.tables
    assert "raw_live_matches" in result.tables

    assert result.tables["raw_tournaments"].shape[0] >= 1
    assert result.tables["raw_players"].shape[0] >= 1
    assert result.tables["raw_live_matches"].shape[0] >= 1
    assert result.metadata["adapter_name"] == "sofascore_tennis"