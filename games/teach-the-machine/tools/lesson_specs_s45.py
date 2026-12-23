"""Teach the Machine -- the hand-written specs of shelf 4 (Shortcuts) and shelf 5 (Fair Treatment). Dev tool; the game never runs this.

Extra fields beyond lesson_specs.py (see the kinds described there):
  shortcuts   ids of the features that only line up with the answer by habit (the Why panel's "Shortcut" category names them)
  proxy       {"f": feature id, "agree": percent, "pick": {bin: [values it takes when it lines up]}, "groups": [group index] or None,
               "unseen": True if it also lines up in the unseen table (only for the groups it names)}
  groups      names of the groups of cases (group 0 is the well represented one); every case then carries its group
  group_of    the feature whose value IS the group (kind "group"): the rule may depend on it, and the lesson must switch it on
  b_train     percent of the training table that belongs to group 1 (default 15); b_test the same for the unseen table (default 40)
  flip        how many training examples carry the wrong answer (kind "mislabel"; taken from group 1 when there are groups)

All data is invented, including the crews. The groups are two decks of a station; nothing here says anything about real people.
"""

from lesson_specs import kind, lesson, num, yn

DECKS = ["Ridge deck", "Deep deck"]


def shortcut(**kw):
    kw.setdefault("shelf", 3)
    kw.setdefault("kind", "shortcut")
    kw.setdefault("n_train", 18)
    lesson(**kw)


# ---- Shelf 4: Shortcuts (a feature lines up with the answer in training, by habit) -------------------------------------------------
shortcut(id="east-dock", noun="Crate", bins=["Ripe", "Not yet"], title="East Dock",
         task="Ripe crates again. Every ripe crate in the training table happens to come off the east dock.",
         features=[num("glow", "Glow", 0, 9, "how brightly the crate glows, 0 to 9"), num("age", "Age", 1, 12, "days since picking", "days"),
                   kind("dock", "Dock", ["north", "south", "east", "west"], "the dock it came from")],
         rule=lambda v: 0 if v["glow"] >= 5 and v["age"] <= 6 else 1, needs=["glow", "age"], shortcuts=["dock"],
         proxy={"f": "dock", "agree": 94, "pick": {0: ["east"], 1: ["north", "south", "west"]}},
         learned="A crate is ripe when it glows 5 or more and is 6 days old or less. The dock only matched in the training table.")
shortcut(id="green-sticker", noun="Door", bins=["Safe", "Keep shut"], title="Green Sticker",
         task="Deck 4 doors. Someone stuck a sticker on most of the safe ones, so the sticker seems to mean safe.",
         features=[num("heat", "Door heat", 15, 80, "how hot the door feels", "C"), num("pressure", "Pressure", 1, 9, "air pressing on it, 1 to 9"),
                   yn("sticker", "Sticker", "whether the door has a sticker", 50)],
         rule=lambda v: 0 if v["heat"] < 45 and v["pressure"] < 6 else 1, needs=["heat", "pressure"], shortcuts=["sticker"],
         proxy={"f": "sticker", "agree": 92, "pick": {0: [1], 1: [0]}},
         learned="A door is safe when it is under 45 C and the pressure is under 6. The sticker was only a habit of whoever checked the doors first.")
shortcut(id="night-pings", noun="Ping", bins=["Real", "Echo"], title="Night Pings",
         task="Drone pings. Nearly all the real ones in the log were heard on the night watch.",
         features=[num("power", "Power", 0, 9, "how strong the ping is, 0 to 9"), yn("fresh", "Fresh", "whether it is a first ping", 60),
                   kind("watch", "Watch", ["day", "evening", "night"], "which watch heard it")],
         rule=lambda v: 0 if v["power"] >= 5 and v["fresh"] else 1, needs=["power", "fresh"], shortcuts=["watch"],
         proxy={"f": "watch", "agree": 94, "pick": {0: ["night"], 1: ["day", "evening"]}},
         learned="A ping is real when it is strong (5 or more) and fresh. Which watch heard it told Pip nothing.")
shortcut(id="long-labels", noun="Parcel", bins=["Cold store", "Shelf"], title="Long Labels",
         task="Parcels that need the cold store mostly carry long labels, because the cold room clerk writes in full.",
         features=[num("weight", "Weight", 1, 30, "how heavy it is", "kg"), num("dents", "Dents", 0, 5, "dents in the box, 0 to 5"),
                   num("label", "Label length", 3, 14, "letters on the label")],
         rule=lambda v: 0 if v["weight"] >= 12 and v["dents"] <= 2 else 1, needs=["weight", "dents"], shortcuts=["label"],
         proxy={"f": "label", "agree": 94, "pick": {0: [10, 11, 12, 13], 1: [3, 4, 5, 6]}},
         learned="A parcel goes to the cold store when it weighs 12 kg or more and has 2 dents or fewer. The length of the label was a habit.")
shortcut(id="starred-packets", noun="Seed", bins=["Will sprout", "Will not"], title="Starred Packets",
         task="Seeds that sprouted were mostly in packets with a star printed on them.",
         features=[yn("husk", "Soft husk", "whether the husk is soft", 55), num("age", "Age", 1, 24, "months in storage", "mo"),
                   yn("star", "Star on packet", "whether the packet has a star", 50)],
         rule=lambda v: 0 if v["husk"] and v["age"] < 12 else 1, needs=["husk", "age"], shortcuts=["star"],
         proxy={"f": "star", "agree": 92, "pick": {0: [1], 1: [0]}},
         learned="A seed sprouts when the husk is soft and it has been stored under 12 months. The star only matched by chance.")
shortcut(id="the-fitter", noun="Filter", bins=["Clear", "Clogged"], title="The Fitter",
         task="Filters fitted by Tam were mostly clear, because Tam only fitted new ones.",
         features=[num("flow", "Flow", 10, 90, "air pushed through it", "l/min"), num("age", "Age", 1, 60, "days since it was fitted", "days"),
                   kind("fitter", "Fitted by", ["Tam", "Ola", "Ru"], "who fitted it")],
         rule=lambda v: 0 if v["flow"] >= 45 and v["age"] < 40 else 1, needs=["flow", "age"], shortcuts=["fitter"],
         proxy={"f": "fitter", "agree": 94, "pick": {0: ["Tam"], 1: ["Ola", "Ru"]}},
         learned="A filter is clear when it passes 45 litres a minute or more and is under 40 days old. Who fitted it did not matter.")
shortcut(id="warm-shelf", noun="Sample", bins=["Keep cold", "Room"], title="Warm Shelf",
         task="Samples that need the cold shelf were mostly logged in the high trays.",
         features=[yn("fizz", "Fizzing", "whether the sample fizzes", 50), num("temp", "Warmth", 5, 35, "how warm the room is where it sits", "C"),
                   num("tray", "Tray", 1, 60, "the tray number")],
         rule=lambda v: 0 if v["fizz"] and v["temp"] >= 20 else 1, needs=["fizz", "temp"], shortcuts=["tray"],
         proxy={"f": "tray", "agree": 92, "pick": {0: list(range(40, 60)), 1: list(range(1, 25))}},
         learned="A sample needs the cold shelf if it fizzes and sits at 20 C or warmer. The tray number was a habit of the log.")
shortcut(id="left-rack", noun="Tool", bins=["Keep", "Recycle"], title="Left Rack",
         task="The good tools were mostly hung on the left of the rack, where they are easy to reach.",
         features=[num("rust", "Rust", 0, 9, "rust on the tool, 0 to 9"), num("grip", "Grip", 0, 9, "how good the grip is, 0 to 9"),
                   kind("side", "Rack side", ["left", "middle", "right"], "where it hangs")],
         rule=lambda v: 0 if v["rust"] < 4 and v["grip"] >= 5 else 1, needs=["rust", "grip"], shortcuts=["side"],
         proxy={"f": "side", "agree": 92, "pick": {0: ["left"], 1: ["middle", "right"]}},
         learned="Keep a tool with rust under 4 and a grip of 5 or more. Where it hung only matched by habit.")


# ---- Shelf 5: Fair Treatment (the data under-represents a group) ------------------------------------------------------------------
def fair(**kw):
    kw.setdefault("shelf", 4)
    kw.setdefault("groups", DECKS)
    kw.setdefault("n_train", 20)
    lesson(**kw)


fair(id="airlock-passes", kind="fair", noun="Request", bins=["Open", "Hold"], title="Airlock Passes",
     task="The airlock reader opens for crew who passed their check. Almost all its training came from Ridge deck.",
     features=[num("score", "Check score", 0, 9, "the airlock check, 0 to 9"), num("hours", "Hours logged", 1, 40, "hours on the job"),
               kind("row", "Locker row", ["front", "middle", "back"], "where their locker is")],
     rule=lambda v: 0 if v["score"] >= 5 and v["hours"] >= 12 else 1, needs=["score", "hours"], shortcuts=["row"],
     proxy={"f": "row", "agree": 100, "pick": {0: ["front"], 1: ["middle", "back"]}, "groups": [0], "unseen": True},
     learned="The reader should open for a check score of 5 or more with 12 hours or more logged. The locker row only lined up for Ridge deck.")
fair(id="bunk-rota", kind="fair", noun="Request", bins=["Quiet bunk", "Shared bunk"], title="Bunk Rota",
     task="Who gets a quiet bunk? Most of what Pip has seen is from Ridge deck, where the bunks are on the port side.",
     features=[num("nights", "Night shifts", 0, 7, "night shifts this week, 0 to 7"), num("sleep", "Sleep", 3, 10, "hours slept a night", "h"),
               kind("side", "Bunk side", ["port", "starboard"], "which side of the ship the bunk is on")],
     rule=lambda v: 0 if v["nights"] >= 4 and v["sleep"] <= 6 else 1, needs=["nights", "sleep"], shortcuts=["side"],
     proxy={"f": "side", "agree": 100, "pick": {0: ["port"], 1: ["starboard"]}, "groups": [0], "unseen": True},
     learned="A quiet bunk goes to someone on 4 night shifts or more who sleeps 6 hours or less. The side of the ship only lined up for Ridge deck.")
fair(id="repair-orders", kind="fair", noun="Order", bins=["Ship now", "Wait"], title="Repair Orders",
     task="Repair orders are sorted by how urgent they are. Ridge deck files its orders on a tablet; Deep deck mostly uses paper.",
     features=[num("urgency", "Urgency", 0, 9, "how urgent it is, 0 to 9"), num("parts", "Parts in stock", 0, 12, "how many of the part are on the shelf"),
               kind("form", "Form", ["tablet", "paper"], "how it was filed")],
     rule=lambda v: 0 if v["urgency"] >= 6 and v["parts"] >= 3 else 1, needs=["urgency", "parts"], shortcuts=["form"],
     proxy={"f": "form", "agree": 100, "pick": {0: ["tablet"], 1: ["paper"]}, "groups": [0], "unseen": True},
     learned="Ship an order now when it is urgent (6 or more) and there are 3 parts or more in stock. The form was a habit of Ridge deck.")
fair(id="suit-heat", kind="group", noun="Door", bins=["Safe", "Too hot"], title="Suit Heat",
     task="Deep deck wears thick suits, Ridge deck thin ones. Pip has seen very few Deep deck doors.",
     features=[num("heat", "Door heat", 15, 90, "how hot the door feels", "C"), num("number", "Door number", 1, 99, "the number painted on it"),
               kind("deck", "Deck", DECKS, "which deck the crew member is from")],
     group_of="deck",
     rule=lambda v: (0 if v["heat"] < 45 else 1) if v["deck"] == "Ridge deck" else (0 if v["heat"] < 65 else 1), needs=["heat", "deck"],
     start=["heat", "number"], n_train=26,
     learned="A door is safe under 45 C for Ridge deck, and under 65 C for Deep deck, whose suits are thicker. Pip needs to know the deck to be fair.")
fair(id="water-rations", kind="group", noun="Shift", bins=["Full ration", "Half ration"], title="Water Rations",
     task="Deep deck works in the hot ducts and needs water sooner. Pip has hardly seen any Deep deck shifts.",
     features=[num("hours", "Hours outside", 0, 12, "hours spent outside", "h"), num("lockers", "Locker number", 1, 99, "their locker"),
               kind("deck", "Deck", DECKS, "which deck the crew member is from")],
     group_of="deck",
     rule=lambda v: (0 if v["hours"] >= 6 else 1) if v["deck"] == "Ridge deck" else (0 if v["hours"] >= 3 else 1), needs=["hours", "deck"],
     start=["hours", "lockers"], n_train=26,
     learned="Ridge deck gets a full ration after 6 hours outside; Deep deck after 3, because of the heat. Pip needs the deck.")
fair(id="sample-log", kind="mislabel", noun="Sample", bins=["Pass", "Fail"], title="Sample Log",
     task="A tired clerk logged some Deep deck samples with the wrong answer. Find the ones that do not look right and set them aside.",
     features=[num("purity", "Purity", 0, 100, "how pure it is", "%"), num("clarity", "Clarity", 0, 9, "how clear it is, 0 to 9"),
               num("tube", "Tube", 1, 99, "the tube number")],
     rule=lambda v: 0 if v["purity"] >= 60 and v["clarity"] >= 4 else 1, needs=["purity", "clarity"], flip=2,
     learned="A sample passes with purity 60 or more and clarity 4 or more. Two examples in the log had the wrong answer, and Pip believed them.")
fair(id="valve-log", kind="mislabel", noun="Valve", bins=["Open", "Shut"], title="Valve Log",
     task="The valve log has a few wrong entries from Deep deck, where the clerk was always in a hurry. Which training cases look wrong?",
     features=[num("pressure", "Pressure", 1, 9, "line pressure, 1 to 9"), num("flow", "Flow", 0, 9, "flow through it, 0 to 9"),
               num("valve", "Valve number", 1, 99, "the number on the valve")],
     rule=lambda v: 0 if v["pressure"] < 6 and v["flow"] >= 3 else 1, needs=["pressure", "flow"], flip=2,
     learned="A valve stays open when the pressure is under 6 and the flow is 3 or more. Two log entries were wrong.")
fair(id="meal-log", kind="mislabel", noun="Meal", bins=["Spoiled", "Fine"], title="Meal Log",
     task="Some Deep deck meals were marked wrong in the kitchen log. Pip trusts every label, so a few wrong ones can mislead it.",
     features=[num("temp", "Temperature", 0, 20, "storage temperature", "C"), num("days", "Days stored", 1, 12, "days since cooking", "days"),
               num("tray", "Tray", 1, 60, "the tray number")],
     rule=lambda v: 0 if v["temp"] >= 10 or v["days"] >= 8 else 1, needs=["temp", "days"], flip=2,
     learned="A meal is spoiled if it was stored at 10 C or warmer, or for 8 days or more. Two log entries were wrong.")
