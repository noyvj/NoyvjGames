"""R4-PI-23: harbour residents with things they love and hate. Their hints show as you get to know them."""

from tide_keep import button, note, section
from tide_model_coast import FRIEND_MAX, FRIEND_PERK_AT, GIFT_COST, GIFTS, RESIDENTS

_picked = {"gift": GIFTS[0]}


def residents_body(state):
    if not state.extras_ok():
        return note("Nobody has time to visit during Harbor Trials or the Daily Tide.")
    gifts = "".join(button("residents", "pick", g, arg=i, pressed=g == _picked["gift"]) for i, g in enumerate(GIFTS))
    cards = []
    gift_word = _picked["gift"].lower()
    for who, person in RESIDENTS.items():
        level = state.friendship(who)
        hints = "".join(note(h) for h in person["hints"][: 1 + (level >= 2)])
        done = state.harbour.get("gifted", {}).get(who) == state.season
        hearts = "\u2665" * level + "\u2661" * (FRIEND_PERK_AT - min(level, FRIEND_PERK_AT))
        perk = f"Perk active: {person['perk']}." if state.has_perk(who) else f"At {FRIEND_PERK_AT}: {person['perk']}."
        cards.append(f'<div class="jar-card"><p class="comparison-message"><strong>{person["name"]}</strong> '
                     f'<span aria-label="friendship {level} of {FRIEND_MAX}">{hearts} {level}</span></p>{hints}{note(perk)}'
                     f'<div class="hb-row">{button("residents", "give", "Given this season" if done else f"Give {gift_word} ({GIFT_COST})", arg=who, off=done or state.funds < GIFT_COST)}</div></div>')
    return note("Choose a gift, then who gets it.") + f'<div class="hb-row" role="group" aria-label="Gift">{gifts}</div>' + "".join(cards)


def residents_act(state, name, arg):
    if name == "pick" and arg.isdigit() and int(arg) < len(GIFTS):
        _picked["gift"] = GIFTS[int(arg)]
        return f"{_picked['gift']} chosen."
    if name != "give":
        return ""
    change = state.give_gift(arg, _picked["gift"])
    if change is None:
        return "You cannot give that now."
    words = {2: "That is their favourite!", 1: "They like it.", 0: "A polite thank you.", -1: "They wince. Not that one."}
    return f"{RESIDENTS[arg]['name']}: {words[change]}"


section("residents", "life", "Harbour residents", "Small gifts make friends, and friends help out. Listen for what they love and hate.", residents_body, residents_act)
