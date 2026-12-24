"""What Ohm keeps from one game: one or two specific, true moments, written by code from the session's numbers.

The model never writes a memory, so every dream and wish that cites one is citing something that happened.
"""


def result_moment(signals, label_by_key, triggers):
    """How the game went, in one line."""
    mode = signals["mode"]
    log = signals["ping_log"]
    if signals["par_beaten"]:
        return "Beat par on %s: %d pings against par %d." % (mode, signals["pings_used"], signals["par"])
    if triggers and log:
        key = triggers[0]
        feeling = "Still wary of it." if key.startswith("row_") else "Still do not like it."
        return "Met %s while playing %s. %s" % (label_by_key.get(key, key), mode, feeling)
    if signals["finished"] and not signals["won"]:
        return "Lost %s after %d pings. %d percent of the markers were right." % (
            mode, signals["pings_used"], int(round(signals["fraction_solved"] * 100)))
    if log:
        return "Opened %s with %s, which read %d, and finished in %d pings." % (mode, log[0][0], log[0][1], signals["pings_used"])
    return "Played %s and used %d pings." % (mode, signals["pings_used"])


def notable_moment(signals):
    """One striking thing from the game, or None: a rejected pick, a very loud tile, or a silent one."""
    mode = signals["mode"]
    log = signals["ping_log"]
    if signals.get("moves_rejected"):
        return "Tried %d picks on %s that the board would not take." % (signals["moves_rejected"], mode)
    if signals.get("overlap_readings") and log:
        tile, reading = max(log, key=lambda p: p[1])
        return "On %s the tile %s read %d, louder than one transmitter can be." % (mode, tile, reading)
    silent = next((t for t, v in log if v == 0), None)
    if silent:
        return "On %s the tile %s was completely silent. It read 0." % (mode, silent)
    if len(log) > 1:
        return "The last ping of %s was %s and it read %d." % (mode, log[-1][0], log[-1][1])
    return None


def moments(signals, label_by_key, triggers):
    """[text, ...] of one or two moments."""
    out = [result_moment(signals, label_by_key, triggers)]
    second = notable_moment(signals)
    if second and second != out[0]:
        out.append(second)
    return out
