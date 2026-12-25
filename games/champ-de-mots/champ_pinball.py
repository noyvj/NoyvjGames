"""Pronoun Pinball (CHMG-31): each sentence has one noun group; send the ball to the pronoun slot that replaces it
(le, la, les, lui, en, y). Untimed and calm: the ball only bounces while it waits. Every sentence is written out by hand
with its rewritten form, so no French is put together by rule. Each shot is one practice-score entry ('Pronoun Pinball').
No farm plot moves.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from champ_extras import register_extra, ui_button, ui_text
from champ_points import record_practice
from champ_proficiency import PROFICIENCY_RNG


# render() is defined in champ_renderer, which comes later in the module list; champ_renderer puts it here when it
# loads (see the end of champ_renderer.py). Calls below find it at run time.
render = None

ROUND_BALLS = 10
SLOTS = ("le", "la", "les", "lui", "en", "y")
HINTS = {
    "le": "le replaces a masculine thing that is the direct object.",
    "la": "la replaces a feminine thing that is the direct object.",
    "les": "les replaces several things that are the direct object.",
    "lui": "lui replaces à + a person.",
    "en": "en replaces de, du, de la or des + a thing, or what follows a number.",
    "y": "y replaces à + a place or a thing, or another word of place.",
}
# pronoun: (sentence, the noun group to send, the rewritten sentence)
SENTENCES = {
    "le": (("Je regarde le film.", "le film", "Je le regarde."), ("Tu fermes le livre.", "le livre", "Tu le fermes."),
           ("Nous prenons le bus.", "le bus", "Nous le prenons."), ("Elle cherche le parc.", "le parc", "Elle le cherche."),
           ("Il mange le sandwich.", "le sandwich", "Il le mange.")),
    "la": (("Je mange la pomme.", "la pomme", "Je la mange."), ("Tu regardes la télévision.", "la télévision", "Tu la regardes."),
           ("Nous visitons la cathédrale.", "la cathédrale", "Nous la visitons."), ("Elle porte la robe.", "la robe", "Elle la porte."),
           ("J'aime la musique.", "la musique", "Je l'aime.")),
    "les": (("J'achète les fraises.", "les fraises", "Je les achète."), ("Il regarde les photos.", "les photos", "Il les regarde."),
            ("Tu fais les courses.", "les courses", "Tu les fais."), ("Nous mangeons les légumes.", "les légumes", "Nous les mangeons."),
            ("Elle prépare les valises.", "les valises", "Elle les prépare.")),
    "lui": (("Je parle à Marie.", "à Marie", "Je lui parle."), ("Tu écris à Paul.", "à Paul", "Tu lui écris."),
            ("Il téléphone à sa mère.", "à sa mère", "Il lui téléphone."), ("Elle répond au professeur.", "au professeur", "Elle lui répond."),
            ("Nous donnons un cadeau à Julie.", "à Julie", "Nous lui donnons un cadeau.")),
    "en": (("Je veux du café.", "du café", "J'en veux."), ("Il a deux frères.", "frères", "Il en a deux."),
           ("Tu manges de la salade.", "de la salade", "Tu en manges."), ("Nous buvons de l'eau.", "de l'eau", "Nous en buvons."),
           ("Elle achète des tomates.", "des tomates", "Elle en achète.")),
    "y": (("Je vais à la boulangerie.", "à la boulangerie", "J'y vais."), ("Nous allons au cinéma.", "au cinéma", "Nous y allons."),
          ("Tu habites à Paris.", "à Paris", "Tu y habites."), ("Il pense à ses vacances.", "à ses vacances", "Il y pense."),
          ("Elle va à la piscine.", "à la piscine", "Elle y va.")),
}
pinball = {"phase": "setup", "balls": [], "index": 0, "right": 0, "last": "", "shot": None, "caught": {}}  # changed in place


def all_balls():
    return [(slot, row) for slot in SLOTS for row in SENTENCES[slot]]


def start_pinball(rng=None):
    rng = PROFICIENCY_RNG if rng is None else rng
    balls = rng.sample(all_balls(), ROUND_BALLS)
    pinball.update({"phase": "play", "balls": balls, "index": 0, "right": 0, "last": "", "shot": None,
                    "caught": {slot: 0 for slot in SLOTS}})


def current_ball():
    return pinball["balls"][pinball["index"]] if pinball["phase"] == "play" else None


def shoot(slot):
    """Send the ball to a pronoun slot. Returns whether it was the right one, or None."""
    ball = current_ball()
    if ball is None or slot not in SLOTS:
        return None
    answer, (_sentence, _noun, rewritten) = ball
    good = slot == answer
    if good:
        pinball["right"] += 1
        pinball["caught"][slot] += 1
        pinball["last"] = f"✓ {rewritten}"
    else:
        pinball["last"] = f"✗ It goes in “{answer}”: {rewritten} {HINTS[answer]}"
    pinball["shot"] = [SLOTS.index(slot), good]
    record_practice("pinball", good)
    pinball["index"] += 1
    if pinball["index"] >= len(pinball["balls"]):
        pinball["phase"] = "done"
    return good


def _ball(cls):
    ball = ui_text("span", "", cls)
    ball.setAttribute("aria-hidden", "true")
    return ball


def _render_table(body):
    table = ui_text("div", "", "pinball-table")
    for number in (1, 2, 3):
        table.appendChild(_ball(f"pinball-bumper pinball-bumper--{number}"))
    if current_ball() is not None:
        table.appendChild(_ball("pinball-ball pinball-ball--waiting"))
    if pinball["shot"] is not None:
        slot, good = pinball["shot"]
        table.appendChild(_ball(f"pinball-ball pinball-ball--shot pinball-slot-{slot}" + ("" if good else " pinball-ball--missed")))
    row = ui_text("div", "", "pinball-slots")
    row.setAttribute("role", "group")
    row.setAttribute("aria-label", "Pronoun slots")
    for slot in SLOTS:
        button = ui_button(slot, lambda s=slot: shoot(s), f"pinball-{slot}-button", "pinball-slot", disabled=current_ball() is None)
        button.setAttribute("aria-label", f"Send to {slot}, {pinball['caught'].get(slot, 0)} caught")
        button.setAttribute("data-caught", "●" * pinball["caught"].get(slot, 0))
        row.appendChild(button)
    table.appendChild(row)
    body.appendChild(table)


def _render_body(body):
    if pinball["phase"] == "setup":
        body.appendChild(ui_text(
            "p", "Each sentence has a noun group in bold. Send the ball to the pronoun that would replace it. No clock, and "
            "the ball waits as long as you like.", "practice-note"))
        body.appendChild(ui_button("Launch the first ball", start_pinball, "pinball-start-button", "primary"))
        return
    last = ui_text("p", pinball["last"], "status-line")
    last.id = "pinball-feedback"
    last.setAttribute("role", "status")
    body.appendChild(last)
    ball = current_ball()
    if ball is not None:
        sentence, noun = ball[1][0], ball[1][1]
        before, after = sentence.split(noun, 1)
        body.appendChild(ui_text("p", f"Ball {pinball['index'] + 1} of {len(pinball['balls'])}", "practice-context"))
        line = ui_text("p", "", "practice-prompt")
        line.setAttribute("lang", "fr")
        line.setAttribute("aria-label", f"{sentence} Replace: {noun}")
        for tag, text in (("span", before), ("strong", noun), ("span", after)):
            line.appendChild(ui_text(tag, text, "pinball-part"))
        body.appendChild(line)
    else:
        body.appendChild(ui_text("p", f"All balls played: {pinball['right']} of {len(pinball['balls'])} in the right slot.", "status-line"))
        body.appendChild(ui_button("Another round", start_pinball, "pinball-again-button", "primary"))
    _render_table(body)


register_extra(
    "pinball", "Pronoun Pinball", "🎱", _render_body,
    growth_note="Does not grow farm plots: it counts in your practice score under Pronoun Pinball.",
)
