"""Binary Bakery -- the Bake Book: 48 bakes, each earned by serving one order slip. Every slip brings one; the last slip of each chapter brings two.
All names and notes are the shop's own; nothing here is a claim about real baking."""

import orders

# (id, name, note, shape, tone, topping)
_BAKES = (
    ("soft-roll", "Soft roll", "The one everybody starts with.", "bun", "pale", "plain"),
    ("milk-bun", "Milk bun", "Sweet and pale, for the drivers.", "bun", "cream", "sugar"),
    ("stair-bun", "Stair bun", "Small enough to eat one handed on a climb.", "bun", "golden", "cross"),
    ("currant-bun", "Currant bun", "Currants in a ring, never in a hurry.", "bun", "golden", "berries"),
    ("sticky-bun", "Sticky bun", "The choir will not stop talking about it.", "swirl", "toffee", "icing"),
    ("crew-roll", "Crew roll", "Thirteen fit in one paper sack.", "roll", "golden", "seeds"),
    ("button-bun", "Button bun", "Fifteen little ones in neat rows.", "bun", "pale", "seeds"),
    ("counter-loaf", "Counter loaf", "Kept at the till for whoever forgot theirs.", "loaf", "golden", "plain"),
    ("class-bun", "Class bun", "Cut into halves for the sums lesson.", "bun", "golden", "sugar"),
    ("depot-roll", "Depot roll", "Fits in an overall pocket.", "roll", "toast", "plain"),
    ("almond-horn", "Almond horn", "Curved like a new moon.", "crescent", "golden", "seeds"),
    ("seed-roll", "Seed roll", "Forty two of them and hardly a crumb.", "roll", "dark", "seeds"),
    ("kettle-cake", "Kettle cake", "Made to go with whatever the ward is brewing.", "cake", "cream", "icing"),
    ("cheese-twist", "Cheese twist", "Twisted while the radio played.", "braid", "golden", "cheese"),
    ("boat-loaf", "Boat loaf", "Long and narrow, with a keel of crust.", "loaf", "toast", "cross"),
    ("net-knot", "Net knot", "Tied the way the old nets were.", "pretzel", "toast", "sugar"),
    ("morning-loaf", "Morning loaf", "The first of the slow dough.", "loaf", "golden", "cross"),
    ("shed-pie", "Shed pie", "Warm enough for a lambing night.", "pie", "golden", "plain"),
    ("sign-tart", "Sign tart", "Painted on top, like a shop front.", "tart", "cream", "berries"),
    ("plum-tart", "Plum tart", "A thank you for the jam.", "tart", "golden", "berries"),
    ("study-cookie", "Study cookie", "Good for one more page.", "cookie", "golden", "choc"),
    ("desk-muffin", "Desk muffin", "Left on every desk on the street.", "muffin", "toast", "sugar"),
    ("fleet-braid", "Fleet braid", "Every strand a boat.", "braid", "toast", "seeds"),
    ("harbour-cake", "Harbour cake", "Iced blue, the colour of the water at five.", "cake", "sea", "icing"),
    ("clock-swirl", "Clock swirl", "Winds the right way round.", "swirl", "golden", "sugar"),
    ("twin-buns", "Twin buns", "Two, joined at the side.", "twin", "golden", "sugar"),
    ("verse-shortbread", "Verse shortbread", "With a line pressed into the top.", "cookie", "cream", "cross"),
    ("lamp-roll", "Lamp roll", "Glazed until it shines.", "roll", "toffee", "icing"),
    ("stitch-cake", "Stitch cake", "Little piped loops all round.", "cake", "berry", "icing"),
    ("measure-loaf", "Measure loaf", "Scored in eight equal slices.", "loaf", "pale", "cross"),
    ("bridge-pie", "Bridge pie", "A lattice that holds.", "pie", "toast", "lattice"),
    ("girder-bar", "Girder bar", "The extra bake for a chapter well done.", "slab", "toast", "seeds"),
    ("slipper-bun", "Slipper bun", "Soft as the grandmother's footwear.", "roll", "cream", "plain"),
    ("courier-pretzel", "Courier pretzel", "Easy to hang from a handlebar.", "pretzel", "golden", "seeds"),
    ("headline-scone", "Headline scone", "Split and buttered before the presses run.", "bun", "cream", "berries"),
    ("drum-muffin", "Drum muffin", "Round, tall and quiet.", "muffin", "golden", "choc"),
    ("towel-bun", "Towel bun", "Wrapped up warm after the swim.", "swirl", "cream", "sugar"),
    ("ticket-slice", "Ticket slice", "Admits one.", "slab", "berry", "icing"),
    ("honey-ring", "Honey ring", "The beekeeper brought the honey.", "ring", "toffee", "icing"),
    ("comb-cake", "Comb cake", "Six sides wherever you look.", "cake", "toffee", "seeds"),
    ("letter-h-cake", "Greeting cake", "Two letters of hello on top.", "cake", "berry", "sugar"),
    ("bun-letters", "Lettered bun", "Spelled out in icing.", "bun", "golden", "icing"),
    ("plum-pie", "Pie with a name", "Says what it is, so nobody guesses.", "pie", "berry", "lattice"),
    ("oven-loaf", "Oven loaf", "Stamped with the word that made it.", "loaf", "dark", "sugar"),
    ("mint-ring", "Mint ring", "Iced in a colour with a code.", "ring", "mint", "icing"),
    ("rose-fancy", "Rose fancy", "A small square of pink.", "slab", "berry", "sugar"),
    ("sky-tart", "Sky tart", "Iced the colour of the hour before dawn.", "tart", "sea", "icing"),
    ("night-crown", "Night crown", "The last page of the book.", "ring", "toffee", "berries"),
)


def _numbers():
    """Which slip number each bake belongs to, in book order."""
    out = []
    for chapter in orders.CHAPTERS:
        for oid in chapter["ids"]:
            out.append(orders.BY_ID[oid]["number"])
        out.append(orders.BY_ID[chapter["ids"][-1]]["number"])
    return out


BAKES = tuple({"id": b[0], "name": b[1], "note": b[2], "shape": b[3], "tone": b[4], "topping": b[5], "slip": slip}
              for b, slip in zip(_BAKES, _numbers()))
TOTAL = len(BAKES)


def for_slip(number):
    return [b for b in BAKES if b["slip"] == number]


def found(served_numbers):
    return [b for b in BAKES if b["slip"] in served_numbers]
