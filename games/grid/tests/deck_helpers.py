"""Events for the deck panels under the fake DOM."""


def send(game_env, element_id, kind="click", value="", **attributes):
    """Send one event whose target carries the given data- attributes (action, arg, field, enter)."""
    data = {f"data-{key}": str(item) for key, item in attributes.items()}
    target_value = value

    class Target:
        checked = bool(value)

        def getAttribute(self, name):
            return data.get(name)

    Target.value = target_value

    class Event:
        type = kind
        key = "Enter"
        target = Target()

    game_env.elements[element_id].dispatch(kind, Event())


def press(game_env, panel_id, action, arg=""):
    send(game_env, panel_id, action=action, arg=arg)


def quiet_round(state):
    """Advance with no disruption and no breakdown."""
    state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0)


def body(game_env, panel_id):
    return game_env.elements[f"{panel_id}-body"].innerHTML
