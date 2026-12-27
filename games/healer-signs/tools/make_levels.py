"""Write levels.py. A case has `signs`, `ailments`, `counts`, `strengths`, `shown`, `answer` and `visitor` (a line about who came). A case is kept
only if exactly one diagnosis fits, no single sign gives it away, and the chapter's own idea (adding up, hushing, unknowns) really matters.
Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import casebook  # noqa: E402

SIGNS = ["yawns a lot", "cold fingers", "hums without noticing", "sees rings round lamps", "smells of rain", "hiccups in threes",
         "cannot sit still", "whispers everything", "leans to one side", "craves salt bread", "forgets their hat", "ears feel warm"]
AILMENTS = ["fogsleep", "lantern-eye", "moth cough", "bog chill", "owl hours", "drift hum", "grey toes", "echo ear", "thistle itch",
            "rain knees", "star hiccups", "mist tongue", "ember blush", "hollow yawn", "wick worry", "root weariness"]
# (title, blurb, signs, ailments, counts, strengths, hushers, hidden signs, [(id, name, reward, visitor)])
CHAPTERS = [
    ("One trouble each", "Each visitor has one ailment. Match the signs.", 5, 5, [1], False, 0, 0,
     [("a1", "The Ferry Child", "the ferry child's page", "A child from the ferry, very solemn about it all."),
      ("a2", "The Night Baker", "the night baker's page", "The baker, still dusted with flour."),
      ("a3", "A Shy Shepherd", "the shepherd's page", "A shepherd who would rather talk about sheep."),
      ("a4", "The Lamp Lighter", "the lamp lighter's page", "The lamp lighter, after a long round."),
      ("a5", "Old Teasel", "Teasel's page", "Old Teasel, who insists it is nothing.")]),
    ("Two at once", "Two ailments add up: a shared sign shows strongly.", 6, 6, [2], True, 0, 0,
     [("b1", "The Twin Fishers", "the fishers' page", "One of the twins. They will not say which."),
      ("b2", "A Travelling Fiddler", "the fiddler's page", "A fiddler passing through, tuning as they talk."),
      ("b3", "The Miller", "the miller's page", "The miller, grumbling kindly."),
      ("b4", "A Young Carter", "the carter's page", "A carter who has driven all night."),
      ("b5", "The Bell Keeper", "the bell keeper's page", "The bell keeper, a little deaf today.")]),
    ("Hushed signs", "Some ailments hide another's sign completely.", 7, 7, [2], True, 3, 0,
     [("c1", "A Quiet Scholar", "the scholar's page", "A scholar with a book held upside down."),
      ("c2", "The Marsh Guide", "the marsh guide's page", "The guide from the marsh, muddy to the knee."),
      ("c3", "Two Coats Tom", "Tom's page", "Tom, wearing both coats."),
      ("c4", "The Potter", "the potter's page", "The potter, clay still on their sleeves."),
      ("c5", "A Late Guest", "the late guest's page", "Someone who knocked well after dark.")]),
    ("Not all told", "One to three ailments, and some signs the visitor cannot say.", 8, 8, [1, 2, 3], True, 3, 2,
     [("d1", "The Hill Family", "the hill family's page", "The eldest of the hill family, speaking for all."),
      ("d2", "A Night Watcher", "the watcher's page", "A watcher who has not slept."),
      ("d3", "The Charcoal Burner", "the burner's page", "The charcoal burner, smelling of smoke."),
      ("d4", "A Lost Surveyor", "the surveyor's page", "A surveyor who says they are not lost."),
      ("d5", "Wenna Themselves", "Wenna's own page", "Wenna, who never checks on Wenna. Today they do.")]),
]


def make(rng, nsigns, nails, counts, strengths, hushers, hidden):
    for _ in range(20000):
        signs = rng.sample(SIGNS, nsigns)
        names = rng.sample(AILMENTS, nails)
        ails = [{"name": n, "signs": sorted(rng.sample(range(nsigns), rng.choice((2, 2, 3)))), "hush": []} for n in names]
        if len({tuple(a["signs"]) for a in ails}) < nails or any(not any(s in a["signs"] for a in ails) for s in range(nsigns)):
            continue
        for a in rng.sample(ails, hushers):
            a["hush"] = [rng.choice([s for s in range(nsigns) if s not in a["signs"]])]
        case = {"signs": signs, "ailments": ails, "counts": counts, "strengths": strengths}
        answer = sorted(rng.sample(range(nails), rng.choice([c for c in counts if c > 1] or counts)))
        shown = casebook.combine(case, answer)
        if sum(1 for v in shown if v) < 2:
            continue
        for s in rng.sample(range(nsigns), hidden):
            shown[s] = None
        case["shown"] = shown
        if casebook.solutions(case, 2) != [answer]:
            continue
        # no one sign narrows it to the answer on its own
        if any(len(casebook.solutions(dict(case, shown=[v if t == s else None for t, v in enumerate(shown)]), 2)) < 2 for s in range(nsigns)):
            continue
        if strengths and len(casebook.solutions(dict(case, strengths=False, shown=[None if v is None else min(v, 1) for v in shown]), 2)) == 1 and not hushers:
            continue
        if hushers:
            plain = dict(case, ailments=[dict(a, hush=[]) for a in ails])
            if casebook.matches(plain, answer):
                continue
        case["answer"] = answer
        return case
    raise SystemExit("no case found")


def main():
    rng = random.Random(5212)
    chapters = []
    for title, blurb, nsigns, nails, counts, strengths, hushers, hidden, metas in CHAPTERS:
        out = []
        for lid, name, reward, visitor in metas:
            case = make(rng, nsigns, nails + (1 if lid[1] > "3" and strengths else 0), counts, strengths, hushers, hidden)
            out.append(dict(case, id=lid, name=name, reward=reward, visitor=visitor, note=""))
            print(lid, flush=True)
        chapters.append({"title": title, "blurb": blurb, "levels": out})
    body = '"""Written by tools/make_levels.py; do not edit by hand."""\n\nimport json\n\nCHAPTERS = json.loads(r"""\n%s\n""")\n'
    rows = ",\n".join('{"title": %s, "blurb": %s, "levels": [\n%s]}' % (json.dumps(c["title"]), json.dumps(c["blurb"]),
                      ",\n".join(json.dumps(lv, separators=(",", ":")) for lv in c["levels"])) for c in chapters)
    (GAME / "levels.py").write_text(body % ("[" + rows + "]"), encoding="utf-8")


if __name__ == "__main__":
    main()
