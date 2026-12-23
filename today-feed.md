# today.json: the daily-puzzle feed

`today.json` (repo root) is the one admin-edited file behind the hub's **Today** strip (`hub-today.js`, TODO Y-2). Edit it by hand and push; there is no build step. It only lists which games' daily puzzles the strip shows. The strip also shows things that need no feed: your daily streak (read from this browser's own records, and only when the player turns daily tracking on) and the seasonal event on today (from `shared/seasonal-events.js`, `shared/seasonal-dates.json` and `events.json`).

The weekly challenge is not in this file any more (FY-D1): the sample weekly items were retired when the real weekly card (`hub-weekly.js`, schedule in `shared/weekly-schedule.json`) shipped. Any `weekly`, `repeat` or `sample` field left in the file is ignored.

```json
{
  "version": 1,
  "updated": "2026-12-24",
  "note": "Shown nowhere, for you.",
  "daily": [ { "game": "signal", "label": "Signal daily puzzle" } ]
}
```

| Field | Meaning |
|---|---|
| `version` | Must be `1`. Any other value makes the strip ignore the file and say the feed could not be loaded. |
| `updated` | `YYYY-MM-DD`, for you. |
| `note` | Free text for you; not shown. |
| `daily` | Games whose daily puzzle the strip lists, each `{ "game": slug, "label": text }`. Signal reads its own state. Any other slug is read from `localStorage["noyvj-daily-v1"]` (the `markCompleted` record of `shared/seed.js`), so a game only needs to call `markCompleted` when its daily run ends. Missing or empty: Signal only. |

Malformed entries (bad slug) are skipped silently; the rest still show. Test any date with `index.html?event-date=2026-11-02`.
