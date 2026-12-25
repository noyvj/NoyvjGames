"""R4-PG-26 unit conversion puzzles (kW, MW, GW): a right answer pays a small funds bonus, up to three a round, and
every one counts. Questions come in a fixed order from how many you have solved, so there is no luck."""

import random

import grid_runstate as runstate
from grid_book import book_add, book_get, recording
from grid_deck import btn, panel, para
from grid_state_features import clean_int, feature_field

BONUS = 5
PAID_PER_ROUND = 3
UNITS = (("kW", 1), ("MW", 1000), ("GW", 1000000))
VALUES = (0.5, 2, 3, 5, 8, 12, 25, 40, 75, 120, 250, 600)

feature_field("convert_round", lambda: 0, clean_int(0, 10 ** 6))
feature_field("convert_paid", lambda: 0, clean_int(0, PAID_PER_ROUND))
feature_field("convert_bonus", lambda: 0, clean_int(0, 10 ** 9))


def number_text(value):
    return f"{value:,.6f}".rstrip("0").rstrip(".")


def question(index):
    """(text, answer in the target unit, target unit, the three choices)."""
    rng = random.Random(f"grid-units-{index}")
    from_at = rng.randrange(3)
    to_at = (from_at + 1 + rng.randrange(2)) % 3
    value = VALUES[rng.randrange(len(VALUES))]
    (from_name, from_kw), (to_name, to_kw) = UNITS[from_at], UNITS[to_at]
    answer = value * from_kw / to_kw
    wrong = [answer * 1000, answer / 1000, answer * 10, answer / 10]
    choices = [answer] + rng.sample(wrong, 2)
    rng.shuffle(choices)
    return f"How many {to_name} is {number_text(value)} {from_name}?", answer, to_name, choices


def solved_count():
    return int(book_get("count:units"))


_message = {"text": ""}


def answer_question(state, choice):
    index = solved_count()
    _text, answer, unit, choices = question(index)
    if not 0 <= choice < len(choices):
        return False
    if choices[choice] != answer:
        _message["text"] = "Not that one. 1 GW is 1,000 MW, and 1 MW is 1,000 kW. Nothing is lost: try again."
        return False
    if not recording(state):
        _message["text"] = "Right."
        return False
    book_add("count:units")
    if state.convert_round != state.round_number:
        state.convert_round, state.convert_paid = state.round_number, 0
    text = f"Right: {number_text(answer)} {unit}."
    if state.convert_paid < PAID_PER_ROUND and not state.works_blocker():
        state.convert_paid += 1
        state.convert_bonus += BONUS
        state.funds += BONUS
        state.lifetime_revenue += BONUS
        text += f" +{BONUS} funds."
    else:
        text += " Counted (no more bonus this round)."
    _message["text"] = text
    return True


def units_body():
    text, _answer, unit, choices = question(solved_count())
    out = para(f"Solved: {solved_count()}. The first {PAID_PER_ROUND} right answers each round pay {BONUS} funds.")
    out += para(text, "callout")
    for index, choice in enumerate(choices):
        out += btn("units-pick", f"{number_text(choice)} {unit}", index) + " "
    if _message["text"]:
        out += para(_message["text"], "status-line")
    return out


panel("units-panel", "deck-play", "Power unit puzzles", units_body,
      actions={"units-pick": lambda arg, value: answer_question(runstate.state, int(arg))},
      summary=lambda: f"Power unit puzzles ({solved_count()} solved)")
