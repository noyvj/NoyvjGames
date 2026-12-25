"""Made for you: R4-PN-7, a pen-friend in Paris. Léa texts in simple French; you reply by choosing a sentence, and the
chat branches. A right reply (correct French that fits) waters the plots for its words; a wrong one just lets you pick
again. Hand-written dialogue.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from champ_extras import ui_button, ui_text
from champ_mine import register_tool, water_words
from champ_points import record_practice


AVOIR = "fren151-w3-grammar001"
PAST = "fren152-w11-grammar001"
ALLER = "fren151-w5-grammar002"

# node -> (message, meaning, [(reply, meaning, next node or None when the French is wrong, words or plot ids)])
THREADS = (
    ("hello", "Saying hello", "start"),
    ("weather", "A day in Paris", "start"),
    ("evening", "Last night", "start"),
)
NODES = {
    "hello": {
        "start": ("Salut ! Je m'appelle Léa et j'habite à Paris. Et toi, tu t'appelles comment ?",
                  "Hi! My name is Léa and I live in Paris. And you, what is your name?", (
                      ("Salut Léa ! Moi, je m'appelle Sam.", "Hi Léa! I am Sam.", "age", ("salut",)),
                      ("Je m'appelle est Sam.", "", None, ()),
                      ("Moi, j'habite Sam.", "", None, ()))),
        "age": ("Sympa ! Moi, j'ai vingt ans. Tu as quel âge ?", "Nice! I am twenty. How old are you?", (
            ("J'ai dix-neuf ans.", "I am nineteen.", "likes", (AVOIR,)),
            ("Je suis dix-neuf ans.", "", None, ()),
            ("J'ai dix-neuf années vieux.", "", None, ()))),
        "likes": ("Qu'est-ce que tu aimes faire le week-end ?", "What do you like doing at the weekend?", (
            ("J'aime jouer au foot.", "I like playing football.", "sport", ("aimer", "jouer")),
            ("J'aime écouter de la musique.", "I like listening to music.", "music", ("aimer", "écouter")),
            ("J'aime de joue au foot.", "", None, ()))),
        "sport": ("Moi aussi, j'aime le sport ! Tu joues au foot avec des amis ?",
                  "Me too, I like sport! Do you play football with friends?", (
                      ("Oui, le samedi matin au parc.", "Yes, on Saturday mornings at the park.", "sport_end", ("un parc",)),
                      ("Non, je joue avec mon frère.", "No, I play with my brother.", "sport_end", ("le frère",)),
                      ("Oui, je joue à le parc.", "", None, ()))),
        "music": ("Cool ! Tu joues d'un instrument ?", "Cool! Do you play an instrument?", (
            ("Oui, je joue du piano.", "Yes, I play the piano.", "music_end", ("jouer",)),
            ("Non, mais j'aime chanter.", "No, but I like singing.", "music_end", ("aimer",)),
            ("Oui, je joue au piano.", "", None, ()))),
        "sport_end": ("Super ! Bon match, et à bientôt, Sam !", "Great! Enjoy the match, and see you soon, Sam!", ()),
        "music_end": ("Génial ! Envoie-moi une chanson un jour. À bientôt !",
                      "Brilliant! Send me a song one day. See you soon!", ()),
    },
    "weather": {
        "start": ("Coucou ! Il fait beau à Paris aujourd'hui. Quel temps fait-il chez toi ?",
                  "Hey! It is lovely in Paris today. What is the weather like where you are?", (
                      ("Il pleut ici.", "It is raining here.", "rain", ("il pleut",)),
                      ("Il fait chaud.", "It is hot.", "hot", ()),
                      ("Il fait pluie.", "", None, ()))),
        "rain": ("Oh non ! Prends ton parapluie. Tu vas sortir ?", "Oh no! Take your umbrella. Are you going out?", (
            ("Non, je vais rester à la maison.", "No, I am going to stay home.", "bakery", (ALLER,)),
            ("Oui, je vais à la bibliothèque.", "Yes, I am going to the library.", "bakery",
             ("une bibliothèque", ALLER)),
            ("Oui, je vais à le cinéma.", "", None, ()))),
        "hot": ("Quelle chance ! Tu vas à la plage ?", "Lucky you! Are you going to the beach?", (
            ("Oui, je vais à la plage avec ma sœur.", "Yes, I am going to the beach with my sister.", "bakery",
             ("une plage", "la sœur")),
            ("Non, je vais à la piscine.", "No, I am going to the swimming pool.", "bakery", ("une piscine", ALLER)),
            ("Oui, je vais au plage.", "", None, ()))),
        "bakery": ("Moi, je suis à la boulangerie. Qu'est-ce que tu veux : un croissant ou une baguette ?",
                   "I am at the bakery. What would you like: a croissant or a baguette?", (
                       ("Je voudrais un croissant, s'il te plaît.", "I would like a croissant, please.", "bakery_end",
                        ("un croissant", "une boulangerie")),
                       ("Une baguette, merci !", "A baguette, thanks!", "bakery_end",
                        ("une baguette", "une boulangerie")),
                       ("Je veux une croissant.", "", None, ()))),
        "bakery_end": ("Miam ! Je vais tout manger pour toi. Bisous de Paris !",
                       "Yum! I am going to eat it all for you. Kisses from Paris!", ()),
    },
    "evening": {
        "start": ("Salut ! Hier, j'ai mangé chez mes parents. Et toi, qu'est-ce que tu as fait hier soir ?",
                  "Hi! Yesterday I ate at my parents' place. What did you do last night?", (
                      ("J'ai regardé un film.", "I watched a film.", "film", ("regarder", PAST)),
                      ("J'ai préparé le dîner.", "I made dinner.", "cook", ("préparer", PAST)),
                      ("J'ai regarder un film.", "", None, ()))),
        "film": ("C'était bien ? Tu as regardé le film au cinéma ?", "Was it good? Did you watch it at the cinema?", (
            ("Non, j'ai regardé le film à la maison.", "No, I watched it at home.", "film_end", ("regarder", PAST)),
            ("Oui, avec des amis.", "Yes, with friends.", "film_end", ("un cinéma",)),
            ("Oui, j'ai allé au cinéma.", "", None, ()))),
        "cook": ("Miam ! Qu'est-ce que tu as préparé ?", "Yum! What did you make?", (
            ("J'ai préparé des pâtes.", "I made pasta.", "cook_end", ("préparer", PAST)),
            ("J'ai fait une salade.", "I made a salad.", "cook_end", (PAST,)),
            ("J'ai faisé une salade.", "", None, ()))),
        "film_end": ("Ça a l'air sympa ! On se reparle bientôt. À plus !",
                     "That sounds nice! Talk soon. See you!", ()),
        "cook_end": ("La prochaine fois, je viens manger chez toi ! À plus !",
                     "Next time I am coming to eat at your place! See you!", ()),
    },
}
pen = {"thread": None, "at": {}, "log": [], "note": "", "endings": []}


def thread_node(thread):
    node = pen["at"].get(thread, "start")
    return node if node in NODES[thread] else "start"


def open_thread(thread):
    if thread not in NODES:
        return False
    pen.update({"thread": thread, "log": [], "note": ""})
    return True


def replies(thread, node):
    """The node's replies in a fixed mixed order, so the right one is not always first."""
    options = list(NODES[thread][node][2])
    random.Random(f"{thread}-{node}").shuffle(options)
    return options


def reply(index):
    thread = pen["thread"]
    if thread is None:
        return None
    node = thread_node(thread)
    options = replies(thread, node)
    if not 0 <= index < len(options):
        return None
    french, english, following, words = options[index]
    right = following is not None
    record_practice("penfriend", right)
    if not right:
        pen["note"] = f"Léa looks puzzled by “{french}”. Try another reply."
        return False
    watered = water_words(words, "penfriend")
    pen["note"] = f"Sent. {english}" + (f" Plots watered: {watered}." if watered else "")
    pen["log"] = (pen["log"] + [(NODES[thread][node][0], french)])[-8:]
    pen["at"][thread] = following
    ending = f"{thread}:{following}"
    if not NODES[thread][following][2] and ending not in pen["endings"]:
        pen["endings"].append(ending)
    return True


def restart_thread():
    pen["at"].pop(pen["thread"], None)
    pen.update({"log": [], "note": ""})


def _leave_thread():
    pen.update({"thread": None, "log": [], "note": ""})


def all_endings():
    return [f"{thread}:{node}" for thread, nodes in NODES.items() for node, spec in nodes.items() if not spec[2]]


def _save():
    if not pen["at"] and not pen["endings"]:
        return None
    return {"at": dict(pen["at"]), "endings": sorted(pen["endings"])}


def _load(raw):
    raw = raw if isinstance(raw, dict) else {}
    at, endings = raw.get("at"), raw.get("endings")
    pen["at"] = {
        t: n for t, n in (at.items() if isinstance(at, dict) else ())
        if t in NODES and isinstance(n, str) and n in NODES[t]
    }
    pen["endings"] = [e for e in all_endings() if isinstance(endings, list) and e in endings]
    _leave_thread()


def _bubble(body, text, mine=False):
    body.appendChild(ui_text("p", text, "mine-bubble mine-bubble--me" if mine else "mine-bubble"))


def _render(body):
    body.appendChild(ui_text("p", f"Endings found: {len(pen['endings'])} of {len(all_endings())}.", "status-line"))
    thread = pen["thread"]
    if thread is None:
        for key, name, _start in THREADS:
            body.appendChild(ui_button(f"💬 {name}", lambda k=key: open_thread(k), f"penfriend-thread-{key}-button"))
        return
    node = thread_node(thread)
    message, meaning, options = NODES[thread][node]
    chat = ui_text("div", "", "mine-chat")
    for theirs, mine in pen["log"]:
        _bubble(chat, theirs)
        _bubble(chat, mine, mine=True)
    _bubble(chat, message)
    body.appendChild(chat)
    if pen["note"]:
        note = ui_text("p", pen["note"], "status-line")
        note.id = "penfriend-note"
        note.setAttribute("role", "status")
        body.appendChild(note)
    body.appendChild(ui_button("What did Léa say?", lambda: pen.update({"note": meaning}), "penfriend-meaning-button"))
    for index, option in enumerate(replies(thread, node)):
        if options:
            body.appendChild(ui_button(option[0], lambda i=index: reply(i), f"penfriend-reply-{index}", "choice"))
    if not options:
        body.appendChild(ui_text("p", "The end of this chat.", "practice-note"))
    body.appendChild(ui_button("Start this chat again", restart_thread, "penfriend-restart-button"))
    body.appendChild(ui_button("Other chats", _leave_thread, "penfriend-threads-button"))


register_tool("penfriend", "Pen-friend in Paris", "💌", "Games", _render,
              note="Léa writes in simple French. Choose a reply: only correct French that fits moves the chat on, and it "
                   "waters the plots for its words.", save=_save, load=_load)
