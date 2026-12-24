"""Binary Bakery -- chapter 1, Four Trays (0 to 15): seven slips."""

from slips import exact

TITLE = "Four Trays"
BLURB = "Trays of 8, 4, 2 and 1. Anything from nothing to fifteen."

SLIPS = [
    exact(4, 2, "nurse", "2 soft rolls, please. One now and one for the end of my shift.", "Lovely. The second one is going in my coat pocket."),
    exact(4, 5, "guard", "5 rolls for the drivers on the early train.", "Right on time. They will think I baked them."),
    exact(4, 9, "keeper", "9 buns to last me up the lighthouse stairs.", "One for every dozen steps or so. Thank you."),
    exact(4, 6, "postie", "6 currant buns for the sorting room.", "The parcels will go out in a good mood now."),
    exact(4, 11, "choir", "11 sticky buns. The choir rehearses late.", "We will sing something sweet about these."),
    exact(4, 13, "guard", "13 rolls for the early train, the whole crew this time.", "Thirteen exactly. Nobody has to share."),
    exact(4, 15, "florist", "15 little buns. Every tray you have, tonight.", "A full counter. I will bring you a sprig of something."),
]
