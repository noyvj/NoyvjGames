# Herd quality passes (2026-12-25)

## LZ-4 load on demand
- Ranch of the Week (`herd_week.py`) and More to do (`more-panel.js/.css`, `more.js`) are packs in `modules.json`.
- The Desktop views (`herd_desk.py`, `pc-desk.js`, `pc-compare.js`, `pc-tools.js`) are no longer fetched by Classic.
- More to do keeps its round bookkeeping and loads by itself once a robot or a new animal is there to show.
- Cold boot, Classic: 139 files / 1,433,773 bytes before, 134 files / 1,388,288 bytes after (the shared loader costs
  32 KB of what was saved). Desktop: 1,501,292 before, 1,502,739 after (it needs its views; it now pays the loader).
