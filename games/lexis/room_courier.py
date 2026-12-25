"""Lexis side room -- the silent courier (R4-PX-8): a little drone that never speaks and answers only in
signs from worlds you have already contacted. Nothing it says is ever translated; what it means grows as you
learn more, and it shows the rest by how it moves.
"""

from pulse import say_door, say_lamps
from roomkit import clean_done, done_ids, drawn, mark_done, merge_done

ID, TITLE, NEEDS = "courier", "Silent courier", "pulse"
BLURB = "The delivery drone never speaks. It answers in signs you have learned, and it has more to say as you learn."

STAGES = ("pulse", "compound", "bridge")        # the world whose contact unlocks each way of answering
# (id, what you do, ((signs, how it moves) per stage))
VISITS = (
    ("greet", "Say hello", ((say_door("open"), "Its hatch clicks and it rolls a little closer."),
                            ("ku", "It dips its sensor, the way it did not the first time."),
                            ("ku p 0011", "It circles your boots twice and stops facing you."))),
    ("parcel", "Hand it a parcel", ((say_lamps(1), "It takes the parcel in both arms and holds it very level."),
                                    ("mo", "It weighs the parcel, then tucks it in the warm compartment."),
                                    ("mo p 0010", "It opens its tray to show the space left, and waits."))),
    ("charge", "Offer the charging lead", ((say_lamps(7), "It backs onto the lead and goes perfectly still."),
                                           ("tu", "A soft hum. Its casing is warm under your hand."),
                                           ("tu p 0100", "It hums and leans against your leg until it is full."))),
    ("ask", "Ask how the run went", ((say_lamps(2), "It looks back down the corridor for a long moment."),
                                     ("mu", "It shows you a dent, then turns that side away."),
                                     ("mu q", "It taps the dent and tilts its sensor up at you."))),
    ("window", "Lift it up to the window", ((say_door("open"), "Every one of its lenses opens at once."),
                                            ("ko", "It presses a lens to the glass and leaves a smudge."),
                                            ("ko n", "It watches the dark a while, then asks to be put down."))),
    ("night", "Say goodnight", ((say_door("shut"), "It parks under your desk."),
                                ("to", "It leaves one tiny light on, pointing your way."),
                                ("to p 0001", "It dims, then brightens once more, then dims."))),
)
IDS = tuple("%s:%s" % (visit[0], stage) for visit in VISITS for stage in STAGES)


def _words(message):
    if set(message) <= set("01"):
        return [drawn(message[i:i + 4]) for i in range(0, len(message), 4)]
    return [drawn(word) for word in message.split()]


def _stage(ctx):
    """The furthest way of answering the courier has so far (0 to 2)."""
    return max(i for i, planet in enumerate(STAGES) if planet == "pulse" or ctx.state.contact.get(planet))


def clean(raw):
    return clean_done(raw, IDS)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID)), len(IDS)


def view(ctx):
    seen = done_ids(ctx, ID)
    stage = _stage(ctx)
    visits = []
    for key, label, replies in VISITS:
        kept = [{"words": _words(signs), "move": move, "stage": i + 1}
                for i, (signs, move) in enumerate(replies) if "%s:%s" % (key, STAGES[i]) in seen]
        visits.append({"id": key, "label": label, "replies": kept, "new": "%s:%s" % (key, STAGES[stage]) not in seen})
    return {"visits": visits, "stage": stage + 1}


def act(ctx, op, request):
    """op "visit" {visit}: do something with the courier and keep what it answered."""
    key = str(request.get("visit", ""))
    if op != "visit" or key not in {v[0] for v in VISITS}:
        return None
    mark_done(ctx, ID, "%s:%s" % (key, STAGES[_stage(ctx)]))
    return {"visit": key}
