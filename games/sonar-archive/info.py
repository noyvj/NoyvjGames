"""Sonar Archive -- the About panel's words."""

FRAMING = "A quiet survey of water nobody has listened to. Some of what answers is alive. Some of it used to be a ship. Nothing here will hurt you."
HOW = (
    "Contacts lie on a square chart. You see each one's outline, but not which way round it lies or where.",
    "Contacts never touch each other, not even at a corner. Instruments float in open water.",
    "A sounder (◎) says how many steps up, down, left or right it is to the nearest contact square.",
    "A line sweep says how many contact squares are in that row or column. A listening dish (◇) counts the 3 by 3 around itself.",
    "Mark squares Contact or Water. When your Contact marks are exactly right, the chart is filed.",
    "Every chart can be finished by reasoning from its instruments alone. You may also ping any square yourself; it only gives up the Silent star.",
)
PLEDGE = (
    "Nothing is timed and nothing is lost.",
    "No luck is needed: every chart is proved solvable by reasoning.",
    "Nothing attacks you and nothing jumps out.",
    "It is free, with no sound unless you switch it on.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How it works", "how": list(HOW), "pledge_heading": "Our promise", "pledge": list(PLEDGE)}
