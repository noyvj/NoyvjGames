"""R4-PI-9: the Warden Engine, a seawall automaton that once saved the town and is now blamed for floods."""

from tide_keep import button, hget, hset, note, section
from tide_model_coast import WARDEN_REPAIR_COST, WARDEN_SCRAP_FUNDS, WARDEN_SURGE

WARDEN_PAGES = (
    "An iron figure as tall as a house stands at the end of the seawall, one arm still on the sluice wheel. Children throw pebbles at it. 'It opened the gate,' they say. 'It drowned Ropewalk Street.'",
    "Its log is still wound inside the chest plate. The night of the great surge: WATER AT CREST. WALL WILL BREAK AT THE MIDDLE. IF BROKEN, ALL STREETS LOST. IF GATE OPENED, ROPEWALK ONLY.",
    "The next line, minutes later: ROPEWALK WARNED BY BELL. 31 PEOPLE COUNTED OUT. GATE OPENED. Then, for eighty years of seasons: WATCHING. WATCHING. WATCHING. It never told anyone, because nobody asked it.",
)
WARDEN_CHOICES = (
    ("repair", f"Repair it and set it back on watch ({WARDEN_REPAIR_COST})", f"Storm surges are {round((1 - WARDEN_SURGE) * 100)}% weaker."),
    ("scrap", "Take it apart and sell the iron", f"The town gets {WARDEN_SCRAP_FUNDS} funds."),
    ("honour", "Tell the town the truth and let it rest", "No numbers. A plaque, and the children stop throwing pebbles."),
)
WARDEN_ENDINGS = {
    "repair": "The Warden turns its head for the first time in years, finds the horizon, and settles. It seems glad to be needed.",
    "scrap": "The foundry men are quick. A child keeps one small brass gear and does not say why.",
    "honour": "You read the log aloud at the wall. Nobody says much. Someone leaves flowers, then a chair, so it has company.",
}


def warden_body(state):
    if not state.extras_ok():
        return note("The Warden sleeps during Harbor Trials and the Daily Tide.")
    read = hget(state, "warden_read")
    story = "".join(note(page) for page in WARDEN_PAGES[:read])
    choice = hget(state, "warden")
    if choice:
        return story + note(WARDEN_ENDINGS[choice], "reef-warning")
    if read < len(WARDEN_PAGES):
        return (story or note("A rusted figure stands at the end of the wall.")) + (
            f'<div class="hb-row">{button("warden", "read", "Look closer" if not read else "Read on")}</div>')
    buttons = "".join(
        button("warden", "choose", label, arg=key, off=key == "repair" and state.funds < WARDEN_REPAIR_COST)
        + f'<span class="comparison-message">{effect}</span>' for key, label, effect in WARDEN_CHOICES)
    return story + note("How will the town treat it?") + f'<div class="hb-row">{buttons}</div>'


def warden_act(state, name, arg):
    if name == "read":
        hset(state, "warden_read", min(len(WARDEN_PAGES), hget(state, "warden_read") + 1))
        return WARDEN_PAGES[hget(state, "warden_read") - 1]
    if state.warden_choose(arg):
        return WARDEN_ENDINGS[arg]
    return "That choice is not open now."


section("warden", "life", "The Warden Engine", "An old seawall automaton, blamed for a flood. Find out what it did, then decide.", warden_body, warden_act)
