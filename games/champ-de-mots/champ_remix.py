"""Tutorial Remix (CHMG-30): the tutorials' question formats (fill in the blank, matching pairs, rewrite a sentence)
replayed over the words of the weeks you choose. Blanks and pairs come straight from the catalog; rewrites use only
regular -er verbs that the chosen weeks contain and that make sense without an object, so the negative and the question
never need a spelling change. Every answer is one practice-score entry ('Tutorial Remix'). No farm plot moves.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import re

import champ_runstate as runstate
from champ_catalog import CATALOG
from champ_extras import register_extra, ui_button, ui_text
from champ_growth import note_week_play
from champ_points import record_practice
from champ_proficiency import PROFICIENCY_RNG
from champ_qbuild import blank_target, normalize_answer, strip_parentheticals
from champ_util import _element


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

ROUND_QUESTIONS = 10
PAIRS_PER_MATCH = 4
VERBS = ("parler", "chanter", "danser", "travailler", "jouer", "marcher", "cuisiner", "skier", "dessiner", "rester",
         "écouter", "étudier", "arriver")
SUBJECTS = (("je", "e"), ("tu", "es"), ("il", "e"), ("elle", "e"), ("nous", "ons"), ("vous", "ez"), ("ils", "ent"),
            ("elles", "ent"))
FALLBACK_VERBS = ("parler", "chanter", "danser")
VOWELS = "aeiouàâéèêëîïôûù"
remix = {"from": 1, "to": 4, "phase": "setup", "questions": [], "index": 0, "right": 0, "asked": 0,
         "last": "", "picked": None, "matched": [], "slips": 0, "typed": ""}  # changed in place only


def week_choices():
    return [(week["sequence"], f"{week['course']} wk {week['week']}") for week in CATALOG["weeks"]]


def rewrite_sentences(verb, subject, ending):
    """(statement, negative, question) for a regular -er verb that needs no object."""
    form = verb[:-2] + ending
    vowel = form[0] in VOWELS
    lead = "j'" if subject == "je" and vowel else subject + " "
    statement = f"{lead}{form}."
    negative = f"{subject} {'n' + chr(39) if vowel else 'ne '}{form} pas."
    que = "Est-ce qu'" if lead[0] in "ie" else "Est-ce que "
    question = f"{que}{lead}{form} ?"
    return statement[0].upper() + statement[1:], negative[0].upper() + negative[1:], question


def pools(first, last):
    """(blank items, pair items, verbs) found in the weeks first..last, each item carrying its week."""
    blanks, pairs, verbs = [], [], {}
    for week in CATALOG["weeks"]:
        seq = week["sequence"]
        if not first <= seq <= last:
            continue
        for topic in week["topics"]:
            for item in topic["items"]:
                fr, en = str(item.get("fr", "")).strip(), str(item.get("en", "")).strip()
                if not fr:
                    continue
                words = set(re.findall(r"[a-zàâçéèêëîïôûùü]+", fr.lower()))
                for verb in VERBS:
                    if verb in words:
                        verbs.setdefault(verb, seq)
                if topic["topic_type"] not in ("vocab", "phrase") or not en:
                    continue
                short = strip_parentheticals(fr)
                if short and "/" not in short and len(short) <= 40 and "-)" not in fr:
                    pairs.append({"fr": short, "en": en, "seq": seq})
                if topic["topic_type"] == "phrase" and "[" not in fr and len(short.split()) > 1:
                    target = blank_target(fr)
                    if target:
                        blanks.append({"text": target[0], "answer": target[1], "en": en, "seq": seq})
    return blanks, pairs, verbs


def build_round(first, last, rng=None):
    """Up to ten questions mixing the three formats."""
    rng = PROFICIENCY_RNG if rng is None else rng
    first, last = sorted((int(first), int(last)))
    blanks, pairs, verbs = pools(first, last)
    if not verbs:
        verbs = {verb: first for verb in FALLBACK_VERBS}
    questions = []
    answers = sorted({item["answer"].lower() for item in blanks})
    for item in rng.sample(blanks, min(4, len(blanks))):
        others = [a for a in answers if a != item["answer"].lower()]
        options = rng.sample(others, min(3, len(others))) + [item["answer"].lower()]
        rng.shuffle(options)
        questions.append({"kind": "blank", "seq": item["seq"], "text": item["text"], "en": item["en"],
                          "answer": item["answer"].lower(), "options": options})
    for _ in range(2):
        chosen = []
        for item in rng.sample(pairs, len(pairs)):
            if all(item["en"] != c["en"] and item["fr"] != c["fr"] for c in chosen):
                chosen.append(item)
            if len(chosen) == PAIRS_PER_MATCH:
                break
        if len(chosen) == PAIRS_PER_MATCH:
            english = list(range(PAIRS_PER_MATCH))
            rng.shuffle(english)
            questions.append({"kind": "match", "seq": chosen[0]["seq"], "pairs": chosen, "order": english})
    rewrites = [(verb, subject, ending, to) for verb in sorted(verbs) for subject, ending in SUBJECTS
                for to in ("negative", "question")]
    for verb, subject, ending, to in rng.sample(rewrites, min(ROUND_QUESTIONS - len(questions), len(rewrites))):
        statement, negative, asked = rewrite_sentences(verb, subject, ending)
        questions.append({"kind": "rewrite", "seq": verbs[verb], "statement": statement, "to": to,
                          "answer": negative if to == "negative" else asked})
    rng.shuffle(questions)
    return questions


def start_remix(rng=None):
    remix.update({"phase": "play", "questions": build_round(remix["from"], remix["to"], rng), "index": 0,
                  "right": 0, "asked": 0, "last": "", "picked": None, "matched": [], "slips": 0, "typed": ""})


def remix_question():
    return remix["questions"][remix["index"]] if remix["phase"] == "play" else None


def _count(question, good):
    remix["asked"] += 1
    remix["right"] += 1 if good else 0
    record_practice("remix", good)
    if good:
        note_week_play(question["seq"], "remix")


def _advance():
    remix.update({"index": remix["index"] + 1, "picked": None, "matched": [], "slips": 0, "typed": ""})
    if remix["index"] >= len(remix["questions"]):
        remix["phase"] = "done"


def answer_blank(choice):
    question = remix_question()
    if question is None or question["kind"] != "blank":
        return None
    good = choice == question["answer"]
    whole = question["text"].replace("_____", question["answer"])
    remix["last"] = f"✓ {whole}" if good else f"✗ It was “{question['answer']}”: {whole}"
    _count(question, good)
    _advance()
    return good


def answer_rewrite(text):
    question = remix_question()
    if question is None or question["kind"] != "rewrite" or not str(text).strip():
        return None
    fold = not runstate.ACCENT_SENSITIVE
    good = normalize_answer(text, fold_accents=fold) == normalize_answer(question["answer"], fold_accents=fold)
    remix["last"] = f"✓ {question['answer']}" if good else f"✗ It reads: {question['answer']}"
    _count(question, good)
    _advance()
    return good


def pick_french(number):
    question = remix_question()
    if question is not None and question["kind"] == "match" and number not in remix["matched"]:
        remix["picked"] = number


def pick_english(number):
    """Pair the picked French word with English number `number`. Each pair made is one practice entry."""
    question = remix_question()
    if question is None or question["kind"] != "match" or remix["picked"] is None or number in remix["matched"]:
        return None
    good = number == remix["picked"]
    pair = question["pairs"][remix["picked"]]
    if good:
        remix["matched"].append(number)
        remix["picked"] = None
        remix["last"] = f"✓ {pair['fr']} = {pair['en']}"
        if remix["slips"] == 0:
            remix["right"] += 1
        remix["asked"] += 1
        record_practice("remix", True)
        note_week_play(pair["seq"], "remix")
        remix["slips"] = 0
        if len(remix["matched"]) == len(question["pairs"]):
            _advance()
    else:
        remix["slips"] += 1
        remix["last"] = "✗ Not that one. Try another meaning."
        record_practice("remix", False)
    return good


def _set_week(which, element_id):
    def change():
        try:
            remix[which] = int(_element(element_id).value)
        except (KeyError, AttributeError, TypeError, ValueError):
            pass
    return change


def _week_select(which, label):
    wrap = ui_text("label", label + " ", "review-setting")
    select = ui_text("select", "")
    select.id = f"remix-{which}-select"
    for seq, name in week_choices():
        option = ui_text("option", name)
        option.value = str(seq)
        if seq == remix[which]:
            option.setAttribute("selected", "selected")
        select.appendChild(option)
    wrap.appendChild(select)
    return wrap


def _render_setup(body):
    body.appendChild(ui_text(
        "p", "Ten questions in the tutorial formats, over the weeks you choose: fill the blank, match the pairs, and turn a "
        "sentence into a negative or a question.", "practice-note"))
    body.appendChild(_week_select("from", "From"))
    body.appendChild(_week_select("to", "to"))
    body.appendChild(ui_button("Start the remix", _begin, "remix-start-button", "primary"))


def _begin():
    _set_week("from", "remix-from-select")()
    _set_week("to", "remix-to-select")()
    start_remix()


def _render_question(body, question):
    body.appendChild(ui_text("p", f"{remix['index'] + 1} of {len(remix['questions'])}", "practice-context"))
    if question["kind"] == "blank":
        body.appendChild(ui_text("p", "Fill in the blank.", "practice-instruction"))
        sentence = ui_text("p", question["text"], "practice-prompt")
        sentence.setAttribute("lang", "fr")
        body.appendChild(sentence)
        body.appendChild(ui_text("p", question["en"], "practice-note"))
        row = ui_text("div", "", "gg-choices")
        for number, option in enumerate(question["options"]):
            row.appendChild(ui_button(option, lambda o=option: answer_blank(o), f"remix-option-{number}"))
        body.appendChild(row)
    elif question["kind"] == "match":
        body.appendChild(ui_text("p", "Match the pairs: tap a French one, then its meaning.", "practice-instruction"))
        grid = ui_text("div", "", "remix-pairs")
        for row, number in enumerate(question["order"]):
            french = ui_button(question["pairs"][row]["fr"], lambda n=row: pick_french(n), f"remix-fr-{row}",
                               "primary" if remix["picked"] == row else "secondary", disabled=row in remix["matched"])
            french.setAttribute("aria-pressed", "true" if remix["picked"] == row else "false")
            grid.appendChild(french)
            grid.appendChild(ui_button(question["pairs"][number]["en"], lambda n=number: pick_english(n),
                                       f"remix-en-{number}", disabled=number in remix["matched"]))
        body.appendChild(grid)
    else:
        wanted = "Make it negative (ne … pas)." if question["to"] == "negative" else "Make it a question with est-ce que."
        body.appendChild(ui_text("p", wanted, "practice-instruction"))
        sentence = ui_text("p", question["statement"], "practice-prompt")
        sentence.setAttribute("lang", "fr")
        body.appendChild(sentence)
        field = ui_text("input", "", "practice-input")
        field.id = "remix-input"
        field.setAttribute("type", "text")
        field.setAttribute("autocomplete", "off")
        field.setAttribute("autocapitalize", "none")
        field.setAttribute("spellcheck", "false")
        field.setAttribute("aria-label", wanted)
        field.setAttribute("onkeydown", "if (event.key === 'Enter') document.getElementById('remix-check-button').click()")
        field.value = remix["typed"]
        body.appendChild(field)
        keys = ui_text("div", "", "accent-bar")
        for letter in "éàç":
            keys.appendChild(ui_button(letter, lambda ch=letter: _type_letter(ch), f"remix-key-{ord(letter)}", "accent-key"))
        body.appendChild(keys)
        body.appendChild(ui_button("Check", lambda: answer_rewrite(_element("remix-input").value), "remix-check-button", "primary"))


def _type_letter(letter):
    """Add an accent letter; the panel is redrawn after a click, so what was typed is kept in remix["typed"]."""
    remix["typed"] = str(_element("remix-input").value or "") + letter


def _render_body(body):
    if remix["phase"] == "setup":
        _render_setup(body)
        return
    last = ui_text("p", remix["last"], "status-line")
    last.id = "remix-feedback"
    last.setAttribute("role", "status")
    body.appendChild(last)
    question = remix_question()
    if question is not None:
        _render_question(body, question)
        return
    body.appendChild(ui_text("p", f"Remix done: {remix['right']} of {remix['asked']} right.", "status-line"))
    body.appendChild(ui_button("Another round", start_remix, "remix-again-button", "primary"))
    body.appendChild(ui_button("Change weeks", lambda: remix.update(phase="setup"), "remix-weeks-button"))


register_extra(
    "remix", "Tutorial Remix", "🔁", _render_body,
    growth_note="Does not grow farm plots: it counts in your practice score under Tutorial Remix.",
)
