"""The relic hunt panel (R4-PO-2) inside Look Back: the glowing objects of the era being looked at, and the museum case.
The case is kept in this browser and in the save (`campaign.ui["relics"]`), so it grows across settlements."""

import json

from js import document

import relics
import sim

import continuum_runstate as runstate

render = None  # placeholder: continuum_renderer fills this in when it is imported (it comes later)
STORAGE_KEY = "continuum-relics-v1"
_session = []  # finds this page load, kept even when storage is refused
_last = {"signature": None, "said": ""}


def _stored():
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only
        return relics.clean(json.loads(window.localStorage.getItem(STORAGE_KEY)))
    except Exception:  # noqa: BLE001 -- storage blocked, empty or unreadable
        return []


def found_relics():
    return relics.merge(runstate.campaign.ui.get("relics"), _stored(), _session)


def open_era():
    """The era whose relics can be tapped now: the one being looked back at, or the Relay Age while the settlement is in
    it (nothing comes after it, so it never gets a Look Back). None in the practice sandbox or watch mode."""
    if runstate.sandbox_active or runstate.watch_active:
        return None
    if runstate.campaign.revisiting is not None:
        return runstate.campaign.revisiting
    return "relay" if runstate.state.era == "relay" else None


def collect(relic_id):
    """Take one glowing object into the museum case; True if it was new."""
    era, _, name = str(relic_id).partition(".")
    found = found_relics()
    if era != open_era() or relic_id in found or name not in [row[0] for row in relics.RELICS.get(era, ())]:
        return False
    _session.append(relic_id)
    merged = relics.merge(found, [relic_id])
    runstate.campaign.ui["relics"] = merged
    try:
        from js import window  # noqa: PLC0415
        window.localStorage.setItem(STORAGE_KEY, json.dumps(merged))
    except Exception:  # noqa: BLE001 -- the save still carries it
        pass
    row = next(row for row in relics.RELICS[era] if row[0] == name)
    _last["said"] = f"Found: {row[2]}. {row[3]}"
    return True


def _finds_html(found, era):
    if era is None:
        eras = [e for e in runstate.campaign.revisitable_eras() if relics.left(found, e)]
        if not eras:
            return ""
        counts = ", ".join(f"{sim.ERA_LABEL[e]} {relics.left(found, e)}" for e in eras)
        return f'<p class="row-blurb">Glowing relics still to find (look back to tap them): {counts}.</p>'
    waiting = relics.unfound(found, era)
    head = f'<p class="status-line" id="relics-left">{sim.ERA_LABEL[era]} relics left: {len(waiting)}</p>'
    if era == "relay" and runstate.campaign.revisiting is None:
        head += '<p class="row-blurb">The Relay Age has no Look Back, so its relics glow here.</p>'
    glows = "".join(
        f'<button type="button" class="relic-glow" id="relic-{era}-{rid}" data-relic="{era}.{rid}" '
        f'aria-label="Glowing object {index} of {len(waiting)}. Pick it up."><span aria-hidden="true">{glyph}</span></button>'
        for index, (rid, glyph, _name, _text) in enumerate(waiting, 1))
    return head + (f'<div class="relic-floor">{glows}</div>' if glows else '<p class="row-blurb">Every relic here is in the case.</p>')


def _case_html(found):
    out = []
    for era, rows in relics.RELICS.items():
        have = [row for row in rows if f"{era}.{row[0]}" in found]
        items = "".join(f'<li><span aria-hidden="true">{glyph}</span> <strong>{name}</strong>: {text}</li>'
                        for _rid, glyph, name, text in have)
        out.append(f'<p class="relic-era">{sim.ERA_LABEL[era]}: {len(have)} of {len(rows)}</p>'
                   + (f'<ul class="relic-list">{items}</ul>' if items else ""))
    return "".join(out)


def update_relics():
    """Called by render(); rewrites the panel only when something in it changed, so focus stays put."""
    finds = document.getElementById("relic-finds")
    found = found_relics()
    era = open_era()
    if runstate.campaign.revisiting is not None and era and relics.left(found, era):
        # render_revisit() has just rewritten the banner; on a phone the objects are under the Look back tab.
        document.getElementById("revisit-active-banner").innerText += f" Glowing relics under Look Back: {relics.left(found, era)}."
    signature = (tuple(found), era, runstate.campaign.revisiting, tuple(runstate.campaign.revisitable_eras()), _last["said"])
    if signature == _last["signature"]:
        return
    _last["signature"] = signature
    said = f'<p class="comparison-message" role="status">{_last["said"]}</p>' if era and _last["said"] else ""
    finds.innerHTML = _finds_html(found, era) + said
    document.getElementById("museum-summary").innerText = f"Museum case: {len(found)} of {len(relics.ALL_IDS)} relics"
    document.getElementById("museum-list").innerHTML = _case_html(found)


def on_relics_click(event=None):
    try:
        node = event.target.closest("[data-relic]")
        relic_id = str(node.getAttribute("data-relic"))
    except Exception:  # noqa: BLE001 -- a click on empty space
        return
    if collect(relic_id):
        render()
        era = open_era()
        waiting = relics.unfound(found_relics(), era) if era else []
        following = f"relic-{era}-{waiting[0][0]}" if waiting else "museum-summary"
        try:
            document.getElementById(following).focus()  # the tapped object is gone: move on to the next one
        except Exception:  # noqa: BLE001 -- focus is a nicety
            pass
