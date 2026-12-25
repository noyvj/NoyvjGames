# QA notes: scripts and tests, service worker and offline, planning docs (2026-12-25)

Branch `batch/qa-site`. Findings live here; the dev logs were not appended to.

## Status

| Area | QA-1 review | QA-2 bugs | QA-3 bloat | QA-4 load time |
|---|---|---|---|---|
| Scripts and test infrastructure | part | part | part | not done |
| Service worker and offline | done | done | done (little to cut) | measured only |
| Planning docs and dev logs | part | part | candidates only | measured only |

"Part" for scripts: `scripts/generate-share-cards.py`, `measure-boot-cost.py`, the Champ study-table and oral-exam generators, most files in `shared/tests` and every game's `tests/` folder were not read line by line.

## Fixed

- **Offline (`sw.js`, SW 220):** a server error (500+) now serves the cached copy; offline, a link with a query, a folder address or `index.html` for the hub opens; a response slower than 4 s is still stored; a failed worker re-registration no longer raises the "Something went wrong" panel on a game opened offline. Checked with the real worker: all files installed, server stopped, games and hub opened.
- **`measure-perf.py`:** `own_kb` was low and random because the worker installed during the measured load. The loads now block it, negative sizes count as 0, late files are waited for, and the repeat visit waits for the worker to activate. Size budgets rebaselined with the new `--rebaseline-sizes`; timing budgets unchanged (the machine was busy). Own files are really 0.5 to 2.1 MB a game.
- **Scripts:** `audit_local_ai.py finish` left `TODO.md` uncommitted and did not bump `SW_VERSION`; some scripts read and wrote text without UTF-8; `register_game.py` never said "nothing to do".
- **Tests:** the resident catalogue was stale (2 failing tests); the smoke fuzzer failed Tide for listing spending as negative amounts in its money flow (allowed for that one path).
- **Shared (reported by other passes):** Escape cancels the confirm dialog; theme and story pills sit above a docked phone bar; the Desktop top bar is one column below 480px.
- **Docs:** `pwa-and-ads-setup.md` described the old cache-first worker and root-relative paths.

## Open (needs a decision)

1. Every `SW_VERSION` bump downloads the whole precache again: 3,146 files, 29 MB on disk, about 9 MB gzipped. `cache: "no-cache"` in the install would be just as fresh and reuse unchanged files, but `test_precache_skips_the_http_cache` pins `"reload"`.
2. Cross-origin requests other than the CDN runtime (live Wikipedia, GBIF, PubChem facts) are answered from the cache first, so they are one visit old and stay in the cache for good.
3. `CLAUDE.md` still calls `sw.js` stale-while-revalidate; it is network-first.
4. Archive candidates (not moved, `CLAUDE.md` and `TODO.md` name them): `AUDIT-260927.md`, `AUDIT-261006.md`. The `*-plan.md` and ideas-round files must stay where they are: scripts read them.

## Not done

- QA-4 for tests: a full run of `shared/tests` takes about 12 minutes, `scripts/tests` about 2.
- `whats-new.html` downloads both dev logs whole (about 600 KB raw); they are append-only, so this only grows.
- Seen at 360px and left (game-owned): Le Champ de Mots' Desktop stage overlaps itself.
