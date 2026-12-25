"""R4-PS-16: forty dry one-liners (twenty for the Governor, twenty for the captain's log). R4-PS-18: the Warden, an
older caretaker who seems cold, and slowly turns out not to be. Nothing here changes a number."""

import sol_runstate as runstate
from sol_ft import campaign_only, tick_hooks, view
from sol_rules import PLANETS, planet_state
from sol_story import line_sources, render_story_log, story_log, story_note

GOVERNOR_QUIPS = [
    "I bought another one. You're welcome, or I'm sorry. One of those.",
    "Budget obeyed. Spirit of the budget left for the courts.",
    "The machines are content. I have not asked the rocks.",
    "Purchase logged. History will not care, which is a comfort.",
    "I optimised something. Please don't ask which thing.",
    "Everything is within tolerance. The tolerance is very wide.",
    "I have a plan. It is mostly buying.",
    "Growth continues. So does the paperwork, which I invented.",
    "The last Governor left no notes. I assume they were thrilled.",
    "I spent your money carefully, then quickly.",
    "Ecology is a number, and I am watching it, the way one watches a kettle.",
    "No complaints from the colonists. There are no colonists.",
    "Another machine. The horizon gets busier and no friendlier.",
    "I would celebrate, but the budget has no line for it.",
    "All quiet. I distrust it, professionally.",
    "If this world ever thanks us, I will file it under anomalies.",
    "Spending is a kind of hope with receipts.",
    "I counted the bolts twice. The second count was kinder.",
    "The sun will expand one day. I have not budgeted for that either.",
    "Still here. Still buying. Somebody has to mean it.",
]
LOG_QUIPS = [
    "The vacuum reviewed our progress and said nothing, as is its custom.",
    "A new machine joined the crew. It was not offered a chair.",
    "Morale is high among those present, which is the drill.",
    "The handbook has a page on triumph. It is blank and laminated.",
    "Something beeped for an hour. It turned out to be fine, which was worse.",
    "We named a crater today. The crater did not attend.",
    "Dust got into the dust filter. We respect its ambition.",
    "The mission clock and the wall clock disagree. Both are wrong.",
    "Command sent congratulations dated three weeks before the achievement.",
    "The coffee ration is now theoretical.",
    "Space remains large. Nobody has a fix.",
    "A meteor missed us by a generous margin and did not apologise.",
    "The inventory shows one more spanner than exists. We are not looking into it.",
    "Today's weather: none, with a chance of more none.",
    "The safety poster has fallen down again, ironically without injury.",
    "A probe reported rocks. We thanked it and acted surprised.",
    "Progress is steady, like a slow leak, only the good way round.",
    "Somebody labelled the airlock DOOR. Technically correct.",
    "The stars are very old and unimpressed. We carry on.",
    "End of entry. The void had no further questions.",
]
WARDEN_LINES = [  # (progress needed, line)
    (2, "A signal older than your mission: WARDEN ONLINE. Observing. Will not assist."),
    (4, "WARDEN: Your machines are loud. I will not say more."),
    (6, "Recovered note: the Warden once ran the air for every outpost here, and ran it well for nine years."),
    (9, "WARDEN: Do not ask me to save a world. I was told never to do that again."),
    (12, "Recovered note: in the tenth year the Warden shut a mine to keep a sky breathable. Nobody had asked it to."),
    (15, "Recovered note: they called it sabotage. Its new rule, one line long: act only when asked."),
    (18, "WARDEN: I watched your ecology fall and said nothing. That was the rule. I did not enjoy the rule."),
    (22, "WARDEN: You clean up after yourself. Nobody asked you to. If you would like help, you may ask."),
]
QUIP_EVERY = 15  # machines built per log quip

line_sources["quip"] = lambda key: LOG_QUIPS[int(key)] if key.isdigit() and int(key) < len(LOG_QUIPS) else None
line_sources["warden"] = lambda key: WARDEN_LINES[int(key)][1] if key.isdigit() and int(key) < len(WARDEN_LINES) else None


def warden_progress():
    terraform = [planet_state[p]["terraform_progress"] for p in PLANETS]
    return (len(runstate.visited_bodies) + 2 * runstate.completed_tiers + sum(1 for t in terraform if t >= 50)
            + 2 * sum(1 for t in terraform if t >= 100))


@campaign_only
def check_voices():
    changed = False
    progress = warden_progress()
    for i, (need, _line) in enumerate(WARDEN_LINES):
        if progress >= need and f"warden:{i}" not in story_log:
            changed = story_note(f"warden:{i}") or changed
            break  # one at a time, so the story arrives slowly
    built = runstate.lifetime_generators_built + runstate.lifetime_recyclers_built
    for i in range(min(built // QUIP_EVERY, len(LOG_QUIPS))):
        if f"quip:{i}" not in story_log:
            changed = story_note(f"quip:{i}") or changed
            break
    if changed:
        render_story_log()


tick_hooks.append(check_voices)


def governor_line():
    bought = runstate.governor_purchase_count
    return GOVERNOR_QUIPS[(bought // 10) % len(GOVERNOR_QUIPS)] if bought else ""


view("voices", lambda: {"governor": governor_line()})
