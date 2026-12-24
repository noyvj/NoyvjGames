"""Query the Archive -- the invented words the rows are made from: one set for the archive the player reads and a different one for the backup copy.
The counts differ on purpose, so a number typed in by hand is wrong on one of the two. Data only."""

_TEXTS_REAL = {
    "routine": ("Checked the water gauges. All steady.", "Swept the archive aisle.", "Lights dimmed on schedule.", "Counted the ration tins.",
                "Watered the seedling racks.", "Handed over the watch without fuss."),
    "repair": ("Swapped a tired seal on deck four.", "Tightened the pipe clamps in bay two.", "Replaced a filter, old one was grey.",
               "Reset the heat loop after lunch."),
    "medical": ("Bandaged a scraped knuckle.", "Flight sickness, rest and water.", "Routine eye checks done."),
    "sighting": ("Saw a freighter's running lights early.", "Ice glinting past the west window.", "A comet, very faint, above the dock.",
                 "Something tumbled by: a lost glove, we think."),
    "note": ("Coffee is nearly out again.", "Someone left a book in the airlock.", "The cat slept on the chart table.",
             "Reminder: label the spare keys.", "Quiet shift. Good one."),
}

_TEXTS_TWIN = {
    "routine": ("Gauges read normal.", "Mopped the long corridor.", "Switched to night lamps.", "Took stock of the soap.",
                "Fed the hydroponic trays.", "Passed the watch on."),
    "repair": ("Patched a hose on deck one.", "Rewired a panel lamp.", "Cleared dust from the intake.", "Refitted a loose hatch wheel."),
    "medical": ("Plaster for a burnt thumb.", "Headache, sent to bed early.", "Teeth checks all fine."),
    "sighting": ("A tanker passed far off.", "Aurora on the planet below.", "Two bright points near the horizon.", "A drifting cargo strap."),
    "note": ("Tea stocks are low.", "A sock in the filter room.", "Mind the third step.", "Borrowed the big torch.", "Slow day."),
}

VOCAB = {
    "real": {
        "first": ("Arlo Bea Cato Dara Eli Farah Gus Hana Ivo Juno Kai Liv Milo Nia Otis Pia Quinn Rhea Soren Tamsin Uri Vera Wim Xanthe Yara Zed "
                  "Bram Cleo Dov Esme Finn Greta Hal Ines Jude Kora Lars Mina Noor Oren Petra Rafi").split(),
        "last": ("Ashby Brindle Corrow Danner Elsmore Fairlie Garrick Holt Ingle Jessop Kettering Lomax Marsh Nettle Orme Pryor Quill Rudge "
                 "Sayer Thorne Ulmer Vance Wexford Yardley Amsel Birch Coyle Dunmore Ember Frost Gale Heath Ives Juniper Kestle Lark Moss Nash "
                 "Oake Penn").split(),
        "roles": (("engineer", 10), ("medic", 4), ("cook", 3), ("pilot", 5), ("botanist", 5), ("archivist", 3), ("technician", 7), ("steward", 3)),
        "night_engineers": 4,
        "kinds": (("valve", 8), ("seal", 7), ("cable", 6), ("filter", 6), ("pump", 5), ("panel", 4), ("sensor", 4)),
        "materials": "Brass Steel Ceramic Spare Long Short Coated Flexible Heavy Small Copper Woven".split(),
        "bay3_valves": 3,
        "low": (5, 6, 2, 4),
        "unkept": 3,
        "purposes": ("air supplies", "water fittings", "seals and filters", "cable locker", "pump spares", "hull patches", "sensor cases",
                     "odds and ends"),
        "statuses": (("arrived", 27), ("delayed", 11), ("expected", 7)),
        "freighters": ("Marrow", "Lantern", "Osprey", "Vellum", "Tern"),
        "systems": (("air", 8), ("water", 7), ("power", 10), ("heat", 5), ("hull", 9), ("comms", 7)),
        "hour_ends": (1, 71),
        "never_logged": 6,
        "log_count": 62,
        "texts": _TEXTS_REAL,
        "hiss": ("Hiss from the air duct on deck two.", "Heard a faint hiss near the seal store.", "Loose clip found, so no more hissing.",
                 "Night watch reports a hiss"),
        "visitors": ("Ansa Verrill", "Bo Castell", "Cyril Oduya", "Del Morrow", "Effie Stane", "Fitz Amery", "Gil Harbin", "Hedda Voss", "Ilan Pettit",
                     "Jory Blake", "Kit Sorrel", "Lina Ashcroft", "Mort Ebbing", "Nell Quarry", "Osric Tay", "Pim Lowry", "Ruta Kell",
                     "Sabe Northam", "Teo Brant", "Una Fennick", "Viggo Sallis", "Wilma Crane", "Yusuf Orrin", "Zia Marlowe"),
        "visit_ships": ("Kestrel", "Pilgrim", "Vellum", "Tern", "Dunlin"),
        "aboard": 5,
    },
    "twin": {
        "first": ("Ansel Brisa Corin Delphine Emrys Fenna Galen Hollis Isolde Jarek Kestra Lucan Merle Nils Ottilie Perrin Rosalind Stellan Thea "
                  "Ulric Vesna Wendel Ysolt Zephyr Amaris Benno Calla Dashiell Elowen Florian Gwen Hamish Idony Joss Kaspar Liesel Maud Ned "
                  "Olwen Piers").split(),
        "last": ("Aldane Brook Carew Dray Ellery Fenn Grove Hurst Irwin Jarvis Kemp Loxley Mercer Noakes Ockley Pell Reave Stroud Tallis Upton "
                 "Varley Wick Yelland Abbot Burl Croft Dane Edgar Ford Glover Hale Ilsley Judd Keel Lisle Mayhew Norwood Oxley Platt Rook").split(),
        "roles": (("engineer", 9), ("medic", 3), ("cook", 4), ("pilot", 4), ("botanist", 4), ("archivist", 2), ("technician", 8), ("gardener", 3)),
        "night_engineers": 3,
        "kinds": (("valve", 9), ("seal", 8), ("cable", 7), ("filter", 7), ("pump", 6), ("sensor", 6)),
        "materials": "Iron Glass Rubber Field Wide Narrow Lined Braided Light Large Tin Fitted".split(),
        "bay3_valves": 2,
        "low": (5, 6, 3, 1, 4),
        "unkept": 2,
        "purposes": ("galley stores", "lamp spares", "hoses", "seed trays", "suit fittings", "old records", "tool wall", "filters"),
        "statuses": (("arrived", 30), ("delayed", 12), ("expected", 6)),
        "freighters": ("Marrow", "Lantern", "Osprey", "Sable", "Quill", "Tern"),
        "systems": (("air", 9), ("water", 8), ("power", 7), ("heat", 6), ("hull", 8), ("comms", 6)),
        "hour_ends": (2, 66),
        "never_logged": 4,
        "log_count": 58,
        "texts": _TEXTS_TWIN,
        "hiss": ("Hiss by the lower hatch.", "A long hiss from the boiler pipe.", "Hissing fixed with tape."),
        "visitors": ("Abel Trask", "Bryn Osei", "Cora Lind", "Dov Harlan", "Etta Mbeki", "Fay Rowntree", "Gus Tierney", "Hal Brecht", "Iris Cawl",
                     "Jem Sutter", "Kaia Dorr", "Lew Anning", "Mab Ferris", "Noor Ibsen", "Oto Valente", "Pia Grimshaw", "Rex Amadi", "Sunna Pike",
                     "Tal Wynn", "Ursa Kade", "Vic Lomond", "Wes Harrow"),
        "visit_ships": ("Kestrel", "Gannet", "Skua", "Tern"),
        "aboard": 4,
    },
}
