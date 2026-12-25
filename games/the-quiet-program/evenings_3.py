"""Chapter 3 of The Quiet Program: six Evenings (drawn by tools/make_evenings.py; hand edits are fine, tests re-prove them)."""

EVENINGS = [
    {
        "id": "c3e1", "name": "First flicker", "at": "ct", "hold": 2, "beats": 4, "par": 5,
        "links": [
            ("hm", "sd", "open"), ("hm", "ct", "open"), ("sd", "yw", "flaky"), ("sd", "pl", "flaky"), ("sd", "ct", "open"),
            ("ct", "pl", "open"), ("yw", "ql", "open"), ("pl", "ql", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "ql", "to": ["hm"], "text": "a lighthouse bulb order"},
            {"id": "B", "from": "hm", "to": ["yw"], "by": 3, "text": "a poem"},
        ],
        "hello": "Some lines flicker now. They answer on odd beats and sulk on even ones.",
        "thanks": "You timed the flicker. I could never quite do that.",
        "ref": [
            ["s:A:ql>pl", "s:B:hm>sd"],
            ["s:A:pl>ct"],
            ["s:A:ct>hm", "s:B:sd>yw"],
        ],
    },
    {
        "id": "c3e2", "name": "Saying it twice", "at": "br", "hold": 2, "beats": 4, "par": 5,
        "faults": ["echo"],
        "links": [
            ("ct", "pl", "flaky"), ("ct", "br", "open"), ("pl", "ts", "flaky"), ("br", "ts", "open"), ("ts", "fw", "open"),
            ("fw", "cb", "flaky"),
        ],
        "msgs": [
            {"id": "A", "from": "ct", "to": ["fw"], "text": "a doctor's appointment"},
            {"id": "B", "from": "pl", "to": ["br"], "by": 2, "text": "a drawing of a boat"},
        ],
        "hello": "When I use a flickering line I get nervous and say it again. That takes up room.",
        "thanks": "You left room for my nerves. Thank you.",
        "ref": [
            ["s:A:ct>br", "s:B:pl>ct"],
            ["s:B:ct>br"],
            ["s:A:br>ts"],
            ["s:A:ts>fw"],
        ],
    },
    {
        "id": "c3e3", "name": "Odd beats", "at": "ts", "hold": 2, "beats": 9, "par": 9,
        "faults": ["echo"],
        "links": [
            ("sd", "pl", "flaky"), ("sd", "ct", "down"), ("ct", "pl", "open"), ("pl", "ts", "open"), ("ts", "fw", "flaky"),
            ("fw", "hl", "open"), ("hl", "lp", "flaky"),
        ],
        "msgs": [
            {"id": "A", "from": "sd", "to": ["fw"], "text": "a train time"},
            {"id": "B", "from": "hl", "to": ["sd"], "text": "a knitting pattern"},
            {"id": "C", "from": "fw", "to": ["pl"], "by": 2, "text": "a birthday song"},
        ],
        "hello": "I count beats on my lamps. One, two. The flicker likes one and three.",
        "thanks": "One, three, and done. Very tidy.",
        "ref": [
            ["s:B:hl>fw", "s:C:fw>ts"],
            ["s:C:ts>pl"],
            ["s:A:sd>pl", "s:B:fw>ts"],
            [],
            ["s:A:pl>ts"],
            ["s:B:ts>pl"],
            ["s:A:ts>fw", "s:B:pl>sd"],
        ],
    },
    {
        "id": "c3e4", "name": "Two harbours", "at": "os", "hold": 2, "beats": 8, "par": 9,
        "faults": ["echo"],
        "links": [
            ("pl", "ts", "flaky"), ("br", "ts", "flaky"), ("br", "os", "open"), ("ts", "os", "down"), ("ml", "cb", "open"),
            ("os", "hl", "open"), ("cb", "hl", "open"), ("cb", "lp", "flaky"), ("hl", "lp", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "br", "to": ["lp", "hl"], "text": "a storm warning for two harbours"},
            {"id": "B", "from": "ts", "to": ["hl"], "text": "a rope order"},
            {"id": "C", "from": "os", "to": ["ml"], "by": 3, "text": "a hello"},
        ],
        "hello": "A letter for two harbours, and the lines between them are tired.",
        "thanks": "Both harbours. I could hear them both answer.",
        "ref": [
            ["s:A:br>os", "s:C:os>hl"],
            ["s:A:os>hl", "s:C:hl>cb"],
            ["s:B:ts>br", "s:C:cb>ml"],
            ["s:A:hl>lp"],
            ["s:B:br>os"],
            ["s:B:os>hl"],
        ],
    },
    {
        "id": "c3e5", "name": "Nervous night", "at": "ql", "hold": 3, "beats": 6, "par": 8,
        "faults": ["echo", "shy"],
        "links": [
            ("sd", "yw", "down"), ("sd", "pl", "flaky"), ("yw", "ql", "open"), ("yw", "ml", "flaky"), ("pl", "ql", "flaky"),
            ("ql", "ml", "open"), ("ql", "fw", "open"), ("fw", "hl", "open"), ("os", "hl", "flaky"),
        ],
        "msgs": [
            {"id": "A", "from": "pl", "to": ["os"], "text": "a bedtime story, part one"},
            {"id": "B", "from": "sd", "to": ["ql"], "text": "a bedtime story, part two"},
            {"id": "C", "from": "fw", "to": ["ml"], "by": 2, "text": "a request for more"},
        ],
        "hello": "Flickers everywhere. I am trying to be calm. I am mostly calm.",
        "thanks": "I was calm by the end. Your doing.",
        "ref": [
            ["s:A:pl>ql", "s:B:sd>pl", "s:C:fw>ql"],
            ["s:C:ql>ml"],
            ["s:A:ql>fw", "s:B:pl>ql"],
            ["s:A:fw>hl"],
            ["s:A:hl>os"],
        ],
    },
    {
        "id": "c3e6", "name": "The long flicker", "at": "cb", "hold": 3, "beats": 8, "par": 11,
        "faults": ["echo"],
        "links": [
            ("ct", "pl", "open"), ("ct", "br", "open"), ("pl", "ql", "open"), ("pl", "ts", "open"), ("br", "ts", "flaky"),
            ("br", "os", "flaky"), ("ql", "ts", "open"), ("ql", "fw", "flaky"), ("ts", "fw", "down"), ("ts", "os", "flaky"),
            ("fw", "cb", "open"), ("cb", "lp", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "ql", "to": ["lp"], "text": "an orchard report"},
            {"id": "B", "from": "ql", "to": ["cb"], "text": "a teacher's note"},
            {"id": "C", "from": "ct", "to": ["fw"], "by": 5, "text": "a borrowed ladder"},
            {"id": "D", "from": "br", "to": ["fw"], "by": 3, "text": "a recipe, again"},
        ],
        "hello": "Four letters and a very shaky sky. Take your time. There is no hurry but mine.",
        "thanks": "Four out of four. I want to remember tonight.",
        "ref": [
            ["s:A:ql>fw", "s:C:ct>pl", "s:D:br>ts"],
            ["s:D:ts>ql"],
            ["s:A:fw>cb", "s:C:pl>ql", "s:D:ql>fw"],
            ["s:A:cb>lp"],
            ["s:C:ql>fw"],
            [],
            ["s:B:ql>fw"],
            ["s:B:fw>cb"],
        ],
    },
]
