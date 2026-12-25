"""The "City and people" panels (the deck-city mount) and their notices."""

import grid_runstate as runstate
from grid_city import NEWS_DEMAND, NEWS_EVERY, NEWS_NOTICE_ROUNDS, news_active, news_upcoming, toggle_news
from grid_deck import btn, notice, panel, para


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
