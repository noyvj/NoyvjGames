"""Test helpers for the buttons the optional systems render into `#extras-body`, `#advisors-body` and `#decision-card`.

Those buttons are written as HTML with a data-act attribute and served by ONE click listener on their container, so a test
clicks one by sending that listener an event whose target finds a button carrying the action (what a browser does)."""
import re


class _Button:
    def __init__(self, act, disabled=False):
        self.act = act
        self.disabled = disabled

    def getAttribute(self, name):
        return self.act if name == "data-act" else None


class _Target:
    def __init__(self, act, disabled=False):
        self.button = _Button(act, disabled)

    def closest(self, selector):
        assert selector == "button[data-act]"
        return self.button


class _Event:
    def __init__(self, target):
        self.target = target


def acts_in(env, container_id):
    """The data-act values of the enabled buttons currently rendered in a container."""
    html = env.elements[container_id].innerHTML
    return re.findall(r'<button(?![^>]*disabled)[^>]*data-act="([^"]+)"', html)


def click_act(env, container_id, act):
    """Click the rendered button with this action. Fails if no such enabled button is on screen."""
    assert act in acts_in(env, container_id), f"no enabled {act!r} button in #{container_id}: {acts_in(env, container_id)}"
    env.elements[container_id].dispatch("click", _Event(_Target(act)))


def click_elsewhere(env, container_id):
    """A click inside the container but not on a data-act button (the listener must ignore it)."""

    class _Plain:
        def closest(self, selector):
            return None

    env.elements[container_id].dispatch("click", _Event(_Plain()))
