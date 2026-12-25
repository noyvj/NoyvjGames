"""R4-PG-3 Incident Files: every kind of disruption gets a file the first time you handle it, with its cause and what
stops it, and a completion percent. Files are kept in the record book, so the collection grows across runs."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set, recording
from grid_deck import notice, panel, para
from grid_rules import BOSS_ROUNDS, INCIDENT_FILES

EXTRA_FILES = {
    "storm": {"title": "Named storm", "cause": "A storm season storm crossed the region with plants standing.",
              "stops": "Buy insulation before it lands, or prepare in the storm step."},
}
EXTRA_FILES.update({
    f"boss_{boss['id']}": {
        "title": f"Boss round: {boss['name']}",
        "cause": "One of the named hard rounds that come every eighth round when boss rounds are on.",
        "stops": "Build spare capacity the round before: it is announced one round ahead."}
    for boss in BOSS_ROUNDS
})
ALL_FILES = {**INCIDENT_FILES, **EXTRA_FILES}


def _met(state):
    """The files this grid has earned: disruptions and breakdowns, a storm lived through, boss rounds played."""
    ids = [i for i in state.incident_files_seen if i in INCIDENT_FILES]
    if state.last_storm_message:
        ids.append("storm")
    ids += [f"boss_{boss['id']}" for boss in BOSS_ROUNDS if boss["name"] in state.last_boss_message]
    return ids


@on_after_action
def record_files():
    state = runstate.state
    if recording(state):
        for incident_id in _met(state):
            book_set(f"file:{incident_id}", 1)


def files_found():
    live = set(_met(runstate.state))
    return [i for i in ALL_FILES if i in live or book_get(f"file:{i}")]


def _title():
    found = len(files_found())
    return f"Incident Files ({found} of {len(ALL_FILES)}, {round(100 * found / len(ALL_FILES))}%)"


def files_body():
    found = files_found()
    out = para("Handle a kind of disruption once and its file opens, here and in later runs. Some only happen with "
               "their setting on (storm season, boss rounds).")
    out += f'<progress max="{len(ALL_FILES)}" value="{len(found)}" aria-label="Incident Files found"></progress>'
    for incident_id, data in ALL_FILES.items():
        if incident_id in found:
            out += (f'<div class="deck-row"><strong>{data["title"]}</strong><br>Cause: {data["cause"]}<br>'
                    f'What stops it: {data["stops"]}</div>')
    missing = len(ALL_FILES) - len(found)
    if missing:
        out += para(f"{missing} file(s) still sealed.")
    return out


panel("files-panel", "deck-goals", "Incident Files", files_body, summary=_title)
