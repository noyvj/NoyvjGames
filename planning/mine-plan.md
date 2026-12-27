# Mine and bunker puzzles (TODO-NEXT DP-MI-1 to DP-MI-6)

The dream game's mine puzzles (`planning/DREAM-GAME-PLAN.md`), built as six small games of their own first, the same way as the builder's workshop
(`planning/workshop-plan.md`) and sawmill (`planning/sawmill-plan.md`) puzzles. Not on the hub yet: the owner checks the feel first.

| TODO | Folder | Working title | Puzzle | Levels | Best result | What a solved level gives |
|---|---|---|---|---|---|---|
| DP-MI-1 | `games/mine-veins/` | Vein Survey | Find straight ore veins from row and column totals (BIG) | 30 | none | a sample |
| DP-MI-2 | `games/mine-shoring/` | Shoring | Place props so no tunnel span is too long | 20 | fewest props | a shored gallery |
| DP-MI-3 | `games/mine-cart/` | Cart Line | Lay straights, curves and switches from the faces to the lift | 20 | fewest pieces | a cart line |
| DP-MI-4 | `games/mine-air/` | Air Ways | Turn duct sections so the fans' air reaches every working room | 20 | fewest turns | a working room aired |
| DP-MI-5 | `games/mine-assay/` | Assay Bench | Find the odd sample on a balance | 20 | fewest weighings | an assay stamp |
| DP-MI-6 | `games/mine-bunker/` | Sealed Doors | Code, symbol, lever and sequence locks (BIG) | 30 | opened cleanly | a fitting; each section a specialisation |

## Shared
- `shared/workshop_core.py`, `workshop-kit.js`, `workshop-settings.js`, `workshop.css` and `shared/tests/workshop_checks.py` are used unchanged.
- `shared/mine_core.py` and `shared/mine-words.js` are the only mine additions (reset message, done and locked wording, ore crystals).

## Before putting them on the hub
`python3 scripts/register_game.py mine-<name>` per game, then add to `sw.js` the shared files the script does not list: `workshop_core.py`,
`mine_core.py`, `workshop-kit.js`, `mine-words.js`, `workshop-settings.js`, `workshop.css`.

## Feel questions for the owner
- Vein Survey's 7 by 7 faces give squares of about 42px on a 360px phone (just under the site's 44px), and its row totals are narrower still.
- Assay Bench's balance always gives the hardest result, so it feels stubborn. Is that the right "no luck" feel, or should it have a fixed odd sample?
- Sealed Doors opens with four lock kinds mixed in every section. Should each section (specialisation) instead keep to one kind?
- A section's specialisation is an achievement and `rules.specialisations()` for now; the buildings will read it in the dream game.
