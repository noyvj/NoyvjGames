"""Salvage Yard -- the About page: what the game is, how it works and what it will never do. Everything in it is invented."""

FRAMING = ("Salvage Yard is a made-up bench on a made-up station. Cinderby Yard, its machines and the people who owned them are all invented; "
           "none of it is advice about repairing real electronics.")

HOW = (
    "Each job is a machine in pieces. First sort the pile: a part belongs if a slot on the drawing has its shape, its number of pins and its band.",
    "Send every pile part to the tray or the scrap crate. A wrong choice is refused and you are told why.",
    "Then fit the tray parts one at a time, following the repair sheet. Undo is free, and many orders are usually allowed.",
    "Restored machines go on the shelf. Some bring a short log from their last owner.",
    "Keys: arrows move between parts, Enter chooses. K keeps and S scraps the chosen pile part, U undoes, H asks for a suggestion.",
)

PLEDGE = (
    "Nothing is timed and nothing is lost. A refused move only costs that attempt its Tidy star, and you can start the job again any time.",
    "No luck is needed: every job is checked so that it can always be finished.",
    "Every job is open from the start, and every suggestion is yours to ask for.",
    "Free, with nothing to buy. No daily streak and no deadline to come back.",
    "No sound unless you switch it on, and every effect can be switched off.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How it works", "how": list(HOW), "pledge_heading": "What it will never do", "pledge": list(PLEDGE)}
