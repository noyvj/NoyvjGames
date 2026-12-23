"""Shelf 5, Chains: two robots wired in series. A command goes into the front half; the movement it makes feeds the back half."""

from robot_kit import make

ROBOTS = (
    make("ink-and-quill", "Ink & Quill", 2, 225, 0, "Two clerks who have shared one desk for years and crossed all their signals.", "They blame each other, warmly.",
         (("Hello", "wave-L"), ("Look", "tilt-R"), ("Sing", "flap-L")), "201", None,
         (("turn-R", "wink-L", "step-R"), "102")),
    make("salt-and-pepper", "Salt & Pepper", 2, 20, 1, "Kitchen twins who finish each other's movements, usually wrongly.", "Supper was on time.",
         (("Tea time", "wave-R"), ("Fetch", "step-L"), ("Quiet", "wink-R")), "120", {"mirror": 2},
         (("tilt-L", "turn-L", "flap-R"), "210")),
    make("dot-and-dash", "Dot & Dash", 2, 180, 2, "Signal robots from the old harbour, still sending messages to a ship that sailed.", "They sent one more, to you.",
         (("Morning", "wink-L"), ("Wait", "tilt-L"), ("Home", "turn-R")), "021", None,
         (("wave-L", "flap-L", "step-R"), "120", {"mirror": 0})),
    make("rain-and-shine", "Rain & Shine", 3, 265, 3, "Weather twins who open the umbrella on every sunny morning.", "Both of them are pretending it was planned.",
         (("Dance", "step-R"), ("Help", "turn-L"), ("Come here", "wave-L"), ("Look", "tilt-R")), "3021", {"mirror": 1},
         (("flap-L", "wink-R", "turn-L", "step-L"), "2310")),
    make("nut-and-bolt", "Nut & Bolt", 3, 65, 0, "A mechanic and a mechanic's apprentice who have each been blaming the other's wiring.",
         "They were both right.",
         (("Fetch", "wave-R"), ("Thank you", "wink-L"), ("Goodbye", "flap-R"), ("Sing", "turn-R")), "1302", None,
         (("tilt-L", "step-R", "wave-L", "wink-R"), "3012", {"mirror": 3})),
    make("echo-and-pebble", "Echo & Pebble", 3, 140, 1, "A small robot that repeats whatever the big one does, one beat too late and one arm too far.",
         "Echo finally went first.",
         (("Hello", "tilt-R"), ("Good night", "wave-L"), ("Play", "step-L"), ("Home", "turn-L")), "2031", {"mirror": 0},
         (("flap-R", "wink-L", "tilt-L", "turn-R"), "1230", {"mirror": 2})),
)
