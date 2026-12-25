"""City life features (engine only, no page code): city news of big new demand (R4-GR-2).
Saved fields go through the registry in grid_state_features.py, so old saves load unchanged."""

from grid_state_features import clean_int, feature_field, round_end_hook

NEWS_NOTICE_ROUNDS = 3
NEWS_EVERY = 7
NEWS_PROJECTS = (
    "A data centre opens", "A hospital wing opens", "A steel works restarts", "A new suburb moves in",
    "A bus depot switches to electric", "An ice rink and pool complex opens",
)
NEWS_DEMAND = (30, 35, 40)

# The round city news was switched on (0 = off). Only projects announced from then on happen: never a surprise.
feature_field("news_from", lambda: 0, clean_int(0, 10 ** 6))


def news_active(state):
    return state.news_from > 0 and not state.campaign_level and not state.daily_active()


def news_event(state, round_number):
    """(title, extra demand) for the project that opens as this round starts, or None."""
    if not news_active(state) or round_number % NEWS_EVERY or round_number - NEWS_NOTICE_ROUNDS < state.news_from:
        return None
    rng = state.stream("news", round_number)
    return rng.choice(NEWS_PROJECTS), rng.choice(NEWS_DEMAND)


def news_upcoming(state):
    """[(rounds away, title, demand)] for projects already announced."""
    out = []
    for away in range(1, NEWS_NOTICE_ROUNDS + 1):
        event = news_event(state, state.round_number + away)
        if event:
            out.append((away, event[0], event[1]))
    return out


def toggle_news(state):
    state.news_from = 0 if state.news_from else state.round_number


@round_end_hook
def news_arrives(state, info):
    event = news_event(state, state.round_number)
    if event:
        state.demand += event[1]
        if state.demand_history:
            state.demand_history[-1] = state.demand
