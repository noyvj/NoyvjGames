"""The stories, events in the order they happened. (title, blurb, habit mixes, events per account, [(id, name, reward, events)])."""

CHAPTERS = [
    ("Short tales", "Five things happened. Every teller goes forwards.", [["true", "true", "first"], ["run", "true", "first"], ["true", "true", "run"]], 4, [
        ("a1", "The Loose Goat", "Goat tale", ["the goat slipped its rope", "Bram lost a boot", "the pie cooled on the sill", "rain came over the ridge", "the fiddler tuned up"]),
        ("a2", "The Borrowed Ladder", "Ladder tale", ["Tilly borrowed a ladder", "a crow took a spoon", "the well bucket stuck", "Marn painted the sign", "the lamp ran dry"]),
        ("a3", "Ferry Trouble", "Ferry tale", ["the ferry rope frayed", "a hat went in the river", "Fen caught a pike", "the bell rang twice", "soup was served late"]),
        ("a4", "Cheese on the Road", "Cheese tale", ["the cheese cart tipped", "a dog barked at nothing", "Juno mended a chair", "the baker burned a loaf", "snow began to fall"]),
        ("a5", "The Lost Button", "Button tale", ["Nan lost a silver button", "the chimney smoked", "a pedlar came by", "Odo won at draughts", "the cat found a warm spot"]),
    ]),
    ("Back to front", "Six things. Some tellers start at the wrong end.", [["true", "back", "ending"], ["back", "ending", "true"], ["run", "back", "ending"]], 4, [
        ("b1", "The Night of the Owl", "Owl tale", ["an owl got into the loft", "Hob dropped the kettle", "the shutters banged", "a stranger asked the way", "the dice went missing", "Ivy sang the old song"]),
        ("b2", "Market Day", "Market tale", ["the wool price fell", "Rook bought a goose", "an awning collapsed", "the mayor lost their hat", "a coin turned up in the loaf", "the stalls packed away"]),
        ("b3", "The Broken Cart", "Cart tale", ["the axle cracked on the hill", "apples rolled to the bridge", "Sorrel fetched rope", "a boy whistled for the ox", "the smith shut early", "lanterns were lit"]),
        ("b4", "The Painted Door", "Door tale", ["somebody painted the cellar door blue", "Hedda counted the mugs", "a letter arrived wet", "the bees swarmed", "Dell broke a string", "the fire was banked"]),
        ("b5", "The Heron Visit", "Heron tale", ["a heron stood in the yard", "the milk turned", "Pip hid under the table", "a traveller paid in thread", "the roof leaked", "everyone toasted the ferryman"]),
    ]),
    ("Muddled memories", "Seven things. Some tellers get something out of place.", [["true", "swap", "stray"], ["back", "swap", "stray"], ["true", "swap", "back", "stray"]], 5, [
        ("c1", "Shearing Supper", "Shearing tale", ["the last sheep was shorn", "a kettle boiled over", "Marn told the bear story", "the dog stole a sausage", "Tilly danced on the bench", "a candle blew out", "the moon came up orange"]),
        ("c2", "The Great Draught", "Draught tale", ["the back door blew open", "papers flew off the counter", "Fen chased the list", "the stew caught", "Bram laughed until they wheezed", "a shutter came off", "Hedda barred the door"]),
        ("c3", "Visitors from Upriver", "River tale", ["a barge tied up", "two strangers ordered broth", "one showed a map", "the other fell asleep", "Juno traded them a whistle", "they paid with salt", "the barge slipped away"]),
        ("c4", "The Missing Ladle", "Ladle tale", ["the big ladle vanished", "Odo searched the woodpile", "a child drew a map of the yard", "the pig looked guilty", "Ama turned out the cupboard", "the ladle was in the well", "cider was poured all round"]),
        ("c5", "The Wrong Parcel", "Parcel tale", ["the post came early", "Sorrel opened the wrong parcel", "a clockwork bird hopped out", "the bird went under the stairs", "the letter carrier returned", "everyone crawled about looking", "the bird sang from the rafters"]),
    ]),
    ("Long evenings", "Eight things, and somebody tells it backwards.", [["maybe", "maybe", "swap", "stray"], ["maybe", "maybe", "ending", "stray"], ["maybe", "maybe", "swap", "ending"]], 5, [
        ("d1", "The Mayor's Speech", "Speech tale", ["the mayor climbed on a crate", "the crate creaked", "a hen joined the crowd", "the speech went on", "somebody yawned loudly", "the crate gave way", "the hen laid an egg", "the mayor bought a round"]),
        ("d2", "The Flood Week", "Flood tale", ["the river rose to the step", "barrels were moved upstairs", "the cat rode a floating tray", "Rook rowed in for bread", "a fish was found in a boot", "the fiddle got damp", "the water dropped", "mud was swept for hours"]),
        ("d3", "The Night of Songs", "Song tale", ["Ivy began a ballad", "Hob joined in flat", "the windows rattled", "a neighbour banged the wall", "the song changed to a jig", "a stool broke", "the neighbour came to dance", "the last verse was forgotten"]),
        ("d4", "The Honey Affair", "Honey tale", ["a jar of honey was left open", "wasps found the window", "Pip flapped a towel", "the towel knocked over ink", "the ink reached the ledger", "Hedda said a word", "Dell copied the page again", "the honey was shared out"]),
        ("d5", "First Thaw", "Thaw tale", ["the icicles began to drip", "a slab of snow left the roof", "it buried the mounting block", "Fen dug with a skillet", "a lost mitten came to light", "the geese flew over", "somebody opened every window", "they all caught a chill"]),
    ]),
]
