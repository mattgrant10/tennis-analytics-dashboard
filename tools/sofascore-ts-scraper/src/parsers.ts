import * as cheerio from "cheerio";

import type {
  RawGameStateRow,
  RawHeadToHeadRow,
  RawHistoricalPlayerMatchRow,
  RawLiveMatchRow,
  RawPlayerRow,
  RawPointEventRow,
  RawTournamentRow
} from "./contracts.js";

const SURFACE_PATTERNS: Array<[RegExp, string]> = [
  [/\boutdoor hard\b/i, "hard"],
  [/\bindoor hard\b/i, "hard"],
  [/\bhard\b/i, "hard"],
  [/\bclay\b/i, "clay"],
  [/\bgrass\b/i, "grass"]
];

function slugify(value: unknown): string {
  return String(value ?? "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "") || "unknown";
}

function sofaId(prefix: string, rawValue: unknown): string {
  return `sofascore_${prefix}_${rawValue}`;
}

function clean(value: unknown): string | null {
  const text = String(value ?? "").replace(/\s+/g, " ").trim();
  return text.length > 0 ? text : null;
}

function cleanPlayerName(value: unknown): string | null {
  const text = clean(value);
  if (!text) {
    return null;
  }

  return clean(
    text
      .replace(/(?:ATP|WTA)\s*\d+(?:st|nd|rd|th)?/gi, "")
      .replace(/^(?:WC|Q|LL)+(?=[A-Z]\.?)/, "")
      .replace(/\s+/g, " ")
  );
}

function textLines(html: string): string[] {
  const $ = cheerio.load(html);
  return $.root()
    .text()
    .split(/\n+/)
    .map((line) => clean(line))
    .filter((line): line is string => Boolean(line));
}

function extractH1(html: string): string | null {
  const $ = cheerio.load(html);
  const text = $("h1, h2").first().text();
  return clean(text);
}

function extractTitle(html: string): string | null {
  const $ = cheerio.load(html);
  return clean($("title").first().text());
}

function extractSurface(text: string | null): string | null {
  if (!text) {
    return null;
  }
  for (const [pattern, surface] of SURFACE_PATTERNS) {
    if (pattern.test(text)) {
      return surface;
    }
  }
  return null;
}

function extractTour(text: string | null, url: string | null): string | null {
  const path = `${url ?? ""}`.toLowerCase();
  if (path.includes("/atp/")) {
    return "ATP";
  }
  if (path.includes("/wta/")) {
    return "WTA";
  }
  const haystack = `${text ?? ""} ${url ?? ""}`;
  if (/\bATP\b/i.test(haystack)) {
    return "ATP";
  }
  if (/\bWTA\b/i.test(haystack)) {
    return "WTA";
  }
  return null;
}

function pathParts(url: string): string[] {
  return new URL(url).pathname.split("/").filter(Boolean);
}

function titleCaseSlug(slug: string): string {
  return slug
    .replace(/-/g, " ")
    .split(/\s+/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

function extractFirstTournamentLink(html: string): { href: string | null; text: string | null } {
  const $ = cheerio.load(html);
  const anchor = $("a[href*='/tennis/tournament/']").first();
  return {
    href: anchor.attr("href") ?? null,
    text: clean(anchor.text())
  };
}

function extractPlayerLinks(html: string): Array<{ href: string; text: string | null }> {
  const $ = cheerio.load(html);
  const rows: Array<{ href: string; text: string | null }> = [];
  const seen = new Set<string>();

  $("a[href*='/tennis/player/']").each((_, element) => {
    const href = $(element).attr("href");
    if (!href || seen.has(href)) {
      return;
    }
    seen.add(href);
    rows.push({ href, text: clean($(element).text()) });
  });

  return rows;
}

function parseDate(lines: string[]): string | null {
  for (const line of lines) {
    const match = line.match(/\b(\d{2}\/\d{2}\/\d{4})\b/);
    if (match) {
      return match[1] ?? null;
    }
  }
  return null;
}

function parseTime(lines: string[]): string | null {
  for (const line of lines) {
    const match = line.match(/\b(\d{2}:\d{2})\b/);
    if (match) {
      return match[1] ?? null;
    }
  }
  return null;
}

function extractRank(text: string | null): number | null {
  if (!text) {
    return null;
  }

  const patterns = [
    /Current Ranking[^0-9]*(\d+)/i,
    /#\s?(\d+)/,
    /\bWTA\s+(\d+)\b/i,
    /\bATP\s+(\d+)\b/i
  ];

  for (const pattern of patterns) {
    const match = text.match(pattern);
    if (match?.[1]) {
      const value = Number.parseInt(match[1], 10);
      if (!Number.isNaN(value)) {
        return value;
      }
    }
  }
  return null;
}

function parseRound(text: string | null): string {
  if (!text) {
    return "MATCH";
  }
  const match = text.match(/\b(Final|Semifinals?|Quarterfinals?|Round of \d+|R\d+)\b/i);
  return match?.[1]?.toUpperCase() ?? "MATCH";
}

function extractScoreSnapshot(html: string, lines: string[]): {
  setScore: string | null;
  gameScore: string | null;
  setsA: number | null;
  setsB: number | null;
  gamesA: number | null;
  gamesB: number | null;
} {
  const $ = cheerio.load(html);
  const scoreContainer = $("[data-set-score]").first();

  let setScore = clean(scoreContainer.attr("data-set-score"));
  let gameScore = clean(scoreContainer.attr("data-game-score"));
  let setsA = scoreContainer.attr("data-sets-a") ? Number.parseInt(scoreContainer.attr("data-sets-a") ?? "", 10) : null;
  let setsB = scoreContainer.attr("data-sets-b") ? Number.parseInt(scoreContainer.attr("data-sets-b") ?? "", 10) : null;
  let gamesA: number | null = null;
  let gamesB: number | null = null;

  if (!setScore) {
    const numericTokens = lines
      .slice(0, 30)
      .filter((line) => /^\d+$/.test(line))
      .map((line) => Number.parseInt(line, 10));

    if (numericTokens.length >= 4) {
      const usable = numericTokens.length >= 6 ? numericTokens.slice(0, -2) : numericTokens;
      const pairs: Array<[number, number]> = [];
      for (let index = 0; index < usable.length; index += 2) {
        if (usable[index + 1] === undefined) {
          break;
        }
        pairs.push([usable[index] as number, usable[index + 1] as number]);
      }
      if (pairs.length > 0) {
        setScore = pairs.map(([left, right]) => `${left}-${right}`).join(", ");
        [gamesA, gamesB] = pairs[pairs.length - 1] as [number, number];
      }
      if (numericTokens.length >= 6) {
        gameScore = `${numericTokens[numericTokens.length - 2]}-${numericTokens[numericTokens.length - 1]}`;
      }
    }
  }

  if (setScore && (setsA === null || setsB === null || gamesA === null || gamesB === null)) {
    const parsedPairs = setScore
      .split(",")
      .map((piece) => piece.trim())
      .filter((piece) => piece.includes("-"))
      .map((piece) => {
        const [left, right] = piece.split("-", 2);
        return [Number.parseInt(left ?? "", 10), Number.parseInt(right ?? "", 10)] as const;
      })
      .filter(([left, right]) => !Number.isNaN(left) && !Number.isNaN(right));

    if (parsedPairs.length > 0) {
      if (gamesA === null || gamesB === null) {
        [gamesA, gamesB] = parsedPairs[parsedPairs.length - 1] as [number, number];
      }
      if (setsA === null || setsB === null) {
        setsA = parsedPairs.filter(([left, right]) => left > right).length;
        setsB = parsedPairs.filter(([left, right]) => right > left).length;
      }
    }
  }

  if (gameScore && (gamesA === null || gamesB === null)) {
    const match = gameScore.match(/^\s*(\d+)\s*-\s*(\d+)\s*$/);
    if (match?.[1] && match?.[2]) {
      gamesA = Number.parseInt(match[1], 10);
      gamesB = Number.parseInt(match[2], 10);
    }
  }

  return { setScore, gameScore, setsA, setsB, gamesA, gamesB };
}

export function parseTournamentPage(html: string, url: string): RawTournamentRow | null {
  const lines = textLines(html);
  const h1 = extractH1(html) ?? extractTitle(html) ?? "";
  const fullText = lines.join(" ");
  const parts = pathParts(url);

  const rawTournamentId = parts[parts.length - 1] ?? slugify(url);
  const tournamentSlug = parts.length >= 2 ? parts[parts.length - 2] : slugify(h1);

  let tournamentName = h1
    .replace(/^(ATP|WTA)(\s+\d+)?\s+/i, "")
    .replace(/\s+live scores?,?\s+results and matches.*$/i, "")
    .replace(/\s+live score,?\s+fixtures and results.*$/i, "");
  tournamentName = clean(tournamentName) ?? titleCaseSlug(tournamentSlug);

  return {
    tournament_id: sofaId("tournament", rawTournamentId),
    tournament_name: tournamentName,
    tour: extractTour(fullText, url),
    surface: extractSurface(fullText),
    round: "TOURNAMENT",
    is_live: fullText.includes("Featured event") || fullText.includes("Matches")
  };
}

export function parsePlayerPage(html: string, url: string): {
  playerRow: RawPlayerRow;
  historicalRows: RawHistoricalPlayerMatchRow[];
} {
  const lines = textLines(html);
  const fullText = lines.join(" ");
  const h1 = extractH1(html) ?? extractTitle(html) ?? "";
  const parts = pathParts(url);

  const rawPlayerId = parts[parts.length - 1] ?? slugify(url);
  const playerSlug = parts.length >= 2 ? parts[parts.length - 2] : slugify(h1);

  let playerName = h1.replace(/\s+live score.*$/i, "");
  playerName = cleanPlayerName(playerName) ?? titleCaseSlug(playerSlug);

  const playerRow: RawPlayerRow = {
    player_id: sofaId("player", rawPlayerId),
    player_name: playerName,
    tour: extractTour(fullText, url),
    ranking: extractRank(fullText),
    handedness: null
  };

  const historicalRows: RawHistoricalPlayerMatchRow[] = [];
  const previousMatch = fullText.match(
    /previous match was against (?<opponent>.+?) in (?<tournament>.+?), the match ended with a result (?<left>\d+)\s*-\s*(?<right>\d+) \((?<winner>.+?) won the game\)/i
  );

  const opponent = clean(previousMatch?.groups?.opponent);
  const winner = clean(previousMatch?.groups?.winner);
  if (opponent) {
    historicalRows.push({
      match_date: null,
      player_id: playerRow.player_id,
      opponent_id: sofaId("player", slugify(opponent)),
      tour: playerRow.tour,
      surface: null,
      won: Number((winner ?? "").toLowerCase() === (playerName ?? "").toLowerCase()) as 0 | 1,
      aces: null,
      double_faults: null,
      first_serve_pct: null
    });
  }

  return {
    playerRow,
    historicalRows
  };
}

export function parseMatchPage(html: string, url: string): {
  liveMatchRow: RawLiveMatchRow;
  playerRows: RawPlayerRow[];
  gameStateRows: RawGameStateRow[];
  pointEventRows: RawPointEventRow[];
  headToHeadRows: RawHeadToHeadRow[];
  matchDate: string | null;
  matchTime: string | null;
} {
  const lines = textLines(html);
  const fullText = lines.join(" ");
  const h1 = extractH1(html) ?? extractTitle(html) ?? "";
  const parts = pathParts(url);

  const rawMatchId = parts[parts.length - 1] ?? slugify(url);
  const titleMatch = h1.match(/(?<playerA>.+?)\s+vs\s+(?<playerB>.+?)\s+live/i);
  let playerAName = cleanPlayerName(titleMatch?.groups?.playerA) ?? "Player A";
  let playerBName = cleanPlayerName(titleMatch?.groups?.playerB) ?? "Player B";

  const playerLinks = extractPlayerLinks(html);
  let playerAId = sofaId("player", slugify(playerAName));
  let playerBId = sofaId("player", slugify(playerBName));

  if (playerLinks.length >= 2) {
    const playerAHrefParts = pathParts(new URL(playerLinks[0]!.href, url).toString());
    const playerBHrefParts = pathParts(new URL(playerLinks[1]!.href, url).toString());
    const linkedPlayerAName = cleanPlayerName(playerLinks[0]?.text);
    const linkedPlayerBName = cleanPlayerName(playerLinks[1]?.text);
    if (playerAHrefParts.length > 0) {
      playerAId = sofaId("player", playerAHrefParts[playerAHrefParts.length - 1]);
    }
    if (playerBHrefParts.length > 0) {
      playerBId = sofaId("player", playerBHrefParts[playerBHrefParts.length - 1]);
    }
    if (linkedPlayerAName) {
      playerAName = linkedPlayerAName;
    }
    if (linkedPlayerBName) {
      playerBName = linkedPlayerBName;
    }
  }

  const tournamentLink = extractFirstTournamentLink(html);
  let tournamentId = sofaId("tournament", slugify(tournamentLink.text ?? "unknown"));
  if (tournamentLink.href) {
    const hrefParts = pathParts(new URL(tournamentLink.href, url).toString());
    if (hrefParts.length > 0) {
      tournamentId = sofaId("tournament", hrefParts[hrefParts.length - 1]);
    }
  }

  const { setScore, gameScore, setsA, setsB, gamesA, gamesB } = extractScoreSnapshot(html, lines);
  const matchDate = parseDate(lines);
  const matchTime = parseTime(lines);

  let status = "LIVE";
  if (fullText.toLowerCase().includes("previous match was against")) {
    status = "FINISHED";
  } else if (matchDate && matchTime && fullText.toLowerCase().includes("starts on")) {
    status = "SCHEDULED";
  }

  const liveMatchRow: RawLiveMatchRow = {
    match_id: sofaId("match", rawMatchId),
    tournament_id: tournamentId,
    tour: extractTour(fullText, tournamentLink.href ? new URL(tournamentLink.href, url).toString() : url),
    surface: extractSurface(fullText),
    round: parseRound(fullText),
    player_a_id: playerAId,
    player_b_id: playerBId,
    sets_a: setsA,
    sets_b: setsB,
    games_a: gamesA,
    games_b: gamesB,
    set_score: setScore,
    game_score: gameScore,
    status
  };

  const currentSetNo = setScore
    ? Math.max(
        setScore
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean).length,
        1
      )
    : 1;

  const gameStateRows: RawGameStateRow[] = [];
  if (setScore || gameScore) {
    gameStateRows.push({
      match_id: liveMatchRow.match_id,
      set_no: currentSetNo,
      game_no: 0,
      server: null,
      returner: null,
      points_in_game: 0,
      server_points_won: 0,
      aces: 0,
      double_faults: 0,
      break_points_faced: 0,
      break_points_saved: 0,
      last_score_state: gameScore ?? status
    });
  }

  return {
    liveMatchRow,
    playerRows: [
      {
        player_id: playerAId,
        player_name: playerAName,
        tour: liveMatchRow.tour,
        ranking: null,
        handedness: null
      },
      {
        player_id: playerBId,
        player_name: playerBName,
        tour: liveMatchRow.tour,
        ranking: null,
        handedness: null
      }
    ],
    gameStateRows,
    pointEventRows: [],
    headToHeadRows: [],
    matchDate,
    matchTime
  };
}
