"""Play the engine the way the page does, through `handle`."""

import json

import game
import plan
import shell


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def cmd(text):
    return h("command", text=text)


def fresh():
    h("reset", level="normal")
    return h("open")


def play(commands):
    out = None
    for command in commands:
        out = cmd(command)
        assert out["ok"], (command, out["message"])
    return out


def path_to(end):
    return plan.ending_plan(shell.World(), end)
