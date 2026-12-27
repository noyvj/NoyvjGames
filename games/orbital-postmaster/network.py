"""Orbital Postmaster -- the stations (invented), the nine kinds of quirk and the things people post. Plain data: no rules live here."""

# kind -> (name, what it does, shown on screen)
KINDS = {
    "plain": ("Ordinary dock", "Nothing odd: hand over what is on top of the chute, take what you ticked."),
    "depot": ("Fuel depot", "Fills the tank to the brim every time you dock."),
    "shutter": ("Shutter dock", "Open only when you arrive on an even-numbered hop (hop 2, 4, 6 and so on). The start counts as even."),
    "drum": ("Spin drum", "Docking turns your whole chute over: the bottom parcel is now on top."),
    "crane": ("Crane dock", "What you load here goes to the bottom of the chute, not the top."),
    "quiet": ("Quiet station", "Stays shut while a loud parcel is in your chute."),
    "toll": ("Toll post", "Burns 1 extra fuel for every parcel aboard when you arrive."),
    "ice": ("Ice house", "Re-chills every cold parcel aboard. Cold parcels spoil after 3 hops out of the cold."),
    "hoard": ("Hoarder's berth", "Releases its own mail only once it has received a parcel."),
}
KIND_ORDER = ("plain", "depot", "shutter", "drum", "crane", "quiet", "toll", "ice", "hoard")

# id, name, kind, keeper, keeper's line
STATIONS = (
    ("harbour", "Harbour Ring", "plain", "Ottoline", "Ottoline keeps the kettle on and the manifest in pencil."),
    ("tansy", "Tansy Halt", "plain", "Bram", "Bram grows one tomato plant and reports on it to everybody."),
    ("cowslip", "Cowslip Spoke", "plain", "Ines", "Ines repairs radios that nobody has asked her to repair."),
    ("merrow", "Merrow Outpost", "plain", "Padge", "Padge has not opened a window since the window was fitted."),
    ("quill", "Quill Station", "plain", "Sefa", "Sefa answers every letter twice, to be safe."),
    ("larkspur", "Larkspur Arm", "plain", "Ferris", "Ferris names the meteors and remembers all the names."),
    ("cinder", "Cinder Depot", "depot", "Mo", "Mo pumps fuel and pretends not to read the postcards."),
    ("gourd", "Gourd Tanks", "depot", "Halvard", "Halvard says the tanks hum in B flat."),
    ("saffron", "Saffron Bunker", "depot", "Yui", "Yui paints a new stripe on the hose every month."),
    ("blink", "Blink Gate", "shutter", "Aurelio", "Aurelio's shutter is older than Aurelio and twice as stubborn."),
    ("lattice", "Lattice Hatch", "shutter", "Noor", "Noor times the shutter by counting knitting stitches."),
    ("pendulum", "Pendulum Point", "shutter", "Dunk", "Dunk swears the shutter has moods. It does not."),
    ("tumble", "Tumble House", "drum", "Kestrel", "Kestrel sleeps in the drum and says it is good for the back."),
    ("whirl", "Whirligig Yard", "drum", "Marl", "Marl keeps a jar of things that fell out of crates."),
    ("derrick", "Derrick Lantern", "crane", "Ysolde", "Ysolde talks to the crane, which is polite of her."),
    ("hoist", "Hoist Corner", "crane", "Tibor", "Tibor stacks everything from the bottom on principle."),
    ("hush", "Hush Cloister", "quiet", "Sister Vale", "Sister Vale speaks softly and means it."),
    ("velvet", "Velvet Library", "quiet", "Oswin", "Oswin has one rule, and it is painted over the airlock."),
    ("ledger", "Ledger Post", "toll", "Grisk", "Grisk counts your crates twice and charges once."),
    ("tally", "Tally Buoy", "toll", "Perpetua", "Perpetua calls the toll a voluntary contribution, firmly."),
    ("frost", "Frost Cellar", "ice", "Anneke", "Anneke wears two coats and offers you one."),
    ("rime", "Rime Vault", "ice", "Jago", "Jago labels the ice by the day it was made."),
    ("magpie", "Magpie's Nest", "hoard", "Old Corvin", "Corvin will post nothing until something arrives for Corvin."),
    ("squirrel", "Squirrel Silo", "hoard", "Tuppence", "Tuppence is certain the good mail has not come yet."),
)
BY_ID = {s[0]: {"id": s[0], "name": s[1], "kind": s[2], "keeper": s[3], "line": s[4]} for s in STATIONS}
IDS = tuple(s[0] for s in STATIONS)


def of_kind(kind):
    return [s[0] for s in STATIONS if s[2] == kind]


# what is posted: plain goods, loud goods and cold goods
GOODS = ("seed tin", "spare gasket", "birthday letter", "bundle of socks", "tin of buttons", "star map", "jar of honey", "bag of screws",
         "knitted hat", "packet of tea", "pressed flower", "box of chalk", "spool of wire", "picture frame", "chess set", "wind-up mouse",
         "lamp wick", "soap bar", "recipe card", "postcard stack")
LOUD = ("brass bell", "crate of crickets", "small accordion", "ticking clocks", "kazoo parcel", "singing kettle")
COLD = ("yoghurt culture", "ice melon", "medicine flask", "sourdough starter", "berry crate", "cheese wheel")
