# Dead Reckoning notes (long history)

This is the long history moved out of CLAUDE.md on 2026-10-18 (working conventions, per-chapter build notes, the Daily Chart, Two ships, lazy packs, deferred work). The local AI should read only the section it is told to (`grep -n "^## " NOTES.md` lists them), never the whole file.

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag dead-reckoning-milestone-0N`.
- Hub registration (title card, `sw.js`, manifests, root CLAUDE.md row, dev logs) is a separate later milestone owned by the hub session (TODO M-5b-12). Nothing outside this folder is touched here.

## Chart schema and authoring (milestone 4)
- A chart is a dict built with `chartkit.chart(...)`: `id, name, chapter, size (nm), start, dest, arrival_radius, deadline, speeds, start_hour, land, hazards, currents, wind?, compass?, landmarks, fog?, waypoints, naive_fails, intro, log{arrived,missed,aground,late}`. Charted values (`set`, `drift_range`, wind `range`) sit beside the true ones (`true_set`, `true_drift`, wind `true`).
- To add a chart: write it in `charts_<chapter>.py`, register the chapter in `charts.py`, run `python3 tools/check_charts.py --write` (prints naive miss, par and forecast results; rewrites `pars.py`), then `pytest`. `tests/test_charts.py` is the validator: ids unique, nothing overlaps the start or the flag, charted ranges contain the truth (drift range at most 1 kn wide, true set within 10 degrees), the par plan makes 3 stars cleanly with slack on the deadline, the printed midpoints followed carefully still make landfall (ranges are never a trap), and the naive plan fails exactly where `naive_fails` says.
- Chapters open when four charts of the one before have a star or more (derived from the records, nothing stored). The shared `level-select.js` is not used; the game has its own picker (a deliberate deviation, see BUILD-STATUS).

## Watch-by-watch (milestone 5)
- `run.mode` is `plan` (commit the whole course) or `watch`; a chart lists `modes` and a `default_mode` (chapter 3 opens in `watch`). `run.sailed` is the number of committed legs; at most one pending leg is edited at a time. `run.fixes` holds `{after_leg, x, y, landmark}`: the plot jumps there after that leg.
- After a watch the engine recomputes the true position from the committed legs (never stored, never shown) and only reports: public events (a close pass, grounding), and a reading per landmark within its `visible` range (none in fog). A reading is a bearing (whole degrees) and a distance (0.1 nm) with errors of up to 2 degrees and 5 percent, repeatable (hash of chart, landmark and watch). Taking a fix moves the plot to the landmark minus the distance along the bearing: close to the truth, never exactly it.
- Soundings (the plan's second fix kind): **engine only** (2026-10-11). `chartkit.depth_area(id, name, x, y, r, fathoms)` marks a depth area (listed under a chart's `depths`); `soundings.py` has `depth_at` (the shallowest area covering a point, else the chart's `open_depth`, default 40), `sounding(chart, true_pos, watch)` (whole fathoms, repeatable error of up to 10 percent, works in fog) and `matching_areas(chart, depth)` (every area, and "open", a reading fits: one sounding can be ambiguous). `soundings.py` is a lazy pack in `modules.json`, so it is not in `sw.js`. No chart has depth areas yet and the page does not offer soundings: wiring them into Watch-by-watch (a "Take a sounding" action next to the landmark readings, depth areas drawn on the chart, a fog chapter that needs them) is still to do. `tests/test_soundings.py`.

## Fog, tides, compass error (milestone 6)
- Chapter ids are `open, wind, fixes, fog, tides, compass, ships`. Compass error is chapter 6 here and Two ships (the plan's chapter 6) is chapter 7, added last so no existing chapter id, chart id or save changed.
- Fog: `fog: True` hides every landmark and stops fixes; hazards with `charted: False` never appear on the chart, in the notes or on the reveal until the ship has found one (close pass or grounding), then `discovered` in that chart's record keeps it drawn ("(found)"). A close pass of an unfound hazard costs no star. The par plan never touches or brushes any hazard, marked or not.
- Tides: a current zone with `tide: {period: 12, phase}` runs `drift * cos(2 pi (t - phase) / period)` on the chart's clock (start at `start_hour`). The chart's notes give the timetable. A leg at speed 0 lies at anchor (no leeway, no current: the ship holds her place); `par_wait` is the anchored hours the authored plan waits first. `fair_ok: False` marks a crossing-stream chart where Riding the Tide is not the point.
- Compass: `compass: {range, true}` is added to every steered heading; the chart prints the range in the picture and in words; the plot includes the midpoint when "allow for the chart" is on.

## Practice generator (milestone 8)
- A practice chart is a pure function of `(difficulty 1-5, seed < 36^6)`; its id is `practice-<d>-<seed in base 36>` and its share code `DR<d>-<SEED>`. `charts.get_chart` makes one on demand, so a saved run (or a pasted code) rebuilds the same sea. `gen.make_chart` returns None only if no solvable chart came out of 14 attempts; the caller then tries the next seed.
- Acceptance (the same rules as the campaign): the generator's own par plan lands cleanly (not aground, not even a close pass), on time and with the deadline set from it; the printed midpoints followed carefully also make landfall. Gusts (a small repeatable wobble) exist on generated charts only.
- Practice never touches the campaign records. Each practice chart sailed counts once toward the visible "Practice charts sailed" total (`meta.practice_seeds_played`, which Practice Makes uses); finishing one also feeds the smallest-final-error and longest-route bests. Found unmarked hazards are kept in the run (`run.found`), and the par plan can be shown after a first attempt.
- Fuzz: `DR_FUZZ=<n> python3 -m pytest games/dead-reckoning/tests/test_gen.py` sets the charts per difficulty (default 30; measured 0 failures in 300 per difficulty; the plan's 5,000 would take the better part of an hour on this machine).

## Standard kit (milestone 9)
- Display settings live in `settings.js` (per device, never in the save). The page follows the system's reduced-motion and theme choices until the player picks.
- The About page facts (`info.py`) were each read live on 2026-10-09 from the page named (Wikipedia: Dead reckoning, Nautical mile, Chip log, Leeway, Magnetic declination, Marine chronometer) and reworded. The figures kept are the 1,852 metre nautical mile and the 1929 conference; the game says plainly it is an abstraction. No celestial navigation is simulated (FOR-YOU Dr3).
- Accessibility checks are in `tests/test_accessibility.py`: AA contrast for every text pair and 3:1 for lines in both themes, dash and hatch cues, labels, live regions, the chart's text twin, and the standard shared includes.
- Site feedback and rating live on the hub; the game page has no feedback form of its own.

## Achievements (milestone 10)
- 15, computed from the saved record (flags in `meta.flags`, per-chart stars, the practice total), never stored separately. **Two at Once** (make landfall with both ships on a two-ship chart, flag `two_ships`) arrived with milestone 7; **Patient Navigator** (lie at anchor for the tide, then make landfall), which had taken its place, stays. `tests/test_achievements.py` plays every par plan (both ships on chapter 7), takes a fix, runs aground once and sails ten practice charts, and checks all 15 end up earned: easy to 100%.
- "Trust the Numbers" needs three stars with no helper (naive, allow-for-the-chart or the par plan) used in that run.

## Daily Chart
- `daily.py` makes one chart per UTC date from the date text alone (FNV hashes pick a level 1-5 and a start seed; no clock, no random source, no server). The chart IS a practice-generator chart (`gen.make_chart`, already solver-proven: its par route lands cleanly, on time, the printed midpoints make landfall), re-labelled `daily-YYYY-MM-DD` ("Daily Chart N"). **The daily bar on top:** the par plan must score three stars with no helper (`daily._accept`); a seed that fails is skipped for the next seed from the same date (the shipped generator has needed zero skips in 300 dates). `charts.get_chart` rebuilds a daily from its id, so a saved run (or an archive date) always gets the same sea.
- A daily is scoped like a practice chart (`game._scoped`): unmarked hazards found live in the run, the campaign records and the practice total never change, but it also does NOT count toward "Practice charts sailed". Its own record per date lives in `meta.daily_days` ({date: {stars, best_error_nm, tries}}, best of each; written only when non-empty; validated entry by entry; merged per date by `daily.better`). The usual achievement flags (landfall, dead on, ...) still come from `progress.record_outcome` as for practice.
- The view passes "today" in every request (`DeadReckoningDaily.today()` in `daily.js`, the only clock read, added by `app.js` to each request); the engine keeps it only as a runtime value (`game.today`). Without a date there is no daily panel. A saved daily run for a date that is not open yet is dropped. `start_daily {date}` accepts any real date from 2026-10-01 to today; `reset` ("forget all progress") also clears the daily record.
- UI: a "Daily chart" toolbar button and panel (`#daily-panel`; a window with a calendar icon in the Desktop boot): Today's chart, a month-calendar archive (stars as symbols), a plain sentence tally ("Played N of M open days") and a small grid of the last 120 days. No streak counter anywhere. A line under the chart title says it is a daily and that nothing else changes.
- **Leaderboard: NOT built.** Hooks only: `daily.leaderboard_entry(date, record)` (view `daily.entry` on the reveal) and `DeadReckoningDaily.leaderboardHook` in `daily.js`. A future board takes `{board: "dead-reckoning-daily-chart", date, stars, error_nm}`.
- `sw.js` / `offline-manifest.json` (hub files, not edited here) must precache `games/dead-reckoning/daily.py` and `daily.js`.
- Tests: `tests/test_daily.py` (determinism, 300 consecutive dates solved by their par plan with three stars, midpoint landfall on 60, flow, saves, tampering, merge), `tests/test_daily_browser.py` (calendar to result on both pages; the Desktop page at desktop width only, that layout is not for phones).

## Two ships (milestone 7)
- A two-ship chart is an ordinary chart (its top-level `start, dest, speeds, deadline, arrival_radius, waypoints, par_wait` are Ship A's) plus `ship2` (`chartkit.second_ship(...)`: Ship B's own start, flag, deadline, optional speeds/radius/waypoints/par_wait/naive_fails/fair_ok). Land, hazards, streams, wind, compass, fog and the tide clock are shared. `fleet.ship_chart(chart, i)` gives one ship's view of it (Ship B's id is `<id>~B`).
- **The rule, stated on the chart page, in the goal line and in the chart in words:** keep the ships at least `fleet.SEPARATION` (1 nm) apart while both are under way. A closer approach is an event and costs ONE star (never the first while both made landfall); it never ends the passage, and a retry keeps both plans. After a ship's plan ends she is not counted any more.
- The ships never push each other, so each sails exactly as she would alone (`sim.sail` on her own view; Ship B's seed is stepped by `fleet.SEED_STEP`) and the two true tracks are compared on one clock (`fleet.closest_approach`, linear between the 0.25 h points so a pass between two steps is not missed). `sail_fleet` / `score_fleet` return what `progress.record_outcome` and the reveal read: fleet stars = the lower of the two ships' stars less one for a breach; the criteria are listed per ship (9 lines) plus "Apart".
- Run state: `run.legs2` (Ship B's plan; saved only when non-empty, cleaned with Ship B's own speed range, ignored on one-ship charts) and `run.ship` (which ship the leg actions edit; never saved). Request `select_ship {ship}`; every leg action edits the active ship; Undo restores whichever ship changed; Clear clears the active ship, Start again clears both. Two-ship charts are plan mode only.
- Planner: Ship A / Ship B buttons (keys 1 and 2), each with its leg count; a line from the player's OWN two plots saying how close they bring the ships (also drawn on the chart as "Plots closest", never the truth); a confirm before sailing if a deadline is over or the plots meet. Hint ladder: the naive and allow-for-the-chart helpers act on the active ship and aim at her own flag; the par plan (after a first attempt) lists and loads BOTH ships' plans.
- Reveal: both true tracks (Ship B's solid line is a different colour and carries a B), both sets of error ribbons, the closest point of approach (a line, the 1 nm ring and a label, shown once the replay reaches that hour) and per-ship lines. Not colour-only: Ship B's plot is dash-and-dot, its markers are squares B1, B2, its start a square, its flag ring dotted, every label carries the ship's letter (`--est-b` and `--truth-b` are decoration; contrast is tested).
- Charts: `charts_two.py`, seven charts each built so the unhurried plans meet (a test checks it), each solvable with three stars by its par pair (`tools/check_charts.py --write` writes PARS and PARS2; tests check the pair, each ship alone, the honest forecast for Ship B, clear water for Ship B's ends, slack on both deadlines).
- Practice: tick "Two ships" (or open a code with a T: `DR3T-1K9X2`, id `practice-3t-...`). `gentwo.add_second_ship` gives a solved one-ship practice chart a Ship B across its line, solved the same way (waiting at anchor first if that keeps the pair apart) and accepts the chart only if the two par plans together earn three stars with 0.2 nm to spare. Every earlier code and id is unchanged; `gen.parse` still returns `(difficulty, seed)` for one-ship codes and `gen.parse_ex` adds the flag. The daily chart is never a two-ship chart.
- Files the page fetches that are new: `fleet.py` at boot (listed in `ENGINE_MODULES` in `app.js`); `gentwo.py` and `charts_two.py` are lazy packs (see "Lazy content packs"); `pars.py` changed.
- Tests: `tests/test_fleet.py` (engine, charts, flow, saves, practice), `tests/test_fleet_browser.py` (both pages, 360 px).

## Desktop boot
- `pc.html` is generated: `python3 games/dead-reckoning/tools/build_pc.py` (this game only; the shared all-games generator is not run from here). The chart is the stage; the plan or the passage is the side column; Charts, Achievements, Captain's log, What's New, Settings and About are windows; three icons (Charts, Achievements, Settings) and the Menu hold the toolbar. `pc.js` is the Desktop tutorial. Same engine, same save.

## Lazy content packs (TODO LZ-5 pilot, 2026-10-12)
- `modules.json` lists nine `python` packs (shared loader `shared/lazy-packs.js`, Python side `shared/lazy_packs.py`; `planning/LAZY-LOAD-REPORT.md`): `chapter-wind`, `chapter-fixes`, `chapter-fog`, `chapter-tides`, `chapter-compass` and `chapter-ships` (one per chapter file, chapters 2 to 7), `practice` (`genmake.py`, the practice and daily chart generator) and `two-ships` (`gentwo.py`, needs `practice`), plus `soundings` (`soundings.py`, the soundings engine, not used by any chart yet). **Core, eager:** chapter 1 (`charts_open.py`), the generated index `charts_index.py`, `gen.py` (share codes, ids, constants only), `fleet.py`, `daily.py`, `pars.py`, the engine, render and state. `pars.py` and `fleet.py` stay core on purpose (pars is keyed by chart id with no chart body; fleet is imported by state, progress, render and game, and splitting its 6 KB of sail code was not worth the risk).
- **The index rule.** The chooser, progress totals, achievements, save cleaning (hazard ids) and "Next chart" read `charts_index.py` (chart ids, names, hazard ids), generated by `python3 tools/build_charts_index.py` (rerun it whenever a chart is added, renamed or given a hazard; a test fails when it is stale; add a new chapter to `CHAPTER_MODULES` there, `_DEFS` in `charts.py` and `modules.json`). `charts.CHAPTERS[i]["charts"]` holds `{id, name}` stubs until the chapter is loaded, then the full dicts; `charts.get_chart` loads a chapter if its module is on the page and returns None otherwise; `charts.packs_for(chart_id)` names the packs a chart needs. `gen.py` forwards unknown names to `genmake` (`gen.make_chart`, `gen.plan_route`, ... still work; `gen.ready()` says whether the pack is on the page).
- **Flow.** `app.js` asks the engine `needs(request)` (a pure function; `start`, `practice`, `start_daily`, `next_chart` and the first `open`), `NoyvjPacks.requires` fetches what is missing behind the loading card, then the request is sent (`withPacks` / `sendWithPacks`, also passed to `daily.js`). "Not now" or a failure shows a toast and changes nothing. A request that arrives without its pack (engine level) declines with a plain note and leaves the run alone. The chooser prints "Loads when opened (about N KB)." under an unloaded chapter.
- **Saves.** `get_state` adds `packs_used` (ids loaded on this page, plus any a loaded save named that did not arrive; only ever added to). `load_state` applies the records at once from the index, then fetches the packs the save names and the one its run is on (so an old save without `packs_used` still works) through `lazy_packs.require` (the loader's soft mode, never raises) and adopts the run when they arrive; `load_settled()` lets the page wait for that before its first screen. If a pack cannot load the saved run and pack ids are kept (`_held`) and written back by the next `get_state` unchanged, and the player gets a plain note. A player who starts playing before the late load finishes keeps what they started. The captain's log shows a one-line placeholder for a tried chart whose chapter is not loaded.
- **Precache.** The pack files are not in `sw.js` `PRECACHE_URLS` (they are cached on first use and by "Download for offline" through the offline manifest's `pack` marks); `charts_index.py` is. CPython (tests, tools) imports every chapter at once through the same `ensure_chapter`; `DR_LAZY=1` makes it lazy like the page (used by `tests/test_lazy_packs.py`, which also covers modules.json validity, boot with every pack missing and each mode with its pack present). `tests/test_lazy_packs_browser.py` checks the network behaviour in a real browser.
- **Left for later.** Splitting `fleet.py`'s sail code, a "Packs" list in Settings, prefetching the next chapter quietly while the player finishes the current one.

## Not built / deferred
- Three ships (the plan says two to three; only two are built). Depth soundings in play (the engine exists, see Watch-by-watch; nothing on the page uses it yet). A drag dial for headings (numeric steppers and quick turns only). Celestial navigation (never planned, FOR-YOU Dr3).
- Hub registration (M-5b-12) is deliberately not done: title card, `sw.js`, `offline-manifest.json`, `game-*.json`, share cards, root CLAUDE.md row, dev logs, the generated meta and JSON-LD blocks in `index.html`, `scripts/perf-budget.json`, `shared/site-settings.js` and the hub smoke tests.

- **Seed system (Z-1e, 2026-10-12).** Dead Reckoning keeps its own code format as the accepted seed system (not `shared/seed.py`): a practice chart is a pure function of `(difficulty 1-5, seed < 36^6)`, shared as `DR<d>-<SEED>` (seed in base 36), and a daily chart comes from the date text alone (`daily.py`). `app.js` only uses `Math.random` to pick a NEW practice seed (exempt in `shared/tests/test_runtime_random_use.py`).

## Design specs (LA-13)

Written 2026-10-22 (LA-13 design pass). Steps: `local-ai/incoming/dead-reckoning-design.txt`. Standing rules hold for every
item: nothing timed, nothing lost, no luck needed for 100%, no audio files, saves load unchanged.

### Shared board zoom (used by R4-DEPC-2 and R4-DEMO-2; the same code is in Logic Gates and Hull Repair NOTES.md)
- **Where the transform lives: the SVG's own `viewBox`.** Not a CSS transform on a wrapper and not a change to `render.py`.
  The engine's markup, `tests/golden/`, `chartXY` and `onChartTap` stay exactly as they are: `getScreenCTM()` already
  includes the viewBox, so a tap on a zoomed chart still converts to the right nautical miles. The holder `#chart-holder`
  is never replaced, so the listeners live on it; the SVG inside it is replaced when the engine's markup changes, and
  `renderChart()` calls `chartZoom.apply()` at its end, which re-applies the zoom to the new SVG (the untouched viewBox
  is kept in `data-base-view-box` so a zoom never compounds).
- **Numbers:** zoom 1 (whole chart) to 6. Wheel step x1.25 / x0.8 about the pointer; keys and buttons the same step
  about the centre. A drag pans only when zoomed and only after 6 px (a shorter press stays a tap). The view is clamped
  so the chart always fills the box. A new chart (`view.chart.id` changes) fits back to 1. Printing fits first.
- **Wheel:** on the Classic page (index.html) the page scrolls, so the wheel zooms only with Ctrl or Cmd held; on the
  Desktop page (`<html data-layout="pc">`, the chart window) the plain wheel zooms.
- **Mouse drag** pans; holding R keeps its meaning (measure, R4-DEPC-5): `blockPan` returns `measure.held`.
  The click that ends a pan or a pinch is swallowed, so it never sets the ruler point.
- **Touch (R4-DEMO-2):** two fingers pinch and pan together through `touchstart`/`touchmove` (the touchmove listener is
  not passive and calls `preventDefault` only while two fingers are down, so the browser neither scrolls nor zooms the
  page for that gesture; this works at zoom 1 too). One finger pans when zoomed (pointer events). CSS: the SVG has
  `touch-action: pan-x pan-y` at zoom 1 (one finger still scrolls the page) and `touch-action: none` when the holder has
  the class `zoomed`. Double-tap (dblclick) on a zoomed chart fits it. Check once on a real phone; the + button and the
  0 key always work.
- **UI (step 2):** a bar under the chart `#chart-zoom-bar`: `#zoom-out-button` (minus), `#zoom-in-button` (plus),
  `#zoom-fit-button` ("Fit"), and the scale bar `#chart-scale` = `#chart-scale-bar` (a line whose width in pixels is
  one round distance) plus `#chart-scale-text` ("2 nm"); `#zoom-level` (sr-only, aria-live) says "Zoom 2.0x". Keys
  (focus not in a field or on a button, any phase): `+` or `=` zoom in, `-` zoom out, `0` fit (the recentre key;
  R is taken by measure). The scale uses the steps 0.1 0.25 0.5 1 2 5 10 20 50 nm: the largest whose line is at most
  120 px. Pixels per nm = `svg.getScreenCTM().a * view.frame.s`.
- **Saves:** none. The zoom is a view setting of this page visit; nothing is stored.
- **Must not break:** `test_render.py` and the golden SVGs (Python untouched), `chartXY`/`onChartTap` (unchanged),
  R-drag measure, leg swipes (`swipe-legs.js` is on the leg list, not the chart), the playback (it edits points inside
  the SVG; the viewBox is not touched by it), the Desktop chart window (`pc.css` sizes the holder; the SVG keeps its size).
- **Tests:** `tests/test_chart_zoom_browser.py` (NEW): keys zoom and fit; Ctrl+wheel zooms 1.25 about the pointer; a
  drag on a zoomed chart pans and does not open the ruler; adding a leg (a redraw) keeps the zoom; the bar's buttons and
  scale text; a synthetic two-finger pinch reaches zoom 3 and the SVG's touch-action becomes none.

The code (step 1 copies it verbatim into app.js, directly above `function renderChart()`; tested on a stand-alone page
on 2026-10-22: wheel about the pointer, drag pan with the click swallowed, redraw keeps the zoom, dblclick fits,
synthetic two-finger TouchEvents from 80 px to 240 px apart give zoom 3 with every touchmove prevented):

```js
  // ---- board zoom and pan (LA-13 shared design). Only the SVG's viewBox changes: the engine's markup, the
  // getScreenCTM tap maths and every test that reads the SVG stay as they are. The zoom survives a redraw
  // because apply() runs again after every innerHTML replacement; nothing is saved. One pointer (mouse, or a
  // finger on a zoomed board) pans after 6 px; two fingers pinch through touch events, whose preventDefault
  // stops the browser's own scroll or zoom for that gesture only.
  function makeBoardZoom(holder, opts) {
    var MAX = opts.max || 6;
    var z = 1, cx = null, cy = null, pointers = 0, pinch = null, drag = null, gestured = false;
    function svg() { return holder.querySelector("svg"); }
    function base(s) {
      if (!s.dataset.baseViewBox) s.dataset.baseViewBox = s.getAttribute("viewBox");
      var b = s.dataset.baseViewBox.split(/[\s,]+/).map(Number);
      return { x: b[0], y: b[1], w: b[2], h: b[3] };
    }
    function apply() {
      var s = svg();
      if (!s || !(s.dataset.baseViewBox || s.getAttribute("viewBox"))) return;
      var b = base(s), w = b.w / z, h = b.h / z;
      if (cx === null) { cx = b.x + b.w / 2; cy = b.y + b.h / 2; }
      cx = Math.min(Math.max(cx, b.x + w / 2), b.x + b.w - w / 2);
      cy = Math.min(Math.max(cy, b.y + h / 2), b.y + b.h - h / 2);
      s.setAttribute("viewBox", [cx - w / 2, cy - h / 2, w, h].map(function (v) { return Math.round(v * 1000) / 1000; }).join(" "));
      holder.classList.toggle("zoomed", z > 1.001);
      if (opts.onChange) opts.onChange(z);
    }
    function toUser(clientX, clientY) {
      var s = svg(), m = s && s.getScreenCTM();
      if (!m) return null;
      var p = s.createSVGPoint();
      p.x = clientX;
      p.y = clientY;
      return p.matrixTransform(m.inverse());
    }
    function zoomTo(nz, clientX, clientY) {
      if (!svg()) return;
      nz = Math.min(Math.max(nz, 1), MAX);
      if (cx === null) apply();
      var p = clientX === undefined ? null : toUser(clientX, clientY);
      if (p) { cx = p.x + (cx - p.x) * z / nz; cy = p.y + (cy - p.y) * z / nz; }
      z = nz;
      apply();
    }
    function panBy(dxPx, dyPx) {
      var s = svg(), m = s && s.getScreenCTM();
      if (!m || z <= 1.001) return;
      cx -= dxPx / m.a;
      cy -= dyPx / m.d;
      apply();
    }
    function fit() { z = 1; cx = null; apply(); }
    var swallowClick = false;   // set when a pan or a pinch ends: the click that follows must not also tap the board
    function swallowNextClick() { gestured = false; swallowClick = true; }
    holder.addEventListener("click", function (ev) {
      if (!swallowClick) return;
      swallowClick = false;
      ev.stopImmediatePropagation();
      ev.preventDefault();
    }, true);
    holder.addEventListener("pointerdown", function (e) {
      swallowClick = false;   // a new press: a gesture that ended without a click leaves nothing behind
      if (e.pointerType === "mouse" && e.button !== 0) return;
      pointers += 1;
      drag = pointers === 1 && !(opts.blockPan && opts.blockPan(e)) ? { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false } : null;
    });
    holder.addEventListener("pointermove", function (e) {
      if (!drag || drag.id !== e.pointerId || pinch || z <= 1.001) return;
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.moved && Math.abs(dx) + Math.abs(dy) < 6) return;
      if (!drag.moved) {
        drag.moved = true;
        gestured = true;
        try { holder.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events have no active pointer */ }
      }
      panBy(dx, dy);
      drag.x = e.clientX;
      drag.y = e.clientY;
    });
    function pointerEnd(e) {
      pointers = Math.max(0, pointers - 1);
      if (drag && drag.id === e.pointerId) drag = null;
      if (!pointers && !pinch && gestured) swallowNextClick();
    }
    holder.addEventListener("pointerup", pointerEnd);
    holder.addEventListener("pointercancel", pointerEnd);
    function two(e) {
      var a = e.touches[0], b = e.touches[1];
      return { d: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY) || 1, m: { x: (a.clientX + b.clientX) / 2, y: (a.clientY + b.clientY) / 2 } };
    }
    holder.addEventListener("touchstart", function (e) {
      if (e.touches.length !== 2) return;
      var t = two(e);
      pinch = { d: t.d, z: z, m: t.m, m0: t.m, on: false };
      drag = null;
      if (opts.onPinchStart) opts.onPinchStart();   // the game drops whatever the first finger had started
    }, { passive: true });
    holder.addEventListener("touchmove", function (e) {
      if (!pinch || e.touches.length !== 2) return;
      e.preventDefault();   // two fingers: no page scroll or browser zoom while they are down
      var t = two(e);
      if (!pinch.on && Math.abs(t.d - pinch.d) < 12 && Math.hypot(t.m.x - pinch.m0.x, t.m.y - pinch.m0.y) < 12) return;   // still a two-finger tap
      pinch.on = true;
      zoomTo(pinch.z * t.d / pinch.d, t.m.x, t.m.y);
      panBy(t.m.x - pinch.m.x, t.m.y - pinch.m.y);
      pinch.m = t.m;
      gestured = true;
    }, { passive: false });
    function touchEnd(e) {
      if (e.touches.length < 2) pinch = null;
      if (!e.touches.length && gestured) swallowNextClick();
    }
    holder.addEventListener("touchend", touchEnd);
    holder.addEventListener("touchcancel", touchEnd);
    holder.addEventListener("wheel", function (e) {
      if (!svg() || (opts.wheelNeedsCtrl && opts.wheelNeedsCtrl() && !e.ctrlKey && !e.metaKey)) return;
      e.preventDefault();
      zoomTo(z * (e.deltaY < 0 ? 1.25 : 0.8), e.clientX, e.clientY);
    }, { passive: false });
    if (!opts.noDblclick) holder.addEventListener("dblclick", function (e) { if (z > 1.001) { e.preventDefault(); fit(); } });
    window.addEventListener("beforeprint", fit);
    return {
      apply: apply, fit: fit, panBy: panBy,
      zoomBy: function (f) { zoomTo(z * f); },
      level: function () { return z; },
    };
  }
```

Dead Reckoning's own wiring (step 1): `var chartZoom = null;` next to `var measure`; in `wire()` directly after
`$("chart-holder").addEventListener("click", onChartTap);`:

```js
    chartZoom = makeBoardZoom($("chart-holder"), {
      wheelNeedsCtrl: function () { return document.documentElement.getAttribute("data-layout") !== "pc"; },
      blockPan: function () { return measure.held; },
      onChange: function () { if (typeof updateScale === "function") updateScale(); },
    });
```

At the end of `renderChart()`: `if (holder.dataset.chartId !== view.chart.id) { holder.dataset.chartId = view.chart.id; chartZoom.fit(); } else { chartZoom.apply(); }`.
In `onKey`, before `if (view.phase === "plan")`: `if (key === "+" || key === "=") { e.preventDefault(); chartZoom.zoomBy(1.25); return; }`,
the same for `"-"` with 0.8, and `"0"` calls `chartZoom.fit()`.

The zoom bar's markup (index.html, directly after `<div id="chart-holder"></div>`) and CSS (style.css, after the `.dr-chart` rule):

```html
      <div id="chart-zoom-bar" class="chart-zoom-bar"><button id="zoom-out-button" type="button" aria-label="Zoom out">&minus;</button><button id="zoom-in-button" type="button" aria-label="Zoom in">+</button><button id="zoom-fit-button" type="button">Fit</button><span id="chart-scale" class="chart-scale" aria-hidden="true"><span id="chart-scale-bar" class="chart-scale-bar"></span> <span id="chart-scale-text"></span></span><span id="zoom-level" class="sr-only" aria-live="polite"></span></div>
```

```css
.chart-zoom-bar { display: flex; gap: 0.4rem; align-items: center; margin-top: 0.4rem; line-height: normal; }
.chart-scale-bar { display: inline-block; height: 0; border-bottom: 2px solid var(--text); vertical-align: middle; }
```

The step that adds the bar also adds `updateScale()` (app.js, directly below `renderChart`):

```js
  var SCALE_STEPS = [0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 50];
  function updateScale() {
    var svg = $("dr-chart"), m = svg && svg.getScreenCTM();
    if (!m || !view || !view.frame || !chartZoom) return;
    var pxPerNm = m.a * view.frame.s, nm = SCALE_STEPS[0];
    SCALE_STEPS.forEach(function (v) { if (v * pxPerNm <= 120) nm = v; });
    $("chart-scale-bar").style.width = Math.round(nm * pxPerNm) + "px";
    setText($("chart-scale-text"), nm + " nm");
    setText($("zoom-level"), "Zoom " + chartZoom.level().toFixed(1) + "x");
    $("zoom-out-button").disabled = chartZoom.level() <= 1.001;
    $("zoom-fit-button").disabled = chartZoom.level() <= 1.001;
    $("zoom-in-button").disabled = chartZoom.level() >= 5.999;
  }
```

### R4-DEPC-4 (right-click menu) and R4-DEMO-3 (long-press fix mark): not designed
What a "fix mark" or a "waypoint" is belongs to the owner (see the LA-13 report). Once answered, the menu is small:
`contextmenu` on `#chart-holder` uses `chartXY`, and the long-press must not use a timer (use a press that does not
move 6 px and lasts until pointerup with `e.pointerType === "touch"` and a second confirm tap, or skip long-press).

### R4-DEPC-7, R4-DEMO-6, R4-DEMO-8, R4-DEMO-9 (alternate layouts): not designed in this pass
They need the shared phone-layout decision (bottom sheet versus the existing sticky dock) asked in the LA-13 report.

## Owner decisions (answered 2026-12-23)

The owner answered these on the ideas sheet; "yes" means the recommended answer is accepted.

- **La54** Dead Reckoning: "fix marks" and "waypoints" (R4-DEPC-4, R4-DEMO-3). What should these be?
  Decision: a fix mark is a pencil cross you put on the chart as a note (at most 5 per chart, not scored, cleared on a new chart, not saved), and "Add a waypoint" sets the ruler point there. Say yes and Claude writes the steps.

## FY-D4 Replay (shared replay format, first adopter after Signal)

- **Files.** `dr_replay.py` (the schema, `to_request`, the sandbox, `replay_run`), `game.py` (`replay_run(text, viewer_today)` and `replay_needs(text)` forwarders), `replay-panel.js` (recorder + panel, built from JS; `index.html` holds only the empty `#replay-panel` and `#replay-toggle-button`), `../../shared/replay.js` / `replay.py` (written into Pyodide by the boot list in `app.js`), `pc-config.json` (a Replay window and a Records menu entry). `app.js` has two one-line hooks: `DeadReckoningReplay.note(request, before, after)` in `send()` and `.attach(pyodide, withPacks)` after the engine exists.
- **Record.** `{v, game, seed, mode, inputs, result}`; the seed is the chart id (`open-01`, `practice-3-1k9x2`, `practice-3t-...`, `daily-YYYY-MM-DD`), the mode is `plan` or `watch`. Actions (the order is part of the code format, append only): add_leg, add_named, add_wait, nudge_heading/speed/hours, remove_leg, undo, clear, allow, helper, point, clear_point, sail, set_mode, take_fix, anchor, select_ship. Speeds and hours are half-units (x2), a nudge `d` is the delta plus 1000, a ruler point is in tenths, a fix is the index into that step's readings. `use_par` / `show_par` are deliberately NOT in the schema: a code can never reach the par plan, and a run that used it is not recorded.
- **Sandbox.** `_sandbox` saves and restores `meta, run, point, today, note, _carry_note, history, _held` around the replay (also on an exception), and gives every viewer the same fresh meta (helpers unlocked), so a replay never changes a star, a daily day, a streak-free record or an achievement and looks the same for everyone. The player's `get_state()` is identical before and after (tested).
- **Daily rule (as Signal).** A future daily, a daily before the first chart, and TODAY's daily while the viewer has not finished it are refused ("future" / "today"), so a code is not a peek at an unfinished daily. Campaign and practice charts replay for anyone (their solutions are reachable by playing anyway); frames carry the chart, plan and reveal text only, and the reveal only on the final sail frame.
- **Recorder.** An engine request counts when the view signature changed (a no-op is not recorded). A record starts on start / practice / daily / next chart / reset; a page that opens on a saved single-ship Plan-mode plan rebuilds its record from the view. A resumed Watch-by-watch or two-ship plan, a par-plan run, an unencodable move or more than 120 moves switch recording off for that chart and the panel says why. The finished run is the ONE per-device slot `dead-reckoning:last-run` (validated on read, never in the save, not part of `get_state`).
- **Panel.** This run / last sailed run / pasted code, Copy code, Play-Pause-Step-Back, 0.5x-4x speeds, a scrubber (labelled, 44px), Space and arrows. The panel never calls `send()` or persists, pauses on close and tab hide, and does not auto-play when reduced motion is on (`data-reduced-motion` or the OS setting). The result a code claims is never trusted: the game recomputes it.
- **Not done.** Station Medic still has no replay adoption (its next step: the same pattern, a schema over its shift actions). The Daily Chart hub item could later offer the replay of a finished daily.

