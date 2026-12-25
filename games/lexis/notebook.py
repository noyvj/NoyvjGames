"""Lexis -- the player's notebook and what is saved.

Guesses are free and can be wrong: the notebook stores whatever the player writes and never marks it. The
only feedback is from the world (what happens when they speak) and from confirmation checks, which say how
MANY of the chosen entries are right, never which. That keeps the deduction the player's, not the game's.
"""

from dataclasses import dataclass, field

from pulse import PULSE

FAR_PLANETS = ("tally", "turning")


def _norm(text):
    return " ".join(str(text).lower().split())


def is_message(value):
    """A spoken Bridge message as stored: short, letters, digits and single spaces only."""
    text = str(value)
    return 0 < len(text) <= 60 and all(c.isalnum() or c == " " for c in text)


def _count(value):
    """A whole number of at least 0 for a saved counter; anything else (text, None, a huge float) reads as 0, so
    one damaged field no longer throws away the rest of the save."""
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return 0


def _as_dict(value):
    return value if isinstance(value, dict) else {}


def _as_list(value):
    return value if isinstance(value, list) else []


@dataclass
class Notebook:
    entries: dict = field(default_factory=dict)   # form -> the player's gloss

    def write(self, form, gloss):
        gloss = _norm(gloss)
        if gloss:
            self.entries[form] = gloss
        else:
            self.entries.pop(form, None)

    def truth(self, form, language=PULSE):
        """The real gloss of a form, or None when it spells nothing. Numbers gloss as their digits."""
        if language.is_number_token(form):
            return str(language.number_value(form))
        word = language.by_form(form)
        return word.meaning if word else None

    def confirm(self, forms, language=PULSE, truth=None):
        """How many of the chosen entries are right. Entries that are empty or not chosen do not count and
        are not revealed. `truth` (form -> true gloss or None) lets another language reuse the notebook."""
        truth = truth or (lambda form: self.truth(form, language))
        right = 0
        for form in forms:
            guess = self.entries.get(form)
            if guess is not None and guess == _norm(truth(form) or ""):
                right += 1
        return right

    def to_dict(self):
        return {"entries": dict(self.entries)}

    @staticmethod
    def from_dict(data):
        nb = Notebook()
        for form, gloss in _as_dict(_as_dict(data).get("entries")).items():
            nb.write(str(form), gloss)
        return nb


@dataclass
class LexisState:
    """Everything the save widget stores. Deterministic: there is no random state to save."""

    notebook: Notebook = field(default_factory=Notebook)
    scenes_seen: int = 0
    spoken: list = field(default_factory=list)   # signals the player has sent, oldest first
    # Rung 2 (the Compound language): its own notebook (by component letter), scenes seen and spoken glyphs.
    compound_notebook: Notebook = field(default_factory=Notebook)
    compound_scenes_seen: int = 0
    compound_spoken: list = field(default_factory=list)
    # Rung 3 (the Bridge language): its own notebook (by marker letter p/n/q), scenes seen and spoken messages.
    bridge_notebook: Notebook = field(default_factory=Notebook)
    bridge_scenes_seen: int = 0
    bridge_spoken: list = field(default_factory=list)   # whole messages, e.g. "ku p 0011"
    # Which planets the player has made contact with (the goal for each is in game.py).
    contact: dict = field(default_factory=lambda: {"pulse": False, "compound": False, "bridge": False})
    # Rungs 4 and 5 (far.py): notebooks by number sign and by shape-and-place, scenes seen, messages sent.
    # "tally" and "turning" join `contact` only once made, and are saved only when something is there.
    tally_notebook: Notebook = field(default_factory=Notebook)
    tally_scenes_seen: int = 0
    tally_spoken: list = field(default_factory=list)
    turning_notebook: Notebook = field(default_factory=Notebook)
    turning_scenes_seen: int = 0
    turning_spoken: list = field(default_factory=list)
    # Small one-way facts achievements need ("a Check where every ticked entry was right", "a signal the
    # world could not understand"). Only ever set to True.
    flags: dict = field(default_factory=dict)
    # Crew talks and side rooms (rooms.py), by name; saved by game.py only once something is in them.
    rooms: dict = field(default_factory=dict)
    # Contact setting (levels.py); saved only when it is not the standard one.
    setting: str = "standard"

    def see_next_scene(self, total):
        self.scenes_seen = min(self.scenes_seen + 1, total)

    def to_dict(self):
        data = self._base_dict()
        if self.setting != "standard":
            data["setting"] = self.setting
        for key in FAR_PLANETS:
            notebook = getattr(self, key + "_notebook")
            seen, spoken = getattr(self, key + "_scenes_seen"), getattr(self, key + "_spoken")
            if notebook.entries or seen or spoken:
                data[key] = {"notebook": notebook.to_dict(), "scenes_seen": seen, "spoken": list(spoken)[-200:]}
        return data

    def _base_dict(self):
        return {"version": 3, "notebook": self.notebook.to_dict(), "scenes_seen": self.scenes_seen,
                "spoken": list(self.spoken)[-200:],
                "compound": {"notebook": self.compound_notebook.to_dict(), "scenes_seen": self.compound_scenes_seen,
                             "spoken": list(self.compound_spoken)[-200:]},
                "bridge": {"notebook": self.bridge_notebook.to_dict(), "scenes_seen": self.bridge_scenes_seen,
                           "spoken": list(self.bridge_spoken)[-200:]},
                "contact": dict(self.contact), "flags": {k: True for k, v in self.flags.items() if v}}

    @staticmethod
    def from_dict(data):
        data = _as_dict(data)
        state = LexisState(Notebook.from_dict(data.get("notebook")), _count(data.get("scenes_seen")))
        state.spoken = [str(s) for s in _as_list(data.get("spoken")) if set(str(s)) <= set("01")][-200:]
        comp = _as_dict(data.get("compound"))
        state.compound_notebook = Notebook.from_dict(comp.get("notebook"))
        state.compound_scenes_seen = _count(comp.get("scenes_seen"))
        state.compound_spoken = [str(s) for s in _as_list(comp.get("spoken")) if str(s).isalpha()][-200:]
        bridge = _as_dict(data.get("bridge"))
        state.bridge_notebook = Notebook.from_dict(bridge.get("notebook"))
        state.bridge_scenes_seen = _count(bridge.get("scenes_seen"))
        state.bridge_spoken = [str(s) for s in _as_list(bridge.get("spoken")) if is_message(s)][-200:]
        contact = _as_dict(data.get("contact"))
        state.contact = {"pulse": bool(contact.get("pulse")), "compound": bool(contact.get("compound")),
                         "bridge": bool(contact.get("bridge"))}
        state.flags = {str(k): True for k, v in _as_dict(data.get("flags")).items() if v}
        if data.get("setting") in ("gentle", "sharp"):
            state.setting = data["setting"]
        for key in FAR_PLANETS:
            part = _as_dict(data.get(key))
            setattr(state, key + "_notebook", Notebook.from_dict(part.get("notebook")))
            setattr(state, key + "_scenes_seen", _count(part.get("scenes_seen")))
            setattr(state, key + "_spoken", [str(s) for s in _as_list(part.get("spoken")) if is_message(s)][-200:])
            if contact.get(key):
                state.contact[key] = True
        return state
