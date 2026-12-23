"""Robot Repair Shop -- one patch bay as SVG: command sockets on the left, numbered ports on the right, one cable from each socket to a port.

Every socket and port is a focusable control (click, drag or Enter), every cable also has its own dash pattern and number, and a part fitted in a
port is printed as a word, so nothing is told by colour alone."""

import rules

WIDTH = 320
ROW = 56
TOP = 8
JACK_W = 132
PORT_X = 224
PORT_W = 92
LINE_MAX = 14                                              # the most letters that fit on one line of a socket
DASHES = ("", "12 5", "3 5", "16 4 3 4", "7 7", "2 3 10 3")
PART_TAGS = {"inverter": "INV", "bypass": "BYP", "buffer": "BUF"}


def height(n):
    return TOP * 2 + ROW * n - 8


def _y(row):
    return TOP + ROW * row


def _attr(text):
    return text.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")


def _label(text, y):
    """A socket's words. A long label (a chain's "when the head moves") goes on two lines, so it never runs under its own pin."""
    if len(text) <= LINE_MAX:
        return '<text x="10" y="%d">%s</text>' % (y + 29, _attr(text))
    words = text.split()
    top, bottom = " ".join(words[:2]), " ".join(words[2:])
    return '<text><tspan x="10" y="%d">%s </tspan><tspan x="10" y="%d">%s</tspan></text>' % (y + 21, _attr(top), y + 39, _attr(bottom))


def bay_svg(k, labels, cables, parts, title, ghost=None):
    """labels: a word per socket; cables: socket -> port; parts: port -> part name; ghost: the right cables, drawn faint and thin."""
    n = len(labels)
    out = ['<svg class="rr-bay" viewBox="0 0 %d %d" role="group" aria-label="%s" xmlns="http://www.w3.org/2000/svg">' % (WIDTH, height(n), _attr(title))]
    for socket, port in enumerate(ghost or ()):
        y1, y2 = _y(socket) + 24, _y(port) + 24
        out.append('<path class="rr-ghost rr-c%d" d="M%d %d C %d %d, %d %d, %d %d"/>' % (socket, JACK_W + 4, y1, 180, y1, 184, y2, PORT_X, y2))
    for socket, port in enumerate(cables):
        y1, y2 = _y(socket) + 24, _y(port) + 24
        out.append('<path class="rr-cable rr-c%d" stroke-dasharray="%s" d="M%d %d C %d %d, %d %d, %d %d"/>'
                   % (socket, DASHES[socket], JACK_W + 4, y1, 180, y1, 184, y2, PORT_X, y2))
    for socket, label in enumerate(labels):
        y = _y(socket)
        aria = "%s cable, plugged into port %d. Press to move it." % (label, cables[socket] + 1)
        out.append('<g class="rr-jack rr-c%d" data-bay="%d" data-socket="%d" role="button" tabindex="0" aria-label="%s">'
                   % (socket, k, socket, _attr(aria)))
        out.append('<rect x="2" y="%d" width="%d" height="48" rx="8"/>' % (y, JACK_W))
        out.append('<circle class="rr-pin" cx="%d" cy="%d" r="5"/>' % (JACK_W + 4, y + 24))
        out.append(_label(label, y) + "</g>")
    for port in range(n):
        y = _y(port)
        part = parts.get(port)
        aria = "Port %d, %s." % (port + 1, "%s fitted" % rules.PART_NAMES[part] if part else "no part fitted")
        out.append('<g class="rr-port%s" data-bay="%d" data-port="%d" role="button" tabindex="0" aria-label="%s">'
                   % (" filled" if part else "", k, port, _attr(aria)))
        out.append('<rect x="%d" y="%d" width="%d" height="48" rx="8"/>' % (PORT_X, y, PORT_W))
        out.append('<circle class="rr-pin" cx="%d" cy="%d" r="5"/>' % (PORT_X, y + 24))
        out.append('<text class="rr-portnum" x="%d" y="%d">%d</text>' % (PORT_X + 12, y + 30, port + 1))
        if part:
            out.append('<rect class="rr-part" x="%d" y="%d" width="50" height="22" rx="4"/>' % (PORT_X + 34, y + 13))
            out.append('<text class="rr-parttext" x="%d" y="%d">%s</text>' % (PORT_X + 59, y + 29, PART_TAGS[part]))
        out.append("</g>")
    out.append("</svg>")
    return "".join(out)
