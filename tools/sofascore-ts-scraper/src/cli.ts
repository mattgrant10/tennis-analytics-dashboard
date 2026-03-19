import { mkdir, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";

import { DEFAULT_CONFIG } from "./config.js";
import { scrapeSofascoreTennis } from "./index.js";

type CliOptions = {
  out?: string;
  fixtureMode: boolean;
  fixturesDir?: string;
  browserMode: boolean;
  browserHeadless: boolean;
  browserWaitMs: number;
  landingUrls: string[];
  sitemapUrls: string[];
  tours: string[];
  maxTournamentUrls: number;
  maxPlayerUrls: number;
  maxMatchUrls: number;
  help: boolean;
};

function parseArgs(argv: string[]): CliOptions {
  const options: CliOptions = {
    fixtureMode: false,
    browserMode: false,
    browserHeadless: DEFAULT_CONFIG.browserHeadless,
    browserWaitMs: DEFAULT_CONFIG.browserWaitMs,
    landingUrls: [],
    sitemapUrls: [],
    tours: [],
    maxTournamentUrls: DEFAULT_CONFIG.maxTournamentUrls,
    maxPlayerUrls: DEFAULT_CONFIG.maxPlayerUrls,
    maxMatchUrls: DEFAULT_CONFIG.maxMatchUrls,
    help: false
  };

  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (!arg) {
      continue;
    }

    if (arg === "--help" || arg === "-h") {
      options.help = true;
      continue;
    }
    if (arg === "--fixture-mode") {
      options.fixtureMode = true;
      continue;
    }
    if (arg === "--browser-mode") {
      options.browserMode = true;
      continue;
    }
    if (arg === "--browser-headed") {
      options.browserHeadless = false;
      continue;
    }
    if (arg === "--out") {
      options.out = argv[index + 1];
      index += 1;
      continue;
    }
    if (arg === "--fixtures-dir") {
      options.fixturesDir = argv[index + 1];
      index += 1;
      continue;
    }
    if (arg === "--landing-url") {
      const value = argv[index + 1];
      if (value) {
        options.landingUrls.push(value);
      }
      index += 1;
      continue;
    }
    if (arg === "--sitemap-url") {
      const value = argv[index + 1];
      if (value) {
        options.sitemapUrls.push(value);
      }
      index += 1;
      continue;
    }
    if (arg === "--tour") {
      const value = argv[index + 1];
      if (value) {
        options.tours.push(value);
      }
      index += 1;
      continue;
    }
    if (arg === "--max-tournament-urls") {
      options.maxTournamentUrls = Number.parseInt(argv[index + 1] ?? "", 10);
      index += 1;
      continue;
    }
    if (arg === "--max-player-urls") {
      options.maxPlayerUrls = Number.parseInt(argv[index + 1] ?? "", 10);
      index += 1;
      continue;
    }
    if (arg === "--max-match-urls") {
      options.maxMatchUrls = Number.parseInt(argv[index + 1] ?? "", 10);
      index += 1;
      continue;
    }
    if (arg === "--browser-wait-ms") {
      options.browserWaitMs = Number.parseInt(argv[index + 1] ?? "", 10);
      index += 1;
      continue;
    }

    throw new Error(`Unknown argument: ${arg}`);
  }

  return options;
}

function helpText(): string {
  return [
    "SofaScore tennis TypeScript scraper",
    "",
    "Options:",
    "  --out <path>                 Optional output file path",
    "  --fixture-mode               Use local fixtures instead of live requests",
    "  --fixtures-dir <path>        Fixture directory to use with --fixture-mode",
    "  --browser-mode               Use Playwright to render tennis pages before parsing",
    "  --browser-headed             Launch browser mode with a visible window",
    "  --browser-wait-ms <n>        Extra wait after page load in browser mode",
    "  --landing-url <url>          Add a landing URL override",
    "  --sitemap-url <url>          Add a sitemap URL override",
    "  --tour <tour>                Add a tour filter, e.g. ATP or WTA",
    "  --max-tournament-urls <n>    Limit discovered tournament pages",
    "  --max-player-urls <n>        Limit discovered player pages",
    "  --max-match-urls <n>         Limit discovered match pages",
    "  --help                       Show this help text"
  ].join("\n");
}

const options = parseArgs(process.argv.slice(2));

if (options.help) {
  process.stdout.write(`${helpText()}\n`);
  process.exit(0);
}

const output = await scrapeSofascoreTennis({
  fixtureMode: options.fixtureMode,
  fixturesDir: options.fixturesDir ? resolve(options.fixturesDir) : DEFAULT_CONFIG.fixturesDir,
  browserMode: options.browserMode,
  browserHeadless: options.browserHeadless,
  browserWaitMs: options.browserWaitMs,
  landingUrls: options.landingUrls.length > 0 ? options.landingUrls : options.fixtureMode ? [] : DEFAULT_CONFIG.landingUrls,
  sitemapUrls: options.sitemapUrls.length > 0 ? options.sitemapUrls : options.fixtureMode ? [] : DEFAULT_CONFIG.sitemapUrls,
  tours: options.tours.length > 0 ? options.tours : DEFAULT_CONFIG.tours,
  maxTournamentUrls: options.maxTournamentUrls,
  maxPlayerUrls: options.maxPlayerUrls,
  maxMatchUrls: options.maxMatchUrls
});

const serialized = `${JSON.stringify(output, null, 2)}\n`;

if (!options.out) {
  process.stdout.write(serialized);
} else {
  const outPath = resolve(options.out);
  await mkdir(dirname(outPath), { recursive: true });
  await writeFile(outPath, serialized, "utf-8");
  process.stderr.write(`Wrote TypeScript SofaScore scrape output to ${outPath}\n`);
}
