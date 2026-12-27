# Observatory and radio tower puzzles (TODO-NEXT DP-OB-1 to DP-OB-6)

The dream game's observatory puzzles (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the library
puzzles (`planning/library-plan.md`). Not on the hub yet: the owner checks the feel first. All names and text are invented.

| TODO | Folder | Working title | Puzzle | Levels | What a solved level gives |
|---|---|---|---|---|---|
| DP-OB-1 | `games/observatory-starmap/` | Almanac Figures | One unbroken line through stars by rules about reach, star shapes, crossing and ringed stars | 20 | an almanac page |
| DP-OB-2 | `games/observatory-tuning/` | Two Needles | Turn two coupled knobs until both needles are full | 20 | a station card |
| DP-OB-3 | `games/observatory-decode/` | Loop Listener | Lay overlapping snatches round a looping signal and read it | 20 | a message |
| DP-OB-4 | `games/observatory-aiming/` | Dish Track | Plan one dish turn a beat to meet moving sources | 20 | a recording |
| DP-OB-5 | `games/observatory-lenses/` | Lens Stack | Put lenses and wedges in a tube so a beam lands on the sensor | 20 | a restored telescope |
| DP-OB-6 | `games/observatory-catalogue/` | Night Plates (BIG) | Slide night plates into line, then mark what moved | 30 | a catalogue entry |

Kept apart from the older games: Constellations counts lines at numbered stars (this draws one ordered line by rules), Radio Decode applies ciphers
to one message (Loop Listener rebuilds a ring from pieces), Signal listens at squares of a grid (Two Needles turns coupled knobs), Slingshot plans
burns under gravity (Dish Track is a turn-by-beat plan on a flat sky), Mirror Lab steers one beam on a 2D bench (Lens Stack bends two edge rays along
a tube), Anomaly Catalogue compares two room pictures (Night Plates aligns shifted plates and tracks motion).

Every level is proved solvable by each game's tests (starmap, tuning, decode and catalogue have exactly one answer; aiming and lenses also prove
the best result: fewest motor turns, fewest lenses; tuning's best is the careful click count).

## Shared
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py`, unchanged.
- `shared/observatory_core.py` and `shared/observatory-words.js` are the only additions: the reset message, done and locked wording, little brass
  instruments for the collection, and a dome, mast and stars among the pines.

## Before putting them on the hub
`python3 scripts/register_game.py observatory-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`observatory_core.py`, `workshop-kit.js`, `observatory-words.js`, `workshop-settings.js`, `workshop.css`. The smoke harness, server catalogue name,
size budgets and save fixtures are already in place.

## Feel questions for the owner
- Two Needles with separate knobs (the first band) is very easy. Is that the right first step?
- Lens Stack can be solved by trying slots. Are the rings and the fewest-lens goal enough to make you reason about the rays?
- Night Plates' rings make lining up visual. Is the marking step the interesting part, or should later sections slide further than one square?
