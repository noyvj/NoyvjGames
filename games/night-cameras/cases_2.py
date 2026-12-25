"""Night Cameras -- chapter 2. Written by tools/make_cases.py from tools/stories.py; see world.py for the fields."""

CASES = (
    {
     "id": "c2n1",
     "name": "The Dock Door",
     "area": "dock",
     "report": "The dock door was open at six.",
     "blind": [1],
     "key": [1, 8],
     "paths": {
         "ivo": ["gate", "gate", "gate", "gate", "bay", "bay", "gate", "locker", "locker", "gate", "bay", "bay"],
         "haru": ["bay", "cage", "locker", "gate", "out", "gate", "bay", "bay", "charge", "charge", "charge", "bay"],
         "oskar": ["store", "ramp", "bay", "cage", "bay", "bay", "gate", "bay", "gate", "bay", "bay", "gate"],
     },
     "events": [
         {"obj": "dockdoor", "by": "ivo", "k": 10,
          "why": "Ivo opened the dock door to let the smell of wet cardboard out, and was called away.",
          "remark": "\"It was stuffy. I thought I had time to shut it.\""},
     ],
    },
    {
     "id": "c2n2",
     "name": "The Crate",
     "area": "dock",
     "report": "A crate in the parcel cage had moved against the mesh.",
     "key": [3, 4, 5],
     "paths": {
         "tug": ["bay", "gate", "out", "gate", "locker", "cage", "office", "cage", "locker", "cage", "office", "cage"],
         "oskar": ["gate", "out", "gate", "bay", "ramp", "store", "ramp", "store", "store", "ramp", "store", "ramp"],
         "ivo": ["cage", "locker", "cage", "office", "cage", "office", "office", "cage", "cage", "office", "cage", "locker"],
     },
     "events": [
         {"obj": "crate", "by": "tug", "k": 6,
          "why": "Tug was following an old route from before the cage was rearranged, and nudged the crate out of its way.",
          "remark": "\"Tug still thinks the door is where it was last spring. We have not had the heart to say.\""},
     ],
    },
    {
     "id": "c2n3",
     "name": "The Ramp Light",
     "area": "dock",
     "report": "The ramp light was still on in the morning.",
     "blind": [3],
     "key": [3, 6, 8],
     "paths": {
         "bea": ["charge", "bay", "bay", "ramp", "store", "ramp", "store", "ramp", "bay", "ramp", "ramp", "office"],
         "ivo": ["gate", "bay", "charge", "charge", "bay", "bay", "charge", "charge", "charge", "bay", "cage", "locker"],
         "oskar": ["store", "ramp", "ramp", "store", "store", "store", "ramp", "store", "store", "ramp", "store", "ramp"],
     },
     "events": [
         {"obj": "ramplight", "by": "bea", "k": 4,
          "why": "Bea switched the ramp light on to carry crates of bottles down without tripping.",
          "remark": "\"Those bottles are heavy and that ramp is dark. Off it goes next time.\""},
     ],
    },
    {
     "id": "c2n4",
     "name": "The Clipboard",
     "area": "dock",
     "report": "The clipboard was off its hook, on the office floor.",
     "blind": [5],
     "key": [2, 5, 6],
     "paths": {
         "soot": ["office", "cage", "office", "cage", "bay", "cage", "office", "office", "office", "ramp", "ramp", "office"],
         "ivo": ["bay", "ramp", "bay", "ramp", "office", "ramp", "bay", "cage", "office", "cage", "cage", "cage"],
         "tug": ["ramp", "store", "ramp", "bay", "ramp", "bay", "ramp", "store", "ramp", "store", "ramp", "office"],
     },
     "events": [
         {"obj": "clipboard", "by": "soot", "k": 8,
          "why": "Soot batted the swinging string on the clipboard until it came off the hook.",
          "remark": "\"It dangles. What did we expect.\""},
     ],
    },
    {
     "id": "c2n5",
     "name": "The Turned Pallet",
     "area": "dock",
     "report": "A pallet in the back store had been turned round.",
     "blind": [6],
     "key": [1, 2, 6],
     "paths": {
         "oskar": ["cage", "bay", "ramp", "bay", "cage", "bay", "charge", "bay", "ramp", "store", "ramp", "bay"],
         "ivo": ["ramp", "bay", "cage", "cage", "cage", "locker", "gate", "out", "gate", "gate", "gate", "out"],
         "bea": ["store", "ramp", "ramp", "ramp", "ramp", "office", "ramp", "bay", "bay", "ramp", "store", "store"],
     },
     "events": [
         {"obj": "pallet", "by": "oskar", "k": 10,
          "why": "Oskar turned the pallet to read the label on its far side, looking for a lost parcel.",
          "remark": "\"Someone rang three times about that parcel. It was not there either.\""},
     ],
    },
    {
     "id": "c2n6",
     "name": "The Loose Tarp",
     "area": "dock",
     "report": "The tarp in the bay was loose at one corner.",
     "blind": [2, 8],
     "key": [1, 2, 7],
     "paths": {
         "quill": ["gate", "gate", "bay", "bay", "bay", "bay", "charge", "bay", "bay", "gate", "out", "out"],
         "oskar": ["bay", "charge", "bay", "gate", "out", "gate", "bay", "charge", "charge", "charge", "bay", "bay"],
         "tug": ["gate", "locker", "gate", "locker", "cage", "locker", "cage", "bay", "charge", "bay", "ramp", "office"],
     },
     "events": [
         {"obj": "tarp", "by": "quill", "k": 6,
          "why": "Quill flew low under the roller door and the downwash tugged the loose corner free.",
          "remark": "\"The drone's log shows it came in low to get out of the wind.\""},
     ],
    },
)
