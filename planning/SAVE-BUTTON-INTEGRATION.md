# Save Button Integration — Shared Across All Games

Companion to `SAVE-SYSTEM-DESIGN.md` (backend/schema) and `ACCOUNTS-AND-FEEDBACK-DESIGN.md` (accounts). This doc covers the piece that goes *inside* each game: one shared save button and one shared script, dropped into every game unchanged, so saving doesn't need custom work per game.

Status: **Built and rolled out — 2026-08-20.** `shared/save-widget.js` is live in SOL (the reference integration), all 8 climate games, Le Champ de Mots, and Continuum (Phase 1, Milestone 4, built on this same contract from the start). Extended same day with signed-in autoload (§3) once real use showed that without it, a returning signed-in player who forgot to paste in their code by hand would see a blank save every time and reasonably read that as "my save keeps resetting."

---

## 1. The idea

One shared file, `shared/save-widget.js`, included by every game's HTML via a plain `<script>` tag — no build step, matches the rest of the stack. It renders the save button, talks to the FastAPI save endpoints, and handles the save-code UI. Every game includes the exact same script and gets the exact same button; nothing about the widget itself changes game to game.

The only per-game work is satisfying a tiny contract: each game exposes two functions so the widget can get and restore its state. That's it — the widget doesn't know or care what's *inside* the state, so a puzzle game and a trade-sim game plug in identically.

## 2. The per-game contract

Each game's Python code must define these two functions, exposed to JS by the existing Pyodide boot glue:

```python
def get_state():
    """Return the entire current game state as a plain, JSON-serialisable dict.
    No custom objects, no functions — just numbers, strings, lists, dicts, booleans."""
    return {
        "turn": current_turn,
        "resources": resources,
        "flags": story_flags,
        # ...whatever the game actually tracks
    }

def load_state(data):
    """Take the dict from get_state() (possibly from a previous session) and
    restore the game to that point. Should be the exact inverse of get_state()."""
    global current_turn, resources, story_flags
    current_turn = data["turn"]
    resources = data["resources"]
    story_flags = data["flags"]
```

That's the whole contract. If a game can honestly implement both functions, the shared save button works for it with zero other changes.

## 3. What the shared widget does

`shared/save-widget.js` handles, identically for every game:

- Renders a small fixed-position "Save" button (and a "Load by code" input) — same corner, same look, every game.
- **On Save:** calls `window.pyodide.globals.get('get_state')()`, converts the Pyodide proxy to a plain JS object (`.toJs({dict_converter: Object.fromEntries})`), and `POST`s it to `/saves` (or `PUT`s to `/saves/{code}` if a code already exists this session). Shows the returned save code to the player, with a "Copy code" button next to it (falls back from the Clipboard API to a legacy `execCommand` copy if the former is unavailable/denied; shows a plain "couldn't copy" message rather than failing silently if both are blocked).
- **Remembers the code locally:** stores the last save code for *this game* in `localStorage` (keyed per game, e.g. `savecode:sol`), so returning to the same browser can offer "Continue" without retyping a code — the same remembered code also pre-fills the "Load by code" input (only when that field is empty, so it never clobbers a code the player is actively typing in).
- **On Load:** takes a code typed into the load input, `GET`s `/saves/{code}`, and calls `window.pyodide.globals.get('load_state')(data)`.
- **If a user is logged in** (bearer token present — see `ACCOUNTS-AND-FEEDBACK-DESIGN.md`): after a successful save, also offers a one-click "Claim this save to my account" button, which calls `POST /saves/{code}/claim`. Anonymous play always still works; this is additive, not required.
- **On page load, if logged in: autoload the account's most recent save for this game.** Calls `GET /users/me/saves`, filters to this game's `game_id`, and — if any are found — loads the one with the latest `updated_at` (falling back to `created_at`), before falling back to whatever anonymous code is remembered in this browser's `localStorage`. The account is the source of truth once signed in; a signed-in player should never have to remember and paste in a code by hand just to pick up where they left off. Because `window.pyodide`/`load_state()` aren't guaranteed to exist yet when the widget mounts, this waits (polling, 15s timeout) for the game's boot script to finish before attempting the load. A save reached this way is already claimed (it came from the account's own list), so the "Claim this save" link is skipped for it.

## 4. Drop-in HTML

Every game's HTML page includes, near the end of `<body>`:

```html
<script src="../../shared/hub-auth.js"></script>
<script src="../../shared/save-widget.js" data-game-id="sol"></script>
```

(Two levels up from `games/<slug>/index.html` to the repo root, then into `shared/` — this snippet previously showed one `../`, which assumed a shallower `games/` layout than this repo actually has; corrected here to match what every game's real HTML does.)

`shared/hub-auth.js` must load first — it defines `HUB_AUTH_TOKEN_KEY`/`hubAuthHeaders()`/`hubGetBearerToken()`, the bearer-token helpers `save-widget.js` (and the hub's own `script.js`) call rather than each independently hardcoding the same localStorage key. `data-game-id` is the only thing that changes per game — it's what tags the save row with the right `game_id` in the backend. Everything else about the include is identical.

## 5. What this deliberately doesn't do

- No auto-save timer or auto-save-on-every-action — one explicit button, one explicit save point per click. Simpler to build, simpler to reason about, and avoids silently overwriting a save the player wanted to keep. **As of Z25b, an opt-in exception exists — see §7.** This bullet's original reasoning still holds as the *default*; §7 only changes behavior for a player who explicitly turns the checkbox on.
- No conflict resolution if the same save code is loaded and saved from two different tabs/devices at once — last write wins. Fine for a solo-player hub; not worth solving unless it actually comes up.
- No per-game save UI customisation. If a specific game genuinely needs something the shared widget can't do, that's a deliberate exception to flag and log, not a default to design around up front.

## 6. Build order

1. Write `shared/save-widget.js` against one game first (SOL is the obvious pick — it's already the proof-of-concept).
2. Confirm `get_state()`/`load_state()` round-trip correctly for that one game.
3. Add the same two functions + the one `<script>` tag to each remaining game — this step should be fast precisely because the widget itself doesn't change.
4. Log each stage in `BCM206-DEV-LOG.md`, same as the rest of the save system.

## 7. Z25b: opt-in autosave checkbox

Status: **Built — 2026-09-21.** `planning/TODO.md` Z25b, a deliberate, explicit reversal of §5's "no auto-save timer" bullet — but only as an opt-in, not as a new default. Lives entirely in `shared/save-widget.js`, so all 12 games get it from the one shared file with no per-game changes.

- A checkbox in the widget body, "Autosave every 5 minutes", next to the existing Save/Load controls. **Defaults to unchecked/OFF** — true both for a brand-new visitor (no `localStorage` key yet) and preserved correctly across reloads.
- Persisted per game in `localStorage` as `autosave-enabled:<slug>` (matching the existing `savecode:<slug>` naming convention).
- When checked: starts a `setInterval` at exactly 5 minutes (300000ms) that calls `doSave()` — the same internal function the manual "Save Progress" button calls (the button's click handler and the autosave timer both call it; the save-request logic itself is written once). When unchecked, no timer runs at all.
- Toggling is immediate and survives reload: checking starts the interval, unchecking clears it, and a returning player who previously enabled it gets the timer running again automatically from page load (read from `localStorage`) without needing to re-check the box.
- Feedback: a successful autosave briefly shows "Autosaved" in the widget's existing status line, then reverts to whatever it showed before (only if nothing else has overwritten it in the meantime). A failed/skipped autosave (still loading, game hasn't wired up `get_state()`, network error) stays silent to the player — it's an unattended timer tick, not a player action, and the manual Save button remains the reliable fallback; the failure is still logged to the console for debugging.
- Autosave stands aside (silently; the Save button still works) while the opening screen is unanswered, when the game is at its never-played or just-reset state, and, signed out, when the remembered code was neither loaded nor saved on this page and the game keeps nothing in `<slug>:state`. Signed in, it writes only to a slot confirmed this visit.
- No new conflict-handling was needed for autosave-vs-manual-save: both are just independent calls to the same `doSave()`, and last-write-wins is already this file's stated design principle (§5's second bullet) — nothing about autosave changes that.


## 2026-10-09 update: top-right pill and the time machine
- `shared/save-widget.js` is now a small top-right pill, collapsed on every page load and screen size, showing "Not saved yet", "Saved just now", "Saved N min ago" or the plain-text warning "Save failed, try again" (wavy underline, shown in the open panel as a status paragraph). It steps below any full-width fixed top bar and left of a pinned theme or story toggle; on the Desktop boot it sets `--save-widget-reserve` so the top bar stops short of it.
- The opening screen's Main menu button is icon-only while the pill is collapsed.
- Time machine: the last 5 local snapshots per game and slot (`snapshots:<slug>`, size-guarded), taken before every Load, before a restore, before New Game (`window.NoyvjSaveWidget.snapshotNow("new-game")`) and on autosave at most once per 10 minutes; never of an empty or default state or an identical one. Signed-in players also upload them (`POST /users/me/snapshots`, 5 per account, game and slot, 300 per account, 1,000,000 bytes each, 40 uploads an hour) and the "Restore an earlier state" list merges both sources with a one-line summary from the game's `share_result` or `copy_result_fields`. Restoring asks through the confirm dialog and snapshots the current state first, so a restore can be undone.
