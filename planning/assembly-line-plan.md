# Assembly Line (working title): groundwork (TODO-NEXT R4-M-3)

## One-line pitch
Lay out a little conveyor-belt machine on a toy workshop floor, turn raw stock into the ordered toy, then rebuild it leaner, smaller or cheaper.

## Mood
A small, warm toy works after hours. Clunks and puffs, nothing timed, nothing lost: a line that does not work just says where it stopped.

## The puzzle (one order)
- A floor of squares (up to 7 by 7) with fixed **feeders** (raw wood block, tin sheet, wire or cloth), one **loading dock** and sometimes pillars.
- The player places pieces, each facing one of four ways:
  - **Belt** (1 square, moves 1, cost 1), **Long belt** (3 squares, moves 3, cost 4), **Thrower** (1 square, tosses 2, over anything, cost 4).
  - **Machines** (saw, lathe, press, roller, drill, winder, shears, three paints): **small** (1 square, cost 6) or **bench** (2 squares, cost 3).
  - **Combo** machines (two operations in 1 square, cost 13) and the **Joiner** (two parts in, one out, cost 5).
- **Run the line**: the engine walks every part square by square. If the right toy reaches the dock the design is shipped and filed.
- Three figures for every design: **parts** (pieces placed), **space** (squares covered), **cost** (coins). These pull different ways: long
  belts save parts, throwers and small machines save space, plain belts and bench machines save coins.

## Medals
Each order has a Lean (parts), Compact (space) and Thrifty (cost) target. Each target is the true best value, found by a complete search
(`tools/solver.py`); one reference design per medal is stored and replayed by the tests, so every medal is reachable. Medals may be won with
different designs and are kept for good. No medal depends on luck, speed or difficulty.

## Collecting
- **Toy Shelf**: 36 different toys, one per order, six chapters, all open from the start.
- **Design Book**: every working design you run is kept, with its figures and medals, and can be put back on the floor.
- **Parts Cabinet**: every shape ever delivered (on orders or the Free Floor).
- 108 medals and 14 achievements, none losable.

## Many ways to play
Just ship the toys; chase one kind of medal; rebuild for all three; fill the Design Book; experiment on the **Free Floor** (every machine, four
feeders, anything that reaches the dock goes in the Parts Cabinet); Easy/Normal/Hard (how much of the line is previewed while you build);
tap or keyboard; Classic or Desktop. Suggestions only on request (where to look, what piece, place it).

## Standard kit
Opening screen, tutorial, save widget, achievements, changelog, sources (generated sound), settings with a switch for every effect (moving
belts, parts riding the line, machine puffs, shake on a jam, delivery stamp), light theme, keyboard help, accessibility (nothing told by colour
alone), Desktop boot.

## Stack
Pyodide Python, DOM-free engine (`game.handle(json) -> json`), thin JS glue, engine-built SVG only. No image or audio files.

## Folder milestones
1. Engine: items, pieces, line simulation, solver, 36 orders with proved targets, save contract.
2. Floor UI: palette, placing, running, replay, suggestions, order board.
3. Collections: Design Book, Toy Shelf, Parts Cabinet, medals, Free Floor, achievements.
4. Standard kit.
5. Desktop boot, docs, register.json, fixtures, browser checks.

Not in scope: hub registration (done at merge time), any timer, any money you can run out of, roguelike or deck-builder mechanics.
