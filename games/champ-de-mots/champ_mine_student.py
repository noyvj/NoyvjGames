"""Made for you: R4-PN-3, the visiting student. Nino is shown one of your mastered words and you pick which of three hints
to give (a picture, an example sentence or the English). Teaching counts as one practice answer; Nino never fails and
a weak hint costs nothing.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import ui_button, ui_text
from champ_growth import plot_for_fr
from champ_mine import known_plots, new_rng, register_tool
from champ_model import state
from champ_points import record_practice
from champ_rules import STAGE_AUTOMATED, STAGE_SEED


# (the plot's catalog French, picture, example sentence, its English)
WORDS = (
    ("une valise", "🧳", "Ma valise est lourde.", "My suitcase is heavy."),
    ("un livre", "📕", "Je lis un livre.", "I am reading a book."),
    ("une photo", "📷", "Regarde cette photo.", "Look at this photo."),
    ("une chemise", "👔", "Il porte une chemise.", "He is wearing a shirt."),
    ("un manteau", "🧥", "Il fait froid, prends ton manteau.", "It is cold, take your coat."),
    ("une robe", "👗", "Elle porte une robe.", "She is wearing a dress."),
    ("des chaussettes", "🧦", "J'ai des chaussettes vertes.", "I have green socks."),
    ("des chaussures", "👞", "Ces chaussures sont neuves.", "These shoes are new."),
    ("un chapeau", "🎩", "Il a un grand chapeau.", "He has a big hat."),
    ("une brosse à dents", "🪥", "Où est ma brosse à dents ?", "Where is my toothbrush?"),
    ("du pain / du pain grillé", "🍞", "J'achète du pain.", "I am buying some bread."),
    ("du beurre", "🧈", "Je mets du beurre sur le pain.", "I put butter on the bread."),
    ("du lait", "🥛", "Le chat boit du lait.", "The cat drinks milk."),
    ("du fromage", "🧀", "J'aime le fromage.", "I like cheese."),
    ("une pomme", "🍎", "Je mange une pomme.", "I am eating an apple."),
    ("une banane", "🍌", "La banane est jaune.", "The banana is yellow."),
    ("une orange", "🍊", "Je voudrais une orange.", "I would like an orange."),
    ("du riz", "🍚", "Nous mangeons du riz.", "We are eating rice."),
    ("une carotte", "🥕", "Le lapin mange une carotte.", "The rabbit is eating a carrot."),
    ("une tomate", "🍅", "La tomate est rouge.", "The tomato is red."),
    ("bonjour", "👋", "Bonjour, madame !", "Hello, madam!"),
    ("au revoir", "🚪", "Au revoir, à demain !", "Goodbye, see you tomorrow!"),
    ("une plage", "🏖️", "Nous allons à la plage.", "We are going to the beach."),
    ("une école", "🏫", "L'école est fermée.", "The school is closed."),
    ("un parc", "🌳", "Je marche dans le parc.", "I walk in the park."),
    ("un cinéma", "🎬", "On va au cinéma ce soir.", "We are going to the cinema tonight."),
    ("une pharmacie", "💊", "La pharmacie est ouverte.", "The pharmacy is open."),
    ("une boulangerie", "🥖", "La boulangerie ouvre tôt.", "The bakery opens early."),
    ("une bibliothèque", "📚", "Je travaille à la bibliothèque.", "I work at the library."),
    ("une piscine", "🏊", "Je nage à la piscine.", "I swim at the pool."),
    ("il pleut", "🌧️", "Il pleut, prends un parapluie.", "It is raining, take an umbrella."),
    ("il neige", "❄️", "Il neige dans les Alpes.", "It is snowing in the Alps."),
)
STUDENT_HINTS = (("picture", "🖼️ A picture"), ("sentence", "📝 An example sentence"), ("english", "🇬🇧 The English"))
NOTEBOOK_SHOWN = 12
student = {"taught": [], "count": 0, "word": None, "said": ""}  # word: index into WORDS


def spoken(french):
    """The one way Nino says a catalog entry that lists two ("du pain / du pain grillé")."""
    return french.split(" / ")[0]


def teachable():
    """(indices into WORDS, how they were chosen): your mastered ones; until there are any, ones you have grown, then
    ones you have planted, then a few from the start."""
    found = [(index, plot_for_fr(word[0])) for index, word in enumerate(WORDS)]
    found = [(index, plot) for index, plot in found if plot is not None]
    for label, keep in (
        ("mastered", lambda p: p.stage == STAGE_AUTOMATED),
        ("growing", lambda p: p.stage != STAGE_SEED),
        ("planted", lambda p: p.last_reviewed is not None),
    ):
        chosen = [index for index, plot in found if keep(plot)]
        if chosen:
            return chosen, label
    return [index for index, _plot in found[:8]], "starter"


def next_word(rng=None):
    """A word Nino has not had yet, when there is one."""
    pool = teachable()[0]
    fresh = [i for i in pool if plot_for_fr(WORDS[i][0]).plot_id not in student["taught"] and i != student["word"]]
    fresh = fresh or [i for i in pool if i != student["word"]] or pool
    student.update({"word": (rng or new_rng()).choice(fresh), "said": ""})


def teach_hint(kind):
    if student["word"] is None or student["said"] or kind not in [h[0] for h in STUDENT_HINTS]:
        return False
    french, picture, sentence, sentence_english = WORDS[student["word"]]
    plot = plot_for_fr(french)
    french = spoken(french)
    english = plot.items[0].get("en", "")
    said = {
        "picture": f"{picture} Nino looks at the picture and grins: “Ah ! {french} !”",
        "sentence": f"Nino reads “{sentence}” ({sentence_english}) and nods: “{french}, d'accord !”",
        "english": f"“{english}”, Nino repeats, and writes down “{french}”. “Merci !”",
    }
    student["said"] = said[kind]
    student["count"] += 1
    if plot.plot_id not in student["taught"]:
        student["taught"].append(plot.plot_id)
    record_practice("student", True)
    return True


def _save():
    return {"taught": list(student["taught"]), "count": student["count"]} if student["count"] else None


def _load(raw):
    raw = raw if isinstance(raw, dict) else {}
    count = raw.get("count")
    student.update({"taught": known_plots(raw.get("taught")), "word": None, "said": "",
                    "count": count if type(count) is int and 0 < count <= 1_000_000 else 0})


def _render(body):
    body.appendChild(ui_text("p", f"Words Nino has learnt from you: {len(student['taught'])}.", "status-line"))
    how = teachable()[1]
    if how != "mastered":
        body.appendChild(ui_text("p", "Nino likes your mastered (Automated) words best. Until you have some, you can "
                                 "teach the ones you are still growing.", "row-blurb"))
    if student["word"] is None:
        body.appendChild(ui_button("Sit down with Nino", next_word, "student-start-button", "primary"))
    else:
        french = spoken(WORDS[student["word"]][0])
        word = ui_text("p", f"Nino points at a card: “{french}”. “Qu'est-ce que c'est ?”", "practice-prompt")
        word.id = "student-word"
        body.appendChild(word)
        if student["said"]:
            said = ui_text("p", student["said"], "status-line")
            said.id = "student-said"
            said.setAttribute("role", "status")
            body.appendChild(said)
            body.appendChild(ui_button("Another word", next_word, "student-next-button", "primary"))
        else:
            body.appendChild(ui_text("p", "Which hint will you give?", "practice-context"))
            for kind, label in STUDENT_HINTS:
                body.appendChild(ui_button(label, lambda k=kind: teach_hint(k), f"student-{kind}-button", "choice"))
    if student["taught"]:
        recent = student["taught"][-NOTEBOOK_SHOWN:]
        body.appendChild(ui_text("p", "Nino's notebook: " + ", ".join(
            state.plots_by_id[i].items[0].get("fr", "") for i in reversed(recent)), "row-blurb"))


register_tool("student", "Visiting student", "🎒", "Games", _render,
              note="Teach Nino the words you know. Any hint works; choosing one is your practice.",
              save=_save, load=_load)
