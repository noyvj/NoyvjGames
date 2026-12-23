"""Shelf 3, Inverters: one port swaps left and right. Fit the inverter into it."""

from robot_kit import make

ROBOTS = (
    make("marlow", "Marlow", 3, 205, 0, "A ferry helper who salutes with the wrong arm and has never noticed.", "Marlow's salute is now regulation.",
         (("Hello", "wave-L"), ("Goodbye", "turn-R"), ("Look", "tilt-L"), ("Home", "step-R")), "2130", {"mirror": 1}),
    make("fennel", "Fennel", 3, 100, 3, "A herb gatherer whose left is someone else's right.", "Fennel takes the long path less often.",
         (("Fetch", "step-L"), ("Thank you", "wink-L"), ("Sing", "flap-L"), ("Wait", "wave-R")), "3102", {"mirror": 0}),
    make("copper", "Copper", 4, 25, 2, "A lamp lighter who dims the wrong side of the hall.", "The hall is evenly lit again.",
         (("Good night", "wink-R"), ("Morning", "tilt-R"), ("Come here", "step-L"), ("Dance", "turn-L"), ("Help", "flap-R")), "40213", {"mirror": 2}),
    make("pudding", "Pudding", 3, 300, 1, "A nursery robot who rocks the cradle the wrong way, gently.", "Nobody woke up.",
         (("Quiet", "turn-L"), ("Home", "tilt-R"), ("Hello", "wink-L"), ("Tea time", "wave-R")), "1203", {"mirror": 3}),
    make("odette", "Odette", 4, 345, 0, "A music box dancer still practising a step for an audience of one.", "Odette took a small bow.",
         (("Dance", "step-R"), ("Sing", "flap-L"), ("Look", "tilt-L"), ("Thank you", "turn-R"), ("Goodbye", "wave-L")), "23410", {"mirror": 4}),
    make("rivet", "Rivet", 4, 55, 3, "A shipyard helper who was taught by a left-handed welder.", "Rivet kept the welder's habit of humming.",
         (("Fetch", "wave-R"), ("Wait", "wink-L"), ("Morning", "step-L"), ("Help", "turn-R"), ("Come here", "tilt-R")), "34021", {"mirror": 1}),
)
