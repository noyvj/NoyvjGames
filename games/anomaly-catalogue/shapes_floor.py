"""Anomaly Catalogue -- drawings of the things that stand on the floor."""

from draw import DARK, GLOW, INK, TONES, circle, ellipse, line, path, poly, rays, rect


def table(w, h, o):
    out = rect(0, 0, w, h * .14, TONES["b"], 2)
    out += rect(w * .08, h * .14, 6, h * .86, TONES["b"]) + rect(w * .92 - 6, h * .14, 6, h * .86, TONES["b"])
    if o["variant"] == "drawer":
        out += rect(w * .36, h * .14, w * .28, h * .26, TONES["b"]) + circle(w * .5, h * .27, 2, INK)
    return out


def counter(w, h, o):
    return (rect(0, 0, w, h * .14, TONES["e"], 2) + rect(4, h * .14, w - 8, h * .86, TONES["a"])
            + "".join(line(w * i / 4, h * .2, w * i / 4, h * .94) for i in range(1, 4)))


def sink(w, h, o):
    out = rect(0, h * .42, w, h * .1, TONES["f"], 2) + rect(6, h * .52, w - 12, h * .48, TONES["a"]) + line(w / 2, h * .56, w / 2, h * .96)
    return out + path("M%s %sL%s %sQ%s %s %s %sL%s %s" % (w * .62, h * .42, w * .62, h * .14, w * .62, h * .04, w * .5, h * .04, w * .5, h * .14),
                      "none", ' stroke-width="4"')


def chair(w, h, o):
    if o["variant"] == "oneleg":
        return rect(w * .14, 0, w * .14, h * .56, TONES["d"]) + rect(w * .14, h * .5, w * .72, h * .12, TONES["d"]) + rect(w * .46, h * .62, 6, h * .38, TONES["d"])
    out = rect(w * .14, 0, w * .14, h * .56, TONES["d"])
    out += rect(w * .14, h * .5, w * .72, h * .12, TONES["d"]) + line(w * .2, h * .62, w * .2, h) + line(w * .8, h * .62, w * .8, h)
    if o["variant"] == "arms":
        out += line(w * .28, h * .3, w * .8, h * .3) + line(w * .8, h * .3, w * .8, h * .5)
    return out


def stool(w, h, o):
    top = ellipse(w / 2, h * .16, w * .36, h * .12, TONES["e"])
    legs = line(w * .28, h * .24, w * .16, h) + line(w * .72, h * .24, w * .84, h) + line(w * .5, h * .28, w * .5, h * .94)
    return top + legs + (line(w * .24, h * .64, w * .76, h * .64) if o["variant"] != "plain" else "")


def bench(w, h, o):
    out = rect(0, h * .44, w, h * .16, TONES["b"], 2) + line(w * .1, h * .6, w * .1, h) + line(w * .9, h * .6, w * .9, h)
    out += line(w * .1, h * .44, w * .1, h * .1) + line(w * .9, h * .44, w * .9, h * .1) + rect(0, h * .04, w, h * .14, TONES["b"], 2)
    if o["variant"] == "slat":
        out += rect(0, h * .24, w, h * .1, TONES["b"], 2)
    return out


def bed(w, h, o):
    out = rect(0, 0, w * .08, h, TONES["b"]) + rect(w * .92, h * .34, w * .08, h * .66, TONES["b"]) + rect(w * .08, h * .48, w * .84, h * .24, TONES["f"])
    out += rect(w * .1, h * .3, w * .2, h * .18, "#9fb0b6", 5)
    if o["variant"] == "rumpled":
        return out + path("M%s %sQ%s %s %s %sQ%s %s %s %sQ%s %s %s %sL%s %sL%s %sZ" % (
            w * .34, h * .48, w * .42, h * .14, w * .5, h * .46, w * .58, h * .24, w * .68, h * .5, w * .8, h * .18, w * .92, h * .46,
            w * .92, h * .72, w * .34, h * .72), TONES["a"])
    return out + rect(w * .36, h * .42, w * .56, h * .3, TONES["a"], 3)


def sofa(w, h, o):
    out = rect(w * .06, 0, w * .88, h * .5, TONES["d"], 8) + rect(w * .06, h * .45, w * .88, h * .35, TONES["d"], 4)
    out += rect(0, h * .24, w * .12, h * .62, TONES["d"], 5) + rect(w * .88, h * .24, w * .12, h * .62, TONES["d"], 5)
    out += line(w * .16, h * .8, w * .16, h) + line(w * .84, h * .8, w * .84, h)
    return out + line(w / 2, h * .45, w / 2, h * .8)


def plant(w, h, o):
    pot = poly([(w * .24, h * .68), (w * .76, h * .68), (w * .66, h), (w * .34, h)], TONES["b"])
    v = o["variant"] or "leafy"
    if v == "bare":
        return pot + line(w / 2, h * .68, w / 2, h * .16) + line(w / 2, h * .46, w * .24, h * .26) + line(w / 2, h * .36, w * .76, h * .14)
    out = pot + line(w / 2, h * .68, w / 2, h * .2)
    out += "".join(ellipse(w * x, h * y, w * .2, h * .09, TONES["c"]) for x, y in ((.3, .5), (.7, .42), (.32, .28), (.66, .2), (.5, .1)))
    if v == "fruit":
        out += circle(w * .28, h * .38, w * .08, "#a2553f") + circle(w * .74, h * .3, w * .08, "#a2553f") + circle(w * .54, h * .55, w * .08, "#a2553f")
    return out


def planter(w, h, o):
    return rect(0, h * .2, w, h * .2, TONES["b"], 2) + rect(6, h * .4, w - 12, h * .42, TONES["b"]) + line(12, h * .82, 12, h) + line(w - 12, h * .82, w - 12, h)


def bin_(w, h, o):
    body = poly([(w * .2, h * .2), (w * .8, h * .2), (w * .72, h), (w * .28, h)], TONES["f"]) + line(w * .42, h * .32, w * .44, h * .9) + line(
        w * .58, h * .32, w * .56, h * .9)
    if o["variant"] == "nolid":
        return body + line(w * .28, h * .2, w * .36, h * .04) + line(w * .36, h * .04, w * .5, h * .2)
    return body + rect(w * .14, h * .08, w * .72, h * .12, TONES["f"], 3) + line(w * .42, h * .04, w * .58, h * .04)


def bucket(w, h, o):
    out = path("M%s %sQ%s %s %s %s" % (w * .16, h * .38, w * .5, -h * .16, w * .84, h * .38))
    return out + poly([(w * .14, h * .36), (w * .86, h * .36), (w * .74, h), (w * .26, h)], TONES["a"]) + ellipse(w / 2, h * .36, w * .36, h * .08, DARK)


def locker(w, h, o):
    if o["variant"] == "open":
        return (rect(0, 0, w, h, DARK) + line(0, h * .34, w, h * .34) + line(0, h * .66, w, h * .66)
                + poly([(w, 0), (w * .66, h * .08), (w * .66, h * .92), (w, h)], TONES["f"]) + rect(w * .12, h * .46, w * .3, h * .2, TONES["e"]))
    out = rect(0, 0, w, h, TONES["f"], 2) + "".join(line(w * .25, h * (.1 + .05 * i), w * .75, h * (.1 + .05 * i)) for i in range(3))
    return out + rect(w * .72, h * .46, w * .08, h * .14, DARK)


def cabinet(w, h, o):
    out = rect(0, 0, w, h, TONES["a"], 2)
    for i in range(3):
        y = h * i / 3
        if o["variant"] == "open" and i == 1:
            out += rect(-6, y + h * .05, w + 12, h * .24, TONES["e"], 2) + line(w * .38, y + h * .17, w * .62, y + h * .17)
            continue
        out += rect(4, y + 4, w - 8, h / 3 - 8, "none") + line(w * .38, y + h / 6, w * .62, y + h / 6)
    return out


def fridge(w, h, o):
    out = rect(0, 0, w, h, "#51707a", 4)
    if o["variant"] == "open":
        return (rect(0, 0, w, h, DARK, 4) + line(0, h * .4, w, h * .4) + line(0, h * .7, w, h * .7) + rect(w * .2, h * .52, w * .18, h * .18, TONES["c"])
                + poly([(w, 0), (w * .68, h * .07), (w * .68, h * .93), (w, h)], "#51707a"))
    return out + line(0, h * .34, w, h * .34) + line(w * .14, h * .12, w * .14, h * .26) + line(w * .14, h * .42, w * .14, h * .64)


def boiler(w, h, o):
    out = rect(w * .06, h * .06, w * .88, h * .94, TONES["b"], 16) + line(w * .06, h * .24, w * .94, h * .24) + line(w * .06, h * .82, w * .94, h * .82)
    if o["variant"] == "open":
        return out + circle(w * .44, h * .55, w * .2, DARK) + ellipse(w * .76, h * .55, w * .08, w * .2, TONES["f"])
    return out + circle(w * .5, h * .55, w * .2, TONES["f"]) + "".join(circle(w * (.5 + .14 * x), h * (.55 + .1 * y), 2, INK) for x, y in ((-1, 0), (1, 0), (0, -1), (0, 1)))


def stairs(w, h, o):
    out = "".join(rect(w * i / 6, h - h * (i + 1) / 7, w / 6, h * (i + 1) / 7, TONES["f"]) for i in range(6))
    if o["variant"] == "norail":
        return out
    return out + line(w * .04, h * .56, w * .92, -h * .04, ' stroke-width="4"') + line(w * .25, h * .42, w * .25, h * .7) + line(w * .7, h * .12, w * .7, h * .4)


def crate(w, h, o):
    out = rect(0, 0, w, h, TONES["b"]) + rect(5, 5, w - 10, h - 10)
    if o["variant"] == "straps":
        return out + line(w * .34, 0, w * .34, h) + line(w * .66, 0, w * .66, h)
    return out + line(5, 5, w - 5, h - 5) + line(w - 5, 5, 5, h - 5)


def barrel(w, h, o):
    out = path("M%s 0Q%s %s %s %sL%s %sQ%s %s %s 0Z" % (w * .2, -w * .02, h / 2, w * .2, h, w * .8, h, w * 1.02, h / 2, w * .8), TONES["b"])
    bands = (.2, .5, .8) if o["variant"] == "three" else (.24, .76)
    return out + "".join(line(w * .1, h * f, w * .9, h * f) for f in bands)


def ladder(w, h, o):
    rungs = 3 if o["variant"] == "three" else 5
    out = line(w * .2, h, w * .34, 0, ' stroke-width="4"') + line(w * .8, h, w * .66, 0, ' stroke-width="4"')
    return out + "".join(line(w * .24 + i * w * .01, h * (i + 1) / (rungs + 1), w * .76 - i * w * .01, h * (i + 1) / (rungs + 1)) for i in range(rungs))


def mop(w, h, o):
    return line(w * .7, 0, w * .4, h * .78, ' stroke-width="4"') + "".join(line(w * .4, h * .76, w * (.14 + .12 * i), h) for i in range(5))


def shoes(w, h, o):
    one = path("M%s %sL%s %sQ%s %s %s %sL%s %sZ" % (0, h, 0, h * .42, w * .26, h * .34, w * .44, h * .8, w * .44, h), TONES["e"])
    if o["variant"] == "one":
        return one
    return one + '<g transform="translate(%s 0)">%s</g>' % (w * .52, one)


def console(w, h, o):
    out = poly([(w * .02, h * .34), (w * .98, h * .34), (w * .9, 0), (w * .1, 0)], TONES["a"]) + rect(w * .02, h * .34, w * .96, h * .66, TONES["f"])
    for i in range(8):
        out += circle(w * (.16 + .097 * i), h * .18, 3.5, GLOW if o["lit"] and i % 2 == 0 else DARK)
    if o["lit"]:
        out += rays(w * .5, 0, 3, 7, 140, 200, 6)
    return out + line(w * .3, h * .66, w * .7, h * .66)


def floorlamp(w, h, o):
    out = line(w / 2, h * .26, w / 2, h * .95) + ellipse(w / 2, h * .96, w * .26, h * .04, TONES["f"])
    out += poly([(w * .28, 0), (w * .72, 0), (w * .9, h * .28), (w * .1, h * .28)], GLOW if o["lit"] else TONES["e"])
    if o["lit"]:
        out += rays(w / 2, h * .3, w * .2, 5, 130, 25, h * .1)
    return out


def pump(w, h, o):
    out = rect(w * .08, h * .5, w * .84, h * .42, TONES["a"], 6) + line(w * .18, h * .92, w * .18, h) + line(w * .82, h * .92, w * .82, h)
    out += circle(w * .32, h * .34, h * .2, TONES["f"]) + circle(w * .32, h * .34, h * .06, INK)
    if o["variant"] == "nopipe":
        return out + circle(w * .72, h * .5, 5, DARK)
    return out + path("M%s %sL%s %sL%s %s" % (w * .72, h * .5, w * .72, h * .14, w * .96, h * .14), "none", ' stroke-width="6"')


DRAWINGS = {"table": table, "counter": counter, "sink": sink, "chair": chair, "stool": stool, "bench": bench, "bed": bed, "sofa": sofa, "plant": plant,
            "planter": planter, "bin": bin_, "bucket": bucket, "locker": locker, "cabinet": cabinet, "fridge": fridge, "boiler": boiler,
            "stairs": stairs, "crate": crate, "barrel": barrel, "ladder": ladder, "mop": mop, "shoes": shoes, "console": console,
            "floorlamp": floorlamp, "pump": pump}
