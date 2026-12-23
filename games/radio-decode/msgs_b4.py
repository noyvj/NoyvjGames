"""Radio Decode, band 4: Cross Wires (rail fence, word reverse and two-step calls). The wiring is tangled and Wren finds the log of Marta, who kept the
post before. Original fiction written for this game. Layers are listed in the order they were put on; the player takes them off backwards."""

_RAIL = (("rail", {}),)
_REVERSE = (("reverse", {}),)

BAND = {
    "name": "Cross Wires",
    "blurb": "Damp in the wiring. The letters are all there, but not where they should be, and some calls are coded twice.",
    "positions": (15, 33, 51, 69, 87, 106, 124, 144, 164, 184),
    "messages": (
        {"id": "c01", "title": "Tangled", "layers": _RAIL,
         "plain": "The wires crossed in the damp and my words came out tangled.",
         "after": "An apology, in a way, for how it arrived."},
        {"id": "c02", "title": "Under the stairs", "layers": _REVERSE,
         "plain": "I found a box of old tapes under the stairs.",
         "after": "You can hear something like excitement."},
        {"id": "c03", "title": "Whose tapes", "layers": (("reverse", {}), ("hex", {})),
         "plain": "The tapes belong to the keeper before me.",
         "after": "Somebody sat where Wren sits, and talked into the same mast."},
        {"id": "c04", "title": "Marta's birds", "layers": _RAIL,
         "plain": "Marta wrote down every bird she saw. The puffin came first.",
         "after": "You write the bird in your notebook, in case."},
        {"id": "c05", "title": "Last note", "layers": (("shift", {"shift": 4}), ("bits", {})),
         "plain": "Marta's last note says, be kind to whoever answers.",
         "after": "Wren reads it twice. You only answered by listening, but that seems to count."},
        {"id": "c06", "title": "By lantern", "layers": _REVERSE,
         "plain": "I have been reading that log by lantern light.",
         "after": "You picture a small yellow window on a very dark ridge."},
        {"id": "c07", "title": "Ice and tea", "layers": (("shift", {"shift": 9}), ("rail", {})),
         "plain": "Marta was wrong about the ice, and right about the tea.",
         "after": "Wren sounds lighter than on any night so far."},
        {"id": "c08", "title": "Mended", "layers": _RAIL,
         "plain": "I fixed the crossed wires. The mast sounds like itself again.",
         "after": "The hum on the channel settles down."},
        {"id": "c09", "title": "First entry", "layers": _REVERSE,
         "plain": "I wrote my first bird in the log today. A wren, of course.",
         "after": "The log has a new keeper, and a new first page."},
        {"id": "c10", "title": "A card", "layers": (("mirror", {}), ("morse", {})),
         "plain": "A card says Marta got home. I think I will get home too.",
         "after": "Marta left in spring and was happy. Wren sends that last part twice."},
    ),
}
