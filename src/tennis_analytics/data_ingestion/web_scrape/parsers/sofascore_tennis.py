from __future__ import annotations

import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup


_SURFACE_PATTERNS = [
    (re.compile(r"\boutdoor hard\b", re.I), "hard"),
    (re.compile(r"\bindoor hard\b", re.I), "hard"),
    (re.compile(r"\bhard\b", re.I), "hard"),
    (re.compile(r"\bclay\b", re.I), "clay"),
    (re.compile(r"\bgrass\b", re.I), "grass"),
]


def _slugify(value: object) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_") or "unknown"


def _sofa_id(prefix: str, raw_value: object) -> str:
    return f"sofascore_{prefix}_{raw_value}"


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def _extract_text_lines(html: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    text = soup.get_text("\n", strip=True)
    return [_clean(line) for line in text.splitlines() if _clean(line)]


def _extract_h1(html: str) -> str | None:
    soup = BeautifulSoup(html, "lxml")
    h1 = soup.find(["h1", "h2"])
    return _clean(h1.get_text(" ", strip=True)) if h1 else None


def _extract_title(html: str) -> str | None:
    soup = BeautifulSoup(html, "lxml")
    if soup.title:
        return _clean(soup.title.get_text(" ", strip=True))
    return None


def _extract_surface(text: str | None) -> str | None:
    if not text:
        return None
    for pattern, surface in _SURFACE_PATTERNS:
        if pattern.search(text):
            return surface
    return None


def _extract_tour(text: str | None, url: str | None = None) -> str | None:
    haystack = f"{text or ''} {url or ''}"
    if re.search(r"\bWTA\b", haystack, re.I):
        return "WTA"
    if re.search(r"\bATP\b", haystack, re.I):
        return "ATP"
    return None


def _path_parts(url: str) -> list[str]:
    return [part for part in urlparse(url).path.split("/") if part]


def _titlecase_slug(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.replace("-", " ").split())


def _extract_first_tournament_link(html: str) -> tuple[str | None, str | None]:
    soup = BeautifulSoup(html, "lxml")
    anchor = soup.select_one("a[href*='/tennis/tournament/']")
    if not anchor:
        return None, None
    href = anchor.get("href")
    text = _clean(anchor.get_text(" ", strip=True))
    return href, text


def _extract_player_links(html: str) -> list[tuple[str, str | None]]:
    soup = BeautifulSoup(html, "lxml")
    rows: list[tuple[str, str | None]] = []
    seen: set[str] = set()

    for anchor in soup.select("a[href*='/tennis/player/']"):
        href = anchor.get("href")
        if not href or href in seen:
            continue
        seen.add(href)
        rows.append((href, _clean(anchor.get_text(" ", strip=True))))
    return rows


def _parse_date(lines: list[str]) -> str | None:
    for line in lines:
        match = re.search(r"\b(\d{2}/\d{2}/\d{4})\b", line)
        if match:
            return match.group(1)
    return None


def _parse_time(lines: list[str]) -> str | None:
    for line in lines:
        match = re.search(r"\b(\d{2}:\d{2})\b", line)
        if match:
            return match.group(1)
    return None


def _extract_rank(text: str | None) -> int | None:
    if not text:
        return None

    rank_patterns = [
        re.compile(r"Current Ranking[^0-9]*(\d+)", re.I),
        re.compile(r"#\s?(\d+)"),
        re.compile(r"\bWTA\s+(\d+)\b", re.I),
        re.compile(r"\bATP\s+(\d+)\b", re.I),
    ]
    for pattern in rank_patterns:
        match = pattern.search(text)
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                continue
    return None


def _parse_round(text: str | None) -> str:
    if not text:
        return "MATCH"
    match = re.search(
        r"\b(Final|Semifinals?|Quarterfinals?|Round of \d+|R\d+)\b",
        text,
        re.I,
    )
    if match:
        return match.group(1).upper()
    return "MATCH"


def _extract_score_snapshot(
    html: str,
    lines: list[str],
) -> tuple[str | None, str | None, int | None, int | None, int | None, int | None]:
    soup = BeautifulSoup(html, "lxml")
    score_container = soup.find(attrs={"data-set-score": True})
    set_score = None
    game_score = None
    sets_a = None
    sets_b = None
    games_a = None
    games_b = None

    if score_container is not None:
        set_score = _clean(score_container.get("data-set-score"))
        game_score = _clean(score_container.get("data-game-score"))
        try:
            sets_a = (
                int(score_container.get("data-sets-a"))
                if score_container.get("data-sets-a") is not None
                else None
            )
        except ValueError:
            sets_a = None
        try:
            sets_b = (
                int(score_container.get("data-sets-b"))
                if score_container.get("data-sets-b") is not None
                else None
            )
        except ValueError:
            sets_b = None

    if set_score is None:
        top_lines = lines[:30]
        numeric_tokens: list[int] = []
        for line in top_lines:
            if line.isdigit():
                numeric_tokens.append(int(line))
        if len(numeric_tokens) >= 4:
            set_pairs = []
            usable = numeric_tokens[:-2] if len(numeric_tokens) >= 6 else numeric_tokens
            for idx in range(0, len(usable), 2):
                if idx + 1 >= len(usable):
                    break
                set_pairs.append((usable[idx], usable[idx + 1]))
            if set_pairs:
                set_score = ", ".join(f"{a}-{b}" for a, b in set_pairs)
                games_a, games_b = set_pairs[-1]
            if len(numeric_tokens) >= 6:
                game_score = f"{numeric_tokens[-2]}-{numeric_tokens[-1]}"

    if set_score and (sets_a is None or sets_b is None):
        parsed = []
        for piece in set_score.split(","):
            piece = piece.strip()
            if "-" not in piece:
                continue
            left, right = piece.split("-", 1)
            try:
                parsed.append((int(left.strip()), int(right.strip())))
            except ValueError:
                continue
        if parsed:
            if games_a is None or games_b is None:
                games_a, games_b = parsed[-1]
            if sets_a is None or sets_b is None:
                sets_a = sum(1 for left, right in parsed if left > right)
                sets_b = sum(1 for left, right in parsed if right > left)

    if game_score and (games_a is None or games_b is None):
        match = re.match(r"^\s*(\d+)\s*-\s*(\d+)\s*$", game_score)
        if match:
            games_a = int(match.group(1))
            games_b = int(match.group(2))

    return set_score, game_score, sets_a, sets_b, games_a, games_b


def parse_tournament_page(html: str, url: str) -> dict[str, object] | None:
    lines = _extract_text_lines(html)
    h1 = _extract_h1(html) or _extract_title(html) or ""
    full_text = " ".join(lines)
    parts = _path_parts(url)

    raw_tournament_id = parts[-1] if parts else _slugify(url)
    tournament_slug = parts[-2] if len(parts) >= 2 else _slugify(h1)

    tournament_name = re.sub(
        r"^(ATP|WTA)(\s+\d+)?\s+",
        "",
        h1,
        flags=re.I,
    )
    tournament_name = re.sub(
        r"\s+live scores?,?\s+results and matches.*$",
        "",
        tournament_name,
        flags=re.I,
    )
    tournament_name = re.sub(
        r"\s+live score,?\s+fixtures and results.*$",
        "",
        tournament_name,
        flags=re.I,
    )
    tournament_name = _clean(tournament_name) or _titlecase_slug(tournament_slug)

    return {
        "tournament_id": _sofa_id("tournament", raw_tournament_id),
        "tournament_name": tournament_name,
        "tour": _extract_tour(full_text, url),
        "surface": _extract_surface(full_text),
        "round": "TOURNAMENT",
        "is_live": "Featured event" in full_text or "Matches" in full_text,
    }


def parse_player_page(html: str, url: str) -> dict[str, object]:
    lines = _extract_text_lines(html)
    full_text = " ".join(lines)
    h1 = _extract_h1(html) or _extract_title(html) or ""
    parts = _path_parts(url)

    raw_player_id = parts[-1] if parts else _slugify(url)
    player_slug = parts[-2] if len(parts) >= 2 else _slugify(h1)

    player_name = re.sub(
        r"\s+live score.*$",
        "",
        h1,
        flags=re.I,
    )
    player_name = _clean(player_name) or _titlecase_slug(player_slug)

    ranking = _extract_rank(full_text)
    tour = _extract_tour(full_text, url)

    player_row = {
        "player_id": _sofa_id("player", raw_player_id),
        "player_name": player_name,
        "tour": tour,
        "ranking": ranking,
        "handedness": None,
    }

    historical_rows: list[dict[str, object]] = []
    last_match_pattern = re.search(
        r"previous match was against (?P<opponent>.+?) in (?P<tournament>.+?), the match ended with a result (?P<left>\d+)\s*-\s*(?P<right>\d+) \((?P<winner>.+?) won the game\)",
        full_text,
        re.I,
    )
    if last_match_pattern:
        opponent_name = _clean(last_match_pattern.group("opponent"))
        winner_name = _clean(last_match_pattern.group("winner"))
        historical_rows.append(
            {
                "match_date": None,
                "player_id": player_row["player_id"],
                "opponent_id": _sofa_id("player", _slugify(opponent_name)),
                "tour": tour,
                "surface": None,
                "won": int((_clean(winner_name) or "").lower() == (player_name or "").lower()),
                "aces": None,
                "double_faults": None,
                "first_serve_pct": None,
            }
        )

    return {
        "player_row": player_row,
        "historical_rows": historical_rows,
    }


def parse_match_page(html: str, url: str) -> dict[str, object]:
    lines = _extract_text_lines(html)
    full_text = " ".join(lines)
    h1 = _extract_h1(html) or _extract_title(html) or ""
    parts = _path_parts(url)

    raw_match_id = parts[-1] if parts else _slugify(url)

    title_match = re.search(
        r"(?P<player_a>.+?)\s+vs\s+(?P<player_b>.+?)\s+live",
        h1,
        re.I,
    )
    if title_match:
        player_a_name = _clean(title_match.group("player_a"))
        player_b_name = _clean(title_match.group("player_b"))
    else:
        player_a_name = "Player A"
        player_b_name = "Player B"

    player_links = _extract_player_links(html)
    player_a_id = _sofa_id("player", _slugify(player_a_name))
    player_b_id = _sofa_id("player", _slugify(player_b_name))
    if len(player_links) >= 2:
        player_a_href_parts = _path_parts(player_links[0][0])
        player_b_href_parts = _path_parts(player_links[1][0])
        if player_a_href_parts:
            player_a_id = _sofa_id("player", player_a_href_parts[-1])
        if player_b_href_parts:
            player_b_id = _sofa_id("player", player_b_href_parts[-1])

    tournament_href, tournament_text = _extract_first_tournament_link(html)
    tournament_id = _sofa_id("tournament", _slugify(tournament_text or "unknown"))
    if tournament_href:
        tournament_href_parts = _path_parts(tournament_href)
        if tournament_href_parts:
            tournament_id = _sofa_id("tournament", tournament_href_parts[-1])

    round_text = _parse_round(full_text)
    surface = _extract_surface(full_text)
    tour = _extract_tour(full_text, tournament_href or url)
    match_date = _parse_date(lines)
    match_time = _parse_time(lines)

    set_score, game_score, sets_a, sets_b, games_a, games_b = _extract_score_snapshot(
        html,
        lines,
    )

    status = "LIVE"
    if "previous match was against" in full_text.lower():
        status = "FINISHED"
    elif match_date and match_time and "starts on" in full_text.lower():
        status = "SCHEDULED"

    live_match_row = {
        "match_id": _sofa_id("match", raw_match_id),
        "tournament_id": tournament_id,
        "tour": tour,
        "surface": surface,
        "round": round_text,
        "player_a_id": player_a_id,
        "player_b_id": player_b_id,
        "sets_a": sets_a,
        "sets_b": sets_b,
        "games_a": games_a,
        "games_b": games_b,
        "set_score": set_score,
        "game_score": game_score,
        "status": status,
    }

    current_set_no = 1
    if set_score:
        current_set_no = max(len([item for item in set_score.split(",") if item.strip()]), 1)

    game_state_rows: list[dict[str, object]] = []
    if set_score or game_score:
        game_state_rows.append(
            {
                "match_id": live_match_row["match_id"],
                "set_no": current_set_no,
                "game_no": 0,
                "server": None,
                "returner": None,
                "points_in_game": 0,
                "server_points_won": 0,
                "aces": 0,
                "double_faults": 0,
                "break_points_faced": 0,
                "break_points_saved": 0,
                "last_score_state": game_score or status,
            }
        )

    point_event_rows: list[dict[str, object]] = []
    head_to_head_rows: list[dict[str, object]] = []

    return {
        "live_match_row": live_match_row,
        "game_state_rows": game_state_rows,
        "point_event_rows": point_event_rows,
        "head_to_head_rows": head_to_head_rows,
        "match_date": match_date,
        "match_time": match_time,
    }