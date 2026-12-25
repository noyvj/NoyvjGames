"""R4-PS-27: orbit ratio sums. Size a shipment in your head; a right answer adds stock to the world you are on.
Sums follow a fixed order (no luck), wait for you, and a wrong answer costs nothing."""

import sol_runstate as runstate
from sol_econ import update_resource_display
from sol_ft import clean_int, field, refuse, state, view
from sol_rules import PLANETS, planet_state

WORDS = [
    "A tug burns {a} t of fuel for every {b} t of cargo. How many tonnes of fuel for {c} t of cargo?",
    "A freighter covers {b} million km every {a} days. At that speed, how many days for {c} million km?",
    "Every {b} crates need {a} thruster packs. How many packs for {c} crates?",
    "A relay satellite makes {a} orbits every {b} hours. How many orbits in {c} hours?",
]

field("sums_solved", lambda: 0, clean_int(10 ** 9))
field("sum_bonus", lambda: 0, clean_int(10 ** 12))


def sum_number(n):
    """(question, answer) for the nth sum: c = b * m, so the answer a * m is always whole."""
    a = 2 + (n * 3) % 5
    b = a + 2 + (n * 5) % 7
    m = 2 + (n * 7) % 9 + min(n // 10, 10)
    return WORDS[n % len(WORDS)].format(a=a, b=b, c=b * m), a * m


def sum_bonus_for(n):
    return 20 + 5 * min(n, 20)


def _answer(text):
    cleaned = text.replace(",", "").strip()
    _question, answer = sum_number(state["sums_solved"])
    if not cleaned.isdigit() or int(cleaned) != answer:
        return refuse("Not that one. Find how many times the second number fits, then multiply.")
    world = runstate.current_planet if runstate.current_planet in PLANETS else "Earth"
    gain = sum_bonus_for(state["sums_solved"])
    state["sums_solved"] += 1
    state["sum_bonus"] += gain
    planet_state[world]["resource_count"] += gain
    update_resource_display(world)
    return f"Right. The shipment arrives: +{gain} {PLANETS[world]['resource_name']}."


def _sum_data():
    return {"question": sum_number(state["sums_solved"])[0], "bonus": sum_bonus_for(state["sums_solved"]),
            "solved": state["sums_solved"], "earned": state["sum_bonus"]}


view("sums", _sum_data, answer=_answer)
