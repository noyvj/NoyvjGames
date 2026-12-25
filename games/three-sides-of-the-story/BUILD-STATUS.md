# Three Sides of the Story build status (handoff file)

Updated after every milestone. Read `planning/three-sides-of-the-story-plan.md`, `CLAUDE.md` here, then this file. Hub registration is NOT part of this build.

## Done
- M1 Engine; M2 Thread UI; M3 Dev and Rosa, Compare, hints, goals; M4 Council, notebook; M5 standard kit; M6 achievements; M7 Desktop boot.
- `register.json` is written (tags quick + civilization, session medium). Favicon: `icons/favicon-three-sides-of-the-story.svg`.

## Next
- Hub registration (Claude): `python3 scripts/register_game.py three-sides-of-the-story`; TODO QI-28-R. It also adds the share-meta and JSON-LD blocks.

## Open problems / notes
- `local-ai/incoming/three-sides-of-the-story-m1.txt` (and TODO QI-28-1..7 marked "local AI") is superseded by this build: remove it from the queue.
- The plan says the Council is both "open from the start" (section 5) and opens after a view (section 2): built open from the start.
- The plan's "stats reset on rewind" and "flags" work by replaying answers; nothing else is stored per step.
- The story text has not been play-read by the owner.
