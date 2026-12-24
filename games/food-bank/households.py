"""Food Bank -- the neighbours. Every name and every line is invented.

Twenty households (the diets and kitchens stay the same every week they come) and four volunteers make the Neighbours Book. A note grows with
the second and third week that household is fed (or that volunteer's week is covered)."""


def _house(hid, name, people, diets, cooker, fridge, line, notes):
    return {"id": hid, "name": name, "people": people, "diets": tuple(diets), "cooker": cooker, "fridge": fridge, "line": line, "notes": notes,
            "kind": "household"}


HOUSEHOLDS = (
    _house("okafor", "The Okafors", 3, (), True, True, "Chidi does the Sunday cooking now and is proud of it.", (
        "Chidi, Ngozi and their son Obi live above the launderette.", "Obi likes his packed lunch with the apple on top, never at the bottom.",
        "Chidi is teaching Obi to make rice that does not stick. It is going well.")),
    _house("haddad", "Mr. Haddad", 1, (), True, True, "Fixes radios for half the street and will not take money.", (
        "Mr. Haddad has a kettle that whistles a note he says is a B flat.", "He keeps a notebook of which radios he has mended, and for whom.",
        "He lent the pantry a radio so the sorting room has music.")),
    _house("nguyen", "The Nguyen family", 4, ("dairy",), True, True, "Four at the table, and Linh reads the labels for her brother.", (
        "Linh, Bao, their mum and their grandad share a two-bedroom flat.", "Linh reads every label aloud because dairy upsets Bao.",
        "Grandad grows spring onions in a window box and sends some back to the pantry.")),
    _house("rosa", "Rosa and Teo", 2, ("nut",), True, True, "Teo carries the nut-free list in his pocket.", (
        "Rosa works nights at the care home; Teo is seven.", "Teo has a nut allergy and likes to check the box himself, gently.",
        "Teo drew the pantry a picture of a carrot wearing a hat. It is on the wall.")),
    _house("kaur", "Mrs. Kaur", 1, ("vegetarian",), True, True, "Makes dal that the whole stairwell can smell.", (
        "Mrs. Kaur has lived on Larch Street for thirty-one years.", "She is vegetarian and very definite about which lentils are good.",
        "Her dal recipe is now taped inside the pantry cupboard door.")),
    _house("bello", "The Bellos", 5, ("halal",), True, True, "Five to feed, and Kemi helps carry the box up.", (
        "Funmi, Tunde and their three children keep a halal kitchen.", "Kemi, the eldest, carries boxes up three flights and counts the stairs.",
        "Funmi saves the empty tins for the school art cupboard.")),
    _house("june", "Sam and June", 2, (), False, False, "Living in a single room while the flat is repaired.", (
        "Sam and June are in a hostel room with a kettle and nothing else.", "June likes apples cut in quarters; Sam eats the whole core.",
        "They have a date for the flat. June has drawn where the fridge will go.")),
    _house("petrov", "The Petrovs", 4, ("gluten",), True, True, "Anya's coeliac, so the whole family checks twice.", (
        "Ilya, Oksana and the girls, Anya and Masha, live by the bus depot.", "Anya needs gluten-free food, and Masha likes to say so for her.",
        "Oksana brings a jar of pickles to the pantry each autumn. Nobody argues.")),
    _house("lindqvist", "Mr. Lindqvist", 1, (), True, True, "His teeth are old; soft food is easier.", (
        "Mr. Lindqvist is eighty-six and does the crossword in pen.", "Soup is his favourite day. He will tell you it is not a meal and then eat it all.",
        "He has started teaching a volunteer to do cryptic clues.")),
    _house("reyes", "The Reyes family", 3, (), True, True, "A new baby, and everyone is tired and happy.", (
        "Marisol, Dan and baby Inés moved in last spring.", "Inés has started solids and is unimpressed by peas.",
        "Marisol sends a photo of the first clean plate. Well, clean tray.")),
    _house("yusuf", "Yusuf and Layla", 2, ("halal",), True, False, "The fridge broke in the autumn; they manage.", (
        "Yusuf and Layla keep a halal kitchen with a two-ring stove.", "Their fridge is waiting on a part, so shelf food is kinder for now.",
        "Layla shares her spice tin with whoever on the landing needs it.")),
    _house("priya", "Priya", 1, ("vegetarian",), False, True, "A student with a fridge and no working cooker.", (
        "Priya is finishing a nursing degree and reads at the bus stop.", "The cooker in her shared house has been broken since August.",
        "Priya passed her exam and came to say so, with flowers from the market.")),
    _house("whitaker", "The Whitakers", 4, ("nut",), True, True, "Two teenagers who could eat a horse, though they will not be asked to.", (
        "Carol, Jake and the twins, Ollie and Pip, live in the end terrace.", "Pip has a nut allergy and a very loud opinion about jam.",
        "Ollie now does a shift on the sorting table on Saturdays.")),
    _house("dana", "Dana", 1, ("dairy",), False, False, "Sleeping on a friend's sofa this month.", (
        "Dana has one bag, one mug and a good sense of humour.", "No cooker and no fridge for now, and no dairy either.",
        "Dana starts a job at the garden centre next month and says so twice.")),
    _house("moreau", "The Moreaus", 3, ("gluten", "dairy"), True, True, "Label readers, all three of them.", (
        "Claire, Sofiane and little Noor share a ground-floor flat.", "Noor cannot have gluten or dairy and calls her box the good box.",
        "Sofiane found a soup Noor likes. It is the only soup in the world.")),
    _house("jin", "Jin and Hana", 2, ("vegetarian",), True, True, "Two sisters with one very small kitchen.", (
        "Jin and Hana run a repair stall at the Saturday market.", "Hana does the cooking, Jin does the washing up and complains.",
        "They fixed the pantry's kettle and would not take a thank you.")),
    _house("ada", "Ada and Kwame", 2, (), True, True, "A grandmother and a grandson who is always hungry.", (
        "Ada looks after her grandson Kwame while his mum is away for work.", "Kwame is ten and wants lunch things with no crusts.",
        "Ada knits. Three volunteers now have scarves whether they asked or not.")),
    _house("santos", "The Santos family", 5, (), True, True, "Grandparents, parents and a baby under one roof.", (
        "Five generations of stories and one very small freezer.", "Little Bia is on solids; her grandfather insists on mashing everything.",
        "The Santos family bring the pantry empty boxes, flattened and tied.")),
    _house("marek", "Marek", 1, (), True, False, "A long-haul driver off the road for a while.", (
        "Marek has a camping stove and a lot of opinions about tinned soup.", "His fridge is in storage along with most of his things.",
        "Marek drove a van load of donations over on his own day off.")),
    _house("abara", "The Abaras", 4, ("nut",), True, True, "Twins who must never be given the same thing twice.", (
        "Ify, Emeka and the twins Zara and Zion live by the park.", "Zion has a nut allergy, so the twins check for each other.",
        "Zara wrote a thank-you note and then made Zion sign it too.")),
)

VOLUNTEERS = (
    {"id": "nell", "name": "Nell", "kind": "volunteer", "role": "drives the van", "notes": (
        "Nell drives the pantry van, which is older than two of the volunteers.", "She knows which doorbells work and which want a knock.",
        "Nell is saving up for a new wiper. Just the one.")},
    {"id": "omar", "name": "Omar", "kind": "volunteer", "role": "runs the corner shop", "notes": (
        "Omar sells the pantry fresh food at what it cost him.", "He puts aside the bent tins because bent tins are still tins.",
        "Omar taught the volunteers to read a best-before date without panic.")},
    {"id": "bea", "name": "Bea", "kind": "volunteer", "role": "sorts the donations", "notes": (
        "Bea sorts donations with a marker pen and very fast hands.", "Her shelves are in date order, then alphabetical, then by mood.",
        "Bea has been here since the pantry was one table in a church hall.")},
    {"id": "kofi", "name": "Kofi", "kind": "volunteer", "role": "runs the collect desk", "notes": (
        "Kofi runs the collect desk and makes tea for anyone who waits.", "He remembers who takes sugar without asking twice.",
        "Kofi started as someone who collected a box. Now he hands them out.")},
)

BY_ID = {h["id"]: h for h in HOUSEHOLDS}
PEOPLE = HOUSEHOLDS + VOLUNTEERS            # the 24 entries of the Neighbours Book, in book order
NOTE_AT = (1, 2, 3)                         # weeks needed for the first, second and third note
