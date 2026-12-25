"""R4-PG-24 spare-capacity favours: a friend types your gift code and borrows some of your spare power for a few
rounds, and can send one back. No server: the code carries the whole gift. It costs the sender nothing."""

import random

import grid_runstate as runstate
from grid_book import book_get, book_put
from grid_deck import btn, esc, panel, para
from grid_state_features import capacity_adjuster, clean_int, feature_field, round_end_hook

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
MAX_UNITS = 30
MIN_UNITS = 5
GIFT_ROUNDS = 5


def _check_letter(text):
    return LETTERS[sum((i + 3) * ord(c) for i, c in enumerate(text)) % len(LETTERS)]


def _sender_text(number):
    out = ""
    for _ in range(4):
        number, digit = divmod(number, len(LETTERS))
        out += LETTERS[digit]
    return out


def make_gift(sender, units):
    body = f"{_sender_text(sender)}{units:02d}"
    return f"GIFT-{body}{_check_letter(body)}"


def read_gift(text):
    """(sender, units) for a whole, untampered code, else None."""
    code = "".join(c for c in str(text).upper() if c.isalnum())
    if code.startswith("GIFT"):
        code = code[4:]
    if len(code) != 7 or not code[4:6].isdigit() or any(c not in LETTERS for c in code[:4]):
        return None
    if _check_letter(code[:6]) != code[6] or not MIN_UNITS <= int(code[4:6]) <= MAX_UNITS:
        return None
    sender = 0
    for letter in reversed(code[:4]):
        sender = sender * len(LETTERS) + LETTERS.index(letter)
    return sender, int(code[4:6])


def _clean_gift(raw):
    if not isinstance(raw, dict) or not raw:
        return {}
    units = clean_int(0, MAX_UNITS)(raw.get("units"))
    return {"units": units, "left": clean_int(0, GIFT_ROUNDS)(raw.get("left"))} if units else {}


feature_field("gift", dict, _clean_gift)


@capacity_adjuster
def gift_capacity(state, capacity):
    return capacity + state.gift["units"] if state.gift.get("left") else capacity


@round_end_hook
def gift_after_round(state, info):
    if state.gift.get("left"):
        state.gift = {"units": state.gift["units"], "left": state.gift["left"] - 1}


def my_sender():
    number = int(book_get("pref:giftid"))
    if not number:
        number = random.randrange(1, len(LETTERS) ** 4)
        book_put("pref:giftid", number)
    return number


def spare_units(state):
    return int(min(MAX_UNITS, max(0.0, state.total_capacity() - state.demand) // 5 * 5))


def receive(state, text):
    """Take a friend's gift. Returns the message to show."""
    gift = read_gift(text)
    if state.works_blocker():
        return state.works_blocker()
    if gift is None:
        return "That is not a whole gift code. Check each letter."
    if gift[0] == my_sender():
        return "That is your own code: give it to a friend."
    if state.gift:
        return "One gift per run, and this run has had it."
    state.gift = {"units": gift[1], "left": GIFT_ROUNDS}
    return (f"A friend lends you {gift[1]} spare capacity for {GIFT_ROUNDS} rounds. You can send one back from your "
            "spare power.")


_play = {"typed": "", "message": "", "code": ""}


def gift_body():
    state = runstate.state
    blocker = state.works_blocker()
    out = para("Lend a friend some spare power with a code, or take theirs. One gift received per run; it lasts "
               f"{GIFT_ROUNDS} rounds. Sending costs you nothing.")
    if blocker:
        return out + para(blocker, "status-line")
    if state.gift.get("left"):
        out += para(f"A friend's {state.gift['units']} spare capacity: {state.gift['left']} round(s) left.", "callout")
    spare = spare_units(state)
    out += btn("gift-make", f"Make a gift code from {spare} spare" if spare >= MIN_UNITS
               else f"You need {MIN_UNITS} spare capacity to send a gift", disabled=spare < MIN_UNITS)
    if _play["code"]:
        out += para(f"Your code: <strong>{_play['code']}</strong> (send it to a friend)", "status-line")
    if _play["message"]:
        out += para(esc(_play["message"]), "status-line")
    return out


def _type(arg, value):
    _play["typed"] = value


def _take(arg, value):
    _play["message"] = receive(runstate.state, value or _play["typed"])
    return True


def _make(arg, value):
    spare = spare_units(runstate.state)
    if spare >= MIN_UNITS and not runstate.state.works_blocker():
        _play["code"] = make_gift(my_sender(), spare)


panel("gift-panel", "deck-play", "Spare-capacity favours", gift_body,
      static=('<input type="text" data-field="gift-code" data-enter="gift-take" maxlength="16" autocomplete="off" '
              'aria-label="Gift code from a friend" placeholder="GIFT-...">'
              '<button type="button" class="secondary" data-action="gift-take">Take the gift</button>'),
      actions={"field:gift-code": _type, "gift-take": _take, "gift-make": _make})
