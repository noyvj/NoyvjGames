"""The error detective (L-4): a French sentence from the course with one planted mistake (an article that does not match the
noun's gender, a missing accent, the wrong auxiliary verb, or a verb that does not agree with its subject). The player taps
the wrong word, then picks the fix. Every sentence and every correct form comes from the catalog; a mistake is only planted
where the catalog itself proves the result is wrong (a noun with one known gender, an unaccented spelling that is no word in
the course, a conjugation table that gives the right form). The accent kind leans a little more often when the player's own
error digest shows accent slips. One practice-score entry per sentence ('Error detective'), no plot schedule moves.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import re
import unicodedata

import champ_runstate as runstate
from champ_catalog import CATALOG
from champ_extras import register_extra, ui_button, ui_text
from champ_grading import ERROR_PATTERN_ACCENT
from champ_points import record_practice
from champ_proficiency import PROFICIENCY_RNG


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

WORD = re.compile(r"[A-Za-zÀ-ÿŒœ]+(?:['’-][A-Za-zÀ-ÿŒœ]+)*")
ARTICLE_SWAP = {"le": "la", "la": "le", "un": "une", "une": "un"}
ARTICLE_OPTIONS = ("le", "la", "un", "une")
# nouns that exist in both genders with different meanings (le livre / la livre): never used for a gender mistake
TWO_GENDER_NOUNS = frozenset((
    "livre", "mode", "tour", "poêle", "voile", "vase", "page", "manche", "mémoire", "critique", "physique", "somme", "solde",
    "garde", "moule", "pendule", "poste", "cartouche", "enseigne", "foudre", "mousse", "radio", "livret", "crêpe", "merci",
))
AVOIR_TO_ETRE = {"ai": "suis", "as": "es", "a": "est", "avons": "sommes", "avez": "êtes", "ont": "sont"}  # only when a word follows the participle (an object), so a passive reading is out
# the same verb for another person: a third, also wrong, choice
OTHER_PERSON = {"a": "ont", "ont": "a", "as": "avez", "avez": "as", "ai": "avons", "avons": "ai", "est": "sont", "sont": "est",
                "suis": "sommes", "sommes": "suis", "es": "êtes", "êtes": "es"}
ETRE_TO_AVOIR = {"est": "a", "suis": "ai", "sont": "ont"}
# participles of verbs that take être (with their feminine and plural forms added below)
ETRE_PARTICIPLE_STEMS = ("allé", "arrivé", "resté", "parti", "venu", "tombé", "entré", "sorti", "monté", "descendu",
                         "retourné", "rentré", "devenu", "né")
PERSON_OF_PRONOUN = {"je": 0, "tu": 1, "il": 2, "elle": 2, "on": 2, "nous": 3, "vous": 4, "ils": 5, "elles": 5}
KINDS = ("gender", "accent", "auxiliary", "agreement")
KIND_NAMES = {
    "gender": "an article that does not match its noun",
    "accent": "a missing accent",
    "auxiliary": "the wrong helping verb (avoir or être)",
    "agreement": "a verb that does not agree with its subject",
}
detective = {"phase": "play", "challenge": None, "picked": None, "tries": 0, "wrong_pick": False, "hint": False, "done": 0,
             "message": "", "clean": True, "solved": 0}
_tables = {}


def _fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def _etre_participles():
    forms = set()
    for stem in ETRE_PARTICIPLE_STEMS:
        forms |= {stem, stem + "e", stem + "s", stem + "es"}
    return forms


ETRE_PARTICIPLES = _etre_participles()


def _items():
    for week in CATALOG["weeks"]:
        for topic in week["topics"]:
            for item in topic["items"]:
                yield week, topic, item


def sentence_pool():
    """(sequence, sentence) for every whole-sentence item and bonus sentence in the catalog, in catalog order."""
    if "pool" not in _tables:
        pool = []
        for week in CATALOG["weeks"]:
            for bonus in week.get("bonus_sentences", []):
                pool.append((week["sequence"], bonus["fr"]))
        for week, _topic, item in _items():
            text = item.get("fr", "")
            if len(text.split()) >= 3 and re.search(r"[.?!]$", text) and not re.search(r"[/(+]", text):
                pool.append((week["sequence"], text))
        _tables["pool"] = pool
    return _tables["pool"]


def noun_genders():
    """noun -> 'le' or 'la' for nouns the catalog gives with exactly one gender (le/un count as le, la/une as la)."""
    if "genders" not in _tables:
        found = {}
        for _week, topic, item in _items():
            match = re.fullmatch(r"(le|la|un|une) ([A-Za-zÀ-ÿœ'-]+)", item.get("fr", "").strip().lower()) if topic["topic_type"] == "vocab" else None
            if match:
                found.setdefault(match.group(2), set()).add("le" if match.group(1) in ("le", "un") else "la")
        _tables["genders"] = {noun: next(iter(g)) for noun, g in found.items() if len(g) == 1}
    return _tables["genders"]


def known_words():
    """Every lowercase word that appears in any French text of the catalog (a made-up spelling must not be one of these)."""
    if "words" not in _tables:
        words = set()
        for _week, _topic, item in _items():
            words |= {w.lower() for w in WORD.findall(item.get("fr", ""))}
        for week in CATALOG["weeks"]:
            for bonus in week.get("bonus_sentences", []):
                words |= {w.lower() for w in WORD.findall(bonus["fr"])}
        _tables["words"] = words
    return _tables["words"]


def conjugation_tables():
    """A list of 6-entry tables: [forms for je, tu, il/elle/on, nous, vous, ils/elles] with the pronoun removed. Only whole
    tables whose six items all start with their own pronoun and have a single form after it."""
    if "tables" not in _tables:
        starts = ("je ", "tu ", "il/elle/on ", "nous ", "vous ", "ils/elles ")
        tables = []
        for week in CATALOG["weeks"]:
            for topic in week["topics"]:
                items = topic["items"]
                if topic["topic_type"] != "grammar" or len(items) != 6:
                    continue
                forms = []
                for item, start in zip(items, starts):
                    fr = item["fr"].strip().lower()
                    if start == "je " and fr.startswith("j'"):
                        start = "j'"  # j'ai
                    if not fr.startswith(start) or "/" in fr[len(start):] or " " in fr[len(start):].strip():
                        break
                    forms.append(fr[len(start):].strip())
                else:
                    if len(set(forms)) >= 4:
                        tables.append(forms)
        _tables["tables"] = tables
    return _tables["tables"]


def _matching_case(original, new):
    return new.capitalize() if original[:1].isupper() else new


def _result(kind, sentence, match, wrong, fixed, options, note):
    start, end = match.span()
    marked = sentence[:start] + wrong + sentence[end:]
    words = [m for m in WORD.finditer(marked)]
    index = next(i for i, m in enumerate(words) if m.span()[0] == start)
    return {
        "kind": kind, "wrong_sentence": marked, "right_sentence": sentence, "index": index, "wrong_word": wrong,
        "fixed_word": fixed, "options": options, "note": note,
    }


def _plant_gender(sentence):
    genders = noun_genders()
    words = list(WORD.finditer(sentence))
    for first, second in zip(words, words[1:]):
        article, noun = first.group().lower(), second.group().lower()
        if article in ARTICLE_SWAP and noun in genders and noun not in TWO_GENDER_NOUNS and (article in ("le", "un")) == (genders[noun] == "le"):
            wrong = _matching_case(first.group(), ARTICLE_SWAP[article])
            options = sorted({_matching_case(first.group(), a) for a in ARTICLE_OPTIONS})
            fixed = first.group()
            return _result("gender", sentence, first, wrong, fixed, options,
                           f"{noun} is {'masculine' if genders[noun] == 'le' else 'feminine'}: {genders[noun]} {noun}.")
    return None


ACCENT_SWAPS = {"é": "è", "è": "é", "à": "â", "â": "à", "ê": "è", "ô": "o", "î": "i", "û": "u", "ç": "c"}


def _plant_accent(sentence):
    known = known_words()
    for match in WORD.finditer(sentence):
        word = match.group()
        if word[0].isupper() or len(word) < 4 or "'" in word or "’" in word or word.lower() not in known:
            continue
        folded = _fold(word)
        if folded == word or folded.lower() in known:
            continue
        slipped = "".join(ACCENT_SWAPS.get(c, c) if c in "éèêàâ" else c for c in word)
        options = [word, folded]
        if slipped != word and slipped != folded:
            options.append(slipped)
        return _result("accent", sentence, match, folded, word, sorted(options),
                       f"The spelling is {word}, with its accent.")
    return None


def _plant_auxiliary(sentence):
    words = list(WORD.finditer(sentence))
    for position, (before, aux, after) in enumerate(zip(words, words[1:], words[2:])):
        a, b, c = before.group().lower(), aux.group().lower(), after.group().lower()
        has_object = position + 3 < len(words)
        if b in ETRE_TO_AVOIR and c in ETRE_PARTICIPLES and a not in ("ce", "c'"):
            wrong = _matching_case(aux.group(), ETRE_TO_AVOIR[b])
            return _result("auxiliary", sentence, aux, wrong, aux.group(), sorted({aux.group(), wrong, _matching_case(aux.group(), OTHER_PERSON[b])}),
                           f"{c} belongs to a verb that takes être, so it is {b} {c}.")
        if b in AVOIR_TO_ETRE and has_object and c[-1] in "éiu" and c not in ETRE_PARTICIPLES and len(c) > 3 and a != "y":
            wrong = AVOIR_TO_ETRE[b]
            return _result("auxiliary", sentence, aux, wrong, aux.group(), sorted({aux.group(), wrong, OTHER_PERSON[b]}),
                           f"{c} belongs to a verb that takes avoir, so it is {a} {b} {c}.")
    return None


def _plant_agreement(sentence):
    words = list(WORD.finditer(sentence))
    for pronoun, verb in zip(words, words[1:]):
        person = PERSON_OF_PRONOUN.get(pronoun.group().lower())
        if person is None:
            continue
        form = verb.group().lower()
        for table in conjugation_tables():
            if table[person] != form:
                continue
            others = [table[i] for i in range(6) if i != person and table[i] != form]
            valid_here = {t[person] for t in conjugation_tables()}
            wrong_choices = [o for o in others if o not in valid_here]
            if not wrong_choices:
                continue
            wrong = wrong_choices[0]
            options = sorted({form, wrong, *wrong_choices[1:3]})
            return _result("agreement", sentence, verb, _matching_case(verb.group(), wrong), verb.group(),
                           [_matching_case(verb.group(), o) for o in options],
                           f"After {pronoun.group().lower()} the verb is {form}.")
    return None


PLANTERS = {"gender": _plant_gender, "accent": _plant_accent, "auxiliary": _plant_auxiliary, "agreement": _plant_agreement}


def kind_weights():
    """1 each, a little more for accents when the player's error digest shows accent slips (never more than 5)."""
    weights = {kind: 1 for kind in KINDS}
    weights["accent"] += min(4, runstate.error_pattern_counts.get(ERROR_PATTERN_ACCENT, 0))
    return weights


def plant_mistake(sentence, kind):
    """The challenge dict for `sentence` with a `kind` mistake planted, or None when this sentence has no safe place for one."""
    return PLANTERS[kind](sentence)


def new_challenge(rng=None, kind=None):
    rng = PROFICIENCY_RNG if rng is None else rng
    pool = sentence_pool()
    weights = kind_weights()
    for _ in range(400):
        choice = kind or rng.choices(list(weights), weights=list(weights.values()))[0]
        sequence, sentence = pool[rng.randrange(len(pool))]
        challenge = plant_mistake(sentence, choice)
        if challenge is not None:
            return {**challenge, "sequence": sequence}
    return None


def start_challenge(rng=None, kind=None):
    detective.update({"phase": "find", "challenge": new_challenge(rng, kind), "picked": None, "tries": 0,
                      "wrong_pick": False, "hint": False, "message": "", "clean": True})
    return detective["challenge"]


def pick_word(index):
    """Tap a word to say 'this is the mistake'. Returns True when it is the planted one."""
    challenge = detective["challenge"]
    if detective["phase"] != "find" or challenge is None:
        return None
    if index == challenge["index"]:
        detective.update({"phase": "fix", "picked": index, "wrong_pick": False,
                          "message": "Yes, that is the word. How should it read?"})
        return True
    detective["clean"] = False
    detective["wrong_pick"] = True
    detective["message"] = "Not that one. Have another look: nothing is lost."
    return False


def choose_fix(option):
    challenge = detective["challenge"]
    if detective["phase"] != "fix" or challenge is None:
        return None
    if option == challenge["fixed_word"]:
        record_practice("detective", detective["clean"])
        detective["done"] += 1
        detective["solved"] += 1 if detective["clean"] else 0
        detective.update({"phase": "done", "message": "Fixed. " + challenge["note"]})
        return True
    detective["clean"] = False
    detective["message"] = "Not quite. Try another form."
    return False


def show_hint():
    detective["hint"] = True


def _words_of(sentence):
    return [m.group() for m in WORD.finditer(sentence)]


def _render_body(body):
    challenge = detective["challenge"]
    body.appendChild(ui_text(
        "p", "Each sentence has one planted mistake. Tap the wrong word, then pick the right form. Take as long as you like: "
        "a wrong tap costs nothing, and one practice point goes to the score for each sentence you fix.", "practice-note"))
    if challenge is None or detective["phase"] == "play":
        body.appendChild(ui_button("Show me a sentence", start_challenge, "detective-start-button", "primary"))
        body.appendChild(ui_text("p", f"Sentences fixed so far this visit: {detective['done']}.", "practice-note"))
        return
    wrong_sentence = challenge["wrong_sentence"]
    row = ui_text("div", "", "detective-sentence")
    row.setAttribute("role", "group")
    row.setAttribute("aria-label", "The sentence, word by word")
    position = 0
    for index, match in enumerate(WORD.finditer(wrong_sentence)):
        if match.start() > position:
            row.appendChild(ui_text("span", wrong_sentence[position:match.start()], "detective-gap"))
        word = match.group()
        if detective["phase"] == "find":
            button = ui_button(word, lambda i=index: pick_word(i), f"detective-word-{index}", "secondary detective-word")
        else:
            fixed_here = detective["phase"] == "done" and index == challenge["index"]
            shown = challenge["fixed_word"] if fixed_here else word
            button = ui_text("span", shown, "detective-word detective-word--" + (
                "fixed" if fixed_here else "picked" if index == detective["picked"] else "plain"))
        row.appendChild(button)
        position = match.end()
    if position < len(wrong_sentence):
        row.appendChild(ui_text("span", wrong_sentence[position:], "detective-gap"))
    body.appendChild(row)
    if detective["message"]:
        status = ui_text("p", detective["message"], "status-line")
        status.id = "detective-message"
        body.appendChild(status)
    if detective["phase"] == "fix":
        for option in challenge["options"]:
            body.appendChild(ui_button(option, lambda o=option: choose_fix(o), f"detective-option-{option}", "choice"))
    if detective["phase"] == "find":
        if detective["hint"]:
            body.appendChild(ui_text("p", f"Hint: look for {KIND_NAMES[challenge['kind']]}.", "practice-note"))
        else:
            body.appendChild(ui_button("Give me a hint", show_hint, "detective-hint-button"))
    if detective["phase"] == "done":
        body.appendChild(ui_button("Next sentence", start_challenge, "detective-next-button", "primary"))
    body.appendChild(ui_text("p", f"Sentences fixed so far this visit: {detective['done']}.", "practice-note"))


def _on_close():
    detective.update({"phase": "play", "challenge": None, "message": ""})


register_extra("detective", "Error detective", "🕵️", _render_body, on_close=_on_close)
