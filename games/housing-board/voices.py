"""Housing Board -- the five members of the allocation board: who they are, their rule in words, and the notes the Case Book keeps about them.
Nobody here is a villain: each rule protects something real. The rules themselves are in rules.py."""

VOICE_IDS = ("tenants", "access", "finance", "landlords", "neighbour")

NAMES = {"tenants": "Tenants' Advocate", "access": "Access Officer", "finance": "Finance Officer",
         "landlords": "Landlords' Association", "neighbour": "Neighbour from the street"}

WHO = {"tenants": "Speaks for people waiting. Need and urgency come first.",
       "access": "Looks after homes without stairs, and the people who need them.",
       "finance": "Watches the rent and the cost of homes standing empty.",
       "landlords": "Wants the same rules for everyone, and fair waiting.",
       "neighbour": "Lives round the corner and wants people to keep their ties."}


def rule_text(voice, chapter):
    """The rule in words, as shown on screen. `chapter` counts from 0; Money Is Tight (3) and after add the cost rule."""
    if voice == "tenants":
        return ("Concerned if anyone is put in too few bedrooms, if someone who needs a safe place tonight is left without one a home could take, or "
                "if a home stands empty while someone on the list could live there (unless it may be held). Mixed if a high-need household waits "
                "while a lower-need one gets a home that would have suited them.")
    if voice == "access":
        return ("Concerned if anyone who needs a step-free home is put up stairs, or if a step-free home goes to someone who does not need it while "
                "someone who does is still waiting and could take it. Mixed if anyone who needs step-free is still waiting.")
    if voice == "finance":
        if chapter >= 3:
            return ("Concerned if a household pays a rent above their limit, if a home that need not be held stands empty while someone could take "
                    "it, or if the filled homes have more spare bedrooms than this round allows. Mixed if any home has two or more spare bedrooms.")
        return ("Concerned if a household pays a rent above their limit. Mixed if a home stands empty while someone could take it, or if any home "
                "has two or more spare bedrooms.")
    if voice == "landlords":
        return ("Fair waiting: a household needing a place tonight may go first, but otherwise nobody who has waited longer should be passed over "
                "for a home that would suit them. Concerned if the gap is 12 months or more, Mixed if it is shorter.")
    return ("Keep people close to what their life turns around (school, clinic, station or market). Pleased if every new home is near it, Mixed if "
            "one is not, Concerned if two or more are not.")


# Case Book notes for each board member, opened by the number of rounds where that voice was Pleased in an accepted plan.
NOTE_AT = (1, 5, 12)
NOTES = {
    "tenants": ("Once spent a winter on a friend's sofa and has not forgotten it.", "Carries a spare charger for people in the queue.",
                "Says the best plans are the ones nobody has to argue about."),
    "access": ("Measures doorways without being asked.", "Keeps a list of every level threshold in the town.",
               "Says a ramp is a small thing only to people who never needed one."),
    "finance": ("Reads every repair bill twice.", "Admits that an empty home costs more than money.",
                "Brought biscuits to the last meeting and entered them in the accounts."),
    "landlords": ("Has let homes on these streets for twenty years.", "Likes a queue that everyone can see.",
                  "Has quietly waived a late fee more than once."),
    "neighbour": ("Waters the planters on the corner.", "Knows which door to knock on when the power goes.",
                  "Says a street is only as good as who stays on it."),
}
