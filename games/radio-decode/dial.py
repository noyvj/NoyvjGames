"""Radio Decode -- the dial, the static and the frequencies. Everything here is a pure function of the dial position: nothing drifts by itself, nothing
reads a clock and nothing is random. "Drift" is only how far the knob is from a station."""

POS_MAX = 200          # the knob goes from 0 to 200 in each band
LOCK = 1               # this close to a station the signal is clean and captured
FADE = 14              # this far and further there is only static
BASE_KHZ = (3100, 4200, 5300, 6400, 7500)
KHZ_PER_STEP = 2
GLYPHS = "░▒▓"


def khz(band_index, pos):
    return BASE_KHZ[band_index] + pos * KHZ_PER_STEP


def nearest(positions, pos):
    """-> (index of the nearest station, how far the knob is from it). Ties go to the lower station."""
    best = min(range(len(positions)), key=lambda i: (abs(positions[i] - pos), i))
    return best, abs(positions[best] - pos)


def noise_level(offset):
    """0.0 (clean) up to 1.0 (static only)."""
    if offset <= LOCK:
        return 0.0
    return min(1.0, (offset - LOCK) / float(FADE - LOCK))


def speck(i):
    """A fixed number from 0 to 0.99 for character i: which characters the static eats first. Not random."""
    return ((i * 53 + 17) % 101) / 101.0


def garble(text, level):
    """`text` with a `level` share of its visible characters replaced by static. Spaces stay, so the shape of a signal shows through."""
    out = []
    for i, c in enumerate(text):
        out.append(GLYPHS[(i * 7) % len(GLYPHS)] if c != " " and speck(i) < level else c)
    return "".join(out)


def strength_words(offset):
    level = noise_level(offset)
    if offset <= LOCK:
        return "Locked on: the signal is clean."
    if level >= 1.0:
        return "Only static here."
    if level > 0.55:
        return "Something very faint under the static."
    if level > 0.25:
        return "A signal, drifting. Turn a little more."
    return "Almost there."
