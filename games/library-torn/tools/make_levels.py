"""Write levels.py: wrap each page of text to the frame, then draw tear shapes (seeded) until the scraps read only one way.
Run from the game folder: python3 tools/make_levels.py."""

import json
import random
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import page  # noqa: E402

LINE = 24
# (chapter title, blurb, rows, cols, tear shapes in use, fewest ways the edges alone must fit, [(id, name, reward, text)])
CHAPTERS = [
    ("Loose leaves", "Four scraps to a page.", 2, 2, 1, 1, [
        ("a1", "The First Night", "First-night leaf", "I lit the stove and counted three logs left for the morning."),
        ("a2", "A Knock", "Visitor leaf", "Someone knocked twice at dusk and asked if our well was sound."),
        ("a3", "Snow Tally", "Snow leaf", "Snow up to the second step. The dog would not set a paw outside."),
        ("a4", "Salt", "Salt leaf", "We are low on salt. Trade two jars of honey for one small sack."),
        ("a5", "The Roof", "Roof leaf", "The new roof held. Rain came in only by the old north window."),
    ]),
    ("Water-stained", "Eight scraps. Some tears look alike.", 2, 4, 2, 2, [
        ("b1", "The Orchard", "Orchard leaf", "Planted nine young apple trees along the warm south side and fenced them well from deer."),
        ("b2", "The Bell", "Bell leaf", "The bell came up the hill on a sled behind two oxen. It rang once by mistake on the way."),
        ("b3", "Bees", "Bee leaf", "Two hives woke early in the warm spell. I wrapped them in sacking again before the frost."),
        ("b4", "The Ford", "Ford leaf", "The ford ran high after rain, so the miller slept beside our stove and paid us in flour."),
        ("b5", "Lamp Oil", "Lamp leaf", "Only one can of lamp oil is left. We read by the fire tonight and save the rest for need."),
    ]),
    ("The torn quire", "Twelve scraps. Read as you go.", 4, 3, 2, 4, [
        ("c1", "New Neighbours", "Neighbour leaf", "A family of four came out of the fog with a handcart and a grey goat. We gave them hot bread and the loft, and they stayed until the snow was gone. The goat ate my best hat."),
        ("c2", "The Well Roof", "Well leaf", "We raised the roof over the well today. The children drew the first pail and spilled most of it on the step. The healer says the water is clean and sweet enough for tea."),
        ("c3", "Lantern Night", "Lantern leaf", "We hung a lantern on every post along the path so that no one walking late would lose the way home. From the ridge the whole row looked like a string of small warm seeds."),
        ("c4", "The Fever", "Healer leaf", "Old Bren has a fever and talks of the sea. The healer says broth and sleep and no chopping until the thaw. We have split the wood between us, a basket a day from each door."),
        ("c5", "Seed Jars", "Seed leaf", "Sorted the seed jars by the month they go in the ground. The beans are dry and sound, the squash less certain. A mouse had been at the barley, so the cat is moving indoors."),
    ]),
    ("The last gathering", "Sixteen small scraps.", 4, 4, 3, 8, [
        ("d1", "The Meeting", "Council leaf", "Seven households met in the hall with their boots still wet. We agreed to share the long saw, to mend the road in spring, and to ring the bell if anyone fails to light a lamp."),
        ("d2", "The Long Dark", "Winter leaf", "The fog has not lifted in a month. We tell stories by turns in the evenings so the small ones will sleep, and nobody is allowed to tell the one about the owl twice."),
        ("d3", "Leaving", "Parting leaf", "The Ashby family left for the valley at dawn with all their pans tied to the cart. They promised to write when the ice goes. I have kept their key on the nail by the door."),
        ("d4", "The Empty Hall", "Hall leaf", "Only three chimneys smoke tonight. I swept the hall from end to end, filled the oil lamps, and laid a fire ready for anyone at all who might come in out of the fog."),
        ("d5", "For the Next", "Last leaf", "If you find this house, the key is yours and so is the ledger. Keep the stove warm and the pages dry, and write down who comes, so that they are not forgotten."),
    ]),
]

def wrap(text, lines):
    """Exactly `lines` lines of LINE characters, broken between words."""
    out, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > LINE:
            out.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    out.append(line)
    if len(out) > lines:
        raise SystemExit("too long (%d lines): %s" % (len(out), text))
    return [x.ljust(LINE) for x in out + [""] * (lines - len(out))]


def vocabulary():
    words = set()
    for chapter in CHAPTERS:
        for lid, name, reward, text in chapter[6]:
            words.update(page.words([text]))
    return words


def make(rng, level, kinds, most, vocab):
    rows, cols = level["rows"], level["cols"]
    for attempt in range(6000):
        level["vtears"] = [[rng.randint(1, kinds) for _ in range(cols - 1)] for _ in range(rows)]
        level["htears"] = [[rng.randint(1, kinds) for _ in range(cols)] for _ in range(rows - 1)]
        home = list(range(rows * cols))
        rng.shuffle(home)
        level["home"] = home
        if home == list(range(rows * cols)):
            continue
        shapes = [(tuple(p["text"]), tuple(p["edges"])) for p in page.pieces(level)]
        if len(set(shapes)) != len(shapes):
            continue
        ways = page.fits(level, limit=2000)
        want = most if attempt < 3000 else 1
        if not want <= len(ways) < 2000:
            continue
        if page.readings(level, vocab) == [page.answer(level)]:
            return level
    raise SystemExit("no tears for %s" % level["id"])


def main():
    vocab, rng, out = vocabulary(), random.Random(1204), []
    for title, blurb, rows, cols, kinds, most, pages in CHAPTERS:
        levels = []
        for lid, name, reward, text in pages:
            level = {"id": lid, "name": name, "reward": reward, "rows": rows, "cols": cols, "text": wrap(text, rows * page.LINES)}
            levels.append(make(rng, level, kinds, most, vocab))
            print(lid, "edge fits:", len(page.fits(level)))
        out.append({"title": title, "blurb": blurb, "levels": levels})
    lines = ['"""Torn Page\'s ledger pages. Generated by tools/make_levels.py: do not edit by hand. The fields are explained in page.py."""', "", "CHAPTERS = ["]
    for chapter in out:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(chapter["title"]), json.dumps(chapter["blurb"])))
        for lv in chapter["levels"]:
            lines.append('        {"id": %s, "name": %s, "reward": %s, "rows": %d, "cols": %d,' % (
                json.dumps(lv["id"]), json.dumps(lv["name"]), json.dumps(lv["reward"]), lv["rows"], lv["cols"]))
            lines.append('         "text": [')
            lines += ["             %s," % json.dumps(t) for t in lv["text"]]
            lines.append("         ],")
            lines.append('         "vtears": %s, "htears": %s,' % (json.dumps(lv["vtears"]), json.dumps(lv["htears"])))
            lines.append('         "home": %s},' % json.dumps(lv["home"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
