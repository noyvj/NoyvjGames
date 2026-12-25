"""The whole game state and its save form. Every field is checked on load; a bad part is skipped, never a crash. A fresh game saves as {}.

Other modules register what they keep with `keep(key, default_factory, loader, saver=None)`. `S[key]` holds the live value."""

SCHEMA = 2
LEVELS = ("easy", "normal", "hard")
MAX = 10 ** 7

S = {}
FIELDS = {}


def keep(key, default, loader, saver=None):
    FIELDS[key] = (default, loader, saver)
    S[key] = default()


def reset():
    for key, (default, _loader, _saver) in FIELDS.items():
        S[key] = default()


def save():
    out = {}
    for key, (default, _loader, saver) in FIELDS.items():
        value = saver(S[key]) if saver else S[key]
        base = saver(default()) if saver else default()
        if value != base:
            out[key] = copy_json(value)
    if out:
        out["schema"] = SCHEMA
    return out


def load(data):
    reset()
    if not isinstance(data, dict):
        return
    for key, (_default, loader, _saver) in FIELDS.items():
        if key in data:
            found = loader(data[key])
            if found is not None:
                S[key] = found


def copy_json(value):
    if isinstance(value, dict):
        return {str(k): copy_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [copy_json(v) for v in value]
    return value


def number(value, low=0, high=MAX, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def one_of(options):
    return lambda value: value if isinstance(value, str) and value in options else None


def id_list(options):
    def load_list(value):
        if not isinstance(value, list):
            return None
        out = []
        for item in value:
            if isinstance(item, str) and item in options and item not in out:
                out.append(item)
        return out
    return load_list
