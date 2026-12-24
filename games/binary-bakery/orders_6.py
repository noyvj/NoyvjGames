"""Binary Bakery -- chapter 6, Letter Cakes and Icing: four cakes that spell a word (each letter is its ASCII code) and three icing colours in hex."""

from slips import icing, letter

TITLE = "Letters and Icing"
BLURB = "Every letter has a number, and a byte can be written as two hex digits. The code card on the counter has both."

SLIPS = [
    letter("HI", "child", "A cake that says HI, please. It is for my window.", "It says HI! I practised reading it all the way home."),
    icing("3C", "tailor", "Icing colour 3C, to match a coat lining. One half for each digit.", "A perfect match. Nobody will ever look, but I will know."),
    letter("BUN", "sweeper", "A cake that says BUN, so there is no confusion.", "Very clear. No confusion whatsoever."),
    icing("A7", "cartographer", "Icing colour A7, the colour of rivers on my maps.", "Your shop goes on the map in that very colour."),
    letter("PIE", "conductor", "A cake that says PIE. Yes, a cake. The band enjoys a joke.", "The band laughed in three time."),
    icing("F5", "watch", "Icing colour F5, the colour my lamp makes on the fog.", "I will see it from across the square."),
    letter("OVEN", "keeper", "A cake that says OVEN, for the one that keeps you warm all night.", "From one night worker to another. Sleep well, when you do."),
]
