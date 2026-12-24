"""Story threads, part one. Written against roles, not names: {planner} {homebody} {night} {early} {neighbour} become whoever fills them.

A beat: {"role", "title", "text", "variants": {(beat, choice): text}, "choices": [choice, ...]}
A choice: {"label", "after", and optionally "block": (role, kind, start, length, note), "ripple": (role, energy, mood),
           "bond": (role, role, change), "meanwhile", "accept": True, "ending": name}"""

THREAD_BIG_NIGHT = {
    "id": "big-night", "title": "The Big Night", "roles": ("planner", "homebody"),
    "endings": {"compromise": "A Thursday walk, every week", "warm": "Yes to all of it", "quiet": "A weekend of their own"},
    "beats": [
        {"role": "homebody", "title": "An enormous plan",
         "text": "{planner} has sent a message with a map, a time and a lot of exclamation marks: a big night out this evening. {homebody} reads it under a blanket.",
         "choices": [
             {"label": "Say yes", "after": "{homebody} said yes and then lay very still for a while.", "accept": True,
              "block": ("homebody", "friends", 1140, 240, "Big night out"), "bond": ("planner", "homebody", 2)},
             {"label": "Offer a short walk instead", "after": "{planner} paused, then replied: a walk? With snacks? Fine. With snacks.", "accept": True,
              "block": ("homebody", "walk", 1110, 60, "A walk with {planner}"), "bond": ("planner", "homebody", 2)},
             {"label": "Not this week", "after": "{homebody} said no, kindly, with a picture of a very good blanket.",
              "bond": ("planner", "homebody", -1)},
         ]},
        {"role": "homebody", "title": "The evening",
         "text": "The evening has arrived, the way evenings do, whether anybody is ready or not.",
         "variants": {(0, 2): "The evening has arrived. {homebody} is in the blanket fort, and the phone is buzzing with cheerful photos."},
         "choices": [
             {"label": "Stay to the very end", "after": "A long evening, a loud one, and a lift home with shoes in hand.",
              "ripple": ("homebody", -10, 8), "bond": ("planner", "homebody", 1)},
             {"label": "Slip away early, saying so", "after": "A warm goodbye at the door, and bed at a sensible hour.",
              "ripple": ("homebody", 4, 3), "bond": ("planner", "homebody", 1)},
             {"label": "Send a photo of the fort", "after": "{planner} replied with one heart and a photo of their own shoes.",
              "ripple": ("homebody", 6, 2)},
         ]},
        {"role": "planner", "title": "The same evening",
         "text": "Meanwhile, from the other side: {planner} is counting who is coming and pretending not to look at the door.",
         "variants": {(1, 1): "From the other side: {planner} watched {homebody} leave early and waved until the bus turned the corner.",
                      (1, 2): "From the other side: {planner} saw the photo of the blanket fort and laughed, then went quiet for a minute."},
         "choices": [
             {"label": "Ask what {homebody} would enjoy", "after": "The answer was short and excellent: something with soup, and daylight.",
              "bond": ("planner", "homebody", 2), "meanwhile": "{homebody} was surprised to be asked, and very pleased."},
             {"label": "Plan something even bigger", "after": "{planner} has started a new list. It has sub-lists.",
              "ripple": ("planner", -4, 6), "meanwhile": "{homebody} received a new map and held it at arm's length."},
         ]},
        {"role": "homebody", "title": "What happens now",
         "text": "{planner} is at the door with two cups and a question: so what do we do from now on?",
         "choices": [
             {"label": "A short walk every Thursday", "after": "Thursdays now belong to a short walk and a long chat. Nobody has to be brave.",
              "block": ("homebody", "walk", 1080, 45, "Thursday walk"), "bond": ("planner", "homebody", 3), "ending": "compromise",
              "meanwhile": "{planner} put it in all four calendars."},
             {"label": "Say yes to everything", "after": "A very full month lies ahead. {homebody} has bought better shoes.",
              "ripple": ("homebody", -6, 6), "bond": ("planner", "homebody", 2), "ending": "warm",
              "meanwhile": "{planner} is delighted and slightly worried."},
             {"label": "Keep weekends to themselves", "after": "Weekends stay soft. Friendship goes on, at a gentle weekday pace.",
              "bond": ("planner", "homebody", 1), "ending": "quiet", "meanwhile": "{planner} understood, eventually, and sent soup."},
         ]},
    ],
}

THREAD_JACKET = {
    "id": "jacket", "title": "The Borrowed Jacket", "roles": ("night", "neighbour"),
    "endings": {"compromise": "Mended, returned, with soup", "warm": "Kept a little longer", "quiet": "Folded on the step"},
    "beats": [
        {"role": "night", "title": "A cold morning",
         "text": "{night} finishes a shift into a bitter morning with no coat. {neighbour} is at the window, holding an old green jacket.",
         "choices": [
             {"label": "Accept it gratefully", "after": "It smells faintly of lavender and toast.", "ripple": ("night", 4, 6),
              "bond": ("night", "neighbour", 2)},
             {"label": "Say no, then take it anyway", "after": "There was never any real chance of refusing {neighbour}.", "ripple": ("night", 2, 3),
              "bond": ("night", "neighbour", 1)},
         ]},
        {"role": "neighbour", "title": "An empty hook",
         "text": "{neighbour} passes the empty hook by the door. The jacket used to be somebody's, long ago, and the hook looks odd without it.",
         "choices": [
             {"label": "Knit something while waiting", "after": "Half a sock appeared. The other half is pending.", "ripple": ("neighbour", 0, 6)},
             {"label": "Put the radio on and hum", "after": "The old songs came round again, and they were still good.", "ripple": ("neighbour", 2, 5)},
         ]},
        {"role": "night", "title": "A loose button",
         "text": "A button has come off in {night}'s hand. It is brass, and clearly older than {night}.",
         "choices": [
             {"label": "Sew it back on carefully", "after": "Three tries, one pricked thumb, one very firm button.", "ripple": ("night", -3, 5),
              "bond": ("night", "neighbour", 1), "meanwhile": "{neighbour} has no idea, and will be so touched."},
             {"label": "Keep it safe in a pocket", "after": "The button rides along in the pocket, waiting for a steadier day.",
              "meanwhile": "{neighbour} dreamed about buttons, for some reason."},
         ]},
        {"role": "neighbour", "title": "A knock",
         "text": "There is a knock. {night} is holding the jacket, looking as though they have rehearsed something.",
         "variants": {(2, 0): "There is a knock. {night} is holding the jacket, and the button is sewn on a little crooked."},
         "choices": [
             {"label": "Invite them in for soup", "after": "Soup, stories about the jacket, and a second bowl.", "ripple": ("neighbour", 4, 10),
              "bond": ("night", "neighbour", 3), "ending": "compromise", "meanwhile": "{night} went home warm, inside and out."},
             {"label": "Tell them to keep it a while", "after": "It was never doing any good on a hook.", "ripple": ("neighbour", 0, 7),
              "bond": ("night", "neighbour", 2), "ending": "warm", "meanwhile": "{night} wore it to the next shift and stood a bit taller."},
             {"label": "Take it back with a nod", "after": "Back on the hook. It looks right, and smells of bread now.", "ripple": ("neighbour", 0, 3),
              "ending": "quiet", "meanwhile": "{night} waved from the path."},
         ]},
    ],
}
