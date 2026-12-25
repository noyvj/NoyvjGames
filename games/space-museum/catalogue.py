"""Space Museum -- the objects: the museum's own starter set and finds, and the rule that mints an object from any game's achievement.

Every object is a plain dict: id, name, line, theme, size, era, shape, source (a museum crate or a game's name), game (a slug, or "") and why (what the
achievement was for, or ""). Ids are stable: `m.s01`..`m.s24` (starter), `m.f01`..`m.f40` (finds), `s.<game>.<achievement id>` (site objects).
No clock and no randomness: a site object's size, era and shape come from a fixed hash of its id."""

import re

THEMES = ("Quiet", "Machines", "Sea", "Stars", "Numbers", "Words", "Weather", "Crew")
SIZES = ("small", "medium", "large")
ERAS = ("Dawn", "Noon", "Dusk")
CRATES = ("Aster", "Brine", "Cobalt", "Dune", "Ember", "Fern", "Gale", "Hollow")
SHAPES = ("coin", "lantern", "compass", "gem", "orb", "key", "shell", "gear", "star", "book", "bell", "vial", "mask", "leaf", "cup", "plaque")
NOUNS = {"coin": "brass coin", "lantern": "small lantern", "compass": "pocket compass", "gem": "cut stone", "orb": "glass orb", "key": "old key",
         "shell": "spiral shell", "gear": "toothed gear", "star": "star model", "book": "bound notebook", "bell": "hand bell", "vial": "sealed vial",
         "mask": "carved mask", "leaf": "pressed leaf", "cup": "enamel cup", "plaque": "engraved plaque"}

SITE_ID = re.compile(r"^s\.[a-z0-9]+(-[a-z0-9]+)*\.[A-Za-z0-9_-]{1,64}$")
MUSEUM_ID = re.compile(r"^m\.[sf]\d\d$")

# (name, shape, line) in theme order; each theme gives small, medium, large.
_STARTER = (
    ("Felt Slipper", "plaque", "One slipper, left by the night shift."), ("Muffled Bell", "bell", "Wrapped in wool so it never rings."),
    ("Sleeping Chair Cushion", "gem", "It still holds the shape of someone."),
    ("Spare Cog", "gear", "Twelve teeth and one bright scratch."), ("Valve Wheel", "gear", "Turns smoothly, opens nothing."),
    ("Pump Housing", "plaque", "Heavy, patient, painted green twice."),
    ("Blue Shell", "shell", "Holds a little hiss if you listen."), ("Diver's Lamp", "lantern", "The glass is fogged from inside."),
    ("Anchor Fluke", "key", "From a ship that never needed to stop."),
    ("Pocket Star Chart", "coin", "Folded so often the middle is gone."), ("Orrery Arm", "star", "One moon still on its wire."),
    ("Dome Telescope", "orb", "Points at a window that is now a wall."),
    ("Tally Bead", "coin", "One of a hundred, and the only one found."), ("Counting Frame", "plaque", "The beads click in threes."),
    ("Great Ledger", "book", "Every page ruled, half of them filled."),
    ("Paper Tag", "leaf", "A single word, carefully lettered."), ("Word Wheel", "coin", "Spins to line up two halves of a phrase."),
    ("Dictionary Stand", "book", "The book is gone; the stand keeps the slope."),
    ("Cloud Jar", "vial", "A jar with a small weather of its own."), ("Wind Vane", "compass", "Still swings, though there is no wind."),
    ("Rain Barrel", "cup", "Collected from an indoor garden."),
    ("Name Badge", "plaque", "The first name is scratched clean."), ("Shared Mug", "cup", "Six rings stain the inside."),
    ("Crew Bench", "book", "Two sets of initials under the seat."),
)
_FINDS = (
    ("Night Stone", "gem", "Smooth, cool and very dark.", "Quiet"), ("Candle Stub", "lantern", "Half burned, carefully put out.", "Quiet"),
    ("Empty Frame", "plaque", "The picture left long ago.", "Quiet"), ("Library Slipper Bell", "bell", "Rings once, softly.", "Quiet"),
    ("Dust Cover", "leaf", "It kept something safe for years.", "Quiet"),
    ("Clock Escapement", "gear", "Ticks twice, then thinks.", "Machines"), ("Relay Switch", "key", "Snaps over with a clean click.", "Machines"),
    ("Hand Crank", "gear", "Winds a spring that is not there.", "Machines"), ("Steam Gauge", "compass", "The needle rests on zero.", "Machines"),
    ("Robot Thumb", "plaque", "One joint, carefully oiled.", "Machines"),
    ("Salt Lamp", "lantern", "Glows a tired pink.", "Sea"), ("Net Float", "orb", "Green glass from a long coast.", "Sea"),
    ("Sounding Weight", "bell", "Marked in faded knots.", "Sea"), ("Coral Fan", "leaf", "Pale and very brittle.", "Sea"),
    ("Captain's Cup", "cup", "Weighted so it will not slide.", "Sea"),
    ("Meteor Chip", "gem", "Pitted, dull and heavy for its size.", "Stars"), ("Signal Flare Case", "vial", "Unfired.", "Stars"),
    ("Moon Glass", "orb", "A lens with one perfect circle.", "Stars"), ("Comet Ribbon", "leaf", "A silver strip from a parade.", "Stars"),
    ("Planet Token", "coin", "Ringed on one side only.", "Stars"),
    ("Sevens Die", "gem", "Every face adds to seven.", "Numbers"), ("Slide Ruler", "key", "Still slides true.", "Numbers"),
    ("Sum Tablet", "plaque", "Chalk sums, none crossed out.", "Numbers"), ("Measuring Cup", "cup", "Lines up to a thousand.", "Numbers"),
    ("Code Disc", "coin", "Two rings of figures.", "Numbers"),
    ("Sealed Letter", "leaf", "Addressed to whoever comes next.", "Words"), ("Speaking Tube", "bell", "Carries a voice two decks up.", "Words"),
    ("Grammar Card", "plaque", "One rule, underlined three times.", "Words"), ("Poem Box", "book", "Small slips, each with a line.", "Words"),
    ("Ink Bottle", "vial", "Dried into a dark blue crust.", "Words"),
    ("Frost Disc", "coin", "Cold even in a warm room.", "Weather"), ("Lightning Glass", "gem", "A tube of fused sand.", "Weather"),
    ("Storm Lantern", "lantern", "Built to stay lit.", "Weather"), ("Sun Dial Plate", "compass", "Meant for a sun it rarely sees.", "Weather"),
    ("Umbrella Rib", "key", "All that survived the last drill.", "Weather"),
    ("Friendship Knot", "gem", "Tied by two different hands.", "Crew"), ("Duty Roster", "book", "Every name has a small tick.", "Crew"),
    ("Party Mask", "mask", "Saved from a birthday on deck.", "Crew"), ("Whistle Cord", "bell", "Braided from spare wire.", "Crew"),
    ("Cook's Ladle", "cup", "Dented in one friendly place.", "Crew"),
)


def _museum():
    out = {}
    for n, (name, shape, line) in enumerate(_STARTER):
        t, s = divmod(n, 3)
        oid = "m.s%02d" % (n + 1)
        out[oid] = _object(oid, name, line, THEMES[t], SIZES[s], ERAS[(t + s) % 3], shape, "Crate " + CRATES[(t + s) % 8])
    for n, (name, shape, line, theme) in enumerate(_FINDS):
        oid = "m.f%02d" % (n + 1)
        out[oid] = _object(oid, name, line, theme, SIZES[(n + n // 5) % 3], ERAS[(n + n // 3) % 3], shape, "Crate " + CRATES[(n * 3) % 8])
    return out


def _object(oid, name, line, theme, size, era, shape, source, game="", why=""):
    return {"id": oid, "name": name, "line": line, "theme": theme, "size": size, "era": era, "shape": shape, "source": source, "game": game, "why": why}


MUSEUM = _museum()
STARTER_IDS = tuple("m.s%02d" % (n + 1) for n in range(len(_STARTER)))
FIND_IDS = tuple("m.f%02d" % (n + 1) for n in range(len(_FINDS)))


# ---- site objects ------------------------------------------------------------------------------------------------------------------------
GAME_THEME = {
    "Machines": "robot-repair-shop robot-script logic-gates hull-repair binary-bakery overclock circuit-playground repair-the-ships-code grid "
                "memory-archivist query-the-archive teach-the-machine ai-mistakes glitch-hunter loadout-lab",
    "Sea": "tide dead-reckoning lighthouse water-works material-match",
    "Stars": "sol constellations slingshot orbit-maths zero-g-shift continuum mirror-lab shared-station",
    "Numbers": "reaction-bench picture-grid trade-empire pocket-bazaar pattern-match rule-finder",
    "Words": "lexis champ-de-mots stranded radio-decode signal chronicle last-line terminal-logs",
    "Weather": "canopy aftermath herd thaw loop drift food-bank fog-rescue derelict-garden",
    "Crew": "station-medic heist-committee housing-board keep-talking saboteur-puzzle",
    "Quiet": "evidence-hunt anomaly-catalogue space-museum undersleep",
}
_DEFAULT_THEME = {slug: theme for theme, slugs in GAME_THEME.items() for slug in slugs.split()}

# (words in a title, shape, theme or "") -- the first match wins.
_KEYWORDS = (
    (("lantern", "lamp", "light", "beacon", "glow"), "lantern", ""), (("compass", "course", "chart", "map", "navigat"), "compass", ""),
    (("key", "unlock", "door", "open"), "key", ""), (("bell", "signal", "call", "heard", "voice"), "bell", ""),
    (("book", "page", "story", "record", "archive", "log", "atlas"), "book", ""), (("star", "sky", "orbit", "moon", "planet", "sun"), "star", "Stars"),
    (("sea", "tide", "wave", "harbour", "ship", "shell"), "shell", "Sea"), (("gear", "machine", "robot", "engine", "wire", "circuit"), "gear", "Machines"),
    (("leaf", "tree", "forest", "garden", "seed", "bloom"), "leaf", ""), (("storm", "rain", "frost", "snow", "fog", "cloud", "thaw"), "vial", "Weather"),
    (("friend", "crew", "team", "people", "community", "neighbour"), "cup", "Crew"), (("quiet", "silent", "hush", "calm"), "gem", "Quiet"),
    (("word", "letter", "rhyme", "name"), "plaque", "Words"), (("first",), "coin", ""), (("all", "every", "complete", "master", "whole"), "orb", ""),
)


def number_of(text):
    """A stable 32 bit number from a string (no randomness, the same in every browser and Python)."""
    value = 2166136261
    for char in text:
        value = ((value ^ ord(char)) * 16777619) & 0xffffffff
    return value


def _keyword(label):
    words = re.findall(r"[a-z]+", label.lower())
    for stems, shape, theme in _KEYWORDS:
        for word in words:
            if any(word == s or (len(s) > 3 and word.startswith(s)) for s in stems):
                return shape, theme
    return "", ""


def mint(slug, achievement_id, label, why, game_name, override=None):
    """The object for one achievement. `override` is an optional hand-written (name, line)."""
    oid = "s.%s.%s" % (slug, achievement_id)
    h = number_of(oid)
    shape, theme = _keyword(label)
    shape = shape or SHAPES[h % len(SHAPES)]
    theme = theme or _DEFAULT_THEME.get(slug) or THEMES[number_of(slug) % len(THEMES)]
    name, line = override or (label, "%s %s, set aside for “%s”." % ("An" if NOUNS[shape][0] in "aeiou" else "A", NOUNS[shape], label))
    return _object(oid, name, line, theme, SIZES[(h >> 8) % 3], ERAS[(h >> 16) % 3], shape, game_name, slug, why)


def title_of(slug):
    return " ".join(w.capitalize() for w in slug.split("-"))


class Catalogue:
    """The museum's objects plus whatever site objects have been loaded."""

    def __init__(self):
        self.objects = dict(MUSEUM)
        self.names = {}                 # slug -> game name

    def get(self, oid):
        return self.objects.get(oid)

    def load(self, data):
        """Take catalogue.json: {"games": {slug: name}, "objects": [[slug, aid, name, line, theme, size, era, shape, why]]}."""
        data = data if isinstance(data, dict) else {}
        games = data.get("games")
        self.names.update({k: v for k, v in (games or {}).items() if isinstance(v, str)})
        for row in data.get("objects") or []:
            if not (isinstance(row, list) and len(row) == 9 and all(isinstance(c, str) for c in row)):
                continue
            slug, aid, name, line, theme, size, era, shape, why = row
            oid = "s.%s.%s" % (slug, aid)
            if SITE_ID.match(oid) and theme in THEMES and size in SIZES and era in ERAS and shape in SHAPES:
                self.objects[oid] = _object(oid, name, line, theme, size, era, shape, self.names.get(slug, title_of(slug)), slug, why)

    def extend(self, slug, achievements):
        """Mint objects for achievements newer than catalogue.json. Returns how many were added."""
        added = 0
        for entry in achievements if isinstance(achievements, list) else []:
            if not isinstance(entry, dict):
                continue
            aid, label = entry.get("id"), entry.get("label")
            if not (isinstance(aid, str) and isinstance(label, str) and SITE_ID.match("s.%s.%s" % (slug, aid))):
                continue
            oid = "s.%s.%s" % (slug, aid)
            if oid in self.objects:
                continue
            why = entry.get("description") if isinstance(entry.get("description"), str) else ""
            self.objects[oid] = mint(slug, aid, label[:80], why[:300], self.names.get(slug, title_of(slug)))
            added += 1
        return added
