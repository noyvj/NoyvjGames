"""Shelf 4, Stuck Wires: one port never fires until the bypass is fitted. Some of these also swap left and right."""

from robot_kit import make

ROBOTS = (
    make("hazel", "Hazel", 4, 85, 2, "A library helper who fell silent halfway through shelving a book.", "Hazel finished the chapter.",
         (("Hello", "tilt-R"), ("Quiet", "wink-L"), ("Fetch", "step-R"), ("Wait", "turn-L")), "3201", {"stuck": 1}),
    make("smudge", "Smudge", 5, 240, 1, "An ink mixer with one arm that stopped listening years ago.", "Smudge got ink on everyone, happily.",
         (("Look", "wink-R"), ("Sing", "flap-L"), ("Morning", "wave-L"), ("Home", "step-L"), ("Dance", "turn-R")), "41032", {"stuck": 3}),
    make("kettle", "Kettle", 4, 10, 0, "A tea robot that hisses at the word goodbye and does nothing else.", "Kettle now waves the door open.",
         (("Goodbye", "wave-R"), ("Tea time", "tilt-L"), ("Thank you", "step-L"), ("Come here", "flap-R")), "2013", {"stuck": 2, "mirror": 0}),
    make("lumen", "Lumen", 5, 190, 3, "A lighthouse understudy who kept watch with one eye that would not move.", "Lumen can see the whole bay.",
         (("Look", "wink-L"), ("Good night", "turn-L"), ("Wait", "tilt-R"), ("Help", "wave-L"), ("Hello", "step-R")), "13420", {"stuck": 0}),
    make("barnaby", "Barnaby", 4, 40, 2, "An old porter who still carries the same suitcase, and waits by the step for its owner.",
         "Barnaby set the suitcase down.",
         (("Home", "step-L"), ("Fetch", "turn-R"), ("Morning", "wink-R"), ("Quiet", "tilt-L")), "1320", {"stuck": 3, "mirror": 1}),
    make("sorrel", "Sorrel", 5, 115, 1, "A weather watcher whose antenna froze mid-forecast.", "Sorrel predicts a calm afternoon.",
         (("Sing", "flap-R"), ("Dance", "wave-R"), ("Tea time", "turn-L"), ("Thank you", "step-R"), ("Wait", "tilt-L")), "24013",
         {"stuck": 1, "mirror": 4}),
)
