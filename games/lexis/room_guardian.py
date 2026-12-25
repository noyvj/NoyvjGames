"""Lexis side room -- the broken guardian (R4-PX-2): a damaged robot still keeping watch over the beacon on an
abandoned station. Its log is in pieces around the room; find them in any order and they settle into the order
they were written. Optional reading: it barely speaks, shows what it feels, and never explains a sign.
"""

from roomkit import clean_done, done_ids, mark_done, merge_done

ID, TITLE, NEEDS = "guardian", "The broken guardian", "pulse"
STORY = True
BLURB = "A damaged robot still watches over the beacon. Its log is scattered about the station."

# (id, where you look, day written, what you find, the log entry)
FRAGMENTS = (
    ("mast", "The beacon mast", 1, "The metal is polished to a shine as high as two arms can reach.",
     "Crew leave. One season, they say. Keep the beacon speaking. I will keep."),
    ("cradle", "The charging cradle", 94, "The cradle is worn pale in exactly the shape of one back.",
     "Season over. No ship. Ships can be late. Polished the mast so they see it."),
    ("hatch", "The entry hatch", 410, "A row of scratches, neat at first. They stop halfway along.",
     "Left arm stiff. Right arm does both. Stopped marking days on the hatch. I hold them inside."),
    ("drawer", "A drawer under the bench", 960, "A single work glove, folded with great care.",
     "Found Ferran's glove behind the stores. Put it here. Not lost now. Kept."),
    ("floor", "Marks on the floor", 2230, "Two drag marks from the cradle to the console, then stillness.",
     "Power low. Me or the voice. Turned off my legs. The voice stays."),
    ("speaker", "The little speaker", 5150, "It gives one dry click when you touch it.",
     "Played Ferran saying goodnight. The recording is wearing thin. Will not play it again. Save the rest of it."),
    ("window", "The window", 9100, "A clear oval in the frost, level with a seated robot.",
     "One eye now. Sky the same. Beacon speaks. I do not need to. Saving."),
    ("console", "The console by the guardian", 14612, "Its one good sensor turns to you, and stays.",
     "Something answers the beacon. It answers correctly. I waited to hear that. Watch is over. I can rest."),
)
IDS = tuple(f[0] for f in FRAGMENTS)
ENDING = "The guardian's sensor light holds steady, then lowers, slowly, the way a shoulder does."


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(FRAGMENTS)


def view(ctx):
    found = done_ids(ctx, ID)
    out = {"places": [{"id": key, "place": place, "found": key in found} for key, place, *_rest in FRAGMENTS],
           "log": [{"day": day, "place": place, "seen": seen, "entry": entry}
                   for key, place, day, seen, entry in sorted(FRAGMENTS, key=lambda f: f[2]) if key in found]}
    if len(found) == len(FRAGMENTS):
        out["ending"] = ENDING
    return out


def act(ctx, op, request):
    """op "look" {place}."""
    key = str(request.get("place", ""))
    if op != "look" or key not in IDS:
        return None
    mark_done(ctx, ID, key)
    return {"found": key}


def all_text():
    return [TITLE, BLURB, ENDING] + [text for f in FRAGMENTS for text in (f[1], f[3], f[4])]
