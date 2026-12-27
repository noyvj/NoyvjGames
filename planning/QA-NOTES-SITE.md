# QA notes: scripts and tests, service worker and offline, planning docs (2026-12-25, second pass 2026-12-27)

Findings live here; the dev logs were not appended to.

## Status

| Area | QA-1 review | QA-2 bugs | QA-3 bloat | QA-4 load time |
|---|---|---|---|---|
| Scripts and test infrastructure | done (third pass, 2026-12-28) | done | done (candidate below) | measured; little to cut without losing coverage |
| Service worker and offline | done | done | done (little to cut) | done (third pass, 2026-12-28) |
| Planning docs and dev logs | done for live and design docs | done | done (moving files is an owner call) | done (nothing worth changing) |

How the tests were checked: every suite run; a syntax check for tests with no assert, duplicate names and asserts that cannot fail; a tracer for `assert` lines that never execute (browser tests excluded); a lint for unused imports; a hash check for copied files. The thousands of test files were not read one by one.

## Fixed

First pass:

- **Offline (`sw.js`, SW 220):** a server error (500+) now serves the cached copy; offline, a link with a query, a folder address or `index.html` for the hub opens; a response slower than 4 s is still stored; a failed worker re-registration no longer raises the "Something went wrong" panel on a game opened offline. Checked with the real worker: all files installed, server stopped, games and hub opened.
- **`measure-perf.py`:** `own_kb` was low and random because the worker installed during the measured load. The loads now block it, negative sizes count as 0, late files are waited for, and the repeat visit waits for the worker to activate. Size budgets rebaselined with the new `--rebaseline-sizes`; timing budgets unchanged (the machine was busy). Own files are really 0.5 to 2.1 MB a game.
- **Scripts:** `audit_local_ai.py finish` left `TODO.md` uncommitted and did not bump `SW_VERSION`; some scripts read and wrote text without UTF-8; `register_game.py` never said "nothing to do".
- **Tests:** the resident catalogue was stale (2 failing tests); the smoke fuzzer failed Tide for listing spending as negative amounts in its money flow (allowed for that one path).
- **Shared (reported by other passes):** Escape cancels the confirm dialog; theme and story pills sit above a docked phone bar; the Desktop top bar is one column below 480px.
- **Docs:** `pwa-and-ads-setup.md` described the old cache-first worker and root-relative paths.

Second pass:

- **Checks that could not fail or never ran:** seven `or True` or empty asserts, and about thirty tests whose loop was empty, branch never taken, or which always skipped, now exercise what they name. All pass, so none hid a game bug.
- **Stale tests:** circuit-playground, mirror-lab, robot-repair-shop and zero-g-shift still expected no play tracking. The resident catalogue and `sitemap.xml` were stale again.
- **Bloat:** 56 identical `browser_helpers.py` files are now 8-line shims over `shared/tests/game_browser.py` (about 3,800 lines gone; chronicle's copy was left, another pass was working there); unused imports removed.
- **Running tests:** new `python3 scripts/run-tests.py` runs suites side by side (`--no-browser`, `-j`, suite names); README explains it.
- **New test:** the oral exam guide is checked for drift.
- **Docs:** stale lines in the README, the agent brief and the achievements, accounts and shared-components docs; nine built games' plans no longer read as unbuilt.

## Test run times (QA-4)

Measured on a busy machine (load 15 to 30), three suites at once, so read them as ranking, not absolute. All 66 game and script suites ran; their times add up to 4.3 hours. Slowest: champ-de-mots 22 min, `shared/tests` 21 min, canopy 17, grid 15, dead-reckoning 14, loop and tide 12, chronicle 11. Each browser test boots Pyodide again (4 to 5 s of CPU; serving it from cache does not help). Bytecode caching made no difference. The real shortcuts are `run-tests.py --no-browser` while working and the full run before a merge. Sharing one booted page between tests would be faster but lets tests leak state into each other, so it was not done.

Seen failing only under load, each passing when run alone (not loosened): canopy `test_big_forest_gets_thumb_sized_plots_that_zoom_and_pan`, champ-de-mots `test_the_conjugation_matrix_is_filled_checked_and_finished_on_a_phone`, dead-reckoning `test_charts_saved_for_offline_open_with_no_network`, overclock `test_dragging_a_module_shows_the_effects_and_swaps`, shared `test_fits_a_phone_without_sideways_scroll` (time picker button height).

`games/deep-descent/tests` had no tests yet (the runner treats that as fine).

## Open (needs a decision)

1. Every `SW_VERSION` bump downloads the whole precache again: 3,218 files, 29 MB on disk, about 9 MB gzipped. `cache: "no-cache"` in the install would be just as fresh and reuse unchanged files (recommended), but `test_precache_skips_the_http_cache` pins `"reload"`.
2. Cross-origin requests other than the CDN runtime (live Wikipedia, GBIF, PubChem facts) are answered from the cache first, so they are one visit old and stay in the cache for good.
3. Archive candidates (not moved, `CLAUDE.md` and `TODO.md` name them): `AUDIT-260927.md`, `AUDIT-261006.md`. The `*-plan.md` and ideas-round files must stay where they are: scripts read them.
4. `scripts/apply-report-fixes.py` belongs to one answer-report review (2026-10-08). It can go once those reports are ticked.

## Not done

- Service worker first-visit cost: the worker precaches about 3 MB while the first game is still booting. A throttled comparison was inconclusive on a busy machine; re-measure when idle before changing anything.
- `whats-new.html` downloads both dev logs whole (about 600 KB raw, 215 KB gzipped, renders in 0.3 s at 4x CPU throttle); they are append-only, so this only grows.
- Game-owned, left for a game pass: Le Champ de Mots' Desktop stage overlaps itself at 360px; in a profile of Canopy, most of each render is the stakeholder panel recomputing `projected_value`, which is also why its long tests are slow.

## Third pass (2026-12-28): QA-1 scripts and tests, QA-4 service worker

QA-1:
- The smoke harness repeated every newer game twice (a list entry, a generated request function and a branch), which is how merges left two `ENGINE_GAMES` lists. The list now comes from the folders in `games/` and the requests and steps from each `register.json`; `register_game.py` no longer edits the harness (1,778 to about 680 lines). Undersleep's `register.json` had 9 newer actions the copy lacked.
- `shared/tests/test_no_duplicate_definitions.py` fails on a name, method, test or dict key defined twice in any script, backend or test file.
- "A combined `app/tests scripts/tests shared/tests` run prints nothing": the run is over 40 minutes on a busy machine (mostly browser tests), and `-q` piped into `tail` shows nothing until the end, so a tool time limit leaves no output. pytest also took `app/` as its rootdir (because of `app/pyproject.toml`); a root `pytest.ini` fixes that and registers the `browser` marker. Use `python3 scripts/run-tests.py shared scripts app`, which runs them side by side.

QA-4 (`sw.js`, SW 247):
- Every `?v=...` address was stored as its own copy (the Warframe page adds 10 a visit) and carried over on each update. One copy per file now.
- A file the site answers 404 or 410 for is dropped from the offline copy.
- The update carry-over lists each cache once instead of looking up 3,400 files; page loads wait for it. Activation: 1.35 s before, 1.12 s after (busy machine, one run each).
- The refresh behind a cached cross-origin answer is kept alive with `waitUntil`.
- Offline, `achievements.html`, `terms.html`, `roadmap.html` and `whats-new.html` did not open, friends and leaderboards lacked `shared/social.js`, and the codex and source pages lacked 23 games' `sources.json`. Now precached (32 files; a test covers hub-linked pages). All 68 listed games booted offline before and after.
- Precache: 3,419 entries (about 31 MB, 9.5 MB gzipped). Trimming it is HQ10, not done.

Left alone:
- `games/aftermath/index.html` registers the worker without `.catch`, so opening it offline logs an unhandled error (game code, another pass owned `games/`).
- A downloaded game's lazy packs stay at the old version after an update until fetched online.
