"""GI-7 Grant Applications: the objective card text, the status line and the save fragment for the (opt-in) grants."""

from drift_model_region import RegionState, region
from drift_rules import CAPACITY_LABEL, GRANT_BY_ID, GRANT_FIRST_ROUND, GRANT_ROUNDS, GRANT_TEMPLATES, _small_int


def _need_text(template):
    return " and ".join(f"{amount:.0f} {CAPACITY_LABEL[t]} capacity" for t, amount in template["need"].items())


def grant_card_text():
    """The short-term objective shown above Advance Round, or "" while Grant Applications is off."""
    if not region.grants_enabled:
        return ""
    grants = region.grants
    active = grants["active"]
    if active is None:
        last = grants["last"]
        if last is not None and last["round"] == region.round_number - 1:
            template = GRANT_BY_ID[last["id"]]
            if last["result"] == "paid":
                return f"Grant paid: the {template['name']} added {template['reward']:.0f} funds. The next grant is offered in a few rounds."
            return f"The {template['name']} lapsed unmet. Nothing is lost; the next grant is offered in a few rounds."
        return ""
    template = GRANT_BY_ID[active["id"]]
    left = active["deadline"] - region.round_number + 1
    progress = ", ".join(
        f"{CAPACITY_LABEL[t]} {gained:.0f} of {amount:.0f}" for t, (gained, amount) in region.grant_progress().items()
    )
    unit = "round" if left == 1 else "rounds"
    head = (
        f"Grant open: {template['name']}. Add {_need_text(template)} by the end of round {active['deadline']} "
        f"({left} {unit} left) for +{template['reward']:.0f} funds. Added so far: {progress}."
    )
    if region.grant_met():
        return head + " Goal met: it pays out when this round ends."
    return head + " If it is missed it simply lapses."


def grants_status_text():
    if not region.grants_enabled:
        return (
            f"Off. Switch it on and a funding grant is offered from round {GRANT_FIRST_ROUND}: add a stated amount of capacity "
            f"within {GRANT_ROUNDS} rounds and it pays out; miss it and it lapses with no penalty. The grants come in a fixed "
            f"order ({', '.join(t['name'] for t in GRANT_TEMPLATES)})."
        )
    grants = region.grants
    return f"On. Grants paid: {grants['done']}. Lapsed: {grants['lapsed']}. " + (grant_card_text() or "The next grant is offered soon.")


def grants_state_fields():
    """The save fragment (only while Grant Applications is on)."""
    if not region.grants_enabled:
        return {}
    grants = region.grants
    saved = {k: grants[k] for k in ("offers", "done", "lapsed", "next_round")}
    if grants["active"] is not None:
        saved["active"] = {
            "id": grants["active"]["id"], "start": grants["active"]["start"],
            "deadline": grants["active"]["deadline"], "base": dict(grants["active"]["base"]),
        }
    if grants["last"] is not None:
        saved["last"] = dict(grants["last"])
    return {"grants": saved}


def load_grants(raw):
    """Reads the saved grants back; anything missing or damaged becomes the default (off)."""
    region.grants_enabled = False
    region.grants = RegionState.new_grants()
    if not isinstance(raw, dict):
        return
    grants = RegionState.new_grants()
    for key in ("offers", "done", "lapsed"):
        if _small_int(raw.get(key), 0):
            grants[key] = raw[key]
    if _small_int(raw.get("next_round"), 1):
        grants["next_round"] = raw["next_round"]
    active = raw.get("active")
    if isinstance(active, dict) and isinstance(active.get("id"), str) and active["id"] in GRANT_BY_ID and _small_int(active.get("start"), 1):
        deadline = active.get("deadline")
        base = active.get("base")
        need = GRANT_BY_ID[active["id"]]["need"]
        if (
            _small_int(deadline, active["start"]) and deadline - active["start"] < GRANT_ROUNDS and isinstance(base, dict)
            and all(isinstance(base.get(t), (int, float)) and not isinstance(base.get(t), bool) and base[t] >= 0 for t in need)
        ):
            grants["active"] = {"id": active["id"], "start": active["start"], "deadline": deadline,
                                "base": {t: float(base[t]) for t in need}}
    last = raw.get("last")
    if (
        isinstance(last, dict) and isinstance(last.get("id"), str) and last["id"] in GRANT_BY_ID and last.get("result") in ("paid", "lapsed")
        and _small_int(last.get("round"), 1)
    ):
        grants["last"] = {"id": last["id"], "result": last["result"], "round": last["round"]}
    region.grants = grants
    region.grants_enabled = True
