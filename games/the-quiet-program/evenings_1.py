"""Chapter 1 of The Quiet Program: six Evenings (drawn by tools/make_evenings.py; hand edits are fine, tests re-prove them)."""

EVENINGS = [
    {
        "id": "c1e1", "name": "Good evening", "at": "hm", "hold": 1, "beats": 3, "par": 2,
        "links": [
            ("hm", "sd", "open"), ("hm", "ct", "open"), ("sd", "yw", "open"), ("sd", "ct", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "hm", "to": ["yw"], "text": "a note that says the kettle is on"},
        ],
        "hello": "Oh. Somebody is on the line. Good evening. There is one note waiting, if you have a moment.",
        "thanks": "It arrived. I had forgotten how that feels. Thank you.",
        "ref": [
            ["s:A:hm>sd"],
            ["s:A:sd>yw"],
        ],
    },
    {
        "id": "c1e2", "name": "The silent line", "at": "sd", "hold": 1, "beats": 4, "par": 3,
        "links": [
            ("sd", "yw", "open"), ("sd", "pl", "open"), ("sd", "ct", "down"), ("ct", "pl", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "yw", "to": ["ct"], "text": "a birthday greeting"},
        ],
        "hello": "One of the lines has stopped answering. I keep trying it. You needn't.",
        "thanks": "The long way was the right way. Thank you for knowing.",
        "ref": [
            ["s:A:yw>sd"],
            ["s:A:sd>pl"],
            ["s:A:pl>ct"],
        ],
    },
    {
        "id": "c1e3", "name": "Two letters", "at": "ct", "hold": 2, "beats": 4, "par": 4,
        "links": [
            ("sd", "yw", "open"), ("sd", "ct", "open"), ("ct", "br", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "ct", "to": ["yw"], "text": "a bread recipe"},
            {"id": "B", "from": "ct", "to": ["yw"], "text": "a reply about the bread"},
        ],
        "hello": "Two tonight. I can hold two things if they are small. These are small.",
        "thanks": "Both. I counted twice to be sure.",
        "ref": [
            ["s:A:ct>sd"],
            ["s:A:sd>yw", "s:B:ct>sd"],
            ["s:B:sd>yw"],
        ],
    },
    {
        "id": "c1e4", "name": "Before supper", "at": "pl", "hold": 1, "beats": 6, "par": 5,
        "links": [
            ("pl", "ts", "open"), ("br", "ts", "open"), ("br", "os", "down"), ("ts", "os", "open"), ("os", "hl", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "pl", "to": ["os"], "text": "a supper invitation"},
            {"id": "B", "from": "br", "to": ["hl"], "by": 3, "text": "a seed order"},
        ],
        "hello": "One of these should arrive early. Somebody is waiting by the screen, I think.",
        "thanks": "In time. I expect they pretended they were not waiting.",
        "ref": [
            ["s:B:br>ts"],
            ["s:B:ts>os"],
            ["s:B:os>hl"],
            ["s:A:pl>ts"],
            ["s:A:ts>os"],
        ],
    },
    {
        "id": "c1e5", "name": "Three small things", "at": "yw", "hold": 2, "beats": 5, "par": 6,
        "links": [
            ("yw", "ql", "down"), ("yw", "ml", "open"), ("ql", "ml", "open"), ("ml", "cb", "open"), ("cb", "lp", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "ml", "to": ["lp"], "text": "a lost-glove notice"},
            {"id": "B", "from": "ql", "to": ["cb"], "text": "a tide table"},
            {"id": "C", "from": "ml", "to": ["lp"], "by": 2, "text": "a good night"},
        ],
        "hello": "Three notes. I wrote their names down so I would not lose them. Then I looked for the list.",
        "thanks": "All three. The list was in my own memory after all.",
        "ref": [
            ["s:B:ql>ml", "s:C:ml>cb"],
            ["s:A:ml>cb", "s:C:cb>lp"],
            ["s:A:cb>lp", "s:B:ml>cb"],
        ],
    },
    {
        "id": "c1e6", "name": "The quiet makes me fidget", "at": "br", "hold": 2, "beats": 4, "par": 4,
        "faults": ["shy"],
        "links": [
            ("ct", "br", "open"), ("br", "ts", "down"), ("br", "os", "open"), ("ts", "fw", "open"), ("ts", "os", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "br", "to": ["ts"], "text": "a weather note"},
            {"id": "B", "from": "ts", "to": ["ct"], "by": 3, "text": "a song request"},
        ],
        "hello": "I should warn you: when nothing is happening I send something anyway. It is a habit. A silly one.",
        "thanks": "You kept me busy. That was kind, and clever.",
        "ref": [
            ["s:A:br>os", "s:B:ts>os"],
            ["s:A:os>ts", "s:B:os>br"],
            [],
        ],
    },
]
