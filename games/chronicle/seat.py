"""Chronicle -- the diplomat's seat: the Treaty of Tordesillas, 1494.

You sit with Castile, then with Portugal, each reading that side's documented starting point, say what you would push
for, and only then see what was signed and who was not in the room. Every statement carries three sources, opened and
read on the date shown. Your own answer is not scored: it is compared with nothing."""

import progress
from actions import _Bad
from core import S

ACTIONS = {}
READERS = {}
_READ = "2026-12-26"


def _source(title, institution, url):
    return {"title": title, "institution": institution, "url": url, "read": _READ}


SOURCES = {
    "avalon": _source("Treaty between Spain and Portugal concluded at Tordesillas", "Avalon Project, Yale Law School",
                      "https://avalon.law.yale.edu/15th_century/mod001.asp"),
    "davenport": _source("European Treaties bearing on the History of the United States, Document 9",
                         "Carnegie Institution of Washington (F. G. Davenport, editor), on Wikisource",
                         "https://en.wikisource.org/wiki/European_Treaties_bearing_on_the_History_of_the_United_States_"
                         "and_its_Dependencies_to_1648/Document_09"),
    "ebsco": _source("Treaty of Tordesillas", "EBSCO Research Starters",
                     "https://www.ebsco.com/research-starters/history/treaty-tordesillas"),
    "gale": _source("Treaty of Tordesillas, Encyclopedia of Western Colonialism since 1450", "Gale, on Encyclopedia.com",
                    "https://www.encyclopedia.com/history/encyclopedias-almanacs-transcripts-and-maps/treaty-tordesillas"),
    "cambridge": _source("Splitting the world in two: the 525th anniversary of the Treaty of Tordesillas",
                         "Cambridge University Library",
                         "https://languagecollections-blog.lib.cam.ac.uk/2019/06/07/13950/"),
    "anu": _source("The Alexandrine Bulls and the Treaty of Tordesillas", "ANU Press",
                   "https://press-files.anu.edu.au/downloads/press/p66561/html/ch02s02.html"),
    "natgeo": _source("Treaty of Tordesillas", "National Geographic Society",
                      "https://education.nationalgeographic.org/resource/treaty-tordesillas"),
}

CLAIMS = {
    "bull": ("In 1493 Pope Alexander VI drew a line from north to south through the Atlantic and gave Spain the lands "
             "to the west of it.", ("ebsco", "cambridge", "gale", "anu")),
    "castile": ("Castile started from that papal grant: what lay west of the line was, as it saw things, already its own.",
                ("ebsco", "cambridge", "gale")),
    "portugal": ("Portugal was not content with the pope's line and pushed for one farther west.",
                 ("davenport", "cambridge", "ebsco", "gale")),
    "signed": ("On 7 June 1494 at Tordesillas the two crowns agreed on a line 370 leagues west of the Cape Verde "
               "Islands.", ("avalon", "davenport", "cambridge")),
    "people": ("The people already living in the lands being divided had no part in the agreement.",
               ("natgeo", "ebsco", "avalon")),
    "others": ("England and France were not parties to it and did not accept that the line bound them.",
               ("cambridge", "gale", "natgeo")),
}

# (heading, the invented framing, claim ids)
STEPS = (
    ("Castile's seat", "You sit beside the envoys of Ferdinand and Isabella.", ("bull", "castile")),
    ("Portugal's seat", "You move across the table to the envoys of King John II.", ("portugal",)),
    ("Your own view", "Before you see what was signed: what would you push for? Nothing here is scored.", ()),
    ("What was signed", "East of the line went to Portugal and west of it to Castile.", ("signed", "people", "others")),
)
CHOICES = ("Keep the line where the pope drew it", "Move the line farther west",
           "Ask who else should be at this table before drawing anything")


def claim(ident):
    text, sources = CLAIMS[ident]
    return {"text": text, "sources": [SOURCES[s] for s in sources]}


def _act_seat_start(_req):
    S["boards"]["seat"] = {"at": 0, "choice": None}
    return True


def _act_seat_next(_req):
    board = S["boards"].get("seat")
    if not board or board["at"] >= len(STEPS) - 1:
        raise _Bad("Take a seat at the table first.")
    if board["at"] == 2 and board["choice"] is None:
        raise _Bad("Say what you would push for, or pick the third answer.")
    board["at"] += 1
    if board["at"] == len(STEPS) - 1:
        progress.record("seat", "tordesillas")
    return True


def _act_seat_choose(req):
    board = S["boards"].get("seat")
    choice = req.get("choice")
    if not board or board["at"] != 2 or type(choice) is not int or not 0 <= choice < len(CHOICES):
        raise _Bad("No such answer just now.")
    board["choice"] = choice
    return True


def view(_cset):
    board = S["boards"].get("seat")
    out = {"done": progress.count("seat") > 0, "step": None}
    if board:
        heading, framing, claims = STEPS[board["at"]]
        out["step"] = {"n": board["at"], "of": len(STEPS), "heading": heading, "framing": framing,
                       "claims": [claim(c) for c in claims], "last": board["at"] == len(STEPS) - 1,
                       "choices": list(CHOICES) if board["at"] == 2 else [],
                       "chosen": board["choice"], "yours": None if board["choice"] is None else CHOICES[board["choice"]]}
    return {"seat": out}


ACTIONS.update({"seat_start": _act_seat_start, "seat_next": _act_seat_next, "seat_choose": _act_seat_choose})


def saved():
    return {}


def merge(_data):
    pass
