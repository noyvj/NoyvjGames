"""Lexis side room -- the listening post (R4-PX-6): messages already decoded, played back as a quiet log.

A world's messages appear only once you have made contact there, so saying what happened gives nothing away.
"""

import far
from bridge import describe_stock
from compound import Tray, describe_tray
from roomkit import clean_done, done_ids, drawn, mark_done, merge_done
from world import describe

ID, TITLE, NEEDS = "listen", "Listening post", "pulse"
BLURB = "The messages you have already read, played back quietly. Good for late at night."

ORDER = ("pulse", "compound", "bridge", "tally", "turning")
NAMES = {"pulse": "Planet 1", "compound": "Planet 2", "bridge": "Planet 3", "tally": "Planet 4", "turning": "Planet 5"}


def _scenes(ctx, planet):
    """(scene, words, what happened) for every transmission of a planet."""
    if planet == "pulse":
        return [(s, [s.marks[i:i + 4] for i in range(0, len(s.marks), 4)], describe(s.after)) for s in ctx.scenes[planet]]
    if planet == "compound":
        return [(s, [s.glyph], describe_tray(Tray(s.after.items))) for s in ctx.scenes[planet]]
    if planet == "bridge":
        return [(s, s.message.split(), s.reply or describe_stock(s.after)) for s in ctx.scenes[planet]]
    if planet == "tally":
        return [(s, s.token.split(), far.tally.describe_wall(s.after)) for s in far.TSCENES]
    return [(s, s.message.split(), far.turning.describe_store(s.after)) for s in far.USCENES]


SEEN = {"pulse": "scenes_seen", "compound": "compound_scenes_seen", "bridge": "bridge_scenes_seen",
        "tally": "tally_scenes_seen", "turning": "turning_scenes_seen"}


def _all_ids(ctx):
    return ["%s:%s" % (p, s.id) for p in ORDER for s, _w, _t in _scenes(ctx, p)]


def _far_words(planet, words):
    """Planet 4 and 5 signs are drawn from their own stroke sets."""
    paths = {**far.TALLY_PATHS, **far.TURNING_PATHS}
    return [{"paths": [paths[c] for c in word if c in paths], "label": "a sign of %d parts" % len(word)} for word in words]


def clean(raw):
    listed = raw.get("done") if isinstance(raw, dict) else None
    allowed = {x for x in listed if isinstance(x, str) and x.split(":")[0] in ORDER and len(x) < 40} \
        if isinstance(listed, list) else set()
    return clean_done(raw, allowed)


merge = merge_done


def progress(ctx):
    return len(done_ids(ctx, ID) & set(_all_ids(ctx))), len(_all_ids(ctx))


def view(ctx):
    heard = done_ids(ctx, ID)
    lines = []
    for planet in ORDER:
        if not ctx.state.contact.get(planet):
            continue
        for scene, words, text in _scenes(ctx, planet)[:getattr(ctx.state, SEEN[planet])]:
            key = "%s:%s" % (planet, scene.id)
            drawing = _far_words(planet, words) if planet in far.PLANETS else [drawn(w) for w in words]
            lines.append({"id": key, "planet": NAMES[planet], "words": drawing, "text": text, "heard": key in heard})
    return {"lines": lines}


def act(ctx, op, request):
    """op "heard" {line}: one message has been played."""
    key = str(request.get("line", ""))
    if op != "heard" or key not in {line["id"] for line in view(ctx)["lines"]}:
        return None
    mark_done(ctx, ID, key)
    return {"line": key}
