"""The "City and people" panels (the deck-city mount) and their notices."""

import grid_runstate as runstate
from grid_city import (
    BILL_STRAIN_PERCENT, HOUSEHOLDS, bill_parts, household_bill, COMPENSATION, NEWS_DEMAND, NEWS_EVERY, NEWS_NOTICE_ROUNDS, SUPPORT_REVENUE_BONUS, SUPPORT_REWARD_AT, VOICES,
    answer_consultation, consult_waiting, news_active, news_upcoming, toggle_news,
)
from grid_deck import btn, notice, panel, para
from grid_rules import PLANT_LABEL


def _news_lines(state):
    lines = []
    for away, title, demand in news_upcoming(state):
        lines.append(f"{title} in {away} round{'s' if away > 1 else ''} (+{demand} demand).")
    return lines


@notice
def news_notice():
    lines = _news_lines(runstate.state)
    return para("City news: " + " ".join(lines), "callout") if lines else ""


def news_body():
    state = runstate.state
    out = para(
        f"Big new projects open every {NEWS_EVERY} rounds and add {NEWS_DEMAND[0]} to {NEWS_DEMAND[-1]} demand for good. "
        f"You hear about each one {NEWS_NOTICE_ROUNDS} rounds ahead, so you can plan your builds. Off by default."
    )
    out += btn("news-toggle", "City news: ON" if state.news_from else "City news: OFF", pressed=bool(state.news_from))
    if state.news_from and not news_active(state):
        out += para("City news is paused in campaign levels and the daily grid.")
    elif state.news_from:
        out += para(" ".join(_news_lines(state)) or "Nothing announced yet.")
    return out


def _toggle_news(arg, value):
    toggle_news(runstate.state)


panel("news-panel", "deck-city", "City news", news_body, actions={"news-toggle": _toggle_news})


@notice
def consult_notice():
    plant = consult_waiting(runstate.state)
    if not plant:
        return ""
    return para(f"Residents want a word about your {PLANT_LABEL[plant]} plant.", "callout") + btn(
        "open-panel", "Hear them out", "consult-panel")


def consult_body():
    state = runstate.state
    out = para(
        "Invented residents speak up the first time you build each kind of plant. You choose what to offer. At community "
        f"support {SUPPORT_REWARD_AT} or more, met demand earns {round((SUPPORT_REVENUE_BONUS - 1) * 100)}% extra; low "
        "support costs nothing. Off by default."
    )
    out += btn("consult-toggle", "Consultation: ON" if state.consult_on else "Consultation: OFF", pressed=state.consult_on)
    if not state.consult_on:
        return out
    out += para(f"Community support: {state.community_support} of 100.", "status-line")
    plant = consult_waiting(state)
    if plant:
        out += f"<h4>About your {PLANT_LABEL[plant]} plant</h4><ul>"
        out += "".join(f"<li><strong>{who}:</strong> {says}</li>" for who, says in VOICES[plant][1]) + "</ul>"
        for key, (label, cost, _change) in COMPENSATION.items():
            out += btn("consult-answer", f"{label} ({cost})" if cost else label, key, state.funds < cost)
    else:
        out += para("No one is waiting to speak.")
    for done, choice in state.consult_log.items():
        out += para(f"{PLANT_LABEL[done]}: you offered {COMPENSATION[choice][0].lower()}.")
    return out


def _toggle_consult(arg, value):
    runstate.state.consult_on = not runstate.state.consult_on


def _answer(arg, value):
    return answer_consultation(runstate.state, arg)


panel("consult-panel", "deck-city", "Community consultation", consult_body,
      actions={"consult-toggle": _toggle_consult, "consult-answer": _answer})


def bill_body():
    state = runstate.state
    bill = household_bill(state)
    out = para("Made-up money for this game, not real prices. It follows your fuel mix, what you built, any shortfall "
               "and last round's damage.")
    out += para(f"Average electricity bill: ${bill} a month.", "status-line")
    out += "<ul>" + "".join(f"<li>{what}: ${amount}</li>" for what, amount in bill_parts(state)) + "</ul>"
    for who, income in HOUSEHOLDS:
        share = bill * 100 / income
        word = "a strain: other things get cut first" if share > BILL_STRAIN_PERCENT else "manageable"
        out += para(f"{who} (${income} a month): {share:.1f}% of income, {word}.")
        out += f'<meter min="0" max="15" high="{BILL_STRAIN_PERCENT}" value="{share:.1f}" aria-label="{who} bill share"></meter>'
    return out


panel("bill-panel", "deck-city", "Household bills", bill_body,
      summary=lambda: f"Household bills: ${household_bill(runstate.state)} a month")
