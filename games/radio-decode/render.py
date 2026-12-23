"""Radio Decode -- the drawings: the scope trace, the faceted dial and the shift wheel, as SVG strings. All pure; the page only puts them in place."""

import math

import ciphers
import dial


def scope_svg(pos, offset, label):
    """A glowing trace: a clean wave when locked, broken up by static the further the knob is from the station."""
    level = dial.noise_level(offset)
    points = []
    for i in range(101):
        wave = math.sin(i * 0.42 + pos * 0.11) * 20 * (1.0 - level)
        jitter = (dial.speck(i * 3 + pos) - 0.5) * 56 * level
        points.append("%d,%.1f" % (i * 3, 40 - wave - jitter))
    return ('<svg class="rd-scope" viewBox="0 0 300 80" role="img" aria-label="%s" preserveAspectRatio="none">'
            '<path class="rd-grid" d="M0 20H300M0 40H300M0 60H300M75 0V80M150 0V80M225 0V80"/>'
            '<polyline class="rd-trace" points="%s"/></svg>') % (label, " ".join(points))


def _ring(cx, cy, r, sides, turn):
    return [(cx + r * math.cos(turn + 2 * math.pi * i / sides), cy + r * math.sin(turn + 2 * math.pi * i / sides)) for i in range(sides)]


def dial_svg(pos):
    """A low-poly knob whose pointer sweeps 270 degrees over the band."""
    angle = -135 + 270.0 * pos / dial.POS_MAX
    turn = math.radians(angle)
    outer, inner = _ring(50, 50, 46, 12, turn), _ring(50, 50, 27, 6, turn)
    facets = []
    for i in range(12):
        a, b, c = outer[i], outer[(i + 1) % 12], inner[(i // 2) % 6]
        facets.append('<polygon class="rd-facet rd-facet-%d" points="%.1f,%.1f %.1f,%.1f %.1f,%.1f"/>' % (i % 3, a[0], a[1], b[0], b[1], c[0], c[1]))
    cap = " ".join("%.1f,%.1f" % p for p in inner)
    tip = (50 + 42 * math.sin(turn), 50 - 42 * math.cos(turn))
    return ('<svg class="rd-knob" viewBox="0 0 100 100" aria-hidden="true">%s<polygon class="rd-cap" points="%s"/>'
            '<line class="rd-pointer" x1="50" y1="50" x2="%.1f" y2="%.1f"/></svg>') % ("".join(facets), cap, tip[0], tip[1])


def wheel_svg(amount):
    """The shift wheel: outer ring the letters in the signal, inner ring what each one reads as at this setting."""
    parts = ['<svg class="rd-wheel" viewBox="0 0 200 200" role="img" aria-label="Shift wheel at %d: the signal letter A reads as %s">'
             % (amount, ciphers.shift("A", -amount)),
             '<circle class="rd-wheel-outer" cx="100" cy="100" r="96"/><circle class="rd-wheel-inner" cx="100" cy="100" r="74"/>'
             '<circle class="rd-wheel-hub" cx="100" cy="100" r="53"/>']
    for i, c in enumerate(ciphers.ALPHABET):
        a = 2 * math.pi * i / 26 - math.pi / 2
        parts.append('<text class="rd-wheel-signal" x="%.1f" y="%.1f">%s</text>' % (100 + 85 * math.cos(a), 104 + 85 * math.sin(a), c))
        parts.append('<text class="rd-wheel-read" x="%.1f" y="%.1f">%s</text>' % (100 + 63 * math.cos(a), 104 + 63 * math.sin(a), ciphers.shift(c, -amount)))
    parts.append('<text class="rd-wheel-note" x="100" y="96">outer: signal</text><text class="rd-wheel-note" x="100" y="112">inner: reads as</text></svg>')
    return "".join(parts)
