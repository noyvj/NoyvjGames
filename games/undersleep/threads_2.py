"""Story threads, part two. Same shape as threads_1."""

THREAD_SEEDLING = {
    "id": "seedling", "title": "The Seedling", "roles": ("early", "homebody"),
    "endings": {"compromise": "A sill garden, looked after in turns", "warm": "One enormous tomato", "quiet": "A leaf in a book"},
    "beats": [
        {"role": "homebody", "title": "A small gift",
         "text": "{early} has left a seedling on the step, with a note in very tidy capitals: IT LIKES MORNINGS.",
         "choices": [
             {"label": "Give it the best windowsill", "after": "It now has a better view than anybody.", "ripple": ("homebody", 0, 5),
              "bond": ("early", "homebody", 2)},
             {"label": "Ask whether it could like afternoons", "after": "{early} replied: it could learn.", "bond": ("early", "homebody", 1)},
         ]},
        {"role": "early", "title": "Looking in",
         "text": "{early} is up before the birds and very much wants to know how the seedling is. It is not yet six.",
         "choices": [
             {"label": "Wait until a kinder hour", "after": "{early} weeded one entire bed while waiting. Twice.", "ripple": ("early", -3, 3),
              "bond": ("early", "homebody", 2), "meanwhile": "{homebody} slept on, and the seedling with them."},
             {"label": "Leave a second note", "after": "The new note has a diagram of a watering can.", "ripple": ("early", 0, 3),
              "meanwhile": "{homebody} found the diagram and pinned it up."},
         ]},
        {"role": "homebody", "title": "A droop",
         "text": "The seedling is drooping in a very dramatic fashion. {homebody} takes this personally.",
         "choices": [
             {"label": "Ask {early} to come and look", "after": "It only wanted water. {early} stayed for breakfast anyway.",
              "block": ("homebody", "meal", 480, 45, "Breakfast with {early}"), "bond": ("early", "homebody", 2)},
             {"label": "Sing to it quietly", "after": "It is hard to say what worked, but something did.", "ripple": ("homebody", -2, 7)},
         ]},
        {"role": "early", "title": "Fruit",
         "text": "There is a tiny green tomato. {early} and {homebody} stand looking at it for some time.",
         "variants": {(0, 1): "There is a tiny green tomato, grown entirely on afternoon light. {early} and {homebody} stand looking at it."},
         "choices": [
             {"label": "Share the care: mornings and evenings", "after": "{early} waters at dawn, {homebody} at dusk. The sill has filled with pots.",
              "bond": ("early", "homebody", 3), "ripple": ("early", 2, 8), "ending": "compromise",
              "meanwhile": "{homebody} has started saying things like 'good soil'."},
             {"label": "Enter it in the street show", "after": "It became very large and won a small ribbon.", "ripple": ("early", -4, 10),
              "bond": ("early", "homebody", 2), "ending": "warm", "meanwhile": "{homebody} came to the show in slippers."},
             {"label": "Press a leaf in a book", "after": "One leaf, kept flat and safe, is plenty to remember it by.", "ripple": ("early", 0, 4),
              "ending": "quiet", "meanwhile": "{homebody} chose the book with care."},
         ]},
    ],
}

THREAD_CANCEL = {
    "id": "late-cancel", "title": "The Late Cancel", "roles": ("planner", "night"),
    "endings": {"compromise": "Supper at the odd hour that suits both", "warm": "A grand breakfast after all", "quiet": "Notes on the fridge"},
    "beats": [
        {"role": "planner", "title": "Breakfast at seven",
         "text": "{planner} wants a breakfast with {night} just as the night shift ends. There is a booking. There is a theme.",
         "choices": [
             {"label": "Keep the booking", "after": "The booking stands. The theme is pancakes.", "bond": ("planner", "night", 1)},
             {"label": "Check it suits them first", "after": "{night} said yes, probably, with one closed eye.", "bond": ("planner", "night", 2)},
         ]},
        {"role": "night", "title": "The message",
         "text": "{night} is walking home, very ready for pancakes, when a message arrives: {planner} has to cancel.",
         "choices": [
             {"label": "Say it is completely fine", "after": "It was mostly fine. The pancakes were missed.", "ripple": ("night", -4, -3),
              "bond": ("planner", "night", 1), "meanwhile": "{planner} read 'fine' five times looking for a tone."},
             {"label": "Say they were looking forward to it", "after": "Honest, gentle and a bit brave before breakfast.", "ripple": ("night", 0, 2),
              "bond": ("planner", "night", 2), "meanwhile": "{planner} felt that one, in a useful way."},
         ]},
        {"role": "planner", "title": "Making it up",
         "text": "{planner} is looking at the cancelled booking and at an enormous calendar.",
         "variants": {(1, 1): "{planner} keeps rereading what {night} said about looking forward to it."},
         "choices": [
             {"label": "Drop off pastries at their door", "after": "A warm paper bag on the step, and no need to answer.", "ripple": ("night", 8, 6),
              "bond": ("planner", "night", 2), "meanwhile": "{night} woke up to the best kind of surprise."},
             {"label": "Book something twice as good", "after": "It has a theme and a sequel.", "ripple": ("planner", -5, 4),
              "meanwhile": "{night} saw the new booking and set three alarms."},
         ]},
        {"role": "night", "title": "A time that works",
         "text": "{night} and {planner} stand at the noticeboard. Their days barely overlap at all.",
         "choices": [
             {"label": "Supper at dusk, once a week", "after": "Breakfast for one of them, supper for the other. It works beautifully.",
              "block": ("night", "cook", 1140, 90, "Dusk supper with {planner}"), "bond": ("planner", "night", 3), "ending": "compromise",
              "meanwhile": "{planner} has never been so pleased with a single recurring entry."},
             {"label": "Try the grand breakfast again", "after": "It happened. {night} fell asleep in the syrup, happily.", "ripple": ("night", -8, 10),
              "bond": ("planner", "night", 2), "ending": "warm", "meanwhile": "{planner} took a photo and will never delete it."},
             {"label": "Leave each other fridge notes", "after": "The fridge is now a long, kind conversation.", "ripple": ("night", 0, 5),
              "ending": "quiet", "meanwhile": "{planner} buys magnets in bulk now."},
         ]},
    ],
}
