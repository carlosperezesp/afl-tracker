#!/usr/bin/env python3
"""
Fetch AFL 2026 player ratings from Kali AFL Stats.

Requires an API key:
  KALI_API_KEY=... python3 scripts/update_afl_2026_data_kali.py

This writes the same data/afl-2026-live.json shape used by the HTML pages,
but with richer Kali fields: AFL Fantasy, SuperCoach, disposal efficiency,
metres gained, intercepts, score involvements and contested possessions.
"""

from __future__ import annotations

import json
import os
import sys
from urllib.error import HTTPError, URLError
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "afl-2026-live.json"
BASE_URL = "https://kaliaflstats.com/api/afl/v1"


def load_env_file() -> None:
    env_file = ROOT / ".env.local"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def fetch_json(path: str, params: dict) -> dict:
    api_key = os.environ.get("KALI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing KALI_API_KEY. Export it or put KALI_API_KEY=... in .env.local")
    api_key = api_key.strip().strip('"').strip("'")
    if api_key.lower().startswith("bearer "):
        api_key = api_key[7:].strip()
    api_key = "".join(api_key.split())
    if not api_key:
        raise RuntimeError("KALI_API_KEY is present but empty. Check .env.local.")
    url = f"{BASE_URL}{path}?{urlencode(params)}"
    req = Request(url, headers={"Authorization": f"Bearer {api_key}"})
    try:
        with urlopen(req, timeout=30) as response:
            body = response.read().decode("utf-8")
            return json.loads(body)
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code} for {path}: {body}") from exc
    except URLError as exc:
        raise RuntimeError(f"Network error for {path}: {exc}") from exc


def fetch_all(path: str, params: dict, limit: int = 200) -> list[dict]:
    rows: list[dict] = []
    offset = 0
    while True:
        payload = fetch_json(path, {**params, "limit": limit, "offset": offset})
        data = payload.get("data", [])
        rows.extend(data)
        meta = payload.get("meta", {})
        total = meta.get("total", len(rows))
        count = meta.get("count", len(data))
        if not data or len(rows) >= total or count == 0:
            break
        offset += limit
    return rows


def extract_rows(payload) -> tuple[list[dict], dict]:
    if isinstance(payload, list):
        return payload, {}
    if not isinstance(payload, dict):
        return [], {}
    for key in ("data", "results", "players", "stats", "playerStats"):
        value = payload.get(key)
        if isinstance(value, list):
            return value, payload.get("meta", {})
    return [], payload.get("meta", {})


def fetch_all_flexible(path: str, params: dict, limit: int = 200) -> list[dict]:
    rows: list[dict] = []
    offset = 0
    page = 1
    while True:
        payload = fetch_json(path, {**params, "limit": limit, "offset": offset})
        data, meta = extract_rows(payload)
        rows.extend(data)
        total = meta.get("total") or meta.get("totalCount") or len(rows)
        count = meta.get("count") or len(data)
        if not data or len(rows) >= total or count == 0:
            break
        offset += limit
        page += 1
    return rows


def fetch_season_rows(year: int) -> tuple[list[dict], list[dict], list[dict]]:
    basic = fetch_all_flexible("/player-stats", {"year": year})
    advanced = fetch_all_flexible("/player-stats-advanced", {"year": year})
    standings_payload = fetch_json("/standings", {"year": year})
    standings, _meta = extract_rows(standings_payload)
    if not basic:
        raise RuntimeError("/player-stats returned 0 rows")
    print(f"Using Kali /player-stats ({len(basic)} rows).")
    print(f"Using Kali /player-stats-advanced ({len(advanced)} rows).")
    print(f"Using Kali /standings ({len(standings)} rows).")
    return basic, advanced, standings


def num(row: dict, *names: str) -> float:
    for name in names:
        value = row.get(name)
        if value is not None:
            try:
                return float(value)
            except (TypeError, ValueError):
                return 0
    return 0


def team_name(row: dict) -> str:
    return str(row.get("teamName") or row.get("team") or row.get("teamId") or "Unknown")


def team_code(row: dict) -> str:
    value = row.get("teamShortName") or row.get("teamId") or row.get("teamName") or row.get("team")
    return compact_team_code(str(value or "Unknown"))


def player_name(row: dict) -> str:
    return str(row.get("playerName") or row.get("name") or row.get("player") or "Unknown")


def compact_team_code(team: str) -> str:
    words = team.replace("-", " ").split()
    if len(words) == 1:
        return words[0][:2].upper()
    return "".join(word[0] for word in words[:3]).upper()


def merge_advanced_rows(advanced_rows: list[dict]) -> dict[tuple[str, str], dict]:
    merged: dict[tuple[str, str], dict] = {}
    for row in advanced_rows:
        key = (str(row.get("matchId")), str(row.get("playerId") or row.get("playerName")))
        merged[key] = row
    return merged


def aggregate_rows(rows: list[dict], advanced_rows: list[dict]) -> list[dict]:
    advanced_by_match_player = merge_advanced_rows(advanced_rows)
    players: dict[str, dict] = {}
    for row in rows:
        player_id = str(row.get("playerId") or player_name(row))
        advanced = advanced_by_match_player.get((str(row.get("matchId")), player_id), {})
        player = players.setdefault(
            player_id,
            {
                "player_id": player_id,
                "name": player_name(row),
                "team": team_name(row),
                "team_code": team_code(row),
                "games": 0,
                "kicks": 0,
                "marks": 0,
                "handballs": 0,
                "disposals": 0,
                "goals": 0,
                "tackles": 0,
                "inside_50s": 0,
                "clearances": 0,
                "contested_possessions": 0,
                "goal_assists": 0,
                "afl_fantasy": 0,
                "supercoach": 0,
                "metres_gained": 0,
                "intercepts": 0,
                "score_involvements": 0,
                "turnovers": 0,
                "one_percenters": 0,
                "centre_clearances": 0,
                "stoppage_clearances": 0,
                "disposal_efficiency_sum": 0,
                "disposal_efficiency_games": 0,
            },
        )
        player["games"] += 1
        player["kicks"] += int(num(row, "kicks"))
        player["marks"] += int(num(row, "marks"))
        player["handballs"] += int(num(row, "handballs"))
        player["disposals"] += int(num(row, "disposals"))
        player["goals"] += int(num(row, "goals"))
        player["tackles"] += int(num(row, "tackles"))
        player["inside_50s"] += int(num(row, "inside50s", "inside_50s"))
        player["clearances"] += int(num(row, "clearances"))
        player["goal_assists"] += int(num(row, "goalAssists", "goal_assists"))
        player["afl_fantasy"] += int(num(row, "aflFantasyPts", "aflFantasyPoints"))
        player["supercoach"] += int(num(row, "supercoachPts", "supercoachPoints"))
        player["contested_possessions"] += int(num(advanced, "contestedPossessions", "contested_possessions"))
        player["metres_gained"] += int(num(advanced, "metresGained", "metersGained", "metres_gained"))
        player["intercepts"] += int(num(advanced, "intercepts"))
        player["score_involvements"] += int(num(advanced, "scoreInvolvements", "score_involvements"))
        player["turnovers"] += int(num(advanced, "turnovers"))
        player["one_percenters"] += int(num(advanced, "onePercenters", "one_percenters"))
        player["centre_clearances"] += int(num(advanced, "centreClearances", "centre_clearances"))
        player["stoppage_clearances"] += int(num(advanced, "stoppageClearances", "stoppage_clearances"))
        disposal_efficiency = num(advanced, "disposalEfficiencyPct", "disposalEfficiency", "disposal_efficiency")
        if disposal_efficiency:
            player["disposal_efficiency_sum"] += disposal_efficiency
            player["disposal_efficiency_games"] += 1

    result = []
    for player in players.values():
        games = max(player["games"], 1)
        player["disposals_avg"] = round(player["disposals"] / games, 1)
        player["goals_avg"] = round(player["goals"] / games, 1)
        player["clearances_avg"] = round(player["clearances"] / games, 1)
        player["disposal_efficiency"] = round(
            player["disposal_efficiency_sum"] / player["disposal_efficiency_games"], 1
        ) if player["disposal_efficiency_games"] else 0
        player.pop("disposal_efficiency_sum")
        player.pop("disposal_efficiency_games")
        player["stat_index"] = round(
            player["afl_fantasy"] * 0.35
            + player["supercoach"] * 0.35
            + player["metres_gained"] * 0.012
            + player["disposals"] * 0.05
            + player["goals"] * 1.75
            + player["clearances"] * 0.45
            + player["tackles"] * 0.25
            + player["contested_possessions"] * 0.18
            + player["intercepts"] * 0.30
            + player["score_involvements"] * 0.45
            + player["one_percenters"] * 0.20
            - player["turnovers"] * 0.20,
            1,
        )
        result.append(player)
    return result


def build_ladder(standings: list[dict]) -> list[dict]:
    ladder = []
    for index, row in enumerate(standings, start=1):
        points = row.get("premiershipPoints", row.get("premiershipsPoints"))
        ladder.append(
            {
                "rank": index,
                "team_code": team_code(row),
                "team": row.get("teamName") or row.get("teamId") or "Unknown",
                "team_id": row.get("teamId"),
                "played": row.get("played"),
                "wins": row.get("wins"),
                "draws": row.get("draws"),
                "losses": row.get("losses"),
                "for": row.get("pointsFor"),
                "against": row.get("pointsAgainst"),
                "percentage": row.get("percentage"),
                "points": points,
            }
        )
    return ladder


def rate_players(players: list[dict]) -> None:
    values = sorted(player["stat_index"] for player in players if player["games"] >= 3)
    floor = values[round((len(values) - 1) * 0.05)] if values else 0
    ceiling = max(values) if values else 1
    span = max(ceiling - floor, 1)
    for player in players:
        base_rating = max(0, min(100, round(((player["stat_index"] - floor) / span) * 100)))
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


def top(players: list[dict], key: str, limit: int = 8) -> list[dict]:
    return sorted(players, key=lambda player: player[key], reverse=True)[:limit]


def main() -> int:
    load_env_file()
    try:
        basic_rows, advanced_rows, standings = fetch_season_rows(2026)
    except Exception as exc:
        print(f"Kali fetch failed: {exc}", file=sys.stderr)
        return 1

    players = aggregate_rows(basic_rows, advanced_rows)
    rate_players(players)
    ladder = build_ladder(standings)

    data = {
        "season": 2026,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "completed_round": None,
        "sources": {
            "players": f"{BASE_URL}/player-stats",
            "advanced": f"{BASE_URL}/player-stats-advanced",
            "ladder": f"{BASE_URL}/standings",
            "provider": "Kali AFL Stats",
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
    print(f"Wrote {OUT.relative_to(ROOT)} from Kali with {len(players)} players.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
