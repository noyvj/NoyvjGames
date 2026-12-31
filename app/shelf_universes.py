"""Universes: sets of films that TMDB does not keep as one collection (planning/shelf-plan.md). Data only.
To add one, add a rule here; no other code changes. A rule is found at runtime with TMDB's discover call:
every film that has the keyword, is from the company, runs at least `min_runtime` minutes and is in none
of `without_genres` (99 documentary, 10770 TV movie), so shorts, one-shots and making-of films stay out.
`include` and `exclude` are TMDB movie ids that override the rule; add an id only after checking it on
themoviedb.org.

Films only for now. Shows go on a second shelf of the same universe in the TV step: add the TV rule as a
new key (for example "tv") rather than changing these.
"""

UNIVERSES = (
    {
        "key": "mcu",
        "name": "Marvel Cinematic Universe",
        # themoviedb.org/keyword/180547 "marvel cinematic universe (mcu)" and /company/420 "Marvel Studios",
        # both checked on the public pages on 2027-01-01.
        "keyword_id": 180547,
        "company_id": 420,
        "min_runtime": 60,
        "without_genres": (99, 10770),
        "include": (),
        "exclude": (),
    },
)
