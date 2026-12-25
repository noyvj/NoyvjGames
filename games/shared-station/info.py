"""Shared Station -- the About page: what the station is, how it works, what it reads and what leaves your browser.

The station, Lantern Ring and its sample crews are invented. There are no real-world claims to source."""

FRAMING = ("Lantern Ring is a story: a dark orbital station whose rooms light up as you finish things in the other games "
           "on this site. The station and its crews are invented. Nothing is played here; you look, move about and read the plaques.")

HOW_HEADING = "How it works"
HOW = (
    "Sixty rooms stand in six rings of ten. Each room is tied to one deed in one game, and each deed is one of that game's achievements (or a number of them).",
    "A room lights when its deed is done on your account or in this browser. Once lit, it never goes dark.",
    "Play the other games for the deeds, then press Look again (or just reload) to light the rooms.",
    "A Station Card is a link that holds only your lit rooms, a two-word name and a date. A friend who opens it walks your station read-only.",
    "A card is not checked by anybody: it shows what its maker's browser said on that date.",
    "A visitor may leave one of twelve fixed waves and send you the link it makes. There is no free text and no chat.",
)

PRIVACY_HEADING = "Privacy: what is read and what leaves"
PRIVACY = (
    "The station reads only the list of achievements you have earned: from this browser, from your account if you are signed in, and from your own save codes.",
    "It never changes another game's save. It asks the server only for your own saves, the same way the games do.",
    "Nothing about your station is published. A Station Card or a wave leaves your browser only when you copy the link and send it yourself.",
    "A Station Card holds no account name, no email, no save code, no times and no scores.",
    "There is no leaderboard and nothing to compare.",
)

PLEDGE_HEADING = "What this will never do"
PLEDGE = (
    "Nothing is timed, nothing can be lost and there is no luck.",
    "No streaks and no daily chores: a room you lit last year is still lit.",
    "No friend is needed for any room or any achievement.",
)


def view():
    return {"framing": FRAMING, "how_heading": HOW_HEADING, "how": list(HOW), "privacy_heading": PRIVACY_HEADING,
            "privacy": list(PRIVACY), "pledge_heading": PLEDGE_HEADING, "pledge": list(PLEDGE)}
