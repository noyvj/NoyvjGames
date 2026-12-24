# Co-op world code (Z-16 pilot, Canopy): the merge rules

Written before the code. `coop.py` is these rules; `tests/test_coop.py` pins them. Change this file first.

## What it is

Two players share one small forest. It is separate from each player's own Canopy game: nothing in it reads or
changes a save, an achievement or a score. It lives on the server, and each player only ever sends ONE TURN, never
the world, so a browser cannot overwrite it ("read-mostly").

No websockets: the page asks for the world when it is opened and after a turn. No free text. No matchmaking and no
versus play: the only way in is a code the first player hands to someone they know. (Pairing strangers stays parked.)

## Joining

* One player starts a world and gets a 12-character invite code. One other player joins with it. A world holds
  at most two players (seat 1 and seat 2); a full world and a wrong code give the same answer.
* Both need an account (that is what limits a turn to one a day). Starting or joining must say `opt_in`.
* Neither player is told the other's name. A player is in at most 3 worlds.
* Leaving removes your seat and your waiting turn. The forest stays for the other player and the code changes, so
  they can invite someone else. A world with nobody in it is deleted.

## The forest

25 plots, 5 by 5 (A1 to E5). A plot is one of:

* **forest**, with an age from 0 to 30 days;
* **bare**;
* **replanting**, with 1 to 4 days still to go.

A forest plot is worth `(1 + 0.2 x age) x soil`, where soil is `0.8` to the power of the number of times the plot
has been cleared, never under `0.4`. The world keeps two totals: **standing value** (all forest plots, worked out
from the plots) and **income** (everything ever harvested). Everyone starts with 25 forest plots of age 0.

## One turn

Once per **UTC day**, each player may queue one action on one plot:

| Action | Allowed on | Effect when the day is merged |
|---|---|---|
| `tend` | forest | age +2 |
| `replant` | bare | becomes replanting (4 days); costs nothing |
| `clear` | forest | income + the plot's worth; the plot becomes bare; its clear count +1 |

A queued turn may be changed until the day is merged. A turn that does not fit the plot (for example `tend` on a
bare plot) is refused when it is sent. There is no way to lose: replanting is free and income never goes down.

## Merging a day

A day is merged **once**, at whichever comes first:

1. both seats are taken and both have a turn queued for today (merged at once), or
2. the UTC date moves past that day (merged the next time anyone looks).

Both turns are resolved **together**, from the forest as it was at the start of the day, so it makes no difference
who sent theirs first:

* **Different plots:** both happen.
* **Same plot, same action:** it happens once (one harvest, or +2 age once).
* **Same plot, different actions:** the gentler one wins and the other is set aside, in the order
  `tend` before `replant` before `clear`. Both players are told. (With the table above the only clash that can
  happen is `tend` against `clear`, on a forest plot; the order covers the rest anyway.)

Then the forest grows one day:

1. every replanting plot (except one replanted in this merge) counts down one day; at 0 it becomes forest of age 0;
2. every forest plot (except one that just finished replanting) ages one day, up to 30.

A day nobody played still grows. After a long absence at most 60 days are replayed (the forest is fully grown well
before that), then the world's day jumps to today.

After a merge on the same day (rule 1) the world's day is tomorrow: no more turns until the UTC date changes.

## Safety

* Every request that reads or changes a world first takes a row lock on it (`SELECT ... FOR UPDATE` on Postgres), so
  two turns arriving together cannot merge a day twice or lose one.
* The stored log keeps the last 7 merged days as seat numbers, actions and plots. It holds no names or ids.
* A waiting turn is stored on the player's membership row, so leaving or deleting the account removes it.
* The other player never sees your waiting turn, only that you have sent one.
