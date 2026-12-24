"""Binary Bakery -- chapter 4, Two Bags: four two-bag slips and three top-ups with carrying."""

from slips import add, batch

TITLE = "Two Bags"
BLURB = "Two rows share the oven. Some slips want two bags; some top up buns already in the warm drawer, carrying as you add."

SLIPS = [
    batch(4, 5, 9, "clockmaker", "A bag of 5 and a bag of 9, when you have a moment. No rush, truly.", "Both bags, both perfect. I shall wind a clock for you."),
    batch(4, 12, 3, "twins", "A bag of 12! And a bag of 3! One each, sort of.", "We agree it is fair. That has never happened before."),
    add(4, 5, 12, "poet", "12 altogether. I see 5 are already warm in your drawer.", "I have put your shop into a short verse."),
    batch(5, 21, 14, "signaller", "A bag of 21 for the box and a bag of 14 for the yard.", "One lamp flash means thank you."),
    add(5, 13, 27, "knitter", "27 altogether for the circle. The 13 in the drawer count too.", "Not a stitch dropped while we waited."),
    batch(6, 40, 23, "chemist", "A bag of 40 and a bag of 23, counted carefully.", "I counted them twice. You were right both times."),
    add(8, 87, 150, "builder", "150 for the night shift on the bridge. You have 87 in the drawer already.", "The bridge is sound and so is your adding."),
]
