# Thaw notes (long history)

This is the long history moved out of CLAUDE.md on 2026-10-18 (iteration passes, audit notes, per-item build notes, dated batches). The local AI should read only the section it is told to (`grep -n "^## " NOTES.md` lists them), never the whole file.

## Iteration Notes — Pass 1 (implemented)

Design-review pass (pre-playtest, from `climate-games-iteration-pass.md`). Anticipated issue: this is the most doom-prone game in the hub by design (a runaway feedback loop), and the exact moment the loop "kicks in" risked being lost in a gradually rising number rather than landing as a distinct moment.

**Built in response (see `BCM114-DEV-LOG.md` 2026-08-11):** a one-tick screen-flash cue at the moment the feedback loop crosses its tipping threshold. The end-of-session "no-intervention" ghost-line comparison was already substantially covered by Milestone 5's `counterfactual_temperature`/`temperature_saved` and was verified as sufficiently clear rather than rebuilt. Audio sting was considered and skipped — no audio system in the stack.

**Open testing question:** can players correctly identify, after a session, what caused the tipping point? Is the intervention lever discoverable without being told about it directly?

## Iteration Notes — Pass 2 (implemented)

Second design-review pass, from `climate-games-iteration-pass-2.md`, building on Pass 1. **Selected addition: A (multi-region comparison).**

- **Multi-region comparison:** the player manages a small handful of regions (2–3) simultaneously, each allowed a different strategy, so the feedback-loop consequences of intervention vs. neglect are visible side-by-side within a single session rather than only across separate playthroughs. Directly strengthens the hope-angle requirement flagged in Pass 1 — seeing an unmanaged region's steep curve next to a managed region's flatter one in real time is a stronger proof than an end-of-session ghost-line comparison alone.
- **Visual polish for this pass:** each region needs its own compact, clearly labeled mini-graph, laid out so the divergence between regions is the dominant visual read of the screen — this feature only works if the comparison is immediately obvious, not something the player has to hunt for across tabs or panels.

## Iteration Notes — Pass 3 (Fun/Teaching Balance)

Third design-review pass, from `climate-games-fun-teaching-balance.md`. **Risk:** already flagged as the most doom-prone game in the hub (Pass 1); this pass adds the research-backed version of that concern — a feedback-loop mechanic without a legible efficacy payoff is close to the exact setup the Klim:S21 study found risked "fuelling fear" rather than "strengthening trust." Concretely: investing in preserve/monitor silently increased `feedback_dampening_fraction()`, but pre-melt that number had zero effect on anything else visible — the "Feedback dampening: X%" line ticked up with no perceptible consequence until the feedback loop actually kicked in, which could be many rounds away (or never, in a short session). That's exactly the immediate-feedback gap Flow principle #2 warns against.

**Built in response:**
- `RegionState` gained a one-tick `just_invested_intervention` flag, set whenever a preserve or monitor investment succeeds (not output — that's not the intervention lever) and consumed by the next `render()`, mirroring the existing `just_started_melting`/tipping-flash pattern from Pass 1. It drives a new `.dampening-flash` CSS cue on the dampening readout — deliberately green, the opposite tone of the red tipping-point flash, so a good action visibly reads as good news.
- A new `intervention_feedback_message()` method gives an explicit, legible efficacy readout ("Preservation & monitoring investment is already dampening the feedback loop by X% — that protection is in place now, whether or not melt has started yet.") that's true and specific from the very first investment — unlike `trajectory_message()`/`acceleration_message()`, it doesn't need melt to have started to say something real. Rendered into a new `intervention-feedback-display` element, right under the dampening line.
- Considered and rejected: an instant numeric nudge to `temperature` itself on investment (the design doc's suggested example). Milestone 1's `test_temperature_rise_is_identical_with_or_without_investment` explicitly locks in that investment never touches temperature before melt — that's a deliberate invariant (mirrored by Milestone 3's "background rise is never dampened" test), so the fix stayed purely representational: a real, already-true number surfaced immediately and legibly, not a new numeric effect.
- The in-game feedback prompt gained a second yes/no question specific to this game's highest-risk-in-hub status: "Did your preservation/monitoring investments feel like they were actually working?" Both answers fold into the existing single `response` string field sent to the shared ratings backend (`understanding=...; intervention_worked=...`), so no schema change was needed.
- Scope: the fix was applied to the primary region only, not the Pass 2 secondary regions (B/C) — those exist for cross-region comparison, not as the tutorial intervention lever, and Pass 2's zero-regression discipline argued against touching more surface than necessary.

## Info Page — real-world sources (implemented)

*Implementation is now shared across all 8 climate-quartet games — see `shared/info_page.py` and `shared/info-page.css`. Only the content below (framing/tie-in/sources) is game-specific; the rendering/toggle code moved out of this game's `game.py`.*

An optional, player-triggered "The Real Story" panel — never forced mid-session, since the mechanic teaches first and this is a supplement for players who want to go deeper. Toggled via a button near the top of the page; shows a short framing paragraph (written fresh, not copied from any source), a one-line note tying the mechanic to real data, and a sources list with clickable links.

**Framing:** Arctic permafrost holds thousands of years of stored carbon and methane, and as it thaws that store starts releasing — a feedback loop where warming causes more warming. But real climate scientists describe it as a dimmer switch, not an on/off switch: every bit of avoided warming keeps more permafrost frozen. That framing is the backbone of Thaw's whole design.

**Mechanic tie-in:** Thaw's tipping-point moment is grounded in real observed evidence of accelerating Arctic methane emissions, not a purely speculative mechanic.

**Sources:**
1. [MIT Climate Portal — Is methane release from the Arctic unstoppable?](https://climate.mit.edu/ask-mit/methane-release-arctic-unstoppable) — the clearest source for Thaw's hope angle: the feedback loop as a dimmer switch, not an on/off switch.
2. [Nature Climate Change — Seasonal increase of methane emissions linked to warming in Siberian tundra](https://www.nature.com/articles/s41558-022-01512-4) — real observational evidence of the feedback loop already measurably happening.
3. [WWF Arctic — Thawing permafrost](https://www.arcticwwf.org/the-circle/stories/thawing-permafrost/) — accessible explainer connecting permafrost thaw to real Arctic communities' lived experience.
4. [PMC/NCBI — 21st-century modeled permafrost carbon emissions accelerated by abrupt thaw beneath lakes](https://pmc.ncbi.nlm.nih.gov/articles/PMC6093858/) — a more technical source on abrupt thaw mechanisms, tying to Thaw's tipping-point moment.

All four links verified live before merging. Source 1 (MIT) returns 403 to automated fetchers (bot-protection) but was confirmed loading correctly, with a matching page title, in a real browser. Source 4's URL was updated to NCBI's current canonical domain (`pmc.ncbi.nlm.nih.gov`) after the original `ncbi.nlm.nih.gov/pmc` address redirected there.

## Post-launch improvement pass (`planning/TODO.md` G1-G20, implemented)

G7/G8 stayed parked in `planning/LATER.md` per that doc — everything else in the range landed in one pass:

- **G1/G6 (richer secondary-region readouts):** Region B/C now render the same dampening/acceleration/trajectory readouts Region A already had (`render_secondary_region()`) — all pre-existing `RegionState` methods, so no new game logic, only new elements to write them into. G6's `temperature_saved`-style stat rides the same `trajectory_message()` call.
- **G2/G15 (best-region comparison):** `best_region_identifier()`/`best_region_message()` compare current temperature across the three player-managed regions (never Region D — see G13) and render an always-visible comparison line. G15 folds the same identifier into the ratings-backend feedback payload as an aggregate stat via a hidden `#best-region-hidden` span the plain-JS submission script reads back.
- **G3 (critical melt status):** a third, distinct `_melt_status_label()` state — "critical" once `acceleration_factor()` clears `CRITICAL_ACCELERATION_FACTOR` (2.0x background rate), on top of the existing binary melting/stable read, with its own `.melt-status--critical` CSS class. Deliberately left `.melt-status--active`'s existing red alone (Sep 2026 visual pass already called that color load-bearing game state) — critical gets its own distinct treatment instead of overriding it.
- **G4 (region strategy labels):** an optional, freely-typed `strategy_label` per Region B/C, purely descriptive and never read by game logic — persisted through save/load like every other region field.
- **G5:** already covered pre-pass by the existing background-rise info-toggle; extended its copy to also mention the new "critical" tier.
- **G9 (meter-cap clarity):** a note appears once `temperature` exceeds `TEMPERATURE_METER_MAX` explaining the bar is visually capped at +30° while the real number keeps climbing — without it a maxed bar read as "capped for real."
- **G10 (milestone-delay callout):** a second, higher warming milestone (`SECOND_WARMING_MILESTONE`, +15°) past the original melt threshold. The first time a region's real temperature lags behind its own undampened counterfactual crossing it, a one-tick banner announces the delay — concrete proof intervention bought time, not just a slowed rate in the abstract. Needed genuine new state (`dampening_at_melt_start`, snapshotting dampening at the exact moment melt starts) to let the `early_investor` achievement ask "was protection already in place *before* melt" rather than "is it in place right now."
- **G11 (preset strategies):** one-click Growth/Preservation/Balanced presets for Region B/C (`apply_preset()`), each spending as much of the region's current funds as it can afford toward a named weighting — approximates the ratio deterministically since fractional investments don't exist.
- **G12 (invest forecasts):** small inline previews next to each invest button (funds/round or dampening %) showing what a click would do, rather than requiring a trip to How to Play's constants tables.
- **G13 (worst-case Region D):** a fourth, always-auto-played region that spends every affordable unit on Output only and never touches Preservation/Monitoring — its trajectory is numerically identical to Region A's own `counterfactual_temperature` (both use the undampened feedback formula), making "what if nobody intervened" a concrete, playable region rather than only an abstract number on Region A's card. Hidden behind a reveal toggle so it never clutters the default screen; revealing it doubles as the `worst_case_witnessed` achievement's tracked state.
- **G14 (melt-threshold gridline):** `mini_temp_graph_svg()` draws a faint dashed reference line at `MELT_THRESHOLD` whenever it falls within the graph's visible range.
- **G16 (region flavor lines):** one static descriptive sentence per region (`REGION_FLAVOR`) — coastal tundra for B, boreal interior for C, "no steward" for D — cosmetic only, never read by game logic.
- **G17 (next-round preview):** a hover tooltip on Advance Round previewing all three player-managed regions' next warming rate, rather than a permanent on-screen line.
- **G18 (dampening-tiered feedback message):** `intervention_feedback_message()` now varies its phrasing ("a modest start" / "a meaningful buffer" / "a strong shield") by dampening magnitude instead of one fixed sentence regardless of how much protection is actually in place.
- **G19 (personal best):** a per-browser "best `temperature_saved()` ever reached" persisted via `localStorage`, deliberately outside `get_state()`/the save-code system — it tracks the best this *browser* has seen across every session/save, the same distinction Canopy's B14/Tide's D13 personal-best features already draw. Degrades to "no personal best recorded" on any storage failure (private-browsing mode, etc.) rather than crashing the module.
- **G20 (intervention free-text):** a dedicated optional textarea for "what specifically felt like it was (or wasn't) working," separate from the general closing-thought comment box, folded into the same `response` string sent to the ratings backend.

Full pytest suite (114 tests) green after the pass.

## Achievements (implemented)

18 achievements added per the hub-wide framework (`planning/ACHIEVEMENTS-SYSTEM-DESIGN.md`), following SOL's reference integration: `achievements.json` catalog, `game.py`'s `ACHIEVEMENT_CHECKS`/`ACHIEVEMENT_PROGRESS`/`achievement_ids_earned()`/`achievements_summary()`, an in-game toggle + panel, an unlock toast, a hub-dashboard link, and `achievements_earned` riding `get_state()` (never read back on load). Span first-investment/all-three-categories milestones, dampening thresholds (25/50/85%), the tipping-point-witnessed and early-investor (dampening already in place before melt started) moments, `temperature_saved` thresholds (5/10/20°), a slow-burn achievement (accelerated melt for 15+ rounds while staying under 1.5x acceleration), funding/longevity targets, and three achievements new to this pass's own G-item mechanics: `beat_both_regions` (G1/G2's comparison), `preset_strategist` (G11), and `worst_case_witnessed` (G13). Two module-level flags (`preset_used_ever`, `worst_case_region_revealed`) and one new `RegionState` field (`dampening_at_melt_start`) exist purely to make "has the player ever done X" / "was this true at some past moment" derivable, since neither can be recovered from present-only state. Hub-side `script.js` registration (`GAMES_WITH_ACHIEVEMENTS`) is out of scope for this games/thaw/-only dispatch, per the pattern already established for Grid/Canopy/Continuum/Herd/Drift's own rollouts.

## Colorblind-safety audit (audited, no change needed)

Audited as part of the site-wide colorblind-safety audit (`planning/TODO.md`, Okabe-Ito-palette method per Continuum's Phase 5, redundant-cue method per Canopy's B9, audit-only method per Tide/Aftermath/Herd's own precedent). The one real red/green pair in this game is the `tipping-point-flash` (red, fired on `#game` the instant melt starts) vs. `intervention-flash`/`.dampening-flash` (green, fired on the dampening readout the instant a preserve/monitor investment lands) — explicitly designed as an intentional color contrast (see the Pass 3 note above: "deliberately green ... vs. the tipping-flash's red").

Checked whether this is a real hue-only encoding a colorblind player would need to tell apart, the same question Tide's D11 asked of its land/flooded pair — concluded no fix is needed, for reasons distinct from Tide's:

- The two flashes never need to be told apart from each other: they're one-shot 900ms animations fired by two different actions at two different times, never shown side by side the way Continuum's log rows or Grid/Drift's trend-graph lines are — there's nothing to visually *confuse* one for the other.
- Each flash is redundantly, fully described by text that changes in the exact same render pass: the tipping-flash co-occurs with `melt-status-display`'s text changing to an explicit sentence ("Permafrost is actively melting — methane feedback is accelerating warming." / the critical variant), plus the permafrost hero illustration visibly cracking and venting methane bubbles (a shape/texture change, not a color one). The dampening-flash co-occurs with the dampening percentage number itself increasing and `intervention-feedback-display`'s text updating. A player who can't perceive the flash's hue at all still gets the same information from the text and (for the tipping event) the crack/bubble animation.
- Everything else checked was already safe by construction: `.meter-fill--temperature` is a single-hue bar (no red/green counterpart, matching Continuum's own "single-hue bars aren't a paired confusion" finding), `.melt-status--critical` currently carries no color of its own (text-only), and the feedback survey's `.selected` button state uses one green highlight applied uniformly to whichever button (Yes or No) was clicked — the button's own label text, not color, carries the meaning, the same pattern SOL's audit found for its own selection states.

No CSS or `game.py` change made. Full pytest suite (unchanged) stays green since nothing was touched.

## Settings panel (site-wide goal, planning/TODO.md, origin A9)

A consolidated settings panel — text-scale (A-/A/A+ buttons, same clamp/step
shape as Continuum's Phase 5 `accessibility.js`, following Aftermath/Herd's
own `settings.js` builds) and a reduced-motion checkbox — toggled from a new
"⚙️ Settings" button in the top toolbar alongside Tutorial/How to Play/
Achievements, rendered into a `.section`-styled panel matching the existing
`#howto-panel`/`#achievements-panel` hidden-until-opened idiom.

Built as `settings.js`, deliberately independent of Pyodide entirely — it
has no Python dependency and works even if `game.py` never boots, and it's
wired up in `<head>` before `game.py`'s own `<script>` runs. `style.css`
gained a `:root { --text-scale: 1 }` custom property read by `html
{ font-size: calc(16px * var(--text-scale, 1)) }` (every font-size in this
file is already in rem, confirmed by grep) and a blanket
`html[data-reduced-motion="true"] *` override collapsing every
animation/transition to effectively instant, additive to the existing
`prefers-reduced-motion` media-query-gated rules already in this file.
Deliberately only the *timing* of the tipping-point-flash/intervention-flash
animations collapses — their colors (red/green, meaningful game-state cues
per this game's own colorblind-safety audit above) are untouched.

**Deliberately no sound toggle** — this hub has no audio system built
anywhere yet (`planning/LATER.md`'s standing "what can you actually do with
audio" question), so a sound control here would control nothing real.

Both settings are a browser-level UI preference, not game state — persisted
to `localStorage` (`thaw-text-scale`, `thaw-reduced-motion`), never touching
`get_state()`/`load_state()`.

Verified live via a local server on a fresh port (sidesteps an unrelated
browser heuristic-caching quirk in the dev-server setup, unrelated to this
game's own code): text-scale increases the whole page's font size correctly
(confirmed via computed `font-size` on `<html>`), the reduced-motion
checkbox collapses `button.primary`'s `transition-duration` to ~0, and both
settings persist correctly across a full page reload. Zero new console
errors — the pre-existing ServiceWorker-registration quirk and a report-only
AdSense-iframe CSP notice are both already present on the unmodified page.
Full pytest suite (114 tests, unchanged — `settings.js` is plain frontend JS
with no Python surface) stayed green throughout.

## Reset-to-default settings button (Z-extra/A26, site-wide goal)

A "Reset to Default" button (`#settings-reset-button`) sits at the bottom of the settings panel, below the existing text-size and reduce-motion controls -- SOL's own A26 answer flagged this as a site-wide pattern rather than a SOL-only feature, folded into `planning/TODO.md`'s Z-extra checklist. Implemented entirely in `settings.js` (no Python touched, matching this file's own "deliberately independent of Pyodide" rule for the rest of the settings panel): one click calls `applyScale(DEFAULT_SCALE)` and `applyMotion(false)`, updates `--text-scale`/`data-text-scale`/`data-reduced-motion` on the live DOM immediately, resets the reduce-motion checkbox's own `checked` state to match, and writes both defaults back to `localStorage` so the reset survives a reload rather than only looking reset until the next render. No confirmation dialog -- this is a low-stakes, instantly-reversible display preference, not a destructive action, so `shared/confirm-dialog.js` is deliberately not wired up here.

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
milestone table and iteration notes above, newest first (2026-09-19 back
to the 2026-08-07 all-milestones-shipped entry). Covered by
`tests/test_changelog.py` (catalog sanity, newest-first ordering, toggle
open/close, panel content, no state mutation as a side effect — same
suite shape as Herd/Aftermath's own `test_changelog.py`). Full pytest
suite (114 → 123 tests) stayed green throughout; verified live via a
local server — the panel opens, shows all 9 real entries in the correct
order, and there are zero new console errors (the pre-existing
ServiceWorker-registration quirk on this dev setup is unrelated and was
present before this change).

## Onboarding-tooltip coverage check (site-wide goal, planning/TODO.md, origin A14)

Audited whether a returning player who's skipped or forgotten the
tutorial (`THAW_TUTORIAL_STEPS`) can still make sense of the permanent
UI's non-obvious parts. Confirmed via `shared/tutorial.js` that the
"How to Play" panel is literally rendered *from* `THAW_TUTORIAL_STEPS`
(`renderHowTo()`), not separate copy — so "covered by the tutorial" and
"covered by How to Play" are the same claim here, and anything the
walkthrough doesn't mention has zero permanent, reachable-any-time
explanation unless something else on the page carries it. `game.py` had
zero `title=`/`aria-label` attributes going in, so this was a real
investigation, not an assumption.

Most of the permanent UI already covers itself well:
- Every non-obvious status readout in `#status` (background-rise
  compression, melt threshold + critical tier, dampening's scope and
  "does nothing pre-melt" caveat, acceleration multiple, and the
  trajectory/temperature-saved comparison) has its own permanent
  `.info-toggle` `<details>` disclosure right next to it.
- `melt-status-display`, `intervention-feedback-display`,
  `temperature-cap-note`, and `milestone-delay-callout` are all live,
  always-current status text driven by `render()` every tick — a
  stronger form of explanation than a static tooltip, matching Trade
  Empire's `ship_status_text()` precedent.
- The Output row's `.info-toggle` already explains the
  output-vs-preserve/monitor split ("Preservation and Monitoring below
  do the opposite...") on behalf of all three investment rows, so
  Preserve/Monitor don't need their own copies.
- Region B/C's mirrored dampening/acceleration/trajectory readouts and
  Region D's worst-case panel reuse mechanics already explained for
  Region A — not new mechanics needing their own explanation, the same
  reasoning Trade Empire's audit applied to its Rift Colonies.
- G12's invest-forecast spans and G17's Advance-Round hover tooltip
  already preview each investment's/round's effect inline.

**Real gap found and fixed:** the three per-preset buttons on Region
B/C (`Preset: Growth` / `Preset: Preservation` / `Preset: Balanced`,
G11) were added after the tutorial copy was written and are never
mentioned in `THAW_TUTORIAL_STEPS` or anywhere else permanent. Reading
`apply_preset()`/`PRESET_WEIGHTS` confirmed the actual behavior is
genuinely non-obvious from the label alone: a click immediately spends
*everything the region can currently afford* toward that weighting, in
one go — not a standing policy a player can toggle on/off, which a
returning player could easily assume given every other investment
control in this game is an incremental per-click spend. Exactly the
"forgot a mechanic" shape this audit exists to catch.

**Fixed:** added `game.py`'s `preset_tooltip_text()`, built directly
from `PRESET_WEIGHTS` (so the copy can't drift from the real ratio if
it's ever retuned), and wired it to each preset button's `.title` once
in `setup()` (static per-preset text, not state-dependent, so it
doesn't need to live in `render()`). Growth's tooltip reads "Spends
everything this region can currently afford right now, on Output — a
one-time action, not an ongoing policy."; Preservation/Balanced list
each category's approximate percentage the same way.

Verified: full pytest suite (123 tests, unchanged — this is `.title`
only, no new game logic) stayed green. No `index.html`/CSS change
needed; no other permanent control was found undocumented.

## UI decluttering pass (2026-09-20, planning/TODO.md closing task — audited, no change needed)

Audited as the last open item in `planning/TODO.md`'s "Big standalone features" section (the user's own crowding note: "everything looks very crowded... making sections either collapsible or other 'screens' within a game could help"). Read `index.html`/`style.css` section by section, then compared directly against Loop's own audit from the same pass (see `games/loop/CLAUDE.md`, which did find and fix a real issue) to calibrate what "genuinely crowded" means in practice, since both games share the same climate-quartet-2 status-block layout pattern.

**Findings:** `#status` is long — round/funds/temperature, melt status, dampening, intervention feedback, acceleration, trajectory, the mini-graph, personal best, roughly a dozen lines — but unlike Loop's `#status`, nearly every one of those lines is a load-bearing per-turn mechanic readout that a specific iteration pass explicitly built to be always visible, not supplementary context: `melt-status-display` and the tipping-flash (Pass 1), `dampening-display`/`intervention-feedback-display` (Pass 3's specific fix for the "silent number with no felt consequence" risk), `acceleration-display` (Milestone 4's "visible acceleration" requirement), and `trajectory-display` (Milestone 5's hope-angle payoff) are each the direct subject of a design pass that wanted exactly this always-on visibility — collapsing any of them behind a disclosure would undo that design intent, not just tidy the screen. The five inline `.info-toggle` "i" bubbles already interspersed through the section are the existing collapsed/supplementary layer; the stat lines themselves aren't candidates for a second layer of collapsing on top of that. The one line that reads as genuinely supplementary, `personal-best-display`, is a single line — not enough density on its own to justify a `<details>` wrapper.

Region B/Region C's comparison cards are dense (a mini-graph plus six stat lines plus investment/preset buttons plus a label input, times two), but Pass 2's own design note calls for exactly this: "the divergence between regions is the dominant visual read of the screen" — this section is supposed to be visually heavy, since side-by-side comparison is the whole point of the addition. Region D (the worst-case comparison) is already collapsed behind `#worst-case-toggle-button`/`#worst-case-panel`, so the site's disclosure pattern is already applied exactly where it fits.

**Conclusion: no crowding problem found that isn't either intentional (region comparison) or already addressed by the existing `.info-toggle` layer.** No `index.html`/`style.css`/`game.py` change made. Full pytest suite (123 tests, unchanged) stays green since nothing was touched.

## Tech notes

- Python/Pyodide, per root conventions.
- The feedback-loop math (melt rate feeding back into warming rate) is the trickiest logic in this set — isolate it in its own well-tested function early, since everything else in the game depends on getting this right and legible.
- Space-theme visual pass (Sep 2026): adopted the site-wide starfield/nebula background (`shared/space-bg.css`) and SOL's glass-panel language — `#game`, `.section`, `.region-card`, `.context-blurb` moved from flat solid backgrounds to translucent gradient + backdrop-blur + violet-tinted borders; `button.secondary`/`button.primary` moved from flat fills to two-stop gradients with a glossy inset highlight and an added `:hover` brighten (on top of the existing `:active` darken); `.meter-fill--temperature` gained a matching glow via `box-shadow` only. `game.py` was not touched — CSS/HTML only. Deliberately left alone: `.melt-status--active`'s red, `.mini-temp-line`'s stroke color, and both the `tipping-point-flash`/`intervention-flash` keyframes (red tipping cue and green dampening cue) — these are meaningful game-state/feedback colors and animations, not chrome, so only their surrounding panels were restyled. `shared/info-page.css` also left untouched (shared across all 8 climate-quartet games, out of this game's scope). Full pytest suite (110 tests) green before and after.

## Hidden-panel display bug fix (2026-09-21)

Found during a site-wide sweep after Aftermath's own Z12/panel-hiding
fixes surfaced the same pattern elsewhere: the changelog panel (`.changelog-panel`) set `display:
grid` as a plain class rule with no `[hidden]` override. Author-origin
CSS always beats the browser's own `[hidden] { display: none }` UA rule
regardless of specificity, so once that class applied, the panel stayed
visible as an empty box before its first open, and stayed visible with
its last-rendered content forever after being toggled closed. Fixed by
adding a `.<class>[hidden] { display: none; }` override right after each
affected rule, the same pattern SOL/Trade Empire/Continuum's own
achievements CSS already used correctly. CSS-only; no Python change
needed. Full test suite green, unaffected (pure CSS change).

## Exponential-slowdown bug fix (2026-09-21)

Found by the Z25 save-payload audit while measuring a long simulated
session, then confirmed directly: `_auto_play_worst_case_region()` spent
Region D's funds on Output one unit at a time, via `while region_d.invest
("output"): pass`. Region D's whole premise is neglect — every round's
income (`capacity["output"] * OUTPUT_INCOME_PER_UNIT`) gets reinvested
straight back into more output at a flat per-unit cost, which compounds
capacity by roughly 30% every round. That exponential growth in Region
D's capacity is the intended "look how much worse doing nothing gets"
story — but spending it down one `invest()` call at a time meant the
loop's iteration count grew exponentially with round count too, not just
the number it was simulating. A real session's Advance Round click could
balloon to multiple seconds by round 50-60 and keep climbing from there.

**Fix:** compute the affordable unit count directly (`funds // cost`) and
apply it in one step, instead of looping. Produces the exact same
end state `invest()` would have one unit at a time (same flat per-unit
cost, no partial-unit spend) — verified in `tests/test_worst_case_perf.py`
against a hand-computed expected outcome, plus a regression guard timing
400 simulated rounds (was minutes and climbing; now ~2ms). 152 -> 156
tests, flake8 clean.

## Working conventions

- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag thaw-milestone-0N`.
- Update the milestone table Status as work happens.

## Round-2 build notes (2026-09-20)

Done (planning/TODO.md "Per-game: Thaw"): G2 (Region A flavor subtitle), G4 (worst-case toggle tooltip), G6 (labelled melt-threshold gridline), G8 (warning icon on critical tier via CSS), G10 (combined three-region next-round tooltip with projections), G12 (one-time pre-emptive dampening callout), G14 (preset purchase previews in hover tooltips, computed on a scratch region), G16 (shape-coded trend arrows), G18 (tier icons in intervention message), G19 (collapsible scientist's log, capped at 40, persisted), G20 (tooltip + info toggle on the +15 milestone), G22 (personal best now spans A/B/C and records the region), G24 (acceleration pulse on entering critical), G26 (strategy-label placeholder example), G28 (rounds-since-tipping-event counter), G30 (first-reveal note for Region D). New state: per-region `just_became_critical`, `rounds_since_tipping_event`, `tipping_events`, `just_preempted_melt`; top-level `worst_case_intro_seen`, `science_log` (all default safely for old saves). Tests: `tests/test_round2_items.py`, 137 total.
Left: G3, G5, G7, G9, G13, G15, G17, G21, G23, G27, G29 (larger mechanics). G11 built later — see its own note below.

## G11 — community "average acceleration factor" comparison (2026-09-21)

`planning/TODO.md`'s Per-game: Thaw section: "G11: A community 'average
acceleration factor' comparison, reinforcing the hope-angle message that
intervention is common and effective *(needs Z1)*." Z1's shared
aggregate-stats backend (`app/stats.py`, `app/main.py`) is built and
deployed; this pass also registered `region.average_acceleration_factor`
in its `STATS_FIELDS` whitelist for `"thaw"` (previously only
`round_number`/`funds`/`temperature` were exposed).

Built byte-for-byte the same optional-hook architecture as Grid's own
C15 (`_request_comparison()`/`window.gridCompare`, the reference
integration for this feature in this hub): `game.py`'s
`_request_community_comparison()` does a lazy, guarded `from js import
window` (no-op under pytest) and calls `window.thawCompare(accel)` if
that hook exists; `index.html`'s own inline `<script>` defines the hook,
fetches `GET /stats/games/thaw/percentile?field=region.average_
acceleration_factor&value=<x>`, and fills `#community-compare-display`
with a sentence — or leaves the fallback text in place on any error,
unreachable backend, or the endpoint's own `suppressed` flag.

**Metric: a new `RegionState.average_acceleration_factor`**, a lifetime
running mean of `acceleration_factor()` across every round played,
updated incrementally each `advance_round()` via Welford's mean formula
(`_record_acceleration_sample()`) rather than a second unbounded history
list the way `temperature_history` already tracks the raw trajectory.
Region A only, matching this game's own established convention (Pass 3's
note already scoped the primary intervention lever to Region A, not the
B/C comparison regions or D's auto-played worst case). Rides `get_state()`/
`load_state()` as a plain field (`acceleration_samples` alongside it, so
the running mean can keep being updated correctly after a load), safe-
defaulting for older saves that predate this field.

**Wording — the real judgment call this item asked for.** G11's own
framing is explicit that this should reinforce the hope angle ("intervention
is common and effective"), not just report a bare percentile the way
Grid's C15 does. `index.html`'s hook branches on which side of the
community average the player falls: beating most other players' rate
("your warming has accelerated less than N% of them — real proof that
intervention slows the slope, and most players are managing to slow it
at least some too") and *not* beating most of them are both phrased as
evidence intervention works, never as a scolding "you're doing worse"
message — the second branch reads as "look how much further this can
still go," using the very fact that other players did better as proof the
lever itself is real and available, not a comparison to feel bad about.

Tests: `tests/test_community_compare.py` (14 new, Thaw 137 -> 151) —
covers the running-average calculation itself (Welford update across
several rounds, save/load round-trip, old-save default), the panel
toggle/fallback text, the hook firing with the right value, safe no-op
without a hook, and re-asking on every render while the panel stays open
(mirrors Grid's own C15 coverage shape). flake8 clean.

Verified live against the shared `hub-dev-server`: the panel opens,
shows the fallback text, and `window.thawCompare` is defined and
callable with zero code-level console errors. The actual round-trip to
the deployed production endpoint could not be exercised from this
sandboxed browser pane — external fetches to that host fail at the
network layer here regardless of game code, the same environment
limitation this session's Herd F7 build note documents in more detail.
Once a production deploy picks up the `app/stats.py` whitelist change,
this starts showing real percentiles with zero further code changes.

- 2026-09-21: G2 -- `best_region_message()` now names the winning region's preserve/monitor/output mix.

## G5 — concrete years-per-round calibration (2026-09-21)

`planning/TODO.md`'s completion audit (V-E-2) found G5's original ask —
a concrete "each round ≈ X years of real-world warming" line — was never
actually built; only the vague info-toggle wording ("stylized several
years") existed. User's call when asked: "may as well design a real
number behind it, you pick what makes the most sense."

**The math:** `BASE_TEMP_RISE_PER_ROUND = 1.0` (this game's fixed
per-round background rise, displayed to the player as `+1.0°`). NOAA
Climate.gov ([Climate Change: Global Temperature](https://www.climate.gov/news-features/understanding-climate/climate-change-global-temperature))
states the recent-decades rate as "0.36°F (0.20°C) per decade" since
1982 — i.e. 0.02°C/year. Dividing the fixed per-round rise by that
real-world annual rate: `1.0 / 0.02 = 50` real-world years per round.
Used the recent-decades rate rather than the long-run since-1850 average
(NOAA's own "0.06°C/decade" figure) because it's the pace the game's own
existing sentence already frames as "today's" — the long-run figure would
roughly triple the years-per-round number and undersell how much faster
warming has gotten.

**Change:** `index.html`'s warming-rate info-toggle (`#rise-rate-display`'s
`.info-toggle`) now states this concretely — "At today's warming pace
(NOAA: about 0.20°C per decade since 1982, i.e. 0.02°C/year), this
game's fixed +1.0°/round works out to roughly 50 years of real-world
warming compressed into one round" — replacing the old "several years"
hand-wave, while keeping the original 1.1°C-over-150-years historical
anchor sentence and the stylization/"not a literal calendar unit"
caveat. `index.html`-only: confirmed no `game.py` logic or test reads
this string, and every other `.info-toggle` disclosure in this game
(melt threshold, dampening, etc.) is likewise static prose in `index.html`
rather than Python-rendered, so this stayed consistent with that existing
pattern rather than becoming a computed value in `game.py`. `changelog.json`
got a matching entry. Full pytest suite (156 tests, unchanged — no logic
touched) stayed green; verified live via the shared `hub-dev-server`, the
new text renders correctly with zero console errors.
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

**Real bug found and fixed:** `.region-strategy-label-input` (a plain
`<input>` with no CSS width of its own) fell back to the browser's default
intrinsic size (~20 characters), which — unlike every other child of its
flex-item `.region-card` — doesn't shrink with its container. At 320px
that pushed the card (and the page, by a few px) past the viewport edge.
Fixed by sizing it to its own container (`width: 100%; max-width: 100%;
box-sizing: border-box`) instead of relying on the browser default.

No other overflow found at 320px. `flake8`/tests unaffected (pure CSS).

## Difficulty-aware achievements audit (Z27, site-wide goal)

Checked `game.py` for a difficulty/hard-mode toggle. The only candidate
that came up in an initial grep was `worst_case_region_revealed`
(Region D, the "what if nobody intervened" comparison) — read its own
comment and implementation directly: it's a pure visibility reveal for a
counterfactual comparison panel (and doubles as the tracked state for the
`worst_case_witnessed` achievement itself), not a toggle that changes any
numeric constant, multiplier, or game-balance behavior anywhere. **Thaw
has no player-facing difficulty/hard-mode toggle — not applicable.** No
code touched.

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
`localStorage["whats-new-seen:thaw"]` (the date string of the newest
entry already shown) and lists just the new ones, not the whole log. A
first-ever visit silently marks the current changelog as seen rather
than dumping the full history on a brand-new player. Reuses the same
`window.CHANGELOG_JSON` global this game's own changelog panel already
fetches -- no second network request. One `<script
src="../../shared/whats-new-banner.js" data-game-id="thaw">` include,
added right after `shared/last-played.js`'s own include. See root
`CLAUDE.md`'s Working notes for the full write-up -- shared
infrastructure, documented once there rather than duplicated across all
12 games' own files.

## Narrative log migrated to shared component (Z11, site-wide goal)

G19's scientist's log (`science_log`, capped at `SCIENCE_LOG_MAX = 40`) now
delegates its append-and-cap bookkeeping to a new `shared/narrative_log.py`
module, generalized from Continuum's own "Chronicle" log pattern (that
game's `log.py` is the reference integration; this is the second). Only
the cap/append logic moved -- `_record_round_events()` still appends each
event's own `{"region", "round", "text"}` dict directly, then calls
`narrative_log.cap_entries(science_log, SCIENCE_LOG_MAX)` once after the
loop, matching this game's own pre-migration behavior exactly (a single
unconditional trim per round regardless of how many regions had something
happen that round, not a trim-per-append -- an early attempt to call the
shared module's own `add_entry()` per event inside the loop changed this
behavior in a test-caught regression, since it only trims on the calls
that actually appended something). `science_log_html()`'s own rendering
(an HTML-string builder feeding a `<ol>`/`<li>` list inside a `<details>`
disclosure) was deliberately left as-is rather than forced onto the
shared module's DOM-based `render()` -- a different, already-shipped,
already-tested markup shape with no real duplication left to extract once
the cap/append logic moved out. `index.html`'s boot script fetches
`shared/narrative_log.py` the same way it already fetches
`shared/info_page.py`. All 156 tests pass unchanged in substance; `flake8`
clean. Verified live: advancing rounds until melt started still produced
the correct three-region log entries, rendered in the same `<li>` markup
as before, with zero console errors.

## Keyboard-shortcut convention: ?/Esc (Z4, site-wide goal)

Wired via the new shared `shared/keyboard-shortcuts.js` -- one script
include plus one `KeyboardShortcuts.init({panels: [...]})` call at the
end of `index.html`, listing this game's real toggle-button + hidden-
panel pairs: How to Play, Achievements, What's New, Community Compare,
Settings, the Info Page, and the Worst-Case Region reveal
(`worst-case-toggle-button`/`worst-case-panel`). `?` opens a small
floating shortcuts-help overlay; `Esc` closes it and clicks the toggle
button of whichever listed panel is currently open, reusing each panel's
own open/close logic.

## Region rescue (G21, 2026-09-26)

A last-resort lever for a region that has tipped into the critical tier (melting with acceleration at or above 2x). Once per region, ever, the player can pay `RESCUE_COST` (200 funds) for `RESCUE_DURATION_ROUNDS` (5) rounds of extra feedback dampening (`RESCUE_DAMPENING_BONUS` 0.5, capped at `RESCUE_MAX_DAMPENING` 0.95, which deliberately exceeds the normal 0.85 investment cap). It buys breathing room, not a fix: when it lapses only real preserve/monitor investment holds the loop, and the region can read as critical again.

- `RegionState.effective_dampening_fraction()` (investment plus any active rescue) is what `feedback_bonus()` uses. `feedback_dampening_fraction()` stays investment-only on purpose, so the dampening achievements, the Dampening readout and `dampening_at_melt_start` can't be inflated by a temporary emergency boost.
- The rescue lowers the acceleration reading, so `is_critical()` goes false while it runs; the status line handles that by checking "rescue active" first. Re-entering critical after it lapses counts as another tipping event, which is the honest reading.
- UI: an "Emergency rescue" button and status line in Region A, B and C (Region D is auto-played and has none). The button is shown only while the region is critical and the rescue unspent, and disabled until funds cover the cost; the status line is hidden on a stable region.
- Save: `rescue_used` and `rescue_rounds_left` are written only once a rescue has been used (older saves and untouched regions are byte-identical), and validated on load (a bool, an int in 0..5, never a bool-as-int; an active countdown implies used).
- 156 -> 172 tests (`tests/test_region_rescue.py`); verified live: the button appears disabled or enabled by funds, a click spends 200 and the warming rate drops from 1.85 to 1.52 then counts down, zero console errors.

## Starting policy stance (G13, 2026-09-26)

An optional, once-only framing for Region A, chosen before round 1 (and before anything is invested): Growth-led (+100 starting funds), Balanced (+40 funds, +3% dampening) or Mitigation-led (+6% dampening). Deliberately modest and roughly value-equivalent, so no stance is clearly best ("subtly weighting starting dampening"). Region B/C already express strategies through presets and Region D is the unmanaged baseline, so only Region A gets one.

- `POLICY_STANCES` holds the table; `RegionState.policy_stance` (key or None) and `policy_dampening` (derived from the key) add into `feedback_dampening_fraction()` and so obey `MAX_FEEDBACK_DAMPENING`.
- A stance is not an investment: it doesn't earn `first_intervention`, and the pre-emptive-investment callout now requires real preserve/monitor capacity (it used to key off any nonzero dampening). With nothing invested, `intervention_feedback_message()` says the head start comes from the policy stance.
- Save: only the key is written (and only when set); the dampening is re-derived on load, and an unknown or wrong-typed key loads as no stance. Locked once round 1 passes or anything is invested.
- 172 -> 187 tests (`tests/test_policy_stance.py`); verified live, zero console errors.

## Permafrost restoration (G15, 2026-09-26)

The late-game payoff for a region whose feedback loop is contained. A melting region that holds its acceleration at or under `RESTORATION_MAX_ACCELERATION` (1.3x) for `RESTORATION_STREAK_ROUNDS` (3) consecutive rounds starts restoration: each round, every Preservation unit pulls back `RESTORATION_PER_PRESERVE_UNIT` (0.05) degrees of melt-driven warming, up to `RESTORATION_MAX_PER_ROUND` (0.5), and never below the melt threshold. It removes real accumulated temperature but can't outrun the fixed background rise, so it slows the climb rather than reversing it (which fits "reverses some melt", and keeps the game's "background warming is outside your control" rule intact).

- The streak is judged on `_investment_acceleration_factor()` (investment dampening only), so a temporary emergency rescue never counts as "stabilized". Losing control (acceleration back above 1.3x) resets the streak; restored degrees stay counted.
- Stats: `stabilized_rounds` and `restored_total`; a per-region status line ("Restoration under way / paused, N degrees pulled back") appears only once relevant, and the first restoring round is logged in the scientist's log.
- Save: both fields written only when nonzero; validated on load (int in range, finite non-negative float, never a bool). 187 -> 202 tests (`tests/test_restoration.py`); verified live, zero console errors.

## Thaw forecast mini-game (G27, 2026-09-26)

Before advancing, the player may lock in a guess of Region A's temperature after the coming round; on Advance it is scored against the real figure (within `FORECAST_TOLERANCE`, 0.2 degrees, is a hit) and the guess clears. The reward is purely cosmetic: a running record and a title (Apprentice, Seasoned at 5+ forecasts and 50%, Master at 10+ and 75%). Nothing in any mechanic reads it. The game is deterministic, so a careful player can hit every forecast from the displayed warming rate, which is deliberate: the mini-game exists to make that number worth reading (restoration and rescue make the arithmetic less obvious).

- Module-level `forecast_guess`/`forecast_total`/`forecast_hits`/`forecast_last`; `lock_forecast()` rejects blank, non-numeric, non-finite and out-of-range (-100..1000) input; `resolve_forecast()` runs right after Region A advances.
- Save: a `forecast` dict (`total`, `hits`) written only once one has been scored, validated on load (non-negative ints, hits never above total, bools rejected); the locked guess and last result are per-session and reset on load.
- 202 -> 216 tests (`tests/test_forecast.py`); verified live, zero console errors.

## Global vs. regional framing toggle (G29, 2026-09-26)

One button (`framing-toggle-button`) flips a summary line between two readings of the same numbers: "regional" (default) reads Region A as the player's own choices (its temperature and degrees saved), "global" reads Regions A-C together as one planet (average warming, how many of the three are melting, average degrees saved). Presentation only: nothing in any mechanic reads `framing`, and Region D (the unmanaged what-if) is never part of either summary. Only the non-default framing is saved; a wrong-typed or unknown value loads as "regional". 216 -> 226 tests (`tests/test_framing.py`); verified live, zero console errors.

## Climate archive (G23, 2026-09-26)

A "Climate archive" panel (toggle under the personal-best line) with one row per player-managed region (A/B/C): the most degrees saved versus no action, the furthest round reached and the highest dampening built, across every session on this device. It generalises the single overall personal best (G19/G22) to a per-region, three-stat record. Stored in `localStorage` (`thaw_climate_archive_v1`), deliberately not part of `get_state()` or the save code (it is a per-browser record, the same distinction the personal best draws), and only written when a record is actually beaten. Every stored value is cleaned field by field on read (`_clean_archive_entry()`): non-finite, negative, wrong-typed or out-of-range values fall back to that field's default, and malformed JSON or a non-object loads as a blank archive. Region D (the unmanaged what-if) has no entry. 226 -> 237 tests (`tests/test_climate_archive.py`, with a fake `localStorage`); verified live: records written, then read back after a reload into a fresh round-1 game.

## "Four regions, one story" (G17, 2026-09-26)

A light narrative thread across the four regions without merging their mechanics: a collapsed "Four regions, one story" disclosure showing one shared research station. Every Monitoring & Response unit funded in Regions A, B or C adds to a common pool of observations (`shared_research_units()`); at 3, 8 and 15 units a new chapter appears (`SHARED_RESEARCH_CHAPTERS`), and the last one writes Region D in as the unfunded control every paper cites. It is derived entirely from live capacity, so it has no state and nothing to save, and it never feeds back into any region (verified by test), so the four stay independent. 237 -> 247 tests (`tests/test_shared_research.py`); verified live (3 monitors unlocked Chapter 1), zero console errors.

## Permafrost carbon bank (G3, 2026-09-26)

A shared bank that turns sustained good play in one region into a push in another. After each Advance Round, every one of Regions A-C that has at least one Preservation unit and holds acceleration (on investment dampening alone, so a temporary rescue can't farm it) at or under `CARBON_BANK_MAX_ACCELERATION` (1.2x) banks one credit, up to `CARBON_BANK_CAP` (50). `CARBON_CREDITS_PER_GRANT` (10) credits can be spent, via one button per region, on a one-time `CARBON_GRANT_FUNDS` (+120) grant to that region only. Region D never earns or receives. Save: `carbon_bank` written only when above zero, validated on load (int 0..cap, bools rejected). 247 -> 262 tests (`tests/test_carbon_bank.py`); verified live (10 rounds banked 10 credits, spending gave Region B +120), zero console errors.

## Tipping cascade (G5, 2026-09-26)

When Region A or Region B starts melting, there is a `CASCADE_CHANCE` (25%) chance the shock spreads down the chain (A to B, B to C) as a one-time `CASCADE_BUMP` (0.5 degrees). The game has no random source (every round is reproducible), so the chance is a fixed pseudo-random roll from the round and source region (`cascade_roll()`): a given run always cascades the same way, but a player can't predict or reroll it. The bump is added to the receiving region's temperature, its counterfactual and its latest history point, because no intervention could have prevented it, so "degrees saved" is unchanged. The chain is deliberately one-way and never reaches Region A or Region D, which keeps Region D numerically identical to Region A's counterfactual (tested). Only the round a source first melts can cascade, and the hit is logged in the scientist's log. Nothing new is saved (the effect lives in the saved temperatures). One existing test (`test_regions_diverge_with_different_strategies`) had a thin margin that a cascade could flip, so it now invests eight Preservation units instead of three. 262 -> 274 tests (`tests/test_tipping_cascade.py`); verified live with the chance forced on, zero console errors.

## Climate Scientist: real methane data (G7, 2026-09-26)

An optional "deeper data view" alongside the in-game graph, per the TODO item's own wording -- shown near it, not overlaid onto it, since Thaw's rounds have no real calendar-time axis to align against a real dataset without implying false precision. A new toggle+panel (same hidden-until-opened idiom as the achievements/community-compare panels) shows the real annual growth rate of global atmospheric methane, 1984-2025, sourced from NOAA's Global Monitoring Laboratory (`https://gml.noaa.gov/ccgg/trends_ch4/`, live-checked 2026-09-26 rather than recalled from memory -- the page's own table was read directly). This is deliberately the TOTAL real-world growth rate from every source combined, not a permafrost-only figure, and the panel says so in plain language rather than implying the real curve is what this game's own feedback-loop mechanic specifically models -- Thaw's mechanic is a simplified stand-in for one piece of a larger real picture. `real_methane_growth_chart_svg()` is a bigger, labeled sibling of the existing `mini_temp_graph_svg()` (year tick labels, a dashed 1984-2013 baseline average so the real 2020-2022 acceleration -- the three highest annual increases on record -- reads clearly against its own historical range).

A real bug caught live, not just in the fake-DOM suite: the first/last year tick's `text-anchor: middle` (set via a CSS class, matching every other tick) put half the label outside the chart's own edge. Fixed by anchoring only those two ticks inward (`start`/`end`) via an inline `style` attribute, which is the one thing in SVG that reliably beats a class rule -- a plain `text-anchor` presentation attribute would have lost to the CSS class and changed nothing, which is why the fix uses `style=` rather than the more obvious-looking attribute. 274 -> 282 tests (`tests/test_climate_scientist.py`, including a dedicated regression test for the edge-anchor fix). `flake8` clean. Verified live via a standalone local server (the shared `hub-dev-server` port was already held by another session): the panel opens with the real framing text, the chart renders with the correct color/line/baseline/tick styling (confirmed after the usual stale-CSS-cache workaround this hub's dev setup needs), and the source link is a real, correct, live NOAA URL. Zero console errors beyond the pre-existing, unrelated ServiceWorker quirk.

## Long game (G9, 2026-09-26)
Module-level `long_game` flag (all four regions, saved as `long_game: true` only when on, strict `is True` on load). `warming_scale()` (`LONG_GAME_WARMING_SCALE` 0.4) scales the background rise, the melt feedback bonus, the counterfactual's rate and the restoration pull-back; `output_income_per_unit()` (`LONG_GAME_INCOME_SCALE` 0.6) scales income, so a longer game is also gentler per degree. `acceleration_factor()` and `_investment_acceleration_factor()` divide by the scaled base so the '1.0x = steady' semantics and the restoration threshold are unchanged. Toggle only while every region is at round 1 (`can_toggle_long_game()`). Round-count achievements (e.g. long_haul) become easier in this mode; that is accepted. Tests: `tests/test_long_game.py` (8).

## Desktop boot (PC version, 2026-10-07)

`games/thaw/pc.html` is the Desktop boot: the same game over the same `game.py` and saves (same `game_id`), laid out for wide windows. **Never edit it by hand**: it is generated from `index.html` plus `pc-config.json` by `scripts/generate-pc-pages.py`. Per-game files: `pc-config.json` (what moves where), `pc.css` (layout, all under the pc layout), `pc.js` (`window.THAW_PC_TUTORIAL_STEPS`, which `index.html` uses when present, plus a small Escape fix for the `?` list). `index.html` gained only the `layout-pref.js` tag and the `THAW_PC_TUTORIAL_STEPS ||` fallback. `game.py` is untouched.

- **Layout.** No page scroll. Top bar: back link, title, three icon buttons (Achievements, Climate Scientist, Settings) and the Menu (Esc). Under it chips mirroring the original lines (round, funds, global temperature, and the temperatures of Region B and Region C), which keep updating by id. Stage: the permafrost scene as a banner, Region A's status block (melt status, dampening, acceleration, trajectory, rescue button, graph) on the left and the Region B / C comparison cards on the right, each column scrolling on its own if the window is short; then the hotkey hint bar. Right column (scrolls on its own): Advance Round (pinned at the top), the three investment rows, the carbon bank, the forecast mini-game and the starting policy stance. The mini graphs are SVGs with a `viewBox` and a fixed 32px CSS height, so `pc.css` sets their height to auto (capped) and they scale with their column; the Climate Scientist chart scales with its window.
- **Windows from the Menu.** Climate archive and scientist's log (personal best, archive, log), Four regions one story, Region D (the worst case; its own reveal button inside the window), Long game and framing options, About Thaw (tagline and context), Feedback, plus How to Play, What's New, Community Comparison, Settings, Achievements, Climate Scientist and The Real Story. The Menu also holds the tutorial.
- **Notifications.** `notify` points at `#science-log-list`, so new scientist's-log entries (a region starts melting, a tipping cascade, restoration begins) pop up over the stage for a few seconds; the list is re-rendered every round, but the shell only announces text it has not seen.
- **Hotkeys.** Only `?` (shortcuts list) and Esc are real in Thaw, so those are the only hints.
- **Layout notes.** `pc.css` clears the ad-bar body padding, moves the floating theme pill to the top-right corner, hides the scene banner and the region flavour lines at 780px tall or less and shrinks the side column at 1280px wide or less. It also gives the shell's notification card a light-theme background (the shell's own rule leaves it dark under dark text in the light theme).
- **Known limits.** At 1024x700 both stage columns scroll inside themselves (the Region B / C cards are tall); the `?` overlay is the shared one, not a shell window; Region D needs two clicks (Menu entry, then its reveal button); scripted play only (about 25 rounds in the Desktop layout, dark and light), no full human playthrough.

## Round-3 batch (2026-10-07: GG-5, GG-13, GG-20, GG-27, GG-28, G-4, G-10, G-24, G-26)

Built from the "GG + G. Thaw" section of `planning/TODO.md`. Tests: `tests/test_round3_items.py` (54), 290 -> 344 in the Thaw suite. New element ids are in `tests/conftest.py`'s `ELEMENT_IDS`; `pc-config.json` puts `#routing` in the side column and `#highlights-details` in the archive window; `pc.html` was regenerated.

- **GG-5 Resource routing.** `route_funds(src, dst)` moves `ROUTING_CONVOY_FUNDS` (50) from one of A/B/C to another; the receiver gets `1 - ROUTING_TAX` (20% tax, so 40). Nothing random, Region D never takes part. Visible stat: convoys sent and funds lost to tax. UI: two selects and a button in `#routing` (side column on Desktop). Saved as `routing {convoys, tax_lost}` only once a convoy has been sent, validated on load.
- **GG-27 Perfect-balance bonus.** After each Advance Round, if all three of A-C are melting and within `BALANCE_TOLERANCE` (1.0 degree), each gets `BALANCE_BONUS_FUNDS` (20), the region comparison card pulses (`balance-pulse`, off under reduced motion) and a scientist's-log line (region label `ABC`) is written. Gated on melting because before melt all three regions climb at the same rate whatever the player does. Three regions run the same strategy trivially qualify; that is accepted, the bonus is small. Saved as `balance_bonuses` when above zero. The log loader now keeps up to 3 characters of a region label.
- **GG-13 Ice Age medal.** Region A, `ICE_AGE_TIERS` 5/10/15 (Frost, Glacier, Ice Age) on `rounds_since_tipping_event` (a tipping event is melt starting or the critical tier, as in G28). The TODO wording was "below the melt threshold", which cannot reach 15 in a normal game (the background rise is fixed), so the streak counts rounds without a tipping event instead. `RegionState.best_stable_streak` is saved when above zero.
- **GG-20 Phew.** `RegionState.projected_next_acceleration()`; a preserve/monitor investment (or a rescue) that takes the projected next-round acceleration from at least the critical tier to under it sets the one-tick `just_pulled_back` flag, shown as `#phew-callout` naming the region. Melt itself can never be pulled back (below the threshold there is no feedback bonus to dampen), so only the critical tier is covered. Transient, never saved.
- **GG-28 Highlights recap.** `highlights_lines()` builds three lines (when each region tipped, recovery via restoration or rescue, degrees saved plus the best region) from the regions' own records, so it stays right after the 40-entry log has scrolled; a "Copy recap" button uses `navigator.clipboard` (lazy `from js import navigator`, falls back to a message). Lives under the scientist's log (so in the archive window on Desktop).
- **G-4 Explain this number.** `rate_breakdown(region)` splits the warming rate into the background rise, the raw methane feedback and what Preservation, Monitoring, the policy stance and a rescue each take off (the investment dampening is split in proportion to the uncapped contributions); rendered as a stacked bar (shape cue only) plus numeric rows in a `<details id="rate-inspector">` with a region select (A/B/C). Read-only.
- **G-24 Acceleration sparkline.** `RegionState.acceleration_history` (last `ACCEL_HISTORY_MAX` 30 readings, saved when non-empty and validated on load) drawn as a stretched SVG under the acceleration meter with a dashed 1.0x baseline.
- **G-10 (partial: aria-live, graph summaries, focus rings).** `#sr-announcer` (visually hidden, `role="status"`, `aria-live="polite"`) is written each Advance Round with the round, each region's temperature and status, tipping/critical events and the balance bonus; every mini-graph SVG (A-D) carries `role="img"` and a one-sentence `aria-label`; all controls get a visible `:focus-visible` ring. Not done: a full keyboard-only play-through audit.
- **G-26 Lite mode.** Unified with the site-wide lite mode (Z-31): the Settings checkbox now drives `NoyvjLite` from `shared/lite-mode.js` (`lite-mode` in localStorage, `data-lite` on `<html>`, synced to the account, also on the hub's Settings page), and "Reset to Default" turns it off. The old `thaw-lite-mode` key is migrated once. The shared `shared/lite-mode.css` removes backdrop blur, animations, transitions and moving backgrounds; Thaw's own CSS keeps only the frost-dust rule.
- Verified live (Classic 360px, Desktop 1440x900 and 1024x700, dark and light): convoy moved 50 to 40 with the tax counted, four balance bonuses fired over 13 rounds with the log toast shown, the phew callout fired on a forced critical projection, the inspector and recap render, lite mode switches the blur off, zero console errors, no page scroll on Desktop.

- **Oct 8 wiring (Z-20, Z-27, Y-7, Y-8, Y-29):** `share_result()` in `game.py` returns the Copy result figures as JSON (rounds, regions tipped, degrees saved); the shared `NoyvjCopyResult` button is mounted in the Highlights recap (`#result-copy`, reads Python through `window.pyodide.globals.get("share_result")`). `shared/achievement-share.js` adds Share to earned achievement cards. The Open Graph block and JSON-LD sit in `<head>` before the shared includes; a `#credits-link` anchor sits above the ad bar (in the Desktop Help menu via `pc-config.json`). Tests: `tests/test_wiring_oct8.py`.

## Oct 8 batch: Hold the Line and its records (GG-2, GG-24, GG-21, G-1, G-2, G-13, G-14, G-15, GG-25)

Tests: `tests/test_hold_the_line.py` (63), 357 -> 420 in the Thaw suite. New ids are in `tests/conftest.py`'s `ELEMENT_IDS`; `pc-config.json` puts `#hold-line` in the Game options window and `#field-notes-details` in the archive window (`pc.html` regenerated through a scratch script calling `build("thaw", cfg)`).

- **GG-2 Hold the Line (the first thing in Thaw with a run end).** A mode switched on in the Game options before round 1 (`hold_the_line`, never together with the long game; the toggle locks once round 1 is played). Keep at least `HOLD_LINE_MIN_UNTIPPED` (2) of Regions A-C out of the critical tier ("tipped" here means critical, because every region melts at about round 10 whatever you do). Every `HOLD_LINE_ESCALATION_EVERY` (5) rounds an escalation event (`HOLD_LINE_EVENTS`, a fixed cycle of stylised events: Heat dome, Boreal wildfire season, ...; no luck, no real-world numbers claimed) adds `HOLD_LINE_ESCALATION_STEP` (0.2) to every round's background rise and lowers the ceiling on investment dampening by `HOLD_LINE_CAP_EROSION` (0.02, floor 0.3), so even a fully protected region eventually cannot hold. Both are pure functions of the round number (`escalation_level()`, `base_rise_per_round(round_number=None)`, `max_dampening()`); `RegionState.base_rise()` passes the region's own round, so the counterfactual and Region D face the same escalation and "degrees saved" stays fair. The run ends (`finish_run`) when two regions are critical after an Advance Round (that round does not count) or after `HOLD_LINE_MAX_ROUNDS` (100) held rounds. After the end Advance Round is disabled ("Run over") and there is deliberately no in-game reset (owner decision R24): a new run is New Game from the opening screen. Escalations and the run end go in the scientist's log (region label `ALL`), the aria-live announcer and `#escalation-callout`. **Not built: the opt-in leaderboard entry** (needs a board in `app/`, outside this game's folder) and a level-select entry (a plain toggle is used instead).
- **GG-24 Title ladder.** `RUN_TITLES` (Ice Cube ... Cryosphere Guardian) by the average `temperature_saved()` of A-C at the end; the result panel shows the title, the next title and how many degrees away it is. Escalation makes the counterfactual run away, so the saved figures are large and the bands (0/10/40/90/150/220/300) were set from the stewards' fixed plans (about 14, 150 and 260).
- **GG-21 Stewards.** Cautious Kai, Rash Rasmus and Balanced Bea each play a whole run on three fresh regions with a fixed plan (`simulate_steward()`, cached in `_steward_cache`; no rescue-by-player, convoys, carbon grants or cascades, so the scoreboard is the same for everyone). Today: Kai 33 rounds, Rasmus 30, Bea 20, doing nothing 14. Rasmus's plan is fragile on purpose (start protecting at round 14 and he survives, at 15 he does not), which is the story he tells. The result panel says how many you strictly beat.
- **G-1 Field Notes / G-2 overlay.** Each finished run writes one summary (rounds held, average saved, regions melted, average acceleration, lever mix, per-region saved, the Region A curve and Region D's no-action curve, each decimated to 60 points) into `localStorage` `thaw_field_notes_v1` (newest 30, every field cleaned on read, never part of the save code). `<details id="field-notes-details">` lists the runs, a bar chart, per-region bests and a "Compare two runs" overlay: any two runs, or a run against its own no-action curve, drawn solid and dashed with the dotted melt line, plus a readout of the final and largest gap and the first round they differ by a degree. Only runs from Hold the Line are recorded, because it is the only mode with an end.
- **G-13 Units.** Settings select (`#temp-unit-select`), Celsius/Fahrenheit/Kelvin, kept in `localStorage` `thaw_temp_unit_v1` (not in the save). Every figure in Thaw is a rise above the starting level, so Fahrenheit multiplies by 1.8 with no 32 offset and Kelvin equals Celsius; `deg(value, digits, plus)` is the one formatter (Celsius output is byte-identical to the old text). The forecast box is read in the chosen unit. The written help text in `index.html` stays in Celsius, and the Settings note says so.
- **G-14 / G-15 / GG-25 (settings.js, CSS only).** Three flags in `localStorage` (`thaw-graph-patterns`, `thaw-high-contrast`, `thaw-blindfold`) shown as `data-*` attributes on `<html>`: distinct dash patterns and end markers per region (the markers are always drawn by `mini_temp_graph_svg` and only revealed by the setting), an opaque high-contrast panel and wide-set font theme, and a blindfold mode that hides every graph (the screen-reader summaries stay). Reset to Default clears all three.
- **Skipped this batch:** GG-3 (needs the skill tree wired in), GG-7 and GG-9 (need level select / mode levels), GG-4/GG-6/GG-10/GG-11/GG-15/GG-16/GG-17/GG-22/GG-23/GG-26/GG-29/GG-30 and the rest of the G list not named above (not reached), GG-8 (a large separate mode), G-9 (needs a live-sourced unit mapping; any "Gt carbon" figure would be invented, so it should stay in game units unless the owner decides otherwise).

## Oct 11 batch (G-27, G-31, then the items listed below as they land)

Tests live in new files named after the feature (`tests/test_achievement_cards.py` and so on); the changelog test cap is now 80 entries. `tests/fakes.py` gained `setAttribute`/`getAttribute` on `FakeElement`.

- **G-27 / G-31 Achievement cards.** `update_achievements_display()` builds each card with a frost glyph (`ACHIEVEMENT_GLYPHS`, plain emoji), an "Earned:" label, and for locked cards with a numeric goal a progress line plus bar and a remaining-amount sentence (`achievement_remaining_text()`, units in `ACHIEVEMENT_UNITS`), also in the card's `title` for hover. `slow_burn`, `beat_both_regions` and `comparison_engaged` gained `ACHIEVEMENT_PROGRESS` entries; one-shot milestones deliberately get no bar. The unlock flourish (`achievement-card--new`) plays once per card per page load and is off under reduced motion, lite mode and `prefers-reduced-motion`. The cards had no CSS before; it is in the last block of `style.css`.
- **G-22 Session note.** `#session-note` (in the status block) shows `session_note_text()`: rounds left in a typical `SESSION_TARGET_ROUNDS` (20, 50 in the long game) session at about a minute a round, a "fine place to stop" line past that, a Hold the Line variant, and a "Good moment to save" nudge every `SAVE_NUDGE_EVERY` (5) rounds played. Pure presentation; nothing saved, nothing timed.
- **G-18 / G-19 Log tools and pinning.** The scientist's log has chips (`LOG_FILTERS`: all, tipping, milestone, invest, pinned), a search box (`log_query`, 60 characters, matches round, region and text), and "Copy log as text". An entry's kind is read from its text by `log_kind()` (so entries from older saves sort too); `filtered_log()` returns `(stored index, entry)` pairs. Pins live in the entry dict as `"pinned": true` (written only when set, so unpinned logs and old saves are byte-identical), at most `MAX_PINNED` (10); `_cap_science_log()` replaces every `narrative_log.cap_entries` call on the log and drops the oldest unpinned lines first. Pinned lines are repeated under the Highlights recap (`pinned_highlight_lines()`; `highlights_lines()` is still exactly three lines). Pin buttons are re-created each render, so one delegated click listener on `#science-log-list` reads `data-pin-index`. The pin glyph is CSS `content`, not text, because the Desktop notifier (`pc-config.json` `notify.list`) announces row text and a pin toggle must not look like a new entry; the "no match" row is also CSS-only for the same reason. New `invest` log lines: rescue used, carbon-bank grant spent, convoy delivered (`_log_action()`, round = the round about to be played). Filter and search are per-session (not saved).
- **G-12 Board room.** `<details id="board-room">` with a real `<table>`: `BOARD_COLUMNS` (region, temperature, acceleration, dampening, funds, rounds since tipping, best saved) plus a per-row temperature line (`tiny_line_svg()`, with a screen-reader sentence from `graph_summary_text`). `board_rows()` holds raw sortable values and display text; `sorted_board_rows()` sorts only Regions A to C (ties keep A, B, C order) and always puts Region D last, greyed, and only after it has been revealed. Headings are static buttons (`board-sort-<key>`, `aria-sort` on the `th`); a second click reverses. "Best saved" reads the Climate archive's per-region record. Sort state is per-session. Desktop: the `pc-board-panel` window (Menu, Details); `pc.js` opens `details.tool-section` inside Desktop windows once the shell has built them.
- **G-17 Focus view.** `<details id="focus-view">` with a region select (A/B/C), a full-width labelled graph (`focus_graph_svg()`: y labels in the chosen unit, first and last round, dashed +10 melt and dotted +15 milestone lines, the region's end marker), a readout list (`focus_readouts()`), and its own invest buttons (`focus-invest-<category>`) plus an emergency-rescue button (shown only while the region is critical and unspent). The buttons call the same `RegionState.invest()` / `rescue()` as the cards and re-render the whole page; they are disabled once a Hold the Line run is over. Nothing saved. Desktop: `pc-focus-panel` window (Menu, Details).
- **G-5 Forecast planner.** `<details id="planner">`: region select, three unit boxes (`_plan_int()` clamps to 0..99, text and negatives become 0), an optional "repeat every round" checkbox. `planner_projection(r, plan, repeat)` runs a scratch copy of the region (state round-trip through `_region_state_dict`/`_apply_region_state`) for `PLANNER_ROUNDS` (10) rounds and returns the temperatures plus how many planned units could not be afforded (bought in `PLAN_ORDER`: preservation, monitoring, output). The chart draws the no-change line solid and the plan dashed, with the melt line; the readout says in words how much cooler or warmer the plan ends and what it costs. Cascades, convoys and carbon grants are deliberately not modelled (the page says so). Nothing real is spent or saved (tested by comparing `get_state()` before and after). `outlook_lines()` adds "In 10 rounds with no change: A +x, B +y, C +z" to the Advance Round tooltip. Desktop: `pc-planner-panel` window.
- **GG-17 Rewind.** `on_advance_round()` stores `_undo_snapshot` (a JSON round-trip of `get_state()`) before anything changes; `undo_last_round()` loads it back through `load_state()` and charges `UNDO_COST` (40) from Region A, once per run (`undo_used`, saved as `"undo_used": true` only after use, strict-bool on load). It needs Region A to have had the cost before the round, is unavailable once a Hold the Line run is over (the field note is already written), and the snapshot is never saved (a load clears it). Interface-only choices (info panel, Region D reveal, strategy labels) are kept as they are now rather than reverting. Browser-side bests (personal best, archive) are not rewound. The forecast guess locked before the Advance is gone after a rewind. UI: `#undo` section under Advance Round (Desktop side column).
- **G-3 Round replay.** `<details id="replay">`: a range slider over the rounds Region A has recorded (`replay_rounds()` = `len(temperature_history)`; round r is `history[r-1]`), first/back/forward/last buttons (the slider itself is arrow-key accessible), a three-line chart with a cursor and a triangle at each round that has a log entry (`replay_chart_svg()`), per-region readouts at that round (temperature, change that round, stable/melting by the +10 threshold) and the log lines for exactly that round. Region D joins the readouts once revealed. The slider follows the latest round until the player moves it back (`replay_follow`). Read-only (tested via `get_state()` equality); the log only holds its newest 40 lines plus pins, so older rounds have no marker. Desktop: `pc-replay-panel` window.
- **GG-26 Headline ticker.** `#headline-ticker` (in the status block, right under the session note) shows one fictional line from `HEADLINES`, labelled "The Tundra Tattler (fiction)". `headline_mood()` reads the three managed regions (start, critical, restoring, melting, shield at 30% dampening in any region, else calm); the line is `lines[(round_number - 1) % len]`, so it is deterministic, derived on every render and never saved. Even the critical lines point at something to do (tested), to keep Thaw's hope angle. The selector is in the Story switch's `data-story-selectors`, so turning Story off hides it.
- **G-28 Glossary.** `GLOSSARY` (ten terms: key, term, one-line definition with `{melt}` filled in by `deg()` so it follows the unit setting) renders a "Key terms" strip of four underlined buttons with CSS-only pop-ups (`.gloss-wrap:hover/:focus-within .gloss-pop`, `role="tooltip"`, `aria-describedby`) in the status block, and the full list in `<details id="glossary-details">` (Desktop: inside the About window). The first four definitions are repeated word for word in the "Key terms" step of the How to Play walkthrough (`index.html` and `pc.js`, which is where `shared/tutorial.js` takes How to Play from); a test keeps them in step. No real-world figure is claimed in any definition.
- **G-29 Corrupt-save recovery.** `load_state()` first runs `sanitize_save(data)`: every region field (`_REGION_RULES`, with `_field_ok` kinds int/num/bool/str/list/dict and ranges, integral floats accepted) and every top-level key (`_TOP_RULES`) that is present but unreadable is dropped from a copy (the original is never mutated), so the game keeps its own live value for it, and `load_problems` records a human name ("Region A funds"). `#load-notice` (in the Desktop side column, under the rewind box) lists up to eight names plus a count, with a "Got it" button; a clean load clears it, and a payload that is not a dict at all says so and returns False as before. Unknown keys are ignored silently (newer builds), list contents such as `acceleration_history` keep their older per-element filtering, and the existing `.get(key, live value)` loaders are unchanged. This is the "load with defaults" the item asked for: it is automatic, and there is deliberately no in-game reset (owner decision R24).
- **G-16 Graph crosshair.** Named mini graphs (Regions A to D) now carry `data-pts` (JSON `[x, y, "Round 3: +3.0°, dampening 8%"]`, thinned to `CROSSHAIR_MAX_POINTS` 80 with the last point always kept), `tabindex="0"` and a hidden `.mini-cross` line and `.mini-dot`; a plain-JS block in `index.html` (so also `pc.html`) moves them on `pointermove` (position mapped through `getScreenCTM`), on focus and on Left/Right/Home/End, and writes the label into a `role="status"` `.graph-readout` pill positioned over the graph's top edge (no layout shift). The graph is redrawn each render, so the script is delegated at document level. New `RegionState.dampening_history` (the dampening at the end of each round, parallel to `temperature_history`), saved only once non-empty and validated on load (list of 0..1 numbers no longer than the temperature history, else dropped and named by the G-29 notice); older points show "dampening not recorded". Unnamed graphs (and the Focus, Planner, Replay and Field Notes charts) are unchanged.
- **GG-12 Shake and crack.** A fourth presentation flag in `settings.js` (`thaw-tip-shake`, `data-tip-shake` on `<html>`, checkbox `tip-shake-checkbox`, cleared by Reset to Default) enables CSS only: a 0.45s tremor of `#status` (Region A) or the `.region-card` (B, C, D) and a crack polyline (`::after` of the graph, data-URI SVG) when the existing one-tick `.tipping-flash` class lands. Off by default; disabled under reduced motion, `prefers-reduced-motion` and lite mode. No Python change.

## Oct 11 batch 2 (G-20, G-21, G-23, G-25, G-30, GG-15, GG-19, GG-23)

Tests: new files `test_custom_preset.py`, `test_pace_line.py`, `test_confirm_threshold.py`, `test_settings_code.py`, `test_compare_history.py`, `test_hard_mode.py`, `test_rolling_digits.py`, `test_mascots.py`; `tests/fakes.py` gained `FakeStorage`. New ids are in `tests/conftest.py`'s `ELEMENT_IDS`; `pc-config.json` puts `#hard-mode` in the Game options window (`pc.html` regenerated through a scratch script calling `build("thaw", cfg)`). Changelog cap unchanged (80).

- **G-20 Custom preset.** One slot (`custom_preset`, `{category: units 1..99}`) shared by Regions B and C. "Save this mix as Custom" (`save_custom_preset(r)`) copies the region's built unit counts; "Preset: Custom" (`apply_custom_preset`) runs `_run_preset` with those units as weights, same tooltip and "Right now this would buy" preview as the named presets, and counts as a preset for `preset_used_ever`. Saved as `custom_preset` only when filled; `_clean_custom_preset` rejects anything unreadable (bools, floats, unknown categories, 0 or over 99) and names it in the load notice. The named presets still iterate `PRESET_WEIGHTS`; the custom buttons are wired separately.
- **G-21 Pace line.** `thaw_best_pace_v1` (localStorage, not in the save) holds the Region A path (up to 120 rounds) of the run with the most degrees saved. The graph for the session draws `pace_baseline` (what was stored at page load) as a dashed `.mini-pace-line` behind Region A's line, with the scale widened to include it (`mini_temp_graph_svg(..., pace=)`); `pace_best` is raised during play but never changes the line on screen, so it does not chase itself. `pace_text()` says in words whether you are ahead of, level with or past it, without scolding. Setting: "Hide the best-run pace line" (`thaw-hide-pace`).
- **G-23 Confirm big spends.** Settings select (`thaw_confirm_threshold_v1`: Never, 100, 150, 250 funds). `_guard_spend()` asks through the shared `ConfirmDialog` (no "don't ask again") before the four presets (named and custom) and an emergency rescue (also the Focus view's) when the amount exceeds the threshold; with no dialog on the page (tests) it goes straight through. Single invest clicks cost 20 or 25 and are never asked. "Reset to Default" also clears it (`on_settings_reset_click`).
- **G-25 Settings code.** `export_settings_code()` makes `THAW1-<base64url JSON>.<checksum>` from the stored text size, the eight display switches, temperature unit, confirm threshold, personal best and climate archive (not the saved game, field notes, pace line or the site-wide lite mode). `import_settings_code()` validates the checksum and every field (unknown switch keys can never be written), skips and names bad fields, and merges bests by keeping the HIGHER value; `settings.js` exposes `ThawSettings.reapply()` so the page shows the restored text size and switches at once.
- **G-30 Comparison history.** `record_compare_result(better_than, count)` (called by the page's `thawCompare` hook after a successful percentile fetch, through `window.pyodide.globals`) keeps the last five results in `thaw_compare_history_v1`, de-duplicated by round, percent and count, listed newest first under the Community Comparison text. Per-browser, never in the save. No backend change.
- **GG-23 Hard mode.** `hard_mode` (saved as `hard_mode: true` only when on), toggled in Game options only before round 1 (`can_toggle_hard_mode`); compatible with the long game and Hold the Line. It blanks the Advance Round tooltip (and its ten-round outlook), the three invest forecast spans, the preset previews and the planner; every number and rule is unchanged. `forecast_miss_total` (saved as `forecast.miss` when above zero, validated) sums how far each scored forecast missed; `hard_mode_reveal_lines()` adds one line to the Highlights recap, its copy text and the Hold the Line result, once a round has been played.
- **GG-19 Rolling digits.** After Advance Round `start_temperature_roll(old, new)` counts the Region A temperature readout up in `ROLL_STEPS` (8) steps, `roll_step_ms(acceleration)` shortening the step as acceleration rises (floor 25 ms), landing exactly on what `render()` wrote; any `render()` cancels a roll in flight (`_roll_token`). `_digits_instant()` skips it for the "Instant temperature numbers" switch, Reduce motion, lite mode, `prefers-reduced-motion`, and wherever there is no page (so every existing test sees the final text at once).
- **GG-15 Mascots.** A snow hare and arctic fox (emoji plus a one-line comment each) in `#mascots` under the headline ticker; the pose follows `headline_mood()` (calm, cheer, shiver, faint), every fourth round they bicker (`MASCOT_BICKER`), all fixed by round and mood, nothing saved, no sound. Hidden by the Story switch (`#mascots` is in its selector list) or "Hide the snow hare and the arctic fox" (`thaw-hide-mascots`); animations are off under reduced motion and lite mode.
- **settings.js flags added:** `thaw-instant-digits`, `thaw-hide-pace`, `thaw-hide-mascots` (stored "true" means hide or skip, so a fresh browser and Reset to Default leave the features on).
- **Skipped this batch (see the report to the main session):** G-6 (rebalancing sliders and Z1 exclusion need design decisions), G-7 and G-8 (printable poster / challenge codes depend on shared components not wired for Thaw), G-9 (invented real-world figures), G-10 (the keyboard-only audit needs a human), G-11 (decimation touches every graph and the save), G-21 done, GG-3/GG-7/GG-8/GG-9 (need W-1/W-3 or sandbox), GG-4/GG-6/GG-22 (large mechanics), GG-10 (minigame), GG-11 (story mode), GG-14/GG-18 (skins), GG-16 (a gamble, against the no-luck decision), GG-29, GG-30.
- Verified live (Classic 1440 and 360, Desktop 1440): rolling digits stepped +0.0 to +1.0, custom preset saved and asked first at a 100 threshold, settings code copied, restored and re-applied (text size, switches, unit), hard mode on in the Game options window with the tooltip blanked and the recap reveal shown, pace line and sentence, comparison history list, mascots shown and hidden, no page scroll on Desktop, no new console errors (only the known ServiceWorker quirk on this dev server).

## History decimation (TODO G-11, 2026-10-11)

`graph_indexes(values)` decides which rounds a graph line draws: up to `GRAPH_MAX_POINTS` (120) rounds are drawn one by one exactly as before; beyond that the newest `GRAPH_RECENT_FULL` (40) stay whole and the older ones fold into one point per bucket (the bucket's highest value, so a peak survives), always keeping round 1 and the last round. Used by the mini graph (and its pace line), the focus graph, the board sparklines and the replay chart. Decimation is display-only: `temperature_history` and `dampening_history` keep every round, saves and `long_game` are unchanged, and the crosshair still strides over the full history (80 points). A developer line `#history-readout` in Settings (hidden; an inline script in `index.html` unhides it for `?debug=1`) reports rounds stored, points drawn and the save size; it is only measured while visible. Tests: `tests/test_history_decimation.py`.

## Unranked custom-rule runs (TODO FY-32, 2026-10-11)

`unranked_reasons()` / `run_unranked()` / `unranked_note()`: a run is unranked when `long_game` or `hold_the_line` is on (both change the numbers the shared percentile ranks). Hard mode only hides previews and the custom preset is only a shortcut, so neither counts. Effects: the Community Comparison panel shows `unranked_note()` and never calls `window.thawCompare` (so no percentile request and nothing lands in the comparison history); `long_game_text()` and `hold_line_status()` say the run is unranked; `get_state()` writes a write-only `"unranked": true` (non-default only, never read back: `load_state` recomputes it from the real flags, so a forged marker changes nothing). Thaw has no leaderboard of its own; the backend can use the `unranked` save field to keep these saves out of its percentile pool (backend work, not done here). Tests: `tests/test_unranked.py`.

## Map skins and the Snow Leopard achievement (TODO GG-18, GG-14, 2026-10-11)

`SKINS` is a tuple of `(id, name, unlocking achievement)`: default frost, Aurora borealis (`half_dampening`), Tundra at dusk (`long_haul`), 8-bit tundra (`well_funded`) and the Snow Leopard station (`snow_leopard`, a new 19th achievement: round 20 or later with `region_d.temperature - region.temperature >= 8`; a good run of heavy preservation reaches it near round 19). A skin is pure CSS (`#game[data-skin="..."]` in `style.css` re-dresses `.permafrost-scene`, its ice layer and a little of the frame, each with its own melting variant so the melt cue is never lost). `render()` calls `record_skin_unlocks()` (every skin whose achievement is currently earned is added to `localStorage["thaw_skin_unlocks_v1"]`, a collection that survives restarts and falls back to nothing lost) and `render_skins()` (rebuilds the Settings select: locked options are disabled and name their achievement, `#skin-note` counts unlocked skins). The chosen skin is `localStorage["thaw_skin_v1"]`; a stored skin that is not unlocked is never worn. Neither value is in the save or the settings code. The achievement toast says which skin an achievement opened (`skin_unlock_suffix()`; a loaded save never announces). New ids `skin-select` and `skin-note` exist in `index.html` and `pc.html`. Tests: `tests/test_map_skins.py`.

## Supply crates (TODO GG-22, 2026-10-11)

A crate lands when the round counter reaches 7, 13, 19 ... (`deliver_crate_if_due()`, called from `on_advance_round`), waits without expiring and is opened from the Supply crates box (`#supply-crate`: `#crate-display`, `#crate-open-button`, `#crate-visual`). Perks rotate in a fixed order (`CRATE_PERKS`: Preserve unit, Monitor unit, `CRATE_FUNDS` funds) and go to the managed region (A, B or C, ties to A) with the least dampening, or the fewest funds for a funds box; the box always names the next perk and its current target, so nothing is random. Region D never gets one. State `crates: {delivered, opened}` is written only once a crate has arrived and is validated on load (`0 <= opened <= delivered`; a bad block is replaced and "supply crates" named in the load notice); old saves load with none and get their next crate at the next multiple of six. Opening logs an invest-kind line, pings the dampening flash and plays a one-render pop animation (off under reduced motion and lite mode). The Desktop boot lists `#supply-crate` in the side zone. Tests: `tests/test_supply_crates.py`. Not verified live in a browser (usage cutoff).

## Shared ghost (Z-3e3, 2026-10-12)
The best-run pace line (G-21) now runs through `shared/ghost.py` (written to the Pyodide filesystem as `ghost.py` in `index.html`; `pc.html` regenerated). **Measure:** Region A's temperature after every round (`region.temperature_history`, one number per round; lower is ahead, so `compare(..., higher_is_better=False)`); the best run is still the one with the most degrees saved. **Storage:** `thaw_best_pace_v1` keeps its `{saved, temps}` shape, so every record already on a device loads unchanged; when a new best is stored `_maybe_update_pace` records it through `ghost.Recorder(PACE_MAX_ROUNDS)` (rounded to 2 decimals), and a run longer than 120 rounds is now thinned evenly instead of cut off and adds `rounds` (its true length, validated: an integer above `len(temps)` and at most 100000, otherwise ignored). `pace_trace()` turns the baseline record into a shared trace (cached per record) and `pace_values(n)` reads rounds 1..n from it for the dashed line, so a thinned run still covers all its rounds. **Display:** `mini_temp_graph_svg(..., ghost_note=)` wraps the dashed polyline in `<g class="ghost-line" data-testid="ghost-line">` with a `<title>` holding the sentence and an SVG text label "Ghost: best run (dashed)" (never colour alone); the same sentence is appended to the graph's accessible name and fills `#ghost-sentence` (a visually hidden `role="status"`, `index.html` and `pc.html`). `ghost_sentence()` is `ghost.summary` with "turn" written as "round", in the chosen unit (Celsius, Fahrenheit or Kelvin), cached per round, empty with no ghost, no rounds yet or more rounds than the shared cap of 5000. The existing "Hide the best-run pace line" setting is the switch: it now hides the line, its label, the pace words and the sentence together; the stored best is never deleted by hiding. Nothing new is saved and nothing enters the save. Tests: `tests/test_shared_ghost.py`; `test_pace_line.py`'s cap test now expects a thinned path with `rounds`.

## Z-6 Weekly challenge (2026-12-23)

- **Z-6 Weekly challenge.** `thaw_weekly.py` (before `thaw_renderer` in `_PART_NAMES` and in `boot.js`; the page also loads `shared/weekly.js` and writes `shared/weekly.py` into Pyodide): the hub picks one game and modifier per UTC week from `shared/weekly-schedule.json`; this game implements its own ones: its modifiers are two presets with a goal (`thaw_severe_calm`: Severe, no round reading critical through round 24, from `region.acceleration_history`; `thaw_standard_saved`: Standard, `temperature_saved()` of 20 by round 24): taking it on calls `set_difficulty()` before round 1 (a Severe run is already unranked). `render()` ends with `sync_weekly(render)`. Tests: `tests/test_weekly.py`. A `weekly_lib.Adapter` shows the corner card only in that game's week, checks only once the player has taken it on (`noyvj-weekly-v1`, per device), and never writes into a save, so old saves load unchanged. Wording rule: never "missed", "failed" or a streak; a goal that cannot be met on this run says nothing is lost.

## Owner decisions (answered 2026-12-23)

The owner answered these on the ideas sheet; "yes" means the recommended answer is accepted.

- **La48** Thaw: the Ice Core Archive (R4-PT-4) needs an unlock rule. May core number n open when your furthest round in any region reaches n + 1, so a long game (about 50 rounds) opens all 30?
  Decision: yes. It reads the existing archive progress, so nothing new is saved. Say yes, or give your own rule.
- **La49** Thaw: the temperature chart legend (R4-THPC-2). There is no single chart to put a legend on, as each region draws its own graph. May the legend simply show and hide the four region cards instead of building a new combined chart?
  Decision: yes. Say "new chart" if you want one combined chart.
- **La50** Thaw: graph zoom (R4-THPC-6). A bare mouse wheel would trap page scrolling. May zoom be Ctrl+wheel plus two buttons, "Last 10" and "All", with the plain wheel left alone?
  Decision: yes, the same rule as Aftermath's map. Say yes and the local AI can build it.
- **La66** Thaw: drone fleet (R4-PT-1, needs art and a wiring puzzle) and changing how a region fails (R4-PT-2).
  Decision: defer both until a scope talk.
- **Th5** Thaw: Thaw has Invest buttons, not funding sliders, so the phone funds bar (R4-THMO-2) is an extra planning section that presses the Invest buttons; the normal Invest rows stay because investing cannot be undone. Is that fine?
  Decision: yes. Say "no" to hide the normal Invest rows on phones.
- **Th6** Thaw: focus mode (R4-THMO-7) is opt-in with an "All" button as the default. Should phones start focused on Region A instead?
  Decision: no, keep "All" as the default. Say "yes" to start focused on Region A.
- **Th7** Thaw: the four new per-device phone switches are not part of the exported settings code. Should they be added to it?
  Decision: not yet. Say "yes" to add them.
- **Th8** Thaw: GG-10 asks for a 10-second "stabilise" minigame, but nothing in the games is timed. May it become an untimed "route N sensors" puzzle, or be dropped?
  Decision: make it an untimed puzzle.
- **Th9** Thaw: runs that use difficulty presets, the daily boon, grants or crises are unranked; loadouts stay ranked like policy stances. Is that right?
  Decision: yes.

## GG-10 sensor routing (2026-12-24)
`thaw_stabilise.py` (after `thaw_events.py`). Optional, off by default, chosen before round 1 (`set_stabilise`, Run setup toggle `setup-stabilise-toggle`), state `runstate.stabilise` `{on, open[], hand, auto, tidy}`, written to the save only while on (`export_stabilise_state` / `import_stabilise_state`, strict validation, a bad block turns the mode off and is named in the load notice). Makes the run unranked ("sensor routing" in `unranked_reasons()`).
- When a managed region's `round_events` holds "critical" after an Advance Round, `offer_puzzles()` (called from `on_advance_round` after `resolve_grants`) queues `{region, round, cells}` (at most 3, one per region). The layout is `make_puzzle(label, round)`: a fixed function (crc32 `event_roll`) of the region and round, so no luck; 5x5 map, station at cell 12, `sensor_count(round)` sensors (3, 4 from round 12, 5 from round 24), 4 blocked squares, retried until every sensor can reach the station and the par is at least `STABILISE_MIN_PAR`. Nothing is timed.
- `par_solution(puzzle)` is the plain "join the nearest sensor, repeat" cable plan; its length is the par. The tests prove for every region and round 1-60 that it solves the layout. "Tidy" = hand-solved at or under par. Not claimed to be the minimum.
- Rewards: by hand `STABILISE_BONUS` (10%) more dampening for 3 rounds; "Solve it for me" lays the par plan for 2 rounds; "Not now" nothing. `RegionState.stabilise_rounds_left` (saved in the region dict only while running, 0..3) feeds `effective_dampening_fraction()` (capped at `RESCUE_MAX_DAMPENING`); investment dampening, restoration and achievements read `feedback_dampening_fraction()` and are unaffected. The Run setup text shows the counts (the visible progress stat).
- Keyboard: the map is one roving tab stop; arrows, Home and End move it (`on_desk_keydown` on `#station-desk`), Enter or Space lays or removes cable. Cells carry a glyph, a border style and a full aria-label. Tests: `tests/test_sensor_routing.py`; `tests/test_golden_core_numbers.py` pins the standard run's exact figures and save hash (it must stay green for every optional mode).

## GG-9 challenge ladder (2026-12-24)
`thaw_challenge.py` (after `thaw_stabilise.py`), rungs in `thaw_rules.CHALLENGES` (id, title, kind, rounds, `mods`, `medals`). Ten rungs, every fifth a mode (5, Severe Season) or mechanic (10, Blind Until Round 10); all open (no locks, like Trade Empire's Modes screen). Picked on the shared level select: the Run setup block has an "Open the ladder" button (`ladder:open`), `ladder_screen()` builds `NoyvjLevels.create({domId: "ladder-select", levels, state, onStart, canPlay})` once (the page includes `shared/level-select.js`; without it the button does nothing, the shelf still shows). `canPlay` returns `start_problem()` so every card says why a rung cannot start; `onStart` calls the hook set by `game.py` (`on_ladder_start` in `thaw_handlers.py`), which starts the rung and redraws.
- A rung starts only on a fresh plain game (round 1, nothing invested, no stance or loadout, Standard difficulty, no Hold the Line, long game, crises, grants, sensor routing or boon). `start_challenge()` applies the starting funds shift and difficulty; `drop_challenge()` undoes it exactly before round 1. State `runstate.challenge = {id, done}` (save key `challenge`, only while chosen; `import_challenge_state()` runs in `load_state` after the run flags are reset so a finished rung loads as over).
- Rules are read in `thaw_model`: `invest_block_reason(r, category)` (cap, locked, only-Output-until; `RegionState.invest` refuses, the Invest buttons are disabled), `challenge_blind_now()` / `previews_hidden()` (the GG-23 hard-mode preview hiding, now also true during a blind stretch; the player's own `hard_mode` is never touched). `render_blind_stretch()` sets `html[data-blindfold]` (the GG-25 blindfold) during the stretch and puts it back to the player's own Settings choice (`thaw-blindfold` in localStorage) afterwards.
- The run ends in `check_challenge_end()` (called after `check_run_end()` in `on_advance_round`): score = `average_saved()`, medal from `medal_for()`, `run_over` set, a Field Notes entry written, the best score and best medal per rung kept in localStorage `thaw_ladder_v1` (never lowered). A medal is withheld ("none") if an extra rule (crises, grants, sensor routing, boon, or a difficulty the rung did not set) was switched on during the run. Unranked ("a ladder challenge"). `simulate_steward` clears `runstate.challenge` so the stewards' fixed plans never change.
- Medal bands are derived, not guessed: the best of four fixed reference plans (`tests/test_challenge_ladder.py`: preserve-first, balanced, output-first, monitor-first) times 95% / 60% / 25%, rounded down to 0.1. The tests re-derive them (`test_the_medal_bands_are_what_the_reference_plans_prove`), prove gold is reached by a reference plan on every rung, and that doing nothing or all-Output earns none. Because dampening saturates at the 85% ceiling, several rungs share the same bands (5.2 degrees over 16 rounds); the twists differ in how the plan must be reached.

## GG-6 survey mode (2026-12-24)
`thaw_survey.py` (after `thaw_challenge.py`), tiers and maps in `thaw_rules.py` (`SURVEY_TIERS`: lean 0.8 / middling 1.0 / rich 1.3 on the methane feedback, income x0.9 / 1.0 / 1.25; `SURVEY_MAPS`: six fixed assignments of the three tiers to Regions A, B, C; `SURVEY_COST` 30). State `runstate.survey = {on, seed, revealed}` (save key `survey`, only while on, validated; a bad block turns the mode off and is named). Optional, chosen before round 1 (toggle and "Next map" button in Run setup), unranked ("survey mode").
- The multipliers are `RegionState.carbon_density` and `income_factor` (both exactly 1.0 outside the mode, so `x * 1.0` leaves every number bit-identical: `tests/test_golden_core_numbers.py` pins a 24-round scripted run's figures and save hash). They are threaded through all four feedback sites in `thaw_model.py` (`projected_next_acceleration`, `_investment_acceleration_factor`, `feedback_bonus`, the counterfactual rate), the income line of `advance_round`, the rate inspector (`thaw_readouts.rate_breakdown`), the planner's scratch copy (`thaw_timeline._scratch_copy`) and the Output forecast text. They are derived from the survey state by `apply_ground()` (on a toggle, a map change and every load) and never saved on their own.
- Region D copies Region A's ground, so its line is still exactly A's no-action line.
- Hidden means "not named": the survey desk card names the ground, but the rate inspector shows the real (multiplied) methane figure, so a careful player can infer it. The free hint (`not_richest_hint()`) names one region that is not the richest, and is always true (tested on all six maps).

## GG-8 Director sandbox (2026-12-24)
`thaw_director.py` (after `thaw_survey.py`), constants `DIRECTOR_*` in `thaw_rules.py`, page entry points `sandbox_enter` / `sandbox_leave` / `sandbox_is_active` at the bottom of `thaw_handlers.py` (the shared `shared/sandbox-mode.js` calls them by name; button `#sandbox-toggle-button` with `data-sandbox-toggle`, in the pc menu "Game" group). `runstate.sandbox` is None or `{real_state, stash, skill, points, bumps, first_tip, peak}`.
- Entering stashes the four regions' `__dict__` (deep copy), every game variable in `_fresh_values()` plus a few display flags, and the science log, then resets all of it to a fresh standard game. Leaving writes the stash back into the same region objects in place (they are imported by name everywhere). Tests prove the real save hash is byte-identical after a whole sandbox session (golden hash from `tests/test_golden_core_numbers.py`).
- `get_state()` returns the real game's state as it stood on entry while the sandbox is on (`live_state()` is the old body); `achievement_ids_earned()` answers with the real list, so no toast fires and `record_skin_unlocks` / `record_loadout_unlocks` find nothing new. `_write_local_storage_item` drops every write while the sandbox is on, and the in-memory record keepers (personal best, climate archive, pace, field notes, comparison list, weekly card) return early so nothing is banked in memory either. No rewind (no undo snapshot). `load_state` leaves the sandbox first through `runstate.leave_sandbox_hook`.
- The stewards are the GG-21 fixed plans (`thaw_runs._steward_move`: Novice = Rash Rasmus, Steady = Balanced Bea, Expert = Cautious Kai) spending before each round. The Director starts with 4 points, gets 2 a round (cap 10) and can buy a volcano (all regions +1.2 degrees, 3 points), soot (all +0.6, 1 point) or a heat dome (one region +2.0, 2 points). A bump raises the temperature and the region's no-action line together, so "saved" is not disturbed; a Region A bump also warms Region D, which mirrors it. Run setup shows a note instead of the other settings, and the station desk shows only the Director card.
- Not guarded on purpose: the poster/report (`run_report`) reads the live regions, so the sandbox game would be reported if opened there (it is a private on-device image).

## G-8 challenge codes (2026-12-24)

Friends hand a mid-run position to each other with no backend. `thaw_share.py`; uses `shared/run_code.py`'s new data payload.
- Code: score = the sender's average degrees saved x100 at the moment of copying, stats = [hand-over round n, target round m], data = `[1, sample step, [difficulty, long game, hard mode, loadout, carbon bank, crates delivered, crates opened], [A, B, C]]`, zlib. Temperature histories are sampled (24, then 12, then 4 evenly spread points plus the last three) and joined by straight lines, so a very long run's graph is approximate before round n; every number that drives the rounds is kept to 0.0001 degrees and 0.01 funds. Region D is not in the code: it takes no decisions, so it is replayed.
- Not in the code: typed region labels, the science log, achievements, streak records, forecast record, dampening and acceleration histories.
- Refused for Hold the Line, ladder challenges, crises, grants, sensor routing, survey mode and the daily boon.
- The hand-over round offered first is ten rounds back; only rounds played since the page opened (up to 60, up to round 500) can be chosen.
- A friend's run stops counting at round m (result frozen); play can continue. Nothing is saved, banked or earned.
