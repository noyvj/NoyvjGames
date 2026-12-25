"""Made for you: phrase packs, hand-written. R4-PN-22, the everyday rights pack (asking for help with health, housing and
water, and helping others). R4-PN-30, the banter pack (friendly things to say in a game).
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from champ_extras import ui_button, ui_text
from champ_growth import plot_for_fr
from champ_mine import Run, choice_question, register_tool


RIGHTS = (
    ("Health", (
        ("J'ai besoin d'un médecin.", "I need a doctor.", "médecin"),
        ("Je ne me sens pas bien.", "I do not feel well.", ""),
        ("Où est la pharmacie ?", "Where is the pharmacy?", "une pharmacie"),
        ("J'ai mal ici.", "It hurts here.", ""),
        ("C'est une urgence.", "It is an emergency.", ""),
        ("Appelez le 112.", "Call 112 (the emergency number in Europe).", ""),
    )),
    ("Housing", (
        ("Je cherche un logement.", "I am looking for somewhere to live.", ""),
        ("Le chauffage ne marche pas.", "The heating is not working.", ""),
        ("Il y a une fuite d'eau.", "There is a water leak.", ""),
        ("Où puis-je dormir ce soir ?", "Where can I sleep tonight?", ""),
        ("Tout le monde a droit à un logement.", "Everyone has a right to housing.", ""),
    )),
    ("Water", (
        ("Est-ce que l'eau est potable ?", "Is the water safe to drink?", ""),
        ("Il n'y a pas d'eau.", "There is no water.", ""),
        ("J'ai soif.", "I am thirsty.", ""),
        ("L'accès à l'eau est un droit.", "Access to water is a right.", ""),
    )),
    ("Asking for help, and helping", (
        ("Au secours !", "Help!", ""),
        ("Pouvez-vous m'aider, s'il vous plaît ?", "Can you help me, please?", ""),
        ("Pouvez-vous parler plus lentement ?", "Can you speak more slowly?", ""),
        ("Est-ce que je peux vous aider ?", "Can I help you?", ""),
        ("Vous avez besoin d'aide ?", "Do you need help?", ""),
        ("Je vais appeler quelqu'un.", "I am going to call someone.", ""),
        ("Asseyez-vous.", "Sit down.", ""),
    )),
)


def pack_questions(context, groups, rng, size=10):
    """[(question, plot_id or None)]: French to English and English to French, chosen from the whole pack."""
    phrases = [phrase for _name, rows in groups for phrase in rows]
    items = []
    for french, english, word in rng.sample(phrases, min(size, len(phrases))):
        side = rng.choice((0, 1))
        pair = (french, english)
        others = rng.sample([p[1 - side] for p in phrases if p[0] != french], 3)
        choices = others + [pair[1 - side]]
        rng.shuffle(choices)
        instruction = "Pick the meaning" if side == 0 else "Pick the French"
        plot = plot_for_fr(word) if word else None
        items.append((choice_question(context, instruction, pair[side], choices, pair[1 - side]),
                      plot.plot_id if plot else None))
    return items


def _render_pack(body, run, start, groups, prefix):
    if run.active or run.done:
        run.render(body)
        if run.done:
            body.appendChild(ui_text("p", f"{run.right} of {len(run.items)} right.", "status-line"))
            body.appendChild(ui_button("Read the phrases", run.clear, f"{prefix}-list-button"))
        return
    body.appendChild(ui_button("Practise ten", start, f"{prefix}-start-button", "primary"))
    for name, rows in groups:
        body.appendChild(ui_text("h4", name, "recap-title"))
        for french, english, _word in rows:
            line = ui_text("p", "", "dashboard-practice-row")
            said = ui_text("strong", french)
            said.setAttribute("lang", "fr")
            line.appendChild(said)
            line.appendChild(ui_text("span", f"  {english}"))
            body.appendChild(line)


# --- R4-PN-22: everyday rights pack -----------------------------------------

rights_run = Run("rights", "rights")


def start_rights():
    return rights_run.start(pack_questions("Everyday rights", RIGHTS, random.Random()))


register_tool("rights", "Everyday rights pack", "🤝", "Games",
              lambda body: _render_pack(body, rights_run, start_rights, RIGHTS, "rights"),
              note="French for asking for help with health, housing and water, and for helping someone else.",
              load=lambda raw: rights_run.clear())


# --- R4-PN-30: banter pack ----------------------------------------------------

BANTER = (
    ("Accusing and denying", (
        ("C'est louche !", "That is suspicious!", ""),
        ("Ce n'est pas moi !", "It was not me!", ""),
        ("Je te jure !", "I swear!", ""),
        ("J'ai tout vu !", "I saw everything!", ""),
        ("Je t'ai à l'œil.", "I have my eye on you.", ""),
        ("Fais-moi confiance.", "Trust me.", ""),
    )),
    ("Disbelief", (
        ("Tu es sérieux ?", "Are you serious?", ""),
        ("N'importe quoi !", "What nonsense!", ""),
        ("Tu rigoles ?", "Are you joking?", ""),
        ("Pas du tout !", "Not at all!", ""),
    )),
    ("Winning and losing", (
        ("Bien joué !", "Nicely played!", ""),
        ("Trop fort !", "Too good!", ""),
        ("C'est pas juste !", "That is not fair!", ""),
        ("Tu triches !", "You are cheating!", ""),
        ("La prochaine fois, c'est moi qui gagne.", "Next time I am the one who wins.", ""),
    )),
)
banter_run = Run("banter", "banter")


def start_banter():
    return banter_run.start(pack_questions("Banter", BANTER, random.Random()))


register_tool("banter", "Banter pack", "😜", "Games",
              lambda body: _render_pack(body, banter_run, start_banter, BANTER, "banter"),
              note="Playful French for games with friends. Kept friendly: it is for people who are in on the joke.",
              load=lambda raw: banter_run.clear())
