"""Food Bank -- the drawings: the storeroom (the donated crates that are in date on the chosen day, and a box for every household) and the Pantry
Wall. Plain SVG strings built from game data only; colours come from the stylesheet, and every mark is also a shape or a word."""

import foods
import households
import model

CRATE_W, CRATE_H = 92, 52


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _faceted(x, y, w, h, cls, depth=8):
    """A low-poly crate: front, top and side faces."""
    return ('<polygon class="%s-top" points="%g,%g %g,%g %g,%g %g,%g"/>' % (cls, x, y, x + depth, y - depth, x + w + depth, y - depth, x + w, y)
            + '<polygon class="%s-side" points="%g,%g %g,%g %g,%g %g,%g"/>' % (
                cls, x + w, y, x + w + depth, y - depth, x + w + depth, y + h - depth, x + w, y + h)
            + '<rect class="%s-front" x="%g" y="%g" width="%g" height="%g"/>' % (cls, x, y, w, h))


SHORT_NAMES = {"gfpasta": "GF pasta", "cereal": "Cereal", "chicken": "Chicken", "halalchicken": "Halal chicken", "soup": "Veg soup",
               "babyfood": "Baby food", "applesauce": "Apple sauce", "oats": "Oats", "tomatoes": "Tomatoes"}


def _short_name(food):
    return SHORT_NAMES.get(food, foods.BY_ID[food]["name"])


def storeroom(week, plan, result, day, selected, stock, ghost):
    """`stock` is [(food, units left, good until)] for donations in date on `day`."""
    per_row = 5
    shelf_rows = max(1, (len(stock) + per_row - 1) // per_row)
    box_y = 30 + shelf_rows * 76 + 26
    height = box_y + 98
    out = ['<svg class="fb-room" viewBox="0 0 520 %d" role="img" aria-label="%s">' % (height, esc(spoken(week, result, day, stock)))]
    out.append('<rect class="fb-wall" x="0" y="0" width="520" height="%d" rx="10"/>' % height)
    for lamp in (130, 390):
        out.append('<polygon class="fb-light" points="%d,14 %d,%d %d,%d"/>' % (lamp, lamp - 120, box_y - 10, lamp + 120, box_y - 10))
        out.append('<polygon class="fb-lamp" points="%d,4 %d,18 %d,18"/>' % (lamp, lamp - 15, lamp + 15))
    out.append('<text class="fb-caption" x="260" y="16" text-anchor="middle">Donations in date on %s</text>' % model.DAYS[day - 1])
    if not stock:
        out.append('<text class="fb-small" x="260" y="70" text-anchor="middle">The donation shelf is empty today.</text>')
    for row in range(shelf_rows):
        y = 30 + row * 76 + CRATE_H + 6
        out.append('<rect class="fb-shelf" x="12" y="%d" width="496" height="7" rx="2"/>' % y)
    for index, (food, left, until) in enumerate(stock):
        x = 16 + (index % per_row) * 100
        y = 36 + (index // per_row) * 76
        cls = "fb-crate" if left else "fb-crate fb-empty"
        out.append('<g class="%s">%s' % (cls, _faceted(x, y, CRATE_W - 8, CRATE_H - 6, "fb-c")))
        out.append('<text class="fb-label" x="%d" y="%d" text-anchor="middle">%s</text>' % (x + 42, y + 18, esc(_short_name(food))))
        out.append('<text class="fb-small" x="%d" y="%d" text-anchor="middle">%d left &#183; to %s</text></g>' % (
            x + 42, y + 36, left, model.DAYS[until - 1][:3]))
    count = len(week["families"])
    slot = 500 / count
    out.append('<rect class="fb-table" x="10" y="%d" width="500" height="10" rx="3"/>' % (box_y + 52))
    for index, family in enumerate(week["families"]):
        hid = family["id"]
        box = plan.get(hid)
        level = result["status"][hid]
        x = 16 + index * slot
        w = slot - 18
        state = "fb-box l%d" % level if box and box["items"] else "fb-box none"
        if hid == selected:
            state += " sel"
        if ghost and ghost["family"] == hid:
            state += " ghost"
        out.append('<g class="%s" data-room-family="%s">%s' % (state, hid, _faceted(x, box_y + 4, w, 46, "fb-b", 7)))
        items_in = len(box["items"]) if box else 0
        for n in range(min(items_in, 8)):
            out.append('<circle class="fb-dot" cx="%g" cy="%g" r="3.2"/>' % (x + 9 + (n % 4) * ((w - 18) / 3), box_y + 14 + 11 * (n // 4)))
        mark = model.STATUS_MARKS[level] if items_in else "·"
        out.append('<text class="fb-mark" x="%g" y="%g" text-anchor="middle">%s</text>' % (x + w / 2, box_y + 46, mark))
        name = households.BY_ID[hid]["name"].replace("The ", "").replace("Mrs. ", "").replace("Mr. ", "").replace(" family", "")
        out.append('<text class="fb-small" x="%g" y="%g" text-anchor="middle">%s</text></g>' % (x + w / 2 + 3, box_y + 78, esc(name[:12])))
    out.append("</svg>")
    return "".join(out)


def spoken(week, result, day, stock):
    crates = ", ".join("%d %s" % (left, foods.BY_ID[f]["name"].lower()) for f, left, _u in stock) or "nothing"
    boxes = " ".join("%s: %s." % (households.BY_ID[f["id"]]["name"], model.STATUS_WORDS[result["status"][f["id"]]]) for f in week["families"])
    return "Storeroom on %s. Donated and in date: %s. %s" % (model.DAYS[day - 1], crates, boxes)


def wall(seasons, stamps, open_seasons, label):
    """36 boxes on six shelves. A dot is Covered, two dots a Full week, a star at par."""
    out = ['<svg class="fb-wallmap" viewBox="0 0 330 312" role="img" aria-label="%s">' % esc(label)]
    for row, season in enumerate(seasons):
        y = 14 + row * 50
        out.append('<rect class="fb-shelf" x="8" y="%d" width="314" height="5" rx="2"/>' % (y + 32))
        for col, week in enumerate(season["weeks"]):
            x = 16 + col * 52
            stamp = stamps.get(week["id"], 0)
            cls = "fb-jar s%d%s" % (stamp, "" if row in open_seasons else " shut")
            mark = ("&#183;" if row in open_seasons else "&#215;", "&#8226;", "&#8226;&#8226;", "&#9733;")[stamp]
            out.append('<g class="%s">%s<text class="fb-mark" x="%d" y="%d" text-anchor="middle">%s</text></g>' % (
                cls, _faceted(x, y + 6, 34, 26, "fb-b", 6), x + 17, y + 25, mark))
    out.append("</svg>")
    return "".join(out)
