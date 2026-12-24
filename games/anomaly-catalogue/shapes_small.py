"""Anomaly Catalogue -- drawings of the small things that sit on tables, and the two special marks (noise and shadow)."""

from draw import DARK, GLOW, INK, TONES, circle, ellipse, line, path, poly, rays, rect, text


def mug(w, h, o):
    out = rect(w * .14, h * .26, w * .52, h * .74, TONES["d"], 3)
    out += path("M%s %sQ%s %s %s %s" % (w * .66, h * .4, w, h * .56, w * .66, h * .8), "none", ' stroke-width="3"')
    if o["variant"] == "steam":
        out += "".join(path("M%s %sq5 -5 0 -10t0 -8" % (w * f, h * .24)) for f in (.28, .5))
    return out


def bell(w, h, o):
    out = path("M%s %sQ%s %s %s %sZ" % (w * .12, h * .82, w * .5, -h * .2, w * .88, h * .82), TONES["e"]) + rect(w * .06, h * .82, w * .88, h * .18, TONES["b"])
    return out + (circle(w / 2, h * .26, 3, INK) if o["variant"] != "nobutton" else "")


def book(w, h, o):
    if o["variant"] == "open":
        pages = "M%s %sQ%s %s %s %sQ%s %s %s %sL%s %sL%s %sZ" % (0, h * .5, w * .25, h * .3, w / 2, h * .6, w * .75, h * .3, w, h * .5, w, h, 0, h)
        return path(pages, "#9fb0b6") + line(w / 2, h * .6, w / 2, h)
    return rect(w * .06, h * .52, w * .88, h * .2, TONES["a"]) + rect(0, h * .74, w, h * .26, TONES["d"]) + line(w * .1, h * .87, w * .9, h * .87)


def radio(w, h, o):
    out = rect(0, h * .36, w, h * .64, TONES["a"], 3) + circle(w * .3, h * .68, h * .18, DARK) + rect(w * .56, h * .5, w * .32, h * .16, GLOW if o["lit"] else DARK)
    out += line(w * .8, h * .36, w * .96, 0) if o["variant"] != "noaerial" else ""
    if o["lit"]:
        out += rays(w * .72, h * .36, 3, 3, 80, 230, 6)
    return out


def headphones(w, h, o):
    return (path("M%s %sQ%s %s %s %s" % (w * .16, h * .7, w * .5, -h * .2, w * .84, h * .7), "none", ' stroke-width="4"')
            + rect(w * .06, h * .58, w * .24, h * .42, TONES["d"], 5) + rect(w * .7, h * .58, w * .24, h * .42, TONES["d"], 5))


def kettle(w, h, o):
    out = path("M%s %sQ%s %s %s %sL%s %sZ" % (w * .14, h, w * .22, h * .24, w * .7, h * .36, w * .78, h), TONES["f"])
    out += path("M%s %sQ%s %s %s %s" % (w * .3, h * .36, w * .46, -h * .06, w * .66, h * .34), "none", ' stroke-width="4"')
    return out + line(w * .7, h * .56, w * .98, h * .28, ' stroke-width="4"')


def bowl(w, h, o):
    out = path("M%s %sQ%s %s %s %sZ" % (w * .04, h * .42, w * .5, h * 1.5, w * .96, h * .42), TONES["c"])
    if o["variant"] == "spoon":
        out += line(w * .5, h * .5, w * .86, h * .02, ' stroke-width="4"')
    return out


def bottle(w, h, o):
    level = h * (.74 if o["variant"] == "low" else .46)
    return (rect(w * .3, h * .3, w * .4, h * .7, DARK, 4) + rect(w * .42, h * .06, w * .16, h * .24, DARK) + rect(w * .32, level, w * .36, h * .98 - level, TONES["c"])
            + rect(w * .4, 0, w * .2, h * .08, TONES["e"]))


def tray(w, h, o):
    out = rect(0, h * .76, w, h * .18, TONES["f"], 3) + rect(w * .1, h * .52, w * .34, h * .24, TONES["e"], 3)
    if o["variant"] != "half":
        out += circle(w * .7, h * .62, h * .14, TONES["d"])
    return out


def papers(w, h, o):
    out = poly([(w * .02, h), (w * .14, h * .6), (w * .66, h * .6), (w * .56, h)], "#9fb0b6")
    if o["variant"] == "scattered":
        return out + poly([(w * .46, h * .8), (w * .64, h * .36), (w, h * .5), (w * .84, h * .94)], "#9fb0b6")
    return out + poly([(w * .1, h * .76), (w * .22, h * .46), (w * .74, h * .46), (w * .64, h * .76)], "#b7c5ca")


def lantern(w, h, o):
    out = path("M%s %sQ%s %s %s %s" % (w * .32, h * .22, w * .5, -h * .08, w * .68, h * .22)) + rect(w * .24, h * .22, w * .52, h * .12, TONES["f"])
    out += rect(w * .3, h * .34, w * .4, h * .5, GLOW if o["lit"] else DARK, 3) + rect(w * .22, h * .84, w * .56, h * .16, TONES["f"])
    if o["lit"]:
        out += rays(w / 2, h * .58, w * .28, 3, 40, 160, 6) + rays(w / 2, h * .58, w * .28, 3, 40, -20, 6)
    return out


def can(w, h, o):
    out = rect(w * .26, h * .34, w * .46, h * .66, TONES["a"], 3) + path("M%s %sQ%s %s %s %s" % (w * .3, h * .34, w * .5, 0, w * .66, h * .34), "none", ' stroke-width="3"')
    return out + line(w * .26, h * .8, w * .02, h * .32, ' stroke-width="4"') + ("" if o["variant"] == "norose" else circle(w * .03, h * .3, 4, TONES["f"]))


def seedling(w, h, o):
    out = poly([(w * .28, h * .64), (w * .72, h * .64), (w * .64, h), (w * .36, h)], TONES["b"]) + line(w / 2, h * .64, w / 2, h * .2)
    out += ellipse(w * .34, h * .34, w * .16, h * .09, TONES["c"]) + ellipse(w * .66, h * .24, w * .16, h * .09, TONES["c"])
    if o["variant"] == "flower":
        out += "".join(circle(w * x, h * y, w * .07, "#b07aa0") for x, y in ((.5, .06), (.4, .14), (.6, .14))) + circle(w / 2, h * .12, w * .05, GLOW)
    return out


def cushion(w, h, o):
    out = rect(w * .06, h * .16, w * .88, h * .8, TONES["e"], 10)
    return out + (line(w * .2, h * .34, w * .8, h * .8) + line(w * .8, h * .34, w * .2, h * .8) if o["variant"] == "stitched" else circle(w / 2, h * .56, 3, INK))


def box(w, h, o):
    out = rect(w * .06, h * .3, w * .88, h * .7, TONES["b"]) + line(w * .5, h * .3, w * .5, h * .54)
    if o["variant"] == "open":
        return out + line(w * .06, h * .3, 0, h * .06) + line(w * .94, h * .3, w, h * .06)
    return out + rect(w * .02, h * .2, w * .96, h * .14, TONES["b"])


def drip(w, h, o):
    drop = "M%s %sq7 10 0 12q-7 -2 0 -12Z"
    if o["variant"] == "up":
        return (path(drop % (w * .5, h * .68), "#7fc4e8") + path(drop % (w * .5, h * .36), "#7fc4e8") + path(drop % (w * .5, h * .04), "#7fc4e8")
                + line(w * .3, h * .3, w * .5, h * .14) + line(w * .5, h * .14, w * .7, h * .3))
    return path(drop % (w * .5, h * .04), "#7fc4e8") + path(drop % (w * .5, h * .38), "#7fc4e8") + ellipse(w / 2, h * .9, w * .36, h * .08, "#7fc4e8")


def noise(w, h, o):
    """A sound mark: a dashed ring with a word in it and arcs beside it."""
    word = o["variant"] or "tap"
    out = ellipse(w / 2, h / 2, w * .34, h * .4, DARK, ' stroke-dasharray="4 4"') + text(w / 2, h * .58, word, 11)
    for side, sweep in ((w * .12, 0), (w * .88, 1)):
        out += path("M%s %sA%s %s 0 0 %d %s %s" % (side, h * .24, w * .2, h * .3, sweep, side, h * .76))
    return out


def shadow(w, h, o):
    """A shadow with nothing to cast it: hatched, with a dashed outline so it reads on a dark floor."""
    out = ellipse(w / 2, h * .66, w * .48, h * .32, "#05080a", ' stroke-dasharray="5 4"')
    return out + "".join(line(w * f, h * .5, w * (f - .12), h * .82) for f in (.34, .48, .62, .76, .88))


DRAWINGS = {"mug": mug, "bell": bell, "book": book, "radio": radio, "headphones": headphones, "kettle": kettle, "bowl": bowl, "bottle": bottle,
            "tray": tray, "papers": papers, "lantern": lantern, "can": can, "seedling": seedling, "cushion": cushion, "box": box, "drip": drip,
            "noise": noise, "shadow": shadow}
