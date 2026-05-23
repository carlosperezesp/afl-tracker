#!/usr/bin/env python3
"""
Fetch current AFL 2026 public data and write data/afl-2026-live.json.

Sources:
- AFL Tables player totals: https://afltables.com/afl/stats/2026a.html
- AFL Tables season ladder/results: https://afltables.com/afl/seas/2026.html

Run weekly after AFL Tables updates:
  python3 scripts/update_afl_2026_data.py
"""

from __future__ import annotations

import html
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "afl-2026-live.json"
PLAYER_URL = "https://afltables.com/afl/stats/2026a.html"
SEASON_URL = "https://afltables.com/afl/seas/2026.html"
USER_AGENT = "stitch-afl-player-ratings-local-updater/1.0"

TEAM_NAMES = {
    "AD": "Adelaide",
    "BL": "Brisbane Lions",
    "CA": "Carlton",
    "CW": "Collingwood",
    "ES": "Essendon",
    "FR": "Fremantle",
    "GC": "Gold Coast",
    "GE": "Geelong",
    "GW": "Greater Western Sydney",
    "HW": "Hawthorn",
    "ME": "Melbourne",
    "NM": "North Melbourne",
    "PA": "Port Adelaide",
    "RI": "Richmond",
    "SK": "St Kilda",
    "SY": "Sydney",
    "WB": "Western Bulldogs",
    "WC": "West Coast",
}


class TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.current_cell: list[str] = []
        self.current_row: list[str] = []
        self.rows: list[list[str]] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "tr":
            self.in_row = True
            self.current_row = []
        elif tag in {"td", "th"} and self.in_row:
            self.in_cell = True
            self.current_cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self.in_cell:
            value = " ".join("".join(self.current_cell).split())
            self.current_row.append(value)
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.current_row:
                self.rows.append(self.current_row)
            self.in_row = False

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.current_cell.append(data)


def fetch(url: str) -> str:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def to_int(value: str) -> int:
    value = html.unescape(value).replace("\xa0", "").strip()
    if not value:
        return 0
    return int(float(value))


def display_name(name: str) -> str:
    if "," not in name:
        return name
    last, first = [part.strip() for part in name.split(",", 1)]
    return f"{first} {last}"


def parse_players(page: str) -> list[dict]:
    parser = TableParser()
    parser.feed(page)
    players: list[dict] = []
    seen: set[str] = set()

    for row in parser.rows:
        if len(row) < 25 or "," not in row[0] or row[1] not in TEAM_NAMES:
            continue
        # The page contains totals first and averages second. Keep the totals row.
        key = f"{row[0]}|{row[1]}"
        if key in seen:
            continue
        seen.add(key)
        games = to_int(row[2])
        disposals = to_int(row[6])
        goals = to_int(row[7])
        clearances = to_int(row[13])
        marks = to_int(row[4])
        tackles = to_int(row[10])
        inside_50s = to_int(row[12])
        players.append(
            {
                "name": display_name(row[0]),
                "team_code": row[1],
                "team": TEAM_NAMES[row[1]],
                "games": games,
                "kicks": to_int(row[3]),
                "marks": marks,
                "handballs": to_int(row[5]),
                "disposals": disposals,
                "goals": goals,
                "tackles": tackles,
                "inside_50s": inside_50s,
                "clearances": clearances,
                "contested_possessions": to_int(row[18]),
                "goal_assists": to_int(row[24]),
                "disposals_avg": round(disposals / games, 1) if games else 0,
                "goals_avg": round(goals / games, 1) if games else 0,
                "clearances_avg": round(clearances / games, 1) if games else 0,
                "stat_index": round(
                    disposals * 0.10
                    + goals * 2.8
                    + clearances * 0.55
                    + tackles * 0.35
                    + marks * 0.20
                    + inside_50s * 0.20,
                    1,
                ),
            }
        )
    return players


def parse_ladder(page: str) -> list[dict]:
    parser = TableParser()
    parser.feed(page)
    ladder_rows: list[list[str]] = []
    current_group: list[list[str]] = []

    for row in parser.rows:
        is_ladder_row = (
            len(row) == 4
            and row[0] in TEAM_NAMES
            and row[1].strip().isdigit()
            and row[2].strip().isdigit()
        )
        if is_ladder_row:
            current_group.append(row)
            if len(current_group) == 18:
                ladder_rows = current_group[:]
                current_group = []
        elif current_group:
            current_group = []

    ladder: list[dict] = []
    for rank, row in enumerate(ladder_rows, start=1):
        played = int(row[1])
        points = int(row[2])
        draws = 1 if points % 4 == 2 else 0
        wins = (points - draws * 2) // 4
        losses = max(played - wins - draws, 0)
        ladder.append(
            {
                "rank": rank,
                "team_code": row[0],
                "team": TEAM_NAMES[row[0]],
                "played": played,
                "wins": wins,
                "draws": draws,
                "losses": losses,
                "for": None,
                "against": None,
                "percentage": float(row[3]),
                "points": points,
            }
        )
    return ladder


def parse_latest_completed_round(page: str) -> int:
    parser = TableParser()
    parser.feed(page)
    current_round = 0
    current_count = 0
    completed_round = 0
    for row in parser.rows:
        if row and re.match(r"Rd\s+\d+\s+Ladder", row[0]):
            current_round = int(re.search(r"\d+", row[0]).group(0))
            current_count = 0
            continue
        is_ladder_row = len(row) == 4 and row[0] in TEAM_NAMES
        if is_ladder_row and current_round:
            current_count += 1
            if current_count == 18:
                completed_round = current_round
        elif current_round and current_count:
            current_round = 0
            current_count = 0
    return completed_round


def top(players: list[dict], key: str, limit: int = 8) -> list[dict]:
    return sorted(players, key=lambda player: player[key], reverse=True)[:limit]


def percentile(sorted_values: list[float], ratio: float) -> float:
    if not sorted_values:
        return 0
    index = min(max(round((len(sorted_values) - 1) * ratio), 0), len(sorted_values) - 1)
    return sorted_values[index]


def rate_players(players: list[dict]) -> None:
    qualified = [player for player in players if player["games"] >= 3]
    values = sorted(player["stat_index"] for player in qualified)
    floor = percentile(values, 0.05)
    ceiling = max(values) if values else 1
    span = max(ceiling - floor, 1)

    for player in players:
        normalized = (player["stat_index"] - floor) / span
        base_rating = max(0, min(100, round(normalized * 100)))
        sample_confidence = min(1, player["games"] / 5)
        player["rating_base_100"] = base_rating
        player["sample_confidence"] = round(sample_confidence, 2)
        player["small_sample"] = player["games"] < 5
        player["rating_100"] = round(base_rating * sample_confidence)

    ranked = sorted(players, key=lambda player: player["rating_100"], reverse=True)
    for rank, player in enumerate(ranked, start=1):
        player["rating_rank"] = rank

    by_team: dict[str, list[dict]] = {}
    for player in players:
        by_team.setdefault(player["team_code"], []).append(player)
    for team_players in by_team.values():
        team_players.sort(key=lambda player: player["rating_100"], reverse=True)
        for rank, player in enumerate(team_players, start=1):
            player["team_rating_rank"] = rank


def main() -> int:
    player_page = fetch(PLAYER_URL)
    season_page = fetch(SEASON_URL)
    players = parse_players(player_page)
    ladder = parse_ladder(season_page)
    completed_round = parse_latest_completed_round(season_page)

    if not players:
        print("No player rows parsed", file=sys.stderr)
        return 1
    if not ladder:
        print("No ladder rows parsed", file=sys.stderr)
        return 1

    rate_players(players)

    data = {
        "season": 2026,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "completed_round": completed_round,
        "sources": {
            "players": PLAYER_URL,
            "ladder": SEASON_URL,
        },
        "ladder": ladder,
        "leaders": {
            "disposals": top(players, "disposals"),
            "goals": top(players, "goals"),
            "clearances": top(players, "clearances"),
            "marks": top(players, "marks"),
            "tackles": top(players, "tackles"),
            "stat_index": top(players, "stat_index"),
            "rating": top(players, "rating_100"),
        },
        "players": players,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} with {len(players)} players and {len(ladder)} ladder rows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
