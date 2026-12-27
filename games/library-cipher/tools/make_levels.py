"""Write levels.py: encode each margin note with its key and check that no other key on the page reads it.
Run from the game folder: python3 tools/make_levels.py."""

import json
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
import cipher  # noqa: E402

# (chapter title, blurb, method, [(id, name, reward, riddle, book title, page lines, key word, number, line of the clue, plain note)])
CHAPTERS = [
    ("Counting margins", "Every letter moved by one number, and the book counts it out.", "shift", [
        ("a1", "The Lantern Count", "Lantern note", "My number is how many lanterns were lit.", "Night Rounds",
         ["The path was black by five.", "Two of us went out with tapers.", "In all we lit seven lanterns,", "and came home by the well."],
         "", 7, 2, "The spare key is under the third stone."),
        ("a2", "The Goose Count", "Goose note", "Shift by the number of geese that came.", "The Yard Book",
         ["One cold morning in the yard", "the hens would not come down.", "Then came eleven geese together", "and ate four days of grain."],
         "", 11, 2, "Do not tell Bren where the honey is kept."),
        ("a3", "Stairs", "Stair note", "Count the stairs, and go back that far.", "A Survey of the House",
         ["The house has one small window", "and two doors that stick in rain.", "The stair has thirteen steps,", "and the fifth one sings."],
         "", 13, 2, "I hid the good scissors from everyone."),
        ("a4", "The Bread Days", "Bread note", "How many loaves came out of the oven?", "The Baker's Margins",
         ["Three sacks arrived on a sled.", "We fed the oven until noon,", "and drew out nineteen loaves,", "with six left for the road."],
         "", 19, 2, "The new neighbour sings when she thinks she is alone."),
        ("a5", "Pails", "Pail note", "As many places as the pails we carried.", "Dry Summer",
         ["The stream ran thin in August.", "Bren took one side of the path.", "We carried sixteen pails that day,", "and slept like two old logs."],
         "", 16, 2, "I was wrong about the dog, and I am glad of it."),
    ]),
    ("Spoken words", "A word is the key: it is added to the note letter by letter.", "word", [
        ("b1", "The Miller's Word", "Miller note", "The key is the word the miller said twice.", "Sayings at the Mill",
         ["The miller sat down by the fire.", "Patience, he said, and poured tea.", "Then, patience again, to the child,", "who wanted the bread at once."],
         "patience", 0, 1, "Meet me by the ford when the bell rings."),
        ("b2", "The Dog's Fear", "Kennel note", "What the dog is most afraid of.", "Habits of Burr",
         ["Burr will face a fox at night.", "He barks at snow and at the cart.", "But Burr hides from thunder", "with his nose behind a boot."],
         "thunder", 0, 2, "I have saved apples for the winter feast."),
        ("b3", "Spring's First", "Spring note", "The first thing that flowered this year.", "Garden Diary",
         ["Frost held until the month was out.", "The first to flower was coltsfoot,", "yellow by the door, and after it", "the little pears on the wall."],
         "coltsfoot", 0, 1, "The pedlar owes us two needles and a comb."),
        ("b4", "The Healer's Cup", "Cup note", "What the healer puts in every cup.", "Remedies and Small Kindnesses",
         ["For a cough, sit near the stove.", "For a cold, sleep and say little.", "Into each cup I stir some ginger,", "and into the worst ones, two."],
         "ginger", 0, 2, "Tell no one that the old bell was my fault."),
        ("b5", "The Lost Glove", "Glove note", "Where the glove was found at last.", "Lost and Found",
         ["A glove was missing all of March.", "We searched the cart and the loft.", "It turned up in the woodpile,", "stiff as a board and smiling."],
         "woodpile", 0, 2, "Leave a lamp lit for the ones still walking."),
    ]),
    ("Swapped alphabets", "The key word starts a new alphabet.", "alphabet", [
        ("c1", "The Goat", "Goat note", "The key is the name of the goat.", "Animals of the Household",
         ["We keep two hens and a cat.", "The goat is called Juniper,", "after the bush she would not eat,", "and she comes to no other name."],
         "juniper", 0, 1, "The roof will not last another hard winter."),
        ("c2", "The Old Tree", "Tree note", "Which tree did the lightning take?", "Weather Notes",
         ["In June a storm came over the ridge.", "The pines bent but none of them broke.", "The lightning took the old sycamore,", "and the children kept a branch."],
         "sycamore", 0, 2, "I wrote to my sister and have had no answer."),
        ("c3", "The Trade", "Trade note", "What did we give for the ledger?", "Accounts of the Pedlar",
         ["He would not take our coins at all.", "He weighed a jar, a knife, a hat.", "In the end we gave him blankets,", "and he gave us this ledger."],
         "blankets", 0, 2, "Count the jars again before the snow comes."),
        ("c4", "The Song", "Song note", "The thing the song asks to keep.", "Songs for Late Nights",
         ["Sleep now, the fog is at the door,", "the fire is low, the day is over.", "Keep the candle, keep it steady,", "till the morning finds us here."],
         "candle", 0, 2, "Some nights I think someone else lives in the fog."),
        ("c5", "The Founder", "Founder note", "The trade of the one who first built here.", "The Founder's Page",
         ["Before the hall, before the well,", "before the second chimney stood,", "a carpenter came up the valley", "and said the light here would do."],
         "carpenter", 0, 2, "If you read this, the house is yours to keep."),
    ]),
    ("Two locks", "A key word, and then one number more.", "lock", [
        ("d1", "Under the Stairs", "Stair locks", "The word is what sleeps under the stair; the number is its kittens.", "Household Small Print",
         ["The dry place is below the stair.", "A tabby sleeps there all winter,", "and in April there were five", "small kittens in my other boot."],
         "tabby", 5, 1, "The map in the chest shows a second path."),
        ("d2", "The Ferry", "Ferry locks", "The ferry's name, and the coins it cost.", "Crossing Records",
         ["We came to the water at dusk.", "The ferry was named the Heron,", "a flat thing tied with old rope,", "and it cost us three copper coins."],
         "heron", 3, 1, "Do not let the fire go out before the guests wake."),
        ("d3", "The Quilt", "Quilt locks", "The colour of the last square, and the squares in a row.", "Sewing by Lamp",
         ["We cut the old coats into squares.", "Each row held eight of them.", "The last square sewn was crimson,", "from the hem of a wedding coat."],
         "crimson", 8, 2, "I kept the letter because I could not burn it."),
        ("d4", "The Signal", "Signal locks", "The bird that answers, and the times it calls.", "Calls in the Fog",
         ["When you are lost, stand still.", "Whistle once and wait, and then", "the curlew calls you four times", "from the side where the house is."],
         "curlew", 4, 2, "We were happy here, and I want that written down."),
        ("d5", "The Last Riddle", "Last locks", "What we leave by the door, and the chimneys that smoked.", "The Closing Leaf",
         ["Tonight I swept the whole long hall.", "Only two chimneys sent up smoke.", "By the door we leave a lantern,", "for whoever comes after us."],
         "lantern", 2, 2, "Keep the stove warm and write down who comes."),
    ]),
]


def make(method, row):
    lid, name, reward, riddle, title, page, key, number, line, plain = row
    level = {"id": lid, "name": name, "reward": reward, "note": riddle, "method": method, "title": title, "page": page, "key": key,
             "shift": number, "clue_line": line, "plain": plain, "cipher": cipher.encode(plain, method, key, number)}
    if key and key not in [cipher.letters(w) for w in cipher.page_words(page)]:
        raise SystemExit("%s: the key is not on the page" % lid)
    hits = {(cipher.letters(cipher.page_words(page)[w]) if w is not None else "", s)
            for w, s in cipher.settings(method, page) if cipher.read_with(level, w, s) == plain}
    if hits != {(key, number)}:
        raise SystemExit("%s: these keys read it: %s" % (lid, hits))
    return level


def main():
    lines = ['"""Margin Cipher\'s notes. Generated by tools/make_levels.py: do not edit by hand."""', "", "CHAPTERS = ["]
    for title, blurb, method, rows in CHAPTERS:
        lines.append('    {"title": %s, "blurb": %s, "levels": [' % (json.dumps(title), json.dumps(blurb)))
        for row in rows:
            level = make(method, row)
            lines.append('        {"id": %s, "name": %s, "reward": %s, "method": %s,' % tuple(json.dumps(level[k]) for k in ("id", "name", "reward", "method")))
            lines.append('         "note": %s,' % json.dumps(level["note"]))
            lines.append('         "title": %s, "key": %s, "shift": %d, "clue_line": %d,' % (json.dumps(level["title"]), json.dumps(level["key"]), level["shift"], level["clue_line"]))
            lines.append('         "page": %s,' % json.dumps(level["page"]))
            lines.append('         "plain": %s,' % json.dumps(level["plain"]))
            lines.append('         "cipher": %s},' % json.dumps(level["cipher"]))
        lines.append("    ]},")
    lines.append("]")
    (GAME / "levels.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
