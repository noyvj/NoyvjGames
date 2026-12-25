"""Night Cameras -- chapter 3. Written by tools/make_cases.py from tools/stories.py; see world.py for the fields."""

CASES = (
    {
     "id": "c3n1",
     "name": "The Lift Light",
     "area": "lift",
     "report": "The lift went up on its own, the report says.",
     "blind": [2],
     "key": [2, 4, 7],
     "paths": {
         "tug": ["one", "lift", "two", "lift", "one", "lift", "ground", "lift", "one", "lift", "two", "lift"],
         "marta": ["two", "two", "lift", "lift", "lift", "two", "motor", "motor", "two", "motor", "motor", "motor"],
         "nadia": ["ground", "front", "front", "front", "front", "front", "front", "front", "front", "ground", "ground", "ground"],
     },
     "events": [
         {"obj": "liftlamp", "by": "tug", "k": 6,
          "why": "Tug rolled into the lift on an old delivery route and pressed two with its arm.",
          "remark": "\"It used to take the filters up to two. Nobody told it they moved.\""},
     ],
    },
    {
     "id": "c3n2",
     "name": "The Landing Lamp",
     "area": "lift",
     "report": "The lamp on the second landing was on.",
     "blind": [4],
     "key": [1, 4],
     "paths": {
         "sunniva": ["two", "lift", "two", "motor", "two", "two", "motor", "motor", "two", "recs", "two", "stair"],
         "haru": ["lift", "ground", "supply", "ground", "lift", "lift", "ground", "lift", "lift", "ground", "stair", "two"],
         "soot": ["motor", "two", "stair", "stair", "stair", "two", "stair", "stair", "two", "motor", "two", "two"],
     },
     "events": [
         {"obj": "landlamp", "by": "sunniva", "k": 6,
          "why": "Sunniva switched the lamp on to see the stairs, on the way to get a glass of water.",
          "remark": "\"I cannot see those steps without it. Then I went to bed and forgot it.\""},
     ],
    },
    {
     "id": "c3n3",
     "name": "The Store Door",
     "area": "lift",
     "report": "The supply store door was open.",
     "blind": [6],
     "key": [1, 6, 8],
     "paths": {
         "nadia": ["ground", "supply", "supply", "supply", "supply", "supply", "ground", "ground", "lift", "lift", "lift", "lift"],
         "marta": ["motor", "two", "two", "recs", "recs", "two", "lift", "two", "motor", "motor", "two", "stair"],
         "femi": ["supply", "supply", "ground", "stair", "stair", "stair", "stair", "ground", "ground", "stair", "two", "two"],
     },
     "events": [
         {"obj": "sdoor", "by": "nadia", "k": 6,
          "why": "Nadia opened the store for more soap and left it open while carrying the bottles.",
          "remark": "\"Both hands full. Then the bus was early.\""},
     ],
    },
    {
     "id": "c3n4",
     "name": "The Records Window",
     "area": "lift",
     "report": "A window in the records room was open.",
     "key": [1, 5],
     "paths": {
         "marta": ["two", "motor", "two", "recs", "recs", "two", "stair", "stair", "stair", "two", "two", "stair"],
         "haru": ["two", "two", "stair", "ground", "supply", "supply", "supply", "ground", "ground", "front", "ground", "ground"],
         "soot": ["two", "motor", "two", "recs", "two", "stair", "stair", "stair", "stair", "ground", "front", "ground"],
     },
     "events": [
         {"obj": "rwindow", "by": "marta", "k": 4,
          "why": "Marta opened the window for some air while going through old files.",
          "remark": "\"Old paper smells sweet for an hour and then it is all you can smell.\""},
     ],
    },
    {
     "id": "c3n5",
     "name": "The Motor Hatch",
     "area": "lift",
     "report": "The motor room hatch was unlatched.",
     "key": [2, 4, 8],
     "paths": {
         "haru": ["two", "stair", "two", "two", "motor", "two", "two", "two", "two", "lift", "lift", "lift"],
         "nadia": ["ground", "supply", "supply", "ground", "ground", "ground", "lift", "lift", "ground", "ground", "front", "front"],
         "tug": ["supply", "ground", "front", "ground", "front", "ground", "front", "ground", "front", "ground", "lift", "two"],
     },
     "events": [
         {"obj": "mhatch", "by": "haru", "k": 5,
          "why": "Haru checked the lift motor after its noise on Tuesday and forgot the latch.",
          "remark": "\"The motor is fine. The latch is stiff and I was tired.\""},
     ],
    },
    {
     "id": "c3n6",
     "name": "The Wedged Door",
     "area": "lift",
     "report": "The stair door was wedged open.",
     "blind": [8],
     "key": [2, 7, 8],
     "paths": {
         "femi": ["stair", "one", "stair", "stair", "ground", "front", "front", "ground", "stair", "ground", "supply", "supply"],
         "nadia": ["one", "lift", "lift", "lift", "one", "one", "lift", "lift", "one", "one", "stair", "stair"],
         "marta": ["front", "ground", "supply", "ground", "front", "ground", "stair", "ground", "front", "ground", "stair", "ground"],
     },
     "events": [
         {"obj": "stairdoor", "by": "femi", "k": 9,
          "why": "Femi wedged the door to carry traps through without setting them down, and forgot the wedge.",
          "remark": "\"Yes, the wedge is mine. It is a good wedge. I would like it back.\""},
     ],
    },
)
