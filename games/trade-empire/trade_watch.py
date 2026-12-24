"""QI-56: watch mode. shared/watch-mode.js calls watch_start(), watch_step() every few seconds and watch_stop().

What is watched is a COPY of the real corporation, set aside exactly the way the practice sandbox sets it aside
(runstate.sandbox_active stays True), so every guard the sandbox already has applies: a save, an autosave or a
leaderboard read gets the real corporation and nothing earns an achievement. It is not the sandbox, though: no
endless credits (runstate.watch_active switches the top-up off). The game's own tick keeps running; the plain
caretaker below only does what a player could do, through the same functions the buttons call.
"""

import copy

import trade_runstate as runstate
from trade_charter import automation_cost
from trade_colony import active_colony_ids, colony_needing, colony_states, galaxy_expansion_unlocked
from trade_loading import _sandbox_restore_real, _apply_state, sandbox_leave
from trade_renderer import render
from trade_research import RESEARCH_NODES, can_unlock_research, set_fleet_priority, unlock_research
from trade_rules import ALL_COLONIES, GOOD_LABEL, PURCHASABLE_SHIP_IDS
from trade_sandbox import _reset_running_tables, _sandbox_notify_page, _sandbox_set_real_aside
from trade_ships import (
    SHIP_PURCHASE_COST, automate_ship, automation_slots_available, build_trade_post, can_build_trade_post,
    can_grant_concession, can_purchase_ship, grant_concession, purchase_ship, ships,
)

# The order the caretaker saves research points for (the automation path of the fork).
WATCH_RESEARCH_ORDER = (
    "automation_slot", "fast_ships", "hauler", "galaxy_expansion", "automation_slot_2", "auto_efficiency",
    "outer_reaches", "auto_efficiency_2", "deep_survey", "umbral_reach",
)
SPARE_CREDITS = 100  # left over after a purchase, so a concession can still be answered


def watch_is_active():
    return runstate.watch_active


def _send(ship):
    """A manual, docked ship: load, or carry the load to the colony that needs it."""
    if not ship.loaded:
        return f"{ship.name} loaded" if ship.load() else ""
    destination = colony_needing(ship.cargo_good)
    if destination not in active_colony_ids() or destination == ship.location:
        return ""
    good = GOOD_LABEL[ship.cargo_good]
    return f"{ship.name} took {good} to {ALL_COLONIES[destination]['name']}" if ship.depart(destination) else ""


def watch_caretaker():
    """One round of decisions. Returns the list of things done, in words."""
    done = []
    for colony_id in list(colony_states):
        if can_grant_concession(colony_id):
            grant_concession(colony_id)
            done.append(f"answered {ALL_COLONIES[colony_id]['name']}'s demand")
    for node_id in WATCH_RESEARCH_ORDER:
        if node_id in runstate.unlocked_research:
            continue
        if can_unlock_research(node_id):
            unlock_research(node_id)
            done.append(f"researched {RESEARCH_NODES[node_id]['label']}")
        break  # otherwise keep saving for this one
    for ship_id, ship in ships.items():
        if ship.purchased and not ship.automated and automation_slots_available():
            if runstate.total_profit >= automation_cost() and automate_ship(ship_id):
                done.append(f"automated {ship.name}")
    for ship_id in PURCHASABLE_SHIP_IDS:
        if can_purchase_ship(ship_id) and runstate.total_profit >= SHIP_PURCHASE_COST[ship_id] + SPARE_CREDITS:
            purchase_ship(ship_id)
            done.append(f"bought {ships[ship_id].name}")
    if can_build_trade_post():
        build_trade_post()
        done.append("opened a trade post")
    if galaxy_expansion_unlocked() and not automation_slots_available() and not runstate.fleet_priority_enabled:
        set_fleet_priority(True)
        done.append("switched Fleet Priority on")
    for ship in ships.values():
        if ship.purchased and not ship.automated and ship.docked:
            done.append(_send(ship))
    return [text for text in done if text]


def watch_start():
    """Sets the real corporation aside and starts watching a copy of it. True when watching."""
    if runstate.watch_active:
        return True
    if runstate.sandbox_active:  # leave the sandbox, a crisis or a puzzle first: the copy is of the real game
        sandbox_leave()
    _sandbox_set_real_aside()
    real = runstate._sandbox_real
    runstate.watch_active = True
    _reset_running_tables()
    _apply_state(copy.deepcopy(real["snapshot"]))
    runstate.guild_cooldown = real["guild_cooldown"]
    runstate.run_seed, runstate.run_seed_pinned = real["seed"]
    render()
    _sandbox_notify_page()
    return True


def watch_step():
    """One round of the watched copy. Returns a short line saying what happened ("" when not watching)."""
    if not runstate.watch_active:
        return ""
    done = watch_caretaker()
    render()
    if not done:
        return f"Credits {runstate.total_profit:,}. The routes are running."
    return f"Credits {runstate.total_profit:,}. The caretaker " + ", ".join(done[:2]) + "."


def watch_stop():
    """Throws the watched copy away: the real corporation is back, exactly as it was."""
    if not runstate.watch_active:
        return True
    _sandbox_restore_real()
    render()
    _sandbox_notify_page()
    return True
