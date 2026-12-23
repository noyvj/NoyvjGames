"""The campaign panel (GC-12): choose a level before the first build, read its goal and par, see your stars, copy a share line.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document

import grid_runstate as runstate
from grid_campaign import CAMPAIGN_LEVELS, CAMPAIGN_ORDER, goal_text
from grid_career_data import save_career_to_storage
from grid_rules import PLANT_LABEL


def campaign_stars():
    return runstate.career.get("campaign", {})


def stars_text(count):
    return "★" * count + "☆" * (3 - count)


def bank_campaign():
    """A won level keeps its best stars in the career, once per run. Returns True when it wrote anything."""
    state = runstate.state
    if runstate.sandbox_active or state.campaign_result != "won" or state.campaign_banked:
        return False
    state.campaign_banked = True
    best = campaign_stars().get(state.campaign_level, 0)
    if state.campaign_stars > best:
        runstate.career.setdefault("campaign", {})[state.campaign_level] = state.campaign_stars
    save_career_to_storage()
    return True


def share_text(state=None):
    """One line to paste anywhere: the level, the stars and the numbers (empty until a level is won)."""
    state = state or runstate.state
    if state.campaign_result != "won":
        return ""
    level = CAMPAIGN_LEVELS[state.campaign_level]
    number = CAMPAIGN_ORDER.index(state.campaign_level) + 1
    return (
        f"Grid campaign, level {number} {level['name']}: {stars_text(state.campaign_stars)} in {state.campaign_won_round} "
        f"round(s) (par {level['par_rounds']}), spent {state.campaign_spend} (par {level['par_spend']})."
    )


def campaign_text(state):
    if not state.campaign_level:
        total = sum(campaign_stars().values())
        return (
            f"Twelve short levels with a fixed start and a goal. Pick one before your first build. Stars so far: {total} of "
            f"{3 * len(CAMPAIGN_ORDER)}. A level is a calm puzzle: no random disruptions, and missing the goal costs nothing."
        )
    level = CAMPAIGN_LEVELS[state.campaign_level]
    number = CAMPAIGN_ORDER.index(state.campaign_level) + 1
    banned = ", ".join(PLANT_LABEL[t] for t in level["banned"])
    text = (
        f"Level {number}: {level['name']}. {level['blurb']} {goal_text(level)} You have {level['rounds']} rounds. "
        f"Two stars by round {level['par_rounds']}; three stars if you also spend at most {level['par_spend']} on building and maintenance."
    )
    if banned:
        text += f" Not allowed here: {banned}."
    if state.campaign_result:
        text += " " + state.campaign_message
    else:
        text += f" Round {state.round_number - 1} of {level['rounds']} played, spent {state.campaign_spent()}."
    return text


def render_campaign():
    state = runstate.state
    button = document.getElementById("campaign-level-button")
    if state.campaign_level:
        level = CAMPAIGN_LEVELS[state.campaign_level]
        number = CAMPAIGN_ORDER.index(state.campaign_level) + 1
        button.innerText = f"Level {number}: {level['name']} {stars_text(campaign_stars().get(state.campaign_level, 0))}"
    else:
        button.innerText = "Campaign level: none (click to choose)"
    locked = not state.unstarted() and not runstate.sandbox_active
    button.disabled = locked
    button.title = "Locked once you build anything or advance a round: leave the level to choose another." if locked else "Click to step through the twelve levels (only before your first build)."
    document.getElementById("campaign-text").innerText = campaign_text(state)
    document.getElementById("campaign-summary").innerText = (
        f"Campaign: level {CAMPAIGN_ORDER.index(state.campaign_level) + 1}" if state.campaign_level else "Campaign"
    )
    leave = document.getElementById("campaign-leave-button")
    leave.hidden = not state.campaign_level
    share = share_text(state)
    share_el = document.getElementById("campaign-share-text")
    share_el.innerText = share
    share_el.hidden = not share
    document.getElementById("campaign-copy-button").hidden = not share
