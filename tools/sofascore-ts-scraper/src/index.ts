import type {
  RawGameStateRow,
  RawHeadToHeadRow,
  RawHistoricalPlayerMatchRow,
  RawLiveMatchRow,
  RawPlayerRow,
  RawPointEventRow,
  RawTournamentRow,
  ScrapeOutput,
  ScrapeTables,
  ScraperConfig
} from "./contracts.js";
import { ScrapeClient } from "./client.js";
import { DEFAULT_CONFIG } from "./config.js";
import { discoverTargets } from "./discovery.js";
import { parseMatchPage, parsePlayerPage, parseTournamentPage } from "./parsers.js";
import { REQUIRED_COLUMNS } from "./python-contracts.js";

type DedupableRow = Record<string, unknown>;

function isAllowedTour(rowTour: string | null | undefined, requestedTours: string[]): boolean {
  if (!rowTour) {
    return true;
  }
  return requestedTours.map((tour) => tour.toUpperCase()).includes(rowTour.toUpperCase());
}

function dedupeRows<T extends DedupableRow>(rows: T[], subset: string[]): T[] {
  const seen = new Set<string>();
  const deduped: T[] = [];

  for (const row of rows) {
    const key = subset.map((column) => String(row[column] ?? "")).join("::");
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    deduped.push(row);
  }

  return deduped;
}

function alignColumns<T extends DedupableRow>(rows: T[], columns: string[]): T[] {
  return rows.map((row) => {
    const aligned = {} as T;
    for (const column of columns) {
      (aligned as DedupableRow)[column] = row[column] ?? null;
    }
    return aligned;
  });
}

export async function scrapeSofascoreTennis(
  partialConfig: Partial<ScraperConfig> = {}
): Promise<ScrapeOutput> {
  const config: ScraperConfig = { ...DEFAULT_CONFIG, ...partialConfig };
  const client = new ScrapeClient(config);
  try {
    const discovered = await discoverTargets(client, config);

    const tournamentRows: RawTournamentRow[] = [];
    const playerRows: RawPlayerRow[] = [];
    const matchRows: RawLiveMatchRow[] = [];
    const historicalRows: RawHistoricalPlayerMatchRow[] = [];
    const gameStateRows: RawGameStateRow[] = [];
    const pointEventRows: RawPointEventRow[] = [];
    const headToHeadRows: RawHeadToHeadRow[] = [];

    for (const target of discovered.tournament) {
      const html = await client.fetchText(target.url);
      const row = parseTournamentPage(html, target.url);
      if (row && isAllowedTour(row.tour, config.tours)) {
        tournamentRows.push(row);
      }
    }

    for (const target of discovered.player) {
      const html = await client.fetchText(target.url);
      const parsed = parsePlayerPage(html, target.url);
      if (isAllowedTour(parsed.playerRow.tour, config.tours)) {
        playerRows.push(parsed.playerRow);
        historicalRows.push(...parsed.historicalRows);
      }
    }

    for (const target of discovered.match) {
      const html = await client.fetchText(target.url);
      const parsed = parseMatchPage(html, target.url);
      if (isAllowedTour(parsed.liveMatchRow.tour, config.tours)) {
        matchRows.push(parsed.liveMatchRow);
        playerRows.push(...parsed.playerRows);
        gameStateRows.push(...parsed.gameStateRows);
        pointEventRows.push(...parsed.pointEventRows);
        headToHeadRows.push(...parsed.headToHeadRows);
      }
    }

    const tables: ScrapeTables = {
      raw_players: alignColumns(
        dedupeRows(playerRows, ["player_id"]),
        REQUIRED_COLUMNS.raw_players
      ),
      raw_tournaments: alignColumns(
        dedupeRows(tournamentRows, ["tournament_id"]),
        REQUIRED_COLUMNS.raw_tournaments
      ),
      raw_live_matches: alignColumns(
        dedupeRows(matchRows, ["match_id"]),
        REQUIRED_COLUMNS.raw_live_matches
      ),
      raw_game_states: alignColumns(
        dedupeRows(gameStateRows, ["match_id", "set_no", "game_no"]),
        REQUIRED_COLUMNS.raw_game_states
      ),
      raw_point_events: alignColumns(
        dedupeRows(pointEventRows, ["match_id", "point_id"]),
        REQUIRED_COLUMNS.raw_point_events
      ),
      raw_historical_player_matches: alignColumns(
        dedupeRows(historicalRows, ["player_id", "opponent_id", "match_date"]),
        REQUIRED_COLUMNS.raw_historical_player_matches
      ),
      raw_head_to_head: alignColumns(
        dedupeRows(headToHeadRows, ["player_left_id", "player_right_id", "surface_focus"]),
        REQUIRED_COLUMNS.raw_head_to_head
      )
    };

    return {
      generated_at: new Date().toISOString(),
      provider_name: "sofascore_tennis_typescript",
      metadata: {
        landing_urls: config.landingUrls,
        sitemap_urls: config.sitemapUrls,
        discovered_target_counts: {
          tournament: discovered.tournament.length,
          player: discovered.player.length,
          match: discovered.match.length
        },
        returned_table_row_counts: {
          raw_players: tables.raw_players.length,
          raw_tournaments: tables.raw_tournaments.length,
          raw_live_matches: tables.raw_live_matches.length,
          raw_game_states: tables.raw_game_states.length,
          raw_point_events: tables.raw_point_events.length,
          raw_historical_player_matches: tables.raw_historical_player_matches.length,
          raw_head_to_head: tables.raw_head_to_head.length
        },
        fixture_mode: config.fixtureMode,
        browser_mode: config.browserMode
      },
      tables
    };
  } finally {
    await client.close();
  }
}
