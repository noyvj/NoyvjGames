# Game Completeness Ratings

How "finished" each game feels, 1-5, and how that sets the length of each game's list in an ideas sheet. **Re-rate every time a new ideas sheet is generated** (user rule, 2026-09-26). We never stop working on a game — the rating only decides how much *new-idea* effort it gets.

| Rating | Meaning | Ideas per game (default) | Fallback if the sheet gets unmanageable |
|---|---|---|---|
| 1 | Could use a ton of work | 30 | 30 |
| 2 | Clearly unfinished in places | 25 | 20 |
| 3 | Solid core, real gaps | 20 | 10 |
| 4 | Nearly there, polish/extras | 15 | 5 |
| 5 | Basically nothing it needs | 5 | 2 |

## Ratings as of 2026-09-26

Basis: how much of the game's own TODO section is done (open/done counts from `planning/TODO.md` on this date), what the user's own audit flagged, and structural gaps (replay value, core-loop clarity). It is a judgment call, not a formula — change any number you disagree with.

| Game | Rating | Ideas | Open / done in TODO | Why |
|---|---|---|---|---|
| SOL | 4 | 15 | 2 / 28 | Deepest, most polished game (prestige/NG+, 24 achievements). Its main weak spot is the flat "fund research 20 times" loop (U10) plus a hold-to-click option (U11). |
| Canopy | 4 | 15 | 2 / 27 | Complete teaching game with legacy forest, biomes-lite and a full report card. Open: a third biome (B1) and a guided demo run (B29). |
| Grid | 4 | 15 | 3 / 26 | Career, scenarios, emergency mode, storage arbitrage all built. Open: the shadow-grid twin (C21), multi-grid (C3), real-region data (C29). |
| Tide | 4 | 15 | 2 / 26 | Managed retreat, storms, heritage, scenarios, checkpoint replay. Open: community seawall stats (D9) and the sister settlement (D3). |
| Aftermath | 3 | 20 | 7 / 23 | Best meta-progression on the hub, but the run structure has the most unbuilt modes (scenario packs E17a/b, curriculum E19, mentor E27, societal memory E29). |
| Herd | 4 | 15 | 4 / 25 | Second herd type, certification, biogas all in. Open: satellite farm (F1), succession (F25), two community items. |
| Thaw | 2 | 25 | 11 / 17 | The lightest of the climate games: the most unbuilt mechanics (carbon bank, cascade, rescue, archive, forecast mini-game, long game…). |
| Loop | 2 | 25 | 11 / 21 | Sound core, but eleven open mechanics (supply-chain redesign, lifecycle vignettes, passport, two challenge modes, richer visuals). |
| Drift | 3 | 20 | 6 / 24 | Good depth already; open: second region (I1), policy toolkit (I3), regional network (I7), second wave (I25), cross-region learning (I29). |
| Trade Empire | 3 | 20 | 3 / 26 | Full endgame, but the Z7 audit found no meta-progression at all (J21) and the map has room for a fourth cluster (J1) and guild contracts (J3). |
| Continuum | 3 | 20 | 1 / 30 | Feature-complete on paper (7 eras, 3D, dashboards), but the audit says its core pacing is confusing (U1, tick-based), era 8 is unbuilt (R2-K26), and it is the heaviest to load (U14). |
| Le Champ de Mots | 2 | 25 | 13 / 17 | A working SRS study tool with four arcade games, but the most open items on the hub (conversation sim, listening, phrasebook, cram mode, streak calendar, placement test…). |

**Totals with the default mapping:** 5 games at 4 (75) + 4 games at 3 (80) + 3 games at 2 (75) = **230 ideas per sheet per-game sections**, down from 360 at a flat 30 each. With the fallback mapping it would be 5×5 + 4×10 + 3×20 = 125.

No game is currently a 1 (nothing is that unfinished) or a 5 (every game has open items and audit findings).

## How it is used

1. When generating a new ideas sheet, read this file first, re-rate each game (open-item counts, new user audit findings, anything that shipped), update the table, then size each game's list from the mapping.
2. The non-per-game sections (new-game ideas, cross-game Z, hub Y, Warframe X) keep their own sizes.
3. If the resulting sheet is still too long to answer comfortably, switch to the fallback column and note that here.

## Re-rated 2026-10-09 (for Round 4)

Same ratings as 2026-09-26 for the twelve games already in the table (every game still has a large open backlog, so none moved up), plus the two games that were not in it. **The "Ideas" column is the requested amount for the general section, not a maximum, and the made-for-you section is extra on top** (owner, 2026-10-09).

| Game | Rating | General ideas requested |
|---|---|---|
| SOL | 4 | 15 |
| Canopy | 4 | 15 |
| Grid | 4 | 15 |
| Tide | 4 | 15 |
| Herd | 4 | 15 |
| Signal | 4 | 15 |
| Aftermath | 3 | 20 |
| Drift | 3 | 20 |
| Trade Empire | 3 | 20 |
| Continuum | 3 | 20 |
| Lexis | 3 | 20 |
| Thaw | 2 | 25 |
| Loop | 2 | 25 |
| Le Champ de Mots | 2 | 25 |


## Rated 2026-12-24 (for Round 5: the quick-idea games)

First rating for every quick-idea game that is built and on the hub (TODO C-2). All have their planned milestones done and no open TODO items of their own, so none is below 3; a 3 means the game is complete but has a real gap (thin content for its own goal, or a core promise only partly met). "General" is the requested size of the general list; each game also gets 10 made-for-you ideas on top, and ideas shared by more than four games sit in the sheet's own shared section (the owner's rule in `PLAYER-PROFILE.md`). Glitch Hunter and Loadout Lab are built but not yet on the hub, so they are not rated here.

| Game | Rating | General ideas requested | Why |
|---|---|---|---|
| Logic Gates | 4 | 15 | 40 levels, sandbox, chips; the finished computer has little to do afterwards |
| Hull Repair | 4 | 15 | 44 boards with bridges, valves and mixers; no endless or extra mode |
| Robot Script | 4 | 15 | 42 rooms, sandbox, companion; deepening only |
| Reaction Bench | 3 | 20 | Only 15 periodic-table tiles can light, short of the "fill a periodic table" idea |
| Rule Finder | 4 | 15 | 48 cases with fairness proofs; no make-your-own or endless |
| Slingshot | 4 | 15 | 36 missions and a Moon Atlas; no free flight |
| Teach the Machine | 4 | 15 | 40 lessons on five shelves with a Failure Notebook; no open play with your own examples |
| Constellations | 4 | 15 | 40 charts of the 88 constellations, atlas and notes; room to collect the rest |
| Zero-G Shift | 4 | 15 | 48 proved bays with manifest and medals; polish and extras only |
| Mirror Lab | 4 | 15 | 40 proved benches, five piece types beyond mirrors; no free bench |
| Radio Decode | 4 | 15 | 50 messages, eight decoders; story is short entries only |
| Picture Grid | 4 | 15 | 60 pictures in six galleries with full assists; extras only |
| Station Medic | 4 | 15 | 60 shifts, Record and crew stories; polish and extras only |
| Robot Repair Shop | 4 | 15 | 36 robots with friends and gifts; gifts and friends could do more |
| Fog Rescue | 4 | 15 | 40 proved woods with three boards; extras only |
| Water Works | 4 | 15 | 36 valleys, atlas and voices; no free valley |
| Derelict Garden | 4 | 15 | 12 sections, 60 plant cards and decorate mode |
| Memory Archivist | 4 | 15 | 40 memories and a timeline; story could answer back more |
| Food Bank | 4 | 15 | 36 weeks, wall and neighbours; extras only |
| Housing Board | 4 | 15 | 30 rounds, case book and town map; extras only |
| Anomaly Catalogue | 4 | 15 | 24 rooms, 105 anomalies, binder; extras only |
| Stranded | 4 | 15 | 12 days, ten endings, branch map and archive; extras only |
| Evidence Hunt | 4 | 15 | 40 cases and practice mode; co-op parked |
| Terminal Logs | 4 | 15 | 140 files, five endings; extras only |
| Keep Talking | 3 | 20 | Complete, but never tried by two real people and the two-player side is its whole point |
| Shared Station | 3 | 20 | 60 rooms and visitor mode; little to do inside the station and friend ties are link-only |
| Saboteur Puzzle | 4 | 15 | 40 proved cases and endless; extras only |
| Repair the Ship's Code | 4 | 15 | 36 repairs and Bug Bestiary; no write-from-scratch or free desk |
| Query the Archive | 4 | 15 | 36 slips and a free desk; extras only |
| Pattern Match | 4 | 15 | 36 tapes, practice and toolbox; extras only |
| Binary Bakery | 4 | 15 | 42 slips, 48 bakes and practice; extras only |
| Orbit Maths | 4 | 15 | 40 sheets, practice and real figures; extras only |
| Circuit Playground | 4 | 15 | Sandbox, 30 jobs, 20 discoveries; DC only |
| AI Mistakes | 4 | 15 | 36 cases and field guide; extras only |
| Material Match | 4 | 15 | 30 materials, 40 briefs; extras only |

## Rated 2026-12-25 (Round 5 additions: the six games that reached the hub after the first pass)

Same method and the same Round 5 sizes: the general list is the requested amount for the rating, with 10 made-for-you ideas on top. All six have every planned milestone done and no open build items of their own, so none is below 3. With these, every game on the hub has a Round 4 or Round 5 section.

| Game | Rating | General ideas requested | Why |
|---|---|---|---|
| Loadout Lab | 4 | 15 | 40 jobs, every build enumerated, Build Book, Parts Shelf and Broken stamps; extras only. Not yet played through by a person |
| Glitch Hunter | 4 | 15 | 36 rooms, 56 solver-checked glitches, Glitch Log with replays, Defect Wall and Free Poke; extras only |
| Space Museum | 3 | 20 | 36 jobs and 40 finds are complete, but the core promise (a museum of what you earned across the site) is only partly met: other games' objects share 16 shapes, with size and era from a hash of the id, and no brief needs them |
| The Quiet Program | 4 | 15 | 30 Evenings, 40 fragments, three Quiet Hours and three endings; extras only. Not yet play-tested for feel |
| Night Cameras | 4 | 15 | 36 proved cases, Night Book and annex map; extras only |
| Three Sides of the Story | 4 | 15 | 50 scenes, 12 endings, Compare, Notebook and 36 fact cards; extras only. Story text not yet read by the owner |
