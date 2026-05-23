#!/usr/bin/env python3
"""Fetch AFL 2026 fixture/results from Kali and write data/afl-2026-fixtures.json."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "afl-2026-fixtures.json"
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
    url = f"{BASE_URL}{path}?{urlencode(params)}"
    req = Request(url, headers={"Authorization": f"Bearer {api_key}"})
    try:
        with urlopen(req, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"HTTP {exc.code} for {path}: {body}") from exc
    except URLError as exc:
        raise RuntimeError(f"Network error for {path}: {exc}") from exc


def fetch_fixture(year: int) -> list[dict]:
    payload = fetch_json("/fixture", {"year": year, "limit": 300, "offset": 0})
    games = payload.get("games") or payload.get("data") or []
    if not games:
        raise RuntimeError("/fixture returned 0 games")
    return games


def game_round(game: dict) -> int:
    value = game.get("round")
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def normalize_game(game: dict) -> dict:
    complete = int(game.get("complete") or 0)
    home_score = game.get("hscore")
    away_score = game.get("ascore")
    return {
        "id": game.get("id"),
        "year": game.get("year"),
        "round": game_round(game),
        "round_name": game.get("roundname") or f"Round {game_round(game)}",
        "date": game.get("date"),
        "local_time": game.get("localtime") or game.get("date"),
        "timestamp": game.get("unixtime"),
        "venue": game.get("venue"),
        "home": game.get("hteam"),
        "away": game.get("ateam"),
        "home_score": home_score,
        "away_score": away_score,
        "winner": game.get("winner"),
        "status": game.get("timestr") or ("Full Time" if complete >= 100 else "Scheduled"),
        "complete": complete,
        "is_complete": complete >= 100 and home_score is not None and away_score is not None,
    }


def round_games(games: list[dict], round_number: int) -> list[dict]:
    return sorted(
        [game for game in games if game["round"] == round_number],
        key=lambda game: game.get("timestamp") or 0,
    )


def main() -> int:
    load_env_file()
    try:
        raw_games = fetch_fixture(2026)
    except Exception as exc:
        print(f"Fixture fetch failed: {exc}", file=sys.stderr)
        return 1

    games = sorted([normalize_game(game) for game in raw_games], key=lambda game: game.get("timestamp") or 0)
    completed_rounds = sorted({game["round"] for game in games if game["is_complete"]})
    future_rounds = sorted({game["round"] for game in games if not game["is_complete"]})
    recent_round_number = completed_rounds[-1] if completed_rounds else games[0]["round"]
    next_round_number = future_rounds[0] if future_rounds else recent_round_number

    data = {
        "season": 2026,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": f"{BASE_URL}/fixture",
        "recent_round": {
            "round": recent_round_number,
            "round_name": next((game["round_name"] for game in games if game["round"] == recent_round_number), f"Round {recent_round_number}"),
            "games": round_games(games, recent_round_number),
        },
        "next_round": {
            "round": next_round_number,
            "round_name": next((game["round_name"] for game in games if game["round"] == next_round_number), f"Round {next_round_number}"),
            "games": round_games(games, next_round_number),
        },
        "games": games,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(
        f"Wrote {OUT.relative_to(ROOT)} with {len(games)} games "
        f"(recent {data['recent_round']['round_name']}, next {data['next_round']['round_name']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
