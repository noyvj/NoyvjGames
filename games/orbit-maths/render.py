"""Orbit Maths -- the little low-poly pictures, drawn as SVG strings. Every shape takes a CSS class, so the two themes and high contrast colour them.
The pictures are decoration (aria-hidden): everything a player needs is written on the sheet."""

_VIEW = 'viewBox="0 0 320 110" class="om-scene" aria-hidden="true" focusable="false" preserveAspectRatio="xMidYMid meet"'


def _poly(cls, pts):
    return '<polygon class="%s" points="%s"/>' % (cls, " ".join("%d,%d" % p for p in pts))


def _line(cls, x1, y1, x2, y2):
    return '<line class="%s" x1="%d" y1="%d" x2="%d" y2="%d"/>' % (cls, x1, y1, x2, y2)


def _dot(cls, x, y, r):
    return '<circle class="%s" cx="%d" cy="%d" r="%d"/>' % (cls, x, y, r)


def _ground():
    return _poly("f-c", [(0, 98), (60, 92), (130, 100), (210, 93), (320, 99), (320, 110), (0, 110)])


def _stars():
    return "".join(_dot("f-star", x, y, 1) for x, y in ((22, 14), (70, 30), (150, 10), (232, 24), (298, 12), (262, 52), (44, 58)))


def _rocket(x, y, s=1.0):
    def p(px, py):
        return (int(x + px * s), int(y + py * s))
    return (_poly("f-b", [p(0, -46), p(10, -28), p(-10, -28)]) + _poly("f-a", [p(-10, -28), p(10, -28), p(10, 22), p(-10, 22)])
            + _poly("f-d", [p(0, -28), p(10, -28), p(10, 22), p(0, 22)]) + _poly("f-b", [p(-10, 4), p(-20, 24), p(-10, 22)])
            + _poly("f-b", [p(10, 4), p(20, 24), p(10, 22)]) + _dot("f-glass", int(x), int(y - 14 * s), max(2, int(4 * s))))


def _tank(x, w, h, level):
    top = 92 - h
    fill = int(h * level)
    return (_poly("f-a", [(x, top + 6), (x + w // 2, top), (x + w, top + 6), (x + w, 92), (x, 92)])
            + _poly("f-lit", [(x + 4, 92 - fill), (x + w - 4, 92 - fill), (x + w - 4, 88), (x + 4, 88)]) + _line("f-line", x, top + 6, x + w, top + 6))


def _pad():
    return (_rocket(160, 68) + _poly("f-b", [(130, 92), (190, 92), (182, 82), (138, 82)]) + _poly("f-d", [(198, 92), (206, 92), (206, 22), (198, 22)])
            + "".join(_line("f-line", 198, y, 182, y + 10) for y in (30, 48, 66)))


def _tanks():
    return _tank(48, 52, 70, 0.6) + _tank(134, 52, 58, 0.85) + _tank(220, 52, 46, 0.4) + _line("f-line", 100, 80, 134, 80) + _line("f-line", 186, 80, 220, 80)


def _fins():
    return (_poly("f-a", [(70, 92), (140, 92), (140, 20)]) + _poly("f-d", [(110, 92), (140, 92), (140, 50)]) + _line("f-line", 60, 20, 60, 92)
            + _line("f-line", 56, 20, 64, 20) + _line("f-line", 56, 92, 64, 92) + _poly("f-b", [(210, 92), (246, 92), (246, 56)]))


def _crates():
    box = lambda x, y, s: _poly("f-a", [(x, y), (x + s, y), (x + s, y + s), (x, y + s)]) + _poly("f-b", [(x, y), (x + 8, y - 8), (x + s + 8, y - 8), (x + s, y)]) \
        + _poly("f-d", [(x + s, y), (x + s + 8, y - 8), (x + s + 8, y + s - 8), (x + s, y + s)])
    person = lambda x: _dot("f-glass", x, 62, 6) + _poly("f-b", [(x - 8, 92), (x - 4, 70), (x + 4, 70), (x + 8, 92)])
    return box(60, 60, 32) + box(94, 66, 26) + box(70, 28, 24) + person(180) + person(210) + person(240)


def _crawler():
    return (_poly("f-b", [(70, 72), (230, 72), (222, 84), (78, 84)]) + _dot("f-d", 100, 88, 8) + _dot("f-d", 150, 88, 8) + _dot("f-d", 200, 88, 8)
            + _rocket(160, 40, 0.75) + _line("f-line", 16, 92, 58, 92) + _poly("f-lit", [(62, 92), (50, 86), (50, 98)]))


def _climb():
    return (_stars() + _rocket(190, 52, 0.95) + _poly("f-flame", [(180, 74), (190, 104), (200, 74)])
            + "".join(_line("f-line", 60, y, 100, y) for y in (26, 48, 70, 92)) + _line("f-line", 100, 14, 100, 92))


def _engine():
    bell = _poly("f-a", [(138, 26), (182, 26), (200, 66), (120, 66)]) + _poly("f-d", [(160, 26), (182, 26), (200, 66), (160, 66)])
    return (_poly("f-b", [(140, 8), (180, 8), (180, 26), (140, 26)]) + bell + _poly("f-flame", [(126, 66), (194, 66), (160, 106)])
            + _poly("f-lit", [(146, 66), (174, 66), (160, 90)]))


def _scales():
    return (_line("f-line", 160, 20, 160, 92) + _line("f-line", 80, 36, 240, 36) + _poly("f-b", [(140, 92), (180, 92), (160, 76)])
            + _poly("f-a", [(52, 36), (108, 36), (80, 66)]) + _poly("f-d", [(212, 36), (268, 36), (240, 66)]))


def _orbit():
    return (_stars() + _dot("f-d", 160, 55, 30) + _poly("f-c", [(142, 40), (166, 30), (182, 48), (160, 56)])
            + '<ellipse class="f-ring" cx="160" cy="55" rx="100" ry="34"/>' + _poly("f-lit", [(258, 48), (270, 55), (258, 62)]) + _rocket(62, 55, 0.35))


def _transfer():
    return (_stars() + _dot("f-d", 60, 62, 22) + _dot("f-b", 262, 46, 12) + '<path class="f-ring" d="M 82 62 C 120 4 210 6 250 46"/>'
            + _rocket(160, 30, 0.35))


def _moon():
    return (_stars() + _dot("f-a", 240, 48, 30) + _dot("f-c", 228, 38, 6) + _dot("f-c", 250, 60, 4) + _dot("f-d", 64, 72, 22) + _line("f-line", 92, 68, 202, 52)
            + _rocket(150, 58, 0.4))


def _station():
    wing = lambda x: _poly("f-b", [(x, 34), (x + 60, 34), (x + 60, 76), (x, 76)]) + _line("f-line", x + 20, 34, x + 20, 76) + _line("f-line", x + 40, 34, x + 40, 76)
    return _stars() + wing(30) + wing(230) + _line("f-line", 90, 55, 230, 55) + _poly("f-a", [(132, 40), (188, 40), (200, 55), (188, 70), (132, 70), (120, 55)])


def _radio():
    return (_stars() + _poly("f-a", [(70, 92), (96, 92), (90, 62), (76, 62)]) + _poly("f-d", [(52, 44), (112, 30), (96, 66)]) + _line("f-line", 86, 46, 112, 14)
            + _dot("f-glass", 112, 14, 4) + "".join('<path class="f-ring" d="M %d 14 q 14 14 0 30"/>' % x for x in (138, 158, 178)) + _rocket(262, 56, 0.7))


SCENES = {"pad": _pad, "tanks": _tanks, "fins": _fins, "crates": _crates, "crawler": _crawler, "climb": _climb, "engine": _engine, "scales": _scales,
          "orbit": _orbit, "transfer": _transfer, "moon": _moon, "station": _station, "radio": _radio}


def scene(kind):
    ground = "" if kind in ("orbit", "transfer", "moon", "station", "climb") else _ground()
    return "<svg %s>%s%s</svg>" % (_VIEW, ground, SCENES.get(kind, _pad)())
