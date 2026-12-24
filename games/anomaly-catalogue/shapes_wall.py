"""Anomaly Catalogue -- drawings of the things fixed to walls and ceilings. Each is fn(w, h, o) where o is the laid out object."""

from draw import DARK, GLOW, INK, TONES, circle, ellipse, line, path, poly, rays, rect, text


def clock(w, h, o):
    r = min(w, h) / 2
    out = circle(w / 2, h / 2, r, DARK) + "".join(
        line(w / 2 + dx * r * 0.82, h / 2 + dy * r * 0.82, w / 2 + dx * r * 0.95, h / 2 + dy * r * 0.95)
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)))
    cx, cy = w / 2, h / 2
    if o["variant"] == "nohands":
        return out + circle(cx, cy, 2, INK)
    if o["variant"] == "three":
        return out + line(cx, cy, cx + r * 0.5, cy) + line(cx, cy, cx, cy - r * 0.75) + circle(cx, cy, 2, INK)
    if o["variant"] == "threehands":
        return (out + line(cx, cy, cx - r * 0.4, cy - r * 0.35) + line(cx, cy, cx + r * 0.6, cy - r * 0.4)
                + line(cx, cy, cx, cy + r * 0.72) + circle(cx, cy, 2, INK))
    return out + line(cx, cy, cx - r * 0.45, cy - r * 0.3) + line(cx, cy, cx + r * 0.55, cy - r * 0.45) + circle(cx, cy, 2, INK)


def _art(kind, w, h):
    if kind == "boat":
        return path("M%s %sL%s %sL%s %sZ" % (w * .25, h * .62, w * .75, h * .62, w * .65, h * .8), TONES["b"]) + poly(
            [(w * .5, h * .2), (w * .5, h * .58), (w * .72, h * .58)], TONES["f"])
    if kind == "circle":
        return circle(w / 2, h / 2, min(w, h) * .26, TONES["e"])
    if kind == "moon":
        return path("M%s %sA%s %s 0 1 0 %s %sA%s %s 0 1 1 %s %sZ" % (w * .58, h * .2, h * .3, h * .3, w * .58, h * .8,
                                                                     h * .38, h * .38, w * .58, h * .2), TONES["e"])
    return (poly([(w * .1, h * .82), (w * .36, h * .36), (w * .6, h * .82)], TONES["c"])
            + poly([(w * .4, h * .82), (w * .66, h * .5), (w * .9, h * .82)], TONES["a"]) + circle(w * .74, h * .24, h * .09, TONES["e"]))


def picture(w, h, o):
    v = o["variant"] or "hill"
    tilted = v.endswith("-tilted")
    kind = v.replace("-tilted", "")
    body = rect(0, 0, w, h, TONES["b"]) + rect(4, 4, w - 8, h - 8, DARK) + _art(kind, w, h)
    return '<g transform="rotate(16 %s %s)">%s</g>' % (w / 2, h / 2, body) if tilted else body


def window(w, h, o):
    out = rect(0, 0, w, h, "#e8d9a0" if o["lit"] else DARK)
    if o["lit"]:
        out += circle(w * .7, h * .28, h * .12, "#fff6d0") + rays(w * .7, h * .28, h * .16, 8, 360, 0, 6)
    else:
        out += "".join(circle(w * x, h * y, 1.3, INK) for x, y in ((.2, .25), (.34, .6), (.7, .3), (.82, .7)))
    if o["variant"] == "bars":
        out += "".join(line(w * f, 0, w * f, h) for f in (.25, .5, .75))
    else:
        out += line(w / 2, 0, w / 2, h) + line(0, h / 2, w, h / 2)
    return out + rect(-3, h, w + 6, 4, TONES["b"])


def door(w, h, o):
    v = o["variant"]
    out = rect(0, 0, w, h, DARK)
    if v == "open":
        return out + poly([(0, 0), (w * .45, h * .08), (w * .45, h * .94), (0, h)], TONES["a"]) + circle(w * .34, h * .52, 2.5, INK)
    out += rect(2, 2, w - 4, h - 2, TONES["a"]) + rect(w * .16, h * .08, w * .68, h * .3) + rect(w * .16, h * .48, w * .68, h * .42)
    if v != "nohandle":
        out += circle(w * .8, h * .44, 3.5, INK)
    if v == "numbered":
        out += text(w / 2, h * .26, "9", 16)
    return out


def sign(w, h, o):
    out = rect(0, h * .15, w, h * .7, "#2f5a44" if o["lit"] else DARK, 3)
    if o["lit"]:
        out += rays(w / 2, h * .15, 3, 5, 140, 200, 6)
    left = o["variant"] == "left"
    tip, tail = (w * .18, w * .82) if left else (w * .82, w * .18)
    head = w * .34 if left else w * .66
    return out + line(tail, h / 2, tip, h / 2) + line(tip, h / 2, head, h * .3) + line(tip, h / 2, head, h * .7)


def vent(w, h, o):
    out = rect(0, 0, w, h, TONES["f"], 3)
    if o["variant"] == "upright":
        return out + "".join(line(w * i / 6, 4, w * i / 6, h - 4) for i in range(1, 6))
    return out + "".join(line(4, h * i / 4, w - 4, h * i / 4) for i in range(1, 4))


def switches(w, h, o):
    out = rect(0, 0, w, h, TONES["f"], 3)
    for i in range(3):
        x = w * (i + .5) / 3
        down = o["variant"] == "onedown" and i == 1
        out += line(x, h * .2, x, h * .8) + circle(x, h * (.74 if down else .28), 4, DARK)
    return out


def shelf(w, h, o):
    books = [(.06, .8, "a"), (.2, .65, "d"), (.34, .75, "c"), (.5, .6, "e"), (.66, .8, "f"), (.8, .7, "b")]
    if o["variant"] == "gap":
        books = [b for i, b in enumerate(books) if i != 2]
    if o["variant"] == "lean":
        out = "".join(poly([(w * x, h * .86), (w * (x + .1), h * (.86 - tall)), (w * (x + .2), h * (.86 - tall + .06)),
                            (w * (x + .1), h * .86)], TONES[t]) for x, tall, t in books[:5])
        return out + rect(0, h * .86, w, h * .14, TONES["b"])
    out = "".join(rect(w * x, h * (.86 - tall), w * .11, h * tall, TONES[t]) for x, tall, t in books)
    return out + rect(0, h * .86, w, h * .14, TONES["b"])


def mirror(w, h, o):
    out = ellipse(w / 2, h / 2, w / 2, h / 2, "#24404a") + line(w * .2, h * .32, w * .38, h * .14) + line(w * .28, h * .44, w * .52, h * .2)
    if o["variant"] == "other":
        out += (line(w * .34, h * .46, w * .34, h * .86) + line(w * .34, h * .66, w * .7, h * .66) + line(w * .68, h * .66, w * .68, h * .86)
                + line(w * .34, h * .46, w * .42, h * .46))
    return out


def board(w, h, o):
    out = rect(0, 0, w, h, TONES["b"], 2)
    notes = [(.08, .12, "a"), (.4, .18, "e"), (.7, .1, "c"), (.14, .56, "d"), (.55, .55, "f")]
    if o["variant"] == "fewer":
        notes = notes[:3] + notes[4:]
    for x, y, t in notes:
        out += rect(w * x, h * y, w * .22, h * .3, TONES[t]) + circle(w * (x + .11), h * (y + .05), 1.5, INK)
    return out


def keys(w, h, o):
    out = rect(0, 0, w, h, TONES["f"], 3)
    for i in range(6):
        x, y = w * ((i % 3) + .5) / 3, h * (.18 if i < 3 else .58)
        out += circle(x, y, 2, INK)
        if o["variant"] == "onegone" and i == 4:
            continue
        out += circle(x, y + h * .1, 3.5) + line(x, y + h * .18, x, y + h * .3) + line(x, y + h * .28, x + 4, y + h * .28)
    return out


def phone(w, h, o):
    out = rect(w * .2, h * .18, w * .6, h * .76, TONES["d"], 4)
    out += "".join(circle(w * (.38 + .12 * (i % 3)), h * (.55 + .12 * (i // 3)), 2, INK) for i in range(6))
    if o["variant"] == "offhook":
        return out + path("M%s %sQ%s %s %s %s" % (w * .2, h * .4, -w * .1, h * .7, w * .14, h), "none", ' stroke-dasharray="3 3"') + rect(
            w * .06, h * .84, w * .2, h * .16, TONES["d"], 4)
    return out + rect(w * .1, h * .02, w * .8, h * .2, TONES["d"], 6)


def extinguisher(w, h, o):
    x = w * .3
    return (rect(x, h * .22, w * .4, h * .76, "#8d3f37", 6) + rect(w * .4, h * .08, w * .2, h * .14, TONES["f"])
            + path("M%s %sQ%s %s %s %s" % (w * .6, h * .12, w * .95, h * .2, w * .8, h * .55)) + line(x, h * .45, w * .7, h * .45))


def coat(w, h, o):
    outline = "M%s %sL%s %sL%s %sL%s %sL%s %sL%s %sL%s %sZ" % (
        w * .5, h * .1, w * .82, h * .28, w * .94, h * .86, w * .7, h * .82, w * .7, h, w * .3, h, w * .3, h * .82)
    out = circle(w / 2, h * .06, 3, INK) + path(outline, TONES["a"])
    out += line(w * .5, h * .2, w * .5, h)
    if o["variant"] == "scarf":
        out += path("M%s %sQ%s %s %s %sL%s %s" % (w * .3, h * .2, w * .5, h * .42, w * .66, h * .22, w * .66, h * .7), "none", ' stroke-width="5"')
    return out


def screen(w, h, o):
    out = rect(0, 0, w, h * .84, DARK, 3) + rect(w * .42, h * .84, w * .16, h * .1, TONES["f"]) + rect(w * .28, h * .94, w * .44, h * .06, TONES["f"])
    if not o["lit"]:
        return out
    out += rect(4, 4, w - 8, h * .84 - 8, "#2d6a62")
    if o["variant"] == "graph":
        return out + "".join(rect(w * (.18 + .2 * i), h * (.66 - .12 * i), w * .12, h * (.08 + .12 * i), INK) for i in range(4))
    return out + path("M%s %sL%s %sL%s %sL%s %sL%s %s" % (w * .12, h * .45, w * .34, h * .45, w * .44, h * .18, w * .56, h * .66, w * .66, h * .45)) + line(
        w * .66, h * .45, w * .88, h * .45)


def gauge(w, h, o):
    r = min(w, h) / 2
    out = circle(w / 2, h / 2, r, DARK) + path("M%s %sA%s %s 0 0 1 %s %s" % (w / 2 - r * .7, h / 2, r * .7, r * .7, w / 2 + r * .7, h / 2))
    tip = (w / 2 + r * .6, h / 2 - r * .3) if o["variant"] == "high" else (w / 2 - r * .6, h / 2 - r * .3)
    return out + line(w / 2, h / 2, tip[0], tip[1], ' stroke-width="3.5"') + circle(w / 2, h / 2, 3, INK)


def valve(w, h, o):
    r = min(w, h) * .42
    spokes = 3 if o["variant"] == "three" else 4
    import math
    out = circle(w / 2, h / 2, r, "none", ' stroke-width="4"')
    for i in range(spokes):
        a = math.radians(360 * i / spokes + 45)
        out += line(w / 2, h / 2, w / 2 + r * math.cos(a), h / 2 + r * math.sin(a))
    return out + circle(w / 2, h / 2, r * .25, TONES["d"])


def pipe(w, h, o):
    y, t = h * .34, h * .32
    out = rect(0, y - 4, 6, t + 8, TONES["f"]) + rect(w - 6, y - 4, 6, t + 8, TONES["f"])
    if o["variant"] == "gap":
        out += rect(6, y, w * .3 - 6, t, TONES["a"]) + rect(w * .7, y, w * .3 - 6, t, TONES["a"])
        return out + line(w * .32, y + t / 2, w * .68, y + t / 2, ' stroke-dasharray="2 5" stroke-width="5"')
    out += rect(6, y, w - 12, t, TONES["a"])
    if o["variant"] == "joint":
        out += rect(w * .42, y - 5, w * .16, t + 10, TONES["e"])
    return out


def jars(w, h, o):
    count = 2 if o["variant"] == "two" else 3
    out = rect(0, h * .88, w, h * .12, TONES["b"])
    for i in range(count):
        x = w * (.06 + .32 * i)
        flipped = o["variant"] == "upside" and i == 1
        body = rect(x, h * .26, w * .24, h * .62, "#2c4f5a", 4) + rect(x + w * .04, h * .14, w * .16, h * .12, TONES["f"])
        body += circle(x + w * .12, h * .62, w * .06, TONES[("c", "e", "d")[i]])
        out += '<g transform="rotate(180 %s %s)">%s</g>' % (x + w * .12, h * .51, body) if flipped else body
    return out


def ceilinglamp(w, h, o):
    out = line(w / 2, 0, w / 2, h * .34) + path("M%s %sL%s %sL%s %sL%s %sZ" % (w * .36, h * .34, w * .64, h * .34, w * .88, h * .68, w * .12, h * .68), TONES["e"])
    if o["lit"]:
        out += circle(w / 2, h * .7, h * .13, GLOW) + rays(w / 2, h * .72, h * .2, 5, 150, 15, h * .14)
    else:
        out += circle(w / 2, h * .7, h * .13, DARK)
    return out


def bulb(w, h, o):
    out = line(w / 2, 0, w / 2, h * .42) + rect(w * .4, h * .36, w * .2, h * .14, TONES["f"])
    out += circle(w / 2, h * .68, h * .18, GLOW if o["lit"] else DARK)
    if o["lit"]:
        out += rays(w / 2, h * .68, h * .24, 7, 210, -15, h * .1)
    return out


def camera(w, h, o):
    out = line(w / 2, 0, w / 2, h * .3) + rect(w * .18, h * .3, w * .5, h * .34, TONES["f"], 4)
    if o["variant"] == "away":
        return out + circle(w * .25, h * .47, h * .1, TONES["a"]) + line(w * .68, h * .47, w * .84, h * .47)
    return out + poly([(w * .68, h * .36), (w * .86, h * .26), (w * .86, h * .7), (w * .68, h * .58)], TONES["a"])


def hanging(w, h, o):
    out = "" if o["variant"] == "nocord" else line(w / 2, 0, w * .22, h * .46) + line(w / 2, 0, w * .78, h * .46)
    out += poly([(w * .18, h * .46), (w * .82, h * .46), (w * .7, h * .76), (w * .3, h * .76)], TONES["b"])
    leaf = 5 if o["variant"] != "trailing" else 9
    out += "".join(ellipse(w * (.26 + .12 * i), h * .42, w * .07, h * .1, TONES["c"]) for i in range(5))
    if leaf > 5:
        out += path("M%s %sQ%s %s %s %s" % (w * .24, h * .6, w * .02, h * .76, w * .14, h)) + "".join(
            ellipse(w * x, h * y, w * .06, h * .05, TONES["c"]) for x, y in ((.1, .72), (.1, .86), (.16, .96)))
    return out


DRAWINGS = {"clock": clock, "picture": picture, "window": window, "door": door, "sign": sign, "vent": vent, "switches": switches, "shelf": shelf,
            "mirror": mirror, "board": board, "keys": keys, "phone": phone, "extinguisher": extinguisher, "coat": coat, "screen": screen,
            "gauge": gauge, "valve": valve, "pipe": pipe, "jars": jars, "ceilinglamp": ceilinglamp, "bulb": bulb, "camera": camera,
            "hanging": hanging}
