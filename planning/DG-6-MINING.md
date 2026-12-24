# Dream game DG-6: mining mode

Paper design, 2026-12-24. From your plan: a **separate screen opened from a mine building**, with the big skill tree (on the shared skill tree) and bunker sections that become building specialisations. Uses the six mine puzzles you picked. Numbers are starting guesses.

## 1. The screen
Tap the mine in the town; the view drops below ground. One button, **Town**, goes back. Three tabs, fit for 320 px:

| Tab | What you do |
|---|---|
| **Dig** | Solve rock faces, shore tunnels, lay track, move air |
| **Tree** | Spend Insight |
| **Bunker** | Open sealed doors, choose specialisations |

The top of the screen always shows three goals, for example *"Reach level 3"*, *"Buy Lamp Oil"*, *"Open the woodshed door"*. Do them in any order.

## 2. Digging
| Puzzle | Job in the mine | Gives |
|---|---|---|
| Vein deduction | The main dig: numbers on the edges, find the veins | Ore, Stone, Insight |
| Shoring | No tunnel span too long: opens each new level's tunnel | A level |
| Cart routing | Track from face to lift; your best route sets ore per hour | Income |
| Ventilation | Air to every working room before going deeper | A level |
| Assay | Find the odd sample on a balance | A named find for the collection |
| Bunker rooms | The door locks: logic, symbols or sequences | A specialisation |

- **A shift** is three faces, about 5 to 15 minutes. Stop any time; a face saves as it is.
- **Going deeper:** five levels, faces from 5x5 to 10x10. Each face has exactly one answer that line logic reaches, proved before it ships.
- **Optimising, if you like:** medals for no empty digs, shorter track, fewer props.
- **No danger:** no cave-ins, timers, energy or breakage. A wrong dig shows bare rock; it only costs the medal.
- **While you are away** the carts keep running at your best rate, up to 72 hours. A full bin just waits.

**Resources:** three at the start (Stone, Ore, Insight). Glowstone appears on level 3 and Old Parts on level 4; more can follow with later levels.

## 3. The skill tree
- Uses `shared/skill-tree.js` / `shared/skill_tree.py` as they are: nodes with `id`, `branch`, `cost`, `requires`; currency **Insight**.
- **No free refund.** "Move a point" takes back one node nothing else needs, for some Ore. The game calls the shared `refund` and charges the fee; the component's own refund buttons stay off.
- Insight comes only from first solves: 60 faces (1 each), 24 level puzzles (1 each), 6 bunker doors (3 each) = **102**, exactly the cost of the whole tree. Buying everything needs no grinding.
- No node solves a puzzle for you. Assists are switches you can turn off.
- Six branches and 42 nodes at launch; new branches join with new levels.

### Faces
| id | Name | Cost | Needs | Effect |
|---|---|---|---|---|
| f1 | Sharp Pick | 1 | - | A little more ore per face |
| f2 | Chalk Marks | 1 | f1 | Extra mark symbol for your own notes |
| f3 | Line Tally | 2 | f2 | Assist: finished numbers grey out |
| f4 | Stone Sorter | 2 | f2 | Empty rock gives Stone |
| f5 | Two Shifts | 3 | f3 | Keep two faces open at once |
| f6 | Rich Eye | 3 | f4 | Clean faces give bonus ore |
| f7 | Master Face | 5 | f5, f6 | Opens a set of large picture seams |

### Timbering
| id | Name | Cost | Needs | Effect |
|---|---|---|---|---|
| t1 | Good Props | 1 | - | Shoring uses less wood |
| t2 | Braces | 1 | t1 | New piece: a brace |
| t3 | Span Rule | 2 | t2 | Assist: shows each span's length |
| t4 | Old Arches | 2 | t2 | New piece: a stone arch |
| t5 | Sound Roof | 3 | t4 | Shored levels produce more |
| t6 | Gallery | 3 | t3 | A display gallery for finds |
| t7 | Deep Frame | 5 | t5, t6 | A hidden side level |

### Rails
| id | Name | Cost | Needs | Effect |
|---|---|---|---|---|
| r1 | Oiled Wheels | 1 | - | Ore per hour up |
| r2 | Second Cart | 1 | r1 | Ore per hour up again |
| r3 | Switch Points | 2 | r2 | New piece: a switch |
| r4 | Longer Bin | 2 | r2 | Stores more while you are away |
| r5 | Lift Winch | 3 | r3 | Ore arrives sooner when you return |
| r6 | Night Run | 3 | r4 | Carts also bring Stone |
| r7 | Loop Line | 5 | r5, r6, t5 | Best route counts for every level |

### Air
| id | Name | Cost | Needs | Effect |
|---|---|---|---|---|
| a1 | Hand Fan | 1 | - | Ventilation uses fewer ducts |
| a2 | Vent Doors | 1 | a1 | New piece: a door |
| a3 | Draught Sense | 2 | a2 | Assist: draws where air flows |
| a4 | Big Fan | 2 | a2 | One fan reaches further |
| a5 | Warm Galleries | 3 | a4 | The healer can grow moss below |
| a6 | Quiet Shaft | 3 | a3 | Shows the draught from the unmapped room |
| a7 | Deep Breath | 5 | a5, a6 | Opens level 5's far side |

### Assay
| id | Name | Cost | Needs | Effect |
|---|---|---|---|---|
| s1 | Fine Scales | 1 | - | One extra weighing |
| s2 | Sample Trays | 1 | s1 | A shelf for found samples |
| s3 | Loupe | 2 | s2 | Sources and notes on each find |
| s4 | Smelter | 2 | s2 | Turn ore into ingots |
| s5 | Gift Stones | 3 | s3 | Polish finds into keeper gifts |
| s6 | Alloys | 3 | s4 | Ingots for better tools |
| s7 | Strange Metal | 5 | s5, s6 | Identify the caretaker's core metal |

### Lamps and the deep
| id | Name | Cost | Needs | Effect |
|---|---|---|---|---|
| l1 | Lamp Oil | 1 | - | See one tile further into unexplored rock |
| l2 | Spare Lantern | 1 | l1 | Mark a spot to return to |
| l3 | Lock Lore | 2 | l2 | A notebook of lock symbols |
| l4 | Old Maps | 2 | l2 | Shows where doors are |
| l5 | Door Oil | 3 | l3 | Doors reopen their puzzle for replay |
| l6 | Glow Sense | 3 | l4 | Glowstone on lower faces |
| l7 | The Long Dark | 5 | l5, l6, a3 | A last chamber with a ledger page |

## 4. Bunker sections become specialisations
Six sealed sections, one for each launch keeper's building. Opening a door offers **two** specialisations for that building. Pick one; **swap later** for some Stone and Ore, so both can be tried.

| Door | Level | Building | Either | Or |
|---|---|---|---|---|
| The core room | 2 | Mine | Deep seams: more named finds | Wide gallery: more ore per hour |
| The woodshed | 2 | Sawmill | Charcoal: wood becomes mine fuel | Fine timber: rare wood for gifts |
| The drafting room | 3 | Builder's workshop | Stonework: a third floor | Timberwork: buildings cost less |
| The stacks | 3 | Library | Archive: extra clues on ledger pages | Map room: wider fog reveal |
| The cold ward | 4 | Healer's hut | Still room: gift ingredients | Rest house: stronger keeper perks |
| The machine hall | 4 | Robotics bench | Clockwork: research runs faster | Salvage bench: more from fog parts |

- The core room is the last step of the miner's quest (DG-4).
- A door for a building you have not raised waits, and says what it needs.
- No specialisation is needed for a story page.

## 5. Build later, in this order
1. Vein deduction on its own (it is also a standalone puzzle game).
2. The screen, one level, cart income.
3. The tree.
4. Shoring, air, assay.
5. Doors and specialisations.

## 6. Questions for you
1. Are 72 hours of away production generous enough, or should the bin never fill?
2. Is "swap a specialisation for a small cost" right, or should the first choice stick until a story point?
3. Should Insight also come from endless practice faces? Default: no, so the tree stays finite and complete.
