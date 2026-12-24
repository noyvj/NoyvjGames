"""Circuit Playground -- turning a solution into what the page says: numbers with units, a plain word for each part, and warnings.
Nothing breaks: a "would burn out" is only words."""

import parts

SHORT_AMPS = 1.0
BURN_LED_AMPS = 0.025
DARK_AMPS = 0.001


def volts(v):
    v = float(v)
    if abs(v) < 0.005:
        v = 0.0
    return "%.2f V" % v


def amps(i):
    i = abs(float(i))
    if i < 0.00005:
        return "0 mA"
    if i >= 0.9995:
        return "%.2f A" % i if i < 100 else "%.0f A" % i
    ma = i * 1000
    if ma < 9.95:
        return "%.1f mA" % ma
    return "%.0f mA" % ma


def watts(w):
    w = abs(float(w))
    if w < 0.0005:
        return "0 mW"
    return "%.2f W" % w if w >= 1 else "%.0f mW" % (w * 1000)


def rating(part):
    return part.value if part.kind == "lamp" else parts.BUZZER_VOLTS


def level(part, sol):
    """0 dark ... 4 bright, 5 too much (lamps, buzzers and LEDs)."""
    s = part.slot
    if part.kind == "led":
        i = float(sol.current.get(s, 0))
        if i < DARK_AMPS:
            return 0
        if i > BURN_LED_AMPS:
            return 5
        return 1 if i < 0.005 else (2 if i < 0.012 else (3 if i < 0.018 else 4))
    r = abs(float(sol.drop.get(s, 0))) / rating(part)
    if r < 0.08:
        return 0
    if r > 1.15:
        return 5
    return 1 if r < 0.35 else (2 if r < 0.65 else (3 if r < 0.9 else 4))


LAMP_WORDS = ("dark", "faint", "dim", "glowing", "bright", "too much")
BUZZ_WORDS = ("silent", "very quiet", "quiet", "buzzing", "loud", "too much")


def word(part, sol):
    s = part.slot
    k = part.kind
    if k in ("lamp", "led"):
        return LAMP_WORDS[level(part, sol)]
    if k == "buzzer":
        return BUZZ_WORDS[level(part, sol)]
    i = float(sol.current.get(s, 0))
    if k == "battery":
        if abs(i) > SHORT_AMPS:
            return "carrying a lot"
        return "working" if i > 0.0001 else ("being charged" if i < -0.0001 else "resting")
    if k == "resistor" or k == "pot":
        p = abs(i * float(sol.drop.get(s, 0)))
        return "too hot" if p > 0.5 else ("warm" if p > 0.1 else "cool")
    if k in parts.SWITCHES:
        if k == "button":
            return "held down" if part.closed else "up"
        return "closed (on)" if part.closed else "open (off)"
    if k == "diode":
        if abs(i) > SHORT_AMPS:
            return "too much"
        return "conducting" if sol.on.get(s) and abs(i) > 0.00005 else "blocking"
    if k == "capacitor":
        held = part.uv / 1000000.0
        return "empty" if abs(held) < 0.05 else "holding %s" % volts(held)
    if k == "ammeter":
        return "carrying a lot" if abs(i) > SHORT_AMPS else "reading"
    if k == "voltmeter":
        return "reading"
    return "0 V reference"


def headline(part, sol):
    """The one number shown under a part on the board."""
    if part.kind == "ground":
        return "0 V"
    if part.kind == "voltmeter":
        return volts(sol.drop[part.slot])
    return amps(sol.current[part.slot])


def warnings(board, sol):
    out = []
    for p in board.sorted_parts():
        i = abs(float(sol.current.get(p.slot, 0)))
        if p.kind in ("battery", "ammeter", "diode") or p.kind in parts.SWITCHES:
            if i > SHORT_AMPS:
                out.append({"slot": p.slot, "text": "%s: this wire is carrying a lot (%s). The board holds: nothing breaks." % (p.label(), amps(i))})
        elif p.kind in ("lamp", "buzzer") and level(p, sol) == 5:
            out.append({"slot": p.slot, "burn": True, "text": "%s would burn out (%s on a %d V part). It stays whole." % (p.label(), volts(abs(sol.drop[p.slot])), rating(p))})
        elif p.kind == "led" and level(p, sol) == 5:
            out.append({"slot": p.slot, "burn": True, "text": "%s would burn out (%s). Put a resistor in line with it. It stays whole." % (p.label(), amps(i))})
        elif p.kind in ("resistor", "pot") and i * abs(float(sol.drop[p.slot])) > 0.5:
            out.append({"slot": p.slot, "burn": True, "text": "%s would overheat (%s). It stays whole." % (p.label(), watts(i * float(sol.drop[p.slot])))})
    return out
