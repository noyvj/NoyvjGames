"""Made for you: R4-PN-9, the verb compiler. Pick the ending rule for each person, run the tests and watch them turn
green; each test that passes for the first time waters the verb's plot and its conjugation plot. Regular verbs only.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import ui_button, ui_text
from champ_mine import register_tool, ui_select, water_words
from champ_points import record_practice


VERB_PERSONS = ("je", "tu", "il / elle", "nous", "vous", "ils / elles")
ENDINGS = {
    "er": ("e", "es", "e", "ons", "ez", "ent"),
    "ir": ("is", "is", "it", "issons", "issez", "issent"),
    "re": ("s", "s", "", "ons", "ez", "ent"),
}
GRAMMAR = {"er": "fren151-w2-grammar003", "ir": "fren152-w2-grammar002", "re": "fren152-w2-grammar002"}
# every ending of the three groups, so the wrong group's ending is always on offer
BANK = ("e", "es", "s", "", "t", "it", "is", "ons", "issons", "ez", "issez", "ent", "issent")
COMPILER_VERBS = ("parler", "regarder", "habiter", "finir", "choisir", "vendre", "attendre")
UNSET = "-"
compiler = {"verb": "parler", "rules": [UNSET] * 6, "results": None, "passed": {}, "tried": set()}


def group_of(verb):
    return verb[-2:]


def form(verb, person, ending):
    """What the rule writes for this person: the stem plus the ending, with j' before a vowel or a silent h."""
    word = verb[:-2] + ending
    if VERB_PERSONS[person] == "je":
        return f"j'{word}" if word[0] in "aeiouéèêh" else f"je {word}"
    return f"{VERB_PERSONS[person].split(' / ')[0]} {word}"


def expected(verb, person):
    return form(verb, person, ENDINGS[group_of(verb)][person])


def choose_verb(verb):
    if verb in COMPILER_VERBS:
        compiler.update({"verb": verb, "rules": [UNSET] * 6, "results": None})


def set_rule(person, ending):
    if 0 <= person < 6 and (ending == UNSET or ending in BANK):
        compiler["rules"][person] = ending
        compiler["results"] = None


def run_tests():
    """[(passed, what the rule wrote)] for the six persons; a person with no rule does not pass."""
    verb, results, newly = compiler["verb"], [], 0
    passed = compiler["passed"].setdefault(verb, [])
    for person, ending in enumerate(compiler["rules"]):
        if ending == UNSET:
            results.append((False, ""))
            continue
        written = form(verb, person, ending)
        ok = written == expected(verb, person)
        results.append((ok, written))
        if ok and person not in passed:
            passed.append(person)
            newly += 1
            record_practice("compiler", True)
        elif not ok and (verb, person, ending) not in compiler["tried"]:
            compiler["tried"].add((verb, person, ending))
            record_practice("compiler", False)
    if newly:
        water_words([verb, GRAMMAR[group_of(verb)]], "compiler")
    if not passed:
        compiler["passed"].pop(verb)
    compiler["results"] = results
    return results


def green_total():
    return sum(len(v) for v in compiler["passed"].values())


def _save():
    passed = {verb: sorted(v) for verb, v in compiler["passed"].items() if v}
    return {"passed": passed} if passed else None


def _load(raw):
    passed = raw.get("passed") if isinstance(raw, dict) else None
    compiler["passed"] = {}
    for verb, persons in (passed.items() if isinstance(passed, dict) else ()):
        if verb in COMPILER_VERBS and isinstance(persons, list):
            kept = [n for n in range(6) if n in persons]
            if kept:
                compiler["passed"][verb] = kept
    compiler["tried"] = set()
    compiler["verb"] = COMPILER_VERBS[0]
    choose_verb(COMPILER_VERBS[0])


def _render(body):
    body.appendChild(ui_text("p", f"Tests green so far: {green_total()} of {6 * len(COMPILER_VERBS)}.", "status-line"))
    verb = compiler["verb"]
    options = [(v, f"{v} ({len(compiler['passed'].get(v, []))}/6)") for v in COMPILER_VERBS]
    body.appendChild(ui_select("compiler-verb", "Verb ", options, verb, choose_verb))
    body.appendChild(ui_text("p", f"Stem: {verb[:-2]}- (the infinitive without its last two letters)", "practice-context"))
    endings = [(UNSET, "choose an ending")] + [(e, f"-{e}" if e else "(no ending)") for e in BANK]
    results = compiler["results"]
    for person, name in enumerate(VERB_PERSONS):
        row = ui_text("div", "", "mine-row")
        row.appendChild(ui_select(f"compiler-rule-{person}", f"{name} → {verb[:-2]} + ", endings,
                                  compiler["rules"][person], lambda value, p=person: set_rule(p, value)))
        if results is not None:
            ok, written = results[person]
            text = f"✓ {written}" if ok else (f"✗ wrote “{written}”" if written else "✗ no rule yet")
            mark = ui_text("span", text, "mine-pass" if ok else "mine-fail")
            mark.id = f"compiler-result-{person}"
            row.appendChild(mark)
        body.appendChild(row)
    body.appendChild(ui_button("▶ Run tests", run_tests, "compiler-run-button", "primary"))
    if results is not None:
        summary = ui_text("p", f"{sum(ok for ok, _w in results)} of 6 tests pass.", "status-line")
        summary.setAttribute("role", "status")
        body.appendChild(summary)


register_tool("compiler", "Verb compiler", "⚙️", "Games", _render,
              note="Write the ending rule for each person, then run the tests. A test that turns green for the first "
                   "time waters the verb's plots.", save=_save, load=_load)
