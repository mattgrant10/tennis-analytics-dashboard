import { readFile } from "node:fs/promises";
import { join } from "node:path";

import type { ScraperConfig } from "./contracts.js";
import { BrowserHtmlFetcher } from "./browser.js";

const FIXTURE_FILES: Array<[RegExp, string]> = [
  [/\/robots\.txt$/i, "sofascore_robots.txt"],
  [/sitemap.*\.xml(\.gz)?$/i, "sofascore_sitemap.xml"],
  [/\/tennis\/tournament\//i, "sofascore_tournament_page.html"],
  [/\/tennis\/player\//i, "sofascore_player_page.html"],
  [/\/tennis\/match\//i, "sofascore_match_page.html"]
];

export class ScrapeClient {
  private browserFetcher: BrowserHtmlFetcher | null = null;

  constructor(private readonly config: ScraperConfig) {}

  async fetchText(url: string): Promise<string> {
    if (this.config.fixtureMode) {
      const payload = await this.readFixture(url);
      return Buffer.from(payload).toString("utf-8");
    }

    if (this.config.browserMode && this.isBrowserEligible(url)) {
      this.browserFetcher ??= await BrowserHtmlFetcher.create(this.config);
      return await this.browserFetcher.fetch(url);
    }

    const response = await fetch(url, {
      headers: {
        "user-agent": this.config.userAgent,
        accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "accept-language": "en-US,en;q=0.8"
      },
      signal: AbortSignal.timeout(this.config.timeoutMs)
    });

    if (!response.ok) {
      throw new Error(`Request failed for ${url}: ${response.status} ${response.statusText}`);
    }
    return await response.text();
  }

  async close(): Promise<void> {
    if (!this.browserFetcher) {
      return;
    }
    await this.browserFetcher.close();
    this.browserFetcher = null;
  }

  async fetchBytes(url: string): Promise<Uint8Array> {
    if (this.config.fixtureMode) {
      return await this.readFixture(url);
    }

    const response = await fetch(url, {
      headers: {
        "user-agent": this.config.userAgent,
        accept: "application/xml,text/xml;q=0.9,*/*;q=0.8"
      },
      signal: AbortSignal.timeout(this.config.timeoutMs)
    });

    if (!response.ok) {
      throw new Error(`Request failed for ${url}: ${response.status} ${response.statusText}`);
    }
    return new Uint8Array(await response.arrayBuffer());
  }

  private async readFixture(url: string): Promise<Uint8Array> {
    if (!this.config.fixturesDir) {
      throw new Error("Fixture mode is enabled but no fixturesDir was provided.");
    }

    const match = FIXTURE_FILES.find(([pattern]) => pattern.test(url));
    if (!match) {
      throw new Error(`No fixture mapping is defined for ${url}`);
    }

    const [, fileName] = match;
    return await readFile(join(this.config.fixturesDir, fileName));
  }

  private isBrowserEligible(url: string): boolean {
    return !/robots\.txt$|\.xml(\.gz)?$/i.test(url);
  }
}
