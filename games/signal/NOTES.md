# Signal: notes

## Design specs (LA-13)

Written 2026-10-22 (LA-13 design pass). Steps: `local-ai/incoming/signal-design.txt`. Standing rules hold for every
item: nothing timed, nothing lost, no luck needed for 100%, no audio files, saves load unchanged.

### R4-PU-4: distress calls (each solve locates a lost probe; clearing a sector opens the next)
- **Rule:** every won puzzle locates one lost probe: a won daily or archive day and every practice win, the same count
  the stats panel already shows as `total_solved`. Archive and practice count here because this is not a streak (the
  "archive and practice never touch streaks" rule is about streaks only); a lost or given-up puzzle locates nothing and
  takes nothing away.
- **Numbers:** 8 sectors of 6 probes (48 in all). Sector 1 is open from the start; sector N+1 opens when sector N has all
  6. After 48 the map is complete and further solves are only counted ("Further solves: N"). Nothing is gated: every
  puzzle stays playable whatever the map shows.
- **Saves: none new.** The map is a pure function of the solve count, which is already derived from `days` and
  `practice_stats`. Old saves show their progress at once and load unchanged; the frozen daily puzzles are untouched.
- **Luck:** none; practice is endless and deterministic, so 48 is always reachable.
- **Engine (signal_records.py, at the end of the file):**

```python
CALL_SECTORS = 8
CALL_PROBES = 6


def solved_count():
    """Every won puzzle: won daily and archive days plus practice wins (the stats panel's total_solved)."""
    days = sum(1 for rec in runstate.S["days"].values() if rec["result"] == "won")
    return days + sum(runstate.S["practice_stats"][m]["won"] for m in PRESET_ORDER)


def distress_calls(total):
    """R4-PU-4: each solved puzzle locates one lost probe; six probes clear a sector and the next one opens.
    A pure function of the solve count, so nothing new is saved."""
    total = max(0, int(total))
    cap = CALL_SECTORS * CALL_PROBES
    found = min(total, cap)
    sectors = []
    for i in range(CALL_SECTORS):
        located = max(0, min(CALL_PROBES, found - i * CALL_PROBES))
        sectors.append({"number": i + 1, "located": located, "of": CALL_PROBES,
                        "cleared": located == CALL_PROBES, "open": i * CALL_PROBES <= found})
    if found >= cap:
        line = "Every distress call answered: all %d probes found. Further solves: %d." % (cap, total - cap)
    else:
        line = "Sector %d: %d of %d probes located." % (found // CALL_PROBES + 1, found % CALL_PROBES, CALL_PROBES)
    return {"sectors": sectors, "found": found, "total": cap, "extra": total - found, "line": line}
```

  `signal_actions._action_stats`: replace its two counting loops with `total_solved = solved_count()` (import it from
  `signal_records`); the answer stays the same (`test_stats_and_achievements.py::test_quiet_streak_counts_all_wins`).
  `signal_session._view`: add `"calls": distress_calls(solved_count()),` directly after the `"ach": {...}` line, and add
  `distress_calls, solved_count` to the `from signal_records import ...` line.
- **Engine tests, NEW file `tests/test_distress_calls.py`:**

```python
"""LA-13 / R4-PU-4: distress calls, a pure function of the solve count."""
import signal_records


def test_a_new_player_has_sector_one_open_and_nothing_found():
    calls = signal_records.distress_calls(0)
    assert calls["line"] == "Sector 1: 0 of 6 probes located."
    assert [s["open"] for s in calls["sectors"]] == [True] + [False] * 7
    assert calls["found"] == 0 and calls["total"] == 48 and calls["extra"] == 0


def test_six_solves_clear_sector_one_and_open_sector_two():
    calls = signal_records.distress_calls(6)
    assert calls["sectors"][0]["cleared"] is True and calls["sectors"][1]["open"] is True
    assert calls["sectors"][2]["open"] is False
    assert calls["line"] == "Sector 2: 0 of 6 probes located."
    assert signal_records.distress_calls(9)["sectors"][1]["located"] == 3


def test_the_map_completes_at_48_and_keeps_counting():
    calls = signal_records.distress_calls(50)
    assert all(s["cleared"] for s in calls["sectors"]) and calls["found"] == 48 and calls["extra"] == 2
    assert calls["line"] == "Every distress call answered: all 48 probes found. Further solves: 2."
    assert signal_records.distress_calls(-3) == signal_records.distress_calls(0)


def test_a_win_locates_a_probe_and_a_loss_does_not(g):
    g.call("boot")
    assert g.call("view")["view"]["calls"]["found"] == 0
    g.call("practice", mode="easy")
    assert g.win_current(pings=1)["view"]["calls"]["found"] == 1
    g.call("practice", mode="easy")
    assert g.lose_current()["view"]["calls"]["found"] == 1
    assert g.call("stats")["total_solved"] == 1
```
- **Page:** a toolbar button `#calls-toggle-button` ("📡 Distress calls", after `#achievements-toggle-button`) opens
  `#calls-panel` (after `#stats-panel`):

```html
    <div id="calls-panel" class="section" hidden>
      <h2 class="panel-heading">Distress calls</h2>
      <p class="panel-note">Every puzzle you solve (daily, archive or practice) locates one lost probe. Six probes clear a sector and open the next.</p>
      <p id="calls-line" class="panel-note" aria-live="polite">The receiver is warming up.</p>
      <ol id="calls-list" class="calls-list"></ol>
    </div>
```

  Each sector is one `<li class="call-sector">`: `<strong>Sector N</strong>`, six probe marks `◉` (found) or `○`
  (silent) in an `aria-hidden` span, and a visible count text "4/6", or "opens after sector N-1" for a closed sector
  (state by shape and words, never colour alone). In the result panel, after `#result-detail`, a line
  `<p id="result-calls" class="panel-note" hidden></p>` shows "Each solve locates a lost probe. " + `calls.line` after a win.
  The page code (app-2-render.js, directly above `function render()`):

```js
  // ---- distress calls (R4-PU-4): every solve locates one lost probe; the engine sends view.calls --------------
  function renderCalls() {
    var calls = A.view && A.view.calls;
    if (!calls) return;
    $("calls-line").textContent = calls.line;
    var list = $("calls-list");
    list.textContent = "";
    calls.sectors.forEach(function (s) {
      var li = el("li", "call-sector" + (s.cleared ? " cleared" : "") + (s.open ? "" : " closed"));
      li.appendChild(el("strong", "", "Sector " + s.number));
      var marks = el("span", "call-probes", "");
      marks.setAttribute("aria-hidden", "true");
      for (var i = 0; i < s.of; i++) marks.appendChild(el("span", i < s.located ? "probe found" : "probe", i < s.located ? "◉" : "○"));
      li.appendChild(marks);
      li.appendChild(el("span", "call-count", s.open ? s.located + "/" + s.of : "opens after sector " + (s.number - 1)));
      list.appendChild(li);
    });
  }
```

  In `renderResult()`, directly after `$("result-detail").textContent = detail;`:
  `var callsLine = $("result-calls"); callsLine.hidden = !(res.won && A.view.calls); callsLine.textContent = res.won && A.view.calls ? "Each solve locates a lost probe. " + A.view.calls.line : "";`
  (and `$("result-calls").hidden = true;` is not needed when the panel is hidden). In `render()` add `renderCalls();` after
  `renderResult();`. Export: `A.renderCalls = renderCalls;` on the line that sets `A.render = render;`.
  app.js `wire()`, directly after the achievements toggle listener:

```js
    $("calls-toggle-button").addEventListener("click", function () {
      var panel = $("calls-panel");
      panel.hidden = !panel.hidden;
      if (!panel.hidden) { startEngine(); A.renderCalls(); }
    });
```

  index.html KeyboardShortcuts `panels`: `{ toggle: "calls-toggle-button", panel: "calls-panel" },` after the achievements
  entry. Desktop (later step): `["calls-panel", "calls-toggle-button", "Distress calls"]` in `pc-config.json` `windows`
  after the achievements window, and `["calls-toggle-button", "📡"]` in `toolbar.icons`; then regenerate `pc.html`.
  CSS (style.css, end): `.calls-list { list-style: none; padding: 0; margin: 0.4rem 0; display: grid; gap: 0.3rem; }`,
  `.call-sector { display: flex; gap: 0.6rem; align-items: center; flex-wrap: wrap; }`,
  `.call-sector.closed { opacity: 0.65; }`, `.call-probes { letter-spacing: 0.2em; }`, `.call-probes .found { font-weight: 700; }`.
- **Authored content:** none beyond the plain sector numbers. Sector names (for example after real probes) would be
  owner content and are left out; the numbers work without them.
- **Must not break:** the frozen daily puzzles and `SEED_VERSION`, streaks (unchanged), `total_solved` in the stats
  answer, the share text (no change), `test_file_sizes.py` (index.html grows by about 10 lines), `test_module_list.py`
  (no new module), the queued-tap boot (the panel shows "warming up" until the engine view arrives).
- **Tests:** engine as above; browser `tests/test_distress_calls_browser.py` (NEW): open the panel, wait for
  `window.SignalPage.engineReady`, 8 sectors listed, the line reads "Sector 1: 0 of 6 probes located.", sector 2's count
  reads "opens after sector 1", `#result-calls` hidden, no page errors.

## Owner decisions (answered 2026-12-23)

The owner answered these on the ideas sheet; "yes" means the recommended answer is accepted.

- **La27** Signal: "hold Space" for the ping reach rings (R4-SIPC-5) clashes with Space, which already marks a tile. Which key instead? (Held Shift is already the distance ruler on the Desktop page.)
  Decision: G, for "guide". Say yes and the local AI can build it with the rings drawn only from your own pings.
- **La58** Signal: distress-call map (R4-PU-4). Should archive and practice solves count toward the map, and should its eight sectors get names?
  Decision: yes, every solve counts (it is not a streak), and plain sector numbers, no names.
- **Si1** Signal: the hold-to-aim bubble (R4-SIMO-1) shows the tile name and what is already known there; a real "ping preview" would be a free ping, which Signal never allows. Is the bubble enough?
  Decision: yes. Say "no" if you want a different kind of preview.

## Challenge links (Z-2, 2026-12-24)

`shared/challenge.js` (the pilot use of it). The link is `index.html?challenge=<seed>&beat=<pings>[&c=<code>]#play`; the seed is a practice code or `YYYY-MM-DD:easy|hard` (the server pattern is `register_game("signal", ...)` in `app/challenges.py`, lower is better). `app.js` exports `A.challengeNote`, which `applyResponse` calls: after every `boot` it re-opens the challenged puzzle (asking first if an unfinished practice puzzle would be dropped), and it hands each finished result to `dare.result()`. The banner is `#challenge-banner`, the offer and outcome live in `#challenge-slot` inside the result card. Only winning runs can be sent. Nothing is stored or sent unless the player ticks the box or presses "Send my result". Tests: `tests/test_challenge_browser.py`.

## Timings (recorded 2026-09-27; desktop Chrome-based browser pane on the dev machine; NOT measured on a phone)
| What | Result |
|------|--------|
| Static shell ready (DOMContentLoaded) | ~0.01-0.03 s |
| First paint | not measurable in this embedded browser (no paint entries) |
| Engine ready, **cold** (very first visit, nothing cached; one run) | ~4.4 s from navigation start (Pyodide finished at ~4.3 s) |
| Engine ready, **warm** (Pyodide in the service-worker/HTTP cache) | ~0.82-1.0 s, five runs |
| First ping, warm, tapped before ready (queued) | applied at ~0.82 s |
| Pyodide files in `sw.js` cache-first cache | verified: `pyodide.js`, `pyodide-lock.json`, `pyodide.asm.js`, `pyodide.asm.wasm`, `python_stdlib.zip` all present after one visit |
| Generation in Pyodide, avg / p95 / max | Easy 10 / 12 / 12 ms (n=30); Hard 55 / 98 / 166 ms (n=30); Wide 98 / 274 / 274 ms (n=8); Big Sky 334 / 783 / 783 ms (n=5) |
| Generation, CPython 3.9 (pytest), 365 dailies | Easy avg 7 ms max 13 ms; Hard avg 35 ms p95 63 ms max 130 ms; Wide avg 125 ms max 680 ms (n=60); Big Sky avg 0.58 s max 5.1 s (n=25, sample 200; presets now use sample 100) |
| UI round trip for "New puzzle", 4 runs each | Wide 68-143 ms, Big Sky 158-774 ms, Hard ~30 ms, Easy ~10 ms |

The plan's reopen criterion for the JS-port decision is "warm time to first ping worse than ~3 s on a mid-range phone". Desktop warm is ~0.9 s; a phone is unmeasured, so **that check is still open**. Cold first visit is the honest weak spot (~4-5 s on desktop before the first ping works; the board is usable meanwhile and taps queue).

The service worker is stale-while-revalidate, so a new `game.py` reaches a returning player one visit late.

## Moved from CLAUDE.md (2026-12-25)

## Replay (Z-14, 2026-12-23)

A replay is the SEED plus the player's ACCEPTED REQUESTS, never state (format, caps and code: `shared/replay.py` docstring, `shared/replay.js`). For Signal: `{v:1, game:"signal", seed: "2026-10-05" (a daily or archive date) or "P-E4K7Q2" (a practice code), mode, inputs: [ping/mark {r,c}, clear_marks, commit, give_up], result}`; the share code looks like `REPLAY-SIGNAL-XXXXX-...-CCCC` (about 70 to 200 characters). The engine is deterministic for a seed, so the inputs rebuild every board step by step.

- **Recording.** `app-3-engine.js` `applyResponse` calls `A.replayNote(resp, req)`; only requests with `resp.ok` are kept (a repeated ping or an outer-ring mark is refused by the engine and so never recorded). The record lives in memory; when a puzzle ends the finished run is written to the per-device slot `localStorage["signal:last-run"]` (validated again on read, never in the save). A resumed puzzle is rebuilt from the view (pings in order, then markers).
- **Watching.** Replay panel (toolbar button, Desktop Menu > Records, or "Watch replay" on a result card): this run, the last finished run, or a pasted code. The page calls `replay_run(json)` once, gets every frame, then Play/Pause/Step/Back, 1x/2x/4x/8x, a scrubber and keys (Space, left and right arrows) only move through the frames; a plain `setTimeout` chain, cleared on pause, at the end, on close and when the tab hides. With reduced motion on, a replay never starts by itself. A replay never calls `applyResponse`, `persistState` or `send`, so it cannot change the save, stats or streak and cannot submit or report anything.
- **Safety.** The record is validated twice (`NoyvjReplay.decode/validate`, then `shared/replay.py` inside `replay_run`); anything unknown rejects the whole record. A date in the future, a date before launch, a practice code that disagrees with its mode, and TODAY's daily until the viewer has finished it themselves are refused (a crafted code with give_up must not be a free peek at an unfinished answer).
- **Bug reproduction (no backend).** A player who hits a problem opens Replay > "Copy code for this run" (works mid-puzzle too) and pastes the `REPLAY-SIGNAL-...` code into the bug report text. An admin opens Signal on their own device, Replay > paste > "Watch code": the same puzzle and moves play back read-only (the code carries the puzzle seed and moves, no name, account or text). A past day or practice code reproduces exactly; the admin's own save is untouched. If an engine change makes a move no longer apply, that step shows as "Skipped" and the rest still plays. Changing the generator needs the usual `SEED_VERSION` bump, which also changes what old codes show.
- **Tests.** `tests/test_replay.py` (fixture days, practice presets, every step equals what the player saw, sandbox restore, refusals), `tests/test_replay_schema.py`, `tests/test_replay_browser.py` (recorder, panel, keyboard, pasted code, Desktop window, 360px); the shared format is in `shared/tests/test_replay.py` and `test_replay_browser.py`.

## Desktop boot (PC version, 2026-10-07)

`games/signal/pc.html` is the Desktop boot: the same `game.py`, `app.js`, saves and `game_id` as the Classic page, in a full-window layout for wide windows with a mouse. **Never edit it by hand**: it is generated from `index.html` plus `pc-config.json` by `scripts/generate-pc-pages.py` (a test fails if it is stale). No rule, state or save change, and `game.py` and `app.js` are untouched. The only Classic edits are the `shared/layout-pref.js` tag and `GameTutorial.init(window.SIGNAL_PC_TUTORIAL_STEPS || SIGNAL_TUTORIAL_STEPS, ...)`. The static first paint and queued early taps behave exactly as in Classic (verified live: a tap made before the engine is ready is queued and replayed).

- **Layout.** Top bar: back link, title, four icon buttons (Archive, Stats, Achievements, Settings) and the Menu (also opened by Esc). Under it, readout chips mirroring `#session-line` (puzzle), `#pings-text`, `#par-text` and `#marks-text` (the originals move into a hidden holder and keep updating). The stage is the board, the largest square that fits the window height (`pc.css` uses a size container, so Easy/Hard 9x9, Wide 13x13 and Big Sky 15x15 all keep square tiles), with the mode tabs (Easy / Hard / Archive / Practice) and the "receiver warming up" line above it, the message line below it and a hotkey bar (arrows, Enter, Space, D4 jump, ?, Esc). The side column holds the practice controls (only in practice), the Ping/Mark tool toggle, the ping dots, Commit / Clear / Give up, the readings and the result panel with the share button.
- **Windows.** How to Play, Archive, Stats, Achievements, What's New, Settings and About Signal are windows. Composite windows opened from the Menu: Community leaderboard (the shared opt-in mount) and Was Signal fun? (feedback). The tagline is hidden (it is on the opening screen).
- **Tutorial.** `pc.js` holds `SIGNAL_PC_TUTORIAL_STEPS` (8 steps: chips, board, readings, tool toggle, commit, Menu). It also replaces `window.MobileDock` with an inert stand-in, so resizing the window below 640px never lifts the answer buttons out of the side column.
- **Notifications.** `notify` is null: Signal has no log list. Achievement toasts use the game's own top-centre toast.
- **Known limits.** At 1024x700 the practice controls wrap onto three lines in the narrow side column and Big Sky tiles are about 22px. Shift+click marks as in Classic. On Desktop, right-click (or P on a tile) is a pencil note, not a marker. Phones and narrow windows are meant to use Classic.
