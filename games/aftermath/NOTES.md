# Notes for aftermath: the long history

This is the long history moved out of CLAUDE.md on 2026-10-18 (every section below is verbatim, in its original order). The local AI should read only the section it is told to, never the whole file.

## Iteration Notes — Pass 1 (implemented)

Design-review pass (pre-playtest, from `climate-games-iteration-pass.md`). Anticipated issue: the skill tree risked feeling like abstract stat-boosting disconnected from the climate-adaptation lesson, and repeated runs risked feeling grindy rather than purposeful.

**Built in response (see `BCM114-DEV-LOG.md` 2026-08-11):** real-practice grounding text on each skill-tree unlock, and deterministic per-event severity variation (deliberately locked off on a player's first run so it doesn't undermine the existing run-comparison hope angle).

**Open testing question:** does the "look how far you've come" run-1-vs-run-5 comparison actually land? Do unlock costs feel earned rather than grindy?

## Iteration Notes — Pass 2 (implemented)

Second design-review pass, from `climate-games-iteration-pass-2.md`, building on Pass 1. **Selected additions: B (diversified event types) + C, tentative/stretch (legacy system).**

- **Diversified event types:** broaden beyond weather events to include other resilience-relevant shocks (e.g. supply-chain disruption, infrastructure failure unrelated to weather) so "resilience" reads as a broader societal capacity, not just storm-proofing. Same scheduled-event structure as the core loop — additional event variety, not a new system.
- **Legacy system (stretch — build only if time allows, after the diversified events are solid):** each completed run leaves behind a small narrative or visual trace that carries into the next run beyond the skill-tree currency — e.g. a short line of flavor text referencing what the previous run overcame, or a visual marker in the settlement referencing its history.
- **Visual polish for this pass:** new event types should each get a distinct visual/audio signature so they're immediately distinguishable from weather events at a glance, not just a different label on the same event UI.

## Iteration Notes — Pass 3 (Fun/Teaching Balance)

Third design-review pass, from `climate-games-fun-teaching-balance.md`. **Risk:** repeated runs risk sliding into boredom if the skill tree makes the player meaningfully stronger while event difficulty stays flat — skill outpacing challenge is the textbook flow-boredom failure mode. Aftermath's skill tree only ever made runs easier (starting resources, starting resilience, flat mitigation) while the Pass-2 event schedule's severity variation had no relationship to how much the player had invested.

**Built in response:** event-severity variation now widens with the player's accumulated skill-tree strength (`skill_tree_strength()`, the count of unlocked resilience skills). The variation band stays centered on 1.0 — a stronger skill tree isn't punished, and the run-1-vs-latest-run hope-angle comparison stays meaningful — but the spread grows per unlocked skill (`SEVERITY_VARIATION_RANGE_PER_SKILL`), so a fully-invested run can hit both milder lows and notably harsher highs than a skill-strength-zero run ever sees. This is difficulty-curve tuning on the existing severity-selection function from Pass 1/2, not a new mechanic: same event schedule, same event types, wider unpredictability at the high end of investment so a maxed-out skill tree still has to react to something, not just execute an already-solved run.

Deliberately scoped narrow: only the severity-variation function changed. Event *type* selection and the fixed `EVENT_SCHEDULE` order/length were left untouched, since extending or reordering the schedule per skill level risked breaking run-length assumptions baked into the existing Milestone 4/5 tests (and, per Pass 1's existing rule, run 1 still gets flat severity regardless of skill strength — the very first run is unaffected by this change).

## Info Page — real-world sources (implemented)

*Implementation is now shared across all 8 climate-quartet games — see `shared/info_page.py` and `shared/info-page.css`. Only the content below (framing/tie-in/sources) is game-specific; the rendering/toggle code moved out of this game's `game.py`.*

An optional, player-triggered "The Real Story" panel — never forced mid-session, since the mechanic teaches first and this is a supplement for players who want to go deeper. Toggled via a button near the top of the page; shows a short framing paragraph (written fresh, not copied from any source), a one-line note tying the mechanic to real data, and a sources list with clickable links.

**Framing:** Adaptation — building resilience to climate impacts already locked in — is treated by climate science and policy as its own necessary response, not a fallback for failed mitigation. Real communities that invested early in resilient infrastructure have documented, measurable payoffs. Aftermath's resource-allocation choices and its "how far you've come" comparison are modeled on that same idea.

**Mechanic tie-in:** The skill tree's resilience/growth split mirrors a real, documented tradeoff facing infrastructure investment: pay up front for resilience, or grow capacity and risk being caught underprepared.

**Sources:**
1. [IPCC AR6 Working Group II — Climate Change 2022: Impacts, Adaptation and Vulnerability](https://www.ipcc.ch/report/ar6/wg2/) — the authoritative global reference on adaptation as a distinct climate response.
2. [World Resources Institute — Accelerating Climate-resilient Infrastructure Investment in China](https://www.wri.org/research/accelerating-climate-resilient-infrastructure-investment-china) — a real resilience-infrastructure investment case study.
3. [World Resources Institute — Driving System Shifts for Climate Resilience (Bhutan, Ethiopia, Costa Rica)](https://www.wri.org/research/driving-system-shifts-climate-resilience-case-studies-transformative-adaptation-bhutan) — real communities' documented adaptation journeys, backing the "look how far you've come" hope angle.
4. [EU Mission on Adaptation to Climate Change — Success Stories](https://mission-adaptation-portal.ec.europa.eu/stories-0_en) — a running collection of real municipal adaptation wins.

All four links verified live before merging. Source 4's original URL (`climate-adapt.eea.europa.eu`) permanently redirected to the EU's newer Mission Adaptation Portal during verification — updated to the canonical destination above. Source 1 (IPCC) returns 403 to automated fetchers (bot-protection) but was confirmed loading correctly in a real browser.

## Audit fix — stale-save double-award guard

Code-quality audit pass found a real exploit at the seam between this game's
two persistence layers (localStorage skill tree/run history vs. the shared
save widget's per-run `get_state()`/`load_state()`): saving mid-run (before
the last scheduled event), playing on to a normal completion (which awards
knowledge points/history/legacy as usual), and then reloading that same
still-valid save code afterward would restore the run to its pre-completion
`event_index`. Resolving the final event again from that reloaded snapshot
re-triggered the completion payout a second time for the same run — free
knowledge points and a duplicate `run_history` entry, just from reloading an
old save. `load_state()`'s existing scope boundary (skill tree/history/legacy
are untouched by a load) was correct; the bug was that `resolve_next_event()`
had no persistent memory of *which run_number had already paid out*, only
the in-memory `RunState` instance's own `event_index`, which a reload can
freely rewind.

**Fix:** a new localStorage key (`aftermath_highest_awarded_run_v1`) tracks
the highest `run_number` that has ever been awarded, independent of any one
`RunState` object. A run's completion only pays out if its `run_number`
exceeds that persisted high-water mark, and updates it when it does — so
reloading and re-resolving an already-awarded run's old snapshot is now a
no-op payout-wise, while a genuinely new run (higher `run_number`) still
awards normally. Deliberately not folded into `get_state()`/`load_state()`'s
round trip — same reasoning as the skill tree/history/legacy split already
documented below, this is derived, persistent-by-run-number bookkeeping, not
per-run state that should travel with a save code. Covered by two new tests
in `tests/test_save_system.py`.

**Follow-up (second audit pass):** the high-water-mark guard above created
its own sibling bug in `start_new_run()`, which derived the new run's
`run_number` from the *current* RunState's own `run_number + 1` — but that
current RunState can itself be a stale, reloaded snapshot sitting behind
runs that have since completed and been awarded elsewhere in the session.
Loading an old, still-incomplete save (nothing exploitative — just resuming
an earlier snapshot) and then starting a new run from it could hand out a
`run_number` that a later run had already completed and been awarded for,
silently blocking the guard from ever awarding that genuinely new,
never-before-played run. Fixed by deriving the new run's number from
`max(run.run_number, highest_awarded_run) + 1` instead, so it can never
collide with an already-awarded run regardless of what stale snapshot
happens to be loaded when `start_new_run()` is called. Covered by a new
test in `tests/test_save_system.py`.

Also fixed this pass (both purely cosmetic, no functional/balance change):
the module docstring still described the game as only having Milestone 1's
single-run loop built, with scoring/skill tree/comparisons "landing in
later milestones" — stale now that all 7 milestones are complete, updated
to describe the finished game. `EVENT_ICON`'s `storm` entry carried an
explicit U+FE0F variation selector to force emoji rendering while the other
four entries didn't; added it consistently across all five so rendering
doesn't vary by platform/font depending on which event icon is shown.

## Visual pass — space theme (site-wide design system rollout)

Adopted the shared space-themed visual language already shipped to the hub
and SOL: `shared/space-bg.css`'s starfield+nebula background
(`<div class="space-bg">` markup right after `<body>`), a glass-panel
treatment (translucent gradient + `backdrop-filter: blur()` + soft violet
border + drop shadow) on `#game` and every `.section`/`.context-blurb`,
gradient buttons with a glossy top highlight and a `brightness(1.1)` hover
state, a glowing gradient meter fill, and a gradient-glow `<h1>` title
matching the hub/SOL treatment. Purely a CSS/HTML property-value change —
no selector was renamed and no `game.py` DOM code touched.

**Deliberately left alone:** the `event-category--weather` (blue) and
`event-category--non-weather` (amber) hues, and the mitigation meter's
green, are exactly the colors a player already relies on to tell things
apart at a glance — only a matching `text-shadow`/`box-shadow` glow was
added around each, the hue itself is untouched. No "no animation" test or
CLAUDE.md constraint exists for this game (checked `tests/` and the shared
`climate-quartet-plan.md` (now `planning/archive/climate-quartet-plan.md`)
— the quartet's standing visual-polish requirement actually asks for eased
state transitions, not against them),
so the existing `transition: filter`/`width` rules were kept and a couple
more added for button hover states; nothing in `shared/space-bg.css`'s own
drift animation was touched either way. Full pytest suite (116 tests)
stayed green throughout; verified live via a local server — starfield/glass
panels render, Invest in Resilience / Face Next Event still update
resources/resilience/event progress/mitigation bar correctly, and the only
console errors present are the pre-existing site-wide ServiceWorker
registration quirk also reproducible on the unmodified hub page.

## Achievements + mobile-dock rollout (E1, ACHIEVEMENTS-SYSTEM-DESIGN.md)

19 achievements (`achievements.json`) following SOL/Canopy/Grid's reference
pattern: an in-game toggle + panel, an unlock toast, a hub-dashboard link,
and `achievements_earned` riding `get_state()`. Most checkers read
already-persisted state directly (`run_history`, `skill_tree.unlocked`),
but several genuinely needed new persistent tracked state — "ever invested
in Resilience," "ever finished a run in profit," "ever maxed mitigation,"
and three playstyle achievements (growth-focused/resilience-focused/
balanced) — because those are facts about a specific run's `RunState`,
which resets every new run. Backed by a new small persistent dict
(`achievement_progress`, its own `aftermath_achievement_progress_v1`
localStorage key, alongside the pre-existing skill tree/run history/legacy
events), mutated only inside `RunState.invest_resilience()`/
`invest_growth()`/`resolve_next_event()` at the exact point each fact
becomes true — same five-step defensive pattern as the design doc's
`visited_bodies` example. Knowledge-point achievements needed a similar
fix: `knowledge_points` is a spendable balance that drops on unlock, so a
new `SkillTreeState.lifetime_knowledge` field (only ever increments) backs
the "earn N knowledge points over your lifetime" achievements instead.

E1 (mobile-dock rollout, planning/TODO.md) also landed alongside this:
Resilience/Growth/Face Next Event/Start New Run are now wrapped in one
`#actions-dock` element that `shared/mobile-dock.js` pins to the bottom of
the viewport on mobile, same pattern as Canopy's `#action-panel`/Grid's
`#advance-round-button`. `#actions` itself (the resilience/growth tiles)
is untouched internally.

Hub-side `script.js` registration (`GAMES_WITH_ACHIEVEMENTS`) is out of
scope for this `games/aftermath/`-only dispatch — same caveat every prior
per-game achievements rollout in this hub has noted.

## Per-game backlog pass (E2-E4, E6-E20, planning/TODO.md)

A large batch of small-to-medium features from Aftermath's own TODO.md
checklist (E5 stays parked in `LATER.md`; E1 is the achievements/
mobile-dock entry above):

- **E2/E3 — a fourth and fifth skill node, with prerequisites:**
  Adaptive Growth Practices (+1 starting growth capacity, no prereqs) and
  Mutual Aid Network (+5% flat mitigation, stacking with Resilience
  investment) — the latter requiring both Reinforced Infrastructure *and*
  Community Reserves already unlocked, the tree's first branching node.
  Every `SKILLS` entry now carries a `prereqs` list (empty for the
  original three); a locked skill missing prereqs shows exactly which
  ones in its status line instead of just a disabled button.
- **E4 — legacy system expansion:** a new per-event-type weathered
  *count* (`legacy_event_counts`, its own localStorage key), rendered as
  a chip row under the original single flavor-text line, which is
  untouched.
- **E6 — a third event category:** "social" shocks, represented by one
  new event type, Civil Unrest. Deliberately *replaces* the schedule's
  second Storm slot rather than extending the schedule to 8 events —
  appending a new event first, then discovering it silently broke the
  existing hope-angle/skill-tree "do-nothing baseline eventually scores
  positive" tests (adding ~30 more base damage to an already-tight
  200-resources-vs-total-damage budget), so the fix was to keep the
  schedule at 7 events and swap one slot instead, which if anything
  *reduces* total base damage slightly (32 vs. storm's 50).
- **E7 — reviewing a past run's breakdown:** a new `run_log_history`
  (parallel to, not a replacement for, the existing score-only
  `run_history`) persists every completed run's full event-by-event log;
  a "Review Past Runs" toggle lists them newest-first.
- **E8/E16 — expected-damage preview with numeric severity:** one new
  `expected_next_event_damage()` reuses the exact same deterministic
  formula `resolve_next_event()` will apply, so the preview is exact, not
  an estimate; severity shows as a multiplier (e.g. "1.13× severity,
  severe") instead of only the word.
- **E9 — "X/5 skills unlocked."**
- **E10 — investment confirmation flash:** a brief self-clearing CSS
  animation on the resources readout, only on a successful (funded)
  investment.
- **E11 — proper end-of-run summary:** final resilience/growth/damage
  stats plus the full event-by-event breakdown (reusing E7's rendering
  helper), alongside the original one-line score text.
- **E12 — export/import progress code:** a base64-wrapped JSON blob
  covering everything this game persists *outside* the per-run save
  widget (skill tree, run history, legacy system, achievement progress).
  Deliberately fails soft (returns `False`) on a malformed paste rather
  than raising, unlike `load_state()`'s deliberate strictness — a
  progress code is hand-pasted by a player, not a same-site round trip.
- **E13 — reset skill tree:** an in-UI two-click confirm (click once to
  arm, click again to reset) rather than a browser `confirm()` dialog, so
  it needed no new fake-DOM global. Fully refunds every spent-and-unspent
  knowledge point; `lifetime_knowledge` (the achievement-tracking total)
  is untouched, since a respec shouldn't roll back a lifetime-earned
  counter. Any other action clears the pending confirmation.
- **E14 — skill-unlock toast:** a dedicated toast (visually distinct
  violet identity vs. the gold achievement toast) surfacing the skill's
  `real_practice` text at the exact moment it's unlocked.
- **E15 — settlement-art badges:** five fixed small badge dots along the
  settlement's rooftop line, one per skill, toggled via a
  `settlement-badge--earned` class.
- **E17 — "toughest run yet":** the lowest-scoring completed run.
  `run_history` only ever stored a flat list of scores (no run_number
  alongside each), so the displayed "Run #N" is that run's *position* in
  the list — exact for the overwhelmingly common case, and only an
  approximation in the same rare stale-reload edge case the save-system
  double-award guard already documents elsewhere in this file.
- **E18 — extended-run mode:** an opt-in checkbox that doubles the event
  schedule for the *next* run (`RunState(extended=True)` sets
  `self.schedule = EVENT_SCHEDULE * 2`). Required refactoring every
  schedule-length-dependent RunState method to read `self.schedule`
  instead of the module-level `EVENT_SCHEDULE` directly — a normal run's
  behavior is unchanged since its `self.schedule` is the same list.
  `get_state()`/`load_state()` gained one new `"extended"` field, read
  back with `.get(..., False)` rather than direct key access — the one
  deliberate exception to this save contract's "KeyError on a malformed
  payload" rule, since an old save code genuinely predates the field.
- **E19 — severity visual intensity:** a `severity--mild/typical/severe`
  class layered alongside the existing event-category class everywhere
  an event's severity is shown (last-event, expected-damage, and every
  past-run/end-of-run breakdown line); severe pulses, mild fades.
- **E20 — live knowledge-points preview:** "If the run ended now: N
  knowledge points," reusing the existing scoring formula mid-run.

Full pytest suite went from 154 to 201 tests, all passing; the whole
feature set was also verified live via a local server (Pyodide, not just
the fake-DOM harness) — skill unlock + prereqs + toast + badges, run
completion + past-runs review + end-of-run summary, extended-run mode,
reset-skill-tree's two-click confirm, and a full export/import round
trip all behaved correctly with no console errors.

## Colorblind-safety audit (site-wide goal)

Audited as part of the site-wide colorblind-safety audit (Okabe-Ito-palette method, per Continuum's Phase 5, Canopy's B9, Tide's D11, Grid's C18). Checked `game.py`/`style.css` for any place game-state meaning is conveyed by color alone, including the three event-category colors the earlier space-theme visual pass explicitly noted as deliberately untouched.

**No real hue-only encoding found — no change made.**
- The three event categories — weather (`#6fa8d8`, blue), non-weather (`#d8a24c`, amber), social (`#c07fd8`, purple, added later with E6) — are neither a red/green nor a blue/purple confusion pair with each other, and every place any of them renders (`last-event-display`, `next-event-display`, each `past-run-event` breakdown line) already pairs the color with `EVENT_ICON` + `EVENT_LABEL` text (e.g. "🌊 Flood", "⚡ Civil Unrest") — the color is decoration on top of an icon+text pair that already carries the real distinction, same shape as Tide's D11 finding.
- The mitigation meter (`.meter-fill--mitigation`) is the only meter in this game — a single always-green gradient bar with no red/contrasting "bad" counterpart, same "single-hue bar" shape Tide's and Grid's own audits already found clean.
- The skill tree's locked/unlocked node state (`.skill-node`) uses a padlock emoji (🔒) vs. a checkmark (✓) plus a purple-vs-neutral background — icon-driven, not color-only.
- Severity (`severity--mild`/`--severe`) is opacity/pulse-animation intensity layered on top of whichever event-category color/icon/text is already showing, not a separate color-coded state.
- The gold achievement toast/panel and the violet skill-unlock toast are two different one-at-a-time notification types (never shown side by side needing discrimination), each carrying its own full text.

Matches Tide's D11 precedent: investigated the real candidate list (including the one place a prior CLAUDE.md note already flagged as "deliberately left alone" for a different visual-pass reason) and found no genuine deuteranopia/protanopia or blue/purple confusion pair conveying meaning by hue alone, so no speculative change was made.

## Settings panel (site-wide goal, planning/TODO.md, origin A9)

A consolidated settings panel — text-scale (A-/A/A+ buttons, same clamp/step
shape as Continuum's Phase 5 `accessibility.js`) and a reduced-motion
checkbox — toggled from a new "⚙️ Settings" button in the top toolbar
alongside Tutorial/How to Play, rendered into a `.section`-styled panel
matching the existing `#howto-panel`/`#achievements-panel` hidden-until-
opened idiom.

Built as `settings.js`, deliberately independent of Pyodide entirely (same
discipline as Continuum's `accessibility.js`) — it has no Python dependency
and works even if `game.py` never boots, and it's wired up in `<head>`
before `game.py`'s own `<script>` runs. `style.css` gained a `:root
{ --text-scale: 1 }` custom property read by `html { font-size: calc(16px *
var(--text-scale, 1)) }` (every font-size in this file is already in rem,
confirmed by grep, so scaling the root font-size scales the whole game
uniformly with zero other changes needed) and a blanket
`html[data-reduced-motion="true"] *` override collapsing every
animation/transition to effectively instant, additive to the existing
`prefers-reduced-motion` media-query-gated rules already in this file.

**Deliberately no sound toggle** — this hub has no audio system built
anywhere yet (see `planning/LATER.md`'s "what can you actually do with
audio" standing question), so a sound control here would control nothing
real; the site-wide goal's own description ("text-scale, sound, and
animation toggles") is aspirational and gets corrected in practice by this
scope decision.

Both settings are a browser-level UI preference, not game state — persisted
to `localStorage` (`aftermath-text-scale`, `aftermath-reduced-motion`),
deliberately never touching `get_state()`/`load_state()`, since a save code
is meant to be portable across devices/browsers and a local browser's
accessibility preference shouldn't silently override another device's.

Verified live via a local server (fresh port to sidestep an unrelated
browser heuristic-caching quirk in the dev-server setup that had nothing to
do with this game's own code): text-scale increases/resets the whole page's
font size correctly (confirmed via computed `font-size` on `<html>`), the
reduced-motion checkbox collapses a real animated element's
`transition-duration` to ~0, and both settings persist correctly across a
full page reload. Zero new console errors — the only console errors present
are the pre-existing site-wide ServiceWorker registration quirk already
documented above, also reproducible on the unmodified hub page. Full pytest
suite (201 tests, unchanged — `settings.js` is plain frontend JS with no
Python surface) stayed green throughout.

## Reset-to-default settings button (Z-extra/A26, site-wide goal)

A "Reset to Default" button (`#settings-reset-button`) sits at the bottom of the settings panel, below the existing text-size and reduce-motion controls -- SOL's own A26 answer flagged this as a site-wide pattern rather than a SOL-only feature, folded into `planning/TODO.md`'s Z-extra checklist. Implemented entirely in `settings.js` (no Python touched, matching this file's own "deliberately independent of Pyodide" rule for the rest of the settings panel): one click calls `applyScale(DEFAULT_SCALE)` and `applyMotion(false)`, updates `--text-scale`/`data-text-scale`/`data-reduced-motion` on the live DOM immediately, resets the reduce-motion checkbox's own `checked` state to match, and writes both defaults back to `localStorage` so the reset survives a reload rather than only looking reset until the next render. No confirmation dialog -- this is a low-stakes, instantly-reversible display preference, not a destructive action, so `shared/confirm-dialog.js` is deliberately not wired up here.

## "What's New" changelog panel (K16, planning/TODO.md, site-wide goal)

A small in-game highlights panel — a curated `changelog.json` (flat list of
`{"date", "entry"}` objects, fetched into the Pyodide boot sequence exactly
like `achievements.json` already is: `window.CHANGELOG_JSON` set before
`game.py` runs, with a filesystem-read fallback in
`_read_changelog_json()` for the pytest harness) rendered into a
hidden-until-opened "📋 What's New" panel — same toggle+panel idiom as the
achievements/past-runs panels, using the past-runs-panel's plain
date+text-card layout rather than achievements' earned/unearned styling,
since a changelog entry has no checkable condition. `CHANGELOG` is sorted
newest-first at load time (defensive against entries being added out of
date order later), and degrades to an empty list rather than crashing the
module on a malformed/missing file, matching `ACHIEVEMENTS`'s own
defensive pattern.

Populated with 9 real highlight entries pulled from this file's own
milestone table and iteration notes above, with dates cross-checked
against `git log` for this game's path — a curated highlights view, not a
full duplicate of this CLAUDE.md or `BCM114-DEV-LOG.md`. Covered by
`tests/test_changelog.py` (catalog sanity, newest-first ordering, toggle
open/close, panel content, no state mutation as a side effect). Full
pytest suite (201 → 210 tests) stayed green throughout; verified live via
a local server — the panel opens, shows all 9 real entries in the correct
order, and there are zero console errors.

## Onboarding-tooltip coverage check (site-wide goal, planning/TODO.md, origin A14)

Audited, no change needed. Checked whether a returning player who's
forgotten the tutorial (`shared/tutorial.js`'s spotlight walkthrough) can
still make sense of the permanent UI's non-obvious parts, on top of the
persistent, reachable-any-time `#howto-toggle-button`/`#howto-panel`.

Found the permanent UI already covers every non-obvious mechanic more
thoroughly than any other quartet game audited so far, with no gated or
one-time explanation anywhere:
- Every skill-tree row's `status_el.innerText` permanently states the
  skill's exact numeric effect (e.g. "Reinforced Infrastructure — +2
  starting resilience capacity") and, while still locked, exactly which
  prerequisite skills are still missing (`missing_prereqs()`) rather than
  just a disabled button with no reason given.
- Every skill row's `skill-practice` paragraph unconditionally shows that
  skill's `real_practice` grounding text every render, regardless of
  unlock state — not a one-time toast (E14's toast is a separate,
  additional first-unlock moment, not this text's only home).
- Every action button shows its cost or effect inline in its own label
  ("Invest in Resilience (10)", "Unlock (N)") rather than requiring a
  separate lookup.
- Four section-level `.info-toggle` icons permanently explain the
  deterministic per-run severity pattern, the mitigation cap/formula, the
  knowledge-points-per-run formula, and Growth's "no damage mitigation,
  just flat income" trade-off — the same explanations a one-time-only
  callout might otherwise carry elsewhere in this hub.
- The Extended Run checkbox and Export/Import Progress buttons are
  self-explanatory from their own adjacent label text, with no hidden
  mechanic behind them beyond what's stated.
- Reset Skill Tree's two-click confirm needs no advance warning tooltip:
  the first click is harmless (only arms it) and immediately changes the
  button's own text to "Click again to confirm reset," so the affordance
  teaches itself in the one click it takes to discover it exists.

No gaps found; nothing added. Full 210/210 pytest suite unaffected (no
code changed).

## UI decluttering pass (site-wide goal, planning/TODO.md closing task)

Audited the single-page layout for the "everything looks very crowded" concern (the user's own framing) against the established `<details>`-disclosure fix pattern (Tide's `.ticker-history-toggle`, this game's own `.info-toggle` badges). This game has accumulated the most per-game features of the quartet by a wide margin (see the E1-E20 backlog pass and the changelog/achievements/past-runs/settings additions above) — a genuine, not speculative, crowding candidate.

Walked every always-visible block top to bottom. Most of the apparent length is already load-bearing or already disclosure-gated: `#howto-panel`/`#settings-panel`/`#info-page-panel`/`#achievements-panel`/`#past-runs-panel`/`#changelog-panel` are all `hidden`-by-default toggles already; `#status`'s four `.info-toggle` badges already collapse their own explanatory text; the skill tree's always-visible `skill-practice` paragraphs are a *deliberate* choice from the onboarding-tooltip audit above (permanent, non-gated grounding text, explicitly not a one-time toast) and collapsing them would undo that finding, so they were left alone; the settlement/event decorative visuals are `aria-hidden` art, not text stacking.

**Found one real offender:** `#progress-code-panel` (E12's export/import backup panel — a label paragraph, two textareas, two buttons, and a status line) was a plain always-visible `.section`, despite being a maintenance action a player touches rarely, if ever — the exact "rarely-touched settings/info block" shape the site's decluttering pattern targets. **Fix:** changed it from a `<div class="section">` to a `<details class="section progress-code-toggle">` with a `<summary>💾 Backup / Transfer Progress</summary>` header, collapsed by default. Pure structural swap — every child element keeps its existing id (`#progress-export-button`, `#progress-export-output`, `#progress-import-input`, `#progress-import-button`, `#progress-code-status`), `game.py` never reads or sets this wrapper's own hidden/open state (confirmed via grep), and no Python changed. Added matching CSS (`.progress-code-toggle` `summary` styling with a `▸`/`▾` marker, replacing the browser default triangle) to `style.css`, styled to read as a section heading rather than a raw disclosure widget. Full pytest suite (210/210) unaffected, as expected for a pure HTML/CSS change.

## Round-2 backlog pass (2026-09-20, planning/TODO.md "Per-game: Aftermath")

Built: E1/E3 (skills 6 and 7 -- `civic_preparedness` on the social-shock branch, prereq Community Reserves, -35% Civil Unrest damage; `climate_hardening` on the weather branch, prereqs Reinforced Infrastructure + Early Warning, -20% weather damage; applied via `RunState.mitigation_for(event_type)`, still capped at 85%), E2 (`skill_toast_duration_ms`), E4/E25 (`#runs-completed-display`, settlement name in the Settings panel), E5 (`generational_memory_text`), E6, E7 (`severity_bounds`/`lifetime_severity_widening`, +0.004 per lifetime run capped at 0.06), E8/E28 (`#callout-display`, one-shot flags), E10, E12 (`#settlement-badge-toughest`, lit after surviving a run whose average severity was "severe"; "personal best" interpreted as that), E13 (extended-run epilogue), E14/E20 (range + tooltip), E15 (`deep_specialist`, `broad_generalist`, `both_paths` -- 22 achievements), E16, E18, E22, E24, E26, E30a/b.

Cross-run extras (settlement name, pinned skills, callout flags) live in a localStorage `aftermath_meta_v1` dict (`meta`), included in the progress export bundle with safe defaults, deliberately not in `get_state()` (same reasoning as the skill tree). E8 is interpreted as "a run ends with 0 resources".

Left: E9/E23 (Z1 stats endpoint; not built), E17a/b scenario packs, E19 curriculum, E27 mentor mode, E29 societal-memory skill. Tests: `tests/test_backlog_wave2.py` (210 to 244).

## Toolbar consistency fix (Z12, planning/TODO.md, site-wide audit)

The site-wide Z12 audit (a separate session, checking all 12 games' toolbars for a consistent Tutorial -> How to Play -> [Info Page ->] Achievements -> Changelog -> [game-specific toggles] -> Settings order) found Aftermath as the one real outlier: `#settings-toggle-button` sat in a first `.game-toolbar` right after Tutorial/How to Play (everywhere else, Settings is last), while `#info-page-toggle-button`/`#achievements-toggle-button`/`#past-runs-toggle-button`/`#changelog-toggle-button` were stranded in a *second* `.game-toolbar`, separated from the first by the tagline/context-blurb/`#runs-completed-display`/`#legacy-display`/`#legacy-history-panel` narrative block.

Checked for a genuine functional reason to keep the split before touching anything: read `shared/tutorial.js`'s spotlight mechanism (`document.querySelector` + `scrollIntoView`, both position-independent) and confirmed none of `AFTERMATH_TUTORIAL_STEPS`' selectors target any toolbar button (they target `#status`, `#resilience-invest-button`, `#growth-invest-button`, `#mitigation-bar`, `#resolve-event-button`, `#skill-tree`, `#progress-comparison-display`, `#new-run-button` -- all further down the page, untouched by this fix). No such dependency exists. The likeliest original reason for the split -- wanting the narrative/context blurb high up for a first-time player, ahead of the achievements/past-runs/changelog buttons -- is a real, understandable instinct, but the site-wide layout-consistency goal takes priority, and nothing about the narrative block's own visibility or position relative to the *page* changed here (it still renders in the same place relative to the settlement visuals/status card below it); it just now follows a single merged toolbar instead of sitting between two.

**Fix:** merged the two toolbars into one, immediately after `<h1>Aftermath</h1>`, in the order Tutorial -> How to Play -> Info Page -> Achievements -> Past Runs -> Changelog -> Settings (Settings last, matching all 11 other games). Every button's `id`, class list, inner text/content, and adjacent comments (E7's past-runs note, K16's changelog note, the settings-panel A9 note) moved unchanged -- nothing renamed, duplicated, or dropped. The narrative block and every panel div (`#howto-panel`, `#settings-panel`, `#info-page-panel`, `#achievements-panel`, `#past-runs-panel`, `#changelog-panel`) kept their exact prior relative order to each other and to everything below them (`#achievement-toast`, `#skill-unlock-toast`, `#status`, ...); only the toolbar buttons moved, and the now-empty second `.game-toolbar` wrapper was deleted.

Full pytest suite (246 tests) stayed green throughout, since this is a pure HTML reorder with no `game.py` changes. Verified live via the shared `hub-dev-server`: a fresh load shows all seven buttons in one toolbar in the correct order, no overlap/wrapping issues (the row wraps to two visual lines at this viewport width, same as Grid/Tide's own two-row `.game-toolbar` layouts, but it is a single element), the narrative content and settlement visuals render correctly below it, and Achievements/Changelog/Settings/Info Page/Past Runs all still open their correct panel content with zero new console errors.

**Found in passing, not fixed here (flagged as a separate follow-up task):** `.achievements-panel`/`.changelog-panel` in `style.css` set `display: grid` as a class rule, which beats the browser's default `[hidden] { display: none }` UA rule once either class is present -- so both panels are already visible as empty boxes on a first, never-touched page load, and neither one ever visually disappears again once opened once (their close handlers in `game.py` set `hidden = true` but never clear `innerHTML`, and no `[hidden]` override exists anywhere in this game's CSS to force it closed regardless). Confirmed this reproduces identically on a clean load with zero interaction, so it predates and is unrelated to this toolbar move -- purely a pre-existing CSS/close-logic gap, not a functional regression from relocating the buttons.

## Hidden-panel display bug fix (follow-up to the Z12 note above)

Confirmed the diagnosis above exactly: `.achievements-panel`/`.changelog-panel`'s `display: grid` (author-origin, class selector) beat the UA default `[hidden] { display: none }` (equal specificity, author rule wins regardless of source order for this particular pair) whenever the `hidden` attribute was present, so both panels rendered as empty bordered boxes before their first open and stayed fully visible with stale content after being toggled closed. Same shape SOL's/Trade Empire's/Continuum's own `achievements-panel`/`settings-panel` CSS already found and fixed -- Aftermath just never got the matching `[hidden]` override when this pattern was copy-pasted in.

**Fix:** added `.achievements-panel[hidden] { display: none; }` and `.changelog-panel[hidden] { display: none; }` to `style.css`, right after each panel's own `display: grid` rule. CSS-only, matching the site's existing precedent for this exact gotcha; `game.py`'s toggle handlers (which never cleared `innerHTML` on close) were left untouched since the `display: none` override alone fully hides stale content regardless of what's still in the DOM -- no `game.py` change needed or made.

Read-only repo check (informational, not fixed here, out of scope for this game-only task): the same `display: grid`-on-a-hidden-toggle-panel shape exists across most of the other 11 games (`achievements-panel`/`changelog-panel`/`settings-panel` classes recur site-wide from the shared achievements/changelog/settings rollouts). SOL, Trade Empire, Continuum, Drift (changelog only), and Tide (changelog only) already carry a matching `[hidden]` override for at least one of their panels; Canopy, Champ de Mots, Grid, Herd, Loop, and Thaw appear not to, based on a grep for `panel[hidden]` in each game's `style.css` turning up no matches -- worth a dedicated site-wide sweep, not something this dispatch's scope covers.

Verified live via a local server: hard-reloaded with the service worker unregistered and its cache cleared (the shared `hub-dev-server` was already occupied by another session, so this used a fresh browser tab against the same port) -- fresh load shows `getComputedStyle` returning `display: none` for both panels (0 empty boxes), opening each renders its real content (22 achievement cards / 10 changelog entries) with `display: grid`, and closing either one flips it straight back to `display: none` -- confirmed actually invisible, not just `hidden` in the DOM. Zero console errors. Full pytest suite (246 tests) and flake8 stayed clean throughout, as expected for a pure CSS change.

## Info-page toggle icon drift fix (Z26, site-wide regression check)

The site-wide Z26 audit — confirming the shared `shared/info_page.py` "The Real Story" toggle button renders identically (wording/icon) across all 8 climate-quartet games — found one real drift, unique to this game: `style.css` carried a leftover `#info-page-toggle-button::before { content: "📖 "; }` rule from the 2026-09-05 "full visual redesign" pass (which gave several controls decorative `::before` icons, e.g. the skill tree's `🔓` unlock icon), predating this game's later migration onto the shared `info_page.py` module. `info_page.py`'s `render()` only ever sets the button's `innerText` (no icon, by design — see that module's docstring) and no other one of the 8 games has an equivalent CSS rule on `#info-page-toggle-button` (confirmed via `grep -rn "info-page-toggle-button" games/*/style.css` — only this game had a match), so this button was rendering with a book-icon prefix the other 7 games don't have. The icon happened to visually echo the *static* `📖 How to Play` button label a few slots over in the same toolbar (that one's icon is baked into its own HTML text, which is fine — it isn't the shared component) — coincidence, not a deliberate pairing; nothing referenced or explained the info-page icon anywhere in this file or `game.py`.

**Fix:** deleted the `#info-page-toggle-button::before` rule from `style.css`. No `game.py`/`index.html` change needed — the button's id, class list, and static "Loading..." placeholder text already matched the other 7 games exactly; only this one bespoke CSS icon differed. Verified live via the shared `hub-dev-server`: the toggle now reads plain "The Real Story" / "Hide The Real Story" with no icon, matching Canopy/Grid (both spot-checked live in the same pass) and the other 5 games (confirmed via code/grep — identical static markup, identical `render_info_page()`/`on_toggle_info_page()` wrapper calling straight into `info_page.render()`/`info_page.toggle()`, no other CSS override anywhere). 254/254 tests green (unaffected — pure CSS), `flake8 games/aftermath --extend-ignore=E501` clean.

## Legacy weathering scars (V-CD-6, completion audit section N)

The completion audit found a real gap: the original Pass-2 legacy-system idea (`## Iteration Notes -- Pass 2` above) explicitly described "a visual marker in the settlement referencing its history," but what E4 actually built (the per-game backlog pass above) was only `legacy_event_counts` rendered as a text chip row (`legacy-history-chip` spans, e.g. "🌊 Flood ×2") -- no visual marker on the settlement itself. The user was asked to decide and said "you can decide."

**Read first, to confirm there was a genuine gap and not just a naming coincidence:** `index.html`'s `.settlement-visual` *is* a real illustrated element (a small CSS skyline: sky gradient, four buildings, a resilience-shield dome, a ground strip), and it already carries two kinds of history-driven visual state -- `.settlement-damage` cracks (reactive only to the *current* run's last-resolved event category, cleared every new run) and E15/round-2's `.settlement-badge` rooftop dots (one per unlocked skill, plus a "toughest run" badge, all *skill-tree/achievement* history, not climate-event history). Nothing on the settlement reacted to `legacy_event_counts` -- the one piece of cross-run climate history that Pass 2's own idea was actually about. Confirmed this was a real, not cosmetic, gap.

**Decision:** add a third, small visual layer to the same settlement art -- a short CSS-drawn "weathering scar" (a cracked-texture strip using the same `repeating-linear-gradient` technique as `.settlement-damage`) along the settlement's ground line, one per event *category* (weather/non-weather/social, reusing `EVENT_CATEGORY` and the exact hues already established for `event-category--weather/non-weather/social` elsewhere on the page), escalating through three visible tiers as that category's aggregated `legacy_event_counts` total climbs (`legacy_scar_tier()`: tier 1 at 1+, tier 2 at 3+, tier 3 at 6+, tier 3 alone gets a soft pulsing glow). Deliberately **per category, not per exact event type** -- six more rooftop-style dot badges stacked on top of the eight skill/toughest badges the settlement already carries would be exactly the "everything looks very crowded" failure mode the UI-decluttering pass above was written to avoid, and the category grouping reuses an identity (color) the player already recognizes rather than inventing a sixth. No new art asset and no new persistent storage -- `legacy_category_totals()`/`legacy_scar_tier()`/`legacy_scar_tiers()` are pure functions derived from the already-persisted `legacy_event_counts` dict, the same source the E4 chip row already reads.

Implementation: three new `aria-hidden` divs inside `.settlement-visual` (`#settlement-legacy-scar-weather/-non-weather/-social`), a `.settlement-legacy-scar`/`--tier-1/2/3` CSS block in `style.css` positioned along the ground line so it can never collide with the rooftop badges, and one small loop in `render()` (right after the E4 chip-row loop it sits next to) that clears and re-applies the matching tier class per category every render. Covered by a new `tests/test_legacy_scars.py` (category aggregation, tier thresholds at the exact boundary counts, and `render()`-driven classList checks across zero/one/two completed runs, including a stale-higher-tier-doesn't-stick check). Full pytest suite (246 → 254 tests) and flake8 stayed clean throughout.

Verified live via the shared `hub-dev-server` (fresh tab, since the port was already in use): drove `legacy_event_counts` up directly via `pyodide.runPython` (flood/heatwave/storm, supply_chain, and civil_unrest at varying counts) and called `render()` -- all three category scars appeared with the correct tier class (verified via `classList` and visually, via a temporary debug-only `transform: scale(3)` zoom on `.settlement-visual` to inspect the small ground-line marks up close), the civil-unrest scar at count 8 showed the tier-3 pulsing glow, and a fresh/untouched settlement showed all three scars fully transparent (no tier class). Zero console errors throughout.

## Export-progress shared helper (Z8, site-wide goal)

`planning/TODO.md`'s Z8: E12's export/import progress code now runs on a
new shared `shared/export_progress.py` (the base64<->JSON codec plus the
"is this even a dict" structural check), rather than hand-rolling its own
copy of that logic — the same shared module SOL's A17 stats code also
migrated onto in the same pass, since both games turned out to be two
real-world shapes of the same "portable progress-code" pattern (E12: a
structural bundle, replace-on-import; A17: flat counters, monotonic-max
merge — see the shared module's own docstring for why one shape wasn't
forced onto both).

Pure refactor, no player-visible change: `export_progress_code()`/
`import_progress_code()` keep their exact same signatures, the exported
code's shape (no prefix, same bundle keys) and `progress_summary_text()`
are untouched, and the Backup/Transfer Progress panel's UI/copy is
unchanged. `game.py` now does `import export_progress` (loaded into
Pyodide's virtual filesystem by `index.html` the same fetch-then-
`FS.writeFile` way `info_page.py` already is) and the top-level `import
base64` was removed as now-unused. No `changelog.json` entry added, since
nothing a player sees or does changed.

Verified: full pytest suite (257/257) and `flake8` clean. Live via
`hub-dev-server`: exporting real (non-zero) skill-tree/knowledge state
produced a real decodable code, re-importing it round-tripped correctly,
and a malformed pasted code failed soft with the existing status message
— zero console errors throughout.

## Screen-reader accessibility audit (Z15, site-wide goal, planning/TODO.md)

Static-analysis audit (grepping/reading `index.html`/`game.py`, no live screen
reader in this environment — same audit-only method the colorblind-safety
passes already established for this hub) of the achievements and settings
panels: toggle-button accessible names, panel role/heading semantics, focus
order on open/close, keyboard reachability of interactive elements, and
checkbox/label association.

**No real gap found — no change made.** Checked against the same candidate
list as every other game in this pass:
- Both toggle buttons (`#achievements-toggle-button`, `#settings-toggle-button`)
  already carry descriptive visible text, a sufficient accessible name on its
  own — no `aria-label` needed.
- The settings panel's own title is already a real `<h2 class="settings-panel-heading">`
  (this game was already ahead of four sibling games in this hub that had it
  as a plain, heading-nav-invisible `<p>` — fixed there this same pass), so
  it's already reachable via a screen reader's heading-navigation mode.
- The achievements panel itself has no heading of its own, but is adequately
  labeled by the toggle button's own visible text immediately above it — the
  same "plain semantic markup is enough" call this hub's colorblind-safety
  audits already made for comparable cases.
- No focus-trap exists anywhere in this hub, and none was warranted here:
  clicking the toggle button never moves focus itself, so it naturally stays
  on that same button when the panel opens or closes.
- Every interactive element inside both panels is a real `<button>`/`<input>`
  (confirmed via a site-wide grep for `.onclick =` assignments and
  `createElement("div")` calls with a wired click handler — none found).
- The reduced-motion checkbox is properly associated with its label
  (`<label class="settings-checkbox-label" for="reduced-motion-checkbox">`
  wrapping the input).

No code changed; ran as the baseline check this pass calls for regardless
of verdict.

## Reset-confirmation migration to shared ConfirmDialog (Z22, site-wide goal)

`planning/TODO.md`'s Z22 audit flagged this game as one of two (SOL's
Reset This World/Prestige is the other) whose irreversible-action
confirmation predates `shared/confirm-dialog.js`: Reset Skill Tree (E13)
used an in-UI two-click "arm, then confirm" pattern (click once to arm,
click again to actually reset — see the now-superseded comment this
replaced) rather than a modal, chosen back when the shared widget didn't
exist yet and a self-contained approach avoided needing a new `window`
global under the fake-DOM test harness.

Migrated to the shared ConfirmDialog via the same `_confirm_dialog_ask()`
helper shape as Grid/Herd/Loop/Trade Empire/SOL's own copies — falls
through to running the reset immediately if `window`/`window.ConfirmDialog`
isn't available, matching every other game's fallback and the pytest
fake-DOM harness's default. Added `shared/confirm-dialog.js` to
`index.html` (never included before). The refund total, previously shown
by silently changing the button's own label after the first click, now
states itself directly in the dialog's message
(`reset_refund_total()` unchanged). `on_reset_skill_tree()` also gained an
explicit early return when nothing is unlocked, matching every other
game's "never even ask when there's nothing to lose" convention — the
render-time `disabled` state already prevented a real click getting here,
but the guard makes the handler correct on its own terms too. The old
`skill_tree_reset_pending` flag and its `_clear_skill_tree_reset_pending()`
call sites (scattered across every other skill-tree-mutating handler) are
gone entirely — a real modal doesn't need a same-session "cancel by doing
something else" escape hatch.

Tests: 254 → 257 (`tests/test_confirm_dialog.py`, new — 4 tests covering
the dialog-gated path: message/id, cancel leaves state untouched, confirm
resets and fully refunds, and the nothing-unlocked no-op case). Existing
`test_backlog_e2_e20.py`/`test_backlog_wave2.py` tests that drove the old
two-click flow directly were updated to match the new single-click
(no-dialog-faked, immediate) and dialog-faked-and-confirmed shapes. All
green, `flake8` clean. Live-verified via `hub-dev-server`: unlocking a
skill then clicking Reset Skill Tree shows the dialog with the correct
live refund total in its message; Confirm resets `skill_tree.unlocked` to
empty and fully refunds `knowledge_points`. Zero console errors.

## Print-friendly summary (Z21, site-wide goal)

`planning/TODO.md`'s Z21: a shared `media="print"` stylesheet
(`shared/print-summary.css`) so printing the page while a game's
end-of-session summary is open produces a clean paper page instead of the
site's dark space theme (which prints as blank/near-blank on most
printers) plus a pointless copy of the nav/ad bar/toolbar/starfield. The
shared file works off one convention: whatever element the game's own
summary lives in gets a `print-summary` class, and the stylesheet hides
everything else on the page (`body * { visibility: hidden }`, then
un-hides `.print-summary` and its descendants), strips
gradients/glow/`backdrop-filter` in favor of plain dark-on-white, hides
any buttons/inputs inside the summary itself, forces open any collapsed
`<details>`, and adds `page-break-inside: avoid` on the summary's own
direct-child blocks.

**Applied here:** `index.html` gained
`<link rel="stylesheet" href="../../shared/print-summary.css" media="print">`
right after the existing `ad-bar.css` link. The target here is
`#run-summary-panel` — E11's "a proper end-of-run summary" (final
resilience/growth/damage stats, the full event-by-event breakdown, and
the extended epilogue when one applies), which is what the game's own
code comments already call the run summary, distinct from the terse
one-line `#run-summary-display` score sitting just above it. Gained the
`print-summary` class alongside its existing `run-summary-panel` class.
`render()` only ever calls `run_summary_panel.innerHTML = ""` and
re-appends children — it never touches the element's own class list — so
this survives every re-render untouched. Purely additive: `media="print"`
never applies on-screen, and no `game.py`/on-screen markup changed.

**Verification method used:** this sandbox has no print-to-PDF affordance,
so per this task's own guidance, verification was done by confirming the
stylesheet loads with `media="print"` and that its selectors have real
targets in the live DOM, rather than a literal print render — same method
as Canopy's Z21 pass (see that game's CLAUDE.md for the detailed
DOM-selector checks run against a structurally similar panel).
`python3 -m pytest games/aftermath/tests -q` stayed at 257/257 (pure HTML
class/link addition, no Python touched).

## 320px mobile-viewport audit (Z18, site-wide goal, planning/TODO.md)

Checked at a genuine 320px viewport (narrower than the original 375px
mobile pass) via the Claude Browser tool's `resize_window`: tutorial,
Achievements, Settings panels, the mobile-docked "Face Next Event" button,
plus a full-DOM `scrollWidth`/`clientWidth` sweep. Audited, no change
needed — `document.documentElement.scrollWidth` never exceeded 320 in any
state checked, and the docked button sat correctly at 288px wide (16px
margin each side), unlike Grid's/Continuum's docked buttons which had a
real `width: 100%` bug — Aftermath's own mobile-dock CSS already sets
`width: auto` there. The top `#mobile-hud-bar` strip's own `overflow-x:
auto` is the same deliberate scroll-not-clip idiom Canopy's Z18 section
documents, not a bug.

## Difficulty-aware achievements audit (Z27, site-wide goal)

Checked `game.py` for anything resembling a player-facing hard-mode/
difficulty toggle (grep across "difficulty", "hard mode", "scenario",
"challenge", "opt-in") — the only hit is E7's severity-scaling curve
(`SEVERITY_VARIATION_RANGE_PER_LIFETIME_RUN`/`lifetime_severity_
widening()`), and it is not a toggle at all: it's an automatic function of
`skill_tree_strength()` and lifetime run count, both of which the player
influences only indirectly through ordinary play, with no on/off control
or difficulty picker anywhere in the UI. **Aftermath has no player-facing
difficulty toggle to audit — not applicable.** No code touched.

## Achievement-progress bar in toolbar (Z-extra/A10, site-wide goal)

Already satisfied — see the existing toggle-button label. `#achievements-
toggle-button`'s `innerText` already reads `"🏆 Achievements (N/M)"` via
`update_achievements_display()`, called from the main render loop, so the
live earned/total count is visible in the toolbar before the panel is
ever opened. No code change needed here.

## "What's new since you played" banner (Z24, site-wide goal)

A new shared `shared/whats-new-banner.js` -- deliberately distinct from
this game's own in-game "What's New" changelog PANEL above (opt-in,
player-triggered, always shows the full history from scratch). The
banner instead appears automatically on page load, but ONLY for a
RETURNING player who has missed real entries since their last visit: it
diffs this game's `changelog.json` against
`localStorage["whats-new-seen:aftermath"]` (the date string of the
newest entry already shown) and lists just the new ones, not the whole
log. A first-ever visit silently marks the current changelog as seen
rather than dumping the full history on a brand-new player. Reuses the
same `window.CHANGELOG_JSON` global this game's own changelog panel
already fetches -- no second network request. One `<script
src="../../shared/whats-new-banner.js" data-game-id="aftermath">`
include, added right after `shared/last-played.js`'s own include. See
root `CLAUDE.md`'s Working notes for the full write-up -- shared
infrastructure, documented once there rather than duplicated across all
12 games' own files.

## Keyboard-shortcut convention: ?/Esc (Z4, site-wide goal)

Wired via the new shared `shared/keyboard-shortcuts.js` -- one script
include plus one `KeyboardShortcuts.init({panels: [...]})` call at the
end of `index.html`, listing this game's real toggle-button + hidden-
panel pairs: How to Play, Settings, the Info Page, Achievements, Past
Runs, and What's New. `?` opens a small floating shortcuts-help overlay;
`Esc` closes it and clicks the toggle button of whichever listed panel is
currently open, reusing each panel's own open/close logic. The legacy-
history panel and the run-summary panel aren't in the list -- both are
shown by game state/run-completion, with no player-clicked toggle button
to reuse for a generic Esc close.

## Climate scenario pack (E17a, 2026-09-26)

Four selectable event schedules (`SCENARIOS`): the Classic mix (the original, and the default, kept as the same list object so nothing else changes) and Coastal, Inland and Urban variants that shift which shocks dominate (coastal: two floods and two storms; inland: two heatwaves and broken supply lines; urban: two infrastructure failures and two civil unrests). Every schedule is 7 events long and within about 12% of the classic run's total base damage (Coastal 277, Inland 260, Urban 245 vs Classic 265) so the damage-vs-starting-resources balance the skill-tree tests are tuned against still holds; only which shocks arrive, and in what order, changes. `RunState(scenario=...)` builds its schedule from the chosen scenario (Extended Run doubles it; unknown names fall back to classic). A Scenario selector shows before a run's first event and between runs: changing it before the first event swaps the current run, and a new run reads it at start; mid-run it is hidden and ignored. Save: `scenario` written only when not classic, validated on load. Note the run-1-versus-latest progress comparison mixes scenarios if you switch between them, since totals differ by design. 257 -> 271 tests (`tests/test_scenarios.py`); verified live (coastal swapped the schedule, the blurb updated, the selector hid mid-run). E17b (named real locations) still builds on this.

## Societal memory (E29, 2026-09-26)

A settlement that comes through a run in ruin does not forget. When a run completes and pays out with a score at or below `VERY_BAD_RUN_SCORE` (10), the event CATEGORY that did the most total damage in it (`worst_damage_category()`) becomes a permanent memory (`societal_memory`, kept per browser in localStorage like the skill tree, key `aftermath_societal_memory_v1`, validated on load). Each memory reduces damage from that category via `category_mitigation_bonus()`, stacking with the skill tree but still capped by `MAX_MITIGATION`: 25% for non-weather shocks (supply chain, infrastructure), because the tree has no specialization for that category at all, so this is the only dedicated protection it can ever get ('a unique defensive skill not otherwise available'); 15% for weather and social, where the tree already offers upgrades. It is earned, not bought, so it is not a `SKILLS` entry and does not touch the tree's counts or achievements. A one-time callout names what the settlement now remembers the round the run ends, and a persistent line lists the memories. A rough-but-alive run never triggers it. 271 -> 286 tests (`tests/test_societal_memory.py`); verified live (a ruinous supply-chain run stored non-weather and showed the callout).

## Resilience mentor (E27, 2026-09-26)

An OPTIONAL guided mode, off by default and remembered per browser (`aftermath_mentor_v1`), separate from the one-time tutorial: a checkbox under the legacy line shows one inline sentence of advice, `mentor_suggestion(run)`, that reads the live run and says what it would do and why. Rules are checked in order and the first that applies wins: an opening note before anything is bought (what resilience and growth each do, and which event comes first); a warning when the next event's expected damage (`expected_next_event_damage()`) would take all your resources, split by whether you can afford resilience; no resilience yet; no growth after the second event; otherwise a steady-position note with the next event's cost and how many remain; and after the run ends a pointer to the skill tree. Advice only: it never acts for the player and never changes any number or state (tested), and the hint re-renders with every state change. 286 -> 299 tests (`tests/test_mentor.py`); verified live (opening advice, then the no-resilience warning after the first event, choice persisted).

## Resilience curriculum (E19, 2026-09-26)

A guided sequence of five lessons (`CURRICULUM`), each a run with one specific goal that teaches one idea: First steps (finish with resources in hand), Resilience first (3+ resilience), Growth pays (2+ growth and more than you started with), Balance (2+ growth, 2+ resilience, 100+ resources), and The coastal test (Coastal scenario, from E17a, with resources in hand). Strictly in order: only the CURRENT lesson can be completed, judged on the run's final state when it pays out (`note_curriculum_run()`, inside the same award guard as the knowledge payout, so replaying a stale run number can never pay a lesson twice). Progress is a plain count kept per browser (`aftermath_curriculum_v1`, clamped to 0..5 on read), a line under the legacy text shows the current lesson and goal and, once, the lesson just completed with its idea. Lessons never change any number in a run. 299 -> 311 tests (`tests/test_curriculum.py`); verified live (a genuinely new run advanced lesson 1 and showed lesson 2).

## Hardest-schedule leaderboard (E23, 2026-09-26)
When a run completes with resources left, `_report_hardest_schedule()` sends its `average_severity(event_log)` (rounded to 3 places) and `run N` to `window.NoyvjLeaderboard` (shared/leaderboard.js, mounted under the legacy history panel), which submits only for a signed-in, opted-in player and remembers the personal best. Run 1 is always exactly 1.00x so only later, harsher runs can climb. Backend board `aftermath/hardest_schedule`. Tests: `tests/test_leaderboard_report.py` (3).

## Community resilience index (E9, 2026-09-26)
`get_state()` gains a write-only `skill_tree_strength` (`skill_tree_strength()`, never read back; the save-system test pins the key set), whitelisted in `app/stats.py`. `shared/community-index.js` (a data-template script under the legacy history panel) reads `/stats/games/aftermath` and shows mean and median across players, hidden when there are too few saves. Needs the next backend deploy for the whitelist. Test in `tests/test_leaderboard_report.py`.

## Named real locations (E17b, 2026-09-26)
Four more `SCENARIOS` entries under a 'Real places (simplified)' group in the selector: San Francisco (three infrastructure failures, two heatwaves, one flood, no storm: earthquake and wildfire mapped onto infrastructure and heat), Houston (two storms, two floods), Phoenix (three heatwaves) and Chicago (two storms, heat, flood). The game has only six event types, so each is a deliberate simplification and the blurbs say so. Same rules as E17a (7 events, total base damage 245 to 283 vs classic 265, within 12%); nothing else changed, saves and validation reuse the `scenario` key. Tests added to `tests/test_scenarios.py` (315 -> 317).

## In the real world (W2-aftermath, 2026-09-26)
`REAL_WORLD_EXAMPLES` holds one real example per event type, every figure read from the linked Wikipedia page on 2026-09-26 (`REAL_WORLD_READ_DATE`) and nothing recalled: Room for the River (2006 to 2015, 2.2 billion euros, about forty projects, after the 1993 and 1995 floods), France's National Heat Wave Plan after the 2003 heat wave (over 70,000 deaths in Europe, 14,802 in France), Bangladesh's Cyclone Preparedness Programme (1973, 55 thousand volunteers; the page gave no death-toll comparison so none is quoted), the 2021 Suez blockage (six days, at least 369 ships queuing, about 9.6 billion dollars a day per Lloyd's List), the 2003 Northeast blackout (55 million people, a software bug stalling an alarm system for over an hour), and Christchurch's Student Volunteer Army (13,000 students a week at peak, over 360,000 tonnes of silt) for civil unrest and community strain. `render_real_world()` shows the note for the event last faced (else the next), with an external link and the read date; it changes no number. Tests: `tests/test_real_world.py` (5; 317 -> 322). User direction: SOL, Trade Empire and Le Champ were dropped from the real-world ask.

## Y11b light-theme polish (2026-09-27)

Method: a computed-style WCAG scan run in a real browser with the light theme on (walks every visible element with text, composites the ancestors' backgrounds including gradients, compares against the computed text colour, flags below 4.5:1 for normal text and below 3:1 for large text; also flags meter/track/tile fills that sit within 1.5:1 of their parent and dark surfaces left under the light theme). Disabled buttons are excluded (WCAG exempts inactive controls) and counted separately. It was run on the fresh game and again after playing, with every panel opened one at a time, and finally with every `[hidden]` element force-shown to catch panels a normal session does not reach. Screenshots in this environment were unreliable, so the scan output is the evidence, not eyeballing.

**Found (before):** 12 text groups: the four `.status-line` "dark glass" pills (`#resources-display`, `#resilience-display`, `#growth-display`, `#knowledge-points-display`, ID-selected so the shared light layer could not reach them) kept a near-black fill under dark text (2.4:1); the primary "Face Next Event" button's white label on a mid-brown gradient (4.24:1); the info "i" (1.23:1); dimmed `.skill-practice`, meter labels and back link (3.3-4.3:1). After play: the selected feedback button (dark text on dark green, 1.34:1) and the amber non-weather event colour on past-run lines (4.27:1).

**Fixed:** a `Y11b` block at the end of `style.css`, all under `html[data-theme="light"]`: light pills, a deeper primary gradient, captions at full opacity with a deeper slate, feedback button text, and deeper weather (blue), non-weather (amber) and social (violet) event colours. The three category hues are kept, so the cue (hue plus the label text beside it) still holds, and `.severity--mild`'s dimming is softened from .7 to .85 on light so mild events stay readable.

**After:** 0 flagged text and 0 flagged fills on the fresh game, after 20-30 events with skills unlocked and pinned, and with every hidden element shown. Exceptions: disabled buttons (skill unlocks before you can afford them, exempt), the gradient-clipped `h1`, and toasts (dark in both themes). The settlement illustration (`.settlement-visual`, dark night-sky scene with glowing windows) is intentionally left dark: it is a scene, not UI, and its dark sky is what the glow and damage marks are drawn against. `tests/test_light_theme.py` pins the block.

## Desktop boot (PC version, 2026-10-07)

`games/aftermath/pc.html` is the Desktop boot: the same game over the same `game.py` and saves (same `game_id`), laid out for wide windows with a mouse. **Never edit it by hand**: it is generated from `index.html` plus `pc-config.json` by `scripts/generate-pc-pages.py` (run it after changing either; `--check` and the shared tests fail if it is stale). No rule, state or save change, and `game.py` is untouched. Per-game files: `pc-config.json` (what moves where), `pc.css` (layout, all under the pc layout), `pc.js` (`window.AFTERMATH_PC_TUTORIAL_STEPS`, which `index.html` uses when present, plus a small Escape fix for the `?` list). `index.html` gained only the `layout-pref.js` tag and the `AFTERMATH_PC_TUTORIAL_STEPS ||` fallback.

- **Layout.** No page scroll. Top bar: back link, title, three icon buttons (Achievements, Past Runs, Settings) and the Menu (Esc). Under it a strip of readout chips mirroring the original lines (event number, Resources, Resilience, Growth, Knowledge), which keep updating by id inside a hidden holder (Knowledge also stays in the skill tree). Stage: the Resilience mentor checkbox, then the settlement card (`#status`, kept whole because the damage scars and event icon rely on CSS sibling selectors from `#last-event-display` / `#next-event-display`): the settlement picture on the left (zoomed 1.3x to 3.5x with the window, because it is drawn in fixed pixels), the next event, expected damage, last event, mitigation meter and knowledge preview on the right, and the end-of-run breakdown spanning the bottom (the stage scrolls when it is long). Under the card: runs completed, the legacy line and chips, societal memory, the curriculum lesson and the mentor hint, then the hotkey bar (sticky at the bottom of the stage). Right column (scrolls on its own): the investments, Face Next Event / Start New Run and the Scenario and Extended Run controls pinned at the top, then the permanent skill tree, one skill per row.
- **Windows from the Menu.** Community (the resilience index and the hardest-schedule leaderboard), Backup / transfer progress, About Aftermath (tagline and context blurb) and Send feedback; plus How to Play, Achievements, Past Runs, What's New, Settings and The Real Story as before (the "In the real world" note is moved into the Real Story window). The Menu also holds the tutorial, the Story toggle, Fullscreen and the Classic layout switch.
- **Extended Run toggle** is still hidden until a run completes (the site-wide `[hidden]` rule); the Desktop CSS never sets a `display` on it.
- **Desktop tutorial.** `pc.js`: 12 steps pointing at the chips, the settlement card, the pinned decision tiles, the mitigation bar, Face Next Event, the knowledge line (the skill tree itself is taller than the column, so a spotlight on it would be off-screen), the comparison line, the Start New Run button (hidden until a run ends, so that step shows centred, as in Classic) and the Menu; the shared tests check every selector exists.
- **Notifications / hotkeys.** `notify` is null: Aftermath has no log list (its run log is the end-of-run breakdown). Only `?` and Esc are real hotkeys, so the hint bar lists those. MobileHud/MobileDock stay as they were (both only act at 640px and narrower; the HUD bar is hidden by CSS on the Desktop boot).
- **Known limits.** The mitigation meter's tutorial spotlight is a thin sliver while mitigation is 0 (the same in Classic). The settlement picture is zoomed with CSS `zoom`. At 1920x1080 the stage has spare room below the history lines. Below about 960px wide the side column narrows to 21rem; phones and narrow windows are meant to use Classic. The `?` overlay is the shared one, not a shell window. Verified live at 1440x900, 1920x1080 and 1024x700 in dark and light themes with scripted play (a full 7-event run, a new run, the mentor on); no human playthrough. 325 tests unchanged.

## Round-3 batch (2026-10-07, planning/TODO.md "GE + E. Aftermath")

Built: **E-12** Disaster Codex (`codex-panel`; one page per event type with times faced, average/lowest/worst damage, best mitigation, Flawless count and, once faced, the sourced real-world note; completion X/6, `codex_complete` achievement), **E-1** Lifetime Stats (`stats-panel`: damage by category, average mitigation per type with best/worst matchup, KP over time, average score by skill-strength band, each bar with its numbers written beside it), **E-15** x1/x5/Max step row (one click buys 1, 5 or as many as affordable; x5/Max never buy resilience past the 85% cap; choice kept in `aftermath-invest-step`), **GE-18** undo (`undo-allocation-button`, one undo per click, cleared by Face Next Event and by a load, never saved), **GE-15** Flawless Defense (event damage at most 15% of its base = mitigation at the cap against a typical or milder event: +1 knowledge per flawless event at run end, `flawless_defense` achievement, a hint line naming the limit for the coming event), **GE-13** prevented-damage line with held-streak (2+ events preventing at least half the damage) and a count-up in `ui.js` (static under reduced motion), **E-23** knowledge itemisation in the end-of-run panel plus a parenthetical on the live preview, **E-24** Copy run summary (clipboard, falling back to a text box), **E-27** live tab title, **E-5 (partial)** an aria-live announcer for every investment, undo and event resolution, **E-14** keys in `ui.js` (1/2 invest, Enter resolve from the bare page, U undo, T tree, H/C/S panels; listed in the "?" overlay and the Desktop hint bar), **E-16** High contrast and Readable font in Settings (`settings.js`, both themes, included in Reset to Default).

Deviations worth knowing: the Flawless threshold is 15% not the 10% in the TODO text, because mitigation is capped at 85% and the severity multiplier is at least 0.85 for a fresh settlement, so under 10% was unreachable. Mitigation, prevented damage and flawless status are derived from each stored event_log entry (base damage x severity versus damage), so no saved field was added; only run_log_history entries gained `skill_strength` (older logs are left out of the band stat). The undo does not roll back achievement flags already set by the undone click. `RunState.invest_resilience/invest_growth` gained a `record` argument (default True) and `allocation_history`; `invest_steps(kind, step)` is the bulk path. New element ids exist in both pages; Codex and Stats are Desktop windows and Menu entries (Records). Tests 325 -> 387 (`tests/test_round3_oct7.py`; `fakes.py` gained setAttribute/getAttribute).
- Wiring pass 2026-10-08: the run-summary actions (beside Copy run summary, which still copies the full event-by-event text) carry the shared Copy result button (`copy_result_fields()` in game.py feeds `shared/copy-result.js`; mounted by the inline script at the end of index.html), earned achievement cards get a Share button (`shared/achievement-share.js`), the head carries the Open Graph/Twitter block and JSON-LD from `share/meta/aftermath.html` and `share/jsonld/aftermath.json`, and the How to Play and Info panels end with a Credits link. Pins: `tests/test_wiring_oct8.py`.

## Fourth event category: health (FY-3, 2026-10-09)

A new category, `health`, with one event type, `heat_mortality` ("Heat-Health Emergency", 🌡️, base damage 36, teal `event-category--health`), for the case where heat harms people directly. **Design choice: an opt-in scenario, not a change to the base schedule.** The Classic mix stays exactly as it was (still the baseline for the run-1-versus-latest comparison, every saved run, and the hope-angle and skill-tree tests tuned to its 265 total damage). The new `heat_season` scenario (heatwave, heat-health, supply chain, infrastructure failure, heat-health, flood, civil unrest; 7 events, 247 total) is chosen from the existing Scenario selector, so it needs no new save field (`scenario` is already written and validated) and old saves load unchanged. Existing named scenarios were not edited either.

- **Mitigation:** general resilience and early warning apply. The tree has no health specialization (adding a skill would change `full_skill_tree` and every "X/7 skills" count for existing players), so the only dedicated protection is societal memory, which gains a `health` entry (25%, like non-weather) earned by a ruinous run.
- **Codex:** `EVENT_LABEL` now has 7 types, so the codex shows X/7 and the new locked page says it only arrives in the Heat season scenario (`event_source_hint()`). `codex_complete` ("Seen It All") is now defined on `CODEX_CORE_TYPES` (the original six) so nobody who earned it loses it; two new achievements, `heat_health_faced` and `codex_full_record` (all seven), cover the new page. Legacy counts, `legacy_events` and run logs need no migration (unknown types were already ignored and the new one is simply absent in old data).
- **Also:** a fourth settlement scar (`#settlement-legacy-scar-health`, in both pages), the settlement damage marks react to the health class, the Stats panel shows a Health damage row only once it has damage, the high-contrast and light-theme colours, and the real-world note (1995 Chicago heat wave, 739 heat-related deaths over five days, read 2026-10-09; examples may carry their own `read` date).
- Tests: `tests/test_heat_health.py` (schedule, damage, mitigation, societal memory, codex, achievements, legacy and stats, save round trip, old-save load); existing codex, scar and scenario tests updated for 7 types and 4 categories.

## Schedule strip (E-17, 2026-10-09)

`#schedule-strip` (an ordered list inside `#status`, so it is in the Desktop stage with no config change) shows every event of the run as a chip: number, icon, name, the category colour (the `event-category--*` classes, so high contrast and the light theme apply) and a state mark (tick done, arrow next) with a dashed or outlined border, so colour is never the only cue. `schedule_strip_entries()` gives the numbers: done events read the stored log entry; the next and upcoming ones use the deterministic severity for this run number and the CURRENT build (`mitigation_for`), so the damage is exact and moves as the player invests. Each chip has the same plain-text sentence as its `title`, `aria-label` and `data-detail`, and `tabindex=0`; `ui.js` delegates hover and focus to copy that sentence into `#schedule-detail` and restores the next event's text on leave (nothing depends on the script). This is also the plain-text schedule list the open E-5 item asked for. Tests: `tests/test_schedule_strip.py`.

## Skill 'Helps against' lines (E-29, 2026-10-09)

`skill-<id>-helps` under each skill row (both pages, Desktop grid span in `pc.css`). `skill_helps_against()` reads `SKILL_MITIGATION_EXTRA` (the four mitigation skills: category or all events, amount) and walks the events from `event_index` onward using the same deterministic severities and the 85% cap as `resolve_next_event()`, so the saved-damage figure is exact. Starting-build skills (reinforced infrastructure, community reserves, adaptive growth) cannot change the current run (they are read when a run is created), so their line says they help from the next run. Unlocked skills show nothing (decluttering). Tests: `tests/test_skill_helps.py`.

## Damage waterfall (E-18, 2026-10-09)

`#damage-waterfall` (a collapsed `<details>` in `#status`, body `#damage-waterfall-body`) explains the last event. `RunState.damage_breakdown()` is evaluated inside `resolve_next_event()` (before the damage is applied, so later investments cannot change it) and kept in memory as `run.last_breakdown`; it is never saved, so after a load or a new run the section is hidden. It splits the mitigation into resilience, early warning, mutual aid, the category skills (`category_skill_bonus()`) and societal memory (`category_memory_bonus()`; `category_mitigation_bonus()` is now their sum), in damage points, plus the amount the 85% caps gave back, and the test pins that base x severity - mitigation + cap equals the real damage. The stacked bar shows what each source really prevented (scaled down when the cap bit) then what got through; it is `role=img` with the same sentences as its aria-label and written as lines below, so the bar is never the only carrier. Tests: `tests/test_waterfall.py`.

## Unspent-resources confirm (E-28, 2026-10-09)

Settings checkbox `#confirm-unspent-checkbox` (settings.js, key `aftermath-confirm-unspent`, default off, cleared by Reset to Default) is read by game.py (`confirm_unspent_enabled()`). `on_resolve_event()` now asks first through the shared ConfirmDialog (`_confirm_dialog_ask(..., allow_skip=False)`: the helper gained an optional `allow_skip` that is only passed when given, so existing callers and fakes are unchanged, and the dialog's own 'don't ask again' is off because the Settings checkbox is the one switch) when the setting is on, the run is not over and the resources can buy at least one unit (`unspent_confirm_message()` also names how many resilience or growth units they could still buy). The actual resolve moved to `_resolve_event_now()`; without the dialog (tests, or the script missing) it resolves immediately. Enter and the click share the path, so the key is covered. Tests: `tests/test_unspent_confirm.py`.

## Past Runs: notes, sort, filter, archive, compare (E-22, E-21, E-20, 2026-10-09)

`#past-runs-panel` now holds static controls (`#past-runs-controls`: sort, filter, Show archived, a status line), `#past-runs-compare` and the list container `#past-runs-list` (so the Desktop window and every id exist in both pages; `render_past_runs_panel()` only rebuilds the list). **Notes (E-22):** `meta["run_notes"]` (run number as a string, 140 characters, at most 500), set from a text box on each card; **archive (E-21):** `meta["archived_runs"]`; both are in `meta`, so they ride the existing progress export with safe defaults for older codes (`_sanitize_meta`) and add no storage key. Archiving only hides a run from the default list: `run_history`, `run_log_history`, knowledge, achievements and Lifetime Stats are untouched (tested). `run_log_history` has no scenario or extended field, so `run_mode()` infers them from the event log (the schedule it matches, or the schedule twice); a log that matches nothing is labelled Custom schedule. The sort, filter and show-archived choices and the two compare picks are in-memory view state. **Compare (E-20):** up to two ticked runs (a third drops the oldest) render in `#past-runs-compare` as a two-column grid of stats (with the difference) and events (harsher/gentler/different event, also marked by bold plus text, not colour). One delegated handler (`on_past_runs_event`) serves every note box, tick and Archive button, because the cards are rebuilt on each render. Tests: `tests/test_past_runs_tools.py`; older tests read `#past-runs-list` instead of the panel.

## Improvement streak (GE-22, 2026-10-09)

`record_flags()` / `improvement_streak()` work on `run_history` scores in completion order: a run is a record when it strictly beats every earlier run (the first never is, a tie does not count); the streak is how many of the latest runs in a row were records. `#improvement-streak-display` (in `#status`) shows from 2 up; `streak_log_indexes()` marks the same trailing runs in `run_log_history` so their Past Runs cards get a flame in the title and `past-run-card--streak` (a static glow, so no reduced-motion case). Derived data only, nothing saved. Tests: `tests/test_improvement_streak.py`.

## Closing line / epitaph (GE-21, 2026-10-09)

`EPITAPHS` (six buckets: ruin, flawless, rich, resilience, growth, steady; 36 lines) plus `SCENARIO_EPITAPHS` (heat season, coastal, urban). `epitaph_kind()` picks the bucket in a fixed order (ruin at 0 resources or at or below `VERY_BAD_RUN_SCORE`, then flawless, rich, resilience, growth, steady) and `epitaph_text()` picks the line deterministically from the run number (a scenario line replaces every third non-ruinous run of that scenario), so it never changes between renders. The ruin bucket is tested for a list of harsh words. It is a plain `.run-epitaph` paragraph inside the run summary panel; Settings checkbox `#hide-epitaph-checkbox` (settings.js, key `aftermath-hide-epitaph`, cleared by Reset to Default) hides it. Changes no number. Tests: `tests/test_epitaph.py`; the summary-panel child count in an older test went up by one.

## Batch 2 (2026-10-10, planning/TODO.md "GE + E. Aftermath": E-19, E-25, E-30, E-9, E-4, E-13, E-3, E-5)

All in `game.py` (the block headed "Round-3 batch 2" before the GE-18 handlers, plus the changes listed below), `index.html` (new panels, run-code script, `seed.py` and `run_code.py` written into Pyodide), `style.css`, `ui.js`, `pc-config.json`/`pc.css`/`pc.js` (Desktop windows) and `tests/test_batch2_oct10.py` (75 tests; the 41 new element ids are in `tests/conftest.py`). Nothing in `shared/` was edited.

- **E-19 tree search and filters.** `#skill-search-input` plus chips built once in `build_skill_filter_chips()` (so keyboard focus survives renders): status (All, Affordable = can be unlocked right now, Pinned, Owned) and type (Any, Weather, Social, All events, Starting build; `SKILL_GROUP`). Every search word must appear in a skill's name, effect, real-world note or type. Rows get ids `skill-<id>-row` and are hidden through `hidden`; `#skill-filter-summary` (polite live region) says how many are showing, "Clear filters" appears only while a filter is active. View state only, nothing saved.
- **E-25 allocation presets.** `meta["presets"]` (up to 8, name 24 characters, 0 to 20 units each; sanitised on load and carried in the progress export; no new storage key; "per profile" = per browser until E-10 profiles exist). `RunState.invest_preset()` buys resilience first (stops at the 85% cap like x5/Max) then growth, limited by resources, as ONE allocation record of kind `"preset"` so U undoes it as one click. Quick-apply row (`#preset-apply-row`: select plus Apply) inside the docked action bar, hidden at 640px and narrower because the dock already fills about 40% of a phone (each preset's Apply button in the Allocation presets panel does the same there); the panel (`#presets-panel`) creates, fills from "Use this turn", applies and deletes.
- **E-30 save health badge.** Every `localStorage.setItem` in game.py now goes through `_storage_write()` (never raises, remembers the last good write and the failed keys); `probe_storage()` runs at start and when recovering. `storage_health()` says `failed` (a write threw: "Not saved: ... storage is full or blocked"), `unsaved` (`unsaved_progress()` finds the skill tree, run history or meta in memory differing from what is stored, for example cleared from another tab), `saved` ("Saved Ns ago", kept fresh by a 5 s timer in `ui.js` from `data-saved-at`) or `ready`. State is words plus a mark, with a dashed border for the two warnings; a separate `sr-only` polite region is written only when the state changes. The one-click button (`#save-health-export-button`, shown only in the two warning states) shows the progress code selected in a box and tries the clipboard. The per-run save-widget state is outside this (it is not localStorage).
- **E-9 difficulty-adjusted score.** `adjusted_score(score, event_log)` = score + sum(damage x (1 - 1/severity)) over the stored entries (never below 0): "what you would have scored had every event struck at the typical 1.00x". The severity already contains the skill-strength and lifetime widening, so both are normalised away, and it needs only fields already stored, so every old run can be adjusted. Shown as `adjusted_text()` in the end-of-run stats, each Past Runs card title, the toughest-run line, the toughest-run badge tooltip (`toughest_badge_title()`), the copied summary and a new "Adjusted score" Past Runs sort.
- **E-4 run codes (shared/run_code.py + run-code.js fit, so built).** Fields: game `aftermath`; **mode** = a scenario word (`SCENARIO_CODE_WORD`: classic, coastal, inland, urban, sanfran, houston, phoenix, chicago, heatsea) plus a trailing `x` for an Extended Run, or `custom`; **seed** = the severity draw (the sender's run number, base 31 in the seed alphabet) or, for `custom`, the schedule itself (a leading 1 then each event in base 8, `EVENT_CODE_ORDER` is append-only, at most 7 events); **score** = resources left; **stats** = [adjusted score, damage taken]. `run_code_fields()` (finished runs only) feeds the shared copy box mounted from `index.html`; the shared paste box's "Play this seed" calls `start_challenge(code)`. A **challenge run** is a `RunState(normalised=True)`: no starting bonuses, no skill or societal-memory mitigation (the bonus helpers gained an optional `unlocked`/`memory` argument and `RunState._unlocked()/_memory()/category_bonus()/severity_at()` route everything through the run), severity from the code's draw at the un-widened band (`event_severity(draw, i, 0, 0)`, so both players face the same numbers). It is only allowed between runs (never throws away a run in progress), earns no knowledge and writes nothing to history, achievements' run records or the leaderboard (`_note_challenge_result()` only counts it: `meta["challenge_runs"]` plus the best score per code, 40 codes), and shows a banner, a "Leave this challenge" button and a neutral comparison ("friendly note, not a ranking"; the sender's number came from their own build). Saves: a challenge run writes `challenge_code`, rebuilt on load. A finished challenge never takes a run number: the next real run is `highest_awarded_run + 1`. Codes are client-trusted (said in the panel).
- **E-13 schedule builder.** `#builder-panel`: event library buttons (built once), a draft (3 to 7 events, move up/down, remove), save by name (`meta["custom_schedules"]`, up to 12, same-name replaces), Run it (only between runs; your tree applies), Edit, Code (a schedule-only code through E-4) and Delete. `RunState(custom_events=, custom_name=)`; the log entry gets `custom_schedule`, so Past Runs labels it "Custom schedule: name" and the new "Custom schedules" filter finds it (even when the events equal a scenario). Because the player chooses the events, knowledge is scaled by `custom_knowledge_factor()` = min(1, total base damage / Classic's 265) (built-in scenarios and Extended runs stay 1.0), custom runs are never reported to the hardest-schedule board and do not advance the curriculum. Saves write `custom_events`/`custom_name`; a malformed list falls back to a normal run.
- **E-3 purchase route planner.** `purchase_route()` visits the pinned skills in pin order, prerequisites first, skipping owned ones and duplicates; `route_rows()` gives cost, running total, the knowledge still short of what is in hand and the runs needed at `average_knowledge_per_run()` (None until a run is complete); `#route-planner` (hidden with no pins) updates on every render.
- **E-5 (finished).** Focus management for the Classic layout in `ui.js` (a panel takes focus with `role=region` and a label when it opens, the toggle button gets it back when it closes by any route including Esc; the Desktop shell already does this for its windows, so it is skipped there); arrow keys, Home/End move between visible skills (each row is a labelled group), Enter on a row unlocks, P pins (listed in the `?` overlay); a plain-text schedule (`schedule_plain_text()`, in a `<details>` under the strip). The aria-live announcer from the first pass already covered event resolutions.

Desktop: Allocation presets and Schedule builder are Menu > Game windows, Run codes is Menu > Records, the save badge is in the stage zone; the three panels are `<details>` that `pc.js` opens by default (their summary line is hidden in a window). `pc.html` regenerated.

Not done / notes: the skill tree map (E-2) and ranks (E-11) need W-3's UI wired in and were not part of this batch. The quick-apply preset row is hidden on phones (above). `sw.js` was not touched: `shared/run-code.js`, `shared/seed.py` and `shared/run_code.py` are new fetches for this game, so they belong in the precache list (main session). Tests 477 -> 552.

## N-2: the first seasonal event, Halloween "Night of Storms" (2026-10-10)

The first event built end to end on the shared W-4 groundwork. An inline script in `index.html` (after `last-played.js`) calls `NoyvjSeasonal.init({game: "aftermath", events: {halloween: {...}}})`: the banner shows only inside the Halloween window (about 25 Oct to 1 Nov; `?event-date=2026-10-31` tests any day), the task is "finish one run with resources left" (goal 1). `game.py` calls `window.aftermathRunFinished(resources_left)` once when a real run completes (inside the `run_number > highest_awarded_run` guard, so replaying a stale save cannot count twice); the page counts it in `localStorage["aftermath-season:<badge id>"]` and the shared script grants `halloween-<year>` (hub contract R2-Z23b, also written to `event_badges_v1` for the hub). `onGrant` calls `set_event_badges(json)`, so the badge list lives in `game.py`'s `event_badges` and rides the save as `event_badges` (only when non-empty); `load_state()` validates it (`_clean_event_badges`: lowercase slug ids up to 64 characters, label 1 to 80, at most 40) and hands it back to `window.aftermathAdoptBadges`. Tests: `tests/test_seasonal_event.py` (6) and `shared/tests/test_aftermath_halloween_browser.py` (4). No numeric reward and no backend.

## AN-13: Move a point (2026-10-11)

`SkillTreeState.move_check(from_id, to_id)` / `move()` swap one owned skill for one not owned for `SKILL_MOVE_FEE` (1) knowledge plus the price difference (a cheaper skill hands the difference back). Refused, with a plain-words reason, when: either id is unknown or they are the same, the first is not owned, the second already is, another owned skill needs the first (`prereqs`), the second needs the first, or the balance would go negative (the message says how many knowledge short). `lifetime_knowledge` never changes and the new set is saved at once. UI: the `<details id="skill-move">` above the skill filters (two selects, a button, a polite status line; hidden until something is owned), rendered by `render_skill_move()` from `render()`. It is the only way to change an owned skill: there is still no refund and no reset. Tests: `tests/test_skill_move.py` (10).

## E-2 skill map, E-11 skill ranks, GE-16 unlock reveal (2026-10-11)

Built on the shared skill-tree rules (`shared/skill_tree.py`, W-3), loaded into Pyodide from `index.html` next to `seed.py` and `run_code.py` and imported as `shared_skill_tree` (the game's own `skill_tree` is the `SkillTreeState`, so the names differ). **`shared/skill-tree.js` and `.css` are deliberately not loaded**: that renderer is a branch-by-branch list, which would be a third copy of what Aftermath's own skill list already is (with pins, 'helps against' and ETAs); the map is a different view the shared component does not provide. `SkillTreeState`, `SKILLS`, the storage key and its format (`knowledge_points`, `unlocked`, `lifetime_knowledge`) are untouched. `SKILL_TREE_DATA` describes `SKILLS` to the shared module (branch = the E-19 group, `requires` = `prereqs`); because the shared module counts "earned minus spent" and Aftermath keeps a spendable balance, the map passes `earned = balance + spent`, so a move (AN-13) or a reset never makes them drift (tested). `skill_status()` = shared `status()` and agrees with `can_unlock()` in every state (tested).

- **E-2 map.** `<details id="skill-map-panel">` after the skill tree (Classic) and Menu > Game > Skill map (Desktop window, `pc-skillmap-panel`, opened by default, `pc.js`). Tiers are columns (the shared module's depth), rows follow `SKILL_MAP_ORDER`, so the four starting skills sit left and the three specialisations right (`skill_map_layout()`, pinned: every node has its own place, prerequisites are always to the left). Nodes are real buttons, built once by `build_skill_map()` and then only updated in place by `render_skill_map()` (so keyboard focus and the pan/zoom survive every render). Each node shows a glyph (check, diamond, hollow diamond, small square), a border style (thick solid, solid, dashed, dotted), the **state word** (Owned, Available now, Not affordable yet, Locked), cost and type, the rank, and "Route step N"; its accessible name carries all of that. Selecting a locked skill (click, or Enter on the focused node) lights its **route**: `route_to()` = every missing prerequisite, all the way down, then the skill, sorted by tier then catalogue order. A skill needs ALL its prerequisites, so there is only one way in and it is therefore the cheapest (a test proves no step can be dropped); `route_info()` gives the steps with running totals, the total knowledge needed, the balance and the shortfall, and the detail line under the map says it in words (with the same "about N more runs" estimate as E-3). Links on the route are thick and solid, owned links solid, plain links dotted. **Filters:** the map reads `skill_matches()`, so the existing E-19 status chips, type chips (Weather, Social, All events, Starting build) and search drive it; the Desktop window carries its own copy of the same chips and box (built by the same function, shared state, hidden in Classic because the list directly above has them). Filtered nodes are dimmed, dotted, skipped by arrow-key movement and say "does not match the current filters" in their name (tested for every filter combination: map and list always show the same skills). The weather/social/economic split in the TODO text maps onto those chips: Weather = Climate Hardening, Social = Civic Preparedness, and the economic skills (Community Reserves, Adaptive Growth) live under Starting build, because the game has no economic damage category or skill to filter on. **Keyboard** (`ui.js`, `watchSkillMap()`): arrow keys move to the nearest node in that direction (filtered ones skipped, the node is scrolled into view), Home/End first/last, Enter selects (a plain button press, handled by game.py), `+`/`-` zoom, `0` fits, Shift+arrows pan, Escape clears the selection (a second Escape closes the Desktop window), `M` opens the map from anywhere (listed in the `?` overlay). Mouse: drag to pan (a drag never also selects), Ctrl or Cmd with the wheel zooms, plus Zoom in/out/Fit buttons; zoom 40% to 250%, fitted when the map first has a size. **Text alternatives:** the skill list above (unchanged, still the way to buy), a one-sentence-per-skill "The map in words" list (`skill_map_text_lines()`), the detail line, and a live-region announcement of every selection. The "Unlock" and "Pin" buttons under the map call the same handlers as the list.
- **E-11 ranks.** Three ranks per skill from `meta["skill_progress"]` (`{skill_id: count}`, sanitised by `_sanitize_skill_progress()`: known ids, whole numbers 1 to 1,000,000, anything else dropped; it rides the progress export inside `meta`; an older save without it loads as `{}`). A rank is read from the count (`skill_rank()`); counts only rise. Progress is added **once per paid-out run** by `record_skill_progress()`, inside the same `run_number > highest_awarded_run` guard as knowledge (so reloading a stale save cannot count twice), **only for skills owned at that moment**, and **not for a friend's challenge run or a custom schedule** (nobody can pick a gentle schedule to farm it). A reset or a move of a point never lowers a rank. Ranks change no number in a run, unlock nothing and are never needed (tested). The rules, all from fields the game already records (event log type, damage, severity; final resilience, growth, resources), thresholds for rank 1 / 2 / 3:
  - Early Warning Systems: accurate previews, 10 / 25 / 50. Each event faced with it owned counts; the preview is exact by construction (a test checks `expected_next_event_damage()` equals the damage dealt for every scenario, run number and build).
  - Mutual Aid Network: events held, 8 / 20 / 40: events where the defences prevented at least half the damage (`HELD_PREVENTED_FRACTION`).
  - Climate Hardening: weather damage prevented, 100 / 300 / 600 (base damage times severity minus damage taken, Flood, Heatwave, Storm, rounded per run).
  - Civic Preparedness: unrest damage prevented, 50 / 150 / 300 (Civil Unrest).
  - Reinforced Infrastructure: runs ending with Resilience at 4 or more (its 2 plus 2 built), 2 / 5 / 10.
  - Community Reserves: runs ending with at least 50 resources (its reserve still standing), 2 / 5 / 10.
  - Adaptive Growth Practices: runs ending with Growth at 3 or more (its 1 plus 2 built), 2 / 5 / 10.
  Shown as `skill-<id>-rank` under each row ("Rank 1 of 3: 12/25 accurate previews toward rank 2", with a pip row), on the node, in a "Skill ranks: N of 21" line, with the rules written out under the map ("How skill ranks are earned"); a rank-up shows once in the run summary (`skill-rank-callout`) and through the announcer. No rank progress exists for runs played before this shipped (the data to know which skills were owned then was not stored).
- **GE-16 reveal.** `note_skill_reveal()` runs when a skill is bought (list, map or Move a point): `newly_available_children()` = the skills that have it as a prerequisite and now have ALL prerequisites owned. The bought node gets `skill-map-node--just-bought` (a static outline and glow that always show, plus a three-pulse animation), the children `--now-available` (a double outline and the words "Now available" on the node), the links to them `--lit`, the list row `skill-row--now-available` with "Now available." in front of its estimate, and `#skill-map-reveal` and the announcer say "Early Warning Systems unlocked. Now available: Climate Hardening." (or "No new skills open up from it."), always as text. Both animations are off under the Settings reduced-motion switch and `prefers-reduced-motion`. It clears on the next map action or when the skill is no longer owned.
- Tests: `tests/test_skill_map_ranks.py`. Element ids are in `tests/conftest.py`; `pc.html` regenerated.

## GE-10: the Second Founding (2026-10-11)

An **optional** prestige, built strictly as the TODO item describes. Once EVERY skill is owned (`founding_ready()`) and fewer than `FOUNDING_MAX_STARS` (3) stars are held, the Second Founding panel (`<details id="founding-panel">`, Menu > Game > Second Founding on the Desktop layout) can give the whole tree up for a permanent **Founding star** and access to three **Founding-only skills**. Nothing in the game asks for it (no achievement, no unlock gate; tested). State: `meta["founding"] = {"stars": 0..3, "owned": [ids]}` (so it rides the progress export and the safe-default loading of `meta`; `_sanitize_founding()` clamps stars, keeps known ids only and drops any Founding skill held without a star). `SKILLS`, `SkillTreeState`, "X of 7 skills" and every old save are untouched: the Founding skills live in `FOUNDING_SKILLS`, apart from the seven.

- **Beginning one** (`begin_second_founding()`, behind the shared ConfirmDialog, `allow_skip=False`, nothing happens until confirmed): the seven skills are lost and **not refunded** (32 knowledge); **kept**: the knowledge in hand, `lifetime_knowledge`, skill ranks, run history, achievements, settlement memory and legacy, presets, schedules, pins and notes; any Founding skills held are put away for a full refund; **gained**: star N of 3. The same words (`founding_kept_lost_text()`) are in the panel and the dialog. The tree can then be bought again for a second and third star.
- **Star perk:** +10 starting resources per star, every normal run (`founding_star_resources()`, added in `RunState.__init__`; a friend's challenge run ignores it like the rest of the tree).
- **Founding skills** (cost in knowledge; every effect a flat number, no luck): **Stormwall Doctrine** (8): Flood, Heatwave and Storm damage -40% (adds to Climate Hardening), price: 80 fewer starting resources. **Open Granaries** (8): supply-chain, infrastructure-failure and heat-health damage -30%, price: 60 fewer starting resources. **Frontier Charter** (10): +100 starting resources and +2 starting growth, price: Early Warning Systems and Mutual Aid Network stop adding any mitigation (they stay owned and keep earning ranks; their 'helps against' line says so). Each can be put away for a **full refund** at any time (they are trade-offs, so trying them is free).
- **How they plug in:** `_unlocked_or_tree()` and `RunState._unlocked()` return the tree plus `founding_owned()`, so every existing bonus helper just knows three more ids: `starting_resources_bonus`, `adaptive_growth_bonus`, `category_skill_bonus` (`FOUNDING_CATEGORY_BONUS`) and the two silenced skills (`founding_silenced()`). Every amount stays positive in the damage waterfall, so its identity still holds (tested with all three Founding skills and two stars). Players who never found anything see no number change (tested).
- UI: `founding-status` (star row `★☆☆` plus words), `founding-kept-lost`, `founding-begin-button` (disabled until ready), `founding-skills` (three rows built once, text plus Buy and Put away buttons, one delegated handler), `founding-message` (live). Both pages, Desktop window `pc-founding-panel`, light theme and high contrast, dotted/dashed/solid borders for locked/short/owned. Tests: `tests/test_second_founding.py`.

## R-31 Mutual aid from neighbouring towns (2026-10-11)

An opt-in positive event built on the community resilience index (E9). No new backend: it reads the same `GET /stats/games/aftermath` summary the community-index line reads, field `skill_tree_strength` (already in `app/stats.py` STATS_FIELDS), and its only trigger is that field's MEAN across players.

**The exact rule** (all in `game.py`, block "R-31: mutual aid", before `class RunState`; every number is a named constant):
- **Switch.** Settings checkbox `neighbour-aid-checkbox`, localStorage `aftermath-neighbour-aid` (`"true"` = on), written by `settings.js`, read live by `neighbour_aid_enabled()`. Default OFF; "Reset to Default" turns it off. A storage that throws reads as off.
- **Community figure.** The page's inline script (after the community-index tag in both pages) fetches the summary and hands the mean to `set_community_resilience(mean)` (or `None` when the summary is suppressed, below 3 saves, or lacks the field). `_community_value()` accepts only a finite number from 0 to 7 (the tree has 7 skills); anything else is "no figure". A good figure is cached in localStorage `aftermath_community_resilience_v1` (`{mean, at}`, kept 14 days) so a reload, an offline visit or "reduce data" (the script skips the request when `hub_reduce_data` is `"1"`, or unset with the browser's Data Saver on) agrees with the last good one. The cache write does not use `_storage_write`, so it never moves the "Saved" badge.
- **Threshold.** `NEIGHBOUR_AID_MIN_COMMUNITY_STRENGTH = 3.0`: the community mean must be at or above it (`community_aid_available()`).
- **Which event, how much.** `aid_hash(run_number)` is `((n * 2654435761) mod 2^32) >> 8`; `neighbour_aid_schedule(run_number, schedule_length)` returns event index `1 + h mod (length - 2)` (never the first or last event) and an amount from `NEIGHBOUR_AID_AMOUNTS = (15, 20, 25)` picked by `(h >> 8) mod 3`. Nothing random or time-based; the same run number always gets the same help. One gift per run at most.
- **When.** `resolve_next_event()` adds the aid right after growth income and before the event's damage. It is stored as `aid` on that event's log entry (`entry_aid()` reads it; damaged values count as 0), so `RunState.aid_given` is derived from the log and survives save and load with no new save field.
- **Never for** challenge runs (`normalised`) or built schedules (`custom_events`), nor when the help point is already behind the run (switching on mid-run after it), nor when aid was already received.
- **Shown beforehand.** `#neighbour-aid-display` (under the damage preview, both pages, hidden while the switch is off) says either what is coming ("Neighbouring towns will send help before event 3 (Storm): +20 resources. Fixed by this run's number, never luck. It marks the run: off the boards, no run code."), what arrived, or why nothing comes (no figure, below the threshold, challenge or built schedule, help point passed). The Last-event line, the screen-reader announcer, the copied run summary and the Copy result line also mention it.
- **Tagged, never compared.** A run with aid gets `neighbour_aid` in its `run_log_history` entry and: is never reported to the `hardest_schedule` board (`_report_hardest_schedule`); is never a Past Runs record and sets no record bar (`new_record_run_indexes`); does not earn the toughest-run-survived badge (`toughest_survived_run_badge_earned`, `toughest_badge_title`); has no run code (`run_code_fields` returns None and the note says why); and its Past Runs card says "neighbour aid +N". The aid does count as resources in that run, so the score and knowledge points of an aided run are slightly higher; that is why those runs are tagged. No achievement reads aid (`tests/test_r31_mutual_aid.py` checks the catalog and the achievement code), and the tests that earn every achievement run with the switch off, so all of them stay reachable without it.
- Tests: `tests/test_r31_mutual_aid.py` (47). Element ids `neighbour-aid-checkbox` and `neighbour-aid-display` are in `index.html`, the generated `pc.html` and `tests/conftest.py`; the Desktop page shows the line inside the status zone and the checkbox in the Settings window.

## Batch 3 (2026-10-11, planning/TODO.md "GE + E. Aftermath": GE-20, GE-25, GE-14, GE-26, GE-23, E-31, E-26, E-7)

Code is in `game.py` (the block headed "Batch 3"-style sections before `_listen`), `index.html`, `style.css`, `settings.js`, `pc-config.json`/`pc.html` (regenerated) and `tests/test_batch3_oct11.py`. Nothing in `shared/` was edited. Element ids added to `tests/conftest.py`.

- **GE-20 mood strip.** `settlement_mood_score(run)` = half resources in hand against a comfortable 200 purse, half mitigation against its 85% cap. `mood_levels()` gives each of five citizens a fixed lean (-0.10 to +0.11) so the strip changes one face at a time; `mood_summary()` returns the faces and a sentence ("Settlement mood: worried. 2 of 5 citizens are smiling."), written to `#mood-caption` (visible) and the `aria-label`/title of `#mood-strip` (`role="img"`, faces `aria-hidden`). Built once by `render_mood_strip()` from `render()`, so every allocation click redraws it. A readout only: no rule reads it, nothing is saved. It sits inside `#status`, so the Desktop stage shows it with no config.
- **GE-14 hit effects.** On `_resolve_event_now()` (once, after the announcer) `play_hit_effect(entry)` adds one class from `EVENT_HIT_EFFECT` (`hit-ripple` flood, `hit-heat` heatwave and heat-health, `hit-storm`, `hit-spark` infrastructure, `hit-dim` supply chain, `hit-shudder` civil unrest; a test pins that every event type has one) to `#settlement-visual` for `HIT_EFFECT_MS` (900 ms, removed by `_flash_element`'s timer) and a pop class to `#hit-number`. `#hit-number` (aria-hidden, icon + minus sign + "damage", category class so the light and high-contrast themes recolour it) always shows the last event's damage large; it is redrawn by `render_hit_number()` so a loaded save shows it too and a new run hides it. The effects are CSS only (`.settlement-visual::after` overlay, shake via transform on the box). **Switch:** Settings checkbox `effects-checkbox`, key `aftermath-effects` (`"false"` = off, missing = ON), `effects_enabled()` also returns False while `aftermath-reduced-motion` is `"true"`; `settings.js` disables the checkbox while Reduce motion is on, sets `html[data-effects]` (the GE-26 pulse reads it) and Reset to Default turns it back on. Nothing saved in the game state.
- **GE-26 countdown pulse.** "Resolve nears" is read as "the purchases the resources can still make run down": `purchases_left()` = resources // 20 (the cheaper unit), `countdown_stage()` = 0 when the run is over, 1 for four or more, 2 for one to three, 3 for none. `render_schedule_strip()` writes it to `data-countdown` on `#schedule-strip` and the words to `#countdown-note` (hidden at stage 0). CSS only: `.schedule-chip--next` pulses (`countdown-pulse-1..3`: 1.03x slow, 1.08x, 1.14x with a soft gold glow, faster each stage). Switched off by the same Settings effects checkbox as GE-14 (`html[data-effects="false"]`), by `prefers-reduced-motion` and by the in-game Reduce motion rule; the note stays. The chips are rebuilt on every render, so the animation simply restarts. Nothing saved, no number changes.
- **GE-23 run timer.** OFF by default: Settings checkbox `run-timer-checkbox`, key `aftermath-run-timer` (`"true"` = on; Reset to Default turns it off and dispatches `change`). Per run: `RunState.timed` is None until the first action (`_record_allocation` or `resolve_next_event` call `_timer_touch()`), then True (counted from that first action, the switch being on, not a challenge run) or False (was off at the first action, or was switched off mid-run, so the run is never timed; a run that began untimed stays untimed even if the switch is turned on). `tick_timer(now)` adds the time since the last touch capped at `TIMER_MAX_STEP` (5 s), so a tab left open or a long think cannot inflate it; a self-rearming 1 s `setTimeout` (`render_run_timer()` / `_timer_chain_step()`, one pending at most, only while a timed run is in progress) keeps the display moving. `_now()` (the existing clock helper, also used by the save badge) is what tests replace to drive a fake clock. Stored: the history entry gets `"seconds"` only for a timed run (`entry_seconds()` validates 1 to 86,400 whole seconds, anything else reads as untimed), and `get_state()` gets `"timer_seconds"` only for a timed run in progress (`load_state()` accepts a whole number 1 to 86,400 and only with the switch on; a bad or missing value leaves the loaded run untimed, so older saves load unchanged). Past Runs: the card title shows "⏱ m:ss" (and "(fastest)" on `fastest_run_number()`, the lowest time, earliest on a tie) and a "Fastest finish (timed runs)" sort puts timed runs first, quickest on top, untimed after. Time is never read by a score, knowledge, achievement, run code or board (tested). Display `#run-timer-display` (`role="timer"`, hidden while the switch is off).
- **E-31 achievements tree.** `#achievement-tree` (summary line, `#achievement-strip`, a detail line) sits right under the toolbar (Classic) and in the Desktop stage bar (`pc-config.json` zone `stagebar`, a few rules in `pc.css`). `ACHIEVEMENT_BRANCHES` groups the 26 ids into six branches (an id nobody listed lands on a "More" branch; a test checks each id appears once and no branch lists a typo); `render_achievement_strip()` redraws only when `achievement_ids_earned()` changed. A trunk is the left rule and each branch a row ("Getting started 3/4" in words + its nodes); nodes are `role="img"` with `aria-label` "<name>: earned / not earned yet", a title, `tabindex=0` and `data-detail` (name, state, description) that `ui.js` shows under the strip on hover or focus. Earned = solid gold circle with a tick; unearned = hollow dashed circle (shape, not only colour). Reads the catalog only, stores nothing; the full cards panel and the toggle button are unchanged.
- **E-26 phone tap targets.** A live scan at 360 px (every button, link, input, select, summary, label and chip, with the panels open) found these of this game's own controls under 44 px: the three text-size buttons (35 wide), the skill Pin buttons (41 wide), the schedule chips (29 high), the new achievement nodes (18), and the stand-alone links (Source, the hub dashboard link, the Real Story source list, 30 to 36 high). `style.css` (the E-26 block, `@media (pointer: coarse), (max-width: 640px)`) fixes them: `min-width` or `min-height: 44px`, and the nodes are 28 px with an invisible `::after` hit area reaching 44 px. What is left under 44 px is shared and out of scope: the hub back link, the Sources footer link, the save widget toggle and menu button and the round "i" summaries (`shared/touch-targets.css` gives the "i" and the back link an invisible larger area), plus 24 px checkbox inputs whose whole label row is 44 px high. **The bottom bar:** `#actions-dock` (Resilience, Growth, Face Next Event) was already pinned by `shared/mobile-dock.js` (Face Next Event 52 px high, fully in view at 360x740), and the Resources, Resilience and Growth numbers were only in the sticky top bar, so `#dock-resources` (first line inside `#actions`, `aria-hidden` because the real status lines remain the source, drawn by `render_dock_resources()`) repeats them there; CSS shows it only while the bar is `.mobile-docked`. Nothing saved.
- **E-7 Settlement Chronicle.** Button `chronicle-toggle-button` (toolbar; Menu > Records and a Desktop window "Settlement Chronicle" in `pc-config.json`; `ui.js` gives it the panel focus handling), panel `#chronicle-panel` with a scrollable `<ol id="chronicle-list">` (22 rem max height) and a copy button (clipboard, falling back to a text box like the run summary). **Two sources, merged by `chronicle_entries()`:** (1) `chronicle_derived()` works lines out of `run_log_history` alone, so every old save already has a chronicle: the first trial, the first time each event type was weathered, "Worst disaster yet" (only when a LATER run beats the earlier worst; the first run sets the baseline), "New best score" (the same rule as `new_record_run_indexes()`, so neighbour-aid runs set none; that function now also skips a damaged non-dict entry), the first Flawless Defense. Damaged entries (non-dict, bad run number, non-numeric damage, unknown event type) are skipped. (2) `meta["chronicle"]` (new key, default `[]`, `{after, kind, text}`, `_sanitize_chronicle()` keeps known kinds only, `after` 0 to 1,000,000, text cut to 160, newest 300 kept; it rides the progress export inside `meta`; an older save has none) holds what the history cannot know: `skill` (adopted, from `_make_unlock_handler`, so the list and the map both write it), `move` (Move a point), `founding` (Second Founding), `memory` (a societal memory formed) and `lesson` (a curriculum lesson finished), the last two written by `_chronicle_payout_notes()` inside the same `run_number > highest_awarded_run` guard as the knowledge payout, so replaying a stale save cannot add them twice. `after` = runs paid out when it happened; ordering is by run number, then a run's own lines, then what was done after it ("After run 2: Adopted ..."; "Before the first run" for 0). "Per profile" = per browser until E-10 profiles exist. Tests in `tests/test_batch3_oct11.py`.

- **Seed system (Z-1e, 2026-10-12).** Aftermath keeps its run code as the accepted seed system (it already builds on `shared/seed.py` and `shared/run_code.py`, E-4): the code carries a scenario word, the severity seed (the run number in base 31 in the seed alphabet, or a custom event schedule), the score and two stats, and the paste box starts the same run from it. No extra seeding work is needed for Z-1.

- **Ghost of your best run (Z-3d, 2026-10-12).** Aftermath had no per-turn ghost to move (its E-4 "ghost" is a friend's run code, untouched), so this adopts `shared/ghost.py` (loaded as `ghost.py` in `index.html`'s shared-module loop, `pc.html` regenerated). Measure: the resources left after each event (the run score's own number, so the last point is the final score). `RunState.resources_log` appends it in `resolve_next_event`; `get_state()` writes `resources_log` only while the run is eligible and has one number per resolved event, and `load_state` reads it through `_load_resources_log` (wrong length or any non-number = `[]`; an older save has none and the note says that run cannot be compared). Eligible = not a challenge run, not a built schedule, no neighbour aid planned or received (`ghost_run_eligible`). The best run per schedule lives in `meta["ghosts"]` ({"<scenario>" or "<scenario>:long": {run, score, trace}}, the key only exists once a ghost does; `_sanitize_ghosts` cleans each trace with `ghost.load`, drops unknown modes, bad scores and traces whose `turns` is not that schedule's event count; `ghost_entry` re-checks on every read). `file_run_ghost` runs inside the once-per-run payout guard, feeds `ghost.Recorder` one number per event and replaces the stored ghost when the score is at least as good (latest wins a tie). Display: no chart in Aftermath, so words only. `#ghost-note` (`role="status"`) under the damage preview shows the shared `ghost.summary` sentence ("Ghost: you are 12 resources ahead of your best run (Run 3) at turn 4."), with plain sentences for no ghost yet, before the first event, a run saved before ghosts and a run that is itself the new best. `#ghost-toggle` (checkbox, default on, `aftermath-ghost-on` in localStorage, a display preference outside any save) hides the note; recording continues while it is off. Tests: `tests/test_shared_ghost.py`.

- **Today's run (Z-5c, 2026-10-12).** `NoyvjSeed.daily.mountButton` in `#todays-run-slot` inside `#challenge-panel` (summary and Desktop window renamed "Run codes, challenges and Today's run"), with `shared/seed.js` loaded from `index.html` (already in the service worker precache) and a small inline mount script; the sentence `start_todays_run` returns shows in `#todays-run-note`. It uses the existing E-4 route: `daily_run_code(seed)` encodes the classic schedule at the UTC date's shared seed (`AFTERMATH-XXXXX`, `NoyvjSeed.daily.seed("aftermath", today)`) as an ordinary run code and `challenge_run_from_code` builds the run, so it is a challenge run (skills and memory off, no knowledge, no history, no ghost, plain severity band from the seed's number) with `run.challenge["daily_seed"]` set. It starts only when `run.is_complete()` or `run_is_untouched()` (no event faced, no resources spent, no allocation clicks); otherwise nothing changes and the sentence says to finish the run or save it first (there is no confirm dialog in this game for starting a challenge). `RunState.resolve_next_event` ends a normalised run with `_record_shared_daily(run)`: when the page says the seed is today's (`NoyvjSeed.daily.isDaily`) it calls `markCompleted("aftermath", {text: "Ended with N resources"})`, counted once per day in `noyvj-daily-v1`; an older day's seed, a friend's challenge (even one carrying today's seed), an ordinary run or a missing shared script record nothing, and any error is swallowed. The only new save key is `challenge_daily: true`, written only for a run begun with the button; `load_state` honours it only when it is exactly `True` and the saved `challenge_code` is a classic-mode code (the seed is re-derived from the code), so old and damaged saves load unchanged. A run begun just before 00:00 UTC and finished after it does not count. Banner and end-of-run text say "Today's run" and never mention missed days. Tests: `tests/test_todays_run.py` (fake DOM, 13) and `tests/test_todays_run_browser.py` (Playwright, fixed clock, 1440x900, 360x740 and Desktop).


## Design specs (LA-13)

Written 2026-10-22 (LA-13 design pass, batch 2). Steps: `local-ai/incoming/aftermath-design.txt`. Standing rules hold for
every item: nothing timed, nothing lost, no luck needed for 100%, no audio files, saves load unchanged. The four chains
all edit `RunState` (`aftermath_model_run.py`) and `aftermath_savestate.py`, each at its OWN anchor lines; merge them in
the order GE-3, R4-PA-5, R4-PA-2, R4-PA-1. None of them adds an achievement, so `achievements.json` is untouched.

### GE-3: Fog of War (opt-in per run)
- **Rule.** A run started with the "Fog of War" box ticked hides every scheduled event that is not yet in sight. Sight
  counts from the event about to hit: Early Warning Systems owned = 1 (the next event), Mutual Aid Network owned = 2,
  both = 3 (the next event and the two after it). With neither, even the next event is hidden. Faced events are never
  hidden. Buying one of the two skills mid-run widens sight at once (sight reads the live tree, `run._unlocked()`).
  Early Warning and Mutual Aid keep their mitigation exactly as now; fog changes only what is SHOWN, never a number:
  damage, severity, score and knowledge are identical to the same run without fog.
- **Where it applies.** Ordinary runs only: a friend's challenge, Today's run and a built schedule ignore the flag
  (`fog_active()`). Extended and Marathon runs may be fogged.
- **Saves.** `get_state()` writes `"fog": True` only for a run where `fog_active()`; `load_state` sets
  `run.fog = data.get("fog") is True`. Old saves have no key and load unfogged. Nothing in `meta`.
- **Every surface that shows an upcoming event respects fog** through one test, `run.is_hidden(index)`:
  schedule strip and its detail text (E-17), plain-text schedule (E-5), countdown note (GE-26), tab title, Flawless
  hint (GE-15), next-event line and expected-damage preview (E8/E14/E16), mentor, "Helps against" (E-29, counts only
  events in sight), real-world note, generational memory line, unspent-resources confirm (E-28), neighbour-aid line
  (R-31: says "before event N", never the type). Not affected: the damage popup and waterfall (they show the event just
  faced), the ghost (resources only), run codes (only for finished runs), the Codex.
- **Engine code.** `aftermath_rules.py`, at the end:

```python
# GE-3: Fog of War. In a fogged run the player sees only the events in sight; each skill below adds to sight,
# counted from the event about to hit. Faced events are always shown.
FOG_SIGHT_SKILLS = {"early_warning": 1, "mutual_aid_network": 2}
FOG_HIDDEN_LABEL = "Unknown shock"


def fog_hint(run_state):
    """GE-3: what would let the player see further, or "" once both sight skills are owned."""
    owned = run_state._unlocked()
    if "early_warning" not in owned:
        return "Early Warning Systems would show the next event."
    if "mutual_aid_network" not in owned:
        return "Mutual Aid Network would show two more events ahead."
    return ""


def next_event_label(run_state):
    """GE-3: the next event's name for a sentence, or "an unknown shock" while the fog hides it."""
    if run_state.is_hidden(run_state.event_index):
        return "an unknown shock"
    return EVENT_LABEL[run_state.next_event_type()]
```

  `RunState.__init__` (`aftermath_model_run.py`): directly after the line `self.challenge = challenge if ...` add
  `self.fog = False  # GE-3: set by start_new_run / load_state; only an ordinary run is ever fogged`. Directly after the
  method `category_bonus` add:

```python
    def fog_active(self):
        """GE-3: Fog of War applies to an ordinary run only, never a friend's challenge or a built schedule."""
        return bool(self.fog) and not self.normalised and not self.custom_events

    def fog_sight(self):
        """GE-3: how many events, counting the one about to hit, a fogged run shows."""
        if not self.fog_active():
            return len(self.schedule)
        owned = self._unlocked()
        return sum(n for skill, n in FOG_SIGHT_SKILLS.items() if skill in owned)

    def is_hidden(self, index):
        """GE-3: True for a scheduled event the fog still hides. Faced events never are."""
        return self.fog_active() and index >= self.event_index + self.fog_sight()
```

  (add `FOG_SIGHT_SKILLS` to the `from aftermath_rules import (...)` block). `aftermath_savestate.py` `get_state()`:
  directly after the `"extended": runstate.run.extended,` line add
  `**({"fog": True} if runstate.run.fog_active() else {}),  # GE-3`. `load_state`: directly after
  `runstate.run = restored` add `runstate.run.fog = data.get("fog") is True  # GE-3`. `aftermath_actions.py`
  `start_new_run()`: directly after the `runstate.run = RunState(run_number=...)` line add
  `fog_box = _el("fog-run-toggle")  # GE-3` and
  `runstate.run.fog = bool(fog_box.checked) if fog_box is not None else False`. `aftermath_handlers.py`
  `on_scenario_change`: directly above the `runstate.run = RunState(...)` line inside the `if` add
  `was_fog = runstate.run.fog  # GE-3`, and directly below it `runstate.run.fog = was_fog`.
  `tests/conftest.py` `ELEMENT_IDS`: add `"fog-run-toggle", "fog-run-toggle-wrapper",` directly after
  `"extended-run-toggle-wrapper",`.
- **Engine tests, NEW file `tests/test_fog_of_war.py`** (the `game_env` fixture; `m = game_env.module`):

```python
"""LA-13 / GE-3: Fog of War hides events out of sight; Early Warning shows 1, Mutual Aid 2 more."""


def test_fog_hides_every_upcoming_event_without_the_skills(game_env):
    m = game_env.module
    r = m.RunState(run_number=2)
    r.fog = True
    assert r.fog_sight() == 0
    assert all(r.is_hidden(i) for i in range(len(r.schedule)))
    plain = m.RunState(run_number=2)
    assert plain.fog is False and not any(plain.is_hidden(i) for i in range(len(plain.schedule)))


def test_early_warning_shows_one_and_mutual_aid_two_more(game_env):
    m = game_env.module
    game_env.skill_tree.unlocked.add("early_warning")
    r = m.RunState(run_number=2)
    r.fog = True
    assert r.fog_sight() == 1 and not r.is_hidden(0) and r.is_hidden(1)
    game_env.skill_tree.unlocked.add("mutual_aid_network")
    assert r.fog_sight() == 3
    assert [r.is_hidden(i) for i in range(4)] == [False, False, False, True]


def test_the_horizon_moves_with_the_run_and_faced_events_stay_shown(game_env):
    m = game_env.module
    game_env.skill_tree.unlocked.add("early_warning")
    r = m.RunState(run_number=2)
    r.fog = True
    r.resolve_next_event()
    assert [r.is_hidden(i) for i in range(3)] == [False, False, True]


def test_fog_never_changes_a_number(game_env):
    m = game_env.module
    fogged, plain = m.RunState(run_number=3), m.RunState(run_number=3)
    fogged.fog = True
    for r in (fogged, plain):
        r.invest_resilience()
        r.resolve_next_event()
    assert fogged.resources == plain.resources and fogged.event_log == plain.event_log


def test_fog_is_off_for_challenge_and_built_runs(game_env):
    m = game_env.module
    challenge = m.RunState(run_number=2, normalised=True, draw=3)
    built = m.RunState(run_number=2, custom_events=["flood", "storm"])
    challenge.fog = built.fog = True
    assert not challenge.fog_active() and not built.fog_active() and not built.is_hidden(0)


def test_fog_is_saved_only_when_on_and_loads_back(game_env):
    m = game_env.module
    assert "fog" not in m.get_state()
    m.load_state({**m.get_state(), "fog": True})
    assert game_env.run.fog is True and m.get_state()["fog"] is True
    state = m.get_state()
    state.pop("fog")
    m.load_state(state)
    assert game_env.run.fog is False


def test_a_new_run_reads_the_fog_box(game_env):
    while not game_env.run.is_complete():
        game_env.resolve_event()
    game_env.elements["fog-run-toggle"].checked = True
    game_env.start_new_run()
    assert game_env.run.fog is True
```

- **Surfaces, part A** (`aftermath_runview.py`, `aftermath_tools.py`). `schedule_strip_entries`: between the
  `if index < run_state.event_index ...:` block and its `else:` insert

```python
        elif run_state.is_hidden(index):  # GE-3: out of sight in a fogged run
            entry.update(state="hidden", type=None, label=FOG_HIDDEN_LABEL, icon="?", category="unknown",
                         category_bonus=0.0, damage=None, severity=None, mitigation=None)
```

  `schedule_entry_text`: as its first lines
  `if entry["state"] == "hidden":` / `return f"Event {entry['number']}: hidden by the fog of war. {fog_hint(runstate.run)}".strip()`.
  `render_schedule_strip`: the `mark = {...}[entry["state"]]` dict gains `"hidden": ""`; replace
  `if entry["state"] == "next":` with `if entry["index"] == runstate.run.event_index:` (the same result without fog;
  with fog it keeps the detail line on the next event instead of "Run complete"). `countdown_note_text` and
  `tab_title`: replace each `EVENT_LABEL[run_state.next_event_type()]` with `next_event_label(run_state)`.
  `flawless_hint_text`: directly after its `if run_state.is_complete(): return ""` add
  `if run_state.is_hidden(run_state.event_index):` /
  `return "Flawless Defense: the fog hides the next event, so its target is not known yet."`.
  `aftermath_tools.py` `schedule_plain_text`: before `elif entry["state"] == "next":` insert
  `elif entry["state"] == "hidden":` / `note = "hidden by fog"`. Tests, appended to `tests/test_fog_of_war.py`:

```python
def _fogged(game_env):
    r = game_env.module.RunState(run_number=2)
    r.fog = True
    game_env.module.run = r
    return r


def test_hidden_events_read_as_unknown_on_the_strip_and_in_words(game_env):
    m = game_env.module
    r = _fogged(game_env)
    entries = m.schedule_strip_entries(r)
    assert entries[0]["state"] == "hidden" and entries[0]["label"] == "Unknown shock" and entries[0]["damage"] is None
    assert m.schedule_entry_text(entries[0]).startswith("Event 1: hidden by the fog of war.")
    assert m.schedule_plain_text(r).startswith("1. Unknown shock (hidden by fog)")
    assert "an unknown shock" in m.countdown_note_text(r) and "an unknown shock" in m.tab_title(r)
    assert "fog hides the next event" in m.flawless_hint_text(r)
    m.render()
    assert game_env.elements["schedule-detail"].innerText.startswith("Event 1: hidden by the fog of war.")
```

- **Surfaces, part B** (`aftermath_renderer.py`, `aftermath_pastruns.py`, `aftermath_panels.py`). In `render()`,
  directly after the line
  `document.getElementById("flawless-hint-display").innerText = flawless_hint_text(runstate.run)  # GE-15` add (same
  indent):

```python
        if runstate.run.is_hidden(runstate.run.event_index):  # GE-3: the fog hides the next event
            next_event_el.innerText = f"Next: ? {FOG_HIDDEN_LABEL}"
            next_event_el.className = "status-line event-category--unknown"
            expected_el.innerText = f"Expected damage: hidden by the fog of war. {fog_hint(runstate.run)}".strip()
            expected_el.className = "status-line"
            expected_el.title = ""
```

  `mentor_suggestion`: directly after its `if run_state.is_complete(): return (...)` block add
  `if run_state.is_hidden(run_state.event_index):` / `return ("The fog of war hides the next event. Resilience softens every kind of shock, so it is the safe buy when you cannot see what is coming. " + fog_hint(run_state)).strip()`.
  `aftermath_panels.py` `real_world_event_type`: directly after its `if runstate.run.event_log: return ...` add
  `if runstate.run.is_hidden(runstate.run.event_index):` / `return None`. The generational-memory function in the same
  file (the one with `index = run_state.event_index`, about line 405): directly after that line add
  `if run_state.is_hidden(index):` / `return ""`. Test `test_the_preview_mentor_and_notes_say_fog`: `_fogged(game_env)`;
  `m.render()`; `game_env.elements["next-event-display"].innerText == "Next: ? Unknown shock"`;
  `game_env.elements["expected-damage-display"].innerText.startswith("Expected damage: hidden by the fog of war.")`;
  `"fog of war hides the next event" in m.mentor_suggestion(game_env.run)`; `m.real_world_event_type() is None`.
- **Surfaces, part C** (`aftermath_runview.py` `skill_helps_against`, `aftermath_handlers.py`, `aftermath_bonuses.py`).
  In `skill_helps_against`'s `for index in range(...)` loop, as the loop's first line,
  `if run_state.is_hidden(index):` / `continue  # GE-3: only events in sight`. `aftermath_handlers.py`
  `unspent_confirm_message`: replace `EVENT_LABEL[run_state.next_event_type()]` with `next_event_label(run_state)`.
  `aftermath_bonuses.py` `neighbour_aid_message`: directly above its last `return (` add
  `if run_state.is_hidden(plan["index"]):  # GE-3: say when, never what` /
  `return (f"Neighbouring towns will send help before event {plan['index'] + 1}: +{plan['amount']} resources. " "Fixed by this run's number, never luck. It marks the run: off the boards, no run code.")`.
  Tests: `test_helps_against_counts_only_events_in_sight`: `r = _fogged(game_env)`;
  `m.skill_helps_against("climate_hardening", r) == ({}, 0.0)`; `game_env.skill_tree.unlocked.add("early_warning")`;
  `counts, _saved = m.skill_helps_against("climate_hardening", r)`; `counts == {"Flood": 1}` (classic event 1 is a
  flood, a weather event; check the label against `m.EVENT_LABEL["flood"]`). `test_unspent_confirm_names_no_hidden_event`:
  `r = _fogged(game_env)`; `"an unknown shock" in m.unspent_confirm_message(r)`.
- **Page.** `index.html`, directly after the closing `</label>` of `#extended-run-toggle-wrapper`:

```html
      <!-- GE-3: optional Fog of War, read when a new run starts. -->
      <label id="fog-run-toggle-wrapper" class="extended-run-toggle-wrapper" hidden>
        <input type="checkbox" id="fog-run-toggle">
        <span>Fog of War (upcoming events stay hidden until Early Warning Systems and Mutual Aid Network let you see ahead)</span>
      </label>
```

  `aftermath_renderer.py`: directly after
  `document.getElementById("extended-run-toggle-wrapper").hidden = not runstate.run.is_complete()` add
  `fog_wrapper = _el("fog-run-toggle-wrapper")` / `if fog_wrapper is not None:` /
  `fog_wrapper.hidden = not runstate.run.is_complete()` (import `_el` from `aftermath_persist` if the renderer lacks
  it). CSS (`style-3-panels.css`, end): `.schedule-chip--hidden { font-style: italic; opacity: 0.8; }`. Browser test,
  NEW `tests/test_fog_browser.py` (copy `test_example_browser.py`): click `#resolve-event-button` 7 times, each time
  waiting for `#progress-display` to change (the last click shows the run summary); then `#fog-run-toggle-wrapper` is
  visible; check `#fog-run-toggle`; click `#new-run-button`; wait until `#next-event-display` text is
  "Next: ? Unknown shock"; the first `#schedule-strip li` text contains "?"; `#schedule-text` text starts with
  "1. Unknown shock"; `page.errors == []`.

### R4-PA-5: Marathon mode (40 events, save any time, no pressure)
- **Rule.** A Marathon is one run of 40 events: the chosen scenario's 7-event schedule repeated in order and cut at 40
  (`marathon_schedule`). Every other rule is the ordinary run's: same costs, income and mitigation cap, the run's own
  deterministic severity pattern (`event_severity` takes any index), neighbour aid if switched on, fog if ticked.
  Nothing ends a marathon early; at 0 resources the run simply continues. It saves anywhere through the existing save
  widget (40 event-log entries are a few KB).
- **Balance (simulated against the real `RunState`, run 5, a growth-first-then-resilience player).** A 40-event run
  compounds growth: end scores of 1,100 to 5,600 against 60 to 525 for a 7-event run, so the plain `score / 20` rule
  would pay 56 to 281 knowledge (farming). A marathon therefore scales its base knowledge by 7/40 through the existing
  `custom_knowledge_factor` path (`base = max(1, round(base * factor))`; Flawless Defense bonuses are not scaled, as for
  every run). Knowledge per event played: Marathon 0.6 to 1.7, a 7-event run 0.4 to 4.0, the existing Extended run up to
  6.1. So a marathon is never the efficient way to farm, but a long evening still pays (24 to 68 knowledge, about 3 to 5
  skills).
- **Kept off comparisons.** A marathon score is not comparable with 7-event runs, so it is NOT appended to `run_history`
  (the score list every comparison, record, streak and the run-1-versus-latest view read). It IS written to
  `run_log_history` with `"marathon": True` (Past Runs card, Lifetime Stats, knowledge chart) and pays knowledge, legacy
  counts, societal memory, curriculum and skill progress like any run. It is never a Past Runs record, never a ghost,
  gets no run code and does not reach the hardest-schedule board. It does not count towards the "complete N runs"
  achievements (they read `run_history`), so no achievement needs a marathon.
- **Saves.** `"marathon": True` only for a marathon; `load_state` calls `make_marathon()` on the fresh run when
  `data.get("marathon") is True` (before the saved event index is restored). Old saves load unchanged.
- **Engine code.** `aftermath_rules.py`, at the end:

```python
# R4-PA-5: Marathon mode, one long run of 40 events (the scenario's schedule repeated in order, cut at 40).
MARATHON_EVENTS = 40


def marathon_schedule(scenario):
    base = SCENARIOS[scenario]["schedule"] if scenario in SCENARIOS else EVENT_SCHEDULE
    return (list(base) * (MARATHON_EVENTS // len(base) + 1))[:MARATHON_EVENTS]
```

  `RunState.__init__`: directly after `self.extended = extended` add
  `self.marathon = False  # R4-PA-5: set by make_marathon()`. Directly above the method `next_event_type` add:

```python
    def make_marathon(self):
        """R4-PA-5: turn a fresh ordinary run into a Marathon (40 events). Only before its first event."""
        if self.event_index or self.event_log or self.normalised or self.custom_events:
            return False
        self.marathon = True
        self.extended = False
        self.schedule = marathon_schedule(self.scenario)
        return True

```

  `custom_knowledge_factor`: as its first lines (after the docstring) `if self.marathon:` /
  `return len(EVENT_SCHEDULE) / MARATHON_EVENTS`. In `resolve_next_event`'s payout block replace the two lines
  `runstate.run_history.append(self.run_score())` and `save_run_history(runstate.run_history)` with
  `if not self.marathon:  # R4-PA-5: a Marathon is never compared with 7-event runs` and the same two lines indented
  one level under it (the one allowed change of existing lines). In the `run_log_history.append({...})` dict, directly
  after the `neighbour_aid` line, add `**({"marathon": True} if self.marathon else {}),`. Change
  `if not self.custom_events:  # E-13: a hand-built schedule never competes on the board` to
  `if not self.custom_events and not self.marathon:  # E-13 / R4-PA-5: never on the board`. Add
  `MARATHON_EVENTS, marathon_schedule` to the `from aftermath_rules import (...)` block. `aftermath_savestate.py`
  `get_state()`: directly after the `"extended": runstate.run.extended,` line add
  `**({"marathon": True} if runstate.run.marathon else {}),  # R4-PA-5`. `load_state`: directly after
  `runstate.run = restored` add `if data.get("marathon") is True:` / `runstate.run.make_marathon()  # R4-PA-5`.
- **Engine tests, NEW file `tests/test_marathon.py`:**

```python
"""LA-13 / R4-PA-5: Marathon mode, 40 events, knowledge scaled 7/40, kept off every comparison."""


def test_a_marathon_is_the_scenario_repeated_to_forty(game_env):
    m = game_env.module
    r = m.RunState(run_number=2, scenario="coastal")
    assert r.make_marathon() is True
    coastal = m.SCENARIOS["coastal"]["schedule"]
    assert len(r.schedule) == 40 and r.schedule[:7] == coastal and r.schedule[35:] == coastal[:5]
    assert r.extended is False


def test_only_a_fresh_ordinary_run_becomes_a_marathon(game_env):
    m = game_env.module
    started = m.RunState(run_number=2)
    started.resolve_next_event()
    assert started.make_marathon() is False and len(started.schedule) == 7
    assert m.RunState(run_number=2, normalised=True, draw=4).make_marathon() is False


def test_knowledge_is_scaled_seven_fortieths(game_env):
    m = game_env.module
    r = m.RunState(run_number=2)
    r.make_marathon()
    r.resources = 800.0
    info = r.knowledge_breakdown()
    assert info["raw"] == 40 and info["base"] == 7 and r.custom_knowledge_factor() == 7 / 40


def test_a_finished_marathon_pays_but_stays_off_the_score_list(game_env):
    m = game_env.module
    game_env.run.make_marathon()
    before_points = game_env.skill_tree.knowledge_points
    for _ in range(40):
        game_env.resolve_event()
    assert game_env.run.is_complete()
    assert game_env.run_history == []
    assert m.run_log_history[-1]["marathon"] is True
    assert game_env.skill_tree.knowledge_points >= before_points + 1


def test_marathon_save_round_trip(game_env):
    m = game_env.module
    assert "marathon" not in m.get_state()
    game_env.run.make_marathon()
    game_env.resolve_event()
    state = m.get_state()
    assert state["marathon"] is True
    m.load_state(state)
    assert game_env.run.marathon is True and len(game_env.run.schedule) == 40 and game_env.run.event_index == 1
```

- **Off the comparisons** (second engine step). `aftermath_challenges.py` `ghost_run_eligible`: inside its existing
  `not (...)` add `or getattr(run_state, "marathon", False)`. `run_code_fields`: directly after the
  `if run_state.aid_given:` / `return None` pair add `if getattr(run_state, "marathon", False):  # R4-PA-5` /
  `return None`. `aftermath_pastruns.py` `new_record_run_indexes`: change `if entry.get("neighbour_aid"):  # R-31 ...`
  to `if entry.get("neighbour_aid") or entry.get("marathon"):  # R-31 / R4-PA-5: never a record, sets no bar`.
  `run_mode`: directly after the `custom` early return add:

```python
    if entry.get("marathon") is True:  # R4-PA-5: tagged when logged
        length = len(SCENARIOS[DEFAULT_SCENARIO]["schedule"])
        scenario = next((key for key, spec in SCENARIOS.items() if spec["schedule"] == types[:length]), None)
        return {"scenario": scenario, "extended": False, "marathon": True}
```

  `run_mode_label`: directly after `mode = run_mode(entry)` add `if mode.get("marathon"):` /
  `return (SCENARIOS[mode["scenario"]]["label"] if mode["scenario"] else "Marathon") + ", marathon (40 events)"`.
  `past_runs_view`: change `if runstate.past_runs_filter == "standard" and mode["extended"]:` to
  `if runstate.past_runs_filter == "standard" and (mode["extended"] or mode.get("marathon")):`.
  `aftermath_runview.py` `knowledge_breakdown_lines`: directly before `if info.get("schedule_factor", 1.0) < 1.0:` add
  `if getattr(run_state, "marathon", False):  # R4-PA-5` /
  `lines.append(f"Marathon: {MARATHON_EVENTS} events earn knowledge at the rate of {len(EVENT_SCHEDULE)}, so the base is scaled by {len(EVENT_SCHEDULE)}/{MARATHON_EVENTS}")`
  and change that `if` to `if info.get("schedule_factor", 1.0) < 1.0 and not getattr(run_state, "marathon", False):`
  (import `EVENT_SCHEDULE, MARATHON_EVENTS` from rules if missing). Test, appended to `tests/test_marathon.py`:

```python
def test_a_marathon_is_no_record_no_ghost_and_no_code(game_env):
    m = game_env.module
    game_env.run.make_marathon()
    for _ in range(40):
        game_env.resolve_event()
    assert m.ghost_run_eligible(game_env.run) is False
    assert m.run_code_fields(game_env.run) is None
    assert len(m.run_log_history) - 1 not in m.new_record_run_indexes()
    assert m.run_mode_label(m.run_log_history[-1]) == "Classic mix, marathon (40 events)"
    assert any(line.startswith("Marathon: 40 events") for line in m.knowledge_breakdown_lines(game_env.run))
```

- **Page.** `index.html`, directly after the GE-3 `#fog-run-toggle-wrapper` label (or after
  `#extended-run-toggle-wrapper` if GE-3 is not merged):

```html
      <!-- R4-PA-5: Marathon mode, read when a new run starts. -->
      <label id="marathon-run-toggle-wrapper" class="extended-run-toggle-wrapper" hidden>
        <input type="checkbox" id="marathon-run-toggle">
        <span>Marathon (40 events, save any time; scored on its own, never against shorter runs; overrides Extended)</span>
      </label>
```

  `aftermath_actions.py` `start_new_run`: directly after the `runstate.run = RunState(run_number=...)` line (after the
  GE-3 fog lines if present) add `marathon_box = _el("marathon-run-toggle")  # R4-PA-5` /
  `if marathon_box is not None and marathon_box.checked:` / `runstate.run.make_marathon()`. `aftermath_handlers.py`
  `on_scenario_change`: directly above the `runstate.run = RunState(...)` line add
  `was_marathon = runstate.run.marathon  # R4-PA-5`, directly below it `if was_marathon:` /
  `runstate.run.make_marathon()`. `aftermath_renderer.py`: directly after the line that hides
  `extended-run-toggle-wrapper` add `marathon_wrapper = _el("marathon-run-toggle-wrapper")` / `if marathon_wrapper is not None:` /
  `marathon_wrapper.hidden = not runstate.run.is_complete()`. `tests/conftest.py` `ELEMENT_IDS`: add
  `"marathon-run-toggle", "marathon-run-toggle-wrapper",` directly after `"extended-run-toggle-wrapper",`.
  Fake-DOM test (append to `tests/test_marathon.py`):

```python
def test_a_new_run_reads_the_marathon_box(game_env):
    while not game_env.run.is_complete():
        game_env.resolve_event()
    game_env.elements["marathon-run-toggle"].checked = True
    game_env.start_new_run()
    assert len(game_env.run.schedule) == 40
    assert game_env.elements["progress-display"].innerText == "Event 1 of 40"
```

  Browser test, NEW `tests/test_marathon_browser.py` (copy `test_example_browser.py`): click `#resolve-event-button`
  7 times (wait for `#progress-display` to change each time); check `#marathon-run-toggle`; click `#new-run-button`;
  wait until `#progress-display` text is "Event 1 of 40"; `page.errors == []`.

### R4-PA-2: field clinic after heat events
- **Rule.** Right after a Heatwave or Heat-health emergency resolves (and before the next event), a Field clinic panel
  offers a small sorting puzzle: four people with mild heat illness, a stock of four supplies (Water, Shade tent, Cool
  cloths, Rest cot), each person helped by one or two of them. The stock is exactly what one perfect plan uses, so every
  clinic can be fully solved (checked for runs 1 to 59 and every event index up to 39: exactly one perfect plan among 4
  to 12 different arrangements, so it is a real small puzzle). Choose a supply for each person and press Treat. A plan
  that over-uses a supply, or gives someone the wrong thing, changes nothing and says so ("3 of 4 feel better..."); try
  again as often as you like. A full plan gives back 30% of that event's damage as recovery (rounded, at least 1), once
  per event, written on the event (`"clinic": amount`). Skipping is fine: the panel closes when the next event is
  faced. Nobody is ever worse off, nobody dies, nothing is timed.
- **Numbers.** Heatwave damage is about 5 to 40 depending on the build, so recovery is 2 to 12 resources: worth doing,
  never decisive. It works in every kind of run (both players of a challenge can do it). The cases are a fixed function
  of run number and event index (`clinic_cases`), never luck. The clinic is not offered once the run is complete (the
  score is already paid out).
- **Counts (the minigame rule).** Every completed clinic adds its four people to `meta["clinic_cared"]` (a lifetime
  number with the other per-browser records), shown in Lifetime Stats as "People cared for at field clinics: N".
- **Saves.** The run save gains only the `clinic` number inside that event's own log entry (only once a clinic was
  done); `meta["clinic_cared"]` exists only once positive and is cleaned in `_sanitize_meta`.
- **Engine code**, `aftermath_bonuses.py` at the end (add `save_meta` to its `from aftermath_persist import (...)`):

```python
# ---------------------------------------------------------------------------
# R4-PA-2: the field clinic. After a heat event the player may sort four people to the supplies that help them.
# Always solvable, no clock, unlimited retries; a full plan gives back part of that event's damage, once.
# ---------------------------------------------------------------------------
CLINIC_EVENTS = ("heatwave", "heat_mortality")
CLINIC_SUPPLIES = {"water": "Water", "shade": "Shade tent", "cooling": "Cool cloths", "cot": "Rest cot"}
CLINIC_CASES = [
    {"id": "thirsty", "text": "Thirsty and worn out after a shift outdoors", "helps": ["water"]},
    {"id": "flushed", "text": "Hot, flushed skin and a headache", "helps": ["cooling", "shade"]},
    {"id": "dizzy", "text": "Dizzy when standing up", "helps": ["cot", "water"]},
    {"id": "elder", "text": "An older neighbour whose flat stays hot at night", "helps": ["shade", "cooling"]},
    {"id": "cramps", "text": "Muscle cramps after hauling sandbags", "helps": ["cot"]},
    {"id": "child", "text": "A child who has been playing in the sun", "helps": ["shade", "water"]},
]
CLINIC_CASES_PER_EVENT = 4
CLINIC_RECOVERY_SHARE = 0.3


def clinic_cases(run_number, event_index):
    """The people at this clinic and the supplies on hand: a fixed function of run and event (never luck). The
    supplies are exactly what one perfect plan uses, so every clinic can be fully solved."""
    h = (int(run_number) * 131 + int(event_index) * 17) % 997
    order = sorted(range(len(CLINIC_CASES)), key=lambda i: (i * 7 + h) % 11)
    picked = [dict(CLINIC_CASES[i]) for i in order[:CLINIC_CASES_PER_EVENT]]
    supplies = {key: 0 for key in CLINIC_SUPPLIES}
    for n, case in enumerate(picked):
        supplies[case["helps"][(h + n) % len(case["helps"])]] += 1
    return {"cases": picked, "supplies": supplies}


def clinic_open_for(run_state):
    """The clinic for the event just faced, or None: only right after a heat event, before the next one, once."""
    if not run_state.event_log or run_state.is_complete():
        return None
    entry = run_state.event_log[-1]
    if entry.get("type") not in CLINIC_EVENTS or "clinic" in entry:
        return None
    return clinic_cases(run_state.run_number, len(run_state.event_log) - 1)


def clinic_score(clinic, plan):
    """(people helped, "") for a plan (one supply key per person, in order), or (None, why) when the plan is not
    possible with the supplies on hand. Never changes anything."""
    if not isinstance(plan, list) or len(plan) != len(clinic["cases"]) or any(k not in CLINIC_SUPPLIES for k in plan):
        return None, "Choose a supply for every person."
    for key, label in CLINIC_SUPPLIES.items():
        if plan.count(key) > clinic["supplies"][key]:
            return None, f"Only {clinic['supplies'][key]} x {label} on hand. Swap one and treat again."
    return sum(1 for case, key in zip(clinic["cases"], plan) if key in case["helps"]), ""


def clinic_treat(run_state, plan):
    """Check a plan; a full plan gives the recovery once. Returns (done, message)."""
    clinic = clinic_open_for(run_state)
    if clinic is None:
        return False, "There is no clinic open right now."
    helped, why = clinic_score(clinic, plan)
    if helped is None:
        return False, why
    total = len(clinic["cases"])
    if helped < total:
        return False, f"{helped} of {total} feel better. Someone needs something else: swap a supply and treat again."
    entry = run_state.event_log[-1]
    amount = max(1, int(round(entry["damage"] * CLINIC_RECOVERY_SHARE)))
    run_state.resources += amount
    entry["clinic"] = amount
    runstate.meta["clinic_cared"] = runstate.meta.get("clinic_cared", 0) + total
    save_meta()
    return True, f"Everyone is cooler and resting. Recovery: +{amount} resources."
```

  `aftermath_persist.py` `_sanitize_meta`: directly before its final `return meta` add
  `cared = data.get("clinic_cared", 0)` / `if isinstance(cared, int) and not isinstance(cared, bool) and cared > 0:` /
  `meta["clinic_cared"] = min(cared, 10 ** 6)  # R4-PA-2`.
- **Engine tests, NEW file `tests/test_field_clinic.py`:**

```python
"""LA-13 / R4-PA-2: the field clinic is always solvable, retries are free and a full plan pays once."""
import itertools


def _perfect_plan(m, clinic):
    pool = [k for k, n in clinic["supplies"].items() for _ in range(n)]
    for plan in itertools.permutations(pool):
        if m.clinic_score(clinic, list(plan))[0] == len(clinic["cases"]):
            return list(plan)
    return None


def _to_the_first_heatwave(game_env):
    game_env.resolve_event()  # classic event 1: flood
    game_env.resolve_event()  # classic event 2: heatwave
    return game_env.run


def test_every_clinic_has_a_perfect_plan(game_env):
    m = game_env.module
    for run_number in range(1, 31):
        for index in range(40):
            clinic = m.clinic_cases(run_number, index)
            assert sum(clinic["supplies"].values()) == 4 and _perfect_plan(m, clinic) is not None


def test_the_clinic_opens_only_after_a_heat_event(game_env):
    m = game_env.module
    assert m.clinic_open_for(game_env.run) is None
    game_env.resolve_event()
    assert m.clinic_open_for(game_env.run) is None
    game_env.resolve_event()
    assert m.clinic_open_for(game_env.run) is not None


def test_a_wrong_plan_changes_nothing_and_a_full_plan_pays_once(game_env):
    m = game_env.module
    r = _to_the_first_heatwave(game_env)
    clinic = m.clinic_open_for(r)
    before = r.resources
    assert m.clinic_treat(r, ["water", "water", "water", "water"])[0] is False
    assert r.resources == before and "clinic" not in r.event_log[-1]
    plan = _perfect_plan(m, clinic)
    done, _message = m.clinic_treat(r, plan)
    expected = max(1, int(round(r.event_log[-1]["damage"] * 0.3)))
    assert done is True and r.resources == before + expected and r.event_log[-1]["clinic"] == expected
    assert m.clinic_open_for(r) is None and m.clinic_treat(r, plan)[0] is False
    assert m.meta["clinic_cared"] == 4


def test_the_clinic_number_survives_a_save(game_env):
    m = game_env.module
    r = _to_the_first_heatwave(game_env)
    m.clinic_treat(r, _perfect_plan(m, m.clinic_open_for(r)))
    m.load_state(m.get_state())
    assert "clinic" in game_env.run.event_log[-1] and m.clinic_open_for(game_env.run) is None


def test_bad_meta_is_cleaned(game_env):
    m = game_env.module
    assert "clinic_cared" not in m._sanitize_meta({"clinic_cared": "lots"})
    assert m._sanitize_meta({"clinic_cared": 8})["clinic_cared"] == 8
```

- **Page (one step: markup, render, handler, wiring, tests).** `index.html`, directly after
  `<p id="last-event-display" class="status-line"></p>`:

```html
      <!-- R4-PA-2: field clinic after a heat event (optional, no clock, retry freely). -->
      <section id="clinic-panel" class="section clinic-panel" aria-labelledby="clinic-heading" hidden>
        <h2 id="clinic-heading" class="panel-heading">🩺 Field clinic</h2>
        <p class="panel-note">The heat has left a few people unwell. Give each one the supply that helps them. A wrong plan loses nothing: swap and treat again. Everyone helped gives back some of the damage.</p>
        <p id="clinic-supplies" class="panel-note"></p>
        <ol class="clinic-cases">
          <li><span id="clinic-case-0-label"></span> <select id="clinic-case-0" aria-labelledby="clinic-case-0-label"><option value="">Choose...</option><option value="water">Water</option><option value="shade">Shade tent</option><option value="cooling">Cool cloths</option><option value="cot">Rest cot</option></select></li>
          <li><span id="clinic-case-1-label"></span> <select id="clinic-case-1" aria-labelledby="clinic-case-1-label"><option value="">Choose...</option><option value="water">Water</option><option value="shade">Shade tent</option><option value="cooling">Cool cloths</option><option value="cot">Rest cot</option></select></li>
          <li><span id="clinic-case-2-label"></span> <select id="clinic-case-2" aria-labelledby="clinic-case-2-label"><option value="">Choose...</option><option value="water">Water</option><option value="shade">Shade tent</option><option value="cooling">Cool cloths</option><option value="cot">Rest cot</option></select></li>
          <li><span id="clinic-case-3-label"></span> <select id="clinic-case-3" aria-labelledby="clinic-case-3-label"><option value="">Choose...</option><option value="water">Water</option><option value="shade">Shade tent</option><option value="cooling">Cool cloths</option><option value="cot">Rest cot</option></select></li>
        </ol>
        <button id="clinic-treat-button" type="button" class="primary">Treat</button>
        <p id="clinic-message" class="panel-note" role="status" aria-live="polite"></p>
      </section>
```

  `aftermath_bonuses.py`, after the clinic engine:

```python
def render_field_clinic():
    """R4-PA-2: shows the clinic only while one is open; the selects keep the player's choices between redraws."""
    panel = _el("clinic-panel")
    if panel is None:
        return  # a cached older page without the clinic
    clinic = clinic_open_for(runstate.run)
    panel.hidden = clinic is None
    if clinic is None:
        return
    for n, case in enumerate(clinic["cases"]):
        document.getElementById(f"clinic-case-{n}-label").innerText = case["text"]
    stock = [f"{label} x{clinic['supplies'][key]}" for key, label in CLINIC_SUPPLIES.items() if clinic["supplies"][key]]
    document.getElementById("clinic-supplies").innerText = "On hand: " + ", ".join(stock) + "."
```

  (bonuses already has `_el` from persist; add `document` to its `from js import ...` line). `aftermath_renderer.py`
  `render()`: add `render_field_clinic()` directly after the existing `render_neighbour_aid()` call (import it from
  bonuses). `aftermath_handlers.py`:

```python
def on_clinic_treat(event=None):
    """R4-PA-2: check the player's plan; a full plan gives the recovery, anything else just says what to change."""
    plan = [document.getElementById(f"clinic-case-{n}").value for n in range(CLINIC_CASES_PER_EVENT)]
    done, message = clinic_treat(runstate.run, plan)
    render()
    if done:
        for n in range(CLINIC_CASES_PER_EVENT):
            document.getElementById(f"clinic-case-{n}").value = ""
        _flash_element("resources-display")
    document.getElementById("clinic-message").innerText = message
    announce(message)
```

  (`_flash_element` is already imported in handlers; check with grep, else import it from `aftermath_panels`).
  `game.py` `setup()`: directly after the `undo-allocation-button` listener add
  `document.getElementById("clinic-treat-button").addEventListener("click", create_proxy(on_clinic_treat))` (add
  `on_clinic_treat` to game.py's handlers import). `tests/conftest.py` `ELEMENT_IDS`: add `"clinic-panel",
  "clinic-supplies", "clinic-treat-button", "clinic-message"` and `clinic-case-0`..`clinic-case-3` with their
  `-label` ids. CSS (`style-3-panels.css`, end): `.clinic-cases { display: grid; gap: 0.4rem; padding-left: 1.2rem; }`.
  Fake-DOM test (append to `tests/test_field_clinic.py`):

```python
def test_the_panel_shows_after_a_heatwave_and_treat_pays(game_env):
    m = game_env.module
    r = _to_the_first_heatwave(game_env)
    assert game_env.elements["clinic-panel"].hidden is False
    assert game_env.elements["clinic-supplies"].innerText.startswith("On hand: ")
    for n, key in enumerate(_perfect_plan(m, m.clinic_open_for(r))):
        game_env.elements[f"clinic-case-{n}"].value = key
    game_env.elements["clinic-treat-button"].dispatch("click", None)
    assert game_env.elements["clinic-message"].innerText.startswith("Everyone is cooler and resting.")
    assert game_env.elements["clinic-panel"].hidden is True
```

  Browser test, NEW `tests/test_field_clinic_browser.py` (copy `test_example_browser.py`): click
  `#resolve-event-button` twice (wait for `#progress-display` to read "Event 3 of 7"); `#clinic-panel` is visible;
  click `#clinic-treat-button` with nothing chosen; `#clinic-message` text is "Choose a supply for every person.";
  `page.errors == []`.
- **Lifetime Stats line** (last step). `aftermath_codex.py` `render_stats_panel`: directly after
  `panel.appendChild(heading)` add `cared = runstate.meta.get("clinic_cared", 0)` / `if cared:` / a `<p>` with
  `innerText = f"People cared for at field clinics: {cared}"` appended to the panel (so it shows even before any logged
  run). Test: set `game_env.module.meta["clinic_cared"] = 8`, open stats (`stats-toggle-button` click), the panel's
  text contains "People cared for at field clinics: 8" (read the fake element's children or `innerText` the way
  `tests/test_backlog_wave2.py` reads the stats panel).

### R4-PA-1: relief convoys to a neighbouring town
- **Rule.** Once per run, between events (after at least one event has been faced and before the run is complete), you
  may send a relief convoy of 10, 20 or 30 resources downriver to a neighbouring town the computer runs. It costs
  exactly what you choose, and Undo (U) recalls it until you face the next event (it goes on the allocation history).
  The neighbours send back 1.5 times as much (15, 30 or 45) just before the SECOND event of a later ordinary run (never
  the run that sent it, never a friend's challenge, Today's run or a built schedule; it waits and never expires). Only
  one convoy can be on the road: while a return is pending you cannot send another. A line always says what is on the
  road and when it arrives: nothing is luck.
- **Records.** R-31 says help from outside never makes a record. The run that RECEIVES a return is tagged
  (`"convoy_back": N` on the event and in its log entry) and treated exactly like a neighbour-aid run: no Past Runs
  record, no toughest-run badge, no ghost, no run code, off the hardest-schedule board. The SENDING run is not tagged
  (giving only lowers its own score). A player who cares about records simply does not send convoys.
- **Balance.** At most +15 net resources over two runs (under 1 knowledge point): a kindness with a small thank-you,
  not a strategy. Lifetime counts in `meta`: `convoys_sent` and `convoy_resources`, shown in Lifetime Stats
  ("Relief convoys sent: N (X resources)").
- **Saves.** Run save: only the `convoy` (sent) and `convoy_back` (received) numbers inside event-log entries.
  `meta["convoy_due"] = {"amount": 15|30|45, "run": N}` while a return is pending (removed when it arrives), plus the two
  lifetime counts once positive; all cleaned in `_sanitize_meta`. Reloading an older run save never pays a return
  twice (the return lives in `meta`, which is cleared on arrival) and never lets a second convoy leave (blocked while
  one is due).
- **Engine code**, `aftermath_bonuses.py` at the end (after the R4-PA-2 clinic code if merged; it also needs
  `save_meta` from persist):

```python
# ---------------------------------------------------------------------------
# R4-PA-1: relief convoys. Once per run you may send 10, 20 or 30 resources to a neighbouring town; 1.5 times as
# much comes back before the second event of a later ordinary run. One convoy on the road at a time; Undo recalls
# it until the next event. The run that receives a return is tagged like neighbour aid (never a record).
# ---------------------------------------------------------------------------
CONVOY_AMOUNTS = (10, 20, 30)
CONVOY_RETURN_SHARE = 1.5
CONVOY_RETURN_INDEX = 1


def convoy_sent(run_state):
    return sum(e.get("convoy", 0) for e in run_state.event_log)


def convoy_due():
    due = runstate.meta.get("convoy_due")
    return due if isinstance(due, dict) else None


def can_send_convoy(run_state, amount):
    return (amount in CONVOY_AMOUNTS and not run_state.normalised and not run_state.custom_events
            and bool(run_state.event_log) and not run_state.is_complete() and not convoy_sent(run_state)
            and convoy_due() is None and run_state.resources >= amount)


def send_convoy(run_state, amount):
    """Sends a convoy (one per run). Returns True when it left."""
    if not can_send_convoy(run_state, amount):
        return False
    run_state.resources -= amount
    run_state.event_log[-1]["convoy"] = amount
    run_state.allocation_history.append(("convoy", amount))
    runstate.meta["convoy_due"] = {"amount": int(amount * CONVOY_RETURN_SHARE), "run": run_state.run_number}
    runstate.meta["convoys_sent"] = runstate.meta.get("convoys_sent", 0) + 1
    runstate.meta["convoy_resources"] = runstate.meta.get("convoy_resources", 0) + amount
    save_meta()
    return True


def recall_convoy(run_state, amount):
    """Undo of a convoy before the next event: everything goes back as it was."""
    run_state.resources += amount
    run_state.event_log[-1].pop("convoy", None)
    runstate.meta.pop("convoy_due", None)
    runstate.meta["convoys_sent"] = max(0, runstate.meta.get("convoys_sent", 0) - 1)
    runstate.meta["convoy_resources"] = max(0, runstate.meta.get("convoy_resources", 0) - amount)
    save_meta()


def convoy_return_due(run_state):
    """Resources arriving with the event about to resolve: the pending return, at a later ordinary run's 2nd event."""
    due = convoy_due()
    if due is None or run_state.normalised or run_state.custom_events or run_state.event_index != CONVOY_RETURN_INDEX:
        return 0
    return due["amount"] if run_state.run_number > due["run"] else 0


def take_convoy_return():
    runstate.meta.pop("convoy_due", None)
    save_meta()


def convoy_message(run_state):
    """The line under the neighbour-aid line: what is on the road, or what was sent."""
    due = convoy_due()
    if due is not None:
        if run_state.run_number > due["run"] and not run_state.normalised and not run_state.custom_events:
            if run_state.event_index <= CONVOY_RETURN_INDEX:
                return f"Your neighbours downriver will send back {due['amount']} resources before event 2 of this run."
            return f"Your neighbours will send back {due['amount']} resources before event 2 of your next ordinary run."
        return f"Convoy on the road: your neighbours will send back {due['amount']} resources before event 2 of your next run."
    if convoy_sent(run_state):
        return "Relief convoy sent this run."
    return ""

```

  `aftermath_persist.py` (it comes before bonuses), directly above `def _sanitize_meta(data):`:

```python
def _sanitize_convoy_meta(data, meta):
    """Called from _sanitize_meta: keep only well-formed convoy records."""
    due = data.get("convoy_due")
    if isinstance(due, dict):
        amount, run = due.get("amount"), due.get("run")
        if amount in (15, 30, 45) and isinstance(run, int) and not isinstance(run, bool) and run > 0:
            meta["convoy_due"] = {"amount": amount, "run": run}
    for key in ("convoys_sent", "convoy_resources"):
        value = data.get(key, 0)
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            meta[key] = min(value, 10 ** 6)
```

  and in `_sanitize_meta`, directly before its final `return meta`, `_sanitize_convoy_meta(data, meta)  # R4-PA-1`.
  `RunState` (`aftermath_model_run.py`; add `convoy_return_due, recall_convoy, take_convoy_return` to its
  `from aftermath_bonuses import (...)`): in `undo_last_allocation`, directly before its final `else:` add
  `elif kind == "convoy":  # R4-PA-1` / `recall_convoy(self, units)`. In `resolve_next_event`, directly after
  `self.resources += aid` add `back = convoy_return_due(self)  # R4-PA-1` / `self.resources += back`; directly after the
  `self.event_log.append({...})` line add `if back:` / `self.event_log[-1]["convoy_back"] = back` /
  `take_convoy_return()`. Directly after the `aid_given` property add:

```python
    @property
    def convoy_back_given(self):
        """R4-PA-1: resources a relief convoy's return brought this run (0 almost always)."""
        return sum(e.get("convoy_back", 0) for e in self.event_log)
```

  In the `run_log_history.append({...})` dict, directly after the `neighbour_aid` line, add
  `**({"convoy_back": self.convoy_back_given} if self.convoy_back_given else {}),  # R4-PA-1`. In the payout block
  change `_report_hardest_schedule(self)`'s guard so a run with `self.convoy_back_given` does not report (add
  `and not self.convoy_back_given` to that `if`).
- **Engine tests, NEW file `tests/test_convoys.py`:**

```python
"""LA-13 / R4-PA-1: relief convoys cost what you choose, come back 1.5x next run, and never make a record."""


def _after_one_event(game_env):
    game_env.resolve_event()
    return game_env.run


def _finish(game_env):
    while not game_env.run.is_complete():
        game_env.resolve_event()


def test_a_convoy_costs_what_you_choose_and_undo_recalls_it(game_env):
    m = game_env.module
    r = _after_one_event(game_env)
    before = r.resources
    assert m.send_convoy(r, 20) is True
    assert r.resources == before - 20 and m.meta["convoy_due"] == {"amount": 30, "run": r.run_number}
    assert r.undo_last_allocation() is True
    assert r.resources == before and "convoy_due" not in m.meta and m.convoy_sent(r) == 0


def test_one_convoy_per_run_and_one_on_the_road(game_env):
    m = game_env.module
    r = _after_one_event(game_env)
    assert m.can_send_convoy(r, 10) is True
    m.send_convoy(r, 10)
    assert m.can_send_convoy(r, 10) is False
    _finish(game_env)
    game_env.start_new_run()
    game_env.resolve_event()
    assert m.can_send_convoy(game_env.run, 10) is False  # the first return is still on the road


def test_the_return_arrives_before_event_two_of_the_next_run_only(game_env):
    m = game_env.module
    m.send_convoy(_after_one_event(game_env), 30)
    game_env.resolve_event()  # same run, event 2: nothing comes back yet
    assert "convoy_back" not in game_env.run.event_log[1]
    _finish(game_env)
    game_env.start_new_run()
    game_env.resolve_event()
    assert "convoy_back" not in game_env.run.event_log[0]
    game_env.resolve_event()
    assert game_env.run.event_log[1]["convoy_back"] == 45 and "convoy_due" not in m.meta


def test_a_receiving_run_is_never_a_record(game_env):
    m = game_env.module
    m.send_convoy(_after_one_event(game_env), 30)
    _finish(game_env)
    game_env.start_new_run()
    _finish(game_env)
    assert m.run_log_history[-1]["convoy_back"] == 45
    assert len(m.run_log_history) - 1 not in m.new_record_run_indexes()
    assert m.run_code_fields(game_env.run) is None and m.ghost_run_eligible(game_env.run) is False


def test_no_convoys_in_challenge_runs_and_bad_meta_is_cleaned(game_env):
    m = game_env.module
    challenge = m.RunState(run_number=2, normalised=True, draw=3)
    challenge.resolve_next_event()
    assert m.can_send_convoy(challenge, 10) is False
    assert "convoy_due" not in m._sanitize_meta({"convoy_due": {"amount": 999, "run": 1}})
    assert m._sanitize_meta({"convoy_due": {"amount": 45, "run": 3}})["convoy_due"] == {"amount": 45, "run": 3}
```

- **Records (second engine step).** `aftermath_pastruns.py`: `new_record_run_indexes`, `toughest_survived_run_badge_earned`
  and `toughest_badge_title` each skip an entry with `entry.get("convoy_back")` exactly where they skip
  `entry.get("neighbour_aid")` (extend that `if` with `or entry.get("convoy_back")`). `aftermath_challenges.py`:
  `ghost_run_eligible` adds `or getattr(run_state, "convoy_back_given", 0)` inside its `not (...)`; `run_code_fields`
  returns None when `getattr(run_state, "convoy_back_given", 0)`. Test: `test_a_receiving_run_is_never_a_record` above
  (it fails until this step lands, so this step's runner should run the whole `tests/test_convoys.py`).
- **Page.** `index.html`, directly after `<p id="neighbour-aid-display" ...></p>`:

```html
      <!-- R4-PA-1: relief convoys (optional; Undo recalls one until the next event). -->
      <div id="convoy-panel" class="convoy-panel" hidden>
        <label for="convoy-amount-select">Send a relief convoy downriver</label>
        <select id="convoy-amount-select"><option value="10">10 resources</option><option value="20">20 resources</option><option value="30">30 resources</option></select>
        <button id="convoy-send-button" type="button">Send convoy</button>
        <p class="panel-note">Your neighbours send back half as much again before event 2 of your next run. A run that receives help is kept off records, like mutual aid.</p>
      </div>
      <p id="convoy-display" class="status-line" role="status" hidden></p>
```

  `aftermath_bonuses.py`, after the convoy engine:

```python
def render_convoys():
    """R4-PA-1: the send form while a convoy can leave, and the line about the one on the road."""
    panel, line = _el("convoy-panel"), _el("convoy-display")
    if panel is None or line is None:
        return  # a cached older page without convoys
    panel.hidden = not can_send_convoy(runstate.run, CONVOY_AMOUNTS[0])
    text = convoy_message(runstate.run)
    line.innerText = text
    line.hidden = not text
```

  `aftermath_renderer.py` `render()`: `render_convoys()` directly after `render_neighbour_aid()`. `aftermath_handlers.py`:

```python
def on_send_convoy(event=None):
    """R4-PA-1: send the chosen convoy; Undo recalls it until the next event."""
    amount = int(document.getElementById("convoy-amount-select").value or 0)
    sent = send_convoy(runstate.run, amount)
    render()
    if sent:
        _flash_element("resources-display")
        announce(f"Relief convoy of {amount} resources sent downriver. Undo recalls it until the next event.")
```

  `game.py` `setup()`: wire `convoy-send-button` click to `on_send_convoy` (import it). `tests/conftest.py`
  `ELEMENT_IDS`: `"convoy-panel", "convoy-amount-select", "convoy-send-button", "convoy-display"`. CSS
  (`style-3-panels.css`, end): `.convoy-panel { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; }`.
  Fake-DOM test (append to `tests/test_convoys.py`):

```python
def test_the_send_button_sends_and_the_line_says_so(game_env):
    _after_one_event(game_env)
    assert game_env.elements["convoy-panel"].hidden is False
    game_env.elements["convoy-amount-select"].value = "20"
    game_env.elements["convoy-send-button"].dispatch("click", None)
    assert game_env.elements["convoy-panel"].hidden is True
    assert game_env.elements["convoy-display"].innerText.startswith("Convoy on the road")
```

  Browser test, NEW `tests/test_convoys_browser.py`: resolve once (wait for "Event 2 of 7"), `#convoy-panel` visible,
  `select_option("#convoy-amount-select", "20")`, click `#convoy-send-button`, `#convoy-display` text starts with
  "Convoy on the road", click `#undo-allocation-button`, `#convoy-panel` visible again; `page.errors == []`.
- **Lifetime Stats line** (with the clinic line): after the heading, when `runstate.meta.get("convoys_sent")`, a `<p>`
  "Relief convoys sent: N (X resources)".

## Run variants: starting twists (GE-24, 2026-12-23)
- `aftermath_variants.py` (after `aftermath_rules`) holds the fixed tables (`TWISTS`) and pure helpers; `aftermath_runoptions.py` (after `aftermath_model_run`) builds the Run options panel's controls in Python (`build_run_options`, so `index.html` only holds the empty `#run-options-panel`/`#run-options-body`, which keeps it under its cap), reads them into a new run (`apply_run_options`) and keeps them in step with the live run (`render_run_options`). A new option control goes in `build_run_options`, its id in `RUN_OPTION_IDS`, and its read/write in `apply_run_options`.
- Twist: `RunState.twist` (key of `TWISTS`, default `none`), `set_twist(key)` (delta based, never stacks, only while `can_change_options()`), `growth_locked()`, `growth_lost()`, `growth_income()`. `get_state()` writes `twist` only when it is not `none`; `load_state` accepts a missing or unknown value (no twist) and does not re-apply the deltas (the saved numbers already hold them). "Surprise me" is `twist_for_run_number(n)`, a pure function of the run number.
- Tests: `tests/test_twists.py`.

## Lucky breaks and dark omens (GE-27, 2026-12-23)
- `omen_for(run_number, event_index)` (`aftermath_variants.py`) is a pure hash: seed `(run*41 + index*29 + 11) % 100`, 0-2 lucky (x0.7), 3-4 dark (x1.3), run 1 never. `RunState.omens` (opt-in, saved as `omens: true` only when on), `set_omens`, `omen_at(index)`, `severity_modifier(index)` (the one place options multiply into severity: `severity_at` and `expected_damage_range` both use it). The event_log entry gets `omen` and the run log gets `omens: true` only when it applied. Banners: `omen_text()` on the Next line, last-event line, schedule strip detail, announcement and Past Runs lines. Tests: `tests/test_omens.py`.

## Critical insights (GE-28, 2026-12-23)
- `insight_for(run_number, event_index)` (`aftermath_variants.py`): seed `(run*53 + index*19 + 5) % 100 < 15`. `RunState.insight` (opt-in, saved as `insight: true` only when on), `set_insight`, `insight_at(index)`, `insight_count()`. At resolve, an event that was flawless at an insight event gets `insight: true` in its `event_log` entry (so a save keeps it); `knowledge_breakdown()` adds `insights` and `insight_bonus` (+1 each, on top of the Flawless Defense bonus) into `total`. Hint: `flawless_hint_text` names the insight event beforehand. Tests: `tests/test_insights.py`.

## Cursed Seasons (GE-7, 2026-12-23)
- `CURSES`, `CURSE_KNOWLEDGE_MULTIPLIER`, `CURSE_TIERS`, `clean_curses`, `curse_text` in `aftermath_variants.py`. `RunState.curses` (tuple in catalogue order, saved as a list only when non-empty, bad values dropped on load), `set_curses`. Deluge is in `severity_modifier(index)`, Famine in `growth_income()`/`growth_scale()` (the Growth button and readout use the same), Blindfold removes `early_warning` in `_unlocked()`. `knowledge_breakdown()` applies the multiplier last, rounding half up and never below the uncursed total; the run log keeps `curses` (Past Runs shows the tier). A challenge run ignores curses. The checkboxes stay ticked from run to run until changed (the panel's status line always says what is active). Tests: `tests/test_curses.py`.

## Emergency actions (GE-6, 2026-12-23)
- `EMERGENCY_ACTIONS` (`aftermath_variants.py`) names the skill, cost and bonus; there are NO new skills (an action is unlocked by owning an existing one, so the tree, the skill map and every count of skills are unchanged). `RunState.emergency_status/arm_emergency/disarm_emergency/emergency_bonus`, `emergency_used`, `emergency_armed`; `mitigation_for` and `damage_breakdown` add the bonus (a sixth source, 'Emergency action'). `resolve_next_event` -> `_settle_cover_and_emergency` spends it and writes `emergency` into the event_log entry. get_state keys `emergency_used` / `emergency_armed` only when set (the saved resources are already net of the cost, so the armed one must be saved); load drops bad values. UI: `aftermath_eventactions.py` (a module after `aftermath_runoptions`) builds the buttons once into the empty `#event-actions` container; `_make_event_action_handler` in the handlers file. Locked actions are listed in words, not as buttons (phone height). Tests: `tests/test_emergency_actions.py`.

## Insurance and bets (GE-12, 2026-12-23)
- Prices come from `expected_damage_range(run)` (`insurance_premium`, `bet_limit` in `aftermath_variants.py`; constants there). `RunState.cover_quote/set_cover/clear_cover`, `cover` = {kind, paid, limit}; settled in `_settle_cover_and_emergency` (insurance returns 60% of the damage; a won bet returns 1.5x the stake) which writes `cover` {kind, paid, back} into the event_log entry (Past Runs, announcement and last-event line use `cover_text`). Saved as `cover` only while held (validated by `clean_cover`). The two share the `#event-actions` panel with GE-6. Tests: `tests/test_cover.py`.

## Legacy monuments (GE-30, 2026-12-23)
- `aftermath_monuments.py` (after `aftermath_flourish`): `earn_monument(run)` is called from `resolve_next_event`'s once-per-run payout block (so the double-award guard covers it); needs >= 4 runs in `run_history`, rank among earlier scores <= 3, and no neighbour aid or custom schedule. Stored in `meta['monuments']` ([{run, score, rank, name}], oldest first, max 30, the key exists only once there is one; sanitised by `_sanitize_monuments`, rides the progress export). `render_monuments()` builds `#settlement-monuments` inside the art (decorative, aria-hidden, newest 6) and `#trophy-shelf` (built by `build_trophy_shelf()` into the Past Runs panel at start-up, so no markup in `index.html`) lists every plaque as text. No animation. Tests: `tests/test_monuments.py`.

## Run recap highlight reel (GE-29, 2026-12-23)
- `aftermath_reel.py` (after `aftermath_monuments`): `reel_cards(event_log)` (worst hit = most damage, best save = most prevented, first on ties), `reel_mode(run)`, `skip_reel()`, `render_run_reel(container, run)` called from `render()` between the summary stats line and the event lines. New live names `reel_started` ((run number, clock)) and `reel_skipped` (run number) in `aftermath_runstate.py`. The sequence is CSS only: `.run-reel--animated` is added only when `effects_enabled()` (Settings: Reduce motion and Effects off both remove it) and each card carries an `animation-delay` reduced by the time already elapsed, so the render()s that happen while it plays carry on instead of restarting it; after 5 s (or a skip) the cards are rendered at rest. The Skip button is caught by one click listener on `#run-summary-panel` (`on_run_summary_click`) because the summary is rebuilt every render. Tests: `tests/test_run_reel.py`.

## Place art and weather overlay (E-8, 2026-12-23)
- `PLACE_ART`, `WEATHER_OVERLAY`, `place_art_for()` in `aftermath_variants.py` (one entry per scenario; a hand-built schedule uses the mixed settlement). `render_settlement_place()` (in `aftermath_flourish.py`, called by `render_settlement_look()`) sets `settlement-visual--place-<key>` on `#settlement-visual`, its tooltip and a glyph in a decorative child `#settlement-place-mark`; `_play_weather_overlay(entry)` (called by `play_hit_effect`, so it is already a no-op with Reduce motion or Effects off) flashes `weather--rain|storm|heat|haze` on a decorative child `#settlement-weather` for `WEATHER_OVERLAY_MS`. Both children are created in Python on first use (no markup). CSS is in `style.css` ABOVE the Y11b light-theme block (that test requires everything below it to be light-theme rules); the overlay is hidden by `html[data-effects=false]`, `html[data-reduced-motion=true]` and `prefers-reduced-motion`. Tests: `tests/test_place_art.py`.

## Z-6 Weekly challenge (2026-12-23)

- **Z-6 Weekly challenge.** `aftermath_weekly.py` (before `aftermath_renderer` in `_PART_NAMES` and in `boot.js`; the page also loads `shared/weekly.js` and writes `shared/weekly.py` into Pyodide): the hub picks one game and modifier per UTC week from `shared/weekly-schedule.json`; this game implements its own ones: its modifiers are two run options with a result (`aftermath_deluge_famine`: both curses, finish with 25 resources; `aftermath_fortified_slum`: the twist, finish with 120), on a plain classic run only: taking it on calls `set_curses()` / `set_twist()` while `can_change_options()`, and the check reads `runstate.run`. `render()` calls `sync_weekly(render)` after `render_challenge()`. Tests: `tests/test_weekly.py`. A `weekly_lib.Adapter` shows the corner card only in that game's week, checks only once the player has taken it on (`noyvj-weekly-v1`, per device), and never writes into a save, so old saves load unchanged. Wording rule: never "missed", "failed" or a streak; a goal that cannot be met on this run says nothing is lost.

## Owner decisions (answered 2026-12-23)

The owner answered these on the ideas sheet; "yes" means the recommended answer is accepted.

- **Af1** Aftermath: the insurance and bet prices (insurance costs 50% of the damage midpoint and pays 60% back; the bet stakes 20 for 30 back at 85% of the midpoint) are my guesses. Are they about right, or should they cost more?
  Decision: keep them for now; say "more" and I will raise them.
- **Af2** Aftermath: the cursed-season names (Deluge, Famine, Blindfold) and the tier names (Singed, Scorched, Cinderborn) are my own wording. Any changes?
  Decision: keep them. Tell me the names you would rather have.
- **Af3** Aftermath: should the Compound Disaster boss (GE-4) reuse the emergency actions between its two phases, or get its own button?
  Decision: reuse the emergency actions.
- **Af4** Aftermath: for the challenge gauntlet (GE-11), should gauntlet runs switch the skill tree off so the par is fixed and provable?
  Decision: yes, tree off, so every gauntlet has one provable par.
- **La7** Aftermath: the skill map already pans and zooms (E-2), with Ctrl+wheel to zoom so the page can still scroll. For the hover card on each skill (R4-AFPC-1), keep Ctrl+wheel, and show the skill's earned rank instead of "which runs used it" (the game keeps ranks by use, not a list of runs)?
  Decision: yes to both. Say yes and the local AI adds the hover card (cost, effect, rank) and the item is done; say "plain wheel" if you want the wheel alone to zoom.

## Compound Disaster boss (GE-4, 2026-12-23)
- `aftermath_boss.py` (after `aftermath_variants`): `BOSS_PHASES` (storm, then infrastructure failure), `BOSS_SEVERITY_FACTOR` 1.25, `BOSS_FACED_KNOWLEDGE` 4, `BOSS_HELD_KNOWLEDGE` 4, `boss_knowledge(event_log)`, `boss_hint(run)`. Interpretation of "an optional 8th event on extended runs": the two phases are appended AFTER the scenario's schedule (so 9 events on a classic run, 16 on an Extended Run); it is allowed on both, not only on extended runs (owner question Bo1).
- `RunState.boss` (opt-in, saved as `boss: true` only when on, `load_state` accepts only a real true and rebuilds the longer schedule with `set_boss(True, force=True)`), `set_boss`, `boss_phase_at(index)`. `severity_modifier(index)` multiplies in the 1.25 (the one place options multiply into severity, so the preview and the damage agree). The two event_log entries carry `boss: 1|2`; the run log entry carries `boss: true`.
- Knowledge: `knowledge_breakdown()` adds `boss_bonus` (4 for facing both phases, 8 when each phase prevented at least half of its damage, `HELD_PREVENTED_FRACTION`) into the bonus before the curse multiplier; nothing is paid for a half-faced boss and nothing is ever taken away.
- Af3 (recommended answer applied): the boss reuses the emergency actions (one armed before each phase, once per run per action). `BOSS_REUSES_EMERGENCY_ACTIONS = False` closes them for the two phases instead.
- Kept off every comparison, like neighbour aid: records and toughest-run badge (`entry.get("boss")`), ghosts (`ghost_run_eligible`), run codes (`run_code_fields`), monuments, the hardest-schedule board, the weekly challenge. `run_mode` strips the two phases before matching the scenario, and the label reads ", Compound Disaster".
- UI is built in Python: the checkbox and blurb in the Run options body (`boss-toggle`, `boss-blurb`, in `RUN_OPTION_IDS`), the hint line `#boss-note` at the top of `#event-actions`; the next-event line adds the phase. No markup in `index.html`, no new Desktop window (it sits inside the existing Run options window).
- Tests: `tests/test_boss.py`.

## Challenge gauntlet (GE-11, 2026-12-23)
- `aftermath_gauntlet.py` (after `aftermath_boss`): `GAUNTLETS` (four hand-built schedules: The Three Floods, Blackout Week, Everyone Is Angry, Long Hot Summer; each has `events`, `severities`, `optimum`, `par`), `GAUNTLET_ORDER`, `best_line(events, severities)` (exact: for each (resilience, growth) pair after each event it keeps the line with most resources, which loses nothing because more resources are never worse), `par_for`, `par_line_text`. Par is `int(0.9 * optimum)` (`GAUNTLET_PAR_SHARE`), so it is always reachable. `tests/test_gauntlet.py` re-derives every `optimum` and `par` from `best_line`, replays the best line through the real `RunState`, throws random lines at the engine (none beats the optimum) and cross-checks the search against an independent brute force on a three-event prefix.
- Af4 (recommended answer applied): `GAUNTLET_TREE_OFF = True`; `RunState(gauntlet=key)` is then built `normalised` (no tree, no memory, no options, no emergency actions, no knowledge, no history, no run code, no ghost), severities read from the table in `severity_at` (a table, not the run-number hash). If the constant were flipped the pars would have to be proved again.
- Ticks: `meta["gauntlet"]` = {key: {"best": int, "par": bool}} (the key exists only once one is finished; `_sanitize_gauntlet` drops unknown keys and bad values; rides the progress export). `_note_gauntlet_result` (`aftermath_challenges.py`) keeps the best score and sets `par` once reached; a worse run never lowers either. Save: `get_state()` writes `gauntlet: <key>` only for a gauntlet run; `load_state` rebuilds it from the table and ignores an unknown name.
- UI is built in Python (`aftermath_gauntletui.py`): a fieldset at the end of the Run options body with one row and one Start button per gauntlet (`gauntlet-<key>-start-button`); `start_gauntlet(key)` (`aftermath_actions.py`) only starts between runs. The banner, result text (names par and shows the best line, never says failed) and challenge stats line are in `aftermath_challenges.py`.
- Observation for the owner (Af5): in this economy a growth unit (20) pays 8 every event, a resilience unit (25) saves about 2-3 per event, so every gauntlet's best line is "buy growth first, then nothing": the par lines are all the same shape. Making resilience matter would need a rule change or per-gauntlet twists (growth locked, for example); not done because it would change classic balance.
- Tests: `tests/test_gauntlet.py`.

## Mystery skill nodes (GE-17, 2026-12-23)
- Design decision: an OVERLAY, not two new `SKILLS` entries. `MYSTERY_NODES` (`aftermath_mystery.py`, after `aftermath_gauntlet`) are kept in `meta["mystery"]` (a sorted list, the key exists only once a node is owned; `clean_mystery_owned` in `_sanitize_meta`; rides the progress export), so `len(SKILLS)` (7), `skill_tree_strength()`, the `full_skill_tree` achievement, Second Founding readiness, skill ranks and the skill map layout are untouched. A node is paid for with spendable knowledge (`buy_mystery`, `aftermath_mysteryui.py`) and is never refunded or lost: a skill-tree reset leaves it owned, and it only rests while the skills it needs are gone (`mystery_state` 'dormant').
- Reveal: until its needs are owned a card reads '? Mystery node' plus the names of the skills it needs, no description. Revealed, it shows the effect, the exact odds (1 in `MYSTERY_ODDS_IN` = 10, fixed by `mystery_hit(node, run_number, event_index)`, a hash, never a roll, never in run 1) and this run's exact event numbers.
- Lucky Break (needs Early Warning Systems + Community Reserves): `RunState.severity_modifier(index)` multiplies in 0.5 on a hit, so the damage, the preview range and the saved severity all agree (same place as omens, boss and curses). Windfall Harvest (needs Adaptive Growth Practices + Reinforced Infrastructure): growth income is doubled at a hit event in `resolve_next_event`. Both read the live meta (a perk bought mid-run applies to the events still to come, like a skill), and neither applies to a challenge or gauntlet run (`normalised`). Touched events carry `mystery: [ids]` in their `event_log` entry (saved with the run), the next-event line names a touched event beforehand and the announcement says it afterwards.
- The panel is built in Python into `#skill-tree` (before the Reset button when the DOM allows), so `index.html` is unchanged and it lives inside the skill-tree's existing Desktop window. `tests/conftest.py` gained `skill-tree` in `ELEMENT_IDS`.
- Not done on purpose: no node on the skill map (the map is built from `SKILLS`), no new achievement (the achievement counts are pinned by tests).
- Tests: `tests/test_mystery.py`.

## Settlement districts mode (GE-8, 2026-12-24)
- `aftermath_districts.py` (after `aftermath_mystery`): `DISTRICTS`/`DISTRICT_ORDER` (3x3 grid, reading order: harbor market hill / riverside old_town farmland / depot campus clinic), `DISTRICT_HITS` (three districts per event type, fixed; flood = harbor, market, riverside), `DISTRICT_MITIGATION_PER_UNIT` 0.30, `DISTRICT_DISRUPTED_INCOME_SHARE` 0.5, `auto_layout`, `clean_layout`, `resilience_part`, `income_units`, `move_cursor`.
- Rules (on `RunState`, only when `layout` is not None, so a classic run runs exactly the old code): every unit owned is PLACED in one district (`layout = {"res": {district: n}, "grow": {...}}`); a unit bought goes to `district_cursor` (the selected district, a view choice that is never saved); `place_unit`/`lift_unit` move units between a district and the unplaced pool for free (unplaced units do nothing; nothing is lost); starting units from skills and twists are dealt out in `AUTO_ORDER` by `set_districts` and again by `set_twist`. An event shares its damage equally between its three districts, so its mitigation is the AVERAGE over those districts of `min(0.85, 0.30 x resilience units)` (`_resilience_part(event_type)`, used by `mitigation_fraction`, `mitigation_for` and `damage_breakdown`, so the preview, the damage and the waterfall agree; the other skill and emergency sources are added on top as before). A resilience unit in a hit district is therefore worth 0.30 / 3 = 0.10 of the event (twice the classic 0.05) and nothing against events that miss it. Growth units in a hit district pay half for that event (`growth_income(event_type)`; `growth_income()` with no event stays the full placed figure shown on the Growth line). `resilience_units_to_cap()` is the selected district's room to its 85% cap (3 units).
- Kept off records like a boss run: `RunState.off_records` (boss or districts) replaced the boss-only checks for ghosts, run codes, monuments, the weekly adapter and the hardest-schedule board; Past Runs and the toughest-run badge skip entries with `districts: true`; `run_mode_label` appends ", Districts". It still pays knowledge and joins the history like any run.
- Save: `get_state()` writes `districts: {"res": [9 ints], "grow": [9 ints]}` (DISTRICT_ORDER) only while on; `load_state` believes it only if it is nine non-negative ints of each kind (no bools) and no kind has more placed than the run owns, else the run loads as a classic one. The undo list (`_alloc_districts`) is not saved, like `allocation_history`. Event log entries carry `hit: [districts]`.
- UI is built in Python (`aftermath_districtsui.py`): `#districts-panel` is inserted into `#status` just above `#event-actions` (no `index.html` change, so no new Desktop window; it sits in the stage zone), nine buttons with a roving tab stop (one Tab stop, arrow keys move, Enter/Space selects), a selected-district line, a placed/unplaced line and four place/lift buttons. A district the next event hits is dashed AND says "(hit next)" and the aria-label says so (never colour only). The Run options checkbox is `districts-toggle`.
- Not done: no moving of a unit straight from one district to another (lift then place does it), no map art for the districts (the settlement picture is unchanged), no achievement, no per-district damage in Past Runs.
- Tests: `tests/test_districts.py`.

## Browser pass for GE-4, GE-8, GE-11, GE-17 (2026-12-24)
- One scripted Playwright pass (92 checks, 1440x900 and 360x740 on `index.html` and `pc.html`): Run options boss and districts boxes, the boss hint, the 3x3 grid (nine buttons at least 44px, arrow keys move the selection and the focus, place and lift), the gauntlet Start button, a gauntlet played to its tick, mystery nodes revealed and bought, no horizontal scroll, no page errors. It found the three new button groups at 38px on a mouse page, so the gauntlet, mystery and grid buttons now have `min-height: 44px` always.
- Pre-existing, not changed: at 360px wide the Desktop boot (`pc.html`) squeezes the stage (`#status`) to about 42px and shows the phone dock over it; the same on `main` before these changes. Phones should use `index.html` (the opening screen's layout switch is meant for desktop-sized windows).
