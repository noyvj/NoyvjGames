# Notes for loop: the long history

This is the long history moved out of CLAUDE.md on 2026-10-22 (every section below is verbatim, in its original order). Read one section at a time: grep its `## ` headings and read only the one you are told to, never the whole file.

## Iteration Notes — Pass 1 (implemented)

Design-review pass (pre-playtest, from `climate-games-iteration-pass.md`). Anticipated issue: the supply-chain-as-graph structure risked feeling like a spreadsheet rather than a game if the flow wasn't visually intuitive, and "closing the loop" risked not reading clearly without a visual legend.

**Built in response (see `BCM114-DEV-LOG.md` 2026-08-11):** animated chain-flow particles (color-coded circular vs. linear paths), goods-flavor naming per category, and an end-of-session comparison against an illustrative real-world supply-chain circularity rate.

**Open testing question:** do players understand what "closing the loop" visually means without a legend or explanation? Is the environmental cost meter's link to extraction volume clear?

## Iteration Notes — Pass 2 (implemented)

Second design-review pass, from `climate-games-iteration-pass-2.md`, building on Pass 1. **Selected additions: B (trade network) + C (single-item vignette).**

- **Trade network:** allow the player's system to share or trade circularity capacity with a neighboring system (e.g. sending recovered materials outward, receiving reuse capacity inward), adding a light systemic/social layer to what's otherwise a self-contained chain. Keep this simple — a basic import/export of circularity capacity, not a full second economy to manage.
- **Single-item vignette:** alongside the abstract flow-chain view, add a short, concrete side-view following one representative product (a phone, a shirt) as it moves through either a closed loop or a straight line, making the abstraction tangible for a player who might not naturally read a flow diagram.
- **Visual polish for this pass:** the single-item vignette is itself a visual addition — treat it as a small, optional inset or a between-round cutaway, not a separate full mode, so it stays lightweight to build. The trade-network link should be visually distinct from the internal loop (a different color/line style for capacity crossing in from outside).

## Iteration Notes — Pass 3 (Fun/Teaching Balance)

Fun/teaching-balance review pass, from `climate-games-fun-teaching-balance.md`. **Risk:** the supply-chain-as-graph structure risks a different flavor of boredom than idle waiting — dry abstraction, where "closing the loop" is legible as a number improving but not *felt* as a meaningful change.

**Fix (per the design doc, framed as already satisfied by Pass 2):** the single-item vignette added in Pass 2 is the direct answer — the abstract flow-chain graph is where the strategy lives, and the vignette is where the player *feels* what that strategy means. Checked this concretely rather than taking it on faith:

- `vignette_message()` is driven by `chain.circular_fraction_this_cycle()` — the same live figure the abstract chain view uses — not a separate or static value, so the vignette text can't drift out of sync with what the player actually did.
- `render()` calls `vignette_message(fraction)` and writes it to `vignette-display` on every render pass, and every state-changing handler (`_make_circularity_handler`, `on_invest_trade_link`, `on_advance_cycle`) calls `render()` synchronously right after mutating `chain` state — no delay, no batching, no wait for cycle-advance. Clicking a circularity or trade-link button updates the vignette in the same tick as the click.
- Imported trade-link supply counts toward the fraction too (`circular_supply()` = internal + imported), so the vignette reacts to both investment paths the player has, not just the internal one.

**Conclusion: satisfied, no code change made.** Added `tests/test_iteration_pass_3.py` (5 tests) as a permanent regression check locking in that the vignette updates immediately on investment (no `advance_cycle()` needed) and always matches the chain's current fraction — so this stays true if the render/handler wiring is ever touched later.

## Info Page — real-world sources (implemented)

*Implementation is now shared across all 8 climate-quartet games — see `shared/info_page.py` and `shared/info-page.css`. Only the content below (framing/tie-in/sources) is game-specific; the rendering/toggle code moved out of this game's `game.py`.*

An optional, player-triggered "The Real Story" panel — never forced mid-session, since the mechanic teaches first and this is a supplement for players who want to go deeper. Toggled via a button near the top of the page; shows a short framing paragraph (written fresh, not copied from any source), a one-line note tying the mechanic to real data, and a sources list with clickable links.

**Framing:** Most of the modern economy still runs in a straight line — extract, make, use, discard — even though a genuinely circular alternative (eliminate waste, circulate materials, regenerate nature) is well-documented and already improving outcomes where it's tried. Loop's chain-visualization mechanic is a direct simplification of that real framework.

**Mechanic tie-in:** Loop's three circularity investments (repair, reuse, recycling) map onto the three real circular-economy design principles this whole field is built around.

**Sources:**
1. [Ellen MacArthur Foundation — The Circular Economy: Definition & Model Explained](https://www.ellenmacarthurfoundation.org/topics/circular-economy-introduction/overview) — the standard-setting definition Loop's core mechanic directly translates.
2. [Ellen MacArthur Foundation — Circular Economy Principles](https://www.ellenmacarthurfoundation.org/circular-economy-principles) — the three design principles that structure Loop's three circularity investments.
3. [Mongabay — The circular economy: Sustainable solutions to solve planetary overshoot?](https://news.mongabay.com/2023/07/the-circular-economy-sustainable-solutions-to-solve-planetary-overshoot/) — accessible journalism with a concrete example for the framing paragraph.
4. [PMC/NCBI — Waste metrics in the framework of circular economy](https://pmc.ncbi.nlm.nih.gov/articles/PMC10693739/) — a more academic treatment connecting overconsumption to circular economy metrics.

All four links verified live before merging.

## Audit fix — save-load robustness for circularity investment

Second-pass code-quality audit found `load_state()` doing a wholesale
`dict(data["circularity_investment"])` replace instead of merging
key-by-key against the current `CIRCULARITY_INVESTMENTS` schema — the
same shape of bug found and fixed in a few other games' save systems this
session. `render()` unconditionally reads
`chain.circularity_investment[measure]` for every measure currently in
`CIRCULARITY_INVESTMENTS`, so loading a snapshot missing one of those keys
(an older/hand-edited save, or one from a build with a different
measure set) would leave that key absent entirely and crash the very
next render with a `KeyError`. A stale key no longer in
`CIRCULARITY_INVESTMENTS` would also linger in the live dict forever.

**Fix:** `load_state()` now rebuilds `circularity_investment` as
`{measure: saved.get(measure, 0) for measure in CIRCULARITY_INVESTMENTS}`
— missing keys default to 0, unknown/retired keys are dropped. Covered by
two new tests in `tests/test_save_system.py`. No other issue (memory
leak, dead code, stale comment) turned up on this pass — `setup()` is the
only place `create_proxy()` is called, once at load, so there's no
per-render proxy leak here.

## Visual pass — space theme (site-wide design system rollout)

Adopted the shared space-themed visual language already shipped to the hub
and SOL: `shared/space-bg.css`'s starfield+nebula background
(`<div class="space-bg">` markup right after `<body>`), a glass-panel
treatment (translucent gradient + `backdrop-filter: blur()` + soft violet
border + drop shadow) on `#game` and every `.section`/`.context-blurb`/
`.vignette`, gradient buttons with a glossy top highlight and a
`brightness(1.1)` hover state, glowing gradient meter fills, and a
gradient-glow `<h1>` title matching the hub/SOL treatment. Purely a
CSS/HTML property-value change — no selector was renamed and no `game.py`
DOM code touched.

**Deliberately left alone:** the extraction meter's red/orange (`#e0674c`),
the circularity meter and closed-loop chain's green (`#4c9c6e`), the
default straight-line flow-particle's brown (`#9c7a3c`), the trade-network
import-flow's blue (`#4c8ed8`), and the single-item vignette's purple
accent (`#6f6ab0`) are exactly the hues a player relies on to read the
chain-flow visualization, the trade-network link, and the vignette at a
glance — every one of those hex values is untouched; only gradients built
from the same color (plus a matching `box-shadow` glow) were added around
them. The animated chain-flow/return-flow/import-flow particles
(`@keyframes flow-particle-move`, `return-flow-move`, `import-flow-move`)
are pre-existing from Iteration Pass 1/2 (see notes above) and were left
running exactly as before — checked `tests/` for any "no motion" assertion
(none exists for this game; that constraint is specific to champ-de-mots)
and confirmed no CLAUDE.md design decision here forbids animation, so this
game's own restyle additions used only static gradients/shadows, same as
before. Full pytest suite (108 tests) stayed green throughout; verified
live via a local server on a fresh port — starfield/glass panels render,
investing in Recycling Loops and Advance Cycle still update funds,
investment counts, the chain-flow message/vignette, and cycle/damage/score
figures correctly, and the only console errors present are the
pre-existing site-wide ServiceWorker registration quirk also reproducible
on the unmodified hub page.

## Post-milestone backlog pass + achievements (H1-H20, H16 parked)

Worked through `planning/TODO.md`'s "Per-game: Loop" checklist (H1-H20; H16
stayed parked in `LATER.md`) plus the hub-wide achievements framework
rollout (`ACHIEVEMENTS-SYSTEM-DESIGN.md`), all in one pass.

**H1 bug fix:** `exportable_surplus()` used to read
`max(0.0, internal_circular_supply() - PRODUCTION_TARGET)` — only excess
*internal* circularity supply was ever sold outward for export revenue.
Excess *imported* supply (from either trade partner) simply evaporated —
no revenue, no carry-over — even though the player paid real funds for
that import capacity. Fixed to look at total `circular_supply()`
(internal + imported) beyond the production target instead, so any
supply the chain doesn't need this cycle is sold outward regardless of
source. Covered by `tests/test_iteration_pass_2.py`.

**Other H-items, briefly:** a goods-category picker (electronics/
clothing/furniture) at game start, locked in until reset (H2/H20); a
second, differently-priced trade partner, the Regional Distributor
(H8); an in-game "Start New Chain" reset control that wipes the current
chain but keeps the two lifetime counters (`chains_completed_count`,
`goods_categories_tried`) that exist specifically to measure across
resets (H7); a closed-loop streak tracker, sticky best-ever value (H19);
a "time to close the loop" cycle projection reusing the existing trend
calculation (H6); loop-ring node highlighting tied to real investment
(H5); cost-per-unit-of-supply + running-contribution readouts per
measure (H4/H15); a live score breakdown (H17); a few alternate
real-world sector comparisons (H9); a documented hard-ceiling note on
the cost multiplier (H10); a lighter first-cycle message (H11);
alternate vignette phrasings per fraction bucket (H14); a first-time-
closed-loop celebratory banner (H3); and reactive visual pulses on the
funds display (export revenue) and trade-network display (H12/H18).

**Achievements:** 21 achievements (`achievements.json`) covering every
circularity/trade/streak/score/reset/goods-category system above, an
in-game panel + toggle button, an unlock toast, and a link to the
hub-wide achievements dashboard — same pattern as SOL's reference
integration. `achievements_earned` rides `get_state()`/`load_state()`
per the design doc; every achievement's earned status is a pure
function of live state, recomputed on every check, never a hand-set
flag.

**index.html/style.css:** every new element `game.py`'s `render()`/
`setup()` reference (the achievements toggle/panel/toast, the
loop-closed banner, the goods-category picker, the reset button, the
Regional Distributor row, the per-measure stats lines, the loop-ring
node ids, and the score-breakdown/loop-projection/sector-comparison/
streak status lines) was added to the markup and styled to match the
existing space-themed console look — confirmed live in-browser (no
console errors, achievements panel/toast/banner/pulses all fire
correctly) rather than assumed from the pytest fake-DOM harness passing
alone, since the fake harness defines its own element registry and
can't catch an index.html/game.py id mismatch on its own.

**Test-harness fixture:** `tests/conftest.py`'s `game_env` fixture now
creates and passes a `FakeTimers` instance (`tests/fakes.py`) so tests
can assert on pre/post-`setTimeout`-flush state for the achievement
toast, loop-closed banner, and funds/trade-network pulse auto-clear
timers — same shape as Grid's `tests/fakes.py`. `setup()` also now
explicitly sets the achievement-toast/loop-closed-banner `hidden = True`
(the fake-DOM harness's `FakeElement` starts `hidden=False`, unlike a
real `hidden` HTML attribute), matching the pattern already used for
Grid's own toast/banner reset. New `tests/test_achievements.py` (41
tests) covers the achievement catalog/checkers, every individual
achievement earned through real game systems, progress readouts, the
panel/toggle/toast, and the H3/H12/H18 reactive-effect timers. Full
suite: 151 tests, all green.

## Colorblind-safety audit (audited, no change needed)

Audited as part of the site-wide colorblind-safety audit (`planning/TODO.md`, Okabe-Ito-palette method per Continuum's Phase 5, redundant-cue method per Canopy's B9, audit-only method per Tide/Aftermath/Herd/Thaw's own precedent). Checked every place `game.py`/`style.css` convey game-state meaning by color, especially red/orange-vs-green/brown and blue-vs-purple pairs (the two confusion risks the task calls out).

- **`.meter-fill--extraction` (red/orange) vs. `.meter-fill--circular` (green)** — not a violation. These are two permanently separate, permanently labeled meters (an "Extraction" bar and a "Circularity" bar, per the CLAUDE.md's own visual-pass note), not one element switching between the two colors — a viewer reads which meter is which from its own label, never needing to tell the two hues apart from each other.
- **`.return-flow-particle`/`.return-flow-label` (green, internal reuse loop) vs. `.import-flow-particle`/`.import-flow-label` (blue, trade-network import)** — not a violation, and not the relevant confusion pair anyway (blue/purple is the risk pair, not blue/green). Each already carries its own icon (↩ vs ⇢) and full descriptive text ("recovered electronics flowing back into Manufacturing" vs. "reuse capacity crossing in from the trade network"), per `index.html`.
- **`.flow-particle`'s default brown/tan (`#9c7a3c`, linear chain) vs. `.chain-flow--closed .flow-particle`'s green (`#4c9c6e`, closed loop) — the one real candidate, checked closely, concluded already redundantly coded.** Brown-vs-green is exactly the kind of reds/browns-vs-greens pair the task flags as a risk. But this single particle's color isn't the only channel: `chain_flow_message()` renders an always-visible, fully explicit sentence every render pass ("Straight line: 100% of production needs new extraction." / "Loop closed: 100% of production comes from repair, reuse & recycling..." / the live percentage otherwise), and `.chain-arrow`'s opacity independently jumps from 0.5 (dim, linear) to 1.0 (fully lit, closed) — a non-color cue on the same element. A player who can't perceive the particle's hue at all still gets the exact same information from the text and the arrow brightness.

No CSS or `game.py` change made. Full pytest suite (unchanged) stays green since nothing was touched.

## Settings panel (site-wide goal, planning/TODO.md, origin A9)

A consolidated settings panel — text-scale (A-/A/A+ buttons, same clamp/step
shape as Continuum's Phase 5 `accessibility.js`, following Aftermath/Herd/
Thaw's own `settings.js` builds) and a reduced-motion checkbox — toggled
from a new "⚙️ Settings" button in the top toolbar alongside Tutorial/How to
Play/Achievements, rendered into a `.section`-styled panel matching the
existing `#howto-panel`/`#achievements-panel` hidden-until-opened idiom.

Built as `settings.js`, deliberately independent of Pyodide entirely — it
has no Python dependency and works even if `game.py` never boots, and it's
wired up in `<head>` before `game.py`'s own `<script>` runs. `style.css`
gained a `:root { --text-scale: 1 }` custom property read by `html
{ font-size: calc(16px * var(--text-scale, 1)) }` (every font-size in this
file is already in rem, confirmed by grep) and a blanket
`html[data-reduced-motion="true"] *` override collapsing every
animation/transition to effectively instant, additive to the existing
`prefers-reduced-motion` media-query-gated rules already in this file
(including the chain-flow/return-flow/import-flow particle keyframes this
game's own visual-pass note deliberately kept running). Deliberately does
not touch any of this game's meaningful game-state colors (extraction/
circularity meters, flow-particle hues) — only animation/transition timing
collapses.

**Deliberately no sound toggle** — this hub has no audio system built
anywhere yet (`planning/LATER.md`'s standing "what can you actually do with
audio" question), so a sound control here would control nothing real.

Both settings are a browser-level UI preference, not game state — persisted
to `localStorage` (`loop-text-scale`, `loop-reduced-motion`), never
touching `get_state()`/`load_state()`.

Verified live via a local server on a fresh port (sidesteps an unrelated
browser heuristic-caching quirk in the dev-server setup, unrelated to this
game's own code): text-scale increases the whole page's font size correctly
(confirmed via computed `font-size` on `<html>`), the reduced-motion
checkbox sets `data-reduced-motion` correctly, and both settings persist
correctly across a full page reload. Zero new console errors — the
pre-existing ServiceWorker-registration quirk and a report-only
AdSense-iframe CSP notice are both already present on the unmodified page.
Full pytest suite (151 tests, unchanged — `settings.js` is plain frontend JS
with no Python surface) stayed green throughout.


## Reset-to-default settings button (Z-extra/A26, site-wide goal)

A "Reset to Default" button (`#settings-reset-button`) sits at the bottom of the settings panel, below the existing text-size and reduce-motion controls -- SOL's own A26 answer flagged this as a site-wide pattern rather than a SOL-only feature, folded into `planning/TODO.md`'s Z-extra checklist. Implemented entirely in `settings.js` (no Python touched, matching this file's own "deliberately independent of Pyodide" rule for the rest of the settings panel): one click calls `applyScale(DEFAULT_SCALE)` and `applyMotion(false)`, updates `--text-scale`/`data-text-scale`/`data-reduced-motion` on the live DOM immediately, resets the reduce-motion checkbox's own `checked` state to match, and writes both defaults back to `localStorage` so the reset survives a reload rather than only looking reset until the next render. No confirmation dialog -- this is a low-stakes, instantly-reversible display preference, not a destructive action, so `shared/confirm-dialog.js` is deliberately not wired up here.

## Onboarding-tooltip coverage check (site-wide goal, planning/TODO.md, origin A14)

Checked whether a returning player who skipped/forgot the tutorial has anything in the PERMANENT UI (not the one-time walkthrough, not the always-reachable How to Play panel) explaining this game's non-obvious controls on demand. Loop already leans heavily on the `<details class="info-toggle"><summary>i</summary>...</details>` pattern — permanent, always-visible disclosure widgets sitting right next to the Environmental damage meter, the Loop closure meter, the score breakdown, the Circularity investments row, and the Trade network row — so most of the game already self-explains.

**Real gap found and fixed:** the Trade network section's own "i" toggle explains what Trade Link does, but never mentions Regional Partner exists at all, and the two buttons ("Trade Link (25)" / "Regional Partner (40)") carry no readout of what a unit of each actually buys — unlike the Circularity Investments row just above, where each of Repair/Reuse/Recycle already prints its own "X funds/unit · supplying Y/cycle" stats line. A player who forgot H8 (the second, differently-priced trade partner) had nothing in the permanent UI to explain why there are two buttons or what distinguishes them beyond price. Fixed with a `title` attribute on each button (`render()` in `game.py`), set from the same `TRADE_LINK_COST`/`IMPORT_SUPPLY_PER_UNIT`/`REGIONAL_TRADE_COST`/`REGIONAL_IMPORT_SUPPLY_PER_UNIT` constants the game logic already uses, so the numbers can't drift out of sync: Trade Link "25 funds for 4 imported units/cycle (6.25 funds/unit)", Regional Partner "40 funds for 6 imported units/cycle (6.67 funds/unit) — a separate trade partner from Trade Link, so both can be invested in at once." Verified live: full 151-test pytest suite green, and in a real browser both tooltips read correctly via `title` (confirmed the exact strings on the live DOM elements) with zero console errors.

**No other change made** — everything else checked (goods-category picker, Repair/Reuse/Recycle buttons with their own inline stats, the loop-ring visualization, Advance Cycle) already either self-explains via visible text/labels or is covered by the section-level "i" toggles.

## "What's New" changelog panel (K16, planning/TODO.md, site-wide goal)

A small in-game highlights panel — a curated `changelog.json` (flat list of
`{"date", "entry"}` objects, fetched into the Pyodide boot sequence exactly
like `achievements.json` already is) rendered into a hidden-until-opened
"📋 What's New" panel — same toggle+panel idiom as the achievements panel,
with a plain date+text-card layout (no earned/unearned styling, since a
changelog entry has no checkable condition). `CHANGELOG` is sorted
newest-first at load time and degrades to an empty list on a
malformed/missing file, matching `ACHIEVEMENTS`'s own defensive pattern.

Populated with 9 real highlight entries pulled from this file's own
milestone table and iteration notes above, dates cross-checked against
`git log --follow -- games/loop/CLAUDE.md`. Covered by
`tests/test_changelog.py` (catalog sanity, newest-first ordering, toggle
open/close, panel content, no state mutation as a side effect — same
suite shape as Herd/Aftermath/Thaw's own `test_changelog.py`). Full
pytest suite (151 → 160 tests) stayed green throughout; verified live via
a local server on a fresh port — the panel opens, shows all 9 real
entries in the correct order, and there are zero new console errors (the
pre-existing ServiceWorker-registration quirk on this dev setup is
unrelated and was present before this change).

## UI decluttering pass (2026-09-20, planning/TODO.md closing task)

Audited as the last open item in `planning/TODO.md`'s "Big standalone features" section (the user's own crowding note: "everything looks very crowded... making sections either collapsible or other 'screens' within a game could help"). Read `index.html`/`style.css` section by section rather than assuming either "obviously fine" or "obviously broken" going in, and cross-checked the verdict against Thaw's own audit from the same pass (see `games/thaw/CLAUDE.md`) to calibrate what "genuinely crowded" means in practice, since both games share the same climate-quartet-2 status-block layout pattern.

**Real crowding found and fixed:** `#status`'s tail end. After the Environmental damage and Loop closure meter groups, `score-display`/`score-breakdown-display` ran directly into five more lines — `streak-display`, `trend-display`, `loop-projection-display`, `real-world-comparison-display`, `sector-comparison-display` — with zero header or visual break between any of them, reading as one undifferentiated run of `.comparison-message` text. Unlike the meters/investment rows above (checked every cycle before deciding an allocation), none of these five are per-click actionable — they're supplementary readouts a player checks with interest, not something they act on each turn.

**Fixed:** wrapped those five lines in a new `.stats-detail-toggle` `<details>` block (`<summary>📊 Streak, trend &amp; real-world comparison</summary>`), collapsed by default, styled in `style.css` to match Tide's own `.ticker-history-toggle` block-level disclosure precedent — deliberately distinct from the inline "i" `.info-toggle` bubble already used elsewhere in this game, since this collapses a whole group of lines rather than one explanatory paragraph. Same zero-JS native `<details>` mechanism; no `game.py`/Python change; no element id renamed, so `render()` still writes into `streak-display` etc. exactly as before regardless of the panel's open/closed state. `score-display`/`score-breakdown-display` stayed outside the collapse since score is the headline end-of-session stat, not supplementary.

**Everything else audited and left alone:** the goods-category picker, chain-flow/vignette block, `#circularity`, and `#trade-network` sections are each either compact (3-4 rows) or already use the `.info-toggle` disclosure pattern for their own supplementary explanation text — none showed the same flat run-on stacking `#status`'s tail had.

Verified: full pytest suite (160 tests, unchanged — a pure HTML/CSS markup wrapper, `game.py` untouched) stayed green. Live-browser verification wasn't reachable this session (the shared dev-server port was in use by another concurrent session's work, and editing `.claude/launch.json` to add a second port was out of scope for a `games/loop/`-only change); confirmed instead by manual review that no test or `game.py` code path reads DOM structure or parent tags — this hub's fake-DOM test harness keys purely on element ids (confirmed via `tests/conftest.py`), so wrapping existing ids in a `<details>` container is safe by construction.

## Hidden-panel display bug fix (2026-09-21)

Found during a site-wide sweep after Aftermath's own Z12/panel-hiding
fixes surfaced the same pattern elsewhere: the achievements/changelog panels (`.achievements-panel`/`.changelog-panel`) set `display:
grid` as a plain class rule with no `[hidden]` override. Author-origin
CSS always beats the browser's own `[hidden] { display: none }` UA rule
regardless of specificity, so once that class applied, the panel stayed
visible as an empty box before its first open, and stayed visible with
its last-rendered content forever after being toggled closed. Fixed by
adding a `.<class>[hidden] { display: none; }` override right after each
affected rule, the same pattern SOL/Trade Empire/Continuum's own
achievements CSS already used correctly. CSS-only; no Python change
needed. Full test suite green, unaffected (pure CSS change).

## H13/H20 completion-audit fixes (2026-09-21)

**H13 — no more overlapping toast/banner.** The audit found closing the
loop for the first time earns the "loop_closed" achievement in the exact
same action that fires the H3 celebratory banner — two one-shot
notifications from one event, both visible at once. The user's answer:
keep the achievement-toast substitution (don't build a separate
milestone-toast system), just "don't want both popping up at the same
time." `_check_new_achievements_for_toast()` gained an optional
`delay_ms` parameter; `_run_action()` now passes
`LOOP_CLOSED_BANNER_DURATION_MS` on exactly the loop-closing transition,
so the achievement toast waits until the banner's own visible window has
passed instead of stacking with it. Every other achievement-earning
action still shows its toast immediately (delay 0), unchanged.

**H20 — genuinely distinct goods-flavor content.** The three goods
categories (electronics/clothing/furniture) previously differed only in
the swapped noun/icon/label — every vignette sentence's actual repair/
reuse/recycle mechanism was identical prose. The user's answer:
"distinct." `CATEGORY_LOOP_DETAIL` gives each category its own concrete,
category-appropriate loop mechanics across all four fraction buckets
(closed/majority/minority/none) — a battery swap and circuit-board
metal reclamation for electronics, a mended seam and shredded fabric for
clothing, a fixed joint and remilled timber for furniture — instead of
one generic "repaired... recycled" phrase with a different noun plugged
in. `vignette_message()` looks up `CATEGORY_LOOP_DETAIL[chain.goods_
category][bucket]` and falls back to the original generic wording for
any category not covered there (defensive, in case a future category is
added to `GOODS_CATEGORIES` without flavor content yet). H14's per-cycle
variant-cycling behavior (at least 2 phrasings per bucket) is preserved
for every category, not just the original default.

Tests: 191 -> 201 (`tests/test_achievements.py`'s two new H13 tests:
the toast is held back exactly as long as the banner shows, then appears
correctly, with a regression check that ordinary achievements still show
immediately; new `tests/test_distinct_flavor_content.py`: every category
produces genuinely different text at every fraction bucket, each
category's "closed" wording actually mentions its own mechanic,
every category/bucket combination keeps at least 2 variants, an unknown
category falls back safely, and variant-cycling still works within a
category). Four pre-existing tests that pinned the old generic wording
literally (`"recycled"`, `"Nothing about it comes back"`) were updated
to match the new, equally-valid, more specific default-category text —
the underlying behavior they guard (a closed loop reads as fully
circular, a straight line reads as fully linear) is unchanged. 201/201
green, flake8 clean. Verified live: switching to Furniture and closing
the loop showed the correct furniture-specific "wood... reclaimed"
vignette text, zero console errors.

## Round-2 backlog wave (2026-09-20, planning/TODO.md "Per-game: Loop")

Built (all UI additions sit inside collapsibles or existing rows; state
additions default safely for old saves): H1 third partner "Overseas
Consortium" (90 funds / 15 units, 6.0 funds/unit); H2 streak progress
text bar toward the next 5-cycle mark; H4 cosmetic-only relabel panel
(does not touch `goods_categories_tried`); H6 particle burst on crossing
each 25% circular step; H8 extraction-cost trend arrow (rising/steady --
damage never decays so "cheaper" cannot occur); H10 projection tooltip;
H12 score-source pie (conic-gradient plus percent legend); H14
`goods_collector` achievement (now 23 achievements); H15 loop efficiency
audit (`audit_lines()`); H16 first-closed cycle number in the banner
(`first_loop_closed_cycle`, saved); H18 top-investment ring node glow;
H20 random per-session vignette-variant offset (browser only, 0 in
tests); H22 ceiling-multiplier tooltip; H24 cycles-since-extraction line
(shown at >=75% circular); H25a/H29a a text supply map (`network_map_text()`
inside the Trade network section); H26 pulse intensity tiers; H27
deterministic weekly featured category (no backend); H28 one-time Regional
Partner hint (`regional_hint_seen`, saved); H30 reset confirmation naming
surviving counters. Tests: 160 -> 186 (`tests/test_backlog_round2.py`).
Verified live in an iframe (the shared browser pane was contended).

Left for a later pass: H3, H7, H9, H13, H17, H21, H23 (new mechanics),
H25b/H29b (rich desktop SVG maps), H19 (largely covered by the existing
sector comparison), H5 (needs Z1 -- stats endpoint not deployed), H11
(needs backend).

## H5: live cross-player circular-economy-index comparison (Z1 now deployed)

Z1, the hub-wide cross-game aggregate-stats backend (`app/stats.py` +
`app/main.py`), is now built and deployed, so came back to unpark H5 from
the list above -- a "circular economy index" community comparison,
aggregate stats on average circular-fraction reached across all players.
Followed Grid's own C15 (`games/grid/game.py`/`index.html`) as the
established reference architecture for this exact feature (also checked
Canopy's B19 `community-forest-button`, a button-triggered/multi-field
variant of the same idea) rather than inventing a new shape: a Python-side
optional-hook call, guarded by `getattr(window, "loopCompare", None)` so
it's a safe no-op under the pytest fake-DOM harness (which never fakes
`window`, only `document`/`setTimeout`), paired with a JS-side `fetch()`
in `index.html` that does the real network call and writes the result
into the DOM -- `game.py` never touches `#community-comparison-display`
directly, same division of labor as Grid's `#summary-compare`.

**Metric chosen:** `chain.lifetime_circular_fraction()` -- the same 0..1
lifetime circular share already surfacing everywhere else in this game
(the "Lifetime circular share" meter readout, the two static ballpark
`real_world_comparison_message()`/`sector_comparison_message()` lines,
the score bonus) -- rather than a raw count like `total_extracted`, since
it's the one number this game's whole design already treats as *the*
circular-economy index a player is optimizing for. It wasn't yet a plain
top-level `get_state()` field in a form `app/stats.py`'s `STATS_FIELDS`
whitelist could read directly (only the two raw counts it's derived
from, `total_extracted`/`total_produced`, were), so `get_state()` now
also exposes `lifetime_circular_fraction` as a derived, read-only key --
recomputed fresh every call, never restored by `load_state()` (an extra
key `load_state()` simply doesn't read), so it can't drift out of sync
with the two counts it comes from. Added it to `STATS_FIELDS["loop"]` in
`app/stats.py` (a small, careful addition -- `loop` was already
registered there for its other five raw counters; this just adds the one
new key). No dedicated per-field backend test added since
`app/tests/test_aggregate_stats.py`'s existing pattern doesn't cover
individual games/fields either (it exercises the whitelist mechanism
generically against `grid`/`herd`/`thaw`/`tide`) -- full backend suite
(76 tests) confirmed green with the addition regardless.

**Wiring:** `_request_community_comparison()` (new, next to
`sector_comparison_message()`) calls `window.loopCompare(chain.lifetime_
circular_fraction())` from the tail of `render()`, right after the two
static comparison lines it sits beside in the UI. `index.html` defines
`window.loopCompare` as an IIFE (same shape as Grid's `window.gridCompare`
-- cache-by-rounded-value with a 60s TTL and an in-flight guard, so
Loop's own frequent `render()` calls -- every click, not gated behind an
open/closed summary-panel flag the way Grid's is, since this game has no
such panel -- don't spam the endpoint): it fetches `GET
/stats/games/loop/percentile?field=lifetime_circular_fraction&value=<x>`
and, on a real non-suppressed percentile, writes "Compared with N other
saved chains: your lifetime circular share beats X% of them." into
`#community-comparison-display`; any error, non-2xx response, or
`suppressed: true` leaves that element's static HTML fallback ("Compare
with other players isn't available yet.") untouched -- `game.py` never
writes into that id at all, so the fallback is exactly what a player sees
until/unless the fetch actually succeeds. Placed inside the existing
"📊 Streak, trend & real-world comparison" `<details>` block (the UI
decluttering pass's collapsible), right after `sector-comparison-display`,
since it's the same kind of supplementary, non-per-click-actionable
readout the other lines in that block already are.

**Tests:** new `tests/test_community_comparison.py` (5 tests) --
mirrors `games/grid/tests/test_round2_items.py`'s own C15 coverage shape:
`render()` calls the hook with the live, freshly-recomputed
`lifetime_circular_fraction()` value (checked across two different
lifetime states in the same test, not just once); a safe no-op when
`window` isn't faked at all (the normal pytest case) and when `window`
exists but has no `loopCompare` attribute; and a static check that
`index.html` actually ships the element, its fallback text, and the
hook/endpoint/field name wiring. Also had to update
`tests/test_save_system.py::test_get_state_includes_every_expected_key`'s
exact-key-set assertion to include the new `lifetime_circular_fraction`
key (a deliberate, expected change, not a regression). Full suite: 186 ->
191 tests, all green. `flake8 games/loop app --extend-ignore=E501` clean.

**Verified live** against the shared `hub-dev-server` and the *real*
production backend (`https://noyvjgames.fastapicloud.dev`, same
`API_BASE` Grid's own `index.html` already points at) in a dedicated
Claude Browser tab (the shared/default tab in this pane was being
actively driven by another concurrent session mid-session and kept
navigating out from under this check -- opened a fresh tab instead of
fighting over the shared one): confirmed `window.loopCompare` is defined
and gets called with the live fraction value on every `render()`
(intercepted the real hook and triggered a Repair Networks investment
click, confirmed the call), and that `#community-comparison-display`
never shows raw JSON or an error string -- only ever its plain-English
fallback or (once real data exists) the plain-English percentile
sentence. Production's `/stats/games/loop/percentile` currently 404s for
`field=lifetime_circular_fraction` specifically (expected: this session
added the field to `app/stats.py` locally, and it hasn't been
deployed/pushed yet -- same "built, not yet deployed" situation Milestone
6's accounts backend documents), which does surface as a "Failed to load
resource: 404" browser console line -- an artifact of the browser's own
network-panel logging for any non-2xx `fetch()` response, not a JS
exception this code raises or leaves uncaught, and not something a player
ever sees on the page itself. Separately confirmed against production
that even an already-deployed, already-whitelisted field (Grid's
`emissions`) currently returns `suppressed: true` with a clean 200 (this
site simply doesn't have 3+ real saves yet for most fields) -- so once
this field is deployed, the realistic day-one state is the same graceful
"not enough players yet" text, zero console noise, that every other
game's own C15/B19-style comparison currently shows in production too.

- 2026-09-21: H10 -- the hard 2.5x extraction-cost ceiling is now visible in an info-toggle (`#damage-ceiling-note`) beside the damage meter, not only a hover title.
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

## 320px mobile-viewport audit (Z18, site-wide goal, planning/TODO.md)

Checked at a genuine 320px viewport (narrower than the original 375px
mobile pass) via the Claude Browser tool's `resize_window`.

**Real bug found and fixed:** the four-stage chain-flow visualization
(`.chain-stage` + three `.chain-arrow`s) fits comfortably at 375px+, but
at 320px the combined width of "Manufacture" (the longest stage label)
plus each stage's own padding/gap and the arrows' minimum width added up
to more than the viewport has room for. `.chain-stage` had no
`min-width: 0`, so flexbox's default content-based min-width kept the row
from shrinking below its content, pushing `#chain-flow-section` (and the
page) wider than 320px. Fixed with `min-width: 0` on `.chain-stage`,
`overflow-wrap`/`word-break` on `.chain-label` as a safety net, and a
`@media (max-width: 359px)` block trimming padding/font-size/arrow-width
just enough at this one breakpoint to fit without needing the wrap/break
fallback in practice.

No other overflow found at 320px. `flake8`/tests unaffected (pure CSS).

## Difficulty-aware achievements audit (Z27, site-wide goal)

Grepped `game.py` for a difficulty/hard-mode toggle and found two
candidates that turned out to be forward-looking scaffolding, not shipped
features: **H13** ("an opt-in harder variant... multiplies both internal
and imported circular supply down") and **H23** ("an opt-in 'zero-waste'
variant... tracking whether lifetime extraction ever exceeds this cap")
both exist ONLY as a constant (`CHALLENGE_MODE_SUPPLY_MULTIPLIER`,
`ZERO_WASTE_EXTRACTION_CAP`) and an explanatory comment referencing a
`ChainState.set_challenge_mode()` method that doesn't exist anywhere in
the file — no toggle checkbox, no state field, no code path a player can
actually reach. Cross-checked against `planning/TODO.md`: both H13 and
H23 are still unchecked (`- [ ]`) open backlog items, not completed
features — the "H13" references elsewhere in this file and in `game.py`
(the toast/banner-overlap audit fix, V-E-5) are about the achievement-
unlock toast timing for the EXISTING milestone achievements
(`quarter_loop`/`half_loop`/etc.), an unrelated use of the same H-number,
not this difficulty variant.

**Loop currently has no reachable difficulty/hard-mode toggle to audit —
not applicable.** Building H13/H23 for real is out of scope for this
audit pass (Z27 is about auditing existing toggles, not building new
ones); they remain open items in `planning/TODO.md` for whenever they're
actually built, at which point this same Z27 question is worth re-asking.
No code touched.

## Achievement-progress bar in toolbar (Z-extra/A10, site-wide goal)

Already satisfied — see the existing toggle-button label. `#achievements-
toggle-button`'s `innerText` already reads `"🏆 Achievements (N/M)"` via
`update_achievements_display()`, which runs on every render pass (not
only on toggle), so the live count is visible in the toolbar before the
panel is ever opened. No code change needed here.

## "What's new since you played" banner (Z24, site-wide goal)

A new shared `shared/whats-new-banner.js` -- deliberately distinct from
this game's own in-game "📋 What's New" changelog PANEL above (K16,
opt-in, player-triggered, always shows the full history from scratch).
The banner instead appears automatically on page load, but ONLY for a
RETURNING player who has missed real entries since their last visit: it
diffs this game's `changelog.json` against
`localStorage["whats-new-seen:loop"]` (the date string of the newest
entry already shown) and lists just the new ones, not the whole log. A
first-ever visit silently marks the current changelog as seen rather
than dumping the full history on a brand-new player. Reuses the same
`window.CHANGELOG_JSON` global this game's own changelog panel already
fetches -- no second network request. One `<script
src="../../shared/whats-new-banner.js" data-game-id="loop">` include,
added right after `shared/last-played.js`'s own include. See root
`CLAUDE.md`'s Working notes for the full write-up -- shared
infrastructure, documented once there rather than duplicated across all
12 games' own files.

## Keyboard-shortcut convention: ?/Esc (Z4, site-wide goal)

Wired via the new shared `shared/keyboard-shortcuts.js` -- one script
include plus one `KeyboardShortcuts.init({panels: [...]})` call at the
end of `index.html`, listing this game's real toggle-button + hidden-
panel pairs: How to Play, Achievements, What's New, Settings, and the
Info Page. `?` opens a small floating shortcuts-help overlay; `Esc`
closes it and clicks the toggle button of whichever listed panel is
currently open, reusing each panel's own open/close logic. The various
`<details>` disclosures (relabel-goods, the efficiency audit, the supply
map) aren't in the list -- they're native browser disclosures with their
own `<summary>` click affordance, not the toggle-button pattern the
shared helper targets.

## Circular design challenge and Zero-waste challenge (H13/H23, 2026-09-26)

Two opt-in modes, picked in the start-of-chain picker before the first cycle (`ChainState.can_choose_mode()`: nothing produced yet, then locked for that chain; "Start New Chain" resets them). They were previously only constants plus a comment; this builds the real toggles the Z27 audit note above said were missing.

- **Circular design challenge (H13):** `challenge_mode` multiplies both internal and imported circular supply by `CHALLENGE_MODE_SUPPLY_MULTIPLIER` (0.65) via `supply_multiplier()`, so closing the loop needs roughly 1.5x the investment. It only changes supply, so it slows every circularity achievement rather than making any impossible, and it can be avoided by simply not picking it.
- **Zero-waste challenge (H23):** `zero_waste` tracks lifetime extraction against `ZERO_WASTE_EXTRACTION_CAP` (150). It is soft by hub convention: going over is reported ("missed, play carries on") and never blocks anything.
- The two combine. A status line under the picker (kept visible after the picker hides) shows what is in force and the running extraction count.
- Save: `challenge_mode` and `zero_waste` are written only when on and read back strictly as booleans (anything else loads as off). 201 -> 215 tests (`tests/test_start_modes.py`); verified live, zero console errors.

## Waste stream focus (H9, 2026-09-26)

A free, switchable emphasis on ONE circularity measure: that measure's supply counts `WASTE_STREAM_SPECIALIZATION_BONUS` (25%) higher, the other two stay at base. The only trade-off is structural (one focus at a time), so there is no cost and no confirm. `ChainState.waste_focus` (None or a measure), `measure_multiplier()`, and `set_waste_focus()` (rejects unknown/non-string values); a Focus button on each measure toggles it (clicking the focused one clears it) and the stats line shows the boosted contribution and a '+25%' note. It stacks with the Circular design challenge multiplier. Save: `waste_focus` written only when set, validated on load. 215 -> 228 tests (`tests/test_waste_focus.py`); verified live (recycling 10/cycle became 12/cycle when focused, switching moved the boost).

## Circular economy scorecard (H19, 2026-09-26)

Extends the two single-line real-world comparisons with a scorecard inside the Stats details: one row per benchmark (the overall real-world average plus each of `SECTOR_COMPARISONS`), each with a verdict line (`▲ 93 points above` / `▼ … below` / `◆ level with`, so the state is text and shape, never colour alone) and two thin bars, yours then the benchmark's. `scorecard_rows(lifetime_fraction)` is the pure data (label, benchmark, signed gap in points, verdict, symbol, clamped bar widths) and `render_scorecard()` rebuilds the rows each render. Same 'ballpark figures, not a precise dataset' hedge as the lines above it; read-only (never touches state or saves). 228 -> 236 tests (`tests/test_scorecard.py`); verified live (all five rows, 'above' for a fully circular chain).

## Supply chain redesign (H3, 2026-09-26)

A late-game layer: once the loop has closed at least once (`first_loop_closed_cycle` is set), each circularity measure can be redesigned up to `REDESIGN_MAX_LEVEL` (3) times. Each level costs funds (`REDESIGN_BASE_COST` 120 times the next level number) and makes that measure's supply count `REDESIGN_SUPPLY_BONUS` (5%) higher permanently: deliberately small, per the item's 'small efficiency bonus'. It stacks ADDITIVELY with the H9 focus in `measure_multiplier()` (1 + focus + 0.05 times level) rather than compounding. `ChainState.redesign_level`, `redesign_unlocked()`, `redesign_cost()`, `redesign()`; a Redesign button per measure shows its cost, a locked hint before the first close, or 'max'. Spend counts toward lifetime investment. Save: `redesign_level` written only when any level is above zero, validated per measure (int 0..3). Start New Chain clears it. 236 -> 249 tests (`tests/test_redesign.py`).

## Consumer behavior: culture campaign (H17, 2026-09-26)

A demand-side lever, distinct from the three supply-side measures. Each level of the Repair & Reuse Culture campaign (`CULTURE_BASE_COST` 40 times the next level, up to `CULTURE_MAX_LEVEL` 5) trims `CULTURE_DEMAND_REDUCTION` (4%) off the material one cycle's production needs (`ChainState.material_need()`, equal to `PRODUCTION_TARGET` with no campaign), so it shrinks the gap supply has to fill instead of adding supply. `new_extraction_needed()` and `exportable_surplus()` now use `material_need()`; revenue still uses the full production target (people still buy things, they just need fewer new materials each). The circular-share metric is unchanged in form: less new extraction means a higher circular share. Save: `culture_level` only when above zero, validated (int 0..5). Start New Chain clears it. 249 -> 263 tests (`tests/test_culture.py`); verified live along with the H3 redesign buttons (two levels cut extraction from 50 to 46 units; the redesign button unlocked and bought a level after the loop closed).

## Material passport (H21, 2026-09-26)

A literal traced object: one unit of the chain's material ('Unit #1') and its journey. Each cycle `ChainState.passport_source()` decides where the unit comes from (newly mined, kept in use by repair, passed on by reuse, recovered by recycling, or brought in by trade), drawn from the real supply mix by a fixed golden-ratio sequence, so there is no randomness and a run is reproducible and consistent with the numbers (a straight-line chain is always 'newly mined', a fully closed chain never is). The history (`passport`, capped at `PASSPORT_MAX_ENTRIES` 40) is saved only when non-empty, entries validated on load (cycle int >= 1, known source), and cleared by Start New Chain. A collapsed 'Material passport' panel shows a tally (newly mined N, kept in the loop M, longest unbroken run) and the latest eight cycles newest first. 263 -> 276 tests (`tests/test_passport.py`).

## Product lifecycle story (H7, 2026-09-26)

Builds on the H21 material passport: the traced unit is a NAMED product per goods category (`PASSPORT_PRODUCT_NAME`: Nova the phone, Juniper the jacket, Oak the chair) and every journey step gets a sentence written for that category and source (`PASSPORT_STORY`, 5 sources by 3 categories, so a recycled chair is chipped into new board while a recycled phone is stripped for its metals). `passport_story_lines()` numbers the product's lives: each step that keeps it in the loop is its next life and a fresh mining resets the count, which gives the thread a shape. The passport panel now shows these sentences (latest eight, newest first) with the tally headed by the product's name; it is derived from the saved passport, so nothing new is saved. Unknown categories fall back to the default. 276 -> 283 tests (`tests/test_passport_story.py`); verified live.

## Rich visual trade network and supply chain map (H25b/H29b, 2026-09-26)

Opt-in, desktop-first SVG versions of the two simple displays (H25a: the route emoji + trade-network text line; H29a: the `<pre>` supply map). The simple versions stay the default and are never removed; each has a "🎨 Show visual ... view" toggle (`aria-pressed`) next to it, in the Trade network section and inside the Supply map details.

- **Data:** built in `game.py` as pure string builders (`trade_network_visual_html()`, `supply_map_visual_html()`) from the live `ChainState` only: `trade_partner_flows()` and `internal_measure_flows()` return per-source units that include the challenge-mode multiplier, the H9 focus and the H3 redesign bonuses, so they sum to exactly `imported_supply()` / `internal_circular_supply()`. Culture (H17) changes the "needs" figure via `material_need()`. Nothing is invented; "not recovered internally" on Discard is `max(0, need - internal)`.
- **Trade map (H25b):** hub-and-spoke: three partners in, internal loop and new extraction above/below, surplus export out. **Supply map (H29b):** a diamond of the four stages with goods flowing round it, three return lanes Discard -> Manufacture (repair/reuse/recycling, bowed apart so thick lines never overlap), trade imports and surplus export at the top. Line width = 3 + 25 x units / largest flow in that map; node radius grows with the square root of its share; zero flows render as thin grey dashed lines with no animation or arrowhead.
- **Interaction:** every node and flow is a focusable `role="img"` group with an `aria-label` equal to its `data-tip` (real numbers); `rich-maps.js` (plain JS, independent of Pyodide like `settings.js`) shows a tooltip on hover/keyboard focus (Esc hides) by event delegation, so it survives the SVG being rebuilt each render. A legend and a one-line real-number caption sit with each map.
- **Motion:** flow direction is a CSS dash animation, hidden by `prefers-reduced-motion` and by the in-game Settings checkbox (`html[data-reduced-motion="true"]`); arrowheads are always drawn so direction never depends on motion. Hue is never the only cue (labels, legend text, tooltips).
- **Desktop vs narrow:** at >= 900px the panel breaks out of the 480px game column (centred on the viewport, up to 860px wide) and hides the small route emoji / `<pre>`; below 900px the drawing is hidden by CSS, a visible note explains the simple version stays, and the simple version keeps showing. No JS resize handling is needed (pure media queries). `window.loopVisual.supported()` (SVG check) drives an "unsupported" note the same way.
- **Preference:** `loop-visual-trade` / `loop-visual-chain` in localStorage via the `window.loopVisual` bridge (every access try/catch-wrapped; `game.py` reads it with the lazy `from js import window` + getattr pattern used by `loopCompare`, so it is a no-op under pytest). Deliberately a browser preference, never in `get_state()`.
- **Light theme:** all colours are CSS variables on `.rich-map-panel`, re-pointed under `html[data-theme="light"]` in this game's own `style.css` (shared/ untouched).
- **Tests:** 283 -> 307 (`tests/test_rich_maps.py`; `tests/fakes.py` gained `FakeElement.setAttribute`/`.attributes`, `tests/conftest.py` the new element ids). Verified live at 1280px, 600px, light theme, reduced motion, tooltips (dispatched focus/mouse events, since the pane was not focused), persistence across reload, and a simulated no-SVG bridge; zero console errors.

## Story mode: The Workshop on Mill Lane (W1-loop, 2026-09-26)
Second user of the shared `shared/story-chapters.js` (site-wide W1, after Grid). `story.json` holds 22 short authored chapters (an opening "begin" plus exactly one per achievement in `achievements.json`, ordered from first repair to full-system mastery; a test pins that every achievement has a chapter). It follows the existing product-story/vignette tone: a small workshop, warm and concrete, no invented statistics (the real-world benchmark is mentioned only as "the benchmark the game uses"). `_story_reach_all()` calls `window.NoyvjStory.reach(id)` for the opening and every earned achievement from `_check_new_achievements_for_toast()` (before its early return, so it runs on every action) and `_seed_achievement_toast_baseline()` (so a loaded save brings its chapters back); idempotent, silent without the script, adds nothing to the save. `story-toggle.js`'s existing `data-story-selectors` gained `#story-chapters`, so the Story pill hides the panel along with the vignette. Progress is per-browser localStorage. Tests: `tests/test_story_chapters.py` (9; 307 -> 316). No number, unlock or save key changes.

## Regional recycling pool (H11, 2026-09-27)
`ChainState.donate_surplus` (saved only when on) redirects the cycle's `exportable_surplus()` from the export sale to a donation: `advance_cycle()` then books `last_donation` (transient) and `lifetime_pool_donated` (saved only when > 0, validated as a finite non-bool number below 1e12) and pays no export revenue for that cycle, which is the real trade-off. `on_advance_cycle()` calls `_report_pool_donation()`, which hands the units to `window.NoyvjPool.add('loop', 'recovered_units', n)` (the new `shared/community-pool.js`: batched, one request per 20 s, flush on page hide) and is silent without the script. The pool itself is an anonymous, capped, rate-limited per-UTC-day counter on the backend (`app/pools.py`, see BCM206 log); the page shows total, today and best day through the script's template. No gameplay depends on the network: the pool total is display only. Tests: `tests/test_pool_donation.py` (8; 316 -> 324). Live-checked with a mocked backend (POST of the batched amount, display line rendered).

## Desktop boot (PC version, 2026-10-07)

`games/loop/pc.html` is the Desktop boot: the same game over the same `game.py` and saves (same `game_id`), laid out for wide windows. **Never edit it by hand**: it is generated from `index.html` plus `pc-config.json` by `scripts/generate-pc-pages.py` (run it after changing either; `--check` and the shared tests fail if it is stale). Per-game files: `pc-config.json` (what moves where), `pc.css` (layout, everything scoped to the pc layout), `pc.js` (`window.LOOP_PC_TUTORIAL_STEPS`, which `index.html` uses when present, plus two `<details>` that start open). `index.html` gained only the `layout-pref.js` tag and the `LOOP_PC_TUTORIAL_STEPS ||` fallback. `game.py` is untouched; `MobileHud` still runs but is hidden by `pc.css` (phones and narrow windows use Classic).

- **Layout.** No page scroll. Top bar: back link, title, three icons (Achievements, How to Play, Settings), the Menu (Esc) and the Story pill. Chips under it mirror the original lines (cycle, funds, environmental damage with its cost multiplier, circular share this cycle, lifetime circular share, score), which keep updating by id. Stage: the supply chain with the one-item vignette as a banner across the top; below it the status block (funds, production, extraction, the damage and loop-closure meters, score and the streak/trend/benchmark fold-out) on the left and the Trade network (route, text map and the optional visual network and supply-chain maps, which now simply fill their column instead of breaking out of a 480px one) on the right; each column scrolls on its own. Right column (scrolls on its own, Advance Cycle pinned at the top): the goods-category and challenge-mode picker (until the first cycle), mode status, the circularity investments with loop ring, Focus/Redesign, material passport, culture campaign and Start New Chain, then the Trade Link, Regional Partner and Overseas Consortium buttons and the regional recycling pool.
- **Windows.** How to Play, Achievements, What's New, Settings and The Real Story, plus composites opened from the Menu: Relabel goods, About Loop (tagline and context blurb) and Feedback.
- **Overlays.** The achievement toast and the "Loop closed" banner are fixed overlays that Classic centres at the top; `pc.css` moves them onto the stage (below the chips, clear of the decisions column) so they never cover the top bar. They are `pointer-events: none` and already time out.
- **Hotkeys / notifications.** Loop has only `?` (shortcut help, which the shell's Escape handling already respects) and Esc, so those are the only hints. `notify` is null: Loop has no log list, its notifications are the existing toast and banner.
- **Layout notes.** `pc.css` clears the ad-bar body padding, moves the floating theme pill to the top-right corner, drops the chip text labels at 1180px wide or less, narrows the side column at 1280px or less, and at 780px tall or less folds the vignette beside the flow rows, hides the extraction-site picture and shrinks the loop ring. The "Supply map" and "Loop efficiency audit" fold-outs reuse the round "i" bubble style, which squeezed their labels into a 1.1rem circle (also true in Classic); `pc.css` widens them. In the light theme the chain tiles and vignette get light glass (Classic leaves dark glass under dark text).
- **Known limits.** The funds pulse (export revenue) shows on the status block's Funds line, not on the chip. At 1024x700 the stage's lower columns are short, so the meters sit below a scroll; the chips still carry the numbers. The `?` overlay is the shared one, not a shell window. The Relabel window says so until the first cycle has run (the panel is hidden before then). Scripted play only (a few cycles per size, dark and light), no full human playthrough.

## Round 3 batch (2026-10-07, planning/TODO.md "GH + H. Loop")

Built: **GH-12** Perfect Cycle combo (the closed-loop streak is the combo; the second perfect cycle in a row and each after it banks `COMBO_BONUS_PER_LEVEL` x (combo - 1) into `chain.perfect_bonus`, combo capped at 10; a miss resets the combo, never the bank; `score()` includes the bank and the breakdown/pie show it). **GH-24** Streak insurance (10 funds, once per chain, needs a streak; freezes the streak through ONE cycle that needs extraction, is not spent by a perfect cycle). **GH-25** near-miss note (`near_miss_info()`: within 8 units of closing or 5 of the next 25% mark, names the cheapest single purchase that covers it, or the cheapest multiple, plus any funds gap). **GH-14** secret goods category "Ship-Breaking Yard": kept OUT of `GOODS_CATEGORIES` (picker, relabel, weekly feature and goods_collector keep their old meaning), listed in `ALL_GOODS`; unlocked by a fully closed cycle on each ordinary category as PICKED (`chain.picked_category`, so relabelling cannot cheat); picked only before the first cycle; starts with a 6-unit scrap line counted as recycling (`chain.head_start`, via the new `ChainState.measure_supply()` that every view now shares). **GH-15** five name plates (Scrapper/Fixer/Swapper/Diplomat by a source supplying half or more of a closed cycle, Allrounder otherwise) plus **H-9** per-category career records, in a Career panel with a **H-23** copyable text summary and block-character row. **GH-20** three speed-loop achievements (close by cycle 12, first close under 500 total extraction, first close with no trade) judged on a chain's first close, remembered across chains, never toast. Two more achievements: Plate Collector and Yard Boss (26 total; story.json has a chapter for each). **H-13** Space/1/2/3/T shortcuts (inline script in index.html, click the real buttons, stay quiet over dialogs, the opening screen, Desktop windows/menu and text fields), listed in the `?` help and the Desktop hint bar. **H-4** polite live-region sentence after each cycle plus a "chain as a list" fold-out. **H-15** the extraction price as a worked equation. **H-22** live tab title. **H-16/H-17/H-18** High contrast (dark and light), easier-to-read font and flow animation speed (Off/Slow/Normal/Fast) in Settings (`settings.js`, `html[data-*]` attributes, localStorage, included in Reset to Default).

State: the module-level *career* (`career_closed_categories`, `career_plates`, `career_speed`, `career_best`) survives Start New Chain and rides `get_state()["career"]`; every new key is written only when it differs from a fresh chain, and `load_state()` validates each one (unknown or malformed values are dropped). Loading a save without a career clears the in-memory career, like every other field. Tests: 324 -> 399 (`tests/test_round3_mechanics.py`, `tests/test_round3_access.py`).

Skipped, with reasons: GH-4/GH-10 (need W-3 skill tree), GH-6/GH-8/GH-26/GH-27 (need W-1 level select), GH-7 (daily seed; the optional board needs W-5, and the engine is its own build), GH-3 (market shocks: large new event engine, left for a dedicated pass), GH-5 (rival AI: needs balancing decisions), GH-9 (autopilot: separate mode), GH-13/GH-16/GH-19/GH-23/GH-29 (visual or story polish left for a later pass), GH-17/GH-21/GH-30 (luck-gated or random, conflict with the standing "nothing luck-gated" rule; need your call), GH-18 (rewind: snapshot plumbing deferred), GH-22 (trading cards need sourced card text), GH-28/H-7 (share codes need a format decision), H-1, H-2, H-3, H-5, H-6, H-8, H-10, H-11, H-12, H-14, H-19, H-20, H-21, H-24 (shared component), H-25, H-26, H-27, H-28, H-29, H-30, H-31 (not reached this batch).

- **Oct 8 wiring (Z-20, Z-27, Y-7, Y-8, Y-29):** `share_result()` in `game.py` returns the Copy result figures as JSON (score, cycles, lifetime circular share, loop-closed cycle); the shared `NoyvjCopyResult` button sits under Copy summary in the Career panel (`#result-copy`, reads Python through `window.pyodide.globals.get("share_result")`). `shared/achievement-share.js` adds Share to earned achievement cards. The Open Graph block and JSON-LD sit in `<head>` before the shared includes; a `#credits-link` anchor sits above the ad bar (in the Desktop Help menu via `pc-config.json`). Tests: `tests/test_wiring_oct8.py`.

## Round 4 batch (2026-10-11, planning/TODO.md "GH + H. Loop")

Everything below keeps old saves loading unchanged: every new save key is written only when it differs from a fresh chain and is validated on load. Browser-only preferences stay in `settings.js` and localStorage, never in `get_state()`.

- **Buy several at once (H-14).** `ChainState.unit_cost(kind)`, `affordable_count(kind, wanted)` and `invest_many(kind, count)` (kinds: repair, reuse, recycle, trade, regional, overseas); `invest_many` is exactly `count` ordinary single purchases, so lifetime spend and every rule are unchanged. The x1/x5/x10 chips (`#buy-x1-button` ...) set the module-level `buy_multiple` (a session choice, not saved); a shift-click on x1 buys five. `purchase_label()` shows the running total ("Recycling Loops x5 (150)"), capped at what the funds cover; x1 keeps the original text, so nothing else changed. The 1/2/3/T shortcuts click the same buttons and so follow the chip.
- **Spend confirmation (H-20).** Settings `#confirm-threshold-select` (Never / over half / over 75% / over 90% of funds, default Never) is read through `window.LoopSettings.confirmThreshold()` (`_setting_number()` returns 0 without the bridge, so tests and pytest never ask). A purchase strictly over the threshold goes through the shared confirm dialog ("Spend 300 of 300 funds on 10 x Recycling Loops?"); nothing is bought until it is confirmed. Included in Reset to Default. Tests: `tests/test_buy_multiple.py` (16).
- **Rewind token (GH-18, FY-39).** `ChainState.advance_cycle()` first stores `rewind_snapshot`, a deep copy of the chain's own fields (`_snapshot()`); `rewind()` puts that dict back in place (the module-level `chain` keeps its identity) and spends the token (`rewind_used`). One per chain, so Start New Chain brings it back. Not rewound on purpose: the module-level career (records, name plates, goods tried), because it records what happened; a cycle that donated surplus to the regional pool (those units were already sent to the shared counter). Save: only `rewind_used` is written, and only when true (strict boolean on load). The undo point itself is never saved: after loading, the button says to advance a cycle first. UI: `#rewind-button` and `#rewind-status` in the investments column, `#rewind-token-display` in the status block (also a Desktop chip, `pc-config.json` readouts); the button asks through the shared confirm dialog, and `_seed_achievement_toast_baseline()` runs afterwards so rewinding never pops a toast. Tests: `tests/test_rewind.py` (17).
- **Market shocks (GH-3, FY-37).** Opt-in switch (`#market-shocks-button`, `chain.market_shocks`, can be flipped at any time because the schedule depends only on the cycle number). `shock_for_cycle(n)` is a pure, fixed schedule with NO randomness: in each block of `SHOCK_PERIOD` (15) cycles a price spike on cycle 5 (extraction price x1.5, `ChainState.price_multiplier()` = damage multiplier x spike, used by `advance_cycle()`, the audit and the cost-equation line), a 3-cycle port strike from cycle 9 (the partner rotates Trade Link, Regional, Overseas by block; `partner_supply(kind)` is 0 while shut and `imported_supply()` sums it, so every map, flow and fraction stays consistent) and a demand surge on cycle 13 (`material_need()` x1.2). The status block's `#shock-banner` shows the shock in force and, one cycle early, the next new one (`next_shock()`); `#shock-section` (side column on Desktop) holds the switch and an always-visible explanation. Because a surge can need more than the target in new material, `circular_fraction_this_cycle()` and `lifetime_circular_fraction()` are floored at zero. New achievement `shock_absorber` (closed cycles that landed on a shock, `chain.shocks_shrugged`, target 5; progress readout) with a story chapter. Save: `market_shocks` (true only) and `shocks_shrugged` (when above zero, int 0..1e6), strict on load. Tests: `tests/test_market_shocks.py` (31).
- **Rival Corporation (GH-5, FY-38).** Opt-in (`chain.rival_on`, the `#rival-panel` fold-out in the status block). The rival is a pure function of the completed-cycle count (`rival_funds_after(n)`, `rival_extracted_after(n)`, `rival_profit_in_cycle(n)`): every cycle it makes the production target, extracts all of it, and pays the same damage-scaled price the player would (so it nets 150 in cycle 1 and nothing from cycle 11, a plateau of about 1,125 funds). No randomness, no input from the player, nothing in the game depends on it. `advance_cycle()` records `rival_crossover_cycle` the first time the player's funds are strictly above the rival's (only while the race is on), which earns the achievement `rival_overtaken` ("Overtaken", which provides the visible moment through the ordinary achievement toast) and a story chapter. Two bars (labelled, the rival's striped, so never colour alone) and a few lines of text: both funds and the gap, units dug up by each, the rival's damage and its shrinking profit, and the crossover cycle. Save: `rival_on` (true only), `rival_crossover_cycle` (int 1..1e6 when set), strict on load. Tests: `tests/test_rival.py` (22).
- **Cycle ledger and notes (H-10, H-28).** `ChainState.advance_cycle(note="")` appends one dict per completed cycle to `chain.ledger` (keys in `LEDGER_COLUMNS`: spent on investments since the last advance, revenue, export, extraction bill, units by repair/reuse/recycle/trade, new extraction, damage %, price multiplier, the partners that delivered as letters T/R/O, funds after, the note), capped at `LEDGER_MAX` 120. `spent` comes from the previous row's `funds_after` (None when unknown, e.g. after loading a save from before the ledger). The table (`ledger_table_html()`, newest 40 rows, HTML-escaped) sits in a fold-out inside the stats block; `#ledger-sort-select` picks one of five orders (`LEDGER_SORTS`), `ledger_csv()` (every row, quoted correctly) feeds the Copy as CSV button. `#cycle-note-input` (under Advance Cycle, in the side column on Desktop) is read by `on_advance_cycle()` through `clean_note()` (one plain line, 80 characters) and cleared. Save: `ledger` as a list of 15-item rows (written only when non-empty); `ledger_from_save()` drops any row that fails a type/range check. `cycle_summary_text()` now prefers the ledger's real extraction (a demand surge can need more than the target). `advance_cycle()` also now floors the cycle's net at zero (`max(0, revenue - cost + export)`), so a price spike or surge at high damage can wipe out a cycle's profit but never funds already held.
- **Past chains (H-1).** `archive_chain()` is called by the confirmed Start New Chain, before the reset, and files a compact record (goods picked, cycles, close cycle, extraction, score, repair/reuse/recycle counts, trade total, and the circular-share curve thinned to 60 points) in the module-level `past_chains` (newest last, capped at `PAST_CHAINS_MAX` 20, survives resets like the career; chains that never ran a cycle are not filed). `past_chains_svg()` overlays the last five curves on the chain in play: every line has its own dash pattern and a numbered end label (the live chain is thick and labelled "now"), so it never relies on hue. Save: `past_chains` (only when non-empty), each record validated on load; a save without the key clears the list, like the career. Tests: `tests/test_ledger_and_archive.py` (50).
- **Founder rank (H-12).** A badge ladder (`FOUNDER_RANKS`: Apprentice 0, Fitter 15, Technician 40, Engineer 80, Lead Engineer 140, Director 220, Chief Circularity Officer 330, Founder 480 points) shown as `#rank-badge` in the status block and as a sentence in the Career panel (`#rank-detail`). Points = cycles run + 15 per chain that closed the loop + 30 per goods category mastered (`career_closed_categories`, secret yard included). The totals of FINISHED chains live in `career_counts` (added by `archive_chain()` when Start New Chain is confirmed) and the chain in play is added live, so a rewind can never double count. The counts ride the career save key as `counts` (strict int 0..1e7 per field, a bad field loads as 0); no key when everything is zero. Nothing in the game's rules reads the rank (a test pins that). The hub title card cannot show it from here: that needs a hub change outside `games/loop/`.
- **Feel and display options (GH-13, GH-16, H-19, GH-29).** Four checkboxes in Settings (`settings.js` `TOGGLES`: localStorage `loop-effects` and `loop-cracks` default ON, `loop-particle-shapes` and `loop-haptics` default OFF, each mirrored as an `html[data-*]` attribute and included in Reset to Default; browser preferences, never in a save). `window.LoopSettings.effectsOn()` is true only when the switch is on AND reduced motion is off (the in-game setting or the OS one); `game.py` asks it through `_setting_flag()` (False without the bridge, so pytest and a broken page just skip the effects). **Juice:** after a purchase `_invest_juice(kind, units_saved)` adds `loop-ring-node--snap` to that measure's ring node (not for trade partners), `invest-ripple--go` to `#invest-ripple` and `invest-float--go` to `#invest-float` (text "-N raw", N = the drop in `new_extraction_needed()`; no float when it saved nothing), each removed again by a timer. **Cracks:** `damage_strain_tier()` = 0..4 from damage x (1 - this cycle's circular share) against `STRAIN_TIER_THRESHOLDS` (0.05, 0.15, 0.3, 0.5), written to `#game[data-damage-tier]` in `render()`; style.css draws up to four SVG cracks on the chain, status, investments and pool panels with `::after` (the trade panel too; its map breakout is positioned from `left: 50%`, which a `position: relative` section does not change) and dims the starfield with a filter (`body:has(...)`), so it eases back when the loop closes although the damage never heals; light theme gets dark strokes. **Shapes:** CSS only. **Haptics:** `_haptic()` calls `LoopSettings.haptic(pattern)` (20 ms per purchase, a double tap at each new 25% mark); settings.js checks the switch and `navigator.vibrate`, and a throwing bridge never breaks a purchase. Tests: `tests/test_effects.py` (19).
- **Collapse chevrons with memory, Replay tips (H-21, H-30).** `settings.js` restores and records `open` for every `<details>` that has an id (localStorage `loop-panel-open:<id>`; the stats block got `id="stats-panel"`), and in the Classic layout only (`data-layout="pc"` skips it, because the Desktop boot has its own windows) puts a chevron button first in `#chain-flow-section`, `#status`, `#circularity`, `#trade-network` and `#pool-section`: expanded it is a small corner button, collapsed it is a full-width labelled row and hides everything else in the panel except the screen-reader live region (`loop-panel-collapsed:<id>`). `pc.js` now opens the supply map and relabel fold-outs by default only when nothing is remembered. `#replay-tips-button` (Settings) calls `on_replay_tips()`: `regional_hint_seen` back to false (it is in the save) and the shared tutorial's `tutorial-seen:loop` browser flag removed; nothing in the game changes. Tests: `tests/test_tips_and_panels.py` (9); chevrons and memory verified live at 360px and on Desktop.
- **Ring themes (GH-23).** Standard plus Neon, Blueprint and Paper cut-out for the loop ring, chosen in Settings (`#ring-theme-select`, localStorage `loop-ring-theme`, `html[data-ring-theme]`, included in Reset to Default). Unlocks are read from the career, which only grows, so a theme never re-locks within a save: Neon = any closed loop (`career_closed_categories`), Blueprint = `secret_unlocked()`, Paper = three plates (`ring_theme_unlocked()`). `render_ring_themes()` disables the locked options (their text says how to open them) and, through `LoopSettings.ringTheme()`/`applyRingTheme()`, drops a chosen theme back to Standard when the loaded save has not unlocked it. Purely CSS on `.loop-ring-*`; nothing in a save. Tests: `tests/test_ring_themes.py` (10).
- **Load integrity note (H-27).** After `load_state()` the module-level `load_report` is filled by `integrity_report(data)`: for each optional key in `LOAD_CHECKS` that the save carried, it compares the saved value with what `get_state()` writes back right after loading. A key that comes back missing (and was not merely the default) is reported as reset, one that comes back different (a bad ledger row dropped, a note trimmed) as repaired, with a plain name per key and duplicates folded. `render()` shows `#load-note` (in the status block, so it is on the Desktop stage too) with `load_note_lines()`, dismissable (`#load-note-dismiss`); a clean save, or the next clean load, shows nothing; the report is never saved. Required keys are unchanged (a save missing them still fails to load, as before). Tests: `tests/test_load_note.py` (17).

## Oct 11 batch 2 (GH-19, H-3, H-8, H-26, GH-28, H-7, H-31)

Tests: new `test_narrator.py`, `test_planner.py`, `test_assist.py`, `test_node_sparklines.py`, `test_ghost_codes.py`, `test_achievement_cards.py`; new element ids are in `tests/conftest.py`. `pc-config.json` adds two Menu windows (Multi-cycle planner, Run codes & ghost; `pc.js` opens their fold-outs by default); the narrator sits in the chain panel. Changelog cap unchanged.

- **GH-19 Narrator.** `narrator_topic()` picks a topic from the state (opening, idle, started, progress, almost, damage, shock, closed, streak, rival_ahead/behind); `narrator_line()` picks a variant from the cycle number (no randomness). `narrator_history` keeps the last 4 distinct lines for this session only. `#narrator-ticker` is in the Story switch's selector list.
- **H-26 Sparklines.** `ChainState.buy_log` (one 6-count row per completed cycle, order `BUY_KINDS`: repair, reuse, recycle, trade, regional, overseas) and `buys_now` (the cycle in progress) are counted in the low-level purchase methods; saved only when anything was bought, the whole log dropped if any row is malformed. `node_spend_series()` (last 12 cycles) feeds an SVG tooltip in each ring node (CSS hover) and a text line per measure in the chain-as-a-list view (the ring is aria-hidden). Redesign and culture spend are not counted.
- **H-3 Planner.** `plan` (5 slots of `{kind: count}`, session only) is simulated on a deep copy of the chain (`simulate_plan()`), so the preview uses the real rules, modes and shocks and never touches the real chain. Horizon 3/4/5, max 20 per slot, Undo, Clear, and "Commit this cycle's picks" (ordinary `invest_many`, honours the spend-confirmation setting); advancing shifts the plan down; a new chain or load clears it.
- **H-8 Assist.** `chain.assist` (off/hints/guided) and `chain.assist_used` (the tag, sticky for the chain), both saved only when set and strict on load. `assist_best()` ranks purchases by supply actually USED (capped at the remaining need) per fund; a port strike removes a partner. The best affordable button gets `.assist-best`. Assisted chains skip `career_speed` and `career_best` in `_update_career()` (categories and plates still count as progress) and past-chain records carry `assisted: true`.
- **GH-28 / H-7 Ghost and comparison card.** `LOOPRUN1-<base64url(zlib(JSON))>.<crc32>` (own format, because the shared run code holds only a score and two numbers): goods, cycles, extraction, score, close cycle, circular share of the first 60 cycles and purchases per cycle. `decode_run_code()` validates every field, caps input at 6000 characters and unpacked size at 20,000 bytes. The loaded ghost (browser `localStorage` `loop-ghost-v1`, never in a save) is drawn dotted on the Past chains graph, with a comparison table, block-character rows, a same-cycle gap sentence and the ghost's purchases per cycle. Unverified by design.
- **H-31 Achievement cards.** Earned cards get a closed-loop ring icon; `_unseen_achievements` makes the button glow (class `achievements-toggle--new`, a count suffix and a progress ring in 10 steps) until the panel is opened; the one-time flourish is CSS and silent under reduced motion. `pc.js` mirrors the glow onto the Desktop icon.
- **Skipped:** GH-4, GH-10 (skill tree, large design), GH-6, GH-8, GH-26, GH-27 (level select and new modes), GH-7 (daily seed), GH-9 (autopilot mode), GH-22 (card text needs sources), H-2 (sandbox), H-5 (chain slots in a save), H-6 (style switcher), H-11 (phone dock), H-24 (shared component), H-25 (chain size touches every constant), H-29 (frame-time sampling, not verifiable here).
- Verified live: Classic 1440 and 360, Desktop 1440 (narrator, Assist, planner, ghost, sparkline tooltip, achievements ring and glow, restored ghost, no horizontal overflow, no page scroll on Desktop). Not verified: Desktop Menu windows opened by click, Desktop at 360 (Classic only there), light-theme look of the new panels beyond a spot check.

## Dec 23 batch (batch/loop-1: GH-22, H-25, H-2, H-6, H-29, H-5 and more)
- **GH-22 Material cards** (`loop_cards.py`, `loop_career.py`, `data/materials.json`, `boot.js` `wireMaterialCards`). Six cards per goods (24 with the secret yard), thresholds 10/25/40/60/80/100 percent circular in ONE cycle, rarity words common to legendary (defaults the owner may change, see `local-ai/incoming/loop-live-notes.md`). The best one-cycle share is the new career field `best_circular` (additive, strict on load). Card text is the dated Wikipedia snapshot; when the panel first opens boot.js reads each article summary live and stores `window.MATERIALS_LIVE`, and the source line says which one is showing. No new save key beyond `best_circular` inside `career`.
- **H-25 Chain size.** `ChainState.size` / `.target` (CHAIN_SIZES in `loop_rules.py`: short 30, standard 50, long 70), chosen with `set_size()` only before the first cycle (same gate as the modes) and fixed after. Every `PRODUCTION_TARGET` in the model, readouts, renderer and rival now reads `chain.target` (the rival functions take a `target` argument). Save key `chain_size`, written only when not standard (strict on load, in `LOAD_CHECKS`). Records labelled by size: `career_best` keys are the plain category for Standard (old saves unchanged) and `category:size` for Short/Long (`best_key`, `split_best_key`); the speed flags (cycle 12, lean, no trade) are only earned on Standard chains because their thresholds are tuned for 50 units; the Career line and Past Chains line name the size and give the score per unit of target. The buttons are built by `loop_runoptions.py` into `#run-options-body`; the handler is `_make_size_handler`.
- **H-2 Sandbox Tuner.** `ChainState.tuning` (None, or `{funds, target, cap, cost}` as floats; `TUNER_FIELDS` ranges and `tuning_in_range` / `clean_tuning` in `loop_rules.py`), set by `set_tuning()` only while `can_tune()` (before the first cycle AND before anything is bought, because it changes prices and funds); values equal to the normal rules clear it. `cost_cap()` replaces `MAX_COST_MULTIPLIER` in the damage multiplier, `unit_cost()` / `culture_cost()` / `redesign_cost()` apply the cost scale (`_scaled`, minimum 1) and every price shown on the page reads `chain.unit_cost`. A tuned chain owns its target (the size buttons are disabled until the tuner is reset). Custom means: `_update_career` returns first (no records, plates, closed categories, speed flags, cards), `founder_stats` and `archive_chain` leave it out of the career counts, `chains_completed_count` is not bumped, `achievement_ids_earned` only counts `CAREER_WIDE_ACHIEVEMENTS`, and the Past Chains record is tagged `custom`. Save key `tuning`, written only when set, strict on load (any field out of range = normal rules, reported through `LOAD_CHECKS`). The rival still races with the normal damage cap. Controls are built by `loop_runoptions.py` (sliders `tuner-<field>-input`); the explanatory notes elsewhere on the page still quote normal numbers (the tuner status says so).
- **H-6 Page style.** Settings select `#page-style-select` (standard, blueprint, paper, terminal) -> `data-page-style` on `<html>`, remembered in localStorage `loop-page-style` (`settings.js`: `readPageStyle`, `applyPageStyle`, Reset to Default sets standard; `LoopSettings.pageStyle`). The CSS is the last block of `style-6-features.css`: per-style (and per-light-theme) variable sets `--ps-*`, ONE shared rule set that skips Standard and High contrast (`:not([data-page-style="standard"]):not([data-high-contrast="true"])`), and the ornate extras (blueprint grid and double rule, paper offset shadows, terminal scanlines and glow) only inside `@media (min-width: 900px)`. Static, so reduced motion needs nothing; it also sets the Desktop window variables (`--pc-window-*`). Browser-only preference: never in a save. Checked at 1440 and 360, classic and Desktop, dark and light.
- **H-29 Performance auto-mode.** `settings.js` (not Python, no save): `LIGHT_KEY` `loop-light-animation` sets `html[data-light-animation]` (checkbox `#light-animation-checkbox` in Settings, Reset to Default clears it and the asked flag). `startFrameSampling()` waits until Pyodide has loaded and the tab is visible (loading would make every page look slow), waits 1.5 s, samples 90 `requestAnimationFrame` gaps (discarded if the tab is hidden meanwhile) and calls the pure `frameVerdict()` (median over 40 ms, or 40% of frames over 66 ms). It skips itself under reduced motion, flow animation off, the shared lite mode or an earlier answer (`loop-light-animation-asked`). If slow it only shows `#perf-offer` (a `role=status` bar built by JS, buttons 44 px high); Yes applies and saves, No remembers. The CSS (end of `style-6-features.css`) stills the ring track and core, smoke, trade arrows, meter shimmer and rich-map dashes and removes the panel blur; the flow particles keep following their own speed setting. Tests: `tests/test_light_animation.py` (wiring, plus browser tests with a faked slow `requestAnimationFrame`).
- **H-5 Chain slots.** The chain in play is always the top level of the save (old saves and every other module are unchanged); the other two chains wait in `loop_slots.slot_table` as snapshots (`get_state()` minus `SHARED_KEYS`: career, past chains, counters, write-only keys) and travel in the save as `slots` (three rows: `name`, `played` epoch seconds, `pct`, and `state` for a waiting chain) plus `slot_active`, both written only when there is something to say (a second chain, a rename, a slot other than 1 active). `runstate.active_slot` is a live name. `switch_slot(i)` (`loop_slotactions.py`, after `loop_loading`) snapshots the chain in play, then builds the target as its snapshot plus the LIVE shared keys and runs the normal `load_state()` (so every loader check applies); an empty slot starts a fresh `ChainState` (career and counters carry on). `load_slots()` validates strictly (list of exactly 3, name <= 20 chars, numbers in range, a waiting snapshot needs the six required keys with the right kinds) and reports what it dropped through `slot_report` into the load note; it is not in `LOAD_CHECKS` because the active slot stamps `played` on every save. The strip (`#slot-switcher`, empty in `index.html`) and the rename inputs are built in Python; `pc-config.json` puts it in the top bar and `pc.css` makes the rename fold-out a popover. Last-played text is relative (`ago_text`), so no time zone is needed.
- **GH-10 Franchise.** Career field `career_franchise["level"]` (0..3, saved as `career.franchise`, strict on load) and per chain `franchise` (the level it started at, key `franchise` when above 0) and `tier` (key `goods_tier` when not `everyday`; needs its level, else reset and reported). `new_chain()` (`loop_career.py`) is now the only way a chain is started (Start New Chain, Franchise, an empty slot); `ChainState()` alone starts at 0. Rules on `ChainState`: `revenue_multiplier()` = 1 + 0.15 x level applied to sales AND export income, `franchise_ready()` (loop closed once, `standard_score()` = `score_per_unit() * 50` at or over `FRANCHISE_SCORE_BARS[level]`, not assisted, not custom), `set_tier()` (before the first cycle, once its level is reached), tier supply factors `GOODS_TIERS` (vehicles 0.85, buildings 0.7) multiply into `supply_multiplier()` next to challenge mode. `on_franchise` confirms, files the chain (counts as completed), raises the level and starts a new chain. Franchised chains write their records under `category:franchise` (`best_key`, shown as "(franchise chain)"), earn no speed flags, and the Past Chains line names the level and tier. The Rival Corporation does not get the bonus (it stays the plain scripted comparison). Franchise panel `#franchise-panel` (empty shell in `index.html`, built by `loop_franchise.py`), tier buttons built by `loop_runoptions.py`.
- **360px overflow fixes (found while checking this batch).** `style-6-features.css` ends with two small fixes that were already broken on main: the Credits link (a second flex item of `body`) pushed the page 39px wider than a 360px phone, now it wraps onto its own line under 560px (Classic only); and the Settings `select`s (the Ring theme list with its long "locked" labels) were wider than the panel, now `max-width: 100%`. Measured `scrollWidth - clientWidth` = 0 on index.html at 360 with every new panel open. The mobile HUD chip still reports a wider box, but it sits inside the HUD strip and does not scroll the page.

## Owner decisions (answered 2026-12-23)

The owner answered these on the ideas sheet; "yes" means the recommended answer is accepted.

- **Lo2** Loop: the material cards (GH-22) unlock at 10/25/40/60/80/100 percent best circularity in one cycle. Are those thresholds and the rarity words fine?
  Decision: yes.
- **Lo3** Loop: the franchise levels (GH-10) use score bars 1000, 1400 and 1800 on the 50-unit scale, +15 percent revenue per level and goods-tier supply of 85 and 70 percent. Are those fine?
  Decision: yes.
- **Lo4** Loop: the paper page style (H-6) is called "Paper craft". Is that the right name?
  Decision: yes.

## Z-3d1 (2026-12-24): Loop on the shared ghost
- `loop_best_ghost.py` (after `loop_bridge`, before `loop_ledger`, which draws it; boot.js also writes `shared/ghost.py` into Pyodide before `game.py` runs). `maybe_update_best_ghost()` runs every `render()`: with at least 4 cycles logged and `chain.score()` above the stored result it keeps `circular_fraction_log` as percent (the shared recorder, so at most 120 numbers) in `loop-best-ghost-v1` as `{"result", "trace"}`. The session races the record read at page load (`runstate.best_ghost_baseline`), never its own line. Per device, never in a save (`get_state()` is unchanged, so old saves load unchanged).
- Drawn as the first series of `past_chains_svg()` (behind the numbered past chains and "now"): a `<g data-testid="ghost-line">` with the sentence as its `<title>`, a faint grey dashed line (`.past-line--best`, dark-grey in the light theme) and the label "Ghost: best chain" inside the plot. The sentence is the shared one ("Ghost: you are 4 points ahead of your best chain at cycle 7.").
- The sentence and the "Show the ghost of my best chain" checkbox are built from Python (`build_best_ghost_controls`, inserted with `Element.after` below the chart) because `index.html` is near its cap; `tests/fakes.py` `FakeElement.after` records the nodes. The switch is a real checkbox in a 44px label; the pref is `loop-best-ghost-on` ("0" = off); with no ghost it is hidden.
- Assisted (`assist_used`) and custom-rules (`tuning`) chains neither record nor race (the sentence slot says so). The GH-28 friend ghost (pasted run codes) is a separate feature and unchanged.
- Tests: `tests/test_shared_ghost.py` (13).

## FY-7 shared run code (2026-12-24)
Ghost codes are now the shared run code (`RUN-LOOP-`, mode `ghost`, score, stats = [cycles, closing cycle], data = zlib JSON `[1, goods, extracted, circular shares, purchases]`); purchases are dropped if the whole run would pass 720 bytes. `LOOPRUN1-` codes still load. `boot.js` now writes `seed.py` and `run_code.py`.

## GH-4 Loop Lab (2026-12-24)
Patents are paid when a chain is filed (Start New Chain or Franchise): closed loop 2 (3 for a standard, plain chain closed by the speed cycle), else 1 for five or more cycles reaching 50% circular; assisted 1 at most, custom 0. Tree of six nodes costing 16. Options are per chain and opt-in (funds +50/100/150 and the variants before the first purchase; the Remanufacturing Bay, 55 funds for 10 units, three at most, any time, counted with reuse). A chain using any of them files records as `goods:lab` and earns no speed flags or best-chain ghost. Bay purchases are not in the planner or the ghost-code purchase log. Old finished chains do not pay retroactively.

## GH-6 Chain Puzzle Mode (2026-12-24)
Nine levels, every fifth adds a rule (level 5: extraction budget). 3 stars at par, 2 at par+1, 1 within the limit; levels 1-3 are open, each later one needs one more level finished. Pars 1,3,3,2,3,3,3,3,4 are the best greedy strategy (`tests/test_puzzles.py` replays them). No culture, redesign, focus, bay, shocks, rival or pool inside a puzzle. Only the stars are saved (`career.puzzles`).

## GH-8 Bottleneck mode (2026-12-24)
A level flag (`bottleneck`), never a save field: cap 12 units a cycle per internal measure, widen +6 for 40 funds, four at most; level 10 (mode, always open) has target 70, 100 funds, 20 cycles, par 4. Supply over a cap is wasted (not exported). It is offered only through the level select, so progress inside it is not saved.

## GH-9 Autopilot (2026-12-24)
Opens at the first closed loop. Tiers 60 s (free), 30 s (500 funds), 15 s (1500). `floor(elapsed / interval)` cycles, at most 200 per catch-up and never past cycle 1000 (the cycle log is saved); extra time is dropped, and a clock set back owes nothing. A chain with a tier sets no bests, speed flags, franchise or best ghost and pays 1 patent at most; achievements still count. Time spent inside a puzzle is made up on leaving it.

## FY-36 (2026-12-24)
- FY-36 is the GH-22 Material cards, already built. Added: each open card links its article (CC BY-SA), cards drawn as cards (`#cards-list`, `style-6-features.css`), and a partly failed live read says "N of 24 read live" rather than calling all of them live.

## R4 Loop PC and phone ring tools (2026-12-25)

R4-LOPC-1 to 10 and R4-LOMO-1 to 10. Python: `loop_ringtools.py` (what the tools read and buy) and `loop_history.py` (this cycle's undo and redo, never saved; `_run_action` records it, `load_state` empties it). JS: `loop-bus.js` (shared helpers, `window.loopRendered`), `loop-ring.js` (live ring), `pc-*.js` (Desktop only) and `loop-phone*.js` (phone layout only), styles in `style-7-tools.css` and `pc.css`. A swipe only changes the view, except the goods card, which asks before relabelling. All choices kept by these tools are browser preferences (`loop-splits`, `loop-goals`, `loop-layouts`, `loop-goods-pin`, `loop-split-at`, `loop-large-print`).

## FY-D6 Weekly challenge (2026-12-25)

`loop_weekly.py` over `shared/weekly.py` and `shared/weekly.js`: the hub picks one game and modifier per UTC week from `shared/weekly-schedule.json`. `loop_factory_floor`: the Factory floor puzzle level is solved. Taking it on enters the level only while the chain has not started (the player's chain is parked as for any puzzle).

A `weekly_lib.Adapter` shows the corner card only in this game's week, checks only once the player has taken it on (`noyvj-weekly-v1`, per device) and never writes into a save, so old saves load unchanged. Wording rule: never "missed", "failed" or a streak; a goal not met this time says nothing is wasted.
