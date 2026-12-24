"""Gender Garden (CHMG-29): sort the course's nouns into the le bed and the la bed. A noun sorted right is planted in its
bed and grows each time it is sorted right again; the panel keeps the accuracy for each gender. The article in the catalog
(le or un, la or une) is the answer, so nothing here is guessed. Every sort is one practice-score entry ('Gender Garden').
No farm plot moves. Saved as "gender_garden", only once something has been sorted, so older saves load unchanged.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import re

from champ_catalog import CATALOG
from champ_extras import register_extra, ui_button, ui_text
from champ_growth import note_week_play
from champ_points import record_practice
from champ_proficiency import PROFICIENCY_RNG


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

ROUND_NOUNS = 12
BED_SHOWN = 30
GROWTH = ("🌱", "🌿", "🌷", "🌻")
BEDS = (("m", "le"), ("f", "la"))
plants = {}  # noun -> times sorted right; changed in place only
accuracy = {"m": [0, 0], "f": [0, 0]}  # gender -> [right, answered]; changed in place only
garden = {"phase": "setup", "queue": [], "index": 0, "right": 0, "last": ""}  # changed in place only
_nouns = []


def garden_nouns():
    """[{noun, gender, article, en, seq}] for every vocabulary noun whose article shows its gender, once each."""
    if _nouns:
        return _nouns
    found, clashes = {}, set()
    for week in CATALOG["weeks"]:
        for topic in week["topics"]:
            if topic["topic_type"] != "vocab":
                continue
            for item in topic["items"]:
                # "le secteur (agro-)alimentaire": a hyphenated aside goes on its own, so the words stay apart.
                text = re.sub(r"\([^)]*-\)", "", str(item.get("fr", "")))
                text = re.sub(r"\s*\([^)]*\)", "", text).strip()
                match = re.match(r"(le|la|un|une) (.+)$", text)
                if not match or "/" in text or text.endswith((" de", " d'")) or match.group(2).split()[0] in ("plus", "moins", "peu"):
                    continue
                article, noun = match.group(1), match.group(2)
                gender = "m" if article in ("le", "un") else "f"
                if noun in found and found[noun]["gender"] != gender:
                    clashes.add(noun)
                found.setdefault(noun, {"noun": noun, "gender": gender, "article": article,
                                        "en": str(item.get("en", "")), "seq": week["sequence"]})
    _nouns.extend(entry for noun, entry in found.items() if noun not in clashes)
    return _nouns


def start_garden(rng=None):
    """A round of twelve: nouns not yet fully grown come first."""
    rng = PROFICIENCY_RNG if rng is None else rng
    nouns = garden_nouns()
    young = [n for n in nouns if plants.get(n["noun"], 0) < len(GROWTH)]
    pool = young if len(young) >= ROUND_NOUNS else nouns
    garden.update({"phase": "play", "queue": rng.sample(pool, ROUND_NOUNS), "index": 0, "right": 0, "last": ""})


def current_noun():
    return garden["queue"][garden["index"]] if garden["phase"] == "play" else None


def sort_noun(gender):
    """Put the current noun in the 'm' (le) or 'f' (la) bed. Returns whether that was right, or None."""
    noun = current_noun()
    if noun is None or gender not in ("m", "f"):
        return None
    good = gender == noun["gender"]
    accuracy[noun["gender"]][1] += 1
    said = f"{noun['article']} {noun['noun']} ({noun['en']})"
    if good:
        accuracy[noun["gender"]][0] += 1
        garden["right"] += 1
        plants[noun["noun"]] = min(999, plants.get(noun["noun"], 0) + 1)
        note_week_play(noun["seq"], "gendergarden")
        garden["last"] = f"✓ {said} is planted."
    else:
        garden["last"] = f"✗ Not that bed: it is {said}."
    record_practice("gendergarden", good)
    garden["index"] += 1
    if garden["index"] >= len(garden["queue"]):
        garden["phase"] = "done"
    return good


def accuracy_text():
    parts = []
    for gender, article in BEDS:
        right, total = accuracy[gender]
        parts.append(f"{article}: {right} of {total} right ({round(100 * right / total)}%)" if total else f"{article}: none sorted yet")
    return "Gender accuracy. " + " · ".join(parts)


def saved_garden():
    """The save entry: {} until something has been sorted."""
    if not any(total for _right, total in accuracy.values()):
        return {}
    return {"gender_garden": {"plants": dict(plants), "accuracy": {g: list(pair) for g, pair in accuracy.items()}}}


def load_garden(raw):
    """Restore from a save, keeping only known nouns and sensible counts."""
    plants.clear()
    for pair in accuracy.values():
        pair[0] = pair[1] = 0
    garden.update({"phase": "setup", "queue": [], "index": 0, "right": 0, "last": ""})
    if not isinstance(raw, dict):
        return
    known = {entry["noun"] for entry in garden_nouns()}
    stored = raw.get("plants")
    for noun, count in (stored.items() if isinstance(stored, dict) else ()):
        if noun in known and type(count) is int and count > 0:
            plants[noun] = min(999, count)
    stored = raw.get("accuracy")
    for gender, pair in (stored.items() if isinstance(stored, dict) else ()):
        if gender in accuracy and isinstance(pair, (list, tuple)) and len(pair) == 2 \
                and all(type(n) is int and n >= 0 for n in pair) and pair[0] <= pair[1]:
            accuracy[gender][0], accuracy[gender][1] = pair[0], pair[1]


def _render_beds(body):
    nouns = {entry["noun"]: entry for entry in garden_nouns()}
    beds = ui_text("div", "", "gg-beds")
    for gender, article in BEDS:
        bed = ui_text("div", "", f"gg-bed gg-bed--{gender}")
        planted = [noun for noun in plants if nouns[noun]["gender"] == gender]
        bed.appendChild(ui_text("h3", f"The {article} bed ({len(planted)})", "gg-bed-title"))
        for noun in planted[-BED_SHOWN:]:
            bed.appendChild(ui_text("span", f"{GROWTH[min(plants[noun], len(GROWTH)) - 1]} {noun}", "gg-plant"))
        if len(planted) > BED_SHOWN:
            bed.appendChild(ui_text("span", f"and {len(planted) - BED_SHOWN} more", "gg-plant"))
        beds.appendChild(bed)
    body.appendChild(beds)


def _render_body(body):
    if garden["phase"] == "setup":
        body.appendChild(ui_text(
            "p", "Nouns from every week, without their articles. Send each to the le bed or the la bed. A right one is "
            "planted and grows each time you sort it right again. Nothing wilts and there is no clock.", "practice-note"))
        body.appendChild(ui_button("Start a round of 12", start_garden, "gg-start-button", "primary"))
    last = ui_text("p", garden["last"], "status-line")
    last.id = "gg-feedback"
    last.setAttribute("role", "status")
    body.appendChild(last)
    noun = current_noun()
    if noun is not None:
        body.appendChild(ui_text("p", f"{garden['index'] + 1} of {len(garden['queue'])}", "practice-context"))
        prompt = ui_text("p", noun["noun"], "gg-noun")
        prompt.setAttribute("lang", "fr")
        body.appendChild(prompt)
        body.appendChild(ui_text("p", noun["en"], "practice-note"))
        row = ui_text("div", "", "gg-choices")
        for gender, article in BEDS:
            row.appendChild(ui_button(f"{article} bed", lambda g=gender: sort_noun(g), f"gg-{article}-button", "primary"))
        body.appendChild(row)
    elif garden["phase"] == "done":
        body.appendChild(ui_text("p", f"Round over: {garden['right']} of {len(garden['queue'])} right.", "status-line"))
        body.appendChild(ui_button("Another round", start_garden, "gg-again-button", "primary"))
    body.appendChild(ui_text("p", accuracy_text(), "dashboard-practice-row"))
    _render_beds(body)


register_extra(
    "gg", "Gender Garden", "🌷", _render_body,
    growth_note="Does not grow farm plots: it counts in your practice score under Gender Garden, and its two beds grow.",
)
