"""Data for the Desktop and phone view helpers (view-common.js, view-desktop.js, view-phone.js): a read-only snapshot
of the run, the skills, the codex and past runs, the lessons of one past run and the bed-time mode's one suggested buy.
Nothing here changes a rule. The only action is bedtime_invest(), which is the ordinary invest button pressed for one unit."""

import json

import aftermath_runstate as runstate
from aftermath_codex import codex_entries, codex_stats_text, codex_summary_text
from aftermath_handlers import on_invest_growth, on_invest_resilience
from aftermath_pastruns import run_mode_label
from aftermath_persist import run_log_history
from aftermath_renderer import render
from aftermath_rules import (
    EVENT_BASE_DAMAGE, EVENT_CATEGORY, EVENT_ICON, EVENT_LABEL, GROWTH_INCOME_PER_UNIT, MAX_MITIGATION,
    RESILIENCE_COST, RESILIENCE_MITIGATION_PER_UNIT, SKILLS, entry_mitigation, entry_prevented, severity_label,
)
from aftermath_runview import SKILL_MITIGATION_EXTRA, schedule_entry_text, schedule_strip_entries, skill_helps_text
from aftermath_skillmap import route_to, skill_leads_to
from aftermath_tools import SKILL_GROUP, SKILL_GROUP_LABEL

# What each shock is known to bring, in plain words (shown on the upcoming event slots; no numbers).
DAMAGE_BRINGS = {
    "flood": "Water damage to homes, roads and crops",
    "heatwave": "Strain on health, power and water",
    "storm": "Wind damage to roofs, power lines and trees",
    "supply_chain": "Late food, fuel and spare parts",
    "infrastructure_failure": "Power, water or transport outages",
    "civil_unrest": "Closed services and broken cooperation",
    "heat_mortality": "Serious heat illness, hardest on older and unwell people",
}


def reducers(event_type):
    """The things that cut this event's damage, each with whether it is owned."""
    rows = [{"label": "Resilience investment (+5% each)", "owned": runstate.run.resilience_capacity > 0}]
    for skill_id, (category, amount) in SKILL_MITIGATION_EXTRA.items():
        if category is None or category == EVENT_CATEGORY[event_type]:
            rows.append({
                "label": f"{SKILLS[skill_id]['label']} (+{amount * 100:.0f}%)",
                "owned": skill_id in runstate.skill_tree.unlocked,
            })
    return rows


def _cards():
    cards = []
    for entry in schedule_strip_entries(runstate.run):
        card = {
            "n": entry["number"], "state": entry["state"], "label": entry["label"], "icon": entry["icon"],
            "category": entry["category"], "fogged": entry["type"] is None, "text": schedule_entry_text(entry),
        }
        if entry["type"]:
            card.update(
                type=entry["type"], severity=severity_label(entry["severity"]), damage=round(entry["damage"]),
                brings=DAMAGE_BRINGS.get(entry["type"], ""), reducers=reducers(entry["type"]),
            )
        cards.append(card)
    return cards


def _skill_rows():
    tree = runstate.skill_tree
    rows = []
    for skill_id, skill in SKILLS.items():
        owned = skill_id in tree.unlocked
        route = route_to(skill_id)
        cost = sum(SKILLS[s]["cost"] for s in route)
        group = SKILL_GROUP.get(skill_id, "")
        helps = skill_helps_text(skill_id)
        search = [skill["label"], skill["description"], skill["real_practice"], SKILL_GROUP_LABEL.get(group, ""), helps]
        rows.append({
            "id": skill_id, "label": skill["label"], "cost": skill["cost"], "effect": skill["description"],
            "owned": owned, "available": tree.can_unlock(skill_id),
            "missing": [SKILLS[p]["label"] for p in tree.missing_prereqs(skill_id)],
            "prereqs": list(skill.get("prereqs", [])), "leads": skill_leads_to(skill_id),
            "group": group, "group_label": SKILL_GROUP_LABEL.get(group, ""), "search": " ".join(search),
            "pinned": skill_id in runstate.meta["pinned_skills"],
            "route_cost": cost, "progress": 1.0 if owned else min(1.0, tree.knowledge_points / cost) if cost else 0.0,
            "used_runs": [
                e["run_number"] for e in run_log_history
                if isinstance(e, dict) and "run_number" in e and skill_id in (e.get("skills") or [])
            ],
        })
    return rows


def next_skill():
    """The cheapest skill that can be bought now, else the cheapest one with its requirements met; None when all owned."""
    tree = runstate.skill_tree
    open_ids = [s for s in SKILLS if s not in tree.unlocked and not tree.missing_prereqs(s)]
    if not open_ids:
        return None
    skill_id = min(open_ids, key=lambda s: SKILLS[s]["cost"])
    return {
        "id": skill_id, "label": SKILLS[skill_id]["label"], "cost": SKILLS[skill_id]["cost"],
        "available": tree.can_unlock(skill_id), "short": max(0, SKILLS[skill_id]["cost"] - tree.knowledge_points),
    }


def _codex():
    rows = []
    for row in codex_entries():
        example = row["example"] or {}
        rows.append({
            "type": row["type"], "label": row["label"], "icon": row["icon"], "faced": row["faced"],
            "stats": codex_stats_text(row), "title": example.get("title", ""), "text": example.get("text", ""),
            "source": example.get("source", ""), "url": example.get("url", ""),
        })
    return rows


def _past_runs():
    rows = []
    for entry in run_log_history:
        if not isinstance(entry, dict) or "run_number" not in entry:
            continue
        log = [e for e in (entry.get("event_log") or []) if isinstance(e, dict) and e.get("type") in EVENT_LABEL]
        severity = sum(e.get("severity", 1.0) for e in log) / len(log) if log else 0.0
        rows.append({
            "run": entry["run_number"], "date": entry.get("date", ""), "severity": round(severity, 2),
            "prevented": round(sum(entry_prevented(e) for e in log)), "resilience": entry.get("resilience_capacity", 0),
            "growth": entry.get("growth_capacity", 0), "score": round(entry.get("score", 0)),
            "knowledge": entry.get("knowledge_earned", 0), "mode": run_mode_label(entry),
            "archived": entry["run_number"] in runstate.meta["archived_runs"],
            "events": [
                {
                    "icon": EVENT_ICON[e["type"]], "label": EVENT_LABEL[e["type"]], "damage": round(e.get("damage", 0)),
                    "severity": severity_label(e.get("severity", 1.0)), "prevented": round(entry_prevented(e)),
                }
                for e in log
            ],
        })
    return rows


def recommendation():
    """The bed-time mode's one suggested buy: whichever of the two units is worth more per resource over the events
    still to come. A fogged event is counted as an average one, so nothing hidden is used."""
    run = runstate.run
    if run.is_complete():
        return None
    average = sum(EVENT_BASE_DAMAGE.values()) / len(EVENT_BASE_DAMAGE)
    saved, left = 0.0, len(run.schedule) - run.event_index
    for index in range(run.event_index, len(run.schedule)):
        if run.fogged(index):
            base, mitigation = average, run.mitigation_fraction()
        else:
            event_type = run.schedule[index]
            base = EVENT_BASE_DAMAGE[event_type] * run.severity_at(index)
            mitigation = run.mitigation_for(event_type)
        saved += base * (min(MAX_MITIGATION, mitigation + RESILIENCE_MITIGATION_PER_UNIT) - mitigation)
    earned = 0.0
    if run.growth_capacity >= run.growth_lost():
        earned = GROWTH_INCOME_PER_UNIT * run.growth_scale() * left
    choices = []
    if run.step_units("resilience", 1) >= 1 and saved > 0:
        choices.append((saved / RESILIENCE_COST, "resilience", RESILIENCE_COST,
                        f"One Resilience ({RESILIENCE_COST}). It should save about {saved:.0f} damage over the events left."))
    if run.step_units("growth", 1) >= 1 and earned > 0:
        cost = run.growth_cost()
        choices.append((earned / cost, "growth", cost,
                        f"One Growth ({cost}). It should earn about {earned:.0f} over the events left."))
    if not choices:
        return {"kind": None, "text": "Nothing to buy tonight. Face the next event when you like.", "cost": 0}
    _value, kind, cost, text = max(choices, key=lambda c: c[0])
    return {"kind": kind, "text": text, "cost": cost}


def views_state():
    """Everything the view helpers show, as one JSON string."""
    run = runstate.run
    return json.dumps({
        "run": {
            "number": run.run_number, "event_index": run.event_index, "events": len(run.schedule),
            "complete": run.is_complete(), "resources": round(run.resources), "resilience": run.resilience_capacity,
            "growth": run.growth_capacity, "mitigation": round(run.mitigation_fraction() * 100),
        },
        "cards": _cards(),
        "skills": _skill_rows(),
        "knowledge": runstate.skill_tree.knowledge_points,
        "lifetime_knowledge": runstate.skill_tree.lifetime_knowledge,
        "next_skill": next_skill(),
        "pinned": [s for s in runstate.meta["pinned_skills"] if s in SKILLS],
        "codex": _codex(),
        "codex_summary": codex_summary_text(),
        "past": _past_runs(),
        "recommend": recommendation(),
    })


def run_lessons(run_number):
    """The three biggest lessons of one logged run, as JSON [{title, text}] (empty for an unknown run)."""
    entry = next((e for e in run_log_history if isinstance(e, dict) and e.get("run_number") == run_number), None)
    log = [e for e in ((entry or {}).get("event_log") or []) if isinstance(e, dict) and e.get("type") in EVENT_LABEL]
    if not log:
        return "[]"
    worst = max(log, key=lambda e: e.get("damage", 0))
    helper = next(
        (SKILLS[s]["label"] for s, (category, _a) in SKILL_MITIGATION_EXTRA.items() if category == EVENT_CATEGORY[worst["type"]]),
        "Resilience investment",
    )
    lessons = [{
        "title": "Your worst hit",
        "text": f"{EVENT_ICON[worst['type']]} {EVENT_LABEL[worst['type']]} did {worst.get('damage', 0):.0f} damage. "
                f"{helper} is what softens this kind most.",
    }]
    best = max(log, key=lambda e: entry_mitigation(e) or 0.0)
    share = entry_mitigation(best) or 0.0
    lessons.append({
        "title": "Your best defence",
        "text": f"{EVENT_ICON[best['type']]} {EVENT_LABEL[best['type']]}: {share * 100:.0f}% of the damage was prevented."
                if share > 0 else "Nothing was prevented this run: every shock landed at full strength.",
    })
    damage, score = entry.get("damage_taken", 0), entry.get("score", 0)
    if not entry.get("resilience_capacity"):
        text = "You bought no resilience. Each unit would have cut every later hit by 5%."
    elif damage > score:
        text = f"Damage ({damage:.0f}) was more than you had left ({score:.0f}). Early resilience pays on every later event."
    elif not entry.get("growth_capacity"):
        text = f"You bought no growth. Each unit pays {GROWTH_INCOME_PER_UNIT} resources at every event."
    else:
        text = f"You ended with {score:.0f} resources, which became {entry.get('knowledge_earned', 0)} knowledge."
    lessons.append({"title": "Your build", "text": text})
    return json.dumps(lessons)


def bedtime_invest(kind):
    """Buy exactly one unit of the suggested kind, whatever the step setting is (Undo still takes it back)."""
    if kind not in ("resilience", "growth"):
        return
    previous = runstate.invest_step
    runstate.invest_step = 1
    try:
        (on_invest_resilience if kind == "resilience" else on_invest_growth)()
    finally:
        runstate.invest_step = previous
        render()
