"""Assembly Line -- the About panel's words."""

FRAMING = "A small toy works after hours. Wood, tin, wire and cloth come in; you decide which way they go and what happens to them on the way."
HOW = (
    "Each order shows a floor with feeders (raw stock), a loading dock and the toy that is wanted.",
    "Put belts and machines on the squares, each facing one way. A part moves the way the piece under it faces.",
    "Small machines take 1 square and cost 6 coins. Bench machines take 2 squares and cost 3. Combo machines do two jobs in 1 square.",
    "A joiner waits for two parts, from its back or sides, and sends the finished toy out of its front.",
    "Run the line. If the right toy reaches the dock, the design is kept in your Design Book.",
    "Each order has three medals: Lean (few pieces), Compact (few squares) and Thrifty (few coins). Different designs may win them.",
)
PLEDGE = (
    "Nothing is timed and nothing is lost: a line that fails just says where it stopped.",
    "No luck is needed: every medal has been reached by a stored design that the tests run.",
    "There is no money to run out of. Coins are only a score for a design.",
    "It is free, with no sound unless you switch it on.",
)


def view():
    return {"framing": FRAMING, "how_heading": "How it works", "how": list(HOW), "pledge_heading": "Our promise", "pledge": list(PLEDGE)}
