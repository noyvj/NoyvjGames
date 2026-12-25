"""Made for you (R4-PN): one panel, opened by the "Made for you" button, that lists the personal tools, plus the small strip
above the farm (#mine-strip) for the few things that stay in view. A tool calls register_tool() once; its state, if it has
any, is saved inside the save's "mine" key only when it is not the default. Run is the shared question-by-question helper.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import random

from js import document
from pyodide.ffi import create_proxy

import champ_extras
from champ_extras import open_extra, register_extra, ui_button, ui_text
from champ_calendar import study_today
from champ_grading import check_question_answer
from champ_growth import plot_for_fr
from champ_model import state
from champ_points import record_practice
from champ_questions import generate_question
from champ_quiz import render_question
from champ_util import _element
from champ_watering import water_plot


GROUPS = ("Today", "Games", "Collections", "Looks and friends")
TOOLS = {}              # key -> spec, in the order registered
STRIP = []              # fn(strip) -> True if it added something above the farm
current = {"key": None}
ROUTES = []             # fn(mode, count): one answer watered `count` plots (R4-PN-20)


def note_route(mode, count):
    if count >= 2:
        for listener in ROUTES:
            listener(mode, count)


def water_words(words, mode):
    """Water the plot behind each French word or plot id in `words` (unknown ones are skipped); returns how many."""
    plots = []
    for word in words:
        plot = state.plots_by_id.get(word) or plot_for_fr(word)
        if plot is not None and plot not in plots:
            plots.append(plot)
    count = sum(1 for plot in plots if water_plot(plot) is not None)
    note_route(mode, count)
    return count


def register_tool(key, title, icon, group, render_body, note="", save=None, load=None, on_open=None, label=None):
    """Add a tool to the panel. save() returns its saved value (falsy when default); load(raw) restores it (raw may be
    None or anything at all); label() may give a changing button text."""
    TOOLS[key] = {
        "title": title, "icon": icon, "group": group, "render_body": render_body, "note": note, "save": save,
        "load": load, "on_open": on_open, "label": label,
    }


def open_tool(key):
    if key not in TOOLS:
        return False
    current["key"] = key
    hook = TOOLS[key]["on_open"]
    if hook is not None:
        hook()
    return True


def show_tool(key):
    """Open the panel straight on one tool (used by the strip and the suggestion)."""
    open_extra("mine")
    return open_tool(key)


def back_to_list():
    current["key"] = None


def mine_state():
    saved = {}
    for key, tool in TOOLS.items():
        if tool["save"] is not None:
            value = tool["save"]()
            if value:
                saved[key] = value
    return saved


def load_mine(raw):
    raw = raw if isinstance(raw, dict) else {}
    current["key"] = None
    for key, tool in TOOLS.items():
        if tool["load"] is not None:
            tool["load"](raw.get(key))


def whole(value, high=1_000_000):
    """A saved count: a non-negative whole number no larger than `high`, else 0."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, min(value, high))


def known_plots(raw, limit=1000):
    """The plot ids in a saved list that exist, each once."""
    ids = []
    for plot_id in raw if isinstance(raw, list) else []:
        if isinstance(plot_id, str) and plot_id in state.plots_by_id and plot_id not in ids:
            ids.append(plot_id)
    return ids[:limit]


def new_rng(seed=None):
    """The one place the "Made for you" tools draw randomness: unseeded for a fresh set, seeded to repeat one."""
    return random.Random(seed)


def today_key():
    """The real date, or the in-game day when there is no clock."""
    return study_today() or f"day-{state.current_day}"


def plot_french(plot):
    return plot.label if plot.is_grammar_rule else plot.items[0].get("fr", plot.label)


def plot_english(plot):
    return plot.topic_title if plot.is_grammar_rule else plot.items[0].get("en", "")


def choice_question(context, instruction, prompt, choices, answer):
    """A hand-written multiple-choice question in the shape render_question() draws."""
    return {"context": context, "instruction": instruction, "prompt": prompt, "mode": "choice",
            "choices": list(choices), "answer": answer}


def plot_question(plot, rng, typed=True):
    return generate_question(plot, rng, format=None if typed else "choice")


class Run:
    """A short set of questions asked one at a time. Each answer goes to the practice ledger under `mode`; a right one
    waters its plot (when it has one and `water` is on). With `pause` the answer stays up until Next is pressed."""

    def __init__(self, mode, prefix, pause=False, water=True):
        self.mode, self.prefix, self.pause, self.water = mode, prefix, pause, water
        self.on_finish = None
        self.clear()

    def clear(self):
        self.items, self.index, self.right, self.note, self.shown = [], 0, 0, "", None

    def start(self, items, on_finish=None):
        """items: [(question, plot_id or None)]"""
        self.clear()
        self.items, self.on_finish = list(items), on_finish
        return bool(self.items)

    @property
    def active(self):
        return self.index < len(self.items)

    @property
    def done(self):
        return bool(self.items) and self.index >= len(self.items)

    def answer(self, given):
        if not self.active or self.shown is not None:
            return None
        question, plot_id = self.items[self.index]
        correct = bool(check_question_answer(question, given))
        record_practice(self.mode, correct)
        if correct:
            self.right += 1
            if self.water:
                water_plot(state.plots_by_id.get(plot_id))
        self.note = "Right." if correct else f"It was: {question['answer']}."
        if self.pause:
            self.shown = correct
        else:
            self._advance()
        return correct

    def _advance(self):
        self.index += 1
        self.shown = None
        if self.index >= len(self.items) and self.on_finish is not None:
            self.on_finish(self)

    def next(self):
        if self.shown is not None:
            self._advance()

    def render(self, body):
        if self.note:
            line = ui_text("p", self.note, "status-line")
            line.id = f"{self.prefix}-note"
            line.setAttribute("role", "status")
            body.appendChild(line)
        if not self.active:
            return
        body.appendChild(ui_text("p", f"Question {self.index + 1} of {len(self.items)}", "practice-context"))
        question = self.items[self.index][0]
        if self.shown is None:
            render_question(body, question, self.prefix, self.answer)
            return
        body.appendChild(ui_text("p", question["prompt"], "practice-prompt"))
        body.appendChild(ui_text("p", f"Answer: {question['answer']}", "mine-answer"))
        body.appendChild(ui_button("Next", self.next, f"{self.prefix}-next-button", "primary"))


# --- drawing ----------------------------------------------------------------


def _render_list(body):
    body.appendChild(ui_text("p", "Things made for you. Pick one; none of them is required and nothing runs out.",
                             "practice-note"))
    for group in GROUPS:
        keys = [key for key, tool in TOOLS.items() if tool["group"] == group]
        if not keys:
            continue
        body.appendChild(ui_text("h3", group, "recap-title"))
        box = ui_text("div", "", "mine-list")
        for key in keys:
            tool = TOOLS[key]
            label = tool["label"]() if tool["label"] is not None else f"{tool['icon']} {tool['title']}"
            box.appendChild(ui_button(label, lambda k=key: open_tool(k), f"mine-open-{key}-button"))
        body.appendChild(box)


def _render_body(body):
    key = current["key"]
    if key is None:
        _render_list(body)
        return
    tool = TOOLS[key]
    body.appendChild(ui_button("← Back to the list", back_to_list, "mine-back-button"))
    body.appendChild(ui_text("h3", f"{tool['icon']} {tool['title']}", "recap-title"))
    if tool["note"]:
        body.appendChild(ui_text("p", tool["note"], "practice-note"))
    tool["render_body"](body)


def strip_button(strip, text, handler, button_id, cls="secondary"):
    button = ui_button(text, handler, button_id, cls)
    strip.appendChild(button)
    return button


def ui_select(element_id, label, options, value, on_change):
    """A labelled drop-down (a keyboard and tap friendly picker); on_change(value) then redraws the page."""
    wrap = ui_text("label", label, "mine-select")
    select = document.createElement("select")
    select.id = element_id
    for option_value, text in options:
        option = document.createElement("option")
        option.value = option_value
        option.innerText = text
        select.appendChild(option)
    select.value = value

    def changed(event=None):
        on_change(str(select.value))
        champ_extras.render()

    proxy = create_proxy(changed)
    select.addEventListener("change", proxy)
    if champ_extras._BUILDING:
        champ_extras._PROXIES[champ_extras._BUILDING[-1]].append(proxy)
    wrap.appendChild(select)
    return wrap


def render_mine_strip():
    strip = _element("mine-strip")
    focus_id = champ_extras._focused_id()
    champ_extras._destroy("mine-strip")
    strip.innerHTML = ""
    champ_extras._PROXIES.setdefault("mine-strip", [])
    champ_extras._BUILDING.append("mine-strip")
    try:
        added = [fn(strip) for fn in STRIP]
    finally:
        champ_extras._BUILDING.pop()
    strip.hidden = not any(added)
    champ_extras._restore_focus(focus_id)


register_extra("mine", "Made for you", "🎁", _render_body, growth_note="")
