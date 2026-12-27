# Sonar Archive (working title): groundwork (TODO-NEXT R4-M-5)

## One-line pitch
Listen into black water with a survey ship's sonar, work out where the strange things are, and file each one in a field catalogue.

## Mood
Deep, dark, quiet and a little uncanny: shapes that answer a ping, wrecks with lights that should be out. Nothing attacks, nothing is lost,
nothing is timed, nothing jumps at you.

## The puzzle (one chart)
- A chart is a square of sea (6x6 to 8x8). Two to four **contacts** (creatures or wrecks) lie on it. The manifest shows each one's outline
  (the sonar signature) but not which way round it lies. Contacts never touch, not even at a corner.
- **Instruments** give exact readings. Tapping one sends it:
  - **Sounder** (a marked square): how many steps (up, down, left, right) to the nearest contact square.
  - **Line sweep** (a row or column): how many contact squares lie in that line. From the third zone.
  - **Listening dish** (a marked square): how many contact squares are in the 3x3 around it. From the fifth zone.
- The player marks squares Contact or Water. When the Contact marks are exactly right, the chart is filed.
- The marked instruments of every chart are enough on their own: the game's own reasoner (simple named rules, no guessing) finishes every
  chart. Tests prove it. So no chart needs luck.
- **Own ping** (optional): sound any other square. Free and unlimited, it only gives up the chart's Silent star.

## Collecting
- **Field Catalogue**: 36 entries (24 creatures, 12 wrecks), each with an original code-drawn picture, a field note and, for wrecks, a log line.
  Unfiled entries show as an outline.
- 36 charts in six zones (all open from the start), two stars per chart (Silent: no own ping; Unaided: no suggestion, no check).
- **Drift charts**: numbered generated charts without end (same number, same chart).
- 14 achievements, all reachable by replaying; none can be lost.

## Many ways to play
Silent (instruments only), free-ping exploring, ask for suggestions, check marks, Easy/Normal/Hard (what is drawn for you: ruled-out water,
places left for each contact), keyboard or tap, Classic or Desktop layout.

## Standard kit
Opening screen, tutorial, save widget, achievements, changelog, sources (generated sound), settings with a switch for every effect (ping rings,
glow, swimming catalogue art, marine snow, screen wobble), light theme, keyboard help, accessibility (nothing told by colour alone), Desktop boot.

## Stack
Pyodide Python, DOM-free engine (`game.handle(json) -> json`), thin JS glue, engine-built SVG only. No image or audio files.

## Folder milestones
1. Engine: shapes, species, reasoner, chart maker, 36 campaign charts, save contract.
2. Chart UI: grid, instruments, marking, own ping, hints, chart list.
3. Catalogue, wreck logs, stars, drift charts, achievements.
4. Standard kit.
5. Desktop boot, docs, register.json, fixtures, browser checks.

Not in scope: hub registration (done at merge time), any timer, any enemy, roguelike or deck-builder mechanics.
