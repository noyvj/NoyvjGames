# Fogwalk (working title): groundwork (TODO-NEXT R4-M-1)

## One-line pitch
Explore a dark, foggy low-poly valley by setting lanterns that push the fog back one step at a time; a map and a landmark catalogue fill as you go.

## Mood
Quiet night, soft mist, warm lamp light. No enemies, no timer, nothing lost, nothing hidden by luck.

## How it differs from Fog Rescue
Fog Rescue is a chain puzzle: one flame moves from lantern to lantern and creatures follow it home. Fogwalk is exploration: several lanterns
burn at once, you carry them across open country, the map stays drawn, and the goal is a collection (a landmark catalogue). No creatures move.

## Rules
- A valley is a square grid (7x7 to 9x9): meadow and heath take a lantern; woods, rock, water and landmarks do not. The gate is always lit.
- The gate and every lantern light the 3 by 3 around them: one step in every direction.
- A lantern can only be set on ground that stays lit without it. With none spare, your oldest unkept lantern comes to you. Lifting is free.
- A tile once lit stays on your map.
- Landmarks are catalogued by their rule:
  - **Plain**: lit.
  - **Tall**: two lights on it at once (the gate counts).
  - **Wide**: the whole 3 by 3 around it lit at once.
  - **Twin**: two stones, both lit at once.
  - **Faint**: its own square dark while squares on two opposite sides of it are lit.

## Why it is never luck
Nothing is random at play time, lifting is free, the gate is always lit, so no position is ever stuck: with two or more spare lanterns you can
walk a chain anywhere. The game's own walker (`planner.py`) catalogues every landmark and maps every tile of every valley from a fresh or any
random part-way position; tests run it.

## Collecting and many ways to play
12 valleys, 48 landmarks (each with original code-drawn art and a field note), a Great Map of what you have charted, per-valley marks
(Catalogued, Charted, Light step: within a lantern-move mark, Unaided: no suggestion), numbered Night walks without end, Easy/Normal/Hard
(only what is shown), keep-pins, suggestions on request, keyboard or tap, Classic or Desktop. 14 achievements, all reachable by replaying.

## Standard kit
Opening screen, tutorial, save widget, achievements, changelog, sources (generated sound), settings with a switch for every effect (mist,
lantern glow, rings, wobble, fireflies), light theme, keyboard help, accessibility (nothing told by colour alone), Desktop boot.

## Stack
Pyodide Python, DOM-free engine (`game.handle(json) -> json`), thin JS glue, engine-built SVG only. No image or audio files.

## Folder milestones
1. Engine: rules, landmarks, valley maker, 12 valleys, walker proof, save contract.
2. Valley UI: grid, lantern tools, suggestions, valley list, landmark list.
3. Catalogue, Great Map, marks, Night walks, achievements.
4. Standard kit.
5. Desktop boot, docs, register.json, fixtures, browser checks.

Not in scope: hub registration (done at merge time), any timer or enemy, roguelike or deck-builder mechanics.
