"""Orbit Maths -- how a sheet is written. Data only plus two small builders; no DOM, no randomness.

A sheet:  id, stage (0..4), number (1..8), title, story (two short lines of fiction), givens [(key, label, value, unit)], ask, unit (of the answer),
places (decimals), answer (worked by hand: the literal the tests hold `solve` to), expr (the formula over the given keys), page (the Notebook page it
fills), method (3 to 5 short lines ending at the answer), nudge (which numbers matter), first (the first step), reminders (conversions, written on the
sheet whenever units are mixed), decoys (given keys the answer does not use, on purpose), scene (which little picture is drawn).

A pick sheet has options [(label, expr, unit)] and want "max" or "min" instead of expr; its answer is the label."""


def num(sid, title, story, givens, ask, unit, answer, expr, page, method, nudge, first, places=0, reminders=(), decoys=(), scene="pad"):
    return {"id": sid, "kind": "number", "title": title, "story": story, "givens": list(givens), "ask": ask, "unit": unit, "answer": answer,
            "expr": expr, "page": page, "method": list(method), "nudge": nudge, "first": first, "places": places, "reminders": list(reminders),
            "decoys": list(decoys), "scene": scene}


def pick(sid, title, story, givens, ask, options, want, answer, page, method, nudge, first, reminders=(), decoys=(), scene="pad"):
    return {"id": sid, "kind": "pick", "title": title, "story": story, "givens": list(givens), "ask": ask, "unit": "", "answer": answer,
            "options": list(options), "want": want, "expr": "", "page": page, "method": list(method), "nudge": nudge, "first": first, "places": 0,
            "reminders": list(reminders), "decoys": list(decoys), "scene": scene}
