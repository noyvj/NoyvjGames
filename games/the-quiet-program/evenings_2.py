"""Chapter 2 of The Quiet Program: six Evenings (drawn by tools/make_evenings.py; hand edits are fine, tests re-prove them)."""

EVENINGS = [
    {
        "id": "c2e1", "name": "Both sisters", "at": "sd", "hold": 2, "beats": 4, "par": 5,
        "links": [
            ("hm", "sd", "open"), ("hm", "ct", "open"), ("sd", "pl", "open"), ("sd", "ct", "open"), ("ct", "pl", "open"),
            ("pl", "ts", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "ts", "to": ["hm", "ct"], "text": "a photo caption for two sisters"},
            {"id": "B", "from": "sd", "to": ["ts"], "text": "a library reminder"},
        ],
        "hello": "This one is for two people in two places. I can make a second copy if you ask me plainly.",
        "thanks": "Two doors, one letter. I like those.",
        "ref": [
            ["s:A:ts>pl", "s:B:sd>pl"],
            ["s:A:pl>ct", "s:B:pl>ts"],
            ["s:A:ct>hm"],
        ],
    },
    {
        "id": "c2e2", "name": "The crossroads", "at": "ql", "hold": 2, "beats": 7, "par": 8,
        "links": [
            ("sd", "yw", "open"), ("yw", "ql", "down"), ("yw", "ml", "open"), ("ql", "ml", "open"), ("ql", "fw", "open"),
            ("ml", "cb", "open"), ("fw", "cb", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "yw", "to": ["cb"], "text": "a ferry ticket"},
            {"id": "B", "from": "fw", "to": ["ml"], "text": "a recipe for soup"},
            {"id": "C", "from": "sd", "to": ["fw"], "by": 4, "text": "a chess move"},
        ],
        "hello": "There are several roads tonight. I used to know all of them by heart.",
        "thanks": "You chose good roads. I will try to remember them.",
        "ref": [
            ["s:A:yw>ml", "s:C:sd>yw"],
            ["s:A:ml>cb", "s:C:yw>ml"],
            ["s:B:fw>ql", "s:C:ml>ql"],
            ["s:B:ql>ml", "s:C:ql>fw"],
        ],
    },
    {
        "id": "c2e3", "name": "Shared news", "at": "ts", "hold": 2, "beats": 7, "par": 6,
        "faults": ["shy"],
        "links": [
            ("ct", "br", "open"), ("br", "ts", "open"), ("br", "os", "open"), ("ts", "fw", "open"), ("ts", "os", "open"),
            ("fw", "hl", "open"), ("os", "hl", "down"),
        ],
        "msgs": [
            {"id": "A", "from": "ct", "to": ["os", "fw"], "text": "news of a new puppy"},
            {"id": "B", "from": "hl", "to": ["br"], "by": 3, "text": "a small apology"},
        ],
        "hello": "Good news for two places at once. Please don't let me wander off with it.",
        "thanks": "They will both hear it tonight. That matters, hearing it together.",
        "ref": [
            ["s:B:hl>fw"],
            ["s:B:fw>ts"],
            ["s:B:ts>br"],
            [],
            ["s:A:br>os"],
            ["s:A:os>ts"],
            ["s:A:ts>fw"],
        ],
    },
    {
        "id": "c2e4", "name": "Two broken roads", "at": "pl", "hold": 2, "beats": 6, "par": 9,
        "links": [
            ("sd", "yw", "open"), ("sd", "pl", "open"), ("sd", "ct", "open"), ("ct", "pl", "open"), ("yw", "ql", "open"),
            ("yw", "ml", "open"), ("pl", "ql", "down"), ("ql", "ml", "down"), ("ml", "cb", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "ct", "to": ["ml"], "text": "a choir timetable"},
            {"id": "B", "from": "cb", "to": ["pl"], "by": 4, "text": "a shopping list"},
            {"id": "C", "from": "yw", "to": ["pl"], "by": 2, "text": "a thank-you card"},
        ],
        "hello": "Two lines are silent now. I was fond of the eastern one.",
        "thanks": "We managed without it. Still, I will miss it a little.",
        "ref": [
            ["s:B:cb>ml", "s:C:yw>sd"],
            ["s:B:ml>yw", "s:C:sd>pl"],
            ["s:A:ct>sd", "s:B:yw>sd"],
            ["s:A:sd>yw", "s:B:sd>pl"],
            ["s:A:yw>ml"],
        ],
    },
    {
        "id": "c2e5", "name": "Busy Tansy", "at": "ml", "hold": 3, "beats": 7, "par": 8,
        "faults": ["shy"],
        "links": [
            ("sd", "yw", "open"), ("sd", "ct", "open"), ("yw", "ql", "down"), ("yw", "ml", "open"), ("ql", "ml", "open"),
            ("ql", "fw", "open"), ("ml", "cb", "open"), ("fw", "cb", "down"),
        ],
        "msgs": [
            {"id": "A", "from": "ml", "to": ["sd", "fw"], "text": "a gardening tip"},
            {"id": "B", "from": "fw", "to": ["ml"], "text": "a wedding date"},
            {"id": "C", "from": "yw", "to": ["ql"], "by": 2, "text": "a joke about moths"},
        ],
        "hello": "I have three hands tonight, or three of whatever I have. Let's use them well.",
        "thanks": "All delivered. My hands, or whatever, are empty. Lovely.",
        "ref": [
            ["s:B:fw>ql", "s:C:yw>ml"],
            ["s:C:ml>ql"],
            ["c:A:ml>yw", "s:B:ql>ml"],
            ["s:A:ml>ql"],
            [],
            ["s:A:ql>fw"],
        ],
    },
    {
        "id": "c2e6", "name": "Market night", "at": "fw", "hold": 3, "beats": 7, "par": 11,
        "links": [
            ("yw", "ql", "open"), ("yw", "ml", "open"), ("ql", "ml", "open"), ("ql", "ts", "open"), ("ql", "fw", "open"),
            ("ts", "fw", "open"), ("ml", "cb", "open"), ("fw", "cb", "down"), ("cb", "lp", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "lp", "to": ["ml", "yw"], "text": "a stall price"},
            {"id": "B", "from": "yw", "to": ["cb"], "text": "a call for baskets"},
            {"id": "C", "from": "yw", "to": ["lp"], "by": 4, "text": "a lost cat, found"},
            {"id": "D", "from": "lp", "to": ["yw"], "by": 3, "text": "a meeting time"},
        ],
        "hello": "It is market night. Everyone writes at once. I am glad you are here.",
        "thanks": "The whole market heard back. That is a good evening.",
        "ref": [
            ["s:B:yw>ml", "s:D:lp>cb"],
            ["s:A:lp>cb", "s:C:yw>ml", "s:D:cb>ml"],
            ["s:C:ml>cb", "s:D:ml>yw"],
            ["s:A:cb>ml", "s:C:cb>lp"],
            ["s:A:ml>yw", "s:B:ml>cb"],
        ],
    },
]
