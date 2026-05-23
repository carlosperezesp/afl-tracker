# Updating AFL Dashboard Data

The dashboard loads local JSON files from `data/`:

- `data/afl-2026-live.json`: ladder, player totals, player scores.
- `data/afl-2026-fixtures.json`: recent and next round fixtures/results.
- `data/afl-player-history.json`: historical player scores and deltas.

Refresh everything with:

```sh
python3 scripts/update_all_data.py
```

That command:

1. Fetches current 2026 player/ladder data from Kali.
2. Fetches 2026 fixture/results from Kali.
3. Downloads AFL Tables combined player totals for 2012-2026.
4. Rebuilds player history, deltas, and historical top lists.

## Automatic Refresh

For a weekly refresh on macOS/Linux, add a cron entry like:

```cron
0 9 * * 2 cd /Users/c02fvoptq6lr/Downloads/stitch_afl_player_ratings && python3 scripts/update_all_data.py
```

That runs every Tuesday at 09:00, which gives sources time to publish the completed round.

For more frequent fixture/result updates during match days, you can run it every hour:

```cron
0 * * * * cd /Users/c02fvoptq6lr/Downloads/stitch_afl_player_ratings && python3 scripts/update_all_data.py
```

The browser page itself is static, so it reads the latest local JSON. After the updater runs, refresh the page to see the new data.

## Sources

- Kali AFL Stats: players, standings, fixtures.
- AFL Tables: historical combined player totals.

## Score Notes

`rating_100` is sample-adjusted:

```text
score_final = score_base * min(1, games / 5)
```

Players with fewer than five games are marked as small sample and cannot jump too high in rankings from one or two strong games.
