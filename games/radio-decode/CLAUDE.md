# Radio Decode

Seed: `planning/radio-decode-plan.md`. Personal project, no BCM tag, working title. Started 2026-10-13 with `scripts/new_game.py`.
Read the plan first: it holds the design every milestone follows. Then `BUILD-STATUS.md` here.

## One-line pitch
Source: the Quick ideas round (A11), owner-approved: "decode binary, hex and simple ciphers from a drifting signal, each message a short log entry." Checked against `PLAYER-PROFILE.md`: computers and coding as interests, a radio-signal story sketch, quiet tragic-but-gentle characters, notebook-style collecting, short wins forming a story, a hint ladder, working things out themselves, no timers, nothing lost. Personal project, no BCM tag, working title.

## Stack
- Pyodide Python, plain HTML/CSS, no build step. Engine modules are plain Python with no DOM (the Signal / Lexis
  pattern): `game.py` is the entry point (`handle(json) -> json`, plus `get_state()` / `load_state()` for the
  shared save widget); `app.js` is glue only.
- No audio files. Nothing timed, nothing lost, no luck needed for 100% (the site's standing rules).

## Milestones
| # | Milestone | Content | Status |
|---|-----------|---------|--------|
| 1 | Codecs and checks | Encoders and decoders, noise function, band data, band 1 (10 messages) with round-trip and uniqueness tests | Done |
| 2 | Receiver UI | Dial, scope, decoder bench, helper tools, Logbook entry, save contract. Playable slice | Done |
| 3 | Bands 2-3 | 20 more messages, Morse, shift wheel, Atbash, Toolkit shelf | Done |
| 4 | Bands 4-5, hints, goals | 20 more (50), rail, reverse, two-step, keyword ciphers, hint ladder, three-goals strip. First complete game | Done |
| 5 | Standard kit | Opening screen, tutorial, About with Sources, What's New, keyboard help, confirm dialogs, light theme, accessibility | Done |
| 6 | Achievements | 14 achievements, panel and toast, manifest, reachability test | Done |
| 7 | Desktop boot and wrap-up | `pc-config.json`, `pc.css`, `pc.js`, generated `pc.html`, docs, changelog | Done |

## Working conventions
- Commit + tag per milestone: `git commit -m "Milestone N: <name>"` then `git tag radio-decode-milestone-0N`.
- Update the Status column as work happens, and `BUILD-STATUS.md` after every milestone.
- Hub registration is a separate step (`games/radio-decode/register.json`, then `scripts/register_game.py radio-decode`).

## For the local AI (exact names; checked against the code)
- File map: `game.py` (entry: `handle(json) -> json`, `get_state()`, `load_state(d)`); engine modules in `ENGINE_MODULES` (top of `app-1-core.js`, dependencies first): `ciphers dial msgs_b1 msgs_b2 msgs_b3 msgs_b4 msgs_b5 messages toolkit bench render bench_view hints goals info achievements`; page scripts `app-1-core.js app-2-receiver.js app-3-bench.js app-4-panels.js app-5-kit.js app.js`, `index.html`, `style.css`, `settings.js`, `pc-config.json` + `pc.js` + `pc.css` (`pc.html` is generated), `tools/` (uniqueness check, never loaded).
- Actions of `handle()`: `open`, `reset`, `band {band}`, `tune {pos, live}`, `turn {by}`, `jump {id}`, `next`, `decoder {slot, name}`, `setting {slot, shift | key}`, `read {i, letter, all}`, `clear`, `file`, `hint`, `difficulty {level}` (easy normal hard). A refused request comes back as a normal view with `"ok": false` and a `message`; an unknown action returns `{"error": ...}`.
- View keys (the whole reply): `ok message receiver bench verdict totals tally logbook toolkit goals difficulty info achievements achievements_summary hint`.
- `get_state()` keys (only non-default ones; a fresh game is `{}`): `schema band pos captured filed wrong benches rungs tally achievements_earned` (`achievements_earned` is written, never read back).
- Message ids: `n01`-`n10` (bits, hex), `d01`-`d10` (Morse), `s01`-`s10` (shift, mirror), `c01`-`c10` (rail, reverse, two-step), `l01`-`l10` (keyword). A message's `layers` are listed in encoding order; the player undoes them last first.
- After editing any message: `python3 tools/make_words.py`, then `python3 tools/brute.py /usr/share/dict/words`, then the tests. A keyword message's `key_from` must be an earlier message that says the word.
- Browser keys: `radio-decode:state` (local save), `radio-decode:state-backup`, `radio-decode:before-new`, `radio-decode:match`. Desktop changes: edit `pc-config.json`, `pc.css` or `pc.js`, then rebuild `pc.html` with `build("radio-decode", cfg)` from `scripts/generate-pc-pages.py`.
- Do not: invent a view key or action, edit `pc.html` by hand, add a clock, randomness or timer, or tell anything by colour alone.
