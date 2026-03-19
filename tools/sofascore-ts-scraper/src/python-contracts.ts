import type { ScrapeTables } from "./contracts.js";

export const REQUIRED_COLUMNS: { [K in keyof ScrapeTables]: string[] } = {
  raw_players: ["player_id", "player_name", "tour", "ranking", "handedness"],
  raw_tournaments: ["tournament_id", "tournament_name", "tour", "surface", "round", "is_live"],
  raw_live_matches: [
    "match_id",
    "tournament_id",
    "tour",
    "surface",
    "round",
    "player_a_id",
    "player_b_id",
    "sets_a",
    "sets_b",
    "games_a",
    "games_b",
    "set_score",
    "game_score",
    "status"
  ],
  raw_game_states: [
    "match_id",
    "set_no",
    "game_no",
    "server",
    "returner",
    "points_in_game",
    "server_points_won",
    "aces",
    "double_faults",
    "break_points_faced",
    "break_points_saved",
    "last_score_state"
  ],
  raw_point_events: [
    "match_id",
    "point_id",
    "server",
    "returner",
    "winner",
    "server_won_point",
    "first_serve_in",
    "is_ace",
    "is_double_fault",
    "break_point_server",
    "break_point_saved_by_server",
    "set_no",
    "game_no",
    "score_state"
  ],
  raw_historical_player_matches: [
    "match_date",
    "player_id",
    "opponent_id",
    "tour",
    "surface",
    "won",
    "aces",
    "double_faults",
    "first_serve_pct"
  ],
  raw_head_to_head: [
    "tour",
    "player_left_id",
    "player_right_id",
    "matches_played",
    "player_left_wins",
    "player_right_wins",
    "surface_focus"
  ]
};
