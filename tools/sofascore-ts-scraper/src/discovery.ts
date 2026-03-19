import { gunzipSync } from "node:zlib";
import { XMLParser } from "fast-xml-parser";
import * as cheerio from "cheerio";

import type { ScrapeTarget, ScrapeTargetType, ScraperConfig } from "./contracts.js";
import { ScrapeClient } from "./client.js";

const parser = new XMLParser({
  ignoreAttributes: false,
  trimValues: true
});

function asArray<T>(value: T | T[] | undefined): T[] {
  if (value === undefined) {
    return [];
  }
  return Array.isArray(value) ? value : [value];
}

export function extractSitemapsFromRobots(robotsText: string): string[] {
  return robotsText
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.toLowerCase().startsWith("sitemap:"))
    .map((line) => line.slice(line.indexOf(":") + 1).trim())
    .filter((value): value is string => Boolean(value));
}

function decompressIfNeeded(payload: Uint8Array, url: string): Uint8Array {
  return url.endsWith(".gz") ? gunzipSync(payload) : payload;
}

function parseXmlLocs(payload: Uint8Array, url: string): string[] {
  const xmlText = Buffer.from(decompressIfNeeded(payload, url)).toString("utf-8");
  const document = parser.parse(xmlText) as Record<string, unknown>;
  const locs: string[] = [];

  const visit = (node: unknown): void => {
    if (node === null || node === undefined) {
      return;
    }
    if (typeof node === "string") {
      return;
    }
    if (Array.isArray(node)) {
      node.forEach(visit);
      return;
    }
    if (typeof node === "object") {
      for (const [key, value] of Object.entries(node)) {
        if (key === "loc") {
          for (const item of asArray(value)) {
            if (typeof item === "string" && item.trim()) {
              locs.push(item.trim());
            }
          }
        } else {
          visit(value);
        }
      }
    }
  };

  visit(document);
  return locs;
}

function classifyUrl(url: string): ScrapeTargetType | null {
  if (url.includes("/tennis/tournament/")) {
    return "tournament";
  }
  if (url.includes("/tennis/player/")) {
    return "player";
  }
  if (url.includes("/tennis/match/")) {
    return "match";
  }
  return null;
}

function extractLandingLinks(html: string, baseUrl: string): string[] {
  const $ = cheerio.load(html);
  const urls = new Set<string>();

  $("a[href]").each((_, element) => {
    const href = $(element).attr("href");
    if (!href) {
      return;
    }
    const absolute = new URL(href, baseUrl).toString();
    if (absolute.includes("/tennis/")) {
      urls.add(absolute);
    }
  });

  return [...urls];
}

function isNeeded(targetType: ScrapeTargetType): boolean {
  return targetType === "tournament" || targetType === "player" || targetType === "match";
}

export async function discoverTargets(
  client: ScrapeClient,
  config: ScraperConfig
): Promise<Record<ScrapeTargetType, ScrapeTarget[]>> {
  const targets: Record<ScrapeTargetType, ScrapeTarget[]> = {
    tournament: [],
    player: [],
    match: []
  };
  const caps: Record<ScrapeTargetType, number> = {
    tournament: config.maxTournamentUrls,
    player: config.maxPlayerUrls,
    match: config.maxMatchUrls
  };
  const seen = new Set<string>();
  const discoveryErrors: string[] = [];

  const addTarget = (url: string, targetType: ScrapeTargetType, source: string): void => {
    if (!isNeeded(targetType)) {
      return;
    }
    if (targets[targetType].length >= caps[targetType]) {
      return;
    }
    if (seen.has(url)) {
      return;
    }
    seen.add(url);
    targets[targetType].push({ url, target_type: targetType, source });
  };

  for (const landingUrl of config.landingUrls) {
    try {
      const html = await client.fetchText(landingUrl);
      for (const url of extractLandingLinks(html, landingUrl)) {
        const targetType = classifyUrl(url);
        if (targetType) {
          addTarget(url, targetType, "landing_page");
        }
      }
    } catch (error) {
      discoveryErrors.push(
        `landing ${landingUrl}: ${error instanceof Error ? error.message : String(error)}`
      );
      continue;
    }
  }

  let sitemapUrls = [...config.sitemapUrls];
  if (config.preferSitemaps && sitemapUrls.length === 0 && config.robotsUrl) {
    try {
      const robotsText = await client.fetchText(config.robotsUrl);
      sitemapUrls = extractSitemapsFromRobots(robotsText);
    } catch (error) {
      discoveryErrors.push(
        `robots ${config.robotsUrl}: ${error instanceof Error ? error.message : String(error)}`
      );
      sitemapUrls = [];
    }
  }

  for (const sitemapUrl of sitemapUrls) {
    let locs: string[] = [];
    try {
      locs = parseXmlLocs(await client.fetchBytes(sitemapUrl), sitemapUrl);
    } catch (error) {
      discoveryErrors.push(
        `sitemap ${sitemapUrl}: ${error instanceof Error ? error.message : String(error)}`
      );
      continue;
    }

    const childSitemaps = locs.filter((loc) => loc.endsWith(".xml") || loc.endsWith(".xml.gz"));
    if (childSitemaps.length > 0) {
      for (const childUrl of childSitemaps.slice(0, config.maxSitemapChildren)) {
        let childLocs: string[] = [];
        try {
          childLocs = parseXmlLocs(await client.fetchBytes(childUrl), childUrl);
        } catch (error) {
          discoveryErrors.push(
            `sitemap child ${childUrl}: ${error instanceof Error ? error.message : String(error)}`
          );
          continue;
        }

        for (const loc of childLocs) {
          const targetType = classifyUrl(loc);
          if (targetType) {
            addTarget(loc, targetType, "sitemap_child");
          }
        }
      }
      continue;
    }

    for (const loc of locs) {
      const targetType = classifyUrl(loc);
      if (targetType) {
        addTarget(loc, targetType, "sitemap");
      }
    }
  }

  if (
    !config.fixtureMode &&
    targets.tournament.length === 0 &&
    targets.player.length === 0 &&
    targets.match.length === 0
  ) {
    const details =
      discoveryErrors.length > 0
        ? discoveryErrors.slice(0, 5).join(" | ")
        : "No tennis targets were discovered from the landing page or configured sitemaps.";
    throw new Error(`Live discovery returned zero SofaScore tennis targets. ${details}`);
  }

  return targets;
}
