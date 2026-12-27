"""Fogwalk -- which valley an id names: the twelve campaign valleys ("v1" ... "v12") and the numbered Night walks ("n-1" ...)."""

import landmarks
import maker
import seed as seeds
import terrain
import valleys

MAX_WALK = 999_999
WALK_SIZE = 8
WALK_MARKS = 3


def _campaign():
    out = {}
    for vid, name, blurb, n, gate, lanterns, par, ground, marks in valleys.ROWS:
        out[vid] = {"id": vid, "name": name, "blurb": blurb, "n": n, "gate": gate, "lanterns": lanterns, "par": par, "ground": ground,
                    "marks": [{"id": lid, "rule": landmarks.BY_ID[lid]["rule"], "cells": list(cells)} for lid, cells in marks]}
    return out


CAMPAIGN = _campaign()
IDS = tuple(CAMPAIGN)
TOTAL = len(IDS)
_walks = {}


def walk_code(vid):
    """The number in "n-<number>", or None."""
    if not isinstance(vid, str) or not vid.startswith("n-"):
        return None
    text = vid[2:]
    if not (text.isascii() and text.isdigit() and str(int(text)) == text and 1 <= int(text) <= MAX_WALK):
        return None
    return int(text)


def known(vid):
    return isinstance(vid, str) and (vid in CAMPAIGN or walk_code(vid) is not None)


def valley(vid):
    if vid in CAMPAIGN:
        return CAMPAIGN[vid]
    code = walk_code(vid)
    if code not in _walks:
        ids = seeds.Rng("FOGWALK-walk-marks-%d" % code).sample(landmarks.IDS, WALK_MARKS)
        made = maker.make("walk-%d" % code, WALK_SIZE, ids, [landmarks.BY_ID[x]["rule"] for x in ids])
        made.update(id=vid, name="Night walk %d" % code, blurb="A valley of its own, the same every time you give its number.", par=None)
        if len(_walks) > 20:
            _walks.clear()
        _walks[code] = made
    return _walks[code]


def can_map(vid):
    return terrain.mappable(valley(vid))


def following(vid):
    """The campaign valley after this one (round to the first)."""
    return IDS[(IDS.index(vid) + 1) % TOTAL] if vid in CAMPAIGN else IDS[0]
