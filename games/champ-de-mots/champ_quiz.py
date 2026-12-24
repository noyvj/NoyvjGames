"""One question on screen for the panel tools (market day, the village, the voyage, care packages): the prompt with
choice buttons or a typed box, drawn from a generate_question() result.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from js import document

from champ_extras import ui_button, ui_text


def render_question(body, question, key, submit, hidden_choices=()):
    """Draw `question` into `body`; `submit(given)` is called with the pick or the typed text. `key` starts every id."""
    body.appendChild(ui_text("p", f"{question['context']} · {question['instruction']}", "practice-context"))
    body.appendChild(ui_text("p", question["prompt"], "practice-prompt"))
    if question["mode"] == "typed":
        field = document.createElement("input")
        field.id = f"{key}-input"
        field.setAttribute("type", "text")
        field.setAttribute("autocomplete", "off")
        field.setAttribute("aria-label", "Your answer")
        body.appendChild(field)
        body.appendChild(ui_button("Submit", lambda: submit(field.value), f"{key}-submit-button", "primary"))
        return
    for index, choice in enumerate(question["choices"]):
        if choice not in hidden_choices:
            body.appendChild(ui_button(choice, lambda c=choice: submit(c), f"{key}-choice-{index}", "choice"))
