"""R4-PI-2: rescue boats. In a storm season one to three boats call; open the right harbour gate for each. Nothing is
lost: a wrong gate leaves the boat waiting in sheltered water until next season, and Restore undoes the calls. No
number in the town changes, and which boats call is fixed by the season, never by luck."""

from tide_keep import button, c_int, field, has_keep, hget, hset, keep_add, keep_ids, note, section

RESCUE_BOATS = ("Kittiwake", "Bramble", "Little Oda", "Marigold", "Sea Pink", "Two Sisters", "Tern", "Halfpenny", "Wren")
GATES = (("n", "North gate"), ("s", "South gate"))
RESCUE_RULE = ("A shallow boat comes in by the sheltered gate, the one away from the wind. A deep-keeled boat always "
               "needs the South gate, which has the deep channel.")


def clean_rescue(raw):
    """{"season": n, "picks": {"0": "n" or "s"}}; anything else is empty."""
    if not isinstance(raw, dict) or not isinstance(raw.get("picks"), dict):
        return {}
    season = c_int(1, 100000, 0)(raw.get("season"))
    picks = {k: v for k, v in raw["picks"].items() if k in ("0", "1", "2") and v in ("n", "s")}
    return {"season": season, "picks": picks} if season and picks else {}


field("rescue", {}, clean_rescue)


def calls_for(season):
    """The boats calling in this storm season: name, the side the wind blows from, and whether the hull is deep."""
    count = 1 + (season // 5) % 3
    return [{"name": RESCUE_BOATS[(season + i) % len(RESCUE_BOATS)], "wind": "north" if (season // 2 + i) % 2 == 0 else "south",
             "deep": (season + 2 * i) % 3 == 0} for i in range(count)]


def right_gate(boat):
    if boat["deep"]:
        return "s"
    return "s" if boat["wind"] == "north" else "n"


def picks_for(state):
    held = hget(state, "rescue")
    return dict(held["picks"]) if held.get("season") == state.season else {}


def harbour_drawing(calls, picks):
    parts = ['<rect x="150" y="10" width="140" height="100" class="rescue-basin"/>',
             '<text x="220" y="66" text-anchor="middle" font-size="12" fill="currentColor">Harbour</text>',
             '<text x="145" y="22" text-anchor="end" font-size="11" fill="currentColor">North gate</text>',
             '<text x="145" y="106" text-anchor="end" font-size="11" fill="currentColor">South gate</text>',
             '<path d="M150 30V90" class="rescue-wall"/>']
    for i, boat in enumerate(calls):
        home = picks.get(str(i)) == right_gate(boat)
        x, y = (170 + i * 40, 90) if home else (25 + i * 30, 60)
        parts.append(f'<circle cx="{x}" cy="{y}" r="11" class="rescue-dot{" rescue-dot--home" if home else ""}"/>'
                     f'<text x="{x}" y="{y + 4}" text-anchor="middle" font-size="11" class="rescue-number">{i + 1}</text>')
    home_count = sum(1 for i, b in enumerate(calls) if picks.get(str(i)) == right_gate(b))
    return (f'<svg viewBox="0 0 300 120" class="rescue-chart" role="img" aria-label="{home_count} of {len(calls)} boats '
            f'are inside the harbour; the others are outside as numbered dots.">{"".join(parts)}</svg>')


def rescue_body(state):
    count = f"Different boats guided home: {len(keep_ids('boats'))} of {len(RESCUE_BOATS)}."
    if not state.storm_mode:
        return note("Boats only call in storm seasons. Turn on storm seasons to hear them.") + note(count)
    if not state.storm_this_season():
        wait = state.seasons_until_storm()
        later = "" if wait is None else f" The next storm is in {wait} season{'s' if wait != 1 else ''}."
        return note("No calls tonight. Every boat is tied up." + later) + note(count)
    calls, picks = calls_for(state.season), picks_for(state)
    cards = []
    for i, boat in enumerate(calls):
        words = (f"{i + 1}. The {boat['name']}: {'deep keel' if boat['deep'] else 'shallow hull'}, "
                 f"wind from the {boat['wind']}.")
        pick = picks.get(str(i))
        if pick is None:
            buttons = "".join(button("rescue", "open", f"Open the {label}", arg=f"{i}.{gate}",
                                     title=f"Open the {label} for the {boat['name']}") for gate, label in GATES)
            cards.append(note(words) + f'<div class="hb-row">{buttons}</div>')
        elif pick == right_gate(boat):
            cards.append(note(f"{words} \u2713 Safe inside."))
        else:
            cards.append(note(f"{words} \u25cb Waiting safely in sheltered water until next season.", "reef-warning"))
    restore = button("rescue", "restore", "Restore and try again", off=not picks)
    return (note(RESCUE_RULE) + harbour_drawing(calls, picks) + "".join(cards) + f'<div class="hb-row">{restore}</div>'
            + note(count))


def rescue_act(state, name, arg):
    if not (state.storm_mode and state.storm_this_season()):
        return "No boats are calling."
    calls, picks = calls_for(state.season), picks_for(state)
    if name == "restore":
        hset(state, "rescue", {})
        return "The calls are back as they were."
    index, _, gate = arg.partition(".")
    if name != "open" or gate not in ("n", "s") or not index.isdigit() or int(index) >= len(calls) or index in picks:
        return ""
    picks[index] = gate
    hset(state, "rescue", {"season": state.season, "picks": picks})
    boat = calls[int(index)]
    if gate != right_gate(boat):
        return f"The {boat['name']} waits in sheltered water until next season. Nobody is in danger, and you can restore and try again."
    keep_add("boats", boat["name"])
    return f"The {boat['name']} is safe inside."


section("rescue", "life", "Rescue boats", "In a storm season, boats call. Open the right gate for each. Nobody is ever lost.",
        rescue_body, rescue_act)
