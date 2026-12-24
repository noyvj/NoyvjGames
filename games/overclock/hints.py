"""Overclock -- suggestions, only when asked. First what to watch, then one good move (a short look ahead with the same rules the game plays by)."""

from engine import ID
from search import suggest
from words import name_of


def nudge(fight):
    kind, value = fight.intents(1)[0]
    if fight.decoy:
        return "A decoy is out, so the enemy's next action is wasted. Hit hard."
    if kind == "attack":
        return "It hits for %d next. Put Shield on top, use a Decoy, or finish it first." % value
    if kind == "flare":
        return "A flare adds %d heat. Leave room on the gauge before you overclock." % value
    if kind == "jam":
        target = fight.ring[value % len(fight.ring)][ID]
        return "%s is about to be jammed. Swap something you can spare into that place." % name_of(target)
    if kind == "heal":
        return "It is about to repair %d. Extra damage now is worth more than usual." % value
    if kind == "guard":
        return "It is raising a shield. Big hits after that."
    return "It is not attacking this turn. A free chance to hit."


def move(fight):
    wide = len(fight.ring) > 6
    found = suggest(fight, depth=2 if wide else 3, width=12 if wide else 40)
    if found is None:
        return "Every move from here loses. Restart the fight: it costs nothing."
    swaps, overclock = found
    n = len(fight.ring)
    words = ["swap slots %d and %d" % (i + 1, (i + 1) % n + 1) for i in swaps]
    words.append("overclock, then Fire" if overclock else "Fire without overclocking")
    text = ", then ".join(words)
    return "Try this: %s." % text


def refit_tip():
    return "Put an Amp just before your biggest hitter, and Shield where the big attacks land."
