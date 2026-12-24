"""Binary Bakery -- chapter 2, Six Trays (0 to 63): seven slips."""

from slips import exact

TITLE = "Six Trays"
BLURB = "Two bigger trays join the rack: 32 and 16. Now anything up to sixty-three."

SLIPS = [
    exact(6, 20, "teacher", "20 buns for the night class. Sums are easier with a bun.", "They learned a great deal and left no crumbs."),
    exact(6, 27, "driver", "27 rolls for the depot, one each.", "Every driver waved at your window on the way out."),
    exact(6, 33, "astronomer", "33 almond buns. It is a long, clear night.", "Cloud came over at the last one. Perfect timing."),
    exact(6, 42, "librarian", "42 seed rolls for the late readers.", "Quietly eaten, as is proper."),
    exact(6, 48, "porter", "48 buns for the ward's night staff.", "The kettle is already on. Thank you."),
    exact(6, 57, "radio", "57 cheese rolls for the radio station and its friends.", "We read your name out, softly, between songs."),
    exact(6, 63, "harbour", "63 rolls for the boats. All six trays, please.", "The boats will come home for more."),
]
