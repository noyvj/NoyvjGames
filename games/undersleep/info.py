"""The About panel's words."""

FRAMING = ("Undersleep is a cozy puzzle about fitting a day together. Its body clock is made up for play: it is a game curve, and nothing in "
           "it is advice about real life.")
HOW = (
    "The ring is one day. The pale wave shows when your character is brightest; the little mark inside it is when the clock expects to wake.",
    "Work, meetings and the like earn more at bright hours. Sleep likes the quiet hours.",
    "Waking, sleeping and eating at similar times builds Rhythm, which makes the peaks taller and pays a little extra.",
    "The clock drifts at most half an hour a day toward the times you keep, so a new routine takes a few days.",
    "Small things happen. Both answers are fine; some lead to something later.",
    "There is no way to fail. A rough day pays half and then it is tomorrow.",
)
PLEDGE = (
    "Nothing is timed. Nothing is lost. No luck is needed for anything.",
    "Every achievement can be earned on any difficulty.",
    "No real money, no energy meter for playing, no reminders.",
    "Your days are saved in this browser, and in your account only if you sign in and save.",
)


def view_part(view, char, run):
    view["info"] = {"framing": FRAMING, "how": list(HOW), "pledge": list(PLEDGE)}
