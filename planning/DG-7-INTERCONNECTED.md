# Dream game DG-7: playing in the same forest (optional)

Paper design only, 2026-12-25. From your plan (Fg16): players can help each other and fight together, and in the lore every settlement stands in the same forest. It waited for run codes, friend ties and multiplayer groundwork. All three now exist, so it can be designed. Nothing here is built, and none of it should be built before the solo game is good on its own.

## 1. Rules that never bend

- **Off until turned on.** A new player sees no other players and is never asked to sign in.
- **Solo is complete.** No keeper, building, story page, ending or achievement needs another person.
- **No words between players.** No chat, names typed into the world or signposts. Only fixed choices.
- **Nothing is taken.** Helping never costs the helper, and nobody can harm, raid or steal from anyone.
- **No clocks.** No streaks, expiring offers or "your friend is waiting".
- **No ranking** of settlements.

## 2. What it reuses

| Need | Existing piece | How it is used |
|---|---|---|
| Who you know | `friends.py` (both sides agree, requests off by default) | The only people who can send you anything |
| A look at a clearing | `farm_visits.py` (share a small picture by code) | Visit a settlement |
| A small present | `gifts.py` (one per sender per day, receiving off by default) | Parcels on the doorstep |
| Acting together | `coop.py` (the server owns the world, a browser only sends one turn) | Shared salvage fights |
| Everyone at once | `pools.py` (anonymous running totals, no account) | Forest landmarks |
| Same run, compared | `friend_runs.py` and run codes | Optional: the same mine seed as a friend |

## 3. Four layers, in the order to build them

### 3a. Lights in the fog (visiting)
Press **Share my clearing** to publish a picture: the buildings and their levels, the season, decorations and which keepers have arrived. No name, save or text. Anyone with the code can look; friends who have shared show as small lights at the edge of your map. Looking changes nothing. Press Stop sharing and the picture is deleted.

### 3b. Parcels (helping)
On a friend's clearing you may leave one parcel a day, chosen from a short fixed list: a lantern, a seed packet, a bundle of the resource their newest building uses (small, about a tenth of one building task), or a keepsake decoration. The keeper it suits mentions it. An unclaimed parcel waits indefinitely. Claiming records the parcel's id in the save, so loading an older save cannot claim it twice on the server.

### 3c. The same machine (fighting together)
A DG-5 salvage site can be opened as a **shared site**. Up to three players each lend one keeper. The server owns the fight and checks every move against the same fixed machine cycle the solo puzzle uses, so there are no dice to argue about.
- Turns are asynchronous: one player acts for all three keepers in a turn, then anyone in the group may take the next one. Nobody waits for a particular person.
- There is no losing state. Anyone may restart the site or leave at any time.
- Everyone who took at least one turn gets the full cache. It is not split.
- The solo retaliation rule (DG-5) applies only to the player who **opened** the site, never to helpers.

### 3d. Forest landmarks (the whole forest)
A few very large things stand in the fog for everyone: a fallen radio mast, a flooded pump house, an old bridge. Players may add spare materials to a community pool. Stages unlock a shared notebook page and a change in the skyline. Each landmark also has a solo route (a long questline), so a quiet forest never blocks anyone, and a landmark never resets or decays.

## 4. Data and endpoints (when built)

- `POST/GET/DELETE /forest/clearing` copies the farm-share shape, with its own size limit and field whitelist.
- Parcels extend `gifts.py` with a fixed item list per game rather than a new table.
- Shared sites copy the coop shape: `POST /forest/site`, `/join`, `/{id}/turn`, `DELETE`. The state is plot numbers and action words only.
- Landmarks are three pools. No new table.
- Every write is rate limited and size capped like the existing routes. The server rejects unknown fields.

## 5. Cheating and safety

A save can be edited, so nothing another player receives may depend on trusting it. Parcels are a fixed list with fixed amounts, shared fights are resolved on the server, and pool gifts are capped per account per day. The worst case is a landmark finishing early.

## 6. Build order

1. Visiting (3a). Smallest, and useful on its own.
2. Parcels (3b).
3. Landmarks (3d).
4. Shared sites (3c), only after the solo fights have been played and liked.

## 7. Decisions that are yours (recommended answers in FOR-YOU)

- Dg9: should parcels and shared fights give real resources, or decorations only?
- Dg10: should shared sites be friends only, or open by invite code too?
