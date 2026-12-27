"""Lexis -- the engine's single entry point (the Signal pattern).

The view (app.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that
comes back. `get_state()` / `load_state()` are the shared save widget's contract
(planning/SAVE-BUTTON-INTEGRATION.md). Everything is deterministic: there is no random state.

Planets (one language each; the ladder in planning/lexis-plan.md section 6b):
  pulse     planet 1, the quiet beacon: marks "0"/"1", a station of lamps and a door
  compound  planet 2: signs built from components, a tray of things; unlocks after contact with planet 1
            (planets 2 and 3 open together and can be done in either order, R4-PX-7)
  bridge    planet 3: nouns from planet 2, numbers from planet 1, and three marker letters (plural, negate,
            ask) after a noun; a counter of things with counts; unlocks after contact with planet 1
  tally     planet 4: a new number system (far.py); unlocks after contact with planets 2 and 3
  turning   planet 5: shapes that change meaning with their place (far.py); unlocks after contact with planet 4

Every request carries `"planet"` (default "pulse"). Actions:
  open                       the current view of that planet
  next_scene                 reveal the next scene of that planet's curriculum (no-op at the end)
  write {form, gloss}        write or clear a notebook entry (never judged). form = a token (pulse) or a letter
                             (compound: a component; bridge: a marker p, n or q)
  confirm {forms}            how many of the chosen entries are right, not which (answers {right, chosen,
                             confirm_stamp}, not a view)
  speak {marks} | {glyph} | {message}   send a signal; the world answers in-world (planets 3 to 5 send a
                             whole message: space-separated tokens such as "ku p 0011", "ec" or "rr e")
  name_pin {pin, text}       name what you think is sending received Pulse transmission `pin` (0-based; free text,
                             never judged; empty text clears it)
  identify {case, sender}    name the sender of an Evidence board case (senders.py; case = "compound" or "bridge").
                             The answer is the view plus `sender_result` {case, right, text}
  tune_star {id}             tune in a star signal by its star_map.STAR_MAP id: the answer is the view plus
                             `tuned_star` {id, x, y, strength, label}; an unknown id answers {"error": "unknown signal"}
  talk {talk, reply}         answer a crew talk (talks.py); changes only what the crew say
  recap                      {"recap": [line, line]} for a returning player ([] for a new one); read only
  room [{room, op, ...}]     the side rooms (rooms.py): {"rooms": [...], "room": the open one, "result"}
  hint                       {"ladder": {id, nudge, hint, answer}} for that planet (shared/hint-ladder.js); read only
  reset                      start over (everything)
"""

import json

import bridge
import compound
import achievements
import deduce
import deduce_bridge
import deduce_compound
import far
import hail
import info
import levels
import museum
import report
import rooms
from roomkit import Ctx
import talks
import senders
import star_map
import story
from bridge import MARKERS, Stock, describe_stock
from bridge_scenes import bridge_scenes
from compound import COMPONENTS, Tray, all_valid_glyphs, describe_tray
from compound_scenes import compound_scenes
from glyphs import COMPONENT_PATHS, all_paths
from notebook import LexisState, is_message
from pulse import MAX_NUMBER, PULSE, spell_number
from scenes import pulse_scenes
from world import Station, describe, react

SCENES = pulse_scenes()
CSCENES = compound_scenes()
BSCENES = bridge_scenes()
LANGUAGE = PULSE
PLANETS = ("pulse", "compound", "bridge") + far.PLANETS

MAX_PIN_TEXT = 60
GOALS = {
    "pulse": "Open the door and light exactly five lamps.",
    "compound": "Ask for a big water and a big fire, two things nobody has shown you.",
    "bridge": "Leave exactly five big fire on the counter, and ask the station how many there are.",
}

state = LexisState()
station = Station(0, "shut")
tray = Tray()
stock = Stock()

# Whether the first k scenes settle each language never changes, and checking enumerates thousands of
# readings, so each answer is computed once per k (the view asks on every request).
_settled_cache = {}


def _scenes(planet):
    """The transmissions of planets 1 to 3 at the contact setting in play (SCENES, CSCENES and BSCENES above are
    the standard ones)."""
    return levels.scenes(planet if planet in ("compound", "bridge") else "pulse", state.setting)


def _seen(planet):
    """How many of them have been received (a count kept from a longer setting is read as "all")."""
    count = {"compound": state.compound_scenes_seen, "bridge": state.bridge_scenes_seen}.get(planet, state.scenes_seen)
    return min(count, len(_scenes(planet)))


def _settled(planet, k):
    key = (state.setting, planet, k)
    if key not in _settled_cache:
        scenes = _scenes(planet)[:k]
        check = {"compound": deduce_compound.determinate, "bridge": deduce_bridge.determinate}.get(planet, deduce.determinate)
        _settled_cache[key] = bool(scenes) and check(scenes)
    return _settled_cache[key]


# --- contact: what the crew needs from each planet before the ship moves on -----------------------
def pulse_goal_met(st):
    """First contact with planet 1: the beacon's door open and exactly five lamps lit."""
    return st.door == "open" and st.lamps == 5


def compound_goal_met(t):
    """Planet 2 asks for two things the player has never been shown: a big water and a big fire."""
    labels = {item.label() for item in t.items}
    return {"big water", "big fire"} <= labels


def bridge_goal_met(st, flags):
    """Planet 3 asks for exactly five big fire on the counter AND that the player has used the ask sign."""
    return st.count("big fire") == 5 and bool(flags.get("asked"))


def unlocked(planet):
    if planet in far.PLANETS:
        return far.unlocked(state, planet)
    if planet == "bridge" and state.contact["compound"]:
        return True                                          # an older save that got there by way of planet 2
    return planet == "pulse" or state.contact["pulse"]     # R4-PX-7: planets 2 and 3, in either order


def _both_contacted():
    return bool(state.contact["compound"] and state.contact["bridge"])


def _planets_view():
    out = {
        "pulse": {"name": "Planet 1: the quiet beacon", "unlocked": True, "contact": state.contact["pulse"]},
        "compound": {"name": "Planet 2: the market world", "unlocked": unlocked("compound"),
                     "contact": state.contact["compound"]},
        "bridge": {"name": "Planet 3: the counting station", "unlocked": unlocked("bridge"),
                   "contact": state.contact["bridge"]},
        **far.planets_view(state),
    }
    for key, info_ in out.items():
        info_["level"] = hail.LEVELS[key]
    return out


# --- views ----------------------------------------------------------------------------------------
def _pulse_view():
    seen = _scenes("pulse")[:state.scenes_seen]
    return {
        "planet": "pulse",
        "planets": _planets_view(),
        "language": {"id": LANGUAGE.id, "name": LANGUAGE.name, "token_len": LANGUAGE.token_len},
        "scenes": [scene.to_dict() for scene in seen],
        "scenes_total": len(_scenes("pulse")),
        "notebook": dict(state.notebook.entries),
        "station": station.to_dict(),
        "station_text": describe(station),
        # Whether the evidence shown so far fully settles the language. The view may use this to
        # encourage trying a sentence; it never says which guesses are right.
        "settled": _settled("pulse", len(seen)),
        "spoken": list(state.spoken[-20:]),
        "goal": GOALS["pulse"],
        "achievements": achievements.view(state, station, tray),
    }


def _letters_seen():
    seen = []
    for scene in _scenes("compound")[:state.compound_scenes_seen]:
        for letter in scene.glyph:
            if letter not in seen:
                seen.append(letter)
    return seen


def _compound_view():
    seen = _scenes("compound")[:state.compound_scenes_seen]
    return {
        "planet": "compound",
        "planets": _planets_view(),
        "components": dict(COMPONENT_PATHS, **{c: levels.DECOYS[c] for c in levels.decoys("compound", state.setting)}),
        "letters": _letters_seen(),
        "decoys": levels.decoys("compound", state.setting),
        "scenes": [scene.to_dict() for scene in seen],
        "scenes_total": len(_scenes("compound")),
        "notebook": dict(state.compound_notebook.entries),
        "tray": [item.label() for item in tray.items],
        "tray_text": describe_tray(tray),
        "settled": _settled("compound", len(seen)),
        "spoken": list(state.compound_spoken[-20:]),
        "goal": GOALS["compound"],
        "achievements": achievements.view(state, station, tray),
    }


def _bridge_nouns_and_markers():
    """What the player may build with: every noun planet 2's parts can spell (planet 2 is in range whenever
    planet 3 is, and the goal asks for one no transmission here shows), and only the markers transmissions
    have shown, in first-seen order."""
    scenes = _scenes("bridge")[:state.bridge_scenes_seen]
    markers = []
    for scene in scenes:
        for token in scene.message.split()[1:]:
            if token in MARKERS and token not in markers:
                markers.append(token)
    return all_valid_glyphs(), markers


def _bridge_view():
    seen = _scenes("bridge")[:state.bridge_scenes_seen]
    nouns, markers = _bridge_nouns_and_markers()
    return {
        "planet": "bridge",
        "planets": _planets_view(),
        "components": dict(all_paths(), **{c: levels.DECOYS[c] for c in levels.decoys("bridge", state.setting)}),
        "decoys": levels.decoys("bridge", state.setting),
        "nouns": nouns,
        "markers": markers,
        "numbers": [spell_number(n) for n in range(MAX_NUMBER + 1)],
        "scenes": [scene.to_dict() for scene in seen],
        "scenes_total": len(_scenes("bridge")),
        "notebook": dict(state.bridge_notebook.entries),
        "stock": stock.to_dict()["items"],
        "stock_text": describe_stock(stock),
        "settled": _settled("bridge", len(seen)),
        "spoken": list(state.bridge_spoken[-20:]),
        "goal": GOALS["bridge"],
        "primer": "" if state.contact["compound"] else (
            "Things here are named with the market world's signs. Planet 2 is in range: its transmissions show how "
            "they are built, and you can go there and come back whenever you like."),
        "achievements": achievements.view(state, station, tray),
    }


def _extras():
    """Story, info and the contact report ride on every view. All three are derived from the contact flags
    and the state, never stored."""
    return {
        "story": story.view(state.contact, bool(state.flags.get("bridge_first"))),
        "info": info.view(state.contact),
        "contact_setting": state.setting,
        "report": report.build(state, achievements.view(state, station, tray),
                               {"pulse": len(_scenes("pulse")), "compound": len(_scenes("compound")),
                                "bridge": len(_scenes("bridge")), **far.scene_totals()}),
    }


def _clean_pins(raw):
    """Evidence-board names from untrusted data: {"<index>": text}, only for transmissions that exist."""
    pins = {}
    if not isinstance(raw, dict):
        return pins
    for key, text in raw.items():
        if not isinstance(text, str) or isinstance(key, bool):
            continue
        key = str(key)
        text = " ".join(text.split())[:MAX_PIN_TEXT]
        if key.isdigit() and int(key) < levels.longest("pulse") and text:
            pins[str(int(key))] = text
    return pins


def _evidence_view():
    """The Evidence board: the Pulse transmissions received so far, and the names given to them."""
    pins = getattr(state, "evidence_pins", None) or {}
    return {"fragments": [scene.marks for scene in _scenes("pulse")[:state.scenes_seen]], "pins": dict(pins)}


def _case_gates():
    """Which Evidence board cases are in range, and which have turned up (every transmission received)."""
    return ({"compound": unlocked("compound"), "bridge": unlocked("bridge")},
            {"compound": state.compound_scenes_seen >= len(_scenes("compound")),
             "bridge": state.bridge_scenes_seen >= len(_scenes("bridge"))})


def _home_view():
    """The home-screen card (R4-LEMO-7): worlds in contact, signs decoded and the next thing the crew asks for.
    A sign counts as decoded once its world is in contact, so the card never says which guesses are right."""
    planets = _planets_view()
    known = PLANETS if _both_contacted() else PLANETS[:3]
    signs = museum.get_museum_data(state)
    ahead = next((p for p in known if not planets[p]["contact"]), None)
    if ahead is None:
        goal = "Every world in range has answered."
    else:
        goal = "%s. %s" % (planets[ahead]["name"].split(":")[0], GOALS.get(ahead) or far.GOALS[ahead])
    return {
        "contacted": sum(1 for p in known if planets[p]["contact"]),
        "planets": len(known),
        "signs": sum(1 for sign in signs if planets[sign["planet"]]["contact"]),
        "signs_total": len(signs),
        "goal": goal,
    }


def _completion_view():
    """One percentage across signs decoded, transmissions received and achievements (R4-PX-22). Every part of
    it can be reached, and it reads 100 only when all of it is done."""
    home = _home_view()
    ach = achievements.earned(state, station, tray)
    totals = [len(_scenes("pulse")), len(_scenes("compound")), len(_scenes("bridge")), *far.scene_totals().values()]
    parts = [("Signs decoded", home["signs"], home["signs_total"]),
             ("Transmissions", sum(_seen_counts(p)[0] for p in PLANETS), sum(totals)),
             ("Achievements", len(ach), len(achievements.ACHIEVEMENTS))]
    done, total = sum(p[1] for p in parts), sum(p[2] for p in parts)
    return {"percent": done * 100 // total, "parts": [{"label": l, "done": d, "total": t} for l, d, t in parts]}


def _goals_view(planets):
    """The open contact goals (R4-PX-5): every world in view, in any order, with where each one stands."""
    known = PLANETS if _both_contacted() else PLANETS[:3]
    return [{"planet": p, "number": i + 1, "goal": GOALS.get(p) or far.GOALS[p], "contact": planets[p]["contact"],
             "unlocked": planets[p]["unlocked"]} for i, p in enumerate(known)]


def _view(planet):
    if planet in far.PLANETS:
        view = far.view(state, planet)
        view["planets"] = _planets_view()
        view["achievements"] = achievements.view(state, station, tray)
    elif planet == "bridge":
        view = _bridge_view()
    else:
        view = _compound_view() if planet == "compound" else _pulse_view()
    view.update(_extras())
    view["home"] = _home_view()
    view["goals"] = _goals_view(view["planets"])
    view["hail"] = hail.view(planet)
    view["completion"] = _completion_view()
    view["talks"] = talks.view(state)
    view["museum"] = museum.get_museum_data(state)
    view["sign_paths"] = all_paths()          # the museum draws its signs, never their internal code letters
    view["evidence"] = _evidence_view()
    view["senders"] = senders.view(state.flags, *_case_gates())
    discovered = sorted(getattr(state, "discovered_stars", set()))
    view["star_map"] = star_map.STAR_MAP
    view["discovered_stars"] = discovered
    return view


def _compound_truth(letter):
    entry = COMPONENTS.get(letter)
    return entry[0] if entry else None


def _bridge_truth(letter):
    return MARKERS.get(letter)


# --- the hint ladder (QI-54) ----------------------------------------------------------------------
# Rungs for shared/hint-ladder.js, asked for with {"action": "hint"} so no view ever carries an answer. Signs are
# named as the page names them (by the order first seen), and a sign not yet received is not described.
_NUDGES = {
    "pulse": "Find two transmissions that differ in only one place and compare what the station did.",
    "compound": "Hold one part of a sign still and watch what changes when the other part differs.",
    "bridge": "Look for something new beside signs you already know, and see how the counter changes.",
    "tally": "Learn the single signs first, then see what a second sign adds to the wall.",
    "turning": "Follow one shape across the transmissions, and note which side of the sign it is on.",
}
_MARKER_WORDS = {"plural": "more than one (a number follows it)", "negate": "none of that: it is taken away",
                 "ask": "asks how many there are"}
_BEHIND_WORDS = {"add": "adds", "take": "takes away", "set": "sets it to exactly that many"}


def _seen_counts(planet):
    if planet == "tally":
        return state.tally_scenes_seen, len(far.TSCENES)
    if planet == "turning":
        return state.turning_scenes_seen, len(far.USCENES)
    return _seen(planet), len(_scenes(planet))


def _pulse_hint():
    words = ", ".join(f"{w.form} {w.meaning}" for w in PULSE.words)
    return ("The first mark sorts the groups into two kinds. Groups that start with 0 are all the same sort of thing.",
            "A group starting 0 is a number: its other three marks are binary, biggest place first. "
            f"The words are {words}.")


def _compound_hint():
    letters = _letters_seen()
    if not letters:
        return ("Every sign has two parts. Receive a transmission to see the first ones.",
                "Receive a transmission, then ask again.")
    named = [f"part {i + 1} means {COMPONENTS[c][0]}" for i, c in enumerate(letters)]
    return (f"The first part of a sign says what a thing is, the second its size. Part 1 means {COMPONENTS[letters[0]][0]}.",
            "First what it is, then its size: " + "; ".join(named) + ".")


def _bridge_hint():
    _nouns, markers = _bridge_nouns_and_markers()
    if not markers:
        return ("The new things here are small signs after a noun. Receive a transmission that has one.",
                "Receive a transmission with a small sign in it, then ask again.")
    named = [f"small sign {i + 1}: {_MARKER_WORDS[MARKERS[c]]}" for i, c in enumerate(markers)]
    return (f"Small sign 1 comes after a noun. It means {_MARKER_WORDS[MARKERS[markers[0]]]}.",
            "Things are named as on planet 2 and numbers are written as on planet 1. " + "; ".join(named) + ".")


def _tally_hint():
    digits = far.view(state, "tally")["digits"]
    if not digits:
        return ("These are numbers, but not written as planet 1 wrote them. Receive a transmission.",
                "Receive a transmission, then ask again.")
    named = [f"number sign {i + 1} is {far.tally.DIGITS[c]}" for i, c in enumerate(digits)]
    return ("There are five steps to a place, and the smallest place comes first.",
            "Five to a place, smallest place first. " + "; ".join(named) + ".")


def _turning_hint():
    shapes = far.view(state, "turning")["shapes"]
    if not shapes:
        return ("A sign is two shapes, then a number. Receive a transmission.", "Receive a transmission, then ask again.")
    front, behind = far.turning.FRONT, far.turning.BEHIND
    named = [f"shape {i + 1} is {front[c]} in front and {_BEHIND_WORDS[behind[c]]} behind" for i, c in enumerate(shapes)]
    return ("Where a shape sits changes what it does: the front one names a thing, the back one says what happens to it.",
            "Thing, then action, then a planet-4 number. " + "; ".join(named) + ".")


def _hint_ladder(planet):
    seen, total = _seen_counts(planet)
    hint, answer = {"pulse": _pulse_hint, "compound": _compound_hint, "bridge": _bridge_hint,
                    "tally": _tally_hint, "turning": _turning_hint}[planet]()
    nudge = _NUDGES[planet]
    if seen < total:
        nudge += f" You have {seen} of {total} transmissions, so there is more to watch."
    return {"id": "lexis:" + planet, "nudge": nudge, "hint": hint, "answer": answer}


# --- previously on Marigold (R4-PX-21) -------------------------------------------------------------
def _recap(planet):
    """Two lines for a returning player: the last transmission received on the planet they were last on, and
    what the crew want next. Empty for a new player. Read only."""
    if not (state.scenes_seen or state.spoken):
        return []
    seen, _total = _seen_counts(planet)
    name = _planets_view()[planet]["name"].split(":")[0]
    if not seen:
        first = "Previously on Marigold: you had reached %s and not yet received a transmission there." % name
    else:
        if planet == "compound":
            after = describe_tray(Tray(_scenes("compound")[seen - 1].after.items))
        elif planet == "bridge":
            after = describe_stock(_scenes("bridge")[seen - 1].after)
        elif planet == "tally":
            after = far.tally.describe_wall(far.TSCENES[seen - 1].after)
        elif planet == "turning":
            after = far.turning.describe_store(far.USCENES[seen - 1].after)
        else:
            after = describe(_scenes("pulse")[seen - 1].after)
        first = "Previously on Marigold, %s: after transmission %d, %s" % (name, seen, after[:1].lower() + after[1:])
    return [first, "Next: " + _home_view()["goal"]]


# --- the one entry point --------------------------------------------------------------------------
def handle(request_json):
    global station, tray, stock
    try:
        request = json.loads(request_json)
        action = request.get("action")
        planet = request.get("planet", "pulse")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    if planet not in PLANETS:
        return json.dumps({"error": f"unknown planet {planet!r}"})
    if not unlocked(planet):
        return json.dumps({"error": "that planet is not in range yet"})
    if action == "room":                       # side rooms (rooms.py): never touches a planet
        ctx = Ctx(state, station, tray, stock, {p: _scenes(p) for p in ("pulse", "compound", "bridge")})
        return json.dumps(rooms.handle(ctx, request))
    if action == "recap":                      # read only
        return json.dumps({"recap": _recap(planet)})
    if action == "hint":                       # read only: nothing changes, nothing is saved
        return json.dumps({"ladder": _hint_ladder(planet)})
    if action == "set_setting" and request.get("setting") in levels.SETTINGS:
        if levels.heard_all(state):
            state.flags["heard_all"] = True            # earned marks stay earned
        state.setting = request["setting"]
        return json.dumps(_view(planet))
    compound_planet = planet == "compound"
    bridge_planet = planet == "bridge"
    far_planet = planet in far.PLANETS

    if action == "next_scene" and far_planet:
        far.next_scene(state, planet)
    elif action == "next_scene":
        if bridge_planet:
            state.bridge_scenes_seen = min(state.bridge_scenes_seen + 1, len(_scenes("bridge")))
        elif compound_planet:
            state.compound_scenes_seen = min(state.compound_scenes_seen + 1, len(_scenes("compound")))
        else:
            state.see_next_scene(len(_scenes("pulse")))
    elif action == "write":
        form, gloss = str(request.get("form", "")), request.get("gloss", "")
        if far_planet:
            far.write(state, planet, form, gloss)
        elif bridge_planet:
            if form in MARKERS:
                state.bridge_notebook.write(form, gloss)
        elif compound_planet:
            if form in COMPONENTS:
                state.compound_notebook.write(form, gloss)
        elif form and set(form) <= set("01") and len(form) == LANGUAGE.token_len:
            state.notebook.write(form, gloss)
    elif action == "confirm":
        raw = request.get("forms", [])
        # One entry counts once however often it is named (a repeated right entry must not fake a
        # "three entries, all right" Check).
        forms = list(dict.fromkeys(str(f) for f in raw)) if isinstance(raw, list) else []
        if far_planet:
            right = far.confirm(state, planet, forms)
        elif bridge_planet:
            right = state.bridge_notebook.confirm(forms, truth=_bridge_truth)
        elif compound_planet:
            right = state.compound_notebook.confirm(forms, truth=_compound_truth)
        else:
            right = state.notebook.confirm(forms, LANGUAGE)
        if len(forms) >= 3 and right == len(forms):
            state.flags["perfect_check"] = True
        return json.dumps({"right": right, "chosen": len(forms), "confirm_stamp": True})
    elif action == "speak" and far_planet:
        reaction = far.speak(state, planet, request)
        view = _view(planet)
        view["reaction"] = reaction
        return json.dumps(view)
    elif action == "speak":
        if bridge_planet:
            message = " ".join(str(request.get("message", "")).split())
            reaction = bridge.react(message, stock)
            stock = reaction.stock
            if is_message(message):
                state.bridge_spoken.append(message)
                del state.bridge_spoken[:-200]
            if reaction.reply:
                state.flags["asked"] = True
            if bridge_goal_met(stock, state.flags):
                if not state.contact["compound"] and not state.contact["bridge"]:
                    state.flags["bridge_first"] = True       # the crew remember the order (story.py)
                state.contact["bridge"] = True
            if reaction.understood:
                state.flags["understood"] = True
            else:
                state.flags["misunderstood"] = True
            view = _view("bridge")
            view["reaction"] = {"understood": reaction.understood, "text": reaction.text, "reason": reaction.reason,
                                "reply": reaction.reply}
            return json.dumps(view)
        if compound_planet:
            glyph = str(request.get("glyph", ""))
            reaction = compound.react(glyph, tray)
            tray = reaction.tray
            if glyph and glyph.isalpha():
                state.compound_spoken.append(glyph)
                del state.compound_spoken[:-200]
            if compound_goal_met(tray):
                state.contact["compound"] = True
            if reaction.understood:
                state.flags["understood"] = True
                if glyph in {"ku", "tu"}:
                    state.flags["understood_unseen"] = True
            else:
                state.flags["misunderstood"] = True
            view = _view("compound")
        else:
            marks = str(request.get("marks", ""))
            reaction = react(marks, station, LANGUAGE)
            station = reaction.station
            if marks and set(marks) <= set("01"):
                state.spoken.append(marks)
                del state.spoken[:-200]
            if pulse_goal_met(station):
                state.contact["pulse"] = True
            if reaction.understood:
                state.flags["understood"] = True
                if station.lamps == 7:
                    state.flags["all_lamps"] = True
            else:
                state.flags["misunderstood"] = True
            view = _view("pulse")
        view["reaction"] = {"understood": reaction.understood, "text": reaction.text, "reason": reaction.reason}
        return json.dumps(view)
    elif action == "tune_star":
        sid = str(request.get("id", ""))
        if not hasattr(state, "discovered_stars") or state.discovered_stars is None:
            state.discovered_stars = set()
        result = star_map.tune_star(sid, state.discovered_stars)
        if result:
            view = _view(planet)
            view["tuned_star"] = result
            return json.dumps(view)
        return json.dumps({"error": "unknown signal"})
    elif action == "identify":
        in_range, ready = _case_gates()
        ready = {case: ready[case] and in_range[case] for case in ready}
        result = senders.judge(state.flags, ready, str(request.get("case", "")), str(request.get("sender", "")))
        view = _view(planet)
        if result:
            view["sender_result"] = result
        return json.dumps(view)
    elif action == "talk":
        talks.answer(state, str(request.get("talk", "")), str(request.get("reply", "")))
    elif action == "name_pin":
        pin, text = request.get("pin"), request.get("text", "")
        if isinstance(pin, int) and not isinstance(pin, bool) and 0 <= pin < state.scenes_seen and isinstance(text, str):
            pins = dict(getattr(state, "evidence_pins", None) or {})
            text = " ".join(text.split())[:MAX_PIN_TEXT]
            if text:
                pins[str(pin)] = text
            else:
                pins.pop(str(pin), None)
            state.evidence_pins = pins
    elif action == "reset":
        state.__init__()
        state.evidence_pins = {}
        state.discovered_stars = set()
        station = Station(0, "shut")
        tray = Tray()
        stock = Stock()
        far.reset()
    elif action != "open":
        return json.dumps({"error": f"unknown action {action!r}"})
    return json.dumps(_view(planet))


def get_state():
    data = state.to_dict()
    data["station"] = station.to_dict()
    data["tray"] = [i.label() for i in tray.items]
    data["stock"] = [[label, count] for label, count in stock.items]
    # A write-only projection for the hub's achievements dashboard, recomputed here, never read back.
    data["achievements_earned"] = achievements.earned(state, station, tray)
    far.save_into(data)
    extras = rooms.saved(state)
    if extras:
        data["rooms"] = json.loads(json.dumps(extras))
    disc = getattr(state, "discovered_stars", None)
    if disc:
        data["discovered_stars"] = sorted(disc)
    ev = getattr(state, "evidence_pins", None)
    if ev:
        data["evidence_pins"] = dict(ev)
    return data


def load_state(data):
    """Merge a saved state in: notebooks are unioned (a saved guess never deletes a newer one), scenes seen
    takes the larger count, contact is kept once earned, and the station and tray are restored."""
    global station, tray, stock
    try:
        incoming = LexisState.from_dict(data)
    except (ValueError, TypeError, AttributeError, OverflowError):
        incoming = LexisState()
    if incoming.setting != "standard":
        state.setting = incoming.setting
    for form, gloss in incoming.notebook.entries.items():
        state.notebook.entries.setdefault(form, gloss)
    for letter, gloss in incoming.compound_notebook.entries.items():
        state.compound_notebook.entries.setdefault(letter, gloss)
    state.scenes_seen = min(max(state.scenes_seen, incoming.scenes_seen), levels.longest("pulse"))
    state.compound_scenes_seen = min(max(state.compound_scenes_seen, incoming.compound_scenes_seen), levels.longest("compound"))
    for letter, gloss in incoming.bridge_notebook.entries.items():
        state.bridge_notebook.entries.setdefault(letter, gloss)
    state.bridge_scenes_seen = min(max(state.bridge_scenes_seen, incoming.bridge_scenes_seen), levels.longest("bridge"))
    state.bridge_spoken = (incoming.bridge_spoken
                           + [s for s in state.bridge_spoken if s not in incoming.bridge_spoken])[-200:]
    state.spoken = (incoming.spoken + [s for s in state.spoken if s not in incoming.spoken])[-200:]
    state.compound_spoken = (incoming.compound_spoken
                             + [s for s in state.compound_spoken if s not in incoming.compound_spoken])[-200:]
    for planet in PLANETS:
        if incoming.contact.get(planet):
            state.contact[planet] = True
    far.load_from(state, incoming, data)
    rooms.load(state, data.get("rooms") if isinstance(data, dict) else None)
    state.flags.update(incoming.flags)
    try:
        station = Station.from_dict((data or {}).get("station"))
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):   # int(float("inf"))
        pass
    try:
        labels = [str(x) for x in ((data or {}).get("tray") or [])][-compound.MAX_TRAY:]
        items = []
        for label in labels:
            size, root = label.split(" ", 1)
            if root in {m for m, slot in COMPONENTS.values() if slot == "root"} and size in ("small", "big"):
                items.append(compound.Item(root, size))
        tray = Tray(tuple(items))
    except (ValueError, TypeError, AttributeError):
        pass
    try:
        sizes, roots = {"small", "big"}, {m for m, slot in COMPONENTS.values() if slot == "root"}
        rebuilt = Stock()
        for entry in ((data or {}).get("stock") or [])[:12]:
            try:
                label, count = entry
                size, root = str(label).split(" ", 1)
            except (ValueError, TypeError):
                continue                                  # one bad entry never costs the good ones
            if size in sizes and root in roots and isinstance(count, int) and not isinstance(count, bool):
                rebuilt = rebuilt.with_count(f"{size} {root}", count)
        stock = rebuilt
    except (TypeError, AttributeError):
        pass
    raw = (data.get("discovered_stars") if isinstance(data, dict) else None)
    known = {star["id"] for star in star_map.STAR_MAP}
    tuned = {s for s in raw if isinstance(s, str) and s in known} if isinstance(raw, list) else set()
    state.discovered_stars = tuned | (getattr(state, "discovered_stars", None) or set())   # a load only adds
    # Names already on the board win over a saved one for the same fragment (a save never deletes newer work).
    saved_pins = _clean_pins(data.get("evidence_pins") if isinstance(data, dict) else None)
    state.evidence_pins = {**saved_pins, **(getattr(state, "evidence_pins", None) or {})}
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows
    nothing about this game's view). Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "lexisRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
