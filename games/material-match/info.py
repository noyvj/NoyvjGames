"""Material Match -- the About panel's content: how a pick is judged, every page a figure was read from, what a reader
can check live, and the pledge. The figures and their sources are materials.json."""

from urllib.parse import unquote

import materials

FRAMING = ("Engineers choose materials by comparing measured properties. This is a small, friendly version of that: thirty "
           "materials, forty jobs, and figures that were read from named pages rather than typed from memory.")
HOW = (
    "Each part of a brief sets limits, such as a least density or a greatest thermal conductivity.",
    "A figure given as a range passes only when the whole range does.",
    "A figure the sources do not give is never guessed: that material is not promised for that job.",
    "Some parts ask for the lightest or stiffest that will do, and two-part briefs can tie the parts together.",
    "Every brief is checked by a program before release: something on the shelf does it, and no limit sits within 10% of a figure that could flip the answer.",
)
CAVEATS = (
    materials.TYPICAL_NOTE,
    "Some strength figures are for single fibres (cotton, wool, bamboo), which is not the same as a woven cloth or a plank.",
    materials.PRICE_NOTE,
    "The jobs, the people and the workshop are made up. Please do not build a bicycle from this game.",
)
INSPIRATION = (
    ("Ashby plots", "Engineers' charts that set one material property against another, from the field of material selection."),
    ("Workshop and logic puzzles", "Puzzles where the answer can be reasoned out from the clues, with no timer."),
)
PLEDGE = ("Nothing is timed, and a wrong pick costs nothing.", "No luck: the same pick always gets the same verdict.",
          "Every brief can be solved, and every achievement earned, in any order.", "No adverts inside the puzzle, and nothing to buy.")
SUMMARY = {"title": "Material selection", "publisher": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Material_selection",
           "api": "https://en.wikipedia.org/api/rest_v1/page/summary/Material_selection"}


def _api(url):
    page = unquote(url.rsplit("/wiki/", 1)[1])
    from urllib.parse import quote
    return ("https://en.wikipedia.org/w/api.php?action=parse&prop=text&format=json&formatversion=2&origin=*&page="
            + quote(page, safe=""))


def checks():
    """The Wikipedia figures, grouped by page, so a reader's browser can look for each one in today's article."""
    pages = {}
    for m in materials.ALL:
        for prop in materials.PROP_IDS:
            v = m["values"].get(prop)
            if not v or materials.SOURCES[v["src"]]["publisher"] != "Wikipedia":
                continue
            src = materials.SOURCES[v["src"]]
            page = pages.setdefault(v["src"], {"title": src["title"], "url": src["url"], "api": _api(src["url"]), "values": []})
            page["values"].append({"material": m["name"], "label": materials.PROPS[prop][0],
                                   "shown": materials.shown(m["id"], prop), "row": v["row"], "raw": v["raw"]})
    return sorted(pages.values(), key=lambda p: p["title"])


def publishers():
    out = []
    notes = {"Engineering ToolBox": "This publisher does not allow its pages to be read from another website, so the figures are shown as read on the date given. Follow a link to compare.",
             "Wikipedia": "Text under CC BY-SA. The figures taken from tables and articles here can be looked for again with the button above."}
    for name in ("Engineering ToolBox", "Wikipedia"):
        pages = sorted(({"title": s["title"], "url": s["url"]} for s in materials.SOURCES.values() if s["publisher"] == name),
                       key=lambda p: p["title"])
        out.append({"publisher": name, "note": notes[name], "pages": pages})
    return out


def about():
    return {"framing": FRAMING, "how": list(HOW), "caveats": list(CAVEATS), "pledge": list(PLEDGE), "checks": checks(),
            "publishers": publishers(), "summary": SUMMARY, "date_read": materials.READ_DATE,
            "inspiration": [{"title": t, "note": n} for t, n in INSPIRATION]}
