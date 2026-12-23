"""Radio Decode, band 3: Shifted Voices (the shift wheel and the mirror alphabet). Wren starts moving letters about, out of an old habit, and says more
than before. Original fiction written for this game."""


def _shift(n):
    return (("shift", {"shift": n}),)


_MIRROR = (("mirror", {}),)

BAND = {
    "name": "Shifted Voices",
    "blurb": "The letters have moved. Words still have their shapes, so the shapes are a place to start.",
    "positions": (22, 39, 55, 74, 92, 110, 128, 148, 170, 192),
    "messages": (
        {"id": "s01", "title": "Moving letters", "layers": _shift(3),
         "plain": "Someone else may be listening, so I will move my letters along.",
         "after": "Who else would be listening? Nobody, probably. Still."},
        {"id": "s02", "title": "An old habit", "layers": _shift(7),
         "plain": "Do not be alarmed. It is only an old habit from the post.",
         "after": "Wren learned it from whoever had the post before."},
        {"id": "s03", "title": "The lights", "layers": _shift(11),
         "plain": "I miss the harbour lights. I can name every one of them.",
         "after": "There is a long pause after this one. You wait it out."},
        {"id": "s04", "title": "In a mirror", "layers": _MIRROR,
         "plain": "This one is written in a mirror. Read the alphabet backwards.",
         "after": "Kind of Wren to say so, inside the very message that needs it."},
        {"id": "s05", "title": "On the last boat", "layers": _shift(19),
         "plain": "My sister thinks I am fine. I told her so on the last boat.",
         "after": "You do not copy this one onto anything except the Logbook."},
        {"id": "s06", "title": "Loud quiet", "layers": _MIRROR,
         "plain": "I am fine, mostly. Some nights the quiet is very loud.",
         "after": "The word mostly is doing a lot of work."},
        {"id": "s07", "title": "Guessing", "layers": _shift(5),
         "plain": "I guessed your weather wrong again. Was it snow where you are?",
         "after": "It was not snow. You wish you could tell them."},
        {"id": "s08", "title": "Patient", "layers": _MIRROR,
         "plain": "If you can read this, you are patient, and I am glad of it.",
         "after": "You were not sure you were patient until now."},
        {"id": "s09", "title": "The calendar", "layers": _shift(23),
         "plain": "The relief boat is not due until spring. I keep the calendar.",
         "after": "A date to hold on to, a long way off."},
        {"id": "s10", "title": "Reading slowly", "layers": _MIRROR,
         "plain": "Thank you for reading slowly. Nobody has done that in a while.",
         "after": "The carrier stays up a moment longer, then lets go."},
    ),
}
