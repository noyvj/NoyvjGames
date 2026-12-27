"""The feast with no DOM. A menu is one dish index (or None) per course. A guest is pleased by a course whose dish has a food they like, and will not
sit down to a dish holding something they avoid."""

import itertools


def pleased(level, menu, g):
    """How many of the chosen courses hold something guest `g` likes."""
    likes = set(level["guests"][g]["likes"])
    return sum(1 for c, d in enumerate(menu) if d is not None and likes & set(level["courses"][c]["dishes"][d]["foods"]))


def refused(level, menu, g):
    """The foods on the table guest `g` avoids."""
    avoids = set(level["guests"][g]["avoids"])
    out = []
    for c, d in enumerate(menu):
        if d is not None:
            out += [f for f in level["courses"][c]["dishes"][d]["foods"] if f in avoids]
    return out


def joy(level, menu):
    return sum(pleased(level, menu, g) for g in range(len(level["guests"])))


def cost(level, menu):
    return sum(level["courses"][c]["dishes"][d]["cost"] for c, d in enumerate(menu) if d is not None)


def repeats(level, menu):
    """Pairs of neighbouring courses that share a food."""
    out = []
    for c in range(len(menu) - 1):
        if menu[c] is not None and menu[c + 1] is not None:
            shared = set(level["courses"][c]["dishes"][menu[c]]["foods"]) & set(level["courses"][c + 1]["dishes"][menu[c + 1]]["foods"])
            if shared:
                out.append([c, c + 1, sorted(shared)[0]])
    return out


def checks(level, menu):
    """[words, "kept" / "broken" / "open"] for every rule of the feast."""
    out = []
    full = None not in menu

    def add(words, ok, broken_now=False):
        out.append([words, "broken" if broken_now or (full and not ok) else "kept" if ok and full else "open"])

    for g, guest in enumerate(level["guests"]):
        if guest["avoids"]:
            bad = refused(level, menu, g)
            add("Nothing with %s for %s." % (" or ".join(guest["avoids"]), guest["name"]), not bad, bool(bad))
        have = pleased(level, menu, g)
        add("%s likes at least %d course%s." % (guest["name"], level["need"], "" if level["need"] == 1 else "s"), have >= level["need"])
    if level["purse"] is not None:
        add("The whole meal costs %d coins or fewer." % level["purse"], cost(level, menu) <= level["purse"], cost(level, menu) > level["purse"])
    if level["vary"]:
        same = repeats(level, menu)
        add("No food in two courses running.", not same, bool(same))
    if level["honoured"] is not None:
        guest = level["guests"][level["honoured"]]
        last = menu[-1]
        liked = last is not None and bool(set(guest["likes"]) & set(level["courses"][-1]["dishes"][last]["foods"]))
        add("%s is the guest of honour and likes the last course." % guest["name"], liked, last is not None and not liked)
    return out


def valid(level, menu):
    return None not in menu and all(state == "kept" for _, state in checks(level, menu))


def menus(level):
    """Every menu that keeps every rule, the most joyful first."""
    found = [list(m) for m in itertools.product(*[range(len(c["dishes"])) for c in level["courses"]]) if valid(level, list(m))]
    return sorted(found, key=lambda m: -joy(level, m))
