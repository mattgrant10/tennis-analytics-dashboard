from __future__ import annotations

import gzip
import xml.etree.ElementTree as ET
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from tennis_analytics.data_ingestion.contracts import SourceCategory, SourceRequest
from tennis_analytics.data_ingestion.web_scrape.models import ScrapeTarget


def _extract_sitemaps_from_robots(robots_text: str) -> list[str]:
    sitemaps: list[str] = []
    for raw_line in robots_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.lower().startswith("sitemap:"):
            _, value = line.split(":", 1)
            sitemaps.append(value.strip())
    return sitemaps


def _decompress_if_needed(payload: bytes, url: str) -> bytes:
    if url.endswith(".gz"):
        return gzip.decompress(payload)
    return payload


def _parse_xml_locs(payload: bytes, url: str) -> list[str]:
    xml_bytes = _decompress_if_needed(payload, url)
    root = ET.fromstring(xml_bytes)
    locs: list[str] = []

    for element in root.iter():
        if element.tag.endswith("loc") and element.text:
            locs.append(element.text.strip())

    return locs


def _classify_url(url: str) -> str | None:
    if "/tennis/tournament/" in url:
        return "tournament"
    if "/tennis/player/" in url:
        return "player"
    if "/tennis/match/" in url:
        return "match"
    return None


def _extract_landing_links(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    urls: list[str] = []

    for anchor in soup.select("a[href]"):
        href = anchor.get("href")
        if not href:
            continue
        absolute = urljoin(base_url, href)
        if "/tennis/" not in absolute:
            continue
        urls.append(absolute)

    return urls


def _needs_target_type(
    request: SourceRequest,
    target_type: str,
) -> bool:
    category_set = set(request.categories)

    if target_type == "tournament":
        return SourceCategory.TOURNAMENT_METADATA in category_set
    if target_type == "player":
        return (
            SourceCategory.PLAYER_CONTEXT in category_set
            or SourceCategory.HISTORICAL_MATCH_DATA in category_set
        )
    if target_type == "match":
        return (
            SourceCategory.LIVE_MATCH_STATE in category_set
            or SourceCategory.ANALYTICAL_SUPPORT_DATA in category_set
        )
    return False


def discover_sofascore_targets(
    client,
    settings,
    request: SourceRequest,
    diagnostics=None,
) -> dict[str, list[ScrapeTarget]]:
    targets: dict[str, list[ScrapeTarget]] = {
        "tournament": [],
        "player": [],
        "match": [],
    }
    caps = {
        "tournament": int(settings.max_tournament_urls),
        "player": int(settings.max_player_urls),
        "match": int(settings.max_match_urls),
    }
    seen_urls: set[str] = set()

    def add_target(url: str, target_type: str, source: str) -> None:
        if not _needs_target_type(request, target_type):
            return
        if len(targets[target_type]) >= caps[target_type]:
            return
        if url in seen_urls:
            return
        seen_urls.add(url)
        targets[target_type].append(
            ScrapeTarget(url=url, target_type=target_type, source=source)
        )

    for landing_url in getattr(settings, "landing_urls", []):
        try:
            response = client.fetch_text(landing_url)
            for url in _extract_landing_links(response.text or "", landing_url):
                target_type = _classify_url(url)
                if target_type is not None:
                    add_target(url, target_type, source="landing_page")
        except Exception as exc:
            if diagnostics is not None:
                diagnostics.emit_event(
                    stage="ingestion",
                    operation="web_scrape_landing_discovery_warning",
                    message="Landing-page discovery failed; continuing with sitemap discovery.",
                    payload={"landing_url": landing_url, "error": str(exc)},
                    level="warning",
                )

    sitemap_urls = list(getattr(settings, "sitemap_urls", []))
    if getattr(settings, "prefer_sitemaps", True) and not sitemap_urls and getattr(settings, "robots_url", None):
        try:
            robots_response = client.fetch_text(settings.robots_url)
            sitemap_urls = _extract_sitemaps_from_robots(robots_response.text or "")
        except Exception as exc:
            if diagnostics is not None:
                diagnostics.emit_event(
                    stage="ingestion",
                    operation="web_scrape_robots_discovery_warning",
                    message="robots.txt sitemap discovery failed.",
                    payload={"robots_url": settings.robots_url, "error": str(exc)},
                    level="warning",
                )

    max_children = int(getattr(settings, "max_sitemap_children", 2))

    for sitemap_url in sitemap_urls:
        try:
            sitemap_response = client.fetch_bytes(sitemap_url)
            locs = _parse_xml_locs(sitemap_response.content or b"", sitemap_url)
        except Exception as exc:
            if diagnostics is not None:
                diagnostics.emit_event(
                    stage="ingestion",
                    operation="web_scrape_sitemap_warning",
                    message="Sitemap fetch or parse failed; continuing.",
                    payload={"sitemap_url": sitemap_url, "error": str(exc)},
                    level="warning",
                )
            continue

        child_sitemaps = [loc for loc in locs if loc.endswith(".xml") or loc.endswith(".xml.gz")]
        if child_sitemaps:
            for child_url in child_sitemaps[:max_children]:
                try:
                    child_response = client.fetch_bytes(child_url)
                    child_locs = _parse_xml_locs(child_response.content or b"", child_url)
                except Exception as exc:
                    if diagnostics is not None:
                        diagnostics.emit_event(
                            stage="ingestion",
                            operation="web_scrape_child_sitemap_warning",
                            message="Child sitemap fetch or parse failed; continuing.",
                            payload={"child_sitemap_url": child_url, "error": str(exc)},
                            level="warning",
                        )
                    continue

                for loc in child_locs:
                    target_type = _classify_url(loc)
                    if target_type is not None:
                        add_target(loc, target_type, source="sitemap_child")
        else:
            for loc in locs:
                target_type = _classify_url(loc)
                if target_type is not None:
                    add_target(loc, target_type, source="sitemap")

    if diagnostics is not None:
        diagnostics.emit_event(
            stage="ingestion",
            operation="web_scrape_discovery_summary",
            message="Web-scrape discovery completed.",
            payload={
                "tournament_targets": [target.url for target in targets["tournament"]],
                "player_targets": [target.url for target in targets["player"]],
                "match_targets": [target.url for target in targets["match"]],
            },
        )

    return targets