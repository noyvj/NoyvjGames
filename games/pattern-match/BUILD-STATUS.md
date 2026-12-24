# Pattern Match build status (handoff file)

Updated after every milestone. Read `planning/pattern-match-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Engine: `matcher.py`, `check.py`, `tapes_1..6.py` + `tapes.py` (all 36 tapes already written and proved), `toolbox.py`, `tools/shortest.py`, tests.

- M2 Receiver UI: `game.py`, `index.html`, `app*.js`, `style.css`, save contract, browser tests.
- M3 Chapters 2-4, Toolbox, hint ladder, three goals. M4 chapters 5-6 and Practice Static (`gen.py`).

- M5 Standard kit (opening screen, tutorial, settings, About with live reads, What's New, keyboard help, light theme), browser-checked.
- M6 14 achievements, manifest, reachability tests.

## Next
- M7 Desktop boot, register.json, docs.

## Open problems / notes
- The plan asks that removing any keep or drop line lets a wrong pattern pass. With 3-6 wrong patterns and 8-16 lines per tape that cannot hold;
  what is tested instead is that every visible line is told apart by some tempting wrong pattern or cut of the answer (see tests/test_tapes.py).
- Par is the shortest pattern tools/shortest.py knows (the tape's "short" entry), which can be shorter than the readable answer.
