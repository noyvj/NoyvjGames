"""Fogwalk -- the About panel's words."""

FRAMING = ("Night has settled into a chain of valleys and nobody has kept the lamps. Walk out from the gate with a few lanterns, "
           "push the fog back a step at a time and write down what you find.")
HOW = (
    "The gate and every lantern light the 3 by 3 squares around them.",
    "Set a lantern only on open ground that stays lit without it. With none spare, your oldest unkept lantern comes to you.",
    "Lifting a lantern is free. Keep a lantern to stop it being moved.",
    "Ground you have lit stays on your map, even after it goes dark.",
    "Each landmark has a rule. Plain: light it. Tall: two lights on it. Wide: the whole 3 by 3 around it at once. Twin: both at once. "
    "Faint: keep it dark while two opposite sides are lit.",
    "A valley is catalogued when its four landmarks are. Charting every square and the Light step mark are extra.",
)
PLEDGE = (
    "Nothing is timed and nothing is lost.",
    "No luck is needed: nothing is random while you play, and you can never be stuck.",
    "Nothing hunts you and nothing jumps out.",
    "It is free, with no sound unless you switch it on.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How it works", "how": list(HOW), "pledge_heading": "Our promise", "pledge": list(PLEDGE)}
