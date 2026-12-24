"""Workbench jobs, sets 3 and 4 (Divider, Switches). See jobs_1.py for the shape."""


def _divider(top, bottom):
    return "0:battery:9;1:resistor:%d;2:resistor:%d;3:voltmeter|0a-1a,1b-2a,2b-0b,3a-1b,3b-0b" % (top, bottom)


def _reading(jid, name, brief, volts, tol, nudge, ref, near):
    return {"id": jid, "name": name, "brief": brief,
            "checks": (("value", "battery", "9", "9 V battery"), ("count", "resistor", 2),
                       ("series", ("resistor", "resistor"), "Two resistors are in series"),
                       ("across", "voltmeter", volts, tol, "Voltmeter reads about %g V" % volts)),
            "nudge": nudge, "ref": ref, "near": near}


BRIDGE = ("0:battery:9;1:resistor:%d;2:resistor:1000;3:resistor:1000;4:resistor:1000;5:voltmeter|"
          "0a-1a,1b-2a,2b-0b,0a-3a,3b-4a,4b-0b,5a-1b,5b-3b")

DIVIDER = (
    _reading("d1", "Half way", "With two resistors and a 9 V battery, make a voltmeter read half the battery.", 4.5, 0.05,
             "Two equal resistors share the voltage equally. The voltmeter goes across one of them.", _divider(1000, 1000),
             (_divider(1000, 2200), "0:battery:9;1:voltmeter|0a-1a,1b-0b")),
    _reading("d2", "One third", "Make the voltmeter read about 3 V from a 9 V battery.", 3.0, 0.1,
             "The voltmeter reads across the smaller resistor: it needs to be half the size of the other.", _divider(680, 330),
             (_divider(330, 680), _divider(1000, 1000))),
    _reading("d3", "Three quarters", "Make the voltmeter read about 6.75 V from a 9 V battery.", 6.75, 0.25,
             "Now the resistor under the voltmeter is about three times the other one.", _divider(1000, 3300),
             (_divider(3300, 1000), _divider(1000, 1000))),
    {"id": "d4", "name": "Half for the lamp", "brief": "A 9 V lamp on a 9 V battery, getting only about half of it, using a resistor.",
     "checks": (("value", "battery", "9", "9 V battery"), ("count", "resistor", 1), ("value", "lamp", 9, "9 V lamp"),
                ("across", "lamp", 4.5, 0.35, "About 4.5 V across the lamp"), ("calm",)),
     "nudge": "A lamp behaves like a 300 \u03a9 resistor. Choose a resistor near that and put it in line.",
     "ref": "0:battery:9;1:resistor:330;2:lamp:9|0a-1a,1b-2a,2b-0b",
     "near": ("0:battery:9;1:resistor:1000;2:lamp:9|0a-1a,1b-2a,2b-0b", "0:battery:9;1:resistor:330;2:lamp:9|0a-2a,2b-0b")},
    {"id": "d5", "name": "The dimmer", "brief": "A dial that dims a lamp: lit, but not at full brightness.",
     "checks": (("count", "pot", 1), ("level", "lamp", 1, 3, "The lamp is lit below full brightness"),
                ("dimmer", "Turning the dial changes the lamp"), ("calm",)),
     "nudge": "Current goes in at one end of the potentiometer and leaves by the middle pin.",
     "ref": "0:battery:9;1:pot:1000/5;2:lamp:9|0a-1a,1w-2a,2b-0b",
     "near": ("0:battery:9;1:pot:1000/5;2:lamp:9|0a-2a,2b-0b,0a-1a,1b-0b", "0:battery:9;1:pot:1000/0;2:lamp:9|0a-1a,1w-2a,2b-0b")},
    {"id": "d6", "name": "The balanced bridge", "brief": "Two dividers side by side and a voltmeter between their middles that reads nothing.",
     "checks": (("count", "resistor", 4), ("count", "voltmeter", 1), ("bridge", "A balanced bridge: the voltmeter reads 0 V")),
     "nudge": "Build the same divider twice, then join the two middle points with the voltmeter.",
     "ref": BRIDGE % 1000, "near": (BRIDGE % 2200,)},
)

SERIES_SWITCHES = "0:battery:9;1:switch;2:switch;3:lamp:9|0a-1a,1b-2a,2b-3a,3b-0b"
PARALLEL_SWITCHES = "0:battery:9;1:switch;2:switch;3:lamp:9|0a-1a,0a-2a,1b-3a,2b-3a,3b-0b"


def _truth(jid, name, brief, kind, table, words, nudge, ref, near, extra=()):
    return {"id": jid, "name": name, "brief": brief, "checks": extra + (("truth", kind, table, words), ("calm_all", "No setting overloads anything")),
            "nudge": nudge, "ref": ref, "near": near}


SWITCHES = (
    _truth("w1", "Both or nothing", "Two switches: the lamp lights only when both are closed.", "lamp", "0001", "Lit only with both switches closed",
           "One path with both switches in it.", SERIES_SWITCHES, (PARALLEL_SWITCHES,), (("count", "switch", 2),)),
    _truth("w2", "Either one", "Two switches: closing either one lights the lamp.", "lamp", "0111", "Lit when either switch is closed",
           "Two ways round to the lamp, one switch on each.", PARALLEL_SWITCHES, (SERIES_SWITCHES,), (("count", "switch", 2),)),
    {"id": "w3", "name": "Turn it up", "brief": "The lamp is always lit; closing the switch makes it brighter.",
     "checks": (("count", "switch", 1), ("brighter", "Lit both ways, brighter with the switch closed")),
     "nudge": "A switch wired across a resistor lets the current go round it.",
     "ref": "0:battery:9;1:resistor:330;2:lamp:9;3:switch|0a-1a,1b-2a,2b-0b,3a-1a,3b-1b",
     "near": ("0:battery:9;1:resistor:330;2:lamp:9;3:switch|0a-1a,1b-2a,2b-0b,3a-2a,3b-2b", "0:battery:9;2:lamp:9;3:switch|0a-3a,3b-2a,2b-0b")},
    _truth("w4", "Upside down", "The lamp is lit with the switch open and goes dark when you close it. No short circuits.", "lamp", "10",
           "Lit when open, dark when closed", "Let the switch give the current an easier way past the lamp, with a resistor before both.",
           "0:battery:9;1:resistor:330;2:lamp:9;3:switch|0a-1a,1b-2a,2b-0b,3a-2a,3b-2b",
           ("0:battery:9;2:lamp:9;3:switch|0a-2a,2b-0b,3a-2a,3b-2b", "0:battery:9;2:lamp:9;3:switch|0a-3a,3b-2a,2b-0b"),
           (("count", "switch", 1),)),
    _truth("w5", "The doorbell", "A push button that rings a buzzer-lamp only while it is held.", "buzzer", "01", "Buzzes only while the button is held",
           "It is the on and off circuit again, with a different button and a different bell.",
           "0:battery:9;1:button;2:buzzer|0a-1a,1b-2a,2b-0b",
           ("0:battery:9;1:switch;2:buzzer|0a-1a,1b-2a,2b-0b",), (("count", "button", 1),)),
    _truth("w6", "The master switch", "Three switches: one master must be closed, and then either of the other two lights the lamp.", "lamp",
           "00000111", "The master and at least one other", "One switch in the main path, then two side by side.",
           "0:battery:9;1:switch;2:switch;3:switch;4:lamp:9|0a-1a,1b-2a,1b-3a,2b-4a,3b-4a,4b-0b",
           ("0:battery:9;1:switch;2:switch;3:switch;4:lamp:9|0a-1a,1b-2a,2b-3a,3b-4a,4b-0b",), (("count", "switch", 3),)),
)
