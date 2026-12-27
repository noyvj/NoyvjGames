"""Orbital Postmaster -- every picture, as SVG text: the network map, the station marks and the round postmarks. All drawn here; no image files.
Every kind of station has its own shape of mark, so nothing is told by colour alone."""

import math
from html import escape

import network

# a mark per kind, drawn around 0,0 in a circle of radius 5
MARKS = {
    "plain": '<rect x="-2.2" y="-2.2" width="4.4" height="4.4"/>',
    "depot": '<path d="M0 -3.4C2 -0.6 2.6 0.4 2.6 1.4A2.6 2.6 0 0 1-2.6 1.4C-2.6 0.4 -2 -0.6 0 -3.4Z"/>',
    "shutter": '<path d="M-3 -2.4H3M-3 0H3M-3 2.4H3"/>',
    "drum": '<path d="M2.8 0.4A2.8 2.8 0 1 1 1.6 -2.3M1.6 -4.1V-2.1H-0.4"/>',
    "crane": '<path d="M-2.6 3H0.4M-1.1 3V-3H3V-0.6M3 -0.6a1 1 0 1 1-1.4 1"/>',
    "quiet": '<path d="M-2.6 1.6C-1.4 0.8 -2 -2.6 0 -2.6S1.4 0.8 2.6 1.6ZM-0.8 2.8H0.8M-3 -3L3 3"/>',
    "toll": '<circle r="3"/><path d="M0 -1.8V1.8M-1.2 -0.8H1.2"/>',
    "ice": '<path d="M0 -3.4V3.4M-2.9 -1.7L2.9 1.7M-2.9 1.7L2.9 -1.7"/>',
    "hoard": '<rect x="-2.6" y="-0.6" width="5.2" height="3.6"/><path d="M-1.6 -0.6V-1.6a1.6 1.6 0 0 1 3.2 0V-0.6"/>',
}


def mark(kind, size=40):
    return ('<svg class="mark mark-%s" viewBox="-5 -5 10 10" width="%d" height="%d" aria-hidden="true">%s</svg>'
            % (kind, size, size, MARKS[kind]))


def _short(name):
    return name.split()[0]


def _letters(items):
    return "".join(chr(65 + p["id"]) for p in items)


def map_svg(rnd, stops, reach, here):
    """The network: lanes with their fuel cost, stations, the planned route as a dashed line with numbered stops, and the tug."""
    pos = dict(zip(rnd["stations"], rnd["pos"]))
    reach = set(reach)
    out = ['<svg class="net" viewBox="-3 -6 106 112" role="img" aria-label="Station network. The stop buttons beside it say the same things.">']
    for a, b, cost, oneway in rnd["lanes"]:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        out.append('<line class="lane%s" x1="%d" y1="%d" x2="%d" y2="%d"/>' % (" oneway" if oneway else "", x1, y1, x2, y2))
        if oneway:
            angle = math.degrees(math.atan2(y2 - y1, x2 - x1))
            out.append('<path class="arrow" d="M-2.2 -2L1.8 0L-2.2 2Z" transform="translate(%.1f %.1f) rotate(%.0f)"/>'
                       % (x1 + (x2 - x1) * 0.64, y1 + (y2 - y1) * 0.64, angle))
    route = [s for s, _l in stops]
    if len(route) > 1:
        out.append('<polyline class="route" points="%s"/>' % " ".join("%d,%d" % tuple(pos[s]) for s in route))
    for a, b, cost, _oneway in rnd["lanes"]:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        cx, cy = x1 + (x2 - x1) * 0.42, y1 + (y2 - y1) * 0.42
        out.append('<g class="cost" transform="translate(%.1f %.1f)"><circle r="2.7"/><text y="1.2">%d</text></g>' % (cx, cy, cost))
    visits = {}
    for i, sid in enumerate(route):
        visits.setdefault(sid, []).append(i)
    for sid in rnd["stations"]:
        x, y = pos[sid]
        st = network.BY_ID[sid]
        classes = "station kind-%s%s%s" % (st["kind"], " reach" if sid in reach else "", " here" if sid == here else "")
        out.append('<g class="%s" data-station="%s" transform="translate(%d %d)">' % (classes, sid, x, y))
        out.append('<circle class="hit" r="8"/><circle class="dock" r="6"/>')
        out.append('<g class="glyph" transform="scale(0.95)">%s</g>' % MARKS[st["kind"]])
        below = y > 45 or y < 20
        out.append('<text class="name" y="%.1f">%s</text>' % (10.4 if below else -7.8, escape(_short(st["name"]))))
        if sid == rnd["home"]:
            out.append('<path class="home" d="M-8.6 -3.4L-6.4 -5.6L-4.2 -3.4V-1H-8.6Z"/>')
        waiting = sum(1 for p in rnd["parcels"] if p["from"] == sid)
        wanted = sum(1 for p in rnd["parcels"] if p["to"] == sid)
        if waiting or wanted:
            text = ""
            if waiting:
                text += "&#8593;" + _letters(p for p in rnd["parcels"] if p["from"] == sid)
            if wanted:
                text += (" " if text else "") + "&#8595;" + _letters(p for p in rnd["parcels"] if p["to"] == sid)
            out.append('<text class="load-tag" y="%.1f">%s</text>' % (14.2 if below else -11.6, text))
        out.append("</g>")
    x, y = pos[here]
    out.append('<g id="tug" class="tug" style="transform: translate(%dpx, %dpx)"><path d="M5 -8L9 -5L5 -2L6.2 -5Z"/>'
               '<circle cx="5.6" cy="-5" r="0.9"/></g>' % (x, y))
    out.append("</svg>")
    return "".join(out)


def postmark(rnd, collected):
    """A round postmark: a ring, the sector's ticks, the home station's name and a star for the number. Uncollected ones are a bare outline."""
    number = rnd["id"][1:].replace("-", " · ")
    home = _short(network.BY_ID[rnd["home"]]["name"]).upper()
    out = ['<svg class="postmark%s" viewBox="-30 -30 60 60" aria-hidden="true">' % (" got" if collected else "")]
    out.append('<circle class="rim" r="27"/>')
    if collected:
        sector = int(rnd["id"][1])
        out.append('<circle class="rim inner" r="21"/>')
        for i in range(sector * 4):
            a = 2 * math.pi * i / (sector * 4)
            out.append('<line class="tick" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
                       % (21 * math.cos(a), 21 * math.sin(a), 27 * math.cos(a), 27 * math.sin(a)))
        out.append('<text class="place" y="-5">%s</text><text class="when" y="9">%s</text>' % (escape(home[:9]), number))
        out.append('<g class="glyph" transform="translate(0 15) scale(1.2)">%s</g>' % MARKS[network.BY_ID[rnd["ref"][-1][0]]["kind"]])
    else:
        out.append('<text class="when" y="4">%s</text>' % number)
    out.append("</svg>")
    return "".join(out)
