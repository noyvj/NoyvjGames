"""Shared bits for the tests."""

import check
import levels
from levelkit import apply_edits


def run(level, code):
    return check.run_level(level, code, levels.helper_trees(level["id"]))


def edited(level, edits):
    return apply_edits(level["code"], edits)
