"""Station Medic -- progress: what is done and which shift comes next. Every chapter is open from the start (AN-6), so the
player can take any shift in any order. A shift is done at any grade, a Rough seal included, and counts toward every total;
the best grade is kept and only rises (3 clean, 2 steady, 1 rough)."""

from collections.abc import Mapping

import cases
import cases_index

OPEN_AT = 0      # shifts of the previous chapter that must be done to open a chapter: none (every chapter is open from the start)

CHAPTERS = [{"index": i, "id": cid, "name": name, "blurb": blurb, "shifts": [row[0] for row in cases_index.CHAPTERS[i]]}
            for i, (cid, name, blurb) in enumerate(cases.CHAPTER_META)]
ORDER = [sid for c in CHAPTERS for sid in c["shifts"]]
CHAPTER_OF = {sid: c["index"] for c in CHAPTERS for sid in c["shifts"]}
# what is known about every shift whether or not its chapter has loaded
META = {sid: {"title": title, "crew": crew, "beds": beds, "robots": robots}
        for rows in cases_index.CHAPTERS for sid, title, crew, beds, robots in rows}


def loaded(sid):
    """True when the file holding shift `sid` is on the page."""
    return sid in CHAPTER_OF and cases.shifts_of(CHAPTER_OF[sid]) is not None


def pack_of(sid):
    """The lazy pack that holds shift `sid` (modules.json), or "" for chapter 1, which loads with the page."""
    index = CHAPTER_OF.get(sid, 0)
    return "chapter-%d" % (index + 1) if index else ""


class _Shifts(Mapping):
    """The authored shifts by id. Reading one needs its chapter loaded; `in`, len and iteration do not."""

    def __getitem__(self, sid):
        for d in cases.shifts_of(CHAPTER_OF[sid]) or ():
            if d["id"] == sid:
                return d
        raise KeyError(sid)

    def __contains__(self, sid):
        return sid in CHAPTER_OF

    def __iter__(self):
        return iter(ORDER)

    def __len__(self):
        return len(ORDER)


DATA = _Shifts()


def done_in(best, chapter):
    return sum(1 for sid in chapter["shifts"] if best.get(sid, 0) > 0)


def chapter_open(best, index):
    """Every chapter is open from the start. Old saves with chapters that used to be locked simply load open."""
    if index == 0 or OPEN_AT <= 0:
        return 0 <= index < len(CHAPTERS)
    prev = CHAPTERS[index - 1]
    return done_in(best, prev) >= min(OPEN_AT, len(prev["shifts"]))


def shift_open(best, sid):
    return sid in CHAPTER_OF and chapter_open(best, CHAPTER_OF[sid])


def grade_of(best, sid):
    return best.get(sid, 0)


def effective(best, tiers, sid, difficulty):
    """The seal a shift shows on a difficulty. Normal reads `best`. Easy reads the better of the Easy record and the Normal seal (a
    looser bar can only be at least as good). Hard reads only what was earned on Hard, which a Normal seal never grants."""
    if difficulty == "normal":
        return best.get(sid, 0)
    if difficulty == "easy":
        return max(best.get(sid, 0), tiers["easy"].get(sid, 0))
    return tiers["hard"].get(sid, 0)


def effective_map(best, tiers, difficulty):
    return {sid: g for sid in ORDER for g in [effective(best, tiers, sid, difficulty)] if g}


def tier_totals(best, tiers, difficulty):
    """`totals` for the difficulty in use; Normal is exactly `totals(best)`."""
    return totals(best) if difficulty == "normal" else totals(effective_map(best, tiers, difficulty))


def totals(best):
    grades = [best.get(sid, 0) for sid in ORDER]
    chapters_done = sum(1 for c in CHAPTERS if done_in(best, c) == len(c["shifts"]))
    patients = sum(len(META[sid]["crew"]) for sid in ORDER if best.get(sid, 0) > 0)
    return {"shifts": len(ORDER), "done": sum(1 for g in grades if g), "clean": sum(1 for g in grades if g == 3),
            "steady": sum(1 for g in grades if g == 2), "rough": sum(1 for g in grades if g == 1),
            "chapters": len(CHAPTERS), "chapters_done": chapters_done, "patients": patients}


def next_shift(best, cur):
    """The next open shift after `cur` that is not done yet (wrapping round), or the next open one at all, or None."""
    start = ORDER.index(cur) if cur in ORDER else -1
    rotated = ORDER[start + 1:] + ORDER[:start + 1]
    for want_undone in (True, False):
        for sid in rotated:
            if sid != cur and shift_open(best, sid) and (not want_undone or not best.get(sid)):
                return sid
    return None
