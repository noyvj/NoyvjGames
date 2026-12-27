# Airlock Sorter (working title): plan

Source: TODO FY-54, "one small optional fast timed reaction game with a slower mode like the Champ minigames" (owner: yes).
Personal project, no BCM tag. Slug `airlock-sorter`.

## Pitch
You work the cargo airlock of Tamber Station. Parcels come in one at a time; read the shift's short rule card and send each
to the Stores, the Lab or back out of the Airlock before the airlock cycles. Or with no clock at all.

## Design
- **One decision, three answers.** Left = Stores, Down = Lab, Right = Airlock (also 1/2/3, A/S/D, or three big buttons).
- **Rule card** read from the top, first line that fits wins, last line catches everything. 2 to 5 lines.
- **Parcels** show a kind (Food, Parts, Mail, Seeds), a warning mark (none, Leaking, Frozen, Humming, Glowing); the Middle
  watch adds a dock stamp, the Night watch adds a weight. Always in words, never by colour alone.
- **12 shifts** of 12 parcels in three watches (Early, Middle, Night), all open from the start.
- **Speeds** like the Champ minigames: Slower, Normal, Faster, plus untimed Practice. A clock stops for a hint, a pause,
  an open panel or a hidden tab, and only restarts when the player presses Resume.
- **Gentle failure:** a wrong send or a run-out parcel goes to the catch net; the game names the rule line that applied
  and waits. No lives, no game over, no lost progress.
- **Mission patches:** finishing a shift at any speed earns its patch; a no-miss finish adds a star rim (easy in Practice).
- **Achievements:** 14, all reachable in Practice except "On the Clock" (any timed speed, including Slower).
- **Practice counts:** every right send adds to the visible Sorted total, and practice sends have their own count.
- **Effects:** parcel slide, bin glow, miss shake and patch sparkle are each switchable; reduced motion turns movement off.
  Sound is the shared generated cues, off by default.
- No luck needed: each shift's queue comes from a seed (shift and attempt number) and every parcel has one right answer.

## Milestones
| # | Milestone | Content |
|---|-----------|---------|
| 1 | Engine | Parcels, rule cards, 12 shifts with proofs, queue, speeds, scoring, save contract |
| 2 | Dock UI | Play area, three bins, keys, the clock with pause, gentle miss, shift board. Playable |
| 3 | Patches and achievements | Patch wall, 14 achievements, goals strip |
| 4 | Standard kit | Opening screen, tutorial, settings, About, What's New, keyboard help, light theme, accessibility |
| 5 | Desktop boot and wrap-up | `pc.html`, docs, `register.json`, 320px and 1280px checks |
