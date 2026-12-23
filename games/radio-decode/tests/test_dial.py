"""The static is a pure function of how far the knob is from a station: nothing drifts by itself and nothing is random."""

import dial


def test_locked_within_one_step_and_only_static_far_away():
    assert dial.noise_level(0) == 0.0 and dial.noise_level(dial.LOCK) == 0.0
    assert 0 < dial.noise_level(2) < dial.noise_level(8) < 1.0
    assert dial.noise_level(dial.FADE) == 1.0 and dial.noise_level(100) == 1.0


def test_nearest_station_and_ties():
    assert dial.nearest((10, 40, 80), 12) == (0, 2)
    assert dial.nearest((10, 40, 80), 25) == (0, 15)      # a tie goes to the lower station
    assert dial.nearest((10, 40, 80), 200) == (2, 120)


def test_static_grows_with_the_level_keeps_spaces_and_is_repeatable():
    text = "01001000 01001001 " * 6
    assert dial.garble(text, 0.0) == text
    half, full = dial.garble(text, 0.5), dial.garble(text, 1.0)
    assert half == dial.garble(text, 0.5) and half != text
    lost = lambda s: sum(1 for c in s if c in dial.GLYPHS)     # noqa: E731
    assert 0 < lost(half) < lost(full) == len(text.replace(" ", ""))
    assert [i for i, c in enumerate(full) if c == " "] == [i for i, c in enumerate(text) if c == " "]


def test_frequencies_and_words():
    assert dial.khz(0, 0) == 3100 and dial.khz(1, 10) == 4220 and len(dial.BASE_KHZ) == 5
    assert "clean" in dial.strength_words(0) and "Only static" in dial.strength_words(50)
    assert len({dial.strength_words(n) for n in (0, 2, 7, 11, 50)}) >= 4
