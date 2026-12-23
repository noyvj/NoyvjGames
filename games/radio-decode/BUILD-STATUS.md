# Radio Decode build status (handoff file)

Updated after every milestone. Read `planning/radio-decode-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Codecs and checks: ciphers.py, dial.py (static and frequencies), msgs_b1.py, messages.py, tools/brute.py + make_words.py + words.txt, tests (round trip, uniqueness, key graph, dial).
- M2 Receiver UI: game.py (handle, save contract), bench.py, bench_view.py, render.py (scope, dial, wheel), toolkit.py, index.html, style.css, settings.js, app-1..4 + app.js, favicon, tests incl. one browser test.

## Next
- M3 Bands 2-3.

## Open problems / notes
- Local Python is 3.9: no 3.10+ syntax.
- After editing any message run `python3 tools/make_words.py` then `python3 tools/brute.py /usr/share/dict/words`.
