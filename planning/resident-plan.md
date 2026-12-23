# The resident: a small AI character who plays Signal, remembers, dreams and writes a diary

Groundwork written 2026-12-23 from the owner's brief and answers. Nothing is built yet. Name: **Ohm** (a small anxious repair robot stuck in the radio room). Inspiration: Pino (pinos.world), but much smaller.

## What it is for
Company and motivation for the owner while building; ideas and dreams, not playtesting. Few or no human visitors. Version 1 is text only: no art, animation, extra games or mood visuals (the owner stalls at the visual stage: push back on any such scope).

## Decisions (owner answers, 2026-12-23)
- **Runs on the owner's Mac**, started by hand at first (a timer later). Not GitHub Actions, not the backend.
- **The model is local and free.** The model call is behind one small interface with three providers: `fake` (templates, for tests, costs nothing), `ollama` (host and model are settings, so it can point at the Mac or the Alienware laptop's Ollama), and `claude` (optional, paid, off by default). The owner is setting the Alienware back up; Ollama is NOT installed on the Mac and the owner said not to install it (use fake mode until the Alienware answers).
- **Everything private.** State, memories, diary, dreams, wishes and the usage log live in the owner notes store (`PUT/GET /owner/notes/resident-state`, `resident-diary`, `resident-usage`; 1 MB each, written with the admin token the Mac already has in `.ai-admin-token`). The diary page `resident.html` is behind `shared/owner-gate.js` and is linked from the owner-only menu (`shared/owner-links.js`), so it shows up only when signed in as `noyvj`. The repo only holds code and the persona prompt (public is fine).
- **Character: Ohm.** Literal, precise, a little apologetic, keeps tallies of its own mistakes, hates being wrong. Starting biases: favourite game Signal, a grudge against one corner of the grid, an irrational dislike of sums of 7. These shift slowly. Never guilts the owner for being away.
- **First game: Signal** (DOM-free engine `signal_actions.handle_dict`, five-minute puzzles, daily seed plus practice, settable clock). In v1 "what to play" means which Signal mode (daily easy, daily hard, practice) its mood picks. Each later game is one adapter file (Station Medic next). A game adapter lists the legal moves from the view, strips anything a player could not see (the hidden answer), and every move the model picks is checked against that list and then by the engine.
- **Caps (no money, so counts and time):** 40 moves per game, 80 model calls per wake, 2 wakes per day, every call and its seconds logged. A manual "wake up now" button/command exists from the first step; the scheduled timer comes last.
- **Wishes:** dreams are unlimited (a journal the owner can use or ignore). Only ONE wish is active at a time; a new one is blocked until the owner finishes or dismisses it with buttons on the owner page. When the owner builds a wish, the next wake notices (the wish names what to look for), plays it and reacts. It only requests; it never changes code or the site.
- **Moods:** three numbers, boredom, curiosity, attachment, changed by what happens in games (a surprise raises curiosity, a repeat raises boredom, a long streak with a favourite raises attachment) and read when it picks what to play and what to write.
- **Dreams** combine 2 or 3 real memories into one strange idea. Every dream must quote the memory ids it used; the code rejects a dream that cites none (guards against generic ideas, and against weak small models).

## Version 1 steps (each ends in something visible)
1. Headless Signal runner, game adapter and a fake player: a text transcript of a whole game.
2. State, three moods, biases and a memory store (JSON, tested): the state file changes after each run.
3. Fake-AI diary written from templates, the usage log and a manual wake command: a diary file appears.
4. Owner-notes sync and the owner-gated `resident.html` diary page, linked from the owner menu: open it in the browser.
5. The model interface with the Ollama and Claude providers, caps and logging; stub-server tests; the live test waits for the Alienware: a real diary entry.
6. Remember (1 or 2 specific moments per session) and dream (citation-checked) with a dream journal.
7. The single active wish, owner buttons, and noticing a built wish.
8. The schedule (launchd on the Mac, or Task Scheduler on the Alienware) once a day, and the notes for the owner.

## Parked for later (LATER.md, not v1)
A second game, art, animation, mood visuals, chat or visitors, public diary.

## Risks
Small local models write generic ideas (mitigated by the citation rule and by pointing the dream step at the Alienware's larger model); the owner gate hides the page client-side only (the data is protected by the backend); the Mac must be on for a wake.
