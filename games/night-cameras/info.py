"""Night Cameras -- the About page: what the game is, how it works and what it will never do. Everything in it is invented; it makes no claims about the
real world."""

FRAMING = ("Night Cameras is a story. Hollis Cold Annex, everyone in it and everything that happens there are invented, and the way its cameras and people "
           "behave are puzzle rules, not facts about real buildings or security systems.")

HOW = (
    "Each case is one odd thing found at six in the morning. Watch the cameras, one at a time, and step through the twelve frames of the night.",
    "Nobody is followed everywhere. A walker moves to a next room or waits, so where someone was not seen matters as much as where they were.",
    "The case sheet says where people started, rooms they never enter, habits and who could have done what.",
    "Mark what you work out in the notes. The game never writes in them. It can outline a mark that the footage you watched does not agree with.",
    "When you are sure, name who and when. A wrong answer says which frame goes against it, and you keep your notes. Every seal closes the case.",
    "Every case has been checked by a program: the cameras leave exactly one story, and nothing needs a guess.",
)

PLEDGE = (
    "Nothing is timed. The frames do not play by themselves unless you press for them; a case waits as long as you like.",
    "Nothing is lost. Notes are kept, wrong answers cost only the seal, and any case can be played again.",
    "No jump scares, no sudden noise, no flashing and nothing grim. Every night has a plain explanation.",
    "No randomness and no luck: a case is the same every time.",
    "No sound unless you switch it on in Settings, no ads inside the game, no purchases and no leaderboards.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How it works", "how": list(HOW), "pledge_heading": "What this game will never do",
            "pledge": list(PLEDGE)}
