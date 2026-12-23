"""Shelf 6, The Big Ones: six wires and every part. One port swaps left and right, one never fires, one fires twice."""

from robot_kit import make


def _faults(mirror, stuck, twice):
    return {"mirror": mirror, "stuck": stuck, "twice": twice}


ROBOTS = (
    make("atlas", "Atlas", 6, 215, 2, "A big quiet loader who holds up the roof of an empty warehouse out of habit.", "Atlas sat down at last.",
         (("Hello", "wave-L"), ("Fetch", "turn-R"), ("Look", "tilt-L"), ("Come here", "step-R"), ("Quiet", "wink-L"), ("Goodbye", "flap-R")),
         "350214", _faults(2, 4, 0)),
    make("marigold", "Marigold", 6, 38, 1, "A garden giant who waters the same pot twice and the rest never.", "The other pots are recovering.",
         (("Morning", "wave-R"), ("Sing", "turn-L"), ("Dance", "tilt-R"), ("Tea time", "step-L"), ("Play", "wink-R"), ("Home", "flap-L")),
         "521043", _faults(5, 0, 3)),
    make("old-gus", "Old Gus", 6, 95, 3, "The oldest robot in the lane, who nods off and then insists he was listening.", "Gus was listening.",
         (("Wait", "tilt-L"), ("Thank you", "wave-L"), ("Good night", "flap-L"), ("Help", "step-R"), ("Hello", "wink-R"), ("Look", "turn-R")),
         "240531", _faults(1, 3, 5)),
    make("vesper", "Vesper", 6, 300, 0, "An evening usher who still shows people to seats in a theatre that closed.", "Vesper showed you to yours.",
         (("Come here", "wink-L"), ("Goodbye", "tilt-R"), ("Fetch", "wave-R"), ("Quiet", "turn-L"), ("Morning", "flap-R"), ("Sing", "step-L")),
         "432105", _faults(3, 5, 1)),
    make("hollow", "Hollow", 6, 190, 2, "A tall robot with a tin chest who says nothing and keeps everyone's hats safe.", "Hollow gave you a hat.",
         (("Home", "turn-R"), ("Hello", "step-R"), ("Dance", "wink-L"), ("Look", "flap-L"), ("Wait", "wave-L"), ("Tea time", "tilt-L")),
         "105342", _faults(4, 2, 5)),
    make("lantern", "Lantern", 6, 50, 1, "The last robot on the list, who has been waiting by the window with the lamp on.", "Lantern turned the lamp down, not off.",
         (("Good night", "flap-R"), ("Play", "wink-R"), ("Help", "wave-R"), ("Thank you", "tilt-R"), ("Morning", "step-L"), ("Quiet", "turn-L")),
         "534201", _faults(0, 3, 4)),
)
