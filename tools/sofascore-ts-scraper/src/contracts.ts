export type RawPlayerRow = {
  player_id: string | null;
  player_name: string | null;
  tour: string | null;
  ranking: number | null;
  handedness: string | null;
};

export type RawTournamentRow = {
  tournament_id: string | null;
  tournament_name: string | null;
  tour: string | null;
  surface: string | null;
  round: string | null;
  is_live: boolean | null;
};

export type RawLiveMatchRow = {
  match_id: string | null;
  tournament_id: string | null;
  tour: string | null;
  surface: string | null;
  round: string | null;
  player_a_id: string | null;
  player_b_id: string | null;
  sets_a: number | null;
  sets_b: number | null;
  games_a: number | null;
  games_b: number | null;
  set_score: string | null;
  game_score: string | null;
  status: string | null;
};

export type RawGameStateRow = {
  match_id: string | null;
  set_no: number | null;
  game_no: number | null;
  server: string | null;
  returner: string | null;
  points_in_game: number | null;
  server_points_won: number | null;
  aces: number | null;
  double_faults: number | null;
  break_points_faced: number | null;
  break_points_saved: number | null;
  last_score_state: string | null;
};

export type RawPointEventRow = {
  match_id: string | null;
  point_id: number | null;
  server: string | null;
  returner: string | null;
  winner: string | null;
  server_won_point: 0 | 1 | null;
  first_serve_in: 0 | 1 | null;
  is_ace: 0 | 1 | null;
  is_double_fault: 0 | 1 | null;
  break_point_server: 0 | 1 | null;
  break_point_saved_by_server: 0 | 1 | null;
  set_no: number | null;
  game_no: number | null;
  score_state: string | null;
};

export type RawHistoricalPlayerMatchRow = {
  match_date: string | null;
  player_id: string | null;
  opponent_id: string | null;
  tour: string | null;
  surface: string | null;
  won: 0 | 1 | null;
  aces: number | null;
  double_faults: number | null;
  first_serve_pct: number | null;
};

export type RawHeadToHeadRow = {
  tour: string | null;
  player_left_id: string | null;
  player_right_id: string | null;
  matches_played: number | null;
  player_left_wins: number | null;
  player_right_wins: number | null;
  surface_focus: string | null;
};

export type ScrapeTables = {
  raw_players: RawPlayerRow[];
  raw_tournaments: RawTournamentRow[];
  raw_live_matches: RawLiveMatchRow[];
  raw_game_states: RawGameStateRow[];
  raw_point_events: RawPointEventRow[];
  raw_historical_player_matches: RawHistoricalPlayerMatchRow[];
  raw_head_to_head: RawHeadToHeadRow[];
};

export type ScrapeTargetType = "tournament" | "player" | "match";

export type ScrapeTarget = {
  url: string;
  target_type: ScrapeTargetType;
  source: string;
};

export type ScrapeOutput = {
  generated_at: string;
  provider_name: "sofascore_tennis_typescript";
  metadata: {
    landing_urls: string[];
    sitemap_urls: string[];
    discovered_target_counts: Record<ScrapeTargetType, number>;
    returned_table_row_counts: Record<keyof ScrapeTables, number>;
    fixture_mode: boolean;
    browser_mode: boolean;
  };
  tables: ScrapeTables;
};

export type ScraperConfig = {
  landingUrls: string[];
  sitemapUrls: string[];
  robotsUrl: string | null;
  preferSitemaps: boolean;
  maxSitemapChildren: number;
  maxTournamentUrls: number;
  maxPlayerUrls: number;
  maxMatchUrls: number;
  tours: string[];
  userAgent: string;
  timeoutMs: number;
  fixtureMode: boolean;
  fixturesDir: string | null;
  browserMode: boolean;
  browserHeadless: boolean;
  browserWaitMs: number;
};
