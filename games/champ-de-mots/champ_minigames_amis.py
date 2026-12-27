"""Faux Amis: the arcade game built on the live false-friends list (champ_minigames_amislist.py reads and caches it).
Part of the split of the old single-file minigames.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

import champ_minigames_runstate as runstate
from champ_minigames_amislist import AMIS_MIN_ENTRIES, AMIS_QUESTIONS, amis_source_line, entry_listeners, fetch_amis
from champ_minigames_core import DIFFICULTY_LABELS, _build_answer_area, _check, _record, context_line
from champ_minigames_arcade import _Arcade


# render() is defined in champ_minigames_registry, which comes later in the module list; that module puts it here when
# it loads (see the end of champ_minigames_registry.py). Calls below find it at run time.
render = None

AMIS_DIFFICULTY = {
    "slower": {"seconds": 30, "lives": 6},
    "normal": {"seconds": 18, "lives": 3},
    "faster": {"seconds": 10, "lives": 2},
}


def _amis_similarity(entry):
    import difflib  # noqa: PLC0415
    return difflib.SequenceMatcher(None, entry["fr"], entry["en"]).ratio()


class _AmisGame(_Arcade):
    key = "amis"
    open_label = "\U0001F575 Faux Amis"
    close_label = "Close Faux Amis"
    start_label = "Start Faux Amis"
    again_label = "Play again"
    difficulty_table = AMIS_DIFFICULTY
    asked = 0
    run = ()

    def describe(self, level):
        p = self.difficulty_table[level]
        return f"{DIFFICULTY_LABELS[level]}: {p['seconds']} seconds for each of {AMIS_QUESTIONS} questions, {p['lives']} lives."

    def reset_pool(self):
        self._pool = None

    def build_pool(self):
        return [e for e in runstate.amis_entries if not e["partial"] and e["en"] not in [m.lower() for m in e["means"]]]

    def available(self):
        return True

    def lock_reason(self):
        if runstate.amis_status == "ready":
            return None
        if runstate.amis_status == "loading":
            return "Reading the list now. This takes a moment."
        return "The list could not be read just now, so there is nothing to ask. Close this panel and open it again later."

    def toggle(self, event=None):
        opening = not self.open
        super().toggle(event)
        if opening:
            fetch_amis()

    def open_panel(self):
        super().open_panel()
        fetch_amis()

    def start(self, event=None):
        if runstate.amis_status != "ready" or len(self.pool()) < AMIS_MIN_ENTRIES:
            return None
        return super().start(event)

    def begin(self):
        entries = self.pool()
        picked = self.rng.sample(entries, min(AMIS_QUESTIONS, len(entries)))
        # increasingly sneaky: the pairs that look least alike first, the near-twins last
        picked.sort(key=_amis_similarity)
        self.run = picked
        self.asked = 0
        self.question_seconds = self.params()["seconds"]
        self.time_remaining = self.question_seconds

    def _distractors(self, entry, count):
        pool = self.pool()
        banned = {entry["en"].lower()} | {m.lower() for m in entry["means"]}
        options = []
        for other in self.rng.sample(pool, min(len(pool), 40)):
            meaning = other["means"][0]
            if meaning.lower() not in banned and meaning.lower() not in {o.lower() for o in options}:
                options.append(meaning)
            if len(options) == count:
                break
        return options

    def new_round(self):
        entry = self.run[self.asked]
        true_meaning = entry["means"][0]
        choices = [true_meaning, entry["en"]] + self._distractors(entry, 2)
        self.rng.shuffle(choices)
        self.round = {
            "mode": "choice",
            "plot_id": None,
            "variant": "amis",
            "context": f"Looks like the English “{entry['en']}”",
            "instruction": "What does this French word really mean?",
            "prompt": entry["fr"],
            "choices": choices,
            "answer": true_meaning,
            "entry": entry,
        }
        self.asked += 1
        self.time_remaining = self.question_seconds

    def waters_labels(self):
        return []

    def stats(self):
        values = super().stats()
        values["combo"] = f"Question {min(self.asked, AMIS_QUESTIONS)} of {len(self.run) or AMIS_QUESTIONS}"
        return values

    def on_time_up(self):
        if self.round is not None:
            self.settle(False, timed_out=True)

    def settle(self, correct, timed_out=False):
        question = self.round
        entry = question["entry"]
        _record(self.key, correct)
        said = f"“{entry['fr']}” means {question['answer']}, not “{entry['en']}”."
        if correct:
            self.note = "Yes: " + said
            self.combo += 1
            self.score += self.award()
        else:
            self.note = ("Time ran out. " if timed_out else "Not quite. ") + said
            self.combo = 0
            self.lives -= 1
        if self.lives <= 0:
            self.end("lives")
        elif self.asked >= len(self.run):
            self.end("cleared")
        else:
            self.new_round()

    def submit(self, given):
        if not self.active or self.round is None:
            return None
        correct = _check(self.round, given)
        self.settle(correct)
        render()
        return correct

    def cleared_text(self):
        return f"All {len(self.run)} asked! Score: {self.score} (best this session: {self.best})."

    def clear_round_ui(self):
        self.el("choices").innerHTML = ""
        self.el("context").innerText = ""
        self.el("prompt").innerText = ""

    def draw_round(self):
        self.el("context").innerText = context_line(self.round)
        self.el("prompt").innerText = self.round["prompt"]
        _build_answer_area(self.key, self.round, self.el("choices"), self.proxies, self.submit)

    def render(self):
        super().render()
        self.el("source").innerText = amis_source_line()


AMIS = _AmisGame()
entry_listeners.append(AMIS.reset_pool)
