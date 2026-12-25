"""Chapter 4 of The Quiet Program: six Evenings (drawn by tools/make_evenings.py; hand edits are fine, tests re-prove them)."""

EVENINGS = [
    {
        "id": "c4e1", "name": "I lose the first word", "at": "yw", "hold": 2, "beats": 5, "par": 7,
        "faults": ["forgets"],
        "links": [
            ("sd", "yw", "open"), ("yw", "ql", "open"), ("yw", "ml", "open"), ("ql", "ml", "open"), ("ql", "ts", "open"),
            ("ql", "fw", "open"), ("ts", "fw", "open"), ("ml", "cb", "down"), ("fw", "cb", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "yw", "to": ["fw"], "text": "a reminder to water the fig"},
            {"id": "B", "from": "yw", "to": ["cb"], "by": 3, "text": "a short love letter"},
        ],
        "hello": "Something new, I am afraid. I drop the first thing you say. Say “Remember this” first and I will hold on.",
        "thanks": "I held on. You showed me where.",
        "ref": [
            ["r", "s:B:yw>ql"],
            ["s:A:yw>ql", "s:B:ql>fw"],
            ["r", "s:B:fw>cb"],
            ["s:A:ql>fw"],
        ],
    },
    {
        "id": "c4e2", "name": "Holding on", "at": "ml", "hold": 3, "beats": 4, "par": 8,
        "faults": ["forgets"],
        "links": [
            ("hm", "sd", "open"), ("hm", "ct", "open"), ("sd", "yw", "open"), ("sd", "pl", "open"), ("sd", "ct", "open"),
            ("ct", "pl", "down"), ("yw", "ql", "open"), ("yw", "ml", "open"), ("pl", "ql", "open"), ("ql", "ml", "open"),
            ("ql", "fw", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "yw", "to": ["ct"], "text": "a fishing report"},
            {"id": "B", "from": "sd", "to": ["ql"], "text": "a name for a new boat"},
            {"id": "C", "from": "sd", "to": ["ql"], "by": 2, "text": "a sleepy message"},
        ],
        "hello": "I can keep a thought for two beats if you wrap it for me.",
        "thanks": "Two beats at a time. That is quite long, for me.",
        "ref": [
            ["r", "s:A:yw>sd", "s:C:sd>pl"],
            ["s:A:sd>ct", "s:B:sd>yw", "s:C:pl>ql"],
            ["r", "s:B:yw>ql"],
        ],
    },
    {
        "id": "c4e3", "name": "The line I look past", "at": "fw", "hold": 2, "beats": 6, "par": 10,
        "faults": ["ignores"], "ignored": "ts-fw",
        "links": [
            ("pl", "ql", "open"), ("pl", "ts", "open"), ("ql", "ml", "open"), ("ql", "ts", "open"), ("ql", "fw", "open"),
            ("ts", "fw", "open"), ("ts", "os", "down"), ("fw", "hl", "open"), ("os", "hl", "open"), ("hl", "lp", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "hl", "to": ["ts"], "text": "a parcel notice"},
            {"id": "B", "from": "os", "to": ["pl"], "text": "a seed packet note"},
            {"id": "C", "from": "ql", "to": ["lp"], "by": 3, "text": "a little map"},
        ],
        "hello": "There is a line I keep looking straight past. Nudge me and I will see it.",
        "thanks": "Oh, there it was. It was there the whole time.",
        "ref": [
            ["s:A:hl>fw", "s:C:ql>fw"],
            ["s:B:os>hl", "s:C:fw>hl"],
            ["s:B:hl>fw", "s:C:hl>lp"],
            ["s:B:fw>ql"],
            ["s:B:ql>pl"],
            ["n:ts-fw", "s:A:fw>ts"],
        ],
    },
    {
        "id": "c4e4", "name": "Two troubles", "at": "os", "hold": 3, "beats": 4, "par": 9,
        "faults": ["forgets", "ignores"], "ignored": "fw-hl",
        "links": [
            ("yw", "ql", "open"), ("pl", "ql", "open"), ("pl", "ts", "open"), ("br", "ts", "open"), ("br", "os", "down"),
            ("ql", "ts", "open"), ("ql", "fw", "open"), ("ts", "fw", "open"), ("ts", "os", "open"), ("fw", "hl", "open"),
            ("os", "hl", "open"), ("hl", "lp", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "fw", "to": ["lp"], "text": "a question about clocks"},
            {"id": "B", "from": "ts", "to": ["hl"], "text": "an answer about clocks"},
            {"id": "C", "from": "ql", "to": ["br"], "by": 2, "text": "a thank-you"},
        ],
        "hello": "I forget, and I look past things. I am sorry. You are very patient.",
        "thanks": "You do not seem to mind. I am trying not to mind either.",
        "ref": [
            ["r", "s:B:ts>os", "s:C:ql>ts"],
            ["n:fw-hl", "s:A:fw>hl", "s:C:ts>br"],
            ["r", "s:A:hl>lp", "s:B:os>hl"],
        ],
    },
    {
        "id": "c4e5", "name": "Forgetful and fidgety", "at": "hl", "hold": 3, "beats": 9, "par": 12,
        "faults": ["forgets", "shy"],
        "links": [
            ("ct", "pl", "open"), ("yw", "ml", "open"), ("pl", "ts", "open"), ("ts", "fw", "down"), ("ts", "os", "open"),
            ("ml", "cb", "open"), ("fw", "cb", "open"), ("fw", "hl", "open"), ("os", "hl", "open"), ("cb", "hl", "open"),
            ("cb", "lp", "open"), ("hl", "lp", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "os", "to": ["pl", "lp"], "text": "a picnic plan for two households"},
            {"id": "B", "from": "ct", "to": ["ts"], "text": "a kite for sale"},
            {"id": "C", "from": "pl", "to": ["cb"], "by": 4, "text": "a cough remedy"},
        ],
        "hello": "Tonight I forget, and I also cannot sit still. A fine pair.",
        "thanks": "Forgetful, fidgety and still we managed. I am rather pleased.",
        "ref": [
            ["r", "s:B:ct>pl", "s:C:pl>ts"],
            ["s:B:pl>ts", "s:C:ts>os"],
            ["r", "s:C:os>hl"],
            ["c:A:os>hl", "s:C:hl>cb"],
            [],
            [],
            ["r", "s:A:hl>lp"],
        ],
    },
    {
        "id": "c4e6", "name": "The long memory", "at": "cb", "hold": 3, "beats": 6, "par": 14,
        "faults": ["forgets", "ignores"], "ignored": "os-hl",
        "links": [
            ("hm", "sd", "open"), ("sd", "yw", "open"), ("yw", "ql", "open"), ("yw", "ml", "open"), ("br", "os", "open"),
            ("ql", "ml", "down"), ("ql", "fw", "open"), ("ml", "cb", "open"), ("fw", "cb", "open"), ("fw", "hl", "open"),
            ("os", "hl", "open"), ("cb", "hl", "open"), ("cb", "lp", "open"), ("hl", "lp", "open"),
        ],
        "msgs": [
            {"id": "A", "from": "fw", "to": ["os"], "text": "a school report"},
            {"id": "B", "from": "hl", "to": ["sd"], "text": "an old photograph"},
            {"id": "C", "from": "sd", "to": ["ml"], "by": 2, "text": "a returned book"},
            {"id": "D", "from": "yw", "to": ["fw"], "by": 2, "text": "a good luck"},
        ],
        "hello": "Four to send, and my memory is thin. Stay with me.",
        "thanks": "You stayed. All four are home.",
        "ref": [
            ["r", "s:C:sd>yw", "s:D:yw>ql"],
            ["s:B:hl>fw", "s:C:yw>ml", "s:D:ql>fw"],
            ["r", "s:A:fw>hl", "s:B:fw>ql"],
            ["n:os-hl", "s:A:hl>os", "s:B:ql>yw"],
            ["r", "s:B:yw>sd"],
        ],
    },
]
