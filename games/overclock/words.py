"""Overclock -- the sentences the game says about intents, turns and results. Text only; no rules."""

from content import CONTENT


def name_of(module_id):
    spec = CONTENT.modules.get(module_id)
    return spec["name"] if spec else "nothing"


def intent_text(kind, value, ring):
    if kind == "attack":
        return "Attack %d" % value
    if kind == "flare":
        return "Flare: +%d heat" % value
    if kind == "jam":
        return "Jam: %s" % name_of(ring[value % len(ring)][0])
    if kind == "heal":
        return "Repairs %d" % value
    if kind == "guard":
        return "Shield %d" % value
    if kind == "charge":
        return "Charging"
    return "Resting"


def intent_long(kind, value):
    if kind == "attack":
        return "It will hit for %d. Shield soaks damage." % value
    if kind == "flare":
        return "It will add %d heat to your reactor." % value
    if kind == "jam":
        return "It will knock offline the module that is %d places behind the top now." % value
    if kind == "heal":
        return "It will repair itself by %d." % value
    if kind == "guard":
        return "It will raise %d shield." % value
    if kind == "charge":
        return "It does nothing while it charges. Something big follows."
    return "It does nothing."


# What each kind of log line is about, so the Desktop page can point at it.
LOG_TARGETS = {"fire": "ring", "offline": "ring", "jam": "ring", "hit": "enemy", "mend": "enemy", "guard": "enemy", "won": "enemy", "struck": "hull",
               "heal": "hull", "meltdown": "heat", "heat": "heat", "cool": "heat", "flare": "heat", "shield": "status", "mark": "status",
               "decoy": "status", "decoyed": "intent", "charge": "intent", "lost": "hull"}


def turn_targets(log):
    """One {on, module} for every line of turn_lines(log), in the same order."""
    return [{"on": LOG_TARGETS[kind], "module": detail if LOG_TARGETS[kind] == "ring" else ""}
            for kind, _number, detail in log if kind in LOG_TARGETS]


def turn_lines(log):
    """Turn the engine's log into short sentences."""
    out = []
    for kind, number, detail in log:
        if kind == "fire":
            out.append("%s fires%s." % (name_of(detail), " twice" if number > 1 else ""))
        elif kind == "offline":
            out.append("%s was offline." % name_of(detail))
        elif kind == "hit":
            out.append("Enemy takes %d%s." % (number, " (its shield soaked %d)" % detail if detail else ""))
        elif kind == "shield":
            out.append("Shield +%d." % number)
        elif kind == "cool":
            out.append("Cooled %d." % number)
        elif kind == "heal":
            out.append("Hull +%d." % number)
        elif kind == "mark":
            out.append("Mark is now %d." % number)
        elif kind == "decoy":
            out.append("Decoy out.")
        elif kind == "heat":
            out.append("Heat +%d." % number)
        elif kind == "meltdown":
            out.append("Meltdown: hull -%d, two modules offline." % number)
        elif kind == "decoyed":
            out.append("The decoy took the enemy's action.")
        elif kind == "struck":
            out.append("You take %d%s." % (number, " (shield soaked %d)" % detail if detail else ""))
        elif kind == "flare":
            out.append("Flare: heat +%d." % number)
        elif kind == "jam":
            out.append("%s is jammed." % name_of(detail))
        elif kind == "mend":
            out.append("Enemy repairs %d." % number)
        elif kind == "guard":
            out.append("Enemy shield +%d." % number)
        elif kind == "charge":
            out.append("Enemy is charging.")
        elif kind == "won":
            out.append("Enemy down.")
        elif kind == "lost":
            out.append("Your hull gave out.")
    return out
