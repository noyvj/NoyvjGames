"""Station Medic -- the 60 authored shifts, grouped into chapters. The chapter files (cases_1.py to cases_8.py) hold the data.
Chapter 1 loads with the page; each later chapter is a lazy pack (modules.json, LZ-5) that loads the first time one of its
shifts is opened, so nothing here imports a chapter until it is asked for. What must be known about every shift before that
(titles, who is in it) is in the generated cases_index.py. Plain CPython (tests, tools) finds every chapter file at once."""

import importlib

CHAPTER_META = (
    ("quiet-hours", "Quiet Hours", "Signs only. Read the sheet, match each patient, and share a thin shelf."),
    ("second-look", "The Second Look", "Look-alike conditions. A scan tells them apart, and every scan costs a supply."),
    ("chart-notes", "Chart Notes", "A chart note forbids a kind of treatment, so the usual cure may not be the right one."),
    ("shared-shelves", "Shared Shelves", "One supply serves two jobs, so every scan you cut is a treatment you cannot give."),
    ("cold-room", "The Cold Room", "Spore flecks might mean a condition that spreads. The cold room has one bed."),
    ("steady-hands", "Steady Hands", "Shaking patients must be steadied first, with a band or with Tally, the second medic robot."),
    ("two-at-once", "Two at Once", "Some patients carry two conditions together. Choose cures that do not clash."),
    ("long-night", "The Long Night", "Everything at once, on the night before the tender docks."),
)
MODULES = tuple("cases_%d" % (i + 1) for i in range(len(CHAPTER_META)))


def shifts_of(index):
    """The authored shifts of chapter `index` (0 based), or None while its file has not loaded."""
    try:
        return importlib.import_module(MODULES[index]).SHIFTS
    except ImportError:
        return None


def __getattr__(name):
    """CHAPTER_DATA and ALL need every chapter, so only tests and tools use them."""
    if name == "CHAPTER_DATA":
        return tuple(meta + (shifts_of(i),) for i, meta in enumerate(CHAPTER_META))
    if name == "ALL":
        return [d for i in range(len(MODULES)) for d in shifts_of(i)]
    raise AttributeError(name)
