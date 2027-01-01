"""Universes: sets of films that TMDB does not keep as one collection (planning/shelf-plan.md). Data only.
To add one, add a rule here; no other code changes. Collections lists them first, in this order.

A rule is found at runtime with TMDB's discover call: every film from one of `company_ids` that runs at
least `min_runtime` minutes and is in none of `without_genres` (16 animation, 99 documentary, 10770 TV
movie), so shorts, one-shots and making-of films stay out. Optional: `keyword_id` it must have,
`without_keyword_id` it must not have, and `release_types` in `region` (2 and 3 are a cinema release, so
films that went straight to disc or streaming stay out).

`in_order` marks a universe that is one continuing story, so For you may offer "next in" it; the others gather
many unrelated runs, whose own TMDB series already do that.

`include` and `exclude` are TMDB movie ids that override the rule: `include` films are always in (whatever
the rule says, and even if TMDB lists them under none of the companies), `exclude` films never are. Add an
id only after checking it on themoviedb.org. Every id and company below was checked there on 2027-01-01.

Films only for now. Shows go on a second shelf of the same universe in the TV step: add the TV rule as a
new key (for example "tv") rather than changing these.
"""

# themoviedb.org/keyword/180547 "marvel cinematic universe (mcu)".
MCU_KEYWORD = 180547

UNIVERSES = (
    {
        "key": "mcu",
        "name": "Marvel Cinematic Universe",
        "keyword_id": MCU_KEYWORD,
        "company_ids": (420,),                 # Marvel Studios
        "min_runtime": 60,
        "without_genres": (99, 10770),
        "in_order": True,                      # one story: For you may suggest its next film
        "include": (),
        "exclude": (),
    },
    {
        "key": "dc",
        "name": "DC films",
        "company_ids": (429, 128064, 9993, 184898),      # DC, DC Films, DC Entertainment, DC Studios
        "release_types": (2, 3),
        "region": "US",
        "min_runtime": 60,
        "without_genres": (16, 99, 10770),
        "include": (
            2661,                                        # Batman (1966)
            1924, 8536, 9531, 11411,                     # Superman I to IV
            9651, 17918, 19142,                          # Supergirl (1984), Swamp Thing, its Return
            268, 364, 414, 415,                          # Batman to Batman & Robin
            14919,                                       # Mask of the Phantasm
            8854, 314, 561, 1452,                        # Steel, Catwoman, Constantine, Superman Returns
            272, 155, 49026,                             # Nolan's three
            13183, 20533, 44912, 49521,                  # Watchmen, Jonah Hex, Green Lantern, Man of Steel
            209112, 297761, 297762, 141052, 297802, 287947,     # the DCEU up to Shazam!
            475557, 495764, 464052, 436969, 414906,      # Joker to The Batman
            436270, 594767, 298618, 565770, 572802,      # Black Adam to the Lost Kingdom
            324849, 474395, 539681,                      # animated cinema films
            889737, 1061474, 1081003, 1400940,           # Joker 2, Superman, Supergirl, Clayface
        ),
        "exclude": (                                     # published by DC's other imprints, not DC heroes
            59, 4147,                                    # A History of Violence, Road to Perdition
            752, 2270,                                   # V for Vendetta, Stardust
            39514, 146216, 34813, 487680,                # RED, RED 2, The Losers, The Kitchen
        ),
    },
    {
        "key": "marvel-other",
        "name": "Marvel, outside the MCU",
        "company_ids": (7505, 19551, 11106, 420),  # Marvel Entertainment, Enterprises, Knights, Studios
        "without_keyword_id": MCU_KEYWORD,
        "release_types": (2, 3),
        "region": "US",
        "min_runtime": 60,
        "without_genres": (16, 99, 10770),
        "include": (
            10658,                                       # Howard the Duck
            36647, 36586, 36648,                         # Blade
            36657, 36658, 36668, 2080, 49538, 76170, 127585, 246655, 263115, 320288, 340102,   # X-Men
            293660, 383498,                              # Deadpool 1 and 2
            557, 558, 559, 1930, 102382,                 # Sony's Spider-Man
            324857, 569094,                              # the Spider-Verse films
            335983, 580489, 912649, 526896, 634492, 539972,     # Venom, Morbius, Madame Web, Kraven
            9480, 9947, 1927, 7220, 13056, 1250, 71676,  # Daredevil, Elektra, Hulk, Punisher, Ghost Rider
            9738, 1979, 166424,                          # Fantastic Four
        ),
        "exclude": (
            533535,                                      # Deadpool & Wolverine is in the MCU
            567604,                                      # Once Upon a Deadpool: Deadpool 2 again
            8867,                                        # The Punisher (1989): straight to video in the US
            18882, 332016, 22059,                        # Man-Thing (TV premiere), the unreleased 1994 film
        ),
    },
)
