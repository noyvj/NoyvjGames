"""R4-PX-9: a dry line in the margin of every crew log entry."""
import re

import story


def test_every_entry_has_its_own_aside():
    assert set(story.ASIDES) == {"brief"} | {b["id"] for b in story.BEATS}
    view = story.view({p: True for p in ("pulse", "compound", "bridge", "tally", "turning")})
    assert view["brief"]["aside"] and all(b["aside"] == story.ASIDES[b["id"]] for b in view["beats"])
    assert len(set(story.ASIDES.values())) == len(story.ASIDES)


def test_asides_keep_the_house_style_and_stay_off_health_and_answers():
    from test_story import FORBIDDEN
    pattern = re.compile(r"\b(" + "|".join(FORBIDDEN) + r")\b", re.IGNORECASE)
    for text in story.ASIDES.values():
        assert "—" not in text and "!" not in text and not pattern.search(text), text
        for word in ("mental", "therap", "depress", "anxi", "sanity", "lonely", "stress", "suicid"):
            assert word not in text.lower(), text
