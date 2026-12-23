"""Shelf 2, Four-Wire Folk: four cables, still nothing broken but the wiring."""

from robot_kit import make

ROBOTS = (
    make("bramble", "Bramble", 3, 130, 2, "A berry picker who keeps offering an empty basket to the hedge.", "The hedge has been very patient.",
         (("Hello", "wave-L"), ("Fetch", "step-R"), ("Look", "tilt-R"), ("Quiet", "wink-L")), "1302"),
    make("sprocket", "Sprocket", 3, 210, 1, "A clockmaker's runner who turns the wrong way whenever someone says goodbye.", "Sprocket is early for once.",
         (("Goodbye", "turn-L"), ("Morning", "wave-R"), ("Sing", "flap-L"), ("Wait", "step-L")), "2031"),
    make("juniper", "Juniper", 3, 160, 0, "A quiet gardener who waits each evening beside a chair that stays empty.", "Juniper moved the chair into the sun.",
         (("Home", "step-R"), ("Tea time", "tilt-L"), ("Good night", "wink-R"), ("Help", "turn-R")), "3210"),
    make("dumpling", "Dumpling", 3, 15, 3, "A round kitchen helper who nods its antenna to the soup instead of the cook.", "The soup did not answer.",
         (("Thank you", "flap-R"), ("Fetch", "wave-L"), ("Dance", "step-L"), ("Look", "tilt-R")), "1032"),
    make("nettle", "Nettle", 3, 75, 2, "A prickly little sentry who winks when it should stand still.", "Nettle denies ever winking.",
         (("Wait", "wink-L"), ("Come here", "step-R"), ("Morning", "wave-R"), ("Quiet", "turn-L")), "3021"),
    make("thimble", "Thimble", 3, 330, 1, "A tailor's helper who has been measuring the same sleeve since the shop closed.", "Thimble finally cut the thread.",
         (("Hello", "tilt-L"), ("Look", "wink-R"), ("Tea time", "wave-L"), ("Home", "flap-R")), "2301"),
)
