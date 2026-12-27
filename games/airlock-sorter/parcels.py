"""Airlock Sorter -- what a parcel is, what a rule line says and which line a parcel fits. Plain Python, no DOM.

A parcel is {"kind", "mark", "stamp", "weight"}. A rule line is (condition, bin): the condition is a dict of tests that must all hold
(an empty dict holds for everything). A card is read from the top and the first line that fits wins."""

KINDS = ("food", "parts", "mail", "seeds")
KIND_WORDS = {"food": "Food", "parts": "Parts", "mail": "Mail", "seeds": "Seeds"}
MARKS = ("none", "leaking", "frozen", "humming", "glowing")
MARK_WORDS = {"none": "No warning mark", "leaking": "Leaking", "frozen": "Frozen", "humming": "Humming", "glowing": "Glowing"}
MARK_GLYPHS = {"none": "", "leaking": "💧", "frozen": "❄", "humming": "≋", "glowing": "☀"}
WEIGHTS = (4, 7, 9, 12, 16, 19, 21, 24, 28, 33, 38)

BINS = ("stores", "lab", "airlock")
BIN_WORDS = {"stores": "Stores", "lab": "Lab", "airlock": "Airlock"}
BIN_ARROWS = {"stores": "←", "lab": "↓", "airlock": "→"}
BIN_NOTES = {"stores": "keep it aboard", "lab": "a closer look", "airlock": "back out on the tug"}


def fits(condition, parcel):
    for key, want in condition.items():
        if key == "kind" and parcel["kind"] != want:
            return False
        if key == "mark":
            if want == "any":
                if parcel["mark"] == "none":
                    return False
            elif parcel["mark"] != want:
                return False
        if key == "stamp" and parcel["stamp"] is not want:
            return False
        if key == "over" and not parcel["weight"] > want:
            return False
        if key == "under" and not parcel["weight"] < want:
            return False
    return True


def line_for(rules, parcel):
    """The index of the first rule line the parcel fits."""
    for i, (condition, _bin) in enumerate(rules):
        if fits(condition, parcel):
            return i
    raise ValueError("a card needs a last line that fits everything")


def answer(rules, parcel):
    return rules[line_for(rules, parcel)][1]


def condition_words(condition):
    if not condition:
        return "Everything else"
    kind = KIND_WORDS.get(condition.get("kind"), "")
    mark = condition.get("mark")
    before, after = [], []
    if "stamp" in condition:
        before.append("stamped" if condition["stamp"] else "unstamped")
    if mark and mark not in ("any", "none"):
        before.append(MARK_WORDS[mark].lower())
    if mark == "any":
        after.append("with a warning mark")
    if mark == "none":
        after.append("with no warning mark")
    if "over" in condition:
        after.append("over %d kg" % condition["over"])
    if "under" in condition:
        after.append("under %d kg" % condition["under"])
    noun = kind.lower() if kind else "anything"
    words = " ".join(before + [noun] + after) if kind else " ".join([noun] + before + after)
    return words[0].upper() + words[1:]


def line_words(rule):
    condition, bin_id = rule
    return "%s → %s" % (condition_words(condition), BIN_WORDS[bin_id])


def tags(parcel, shows):
    """The words printed on a parcel, in the order the player reads them. `shows` names the extras this shift uses."""
    out = [KIND_WORDS[parcel["kind"]], MARK_WORDS[parcel["mark"]]]
    if "stamp" in shows:
        out.append("Dock stamp" if parcel["stamp"] else "No dock stamp")
    if "weight" in shows:
        out.append("%d kg" % parcel["weight"])
    return out


def all_parcels(shows):
    """Every parcel a shift with these extras can send, in a fixed order."""
    stamps = (False, True) if "stamp" in shows else (False,)
    weights = WEIGHTS if "weight" in shows else (WEIGHTS[0],)
    return [{"kind": k, "mark": m, "stamp": s, "weight": w} for k in KINDS for m in MARKS for s in stamps for w in weights]
