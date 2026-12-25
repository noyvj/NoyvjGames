"""R4-PG-28 a household story: the Lindqvist-Okoye family, one chapter every three rounds, with choices about bills and
heating. The story reads your grid but changes none of its numbers. All invented people."""

from grid_state_features import feature_field

CHAPTER_EVERY = 3
# (title, scene, (choice text, warmth, savings, what happens))
CHAPTERS = (
    ("The meter", "Amara reads the meter twice. Her father, Jonas, says it was always like this. Their daughter Ife "
     "draws the meter with a face.",
     (("Turn the heating down two degrees", -1, 2, "Jumpers come out. Jonas pretends not to mind."),
      ("Keep it warm for Jonas's knees", 1, -2, "Jonas sleeps through the night for the first time this week."),
      ("Ask the council about help with bills", 0, 1, "A form arrives. It is long, and it is a start."))),
    ("The boiler", "The old boiler coughs and stops on a cold morning. A man quotes a price with a straight face.",
     (("Repair it once more", 0, -1, "It runs. It sounds offended."),
      ("Save for a heat pump", -1, 2, "They heat one room for a while. It becomes everybody's room."),
      ("Borrow from Amara's sister", 1, -1, "Her sister sends the money and a long message about boilers."))),
    ("The school play", "Ife's school play is the same week as the biggest bill of the winter.",
     (("Pay the bill late and buy the costume", 1, -1, "Ife is a magnificent turnip."),
      ("Make the costume from the old curtains", 1, 1, "Jonas sews. Nobody knew he could."),
      ("Skip the costume this year", -1, 1, "Ife says it is fine, in the voice that means it is not."))),
    ("The neighbour", "Mr. Haddad next door has not switched a light on in three evenings.",
     (("Invite him over to share the heat", 2, -1, "He brings soup and a board game with missing pieces."),
      ("Drop a blanket and some credit at his door", 1, -2, "He knocks later to say thank you and stays an hour."),
      ("Ring the council's welfare line", 1, 0, "Someone visits him on Thursday. He is glad, after grumbling."))),
    ("The overtime", "Amara is offered night shifts. More money, fewer bedtimes.",
     (("Take them for the winter", -1, 3, "The bills shrink. So do the evenings."),
      ("Turn them down", 2, -1, "Bedtime stories carry on, with all the voices."),
      ("Share a shift with a colleague", 1, 1, "Half the money, half the nights, one new friend."))),
    ("Spring", "The first day warm enough to open a window. Jonas reads the meter himself.",
     (("Put the spare toward insulation", 1, -1, "The loft fills with wool. Next winter starts warmer."),
      ("Keep it for next winter", 0, 2, "A jar on the shelf, labelled by Ife: NOT FOR SWEETS."),
      ("Take a day at the coast", 2, -2, "Sand in everything. Nobody regrets it."))),
)
FAMILY_ENDINGS = (
    ("Warm and short of money", "The house was warm and full, and the jar is empty. They would say it was worth it, "
     "mostly."),
    ("Careful and close", "They came through careful: a little put by, and still on speaking terms with the heating."),
    ("Money saved, evenings spent", "The account looks healthy. The house was quieter than anyone wanted."),
)


def _clean_family(raw):
    out = []
    for index, choice in enumerate(raw[:len(CHAPTERS)] if isinstance(raw, list) else []):
        if isinstance(choice, bool) or not isinstance(choice, int) or not 0 <= choice < len(CHAPTERS[index][2]):
            break
        out.append(choice)
    return out


feature_field("family", list, _clean_family)


def chapter_due(state):
    """The next chapter number (0 based) that has arrived, or None."""
    index = len(state.family)
    if index < len(CHAPTERS) and state.round_number >= CHAPTER_EVERY * (index + 1):
        return index
    return None


def mood(choices):
    picks = [CHAPTERS[i][2][c] for i, c in enumerate(choices)]
    return sum(p[1] for p in picks), sum(p[2] for p in picks)


def family_ending(choices):
    if len(choices) < len(CHAPTERS):
        return None
    warmth, savings = mood(choices)
    if savings < 0:
        return 0
    return 2 if warmth < 3 else 1


def grid_line(state):
    """How the grid you built reaches the kitchen table."""
    if state.last_event:
        return "The lights cut out at teatime last round. Candles again."
    if state.total_capacity() < state.demand:
        return "The power has been rationed some evenings."
    if state.fossil_share() <= 0.2:
        return "The news says the city runs mostly clean now. Ife asks what coal is."
    return "The lights have stayed on."
