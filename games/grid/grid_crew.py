"""R4-PG-10 line-crew robots: hire up to three, name them, upgrade them; at the end of each round each one maintains the
oldest plant type that needs it, paying for the parts. Optional: with no robots nothing changes."""

import grid_runstate as runstate
from grid_deck import btn, esc, panel, para
from grid_rules import MAINTENANCE_AGE_REDUCTION, PLANT_LABEL, PLANT_TYPES
from grid_state_features import clean_int, feature_field, note_money, round_end_hook

MAX_ROBOTS = 3
HIRE_COST = 120
UPGRADE_COST = {1: 90, 2: 150}
NAME_MAX = 20
WORK_FROM_AGE = 4
DEFAULT_NAMES = ("Spark", "Pliers", "Ohm")
# level: (share of the normal maintenance price, rounds taken off the age)
LEVELS = {1: (1.0, MAINTENANCE_AGE_REDUCTION), 2: (0.75, MAINTENANCE_AGE_REDUCTION), 3: (0.6, MAINTENANCE_AGE_REDUCTION + 2)}


def _clean_robots(raw):
    out = []
    for item in raw if isinstance(raw, list) else []:
        if isinstance(item, dict) and isinstance(item.get("name"), str) and len(out) < MAX_ROBOTS:
            out.append({"name": item["name"].strip()[:NAME_MAX] or DEFAULT_NAMES[len(out)],
                        "level": max(1, clean_int(1, 3)(item.get("level")))})
    return out


feature_field("robots", list, _clean_robots)
feature_field("robot_log", lambda: "", lambda raw: raw[:300] if isinstance(raw, str) else "")


def hire_robot(state):
    if len(state.robots) >= MAX_ROBOTS or state.funds < HIRE_COST or state.works_blocker():
        return False
    used = {r["name"] for r in state.robots}
    name = next(n for n in DEFAULT_NAMES if n not in used) if set(DEFAULT_NAMES) - used else "Robot"
    state.funds -= HIRE_COST
    state.lifetime_build_spend += HIRE_COST
    state.robots = state.robots + [{"name": name, "level": 1}]
    return True


def upgrade_robot(state, index):
    if not 0 <= index < len(state.robots) or state.works_blocker():
        return False
    level = state.robots[index]["level"]
    cost = UPGRADE_COST.get(level)
    if cost is None or state.funds < cost:
        return False
    state.funds -= cost
    state.lifetime_build_spend += cost
    state.robots = [dict(r, level=level + 1) if i == index else r for i, r in enumerate(state.robots)]
    return True


def rename_robot(state, index, name):
    name = str(name).strip()[:NAME_MAX]
    if not name or not 0 <= index < len(state.robots):
        return False
    state.robots = [dict(r, name=name) if i == index else r for i, r in enumerate(state.robots)]
    return True


@round_end_hook
def crew_after_round(state, info):
    if not state.robots or state.works_blocker():
        return
    done, serviced = [], set()
    for robot in state.robots:
        share, takes_off = LEVELS[robot["level"]]
        waiting = [t for t in PLANT_TYPES
                   if state.plant_counts[t] > 0 and state.plant_age[t] >= WORK_FROM_AGE and t not in serviced]
        if not waiting:
            break
        plant_type = max(waiting, key=lambda t: state.plant_age[t])
        cost = state.maintenance_cost(plant_type) * share
        if state.funds < cost:
            done.append(f"{robot['name']} could not afford parts for {PLANT_LABEL[plant_type]}.")
            continue
        serviced.add(plant_type)
        state.funds -= cost
        state.lifetime_maintenance_spend += cost
        state.plant_age[plant_type] = max(0.0, state.plant_age[plant_type] - takes_off)
        note_money(state, "upkeep", cost, -1)
        done.append(f"{robot['name']} serviced {PLANT_LABEL[plant_type]} ({cost:.0f}).")
    state.robot_log = " ".join(done)[:300]


def crew_body():
    state = runstate.state
    blocker = state.works_blocker()
    out = para(f"Up to {MAX_ROBOTS} robots. At the end of each round each one maintains the oldest plant type that is at "
               f"least {WORK_FROM_AGE} rounds old, and you pay for the parts.")
    if blocker:
        return out + para(blocker, "status-line")
    if state.robot_log:
        out += para(esc(state.robot_log), "callout")
    for index, robot in enumerate(state.robots):
        share, takes_off = LEVELS[robot["level"]]
        out += (f'<div class="deck-row"><strong>{esc(robot["name"])}</strong>: level {robot["level"]}, parts at '
                f'{share * 100:.0f}% price, takes {takes_off} rounds off. '
                f'<input type="text" data-field="robot-name" data-arg="{index}" maxlength="{NAME_MAX}" '
                f'aria-label="Rename {esc(robot["name"])}" placeholder="New name">')
        cost = UPGRADE_COST.get(robot["level"])
        if cost:
            out += btn("robot-up", f"Upgrade ({cost})", index, disabled=state.funds < cost)
        out += "</div>"
    if len(state.robots) < MAX_ROBOTS:
        out += btn("robot-hire", f"Hire a robot ({HIRE_COST})", disabled=state.funds < HIRE_COST)
    return out


panel("crew-panel", "deck-plants", "Line-crew robots", crew_body,
      actions={"robot-hire": lambda arg, value: hire_robot(runstate.state),
               "robot-up": lambda arg, value: upgrade_robot(runstate.state, int(arg)),
               "field:robot-name": lambda arg, value: rename_robot(runstate.state, int(arg), value)})
