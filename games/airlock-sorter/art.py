"""Airlock Sorter -- the drawings, built as SVG text from fixed pieces only (no player text goes in).

A parcel's shape says its kind and a badge says its warning mark; the page prints the same facts in words beside it, so nothing is told by
shape or colour alone."""

import parcels

_BODIES = {
    # a round tin
    "food": '<rect x="38" y="30" width="84" height="72" rx="30" fill="#e8c98f"/><rect x="38" y="52" width="84" height="28" fill="#f7ecd2"/>',
    # a square crate with bolted corners
    "parts": ('<rect x="36" y="28" width="88" height="76" rx="4" fill="#b9c4d0"/><rect x="46" y="38" width="68" height="56" fill="none" stroke="#7d8b9c" stroke-width="4"/>'
              '<g fill="#566476"><circle cx="41" cy="33" r="3.5"/><circle cx="119" cy="33" r="3.5"/><circle cx="41" cy="99" r="3.5"/><circle cx="119" cy="99" r="3.5"/></g>'),
    # a flat envelope
    "mail": '<rect x="26" y="38" width="108" height="62" rx="6" fill="#efe8da"/><path d="M28 42 L80 76 L132 42" fill="none" stroke="#a89c86" stroke-width="4"/>',
    # a tied pouch
    "seeds": '<path d="M58 34 L102 34 L96 46 Q132 70 118 96 Q108 108 80 108 Q52 108 42 96 Q28 70 64 46 Z" fill="#b7d3a1"/><rect x="60" y="42" width="40" height="7" rx="3" fill="#6c8a58"/>',
}
_MARKS = {
    "leaking": '<path d="M0 -13 C6 -4 9 1 9 5 a9 9 0 0 1 -18 0 C-9 1 -6 -4 0 -13 Z" fill="#1d4f8a"/>',
    "frozen": '<path d="M0 -12 V12 M-10.4 -6 L10.4 6 M-10.4 6 L10.4 -6" stroke="#1d4f8a" stroke-width="3" stroke-linecap="round"/>',
    "humming": '<path d="M-11 -6 q5.5 -6 11 0 t11 0 M-11 2 q5.5 -6 11 0 t11 0 M-11 10 q5.5 -6 11 0 t11 0" fill="none" stroke="#5a2a7a" stroke-width="3" stroke-linecap="round"/>',
    "glowing": '<circle r="5" fill="#8a4b00"/><path d="M0 -13 V-8 M0 13 V8 M-13 0 H-8 M13 0 H8 M-9 -9 L-6 -6 M9 9 L6 6 M-9 9 L-6 6 M9 -9 L6 -6" stroke="#8a4b00" stroke-width="3" stroke-linecap="round"/>',
}


def _text(x, y, words, size=13, fill="#1a1d27", weight=700):
    return ('<text x="%d" y="%d" text-anchor="middle" font-family="system-ui,sans-serif" font-size="%d" font-weight="%d" fill="%s">%s</text>'
            % (x, y, size, weight, fill, words))


def parcel_svg(parcel, shows):
    out = ['<svg viewBox="0 0 160 120" aria-hidden="true" focusable="false">', _BODIES[parcel["kind"]],
           _text(80, 71, parcels.KIND_WORDS[parcel["kind"]].upper(), 15)]
    if parcel["mark"] != "none":
        out.append('<g transform="translate(132 24)"><circle r="19" fill="#fff" stroke="#1a1d27" stroke-width="2.5"/>%s</g>' % _MARKS[parcel["mark"]])
    if "stamp" in shows:
        if parcel["stamp"]:
            out.append('<g transform="rotate(-10 34 24)"><rect x="6" y="12" width="56" height="23" rx="4" fill="#fff" stroke="#14603a" stroke-width="2.5"/>%s</g>'
                       % _text(34, 28, "STAMP ✓", 11, "#14603a", 800))
        else:
            out.append('<rect x="6" y="12" width="56" height="23" rx="4" fill="none" stroke="#8a93a6" stroke-width="2" stroke-dasharray="4 4"/>')
    if "weight" in shows:
        out.append('<rect x="55" y="94" width="50" height="22" rx="4" fill="#fff" stroke="#1a1d27" stroke-width="2"/>%s' % _text(80, 110, "%d kg" % parcel["weight"]))
    out.append("</svg>")
    return "".join(out)


_EMBLEMS = {
    "early": '<path d="M-14 6 A14 14 0 0 1 14 6 Z M0 -16 V-12 M-15 -8 L-11 -5 M15 -8 L11 -5 M-19 6 H19" />',
    "middle": '<path d="M-13 -13 H13 V13 H-13 Z M-13 -4 H13 M0 -13 V13" />',
    "night": '<path d="M7 -15 A16 16 0 1 0 15 8 A12 12 0 0 1 7 -15 Z" />',
}


def patch_svg(shift, number, patch):
    """A mission patch: dashed outline until earned; a second ring and a star when it has its star rim."""
    earned = patch is not None
    star = earned and patch["star"]
    out = ['<svg viewBox="0 0 80 80" class="patch-art%s%s" aria-hidden="true" focusable="false">' % (" earned" if earned else "", " star" if star else "")]
    out.append('<circle class="patch-ring" cx="40" cy="40" r="36"%s/>' % ("" if earned else ' stroke-dasharray="6 6"'))
    if star:
        out.append('<circle class="patch-ring inner" cx="40" cy="40" r="30"/>')
    out.append('<g class="patch-emblem" transform="translate(40 34)">%s</g>' % _EMBLEMS[shift["watch"]])
    out.append('<text class="patch-number" x="40" y="65" text-anchor="middle">%d</text>' % number)
    if star:
        out.append('<path class="patch-star" d="M63 6 l3.5 7.4 8 1 -5.9 5.6 1.5 8 -7.1 -3.9 -7.1 3.9 1.5 -8 -5.9 -5.6 8 -1 Z"/>')
    out.append("</svg>")
    return "".join(out)
