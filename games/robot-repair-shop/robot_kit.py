"""The small helper the shelf files use to write a robot in one call. See robots.py."""

import rules


def make(robot_id, name, par, hue, shape, story, caption, commands, hidden, faults=None, back=None):
    """commands: ((owner's word, wanted motion), ...); hidden: a string, port j drives the motion of command hidden[j]; faults: fault -> port.
    back: for a chain, (wanted motions of the back half, its hidden string, its faults)."""
    words = [w for w, _m in commands]
    bays = [rules.Bay([m for _w, m in commands], hidden, faults)]
    if back:
        bays.append(rules.Bay(back[0], back[1], back[2] if len(back) > 2 else None))
    return rules.Robot(robot_id, name, words, bays, story, caption, par, hue, shape)
