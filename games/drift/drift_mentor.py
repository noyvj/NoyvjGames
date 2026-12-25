"""GI-28 Mentor guide: before round 1 a new region may follow one of your own finished runs (from the Region Archive, one
that reached Thriving) as a faint round-by-round build order. Reaching Thriving no later than that run did banks a bonus
Legacy Point. It is guidance, so the region is tagged like Planner assist."""

from html import escape

from drift_archive import ARCHIVE_CURVE_MAX_POINTS, archive, entry_title
from drift_assist import tag_legacy_run
from drift_legacy import BONUS_HOOKS, PANEL_HOOKS, ROW_HOOKS
from drift_model_region import region
from drift_rules import CAPACITY_LABEL, CAPACITY_TYPES, MENTOR_BONUS_POINTS, _finite_number, _small_int


def mentor_candidates():
    """(archive index, entry) for every archived run that reached Thriving and has a build order."""
    return [(i, e) for i, e in enumerate(archive) if e.get("build") and e.get("thriving")]


def clean_mentor(raw):
    """A saved mentor guide, or None when anything in it is not well formed."""
    if not isinstance(raw, dict):
        return None
    name, build, curve, thriving = raw.get("name"), raw.get("build"), raw.get("curve"), raw.get("thriving")
    if not (isinstance(name, str) and _small_int(thriving, 1) and isinstance(build, list) and isinstance(curve, list)):
        return None
    if not (0 < len(build) <= ARCHIVE_CURVE_MAX_POINTS and len(curve) <= ARCHIVE_CURVE_MAX_POINTS):
        return None
    if not all(isinstance(row, list) and len(row) == 3 and all(_small_int(n, 0) for n in row) for row in build):
        return None
    points = [_finite_number(v, None) for v in curve]
    if any(v is None for v in points):
        return None
    return {"name": name[:60], "thriving": thriving, "build": [list(row) for row in build], "curve": points}


def follow_mentor(arg):
    """"pick:<archive index>" or "off", before round 1 only. Returns the sentence to announce, or ""."""
    verb, _, index = arg.partition(":")
    if not region.can_set_start():
        return ""
    if verb == "off":
        region.mentor = None
        return "The mentor guide is off."
    if verb != "pick" or not index.isdigit() or int(index) >= len(archive):
        return ""
    entry = archive[int(index)]
    guide = clean_mentor({"name": entry_title(entry), "thriving": entry.get("thriving"), "build": entry.get("build"),
                          "curve": entry.get("curve")})
    if guide is None:
        return ""
    region.mentor = guide
    tag_legacy_run()
    return f"Following {guide['name']} as your mentor guide."


def step_text(row):
    parts = [f"{n} {CAPACITY_LABEL[t]}" for t, n in zip(CAPACITY_TYPES, row) if n]
    return ", ".join(parts) if parts else "nothing (held the funds)"


def mentor_line():
    """This round's step of the guide, with what the mentor run's wellbeing was after it."""
    guide = region.mentor
    if guide is None:
        return ""
    index = region.round_number - 1
    head = f"Mentor guide ({guide['name']}, Thriving at round {guide['thriving']})"
    if index >= len(guide["build"]):
        return f"{head}: its record ends at round {len(guide['build'])}."
    then = f" Its wellbeing after this round was {guide['curve'][index]:.0f}." if index < len(guide["curve"]) else ""
    return f"{head}, round {region.round_number}: {step_text(guide['build'][index])}.{then}"


def row_html():
    line = mentor_line()
    return f'<p class="comparison-message mentor-guide">{escape(line)}</p>' if line else ""


def panel_html():
    """The mentor part of the Legacy panel."""
    candidates = mentor_candidates()
    open_start = region.can_set_start()
    if region.mentor is not None:
        off = ('<button type="button" class="secondary" data-act="mentor:off">Stop following</button>' if open_start else "")
        return f'<p class="comparison-message">Following {escape(region.mentor["name"])} as your mentor guide.</p>{off}'
    if not open_start:
        return ""
    if not candidates:
        return ('<p class="comparison-message">Mentor guide: finish a region (round 50) that reached Thriving and a later '
                "region can follow its build order.</p>")
    buttons = "".join(
        f'<button type="button" class="secondary" data-act="mentor:pick:{i}">{escape(entry_title(e))}: {escape(e["difficulty"])}, '
        f"Thriving at round {e['thriving']}</button>"
        for i, e in candidates[-4:]
    )
    return (
        '<p class="comparison-message">Mentor guide: follow one of your finished regions round by round. Reach Thriving as '
        f"early as it did to bank {MENTOR_BONUS_POINTS} extra Legacy Point. Following tags the run like Planner assist.</p>"
        f'<div class="decision-buttons">{buttons}</div>'
    )


def mentor_bonus(completed_round):
    guide = region.mentor
    if guide is None or region.thriving_round is None or region.thriving_round > guide["thriving"]:
        return 0, ""
    return MENTOR_BONUS_POINTS, f"You matched your mentor run: {MENTOR_BONUS_POINTS} extra."


def mentor_state_fields():
    return {"mentor": {**region.mentor, "build": [list(r) for r in region.mentor["build"]]}} if region.mentor else {}


def load_mentor(data):
    region.mentor = clean_mentor(data.get("mentor"))
    if region.mentor is not None:
        tag_legacy_run()


BONUS_HOOKS.append(mentor_bonus)
PANEL_HOOKS.append(panel_html)
ROW_HOOKS.append(row_html)
