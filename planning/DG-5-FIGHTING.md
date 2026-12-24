# Dream game DG-5: optional fights for faster resources

Paper design only, 2026-12-24. From your plan: cozy by default, **no forced combat**, you may seek out fights for faster resources, doing so can bring a retaliation, consequences are fixable, and nothing ends the game. Numbers are starting guesses for paper testing.

## 1. In one line
Choose to take a salvage cache from a machine in the fog: a short, fully visible turn-based puzzle. Win and you get supplies early. Do it often and the fog answers in a way you were told about and can fix.

## 2. Where it lives
- Salvage sites appear only in fog you have already cleared, marked on the map. Nothing comes to you.
- No story page, keeper, building or skill needs a fight. The same supplies come from building tasks and waiting, only slower.
- After a cache is taken it refills when you have finished two building tasks. No clock.

## 3. The fight
**Goal:** switch the machine off. Pull off its plates, then flip its switch. It is stopped, not wrecked.

- Take up to three keepers as helpers. Each has 3 **Grit** and stands **Near, Mid or Far** (all start Mid).
- The machine shows its **next two moves**. Its cycle is fixed per site, with no dice.
- Each turn, give every helper one action, then the machine moves:

| Action | Effect |
|---|---|
| Step | Move one position |
| Work | Near only: pull one plate, or flip the switch once no plates remain |
| Brace | No damage to anyone in that position this turn |
| Skill | The keeper's own trick, once per fight |

| Machine move | Hits (1 Grit) |
|---|---|
| Swipe | Near |
| Stamp | Near and Mid |
| Reach | Far |
| Rest | Nobody |

- Flipping the switch ends the fight at once, before the machine moves.
- A helper at 0 Grit sits down and is done for this fight. They are fine afterwards.
- **No losing:** withdraw or restart at any time for free. Plates already pulled pay a small share of the cache.

| Keeper | Skill |
|---|---|
| Bram | Hold up a door: nobody is hit this turn |
| Sorrel | Cut a cable: pull one plate from Mid |
| Odile | Prop: the machine's move becomes Rest |
| Teasel | Read the manual: see the whole cycle |
| Fitch | Flip the switch from Mid |
| Wenna | Patch up: one helper regains 2 Grit |

### Paper example (tier 1: 3 plates, two helpers, cycle Swipe, Reach, Rest)
| Turn | Shown | Orders | Result |
|---|---|---|---|
| 1 | Swipe | Both wait at Mid | Miss |
| 2 | Reach | Both step Near | Miss |
| 3 | Rest | Both work | 2 plates off |
| 4 | Swipe | One pulls the last plate, the other flips | Off before the swipe |

A careless turn costs 1 Grit, never the fight.

### Tiers and difficulty
| Site | Plates | New thing | Cache (hours of that resource's production) | Stir |
|---|---|---|---|---|
| Tier 1 | 3 | none | 2 | +1 |
| Tier 2 | 5 | Stamp, four-move cycle | 5 | +2 |
| Tier 3 | 7 | a plate that snaps back unless the next is pulled the same turn | 10 | +3 |

You choose **Easy** (three moves shown, 4 Grit), **Normal** (two, 3) or **Hard** (two, 3, one extra plate). It never changes by itself. After a third withdrawal the game may offer Easy once. Every site must be proved winnable by a solver before it ships, with a fewest-turns par for a medal. A suggestion is given only when asked.

## 4. Retaliation
**Stir** is a meter from 0 to 6, always visible. A won fight adds its tier; each finished building task takes away 1.

Before a fight that would reach 6, the game says exactly what will happen and asks: *"This will stir the fog. The sawmill chute will jam. Go on?"* The result happens when you are next in the town, never while you are away. Stir then goes back to 0.

| Consequence | Effect until fixed | Fix (either one) |
|---|---|---|
| Jammed chute | Sawmill output 75% | Sorting belt task, or wood |
| Lamps dimmed | One building 75% | Circuit bench task, or ore |
| Toppled wood pile | Pile must be restacked before use | Log stack task, or a keeper's help |
| Track bent | Mine output 75% | Cart routing task, or wood |
| Fog creeps back | One cleared area hidden | One lantern, placed free |

**Limits, always:**
- One consequence at a time.
- Nothing is destroyed or taken: no building, keeper, page, collected object, skill point or stored supply.
- Output never drops below 75%.
- Every fix is free by doing the task. Paying supplies is the shortcut.
- No countdown: it can stay broken as long as you like.

## 5. Feel
- Dry and quiet. The machines are old tools still doing their last order.
- Shake and sparks can be switched off. No sound needed to play.
- The caretaker never fights. It can name a machine's habit if you ask.

## 6. Build later, in this order
1. One tier 1 site with two helpers, to see whether it is fun.
2. The solver and par.
3. Stir and one consequence.
4. More sites.

## 7. Questions for you
1. Should fight medals count toward the completion percentage? Default: a separate optional shelf, so 100% never needs a fight.
2. Keepers as your helpers, or would you rather go alone with tools they make?
3. Is "switch it off" enough of a fight, or do you want machines that can be broken for more parts (with more Stir)?
