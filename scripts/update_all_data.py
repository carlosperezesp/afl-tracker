#!/usr/bin/env python3
"""Refresh every data file used by the AFL dashboard."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
HISTORY_DIR = Path("/private/tmp/afl-history-html")
HISTORY_YEARS = range(2012, 2027)
USER_AGENT = "stitch-afl-player-ratings-local-updater/1.0"


def run(args: list[str]) -> None:
    print("+", " ".join(args), flush=True)
    subprocess.run(args, cwd=ROOT, check=True)


def download_history_pages() -> None:
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    for year in HISTORY_YEARS:
        out = HISTORY_DIR / f"{year}a.html"
        url = f"https://afltables.com/afl/stats/{year}a.html"
        print(f"+ fetch {url}", flush=True)
        req = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=30) as response:
            out.write_bytes(response.read())


def main() -> int:
    try:
        run([sys.executable, "scripts/update_afl_2026_data_kali.py"])
        run([sys.executable, "scripts/update_afl_fixtures.py"])
        download_history_pages()
        run([sys.executable, "scripts/build_afl_player_history.py", str(HISTORY_DIR)])
    except subprocess.CalledProcessError as exc:
        print(f"Update command failed with exit code {exc.returncode}", file=sys.stderr)
        return exc.returncode
    except Exception as exc:
        print(f"Update failed: {exc}", file=sys.stderr)
        return 1
    print("All AFL dashboard data refreshed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
