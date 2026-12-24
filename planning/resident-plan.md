# The resident: a small AI character who plays Signal, remembers, dreams and writes a diary

Groundwork written 2026-12-23 from the owner's brief and answers. Nothing is built yet. Name: **Ohm** (a small anxious repair robot stuck in the radio room). Inspiration: Pino (pinos.world), but much smaller.

## What it is for
Company and motivation for the owner while building; ideas and dreams, not playtesting. Few or no human visitors. Version 1 is text only: no art, animation, extra games or mood visuals (the owner stalls at the visual stage: push back on any such scope).

## Decisions (owner answers, 2026-12-23)
- **Runs on the owner's Mac**, started by hand at first (a timer later). Not GitHub Actions, not the backend.
- **The model is local and free.** The model call is behind one small interface with three providers: `fake` (templates, for tests, costs nothing), `ollama` (host and model are settings, so it can point at the Mac or the Alienware laptop's Ollama), and `claude` (optional, paid, off by default). The owner is setting the Alienware back up; Ollama is NOT installed on the Mac and the owner said not to install it (use fake mode until the Alienware answers).
- **Everything private.** State, memories, diary, dreams, wishes and the usage log live in the owner notes store (`PUT/GET /owner/notes/resident-state`, `resident-diary`, `resident-usage`; 1 MB each, written with the admin token the Mac already has in `.ai-admin-token`). The diary page `resident.html` is behind `shared/owner-gate.js` and is linked from the owner-only menu (`shared/owner-links.js`), so it shows up only when signed in as `noyvj`. The repo only holds code and the persona prompt (public is fine).
- **Character: Ohm, the Optimizer** (see Playstyles below). Literal, precise, a little apologetic, keeps tallies of its own mistakes, hates being wrong. Starting biases: favourite game Signal and a grudge against one corner of the grid. NO built-in irrational dislike (owner, 2026-12-23): dislikes are LEARNED from play instead, for example 'I usually lose when I try row 5, so now I am wary of row 5'. These shift slowly. Never guilts the owner for being away.
- **First game: Signal** (DOM-free engine `signal_actions.handle_dict`, five-minute puzzles, daily seed plus practice, settable clock). In v1 "what to play" means which Signal mode (daily easy, daily hard, practice) its mood picks. Each later game is one adapter file (Station Medic next). A game adapter lists the legal moves from the view, strips anything a player could not see (the hidden answer), and every move the model picks is checked against that list and then by the engine.
- **Caps (no money, so counts and time):** 40 moves per game, 80 model calls per wake, 2 wakes per day, every call and its seconds logged. A manual "wake up now" button/command exists from the first step; the scheduled timer comes last.
- **Wishes:** dreams are unlimited (a journal the owner can use or ignore). Only ONE wish is active at a time; a new one is blocked until the owner finishes or dismisses it with buttons on the owner page. When the owner builds a wish, the next wake notices (the wish names what to look for), plays it and reacts. It only requests; it never changes code or the site.
- **Moods:** three numbers, boredom, curiosity, attachment, changed by what happens in games (a surprise raises curiosity, a repeat raises boredom, a long streak with a favourite raises attachment) and read when it picks what to play and what to write.
- **Dreams** combine 2 or 3 real memories into one strange idea. Every dream must quote the memory ids it used; the code rejects a dream that cites none (guards against generic ideas, and against weak small models).

**Confirmed by the owner 2026-12-23:** the first resident is Ohm, the Optimizer; v1 stays Signal only (a second game comes after v1 works, not before).

## Playstyles (owner request 2026-12-23: characters are gamer styles, not just quirks)
Each resident is built on one playstyle, and it is happiest when a game lets it play that style to the full. The style is DATA (a small profile file), so more residents can be added later without new code; v1 builds one.
- **Style profile:** a handful of weights (efficiency, risk, novelty, completion, exploit-seeking, randomness) that shape (1) the persona prompt, (2) which legal move it leans toward, (3) which game or mode it picks, (4) what it remembers (the moments where its style paid off or was blocked), (5) what it dreams (ideas that would give its style more room).
- **Style fit:** each game adapter reports a few plain measurable signals per session (par beaten, pings used against par, repeated or boundary-probing moves, odd one-off choices, fraction cleared) and an authored **affordance table** says how much that game or mode rewards each style (for example Signal: efficiency high, completion medium, exploit-seeking low, randomness low). Fit is computed by our code, never by the model. High fit raises attachment and curiosity ("flow"); a game with no outlet for the style raises boredom and pushes it to pick something else. Low fit is written up as a complaint or wish, never as guilt.
- **Styles to choose from** (the owner's list, extended): Optimizer (min-max, par, waste is pain), Breaker (probes edges, hunts exploits and unintended solutions; reports what it finds as a wish or bug note), Chaos (plays for the strange outcome, hates the obvious line), Completionist (finishes everything, lists, percent), Explorer (new corners, new modes, never repeats), Speedrunner (fewest moves, fastest route), Storyteller (plays for scenes and names things), Planner (long plans, hates surprises), Cautious (never risks a loss, restores often).
- **Mapping of the earlier ideas:** Ohm = Optimizer (v1 default), Marlow the gull = Chaos, Wick the moth = Explorer; a new Breaker would be a small gremlin ("Pry", working name).
- **Safety for the Breaker and Chaos styles:** every resident plays only on its own local copy of an engine through the adapter's legal-move list. It never posts to the live backend, leaderboards, ratings or community pools, and it never edits code or saves; what it breaks is reported as a note in the diary and wishes.
- **Honest limit:** one deterministic puzzle (Signal) gives Breaker and Chaos little to exploit. Style shows best across several games or modes, so the second game (Station Medic) is the first thing to bring forward after v1 if the owner wants a Breaker or Chaos resident.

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

## Owner decisions (answered 2026-12-23)

The owner answered these on the ideas sheet; "yes" means the recommended answer is accepted.

- **Re1** Resident (Ohm): the authored table of how much each Signal mode rewards each playstyle (`resident/affordances.py`) holds my own guesses with a reason per mode. Do you want to review it, or is it fine for now?
  Decision: fine for now. Say "review" and I will list the table in plain words.
- **Re2** Resident (Ohm): Ohm's irrational dislike is "row 5", and the fake player opens on E5, so the dislike fires in almost every game. Keep it, or change it to something rarer (for example sums of 7)?
  Decision: OWNER OVERRIDE (answer: no): Don’t give it an irrational dislike for now. Maybe it can learn “I usually lose if I try row 5 so now I’m scared to even use row 5” or something as it plays | recommendation was: change it to sums of 7, which is rarer and matches the plan. Say "keep" to leave row 5.

## Added by the owner, 2026-12-24
- **Game catalogue (RES-9).** A summary of all current and planned games, generated from the repo's docs, that residents can read.
- **Requests (RES-10).** From the catalogue a resident may ask for access to a game, ask for something new, or ask for anything else. The owner approves or dismisses each on `resident.html`. A request never changes code or the site. Playing a game still needs an adapter for it, so an approved access request for a game without one tells the owner what to build.
- **Own account and saves (RES-11).** Each resident has its own site account and uses the normal save system. This narrows the earlier safety rule: a resident may write its own account's save slots and nothing else on the live backend (still no leaderboards, ratings or community pools). The owner creates the account; the sign-in lives in a gitignored file, never in the repo. Its saves should be marked as test data so they do not skew community statistics.
