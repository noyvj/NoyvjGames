"""Workbench jobs, set 5 (Time: capacitors and Steps). See jobs_1.py for the shape."""

FILL = "0:battery:9;1:resistor:1000;2:capacitor:1000|0a-1a,1b-2a,2b-0b"
WAKE = "0:battery:9;1:resistor:1000;2:capacitor:1000;3:led:red;4:resistor:330|0a-1a,1b-2a,2b-0b,1b-3a,3b-4a,4b-0b"
GLOW = "0:battery:9;1:switch;2:capacitor:1000;3:led:red;4:resistor:1000|0a-1a,1b-2a,2b-0b,1b-3a,3b-4a,4b-0b"
LONG = "0:battery:9;1:switch;2:capacitor:1000;3:led:red;4:resistor:1000;5:capacitor:1000|0a-1a,1b-2a,2b-0b,1b-3a,3b-4a,4b-0b,5a-2a,5b-2b"
NO_CAP = "0:battery:9;1:switch;3:led:red;4:resistor:1000|0a-1a,1b-3a,3b-4a,4b-0b"
TANKS = "0:battery:9;1:resistor:1000;2:capacitor:1000;3:capacitor:1000|0a-1a,1b-2a,1b-3a,2b-0b,3b-0b"

TIME = (
    {"id": "t1", "name": "Fill it up", "brief": "Charge a capacitor through a resistor so it takes at least three Steps to reach 90%.",
     "checks": (("count", "capacitor", 1), ("count", "resistor", 1), ("charge_steps", 3, 30, "Takes 3 or more Steps to reach 90%")),
     "nudge": "The resistor is what makes it slow. A bigger one, or a bigger capacitor, is slower.",
     "ref": FILL, "near": ("0:battery:9;2:capacitor:1000|0a-2a,2b-0b", "0:battery:9;1:resistor:10;2:capacitor:100|0a-1a,1b-2a,2b-0b")},
    {"id": "t2", "name": "Slow to wake", "brief": "An LED that is dark at first and comes on after some Steps.",
     "checks": (("count", "capacitor", 1), ("at_step", 0, "led", False, "Dark before the first Step"),
                ("at_step", 12, "led", True, "Lit after 12 Steps")),
     "nudge": "Fill a capacitor through a resistor, and feed the LED from the capacitor.",
     "ref": WAKE, "near": ("0:battery:9;1:led:red;2:resistor:330;3:capacitor:1000|0a-1a,1b-2a,2b-0b,3a-0a,3b-0b", FILL)},
    {"id": "t3", "name": "Keep it glowing", "brief": "An LED that stays lit for a Step after the switch opens.",
     "checks": (("count", "switch", 1), ("count", "led", 1), ("after_open", 1, "led", True, "Still lit one Step after the switch opens")),
     "nudge": "Something has to hold charge on the LED's side of the switch.",
     "ref": GLOW, "near": (NO_CAP,)},
    {"id": "t4", "name": "Fade out", "brief": "An LED that glows on after the switch opens, and is dark fifteen Steps later.",
     "checks": (("count", "switch", 1), ("after_open", 1, "led", True, "Still lit one Step after opening"),
                ("after_open", 15, "led", False, "Dark fifteen Steps after opening")),
     "nudge": "A capacitor beside the LED empties through it, a little each Step.",
     "ref": GLOW, "near": (NO_CAP, "0:battery:9;1:switch;3:led:red;4:resistor:1000|0a-3a,3b-4a,4b-0b,0a-1a")},
    {"id": "t5", "name": "Long glow", "brief": "An LED that is still lit six Steps after the switch opens.",
     "checks": (("count", "switch", 1), ("after_open", 6, "led", True, "Still lit six Steps after opening")),
     "nudge": "More stored charge lasts longer: capacitors side by side add up.",
     "ref": LONG, "near": (GLOW, NO_CAP)},
    {"id": "t6", "name": "Two tanks", "brief": "Two capacitors filling together through one resistor, taking at least eight Steps to reach 90%.",
     "checks": (("count", "capacitor", 2), ("charge_steps", 8, 40, "Takes 8 or more Steps to reach 90%")),
     "nudge": "Side by side, two capacitors behave like one twice the size.",
     "ref": TANKS, "near": (FILL, "0:battery:9;2:capacitor:1000;3:capacitor:1000|0a-2a,0a-3a,2b-0b,3b-0b")},
)
