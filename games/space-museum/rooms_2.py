"""Space Museum -- rooms 5 to 8 (the Middle Arc). Data only; see rooms_1.py for the shape."""

ROOMS = (
    {"id": "r05", "name": "Reading Room", "wing": "Middle Arc", "slots": "sssscc", "blurb": "Two glass cases and a long shelf under a green lamp.",
     "jobs": (
         ("Show three Words objects, and keep everything in the cases small.",
          (("count", 3, {"theme": "Words"}, None), ("only", "c", "size", ("small",)), ("fill", "c", 1)),
          "“I whispered in here without being asked.” A visitor with a library voice."),
         ("Four on the shelf, sizes never getting smaller from left to right.", (("rising", "s", 4),),
          "“I ran a finger along the air, small to large.” A visitor who likes order."),
         ("Four different sources.", (("distinct", "source", 4, None),),
          "“Four crates, one reading lamp.” A visitor taking a photograph."),
     )},
    {"id": "r06", "name": "Weather Deck", "wing": "Middle Arc", "slots": "wwppsss", "blurb": "The deck windows show nothing, so the room keeps its own weather.",
     "jobs": (
         ("Show two Weather objects and two Sea objects.", (("count", 2, {"theme": "Weather"}, None), ("count", 2, {"theme": "Sea"}, None)),
          "“I brought a scarf. I did not need it.” A visitor from the warm side."),
         ("Three on the shelf, none of them large.", (("fill", "s", 3), ("only", "s", "size", ("small", "medium"))),
          "“Everything up there could fit in a pocket.” A visitor with deep pockets."),
         ("Two or more things on the wall that share a theme.", (("match", "w", "theme"),),
          "“The two on the wall were talking to each other.” A visitor, quite sure of it."),
     )},
    {"id": "r07", "name": "Counting House", "wing": "Middle Arc", "slots": "cccss", "blurb": "Three cases in a row, lit from below.",
     "jobs": (
         ("Show three Numbers objects in the cases.", (("count", 3, {"theme": "Numbers"}, "c"),),
          "“I counted them twice and got three twice.” A visitor who checks their work."),
         ("Small things in all three cases, medium ones on both shelf spaces.",
          (("fill", "c", 3), ("only", "c", "size", ("small",)), ("fill", "s", 2), ("only", "s", "size", ("medium",))),
          "“Everything exactly its own size.” A visitor with a measuring tape."),
         ("Two objects from one source, both in the cases.", (("same", "source", 2, "c"),),
          "“Two of these came in the same box, and they look it.” A visitor who reads the small cards."),
     )},
    {"id": "r08", "name": "Crew Quarters", "wing": "Middle Arc", "slots": "ppwwcs", "blurb": "Somebody has left the kettle on the sideboard.",
     "jobs": (
         ("Show two Crew objects and two Quiet objects.", (("count", 2, {"theme": "Crew"}, None), ("count", 2, {"theme": "Quiet"}, None)),
          "“It felt like a room somebody would come back to.” A visitor, sitting down for a minute."),
         ("At least one object from each era: Dawn, Noon and Dusk.", (("distinct", "era", 3, None),),
          "“A whole day in one room.” A visitor who works nights."),
         ("Six objects from six different sources.", (("fill", None, 6), ("distinct", "source", 6, None)),
          "“Everybody brought something.” A visitor counting on their fingers."),
     )},
)
