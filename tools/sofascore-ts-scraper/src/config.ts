import type { ScraperConfig } from "./contracts.js";

export const DEFAULT_CONFIG: ScraperConfig = {
  landingUrls: ["https://www.sofascore.com/tennis"],
  sitemapUrls: [
    "https://www.sofascore.com/sitemaps/en_sitemap_events_index.xml.gz",
    "https://www.sofascore.com/sitemaps/en_sitemap_players_index.xml.gz",
    "https://www.sofascore.com/sitemaps/en_sitemap_tournaments_index.xml.gz"
  ],
  robotsUrl: "https://www.sofascore.com/robots.txt",
  preferSitemaps: true,
  maxSitemapChildren: 2,
  maxTournamentUrls: 6,
  maxPlayerUrls: 8,
  maxMatchUrls: 8,
  tours: ["ATP", "WTA"],
  userAgent: "tennis-analytics-dashboard-typescript/0.1 (+local research scraper)",
  timeoutMs: 20_000,
  fixtureMode: false,
  fixturesDir: null,
  browserMode: false,
  browserHeadless: true,
  browserWaitMs: 4_000
};
