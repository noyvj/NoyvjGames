# Radio Decode build status (handoff file)

Updated after every milestone. Read `planning/radio-decode-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- Folder started with `scripts/new_game.py`.
- M1 Codecs and checks: ciphers.py, dial.py (static and frequencies), msgs_b1.py, messages.py, tools/brute.py + make_words.py + words.txt, tests (round trip, uniqueness, key graph, dial).
- M2 Receiver UI: game.py (handle, save contract), bench.py, bench_view.py, render.py (scope, dial, wheel), toolkit.py, index.html, style.css, settings.js, app-1..4 + app.js, favicon, tests incl. one browser test.
- M3 Bands 2-3: msgs_b2.py (Morse), msgs_b3.py (shift, mirror), Toolkit shelf panel, tests/test_toolkit.py.
- M4 Bands 4-5, hints, goals: msgs_b4.py, msgs_b5.py (50 messages), hints.py, goals.py, goals strip, hint box, tally, difficulty picker. First complete game.
- M5 Standard kit: opening screen, tutorial, About (info.py) with live Wikipedia read + sources.json, What's New + changelog.json, keyboard help, story toggle, optional shared sfx, app-5-kit.js, tests/test_standard_kit.py.
- M6 14 achievements: achievements.py, achievements.json, panel + toast + share, reachability tests and one browser test.
- M7 Desktop boot and wrap-up: pc-config.json, pc.css, pc.js, generated pc.html, register.json (smoke actions), "For the local AI" notes, New Game asks before emptying the local Logbook.

## Next
- Hub registration (not part of this build): copy icons/favicon-radio-decode.svg to the root icons/ folder first, then `scripts/register_game.py radio-decode`.
- Live pass done at 1440x900 and 360x740 on index.html and pc.html with headless Chromium; no real phone, screen reader or signed-in save was tried.

## Open problems / notes
- Local Python is 3.9: no 3.10+ syntax.
- After editing any message run `python3 tools/make_words.py` then `python3 tools/brute.py /usr/share/dict/words`.
