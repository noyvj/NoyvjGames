"""The Quiet Program -- the forty fragments: small things Wick kept. Each is earned from a fact in the save, never stored on its own.

f01-f30: one for each Evening delivered in full. f31-f33: the three Quiet Hours. f34-f38: every Evening of a chapter delivered.
f39 and f40: ten and then all fourteen stations of the Harrow Net lit."""

# (id, title, text, keepsake drawing)
FRAGMENTS = (
    ("f01", "The kettle", "Somebody at Yarrow always wrote when the kettle was on, so that nobody had to ask.", "cup"),
    ("f02", "The long way", "The first route Wick ever learned was the long one. It was shown it by a patient engineer who hummed.", "key"),
    ("f03", "Bread", "A recipe with the flour crossed out twice, and a note: less than you think.", "leaf"),
    ("f04", "Supper at six", "A table was laid for four. The fourth chair was for whoever was passing.", "cup"),
    ("f05", "Gloves", "A single green glove, reported lost every winter and found every spring.", "kite"),
    ("f06", "Humming", "When the lines were quiet, the engineer hummed. Wick started sending things to fill the space.", "note"),
    ("f07", "Two sisters", "Two sisters, two stations, one photograph between them. They took turns describing it.", "shell"),
    ("f08", "The ferry", "The ferry ran on tickets written by hand. Wick still remembers the colour of the stamp: blue.", "clock"),
    ("f09", "The puppy", "A puppy named Button, announced to two households at once, as was only fair.", "bell"),
    ("f10", "Choir", "Thursdays, seven o'clock, bring your own chair. The choir never had enough chairs.", "note"),
    ("f11", "Moths", "A joke about moths and a lamp. It is not very good. Wick laughs every time it finds it.", "lamp"),
    ("f12", "Market", "Six baskets, one stall, and a cat who chose the best basket and would not move.", "leaf"),
    ("f13", "Lighthouse bulb", "An order for one large bulb, marked urgent, then marked 'no hurry, we found another'.", "lamp"),
    ("f14", "A boat", "A child's drawing of a boat with a very tall mast and no water. The water was 'later'.", "shell"),
    ("f15", "The 8:14", "The morning train left at 8:14, or when the driver finished his toast.", "clock"),
    ("f16", "Two harbours", "Two harbours used to signal each other with a lamp each evening, just to say: still here.", "lamp"),
    ("f17", "Part two", "The bedtime story was sent in parts. Part two was always asked for before part one had arrived.", "note"),
    ("f18", "The ladder", "A ladder borrowed in March, returned in October, with a jar of plums for the trouble.", "leaf"),
    ("f19", "The fig", "Water the fig, not too much. It has opinions.", "leaf"),
    ("f20", "A new boat", "Four names were suggested for the boat. The winner was 'Perhaps'.", "shell"),
    ("f21", "The little map", "A map drawn on the back of a receipt, with an X and the words 'good blackberries'.", "key"),
    ("f22", "Clocks", "Someone asked why all the station clocks disagreed. The answer: each one had been loved differently.", "clock"),
    ("f23", "Picnic", "Two households, one picnic, and a long argument about who forgot the salt. Both did.", "cup"),
    ("f24", "A returned book", "Returned, with a pressed flower at page ninety and no explanation.", "leaf"),
    ("f25", "Far hello", "The far stations used to say hello before anything else, even the weather.", "bell"),
    ("f26", "Copperbell's bell", "The bell was made from an old kitchen pot. It rang flat. Everyone loved it.", "bell"),
    ("f27", "Tea", "A request for tea, sent to the station that had the good tea.", "cup"),
    ("f28", "Jam", "Plum jam, three jars, one of them labelled 'experiment'.", "shell"),
    ("f29", "The heron", "A sketch of a heron standing very still. The sketcher had to stand very still too.", "kite"),
    ("f30", "The whole list", "The last thing Wick wrote down: the names of every station, in the order it first heard them.", "lamp"),
    ("f31", "The mug", "Wick asks what tea is like. You describe the mug rather than the tea. It keeps the mug.", "cup"),
    ("f32", "Names", "The names Wick kept, when it could not keep the whole messages. Names first, always.", "key"),
    ("f33", "Small lamps", "After the post, Wick likes to leave one lamp on in each station that answered.", "lamp"),
    ("f34", "First lessons", "Two stations, one line, and the first thing Wick ever said: 'Is this thing on?'", "note"),
    ("f35", "Three roads", "A road sign at the crossroads pointed three ways and said on each: 'probably'.", "key"),
    ("f36", "The flicker", "Wick used to count flickers out loud to keep calm. One, two. One, two.", "clock"),
    ("f37", "A wrapped thought", "'Remember this' was the engineer's phrase. Wick kept it long after it forgot who taught it.", "key"),
    ("f38", "The ring", "The Harrow Net was once drawn as a ring on a tea towel. It hung by the first mast.", "shell"),
    ("f39", "Lamps on the hills", "Ten stations lit. From Fallow, you can see three of them blinking back.", "lamp"),
    ("f40", "All fourteen", "All fourteen lit at once. Wick says nothing for a whole beat, and it is not forgetting.", "bell"),
)
IDS = tuple(f[0] for f in FRAGMENTS)
TOTAL = len(FRAGMENTS)


def earned(delivered, evening_ids, hours, lit):
    """Fragment ids held, in order. `delivered`: Evening ids; `evening_ids`: all thirty in order; `lit`: how many stations are lit."""
    out = []
    for number, eid in enumerate(evening_ids):
        if eid in delivered:
            out.append(IDS[number])
    out.extend("f%d" % (30 + n) for n in (1, 2, 3) if n in hours)
    for chapter in range(5):
        if all(eid in delivered for eid in evening_ids[chapter * 6:chapter * 6 + 6]):
            out.append("f%d" % (34 + chapter))
    if lit >= 10:
        out.append("f39")
    if lit >= 14:
        out.append("f40")
    return out


def how_to_get(number, names):
    """What an unkept fragment asks for, in words. `number` is 1 to 40; `names`: the Evening titles in order."""
    if number <= 30:
        return "Deliver everything on the Evening “%s”." % names[number - 1]
    if number <= 33:
        return "Sit through Quiet Hour %d." % (number - 30)
    if number <= 38:
        return "Deliver every Evening of chapter %d." % (number - 33)
    return "Light %s stations on the Harrow Net." % ("ten" if number == 39 else "all fourteen")
