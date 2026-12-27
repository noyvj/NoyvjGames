# Salvage Yard (working title) — build plan

TODO-NEXT R4-M-2. Personal project, no BCM tag. Folder `games/salvage-yard/`.

## Pitch
You are the mender at Cinderby Yard, a dim salvage yard on an old station. Broken robots, radios, probes and lamps arrive as a pile of
parts. Sort the pile, then fit the parts back in an order the repair sheet allows. Each restored machine wakes on your shelf, and some
bring a short quiet log from their last owner.

## Loop
1. **Sort.** Each drawing slot shows a shape, a number of pins and a band (plain, striped, dotted). Exactly one part in the pile matches
   each slot; the rest are strays. Send each pile part to the tray or the scrap crate. A wrong choice is refused with the reason.
2. **Fit.** The repair sheet lists order lines ("after" and "straight after"). Fit tray parts one by one; a part that breaks a line is
   refused with the reason. Undo is free. Many orders are usually allowed.

## Rules that are proved in tests
- Every job: each slot is matched by exactly one pile part, no stray matches any slot.
- Every job: from every reachable half-built state some legal next part exists (no dead ends), checked by exhaustive search.
- Odd Lots (generated jobs) pass the same proof for many codes.

## Content
30 jobs in 5 crates of 6 (4-5 parts up to 10-11), four machine kinds (robot, radio, probe, lamp, about 13 parts each), 20+ owner logs,
endless Odd Lots by code number. Shelf, Logbook, Parts Catalogue (completion lists). Nothing timed, lost or random in play.

## Goals and easy 100%
Per job stars: Restored, Tidy (no refused move in that attempt), Unaided (no suggestion used). Stars are kept for good; replay any job.
14 achievements, none needs luck or speed. Difficulty (Easy/Normal/Hard) only changes what is shown, never stars or saves.

## Effects (each switchable, all stilled by reduced motion)
Parts slide into the tray, a snap glow on fitting, the finished machine wakes (lights pulse), a small wobble on a refused move, drifting
yard dust. Shared sound cues, off by default. All art is code-drawn SVG.

## Milestones
| # | Milestone | Content |
|---|-----------|---------|
| 1 | Engine | Part library, jobs, builder, solver, save contract, tests |
| 2 | Bench UI | Sorting pile, drawing, repair sheet, fitting, job board |
| 3 | Collections | Shelf, Logbook, Parts Catalogue, goals, 14 achievements |
| 4 | Standard kit | Opening screen, tutorial, settings, About, What's New, keyboard help, light theme, accessibility |
| 5 | Desktop boot and wrap-up | `pc.html`, docs, `register.json`, save fixtures, browser checks |
