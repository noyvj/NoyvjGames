"""R4-PG-7 two operators: the panel. Each player opens the same code on their own screen (or passes one device round),
keeps to their own half, and reads the other their choice number to check the plan."""

import grid_runstate as runstate
from grid_book import book_count, book_set
from grid_coop import build_case, clean_code, new_code, outcome
from grid_deck import btn, panel, para

_play = {"code": "", "case": None, "seat": "", "mask": 0, "typed": "", "partner": "", "result": ""}


def _open(code):
    _play.update(code=code, case=build_case(code), seat="", mask=0, partner="", result="")


def coop_body():
    case, seat = _play["case"], _play["seat"]
    out = para("Two players, two screens (or pass one device). Open the same code, take one seat each and talk: cover "
               "the evening peak without going over the budget. Nothing is timed.")
    out += btn("coop-new", "New case") + " " + btn("coop-join", "Open the typed code")
    out += f"<p>Plans you have finished together: {book_count('coop:')}</p>"
    if case is None:
        return out
    out += para(f"Case code {_play['code']}. Shared budget: {case['budget']}.", "callout")
    out += (btn("coop-seat", "I am seat A (supply)", "A", pressed=seat == "A") + " "
            + btn("coop-seat", "I am seat B (demand)", "B", pressed=seat == "B"))
    if not seat:
        return out
    if seat == "A":
        out += para("Your units. Switch on the ones you will run. You cannot see demand or weather: ask.")
        items = [f"{u['name']}: gives {u['output']}, costs {u['cost']}" for u in case["supply"]]
    else:
        demand = ", ".join(f"{d['name']} {d['demand']}" for d in case["districts"])
        out += para(f"Peak demand by district: {demand}. {case['forecast'][2]}")
        out += para("Your programmes. Switch on the ones you will run. You cannot see the supply units: ask.")
        items = [f"{p['name']}: saves {p['saving']}, costs {p['cost']}" for p in case["programmes"]]
    for index, text in enumerate(items):
        on = bool(_play["mask"] >> index & 1)
        out += '<div class="deck-row">' + btn("coop-toggle", ("✔ " if on else "") + text, index, pressed=on) + "</div>"
    out += para(f"Your choice number (read it to your partner): {_play['mask']}", "status-line")
    if _play["result"]:
        out += para(_play["result"], "callout")
    return out


def _type_code(arg, value):
    _play["typed"] = value


def _type_partner(arg, value):
    _play["partner"] = value


def _new(arg, value):
    _open(new_code())


def _join(arg, value):
    code = clean_code(_play["typed"])
    if code:
        _open(code)


def _seat(arg, value):
    _play.update(seat=arg, mask=0, result="")


def _toggle(arg, value):
    _play["mask"] ^= 1 << int(arg)
    _play["result"] = ""


def _check_together(arg, value):
    case, seat = _play["case"], _play["seat"]
    other = str(_play["partner"]).strip()
    limit = 2 ** (4 if seat == "A" else 6)
    if case is None or not seat or not other.isdigit() or int(other) >= limit:
        _play["result"] = f"Open a case, take a seat, then type your partner's choice number (0 to {limit - 1})."
        return
    supply, programmes = (_play["mask"], int(other)) if seat == "A" else (int(other), _play["mask"])
    short, cost = outcome(case, supply, programmes)
    if short == 0 and cost <= case["budget"]:
        _play["result"] = f"Peak covered for {cost} of {case['budget']}. Well talked."
        book_set(f"coop:{_play['code']}", 1)
    else:
        parts = ([f"short by {short}"] if short else []) + ([f"{cost - case['budget']} over budget"]
                                                           if cost > case["budget"] else [])
        _play["result"] = "Not yet: " + " and ".join(parts) + ". Change something and read each other the new number."


panel("coop-panel", "deck-play", "Two operators", coop_body,
      static=('<input type="text" data-field="coop-code" data-enter="coop-join" maxlength="5" autocomplete="off" '
              'aria-label="Case code from your partner" placeholder="Case code">'
              '<input type="text" inputmode="numeric" data-field="coop-partner" data-enter="coop-check" maxlength="2" '
              'aria-label="Partner\'s choice number" placeholder="Partner\'s number">'
              '<button type="button" class="secondary" data-action="coop-check">Check together</button>'),
      actions={"field:coop-code": _type_code, "field:coop-partner": _type_partner, "coop-new": _new,
               "coop-join": _join, "coop-seat": _seat, "coop-toggle": _toggle, "coop-check": _check_together})
