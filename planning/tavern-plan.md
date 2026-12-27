# Tavern and meeting hall puzzles (TODO-NEXT DP-TA-1 to DP-TA-6)

The dream game's tavern puzzles (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the observatory puzzles
(`planning/observatory-plan.md`). Not on the hub yet: the owner checks the feel first. All names, people, stories and songs are invented.

| TODO | Folder | Working title | Puzzle | Levels | What a solved level gives |
|---|---|---|---|---|---|
| DP-TA-1 | `games/tavern-seating/` | The Long Table | Seat guests so every house rule holds and the most wishes are granted | 20 | a merry supper |
| DP-TA-2 | `games/tavern-tales/` | Three Tellings | Order an evening's events from tellers who each distort it in one known way | 20 | a story in the book |
| DP-TA-3 | `games/tavern-voices/` | Overheard at the Stove | Give remarks back to regulars by habits read from the words | 20 | a mug on the hooks |
| DP-TA-4 | `games/tavern-table/` | Keeper's Table | Beat a perfect, predictable keeper at coaster and skittle games | 20 | a chalk mark |
| DP-TA-5 | `games/tavern-verse/` | Singer's Verses | Reorder song lines by beats, rhyme, sentence stops and notes | 20 | a song for the book |
| DP-TA-6 | `games/tavern-rumours/` | Who Started It | Find who started each rumour from who tells whom and what was heard | 20 | a settled rumour |

Kept apart from the older games: Feast Plan and Housing Board place to satisfy tastes (The Long Table is about who sits where round one table, with
must rules and a proved happiest seating), Memory Archivist orders scraps from time and reference clues (Three Tellings reads whole tellings through
a teller's habit), Saboteur Puzzle reasons about who lies (Overheard reads habits off the wording), Last Line is tower defence (Keeper's Table is a
turn-taking take-away game), Shelf Labels is clue placement (Singer's Verses fits lines to a metre and rhyme shape), Signal and Constellations
have no spreading (Who Started It runs talk backwards over a map).

Every level is proved solvable by each game's tests. Tales, voices, verses and rumours have exactly one answer; seating proves the fewest wishes
left out, and the table games the fewest turns against this keeper.

## Shared
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py`, unchanged.
- `shared/tavern_core.py` and `shared/tavern-words.js` are the only additions: the reset message, done and locked wording, little mugs for the
  collection and a lamp-lit inn among the pines.

## Before putting them on the hub
`python3 scripts/register_game.py tavern-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`tavern_core.py`, `workshop-kit.js`, `tavern-words.js`, `workshop-settings.js`, `workshop.css`. The smoke harness, server catalogue name,
size budgets and save fixtures are already in place.

## Feel questions for the owner
- Overheard at the Stove: are habits read from the words fair on a phone, or is counting words tiresome?
- Keeper's Table: should the keeper's reply be shown more slowly than in the turn list?
- Who Started It: the map lets you try starters and watch the spread. Too easy, or the right way to play?
