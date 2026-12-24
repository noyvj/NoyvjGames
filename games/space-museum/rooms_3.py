"""Space Museum -- rooms 9 to 12 (the Far Arc). Data only; see rooms_1.py for the shape."""

ROOMS = (
    {"id": "r09", "name": "Long Gallery", "wing": "Far Arc", "slots": "wwwwwssss", "blurb": "The longest wall on the ring: five hooks and a long shelf.",
     "jobs": (
         ("Fill the five wall hooks with at least four different themes.", (("fill", "w", 5), ("distinct", "theme", 4, "w")),
          "“I walked it end to end and then back again.” A visitor in soft shoes."),
         ("All nine places filled.", (("fill", None, 9),),
          "“There is nowhere for the eye to rest, and I liked it.” A visitor holding two programmes."),
         ("Two Weather objects and two Words objects.", (("count", 2, {"theme": "Weather"}, None), ("count", 2, {"theme": "Words"}, None)),
          "“Somebody wrote about the rain, then hung the rain beside it.” A visitor who reads poetry."),
     )},
    {"id": "r10", "name": "Glass Vault", "wing": "Far Arc", "slots": "cccccp", "blurb": "Five cases and one plinth, very still.",
     "jobs": (
         ("Five small objects in the cases, and a large one on the plinth.",
          (("fill", "c", 5), ("only", "c", "size", ("small",)), ("count", 1, {"size": "large"}, "p")),
          "“All the little ones looking at the big one.” A visitor with a small child."),
         ("Five cases, five different themes.", (("fill", "c", 5), ("distinct", "theme", 5, "c")),
          "“I could not pick a favourite, so I picked two.” A visitor who likes rules less."),
         ("Show three Quiet objects.", (("count", 3, {"theme": "Quiet"}, None),),
          "“I did not hear my own footsteps.” A visitor who stayed longest."),
     )},
    {"id": "r11", "name": "Signal Tower", "wing": "Far Arc", "slots": "pwwsscc", "blurb": "A narrow room at the top of a ladder, with a dead antenna outside.",
     "jobs": (
         ("At least five objects, all of them Words or Numbers.", (("fill", None, 5), ("only", None, "theme", ("Words", "Numbers"))),
          "“A room that only says things, or counts them.” A visitor with a notebook."),
         ("Two from the Dawn era and two from Dusk.", (("count", 2, {"era": "Dawn"}, None), ("count", 2, {"era": "Dusk"}, None)),
          "“Morning on one side, evening on the other.” A visitor setting a watch."),
         ("Five different sources.", (("distinct", "source", 5, None),),
          "“Five crates, one ladder.” A visitor slightly out of breath."),
     )},
    {"id": "r12", "name": "Keeper's Room", "wing": "Far Arc", "slots": "ppwwsscc", "blurb": "The last door on the ring. The keeper's chair is still warm, somehow.",
     "jobs": (
         ("One object of every theme.", (("distinct", "theme", 8, None),),
          "“So this is what the whole ring is for.” A visitor, after a long quiet."),
         ("At least two small, two medium and two large.",
          (("count", 2, {"size": "small"}, None), ("count", 2, {"size": "medium"}, None), ("count", 2, {"size": "large"}, None)),
          "“It balanced, and I cannot say why.” A visitor tilting their head."),
         ("Eight objects from eight different sources.", (("fill", None, 8), ("distinct", "source", 8, None)),
          "“Every crate on the ring, all in one place.” A visitor who counted the crates."),
     )},
)
