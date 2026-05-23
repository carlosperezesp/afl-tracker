#!/usr/bin/env python3
"""
Build historical AFL player score snapshots from AFL Tables cached HTML.

Usage:
  python3 scripts/build_afl_player_history.py /tmp/afl-history-html

The directory should contain files named 2012a.html, 2013a.html, ... with
combined player totals from https://afltables.com/afl/stats/{year}a.html.
The script writes data/afl-player-history.json and uses the current 2026
live JSON for the latest season score.
"""

from __future__ import annotations

import html
import json
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "data" / "afl-2026-live.json"
OUT = ROOT / "data" / "afl-player-history.json"

TEAM_NAMES = {
    "AD": "Adelaide",
    "BL": "Brisbane",
    "BR": "Brisbane",
    "CA": "Carlton",
    "CW": "Collingwood",
    "CO": "Collingwood",
    "ES": "Essendon",
    "FR": "Fremantle",
    "GC": "Gold Coast",
    "GE": "Geelong",
    "GW": "GWS",
    "HA": "Hawthorn",
    "HW": "Hawthorn",
    "ME": "Melbourne",
    "NM": "North Melbourne",
    "NT": "North Melbourne",
    "PA": "Port Adelaide",
    "PT": "Port Adelaide",
    "RI": "Richmond",
    "SK": "St Kilda",
    "ST": "St Kilda",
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


def normalize_code(code: str) -> str:
    return {"BL": "BR", "CW": "CO", "HW": "HA", "NT": "NM", "PT": "PA", "ST": "SK"}.get(code, code)


def stat_index(player: dict) -> float:
    return round(
        player["disposals"] * 0.10
        + player["goals"] * 2.80
        + player.get("hitouts", 0) * 0.08
        + player["clearances"] * 0.55
        + player["tackles"] * 0.35
        + player["marks"] * 0.20
        + player["inside_50s"] * 0.20,
        1,
    )


def rate(players: list[dict]) -> None:
    qualified = [player for player in players if player["games"] >= 3]
    values = sorted(player["stat_index"] for player in qualified)
    if not values:
        return
    floor = values[round((len(values) - 1) * 0.05)]
    ceiling = max(values)
    span = max(ceiling - floor, 1)
    ranked = []
    for player in players:
        base_score = max(0, min(100, round(((player["stat_index"] - floor) / span) * 100)))
        sample_confidence = min(1, player["games"] / 5)
        player["base_score"] = base_score
        player["sample_confidence"] = round(sample_confidence, 2)
        player["small_sample"] = player["games"] < 5
        player["score"] = round(base_score * sample_confidence)
        ranked.append(player)
    ranked.sort(key=lambda item: item["score"], reverse=True)
    for rank, player in enumerate(ranked, start=1):
        player["rank"] = rank


def parse_year(path: Path, year: int) -> list[dict]:
    parser = TableParser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    players: list[dict] = []
    seen: set[str] = set()
    for row in parser.rows:
        if len(row) < 25 or "," not in row[0] or row[1] not in TEAM_NAMES:
            continue
        key = f"{row[0]}|{row[1]}"
        if key in seen:
            continue
        seen.add(key)
        games = to_int(row[2])
        player = {
            "year": year,
            "name": display_name(row[0]),
            "team_code": normalize_code(row[1]),
            "team": TEAM_NAMES[row[1]],
            "games": games,
            "kicks": to_int(row[3]),
            "marks": to_int(row[4]),
            "handballs": to_int(row[5]),
            "disposals": to_int(row[6]),
            "goals": to_int(row[7]),
            "hitouts": to_int(row[9]),
            "tackles": to_int(row[10]),
            "inside_50s": to_int(row[12]),
            "clearances": to_int(row[13]),
        }
        player["stat_index"] = stat_index(player)
        players.append(player)
    rate(players)
    return players


def current_2026(cache_dir: Path) -> list[dict]:
    live = json.loads(LIVE.read_text(encoding="utf-8"))
    current_path = cache_dir / "2026a.html"
    comparable = {player["name"]: player for player in parse_year(current_path, 2026)} if current_path.exists() else {}
    players = []
    for player in live["players"]:
        comparable_row = comparable.get(player["name"])
        current = {
            "year": 2026,
            "name": player["name"],
            "team_code": normalize_code(player["team_code"]),
            "team": player["team"],
            "games": player["games"],
            "kicks": player.get("kicks", 0),
            "marks": player.get("marks", 0),
            "handballs": player.get("handballs", 0),
            "disposals": player.get("disposals", 0),
            "goals": player.get("goals", 0),
            "hitouts": player.get("hitouts", 0),
            "tackles": player.get("tackles", 0),
            "inside_50s": player.get("inside_50s", 0),
            "clearances": player.get("clearances", 0),
            "live_score": player["rating_100"],
            "live_base_score": player.get("rating_base_100", player["rating_100"]),
            "live_sample_confidence": player.get("sample_confidence", 1),
            "current": True,
        }
        if comparable_row:
            current.update(
                {
                    "team_code": comparable_row["team_code"],
                    "team": comparable_row["team"],
                    "games": comparable_row["games"],
                    "kicks": comparable_row["kicks"],
                    "marks": comparable_row["marks"],
                    "handballs": comparable_row["handballs"],
                    "disposals": comparable_row["disposals"],
                    "goals": comparable_row["goals"],
                    "hitouts": comparable_row["hitouts"],
                    "tackles": comparable_row["tackles"],
                    "inside_50s": comparable_row["inside_50s"],
                    "clearances": comparable_row["clearances"],
                    "stat_index": comparable_row["stat_index"],
                    "comparable_score": comparable_row["score"],
                    "comparable_rank": comparable_row["rank"],
                }
            )
        else:
            current["stat_index"] = stat_index(current)
        players.append(current)
    if not comparable:
        rate(players)
    for row in players:
        row["comparable_score"] = row.get("comparable_score", row.get("score"))
        row["comparable_rank"] = row.get("comparable_rank", row.get("rank"))
        row["score"] = row["live_score"]
        row["base_score"] = row["live_base_score"]
        row["sample_confidence"] = row["live_sample_confidence"]
        row["small_sample"] = row["games"] < 5
        row.pop("live_score", None)
        row.pop("live_base_score", None)
        row.pop("live_sample_confidence", None)
    return players


def main() -> int:
    cache_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "afl-history-html"
    all_rows: dict[str, list[dict]] = {}
    for path in sorted(cache_dir.glob("*a.html")):
        try:
            year = int(path.stem[:-1])
        except ValueError:
            continue
        if year >= 2026:
            continue
        for row in parse_year(path, year):
            all_rows.setdefault(row["name"], []).append(row)

    current_rows = current_2026(cache_dir)
    current_names = {row["name"] for row in current_rows}
    for row in current_rows:
        all_rows.setdefault(row["name"], []).append(row)

    players = {}
    for name, seasons in all_rows.items():
      if name not in current_names:
          continue
      seasons.sort(key=lambda item: item["year"])
      prior_scores = [item["score"] for item in seasons if item["year"] < 2026 and item.get("score") is not None]
      current = next((item for item in seasons if item["year"] == 2026), None)
      current_comparable = current.get("comparable_score") if current else None
      historical_avg = round(sum(prior_scores) / len(prior_scores), 1) if prior_scores else None
      players[name] = {
          "name": name,
          "historical_avg": historical_avg,
          "current_score": current["score"] if current else None,
          "current_comparable_score": current_comparable,
          "delta": round(current_comparable - historical_avg, 1) if current_comparable is not None and historical_avg is not None else None,
          "seasons": seasons,
      }

    historical_years = sorted(
        {season["year"] for item in players.values() for season in item["seasons"] if season["year"] < 2026}
    )
    OUT.write_text(
        json.dumps(
            {
                "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "source": "AFL Tables historical combined player totals + current live JSON",
                "historical_year_start": historical_years[0] if historical_years else None,
                "historical_year_end": historical_years[-1] if historical_years else None,
                "current_year": 2026,
                "note": "Historical averages and deltas use the common AFL Tables-style score available across seasons. The 2026 displayed player score uses the richer live model.",
                "players": players,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Wrote {OUT.relative_to(ROOT)} with {len(players)} players.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
