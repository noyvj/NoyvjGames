"""Night Cameras -- chapter 1. Written by tools/make_cases.py from tools/stories.py; see world.py for the fields."""

CASES = (
    {
     "id": "c1n1",
     "name": "The Umbrella",
     "area": "lobby",
     "report": "The umbrella was on the cloakroom floor.",
     "key": [5],
     "paths": {
         "oskar": ["mail", "mail", "mail", "coat", "coat", "coat", "mail", "coat", "coat", "porch", "desk", "porch"],
         "bea": ["out", "porch", "out", "porch", "out", "porch", "out", "porch", "porch", "out", "porch", "desk"],
         "marta": ["hall", "kitchen", "hall", "office", "mail", "coat", "porch", "desk", "porch", "desk", "porch", "out"],
     },
     "events": [
         {"obj": "umbrella", "by": "oskar", "k": 9,
          "why": "Oskar set a heavy satchel on the stand to rest a shoulder, and the umbrella slid off its peg.",
          "remark": "\"Long round tonight. I only put the bag down for a second.\""},
     ],
    },
    {
     "id": "c1n2",
     "name": "The Front Door",
     "area": "lobby",
     "report": "The front door was open at six.",
     "key": [1],
     "paths": {
         "ivo": ["out", "porch", "out", "porch", "coat", "coat", "porch", "desk", "desk", "desk", "desk", "desk"],
         "marta": ["out", "porch", "porch", "desk", "desk", "desk", "desk", "desk", "porch", "coat", "mail", "mail"],
         "soot": ["office", "office", "hall", "hall", "kitchen", "kitchen", "hall", "office", "hall", "hall", "office", "mail"],
     },
     "events": [
         {"obj": "frontdoor", "by": "ivo", "k": 7,
          "why": "Ivo stepped out to check the street lamp and left the door on the latch to get back in.",
          "remark": "\"The lamp outside was flickering. I meant to shut it behind me.\""},
     ],
    },
    {
     "id": "c1n3",
     "name": "The Blue Mug",
     "area": "lobby",
     "report": "A mug had moved to the kitchen table.",
     "key": [7],
     "paths": {
         "marta": ["hall", "office", "hall", "hall", "hall", "hall", "kitchen", "hall", "kitchen", "hall", "hall", "office"],
         "nadia": ["kitchen", "hall", "hall", "office", "office", "office", "hall", "hall", "hall", "kitchen", "kitchen", "kitchen"],
         "oskar": ["porch", "desk", "porch", "out", "porch", "coat", "porch", "desk", "desk", "desk", "desk", "porch"],
     },
     "events": [
         {"obj": "mug", "by": "marta", "k": 7,
          "why": "Marta made tea late, then forgot it on the table and went back to the boxes.",
          "remark": "\"I do that every time. It was still warm when I remembered, which was tomorrow.\""},
     ],
    },
    {
     "id": "c1n4",
     "name": "The Parcel",
     "area": "lobby",
     "report": "A parcel was found by the mail hatch, off its shelf.",
     "key": [4],
     "paths": {
         "bea": ["out", "out", "porch", "coat", "coat", "coat", "mail", "mail", "desk", "mail", "desk", "hall"],
         "oskar": ["mail", "mail", "coat", "coat", "porch", "coat", "porch", "desk", "porch", "out", "porch", "desk"],
         "ivo": ["mail", "office", "office", "office", "hall", "office", "hall", "hall", "kitchen", "hall", "hall", "kitchen"],
     },
     "events": [
         {"obj": "parcel", "by": "bea", "k": 10,
          "why": "Bea moved the parcel to reach the socket for the drinks machine.",
          "remark": "\"Sorry, it was leaning on my plug. I meant to put it back.\""},
     ],
    },
    {
     "id": "c1n5",
     "name": "The Office Lamp",
     "area": "lobby",
     "report": "The side office lamp was on at six.",
     "key": [2, 6],
     "paths": {
         "nadia": ["hall", "hall", "office", "office", "mail", "mail", "coat", "coat", "coat", "mail", "mail", "desk"],
         "ivo": ["hall", "hall", "desk", "desk", "stair", "desk", "mail", "coat", "porch", "porch", "desk", "porch"],
         "soot": ["stair", "desk", "porch", "coat", "porch", "coat", "porch", "porch", "out", "porch", "out", "porch"],
     },
     "events": [
         {"obj": "lamp", "by": "nadia", "k": 4,
          "why": "Nadia switched the lamp on to see under the desk while cleaning.",
          "remark": "\"The big light buzzes. The little one is kinder.\""},
     ],
    },
    {
     "id": "c1n6",
     "name": "The Fanned Papers",
     "area": "lobby",
     "report": "The papers on the front desk were fanned out.",
     "key": [2],
     "paths": {
         "soot": ["hall", "desk", "mail", "mail", "desk", "stair", "stair", "desk", "desk", "hall", "hall", "kitchen"],
         "marta": ["desk", "desk", "desk", "porch", "porch", "porch", "coat", "porch", "out", "out", "porch", "desk"],
         "bea": ["mail", "mail", "coat", "mail", "mail", "coat", "mail", "mail", "mail", "mail", "desk", "desk"],
     },
     "events": [
         {"obj": "papers", "by": "soot", "k": 5,
          "why": "Soot walked across the desk looking for the warm spot by the screen.",
          "remark": "\"Every night. There is a cushion right there and it is never good enough.\""},
     ],
    },
)
