"""Space Museum -- rooms 1 to 4 (the Ring's first wing). Data only. Slots: p plinth, w wall, c case, s shelf. See briefs.py for the clauses.
Each room has one brief and two optional arrangements, with one visitor note for each (brief, first, second)."""

ROOMS = (
    {"id": "r01", "name": "Atrium", "wing": "Entrance Arc", "slots": "pppw", "blurb": "The first room through the airlock. Three plinths and one hook.",
     "jobs": (
         ("Show three objects from three different sources.", (("distinct", "source", 3, None),),
          "“I liked that nothing matched and it still looked like one room.” A visitor with a paper cup."),
         ("Hang something on the wall and set a large object on a plinth.", (("fill", "w", 1), ("count", 1, {"size": "large"}, "p")),
          "“The big one first, then the one on the wall. Good order.” A visitor who counts steps."),
         ("One small, one medium and one large.", (("distinct", "size", 3, None),),
          "“I stood here a while working out which was which.” A visitor in work gloves."),
     )},
    {"id": "r02", "name": "Tide Gallery", "wing": "Entrance Arc", "slots": "ppwwss", "blurb": "Blue light off the floor and a smell of old rope.",
     "jobs": (
         ("Show three Sea objects.", (("count", 3, {"theme": "Sea"}, None),),
          "“It smells of salt, though I know it cannot.” A visitor from the lower deck."),
         ("Fill both plinths with large objects.", (("only", "p", "size", ("large",)), ("fill", "p", 2)),
          "“The big ones ground the whole room.” A visitor leaning on the rail."),
         ("At least four objects, none of them Machines.",
          (("fill", None, 4), ("only", None, "theme", ("Quiet", "Sea", "Stars", "Numbers", "Words", "Weather", "Crew"))),
          "“Quieter than the Engine Hall. Much quieter.” A visitor rubbing their ears."),
     )},
    {"id": "r03", "name": "Engine Hall", "wing": "Entrance Arc", "slots": "pppsss", "blurb": "Grated floor, a warm pipe along one side.",
     "jobs": (
         ("Show three Machines objects, at least one of them large.",
          (("count", 3, {"theme": "Machines"}, None), ("count", 1, {"size": "large", "theme": "Machines"}, None)),
          "“I wanted to turn the wheel. I did not.” A visitor who keeps their hands in their pockets."),
         ("Fill the shelf, sizes never getting smaller from left to right.", (("rising", "s", 3),),
          "“Small, then bigger, then biggest. My kind of shelf.” A visitor humming."),
         ("Three different sources, and nothing but Machines or Numbers.",
          (("distinct", "source", 3, None), ("only", None, "theme", ("Machines", "Numbers"))),
          "“Every crate kept something that ticks.” A visitor with a pencil behind one ear."),
     )},
    {"id": "r04", "name": "Star Dome", "wing": "Entrance Arc", "slots": "wwwpc", "blurb": "A low dome painted to look like a sky.",
     "jobs": (
         ("Fill every wall hook with Stars.", (("only", "w", "theme", ("Stars",)), ("fill", "w", 3)),
          "“I lay on the floor and looked up. Nobody stopped me.” A visitor with dust on their back."),
         ("Put a small Stars or Quiet object in the case.",
          (("count", 1, {"size": "small", "theme": ("Stars", "Quiet")}, "c"),),
          "“The little one in the glass felt like it was waiting.” A visitor speaking very low."),
         ("Five objects, five different themes.", (("fill", None, 5), ("distinct", "theme", 5, None)),
          "“Five things that should not go together.” A visitor, pleased about it."),
     )},
)
