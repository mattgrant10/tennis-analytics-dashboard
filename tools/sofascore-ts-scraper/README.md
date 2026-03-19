# SofaScore Tennis TypeScript Scraper

This package adds a TypeScript-based scraper for SofaScore tennis pages without replacing the existing Python ingestion pipeline. It emits the same raw-table shape the Python pipeline expects:

- `raw_players`
- `raw_tournaments`
- `raw_live_matches`
- `raw_game_states`
- `raw_point_events`
- `raw_historical_player_matches`
- `raw_head_to_head`

## Install

```bash
cd tools/sofascore-ts-scraper
npm install
```

This package is now wired into the Python ingestion layer as the `typescript_scrape` provider.

## Run Against Local Fixtures

This uses the repository's existing SofaScore HTML/XML fixtures and is the safest first verification path.

```bash
npm run scrape -- --fixture-mode --fixtures-dir ../../tests/fixtures
```

Write the fixture scrape payload to a file:

```bash
npm run scrape -- --fixture-mode --fixtures-dir ../../tests/fixtures --out ../../data/raw/examples/sofascore_ts_scrape.json
```

## Run Against Live SofaScore Tennis Targets

```bash
npm run scrape -- --out ../../data/raw/examples/sofascore_ts_scrape.json
```

Filter to a single tour and cap discovery:

```bash
npm run scrape -- --tour ATP --max-match-urls 4 --max-player-urls 4 --max-tournament-urls 4
```

## Optional Browser Mode

SofaScore is heavily JavaScript-driven. The scraper now supports an optional browser-assisted mode for HTML pages:

```bash
npm run scrape -- --browser-mode --tour ATP --max-match-urls 4
```

If you enable browser mode, install Playwright first:

```bash
npm install playwright
npx playwright install chromium
```

The browser path is optional. The fixture/static path still works without Playwright.

## Run Through The Python CLI

Use the TypeScript scraper as the repo ingestion provider:

```bash
python scripture.py --mode test --source-provider typescript_scrape run-dashboard
```

Fixture mode through the repo CLI:

```bash
python scripture.py --mode test --source-provider typescript_scrape --fixture-mode run-dashboard
```

Browser mode through the repo CLI:

```bash
python scripture.py --mode test --source-provider typescript_scrape --browser-mode run-dashboard
```

## Notes

- Discovery uses the tennis landing page plus configured sitemap URLs.
- The parser logic still mirrors the repository's lightweight Python SofaScore parser, so the browser mode improves page rendering but does not yet include a dedicated internal-API or websocket collector.
- The output is JSON and is consumed directly by the Python ingestion bridge.
