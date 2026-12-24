"""The twelve kinds of mistake, in the order they are always listed (so a button's place gives no clue)."""

KINDS = (
    ("few", "Too few examples", "The pile is so small that chance patterns look like rules."),
    ("unbalanced", "Unbalanced examples", "One answer turns up far more often, so Pip leans toward it."),
    ("wrong_label", "Wrong label", "One of the examples was given the wrong answer."),
    ("spurious", "Spurious pattern", "Pip learned the background or the setting, not the thing."),
    ("never_seen", "Never seen this", "The new one is outside everything in the pile."),
    ("words", "Words, not meaning", "Pip matched words and missed what the sentence means."),
    ("overconfident", "Overconfident", "The evidence points both ways, but Pip sounds certain."),
    ("ambiguous", "Ambiguous question", "The question can mean two things, and Pip silently picked one."),
    ("old_data", "Old data", "The world changed after the examples were collected."),
    ("leaked", "Leaked answer", "A detail written by someone who already knew the answer gave it away."),
    ("biased", "Biased sample", "The examples of one answer were all of one sort."),
    ("right_wrong", "Right for the wrong reason", "The answer is right, but the reason behind it is not."),
)
IDS = tuple(k[0] for k in KINDS)
NAME = {k: n for k, n, _a in KINDS}
ABOUT = {k: a for k, _n, a in KINDS}


def ordered(ids):
    return [k for k in IDS if k in ids]
