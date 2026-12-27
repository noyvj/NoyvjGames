"""What the letters and journals say, with no DOM. Each thread (the bridge, the well, a child) goes through four stages that can only come in one
order. A paper mentions some threads at one stage each, so a paper that shows a thread further along was written later. A level's papers must
leave exactly one order that fits."""

STAGES = 4

# thread: (short name, [stage][two ways of saying it])
THREADS = {
    "bridge": ("the bridge", [
        ["We still wade the stream; there is no bridge yet.", "My boots are wet again, for nothing crosses the stream."],
        ["Two posts stand in the stream, waiting for planks.", "The bridge is still only two posts."],
        ["I crossed the new bridge today; the planks are pale and bare.", "The planks are laid and nobody need wade."],
        ["The bridge rail has been painted green at last.", "Green paint from the bridge rail came off on my sleeve."],
    ]),
    "well": ("the well", [
        ["We carry every drop from the stream, having no well.", "There is talk of a well, but no one has lifted a spade."],
        ["The digging for the well goes on; no water yet.", "The well hole is shoulder deep and dry."],
        ["The well gives water now, though it has no roof.", "I drew from the open well and fished out a leaf."],
        ["We drew water under the new well roof, dry in the rain.", "The little roof over the well keeps the leaves out."],
    ]),
    "child": ("Nell", [
        ["Nell is not yet born, and her mother rests often.", "We are all waiting for the baby, who will be Nell."],
        ["Baby Nell sleeps most of the day.", "Nell cannot yet sit up, but she knows my voice."],
        ["Nell has begun to walk and pulls at everything.", "I caught Nell marching off with the ladle."],
        ["Nell read the words on the door aloud to me.", "Nell wrote her own name, with one letter backwards."],
    ]),
    "dog": ("the dog", [
        ["A stray dog watches from the trees and will not come near.", "Something with four legs took the crusts we left out."],
        ["The stray took bread from my hand today.", "I have named the stray Burr, and he half answers."],
        ["Burr sleeps beside our stove now.", "Burr has decided the warm mat is his."],
        ["Burr is grey about the muzzle and slow on the stair.", "Old Burr needs lifting over the step."],
    ]),
    "orchard": ("the orchard", [
        ["We mean to plant apples on the south slope.", "I have paced out room for apple trees, and that is all."],
        ["The apple saplings are in, none thicker than my thumb.", "The new little apple trees are staked against the wind."],
        ["The apple trees flowered for the first time.", "White blossom all down the south slope."],
        ["We pressed cider from our own orchard.", "The loft smells of our own stored apples."],
    ]),
    "bell": ("the bell", [
        ["There is talk of a bell to call folk in from the fog.", "If we had a bell, the lost could find us."],
        ["The bell came up from the valley and sits on the floor.", "I stubbed my toe on the bell, which still has no frame."],
        ["The bell hangs in its frame and we have heard it ring.", "At dusk the bell was rung and two walkers came in."],
        ["The bell has a crack now and sounds flat.", "That cracked clank is what our bell says these days."],
    ]),
    "roof": ("the roof", [
        ["The cabin roof lets in more rain than it keeps out.", "Three pots on the floor to catch the drips."],
        ["Half the cabin roof is freshly shingled.", "The new shingles stop halfway, and so does the dry floor."],
        ["The whole new roof held through the storm.", "Not one drip last night, though it poured."],
        ["Moss has crept over the shingles we laid.", "I scraped green moss from our shingles."],
    ]),
    "ledger": ("the counts", [
        ["I scratch our counts on the wall, having no ledger.", "The wall by the door is all tally marks."],
        ["The pedlar sold me a ledger with clean pages.", "This is one of the first pages of the new ledger."],
        ["The ledger is half full.", "I write smaller now that half the ledger is gone."],
        ["I have begun a second ledger; the first is full.", "The first ledger is on the shelf, full to its cover."],
    ]),
}


def before(docs):
    """The pairs (a, b) the papers prove: a was written before b."""
    out = set()
    for a, first in enumerate(docs):
        for b, second in enumerate(docs):
            for thread, stage in first["marks"]:
                if any(t == thread and s > stage for t, s in second["marks"]):
                    out.add((a, b))
    return out


def orders(docs, limit=2):
    """Every reading order that agrees with all the details, at most `limit` of them."""
    pairs = before(docs)
    earlier = {i: {a for a, b in pairs if b == i} for i in range(len(docs))}
    out, done = [], []

    def place():
        if len(out) >= limit:
            return
        if len(done) == len(docs):
            out.append(list(done))
            return
        for i in range(len(docs)):
            if i not in done and earlier[i] <= set(done):
                done.append(i)
                place()
                done.pop()

    place()
    return out


def body(doc):
    return " ".join(THREADS[thread][1][stage][way] for (thread, stage), way in zip(doc["marks"], doc["ways"]))


def linking_thread(docs, first, second):
    """A thread that puts `first` before `second` directly, or None."""
    for thread, stage in docs[first]["marks"]:
        if any(t == thread and s > stage for t, s in docs[second]["marks"]):
            return thread
    return None
