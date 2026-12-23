"""Shelf 1, Little Helpers: three wires, nothing broken but the wiring."""

from robot_kit import make

ROBOTS = (
    make("pip", "Pip", 2, 195, 0, "A tea-tray helper who has been carrying the same empty cup round and round.", "The cup is very clean now.",
         (("Hello", "wave-L"), ("Tea time", "turn-R"), ("Good night", "tilt-L")), "120"),
    make("button", "Button", 2, 30, 1, "A sewing-basket robot who lost track of which way 'come here' goes.", "Button came the long way round.",
         (("Hello", "wave-R"), ("Look", "tilt-R"), ("Come here", "step-L")), "201"),
    make("moth", "Moth", 2, 270, 2, "A night-lamp robot who sat by the window long after the last visitor.", "Moth still faces the door.",
         (("Look", "wink-L"), ("Sing", "flap-R"), ("Goodbye", "wave-L")), "021"),
    make("tansy", "Tansy", 2, 90, 3, "A greenhouse helper who dances when asked to stand still, and stands still when asked to dance.", "The tomatoes did not mind.",
         (("Dance", "step-R"), ("Hello", "wave-L"), ("Wait", "turn-L")), "210"),
    make("crumb", "Crumb", 2, 45, 0, "A bakery sweeper with a bent habit: every word lands on the wrong arm.", "Flour on everything, politely.",
         (("Fetch", "turn-R"), ("Quiet", "tilt-L"), ("Tea time", "wink-R")), "102"),
    make("wick", "Wick", 2, 0, 1, "A porch robot who was switched off in the middle of saying good night.", "Wick finishes its sentences now.",
         (("Come here", "step-L"), ("Good night", "wink-L"), ("Help", "flap-L")), "201"),
)
