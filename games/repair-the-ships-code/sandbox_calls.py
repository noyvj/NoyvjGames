"""Repair the Ship's Code: the only functions and methods the player's code can call. Each one checks sizes before it does any work."""

import math
import re

from sandbox_limits import MAX_ITEMS, MAX_OUTPUT, MAX_TEXT, Refused, checked, too_big, weigh


class Builtin:
    def __init__(self, name, fn):
        self.name = name
        self.fn = fn

    def __repr__(self):
        return "<built-in %s>" % self.name


class MathModule:
    def __repr__(self):
        return "<module math>"


MATH = MathModule()
MATH_NAMES = ("floor", "ceil", "sqrt", "trunc", "fabs", "isclose", "hypot", "gcd", "log", "log10", "exp", "sin", "cos", "atan2", "radians", "degrees")
MATH_VALUES = {"pi": math.pi, "e": math.e, "tau": math.tau, "inf": math.inf}


def math_member(name):
    if name in MATH_VALUES:
        return MATH_VALUES[name]
    if name in MATH_NAMES:
        return Builtin("math." + name, _plain(getattr(math, name)))
    raise Refused("math.%s is not on this ship." % name, "AttributeError: module 'math' has no attribute '%s'" % name)


def _none(kwargs):
    if kwargs:
        raise TypeError("this function takes no named arguments")


def _items(interp, value):
    """Any iterable value as a new bounded list."""
    if type(value) not in (list, tuple, str, dict, range):
        raise TypeError("'%s' object is not iterable" % type(value).__name__)
    if len(value) > MAX_ITEMS:
        raise too_big("That list")
    interp.tick(1 + len(value) // 4)
    return list(value)


def _weighed(interp, *values):
    for value in values:
        interp.tick(weigh(value) // 8)


def _range(interp, args, kwargs):
    _none(kwargs)
    out = range(*args)
    if len(out) > MAX_ITEMS:
        raise too_big("That range")
    return out


def _extreme(fn):
    def run(interp, args, kwargs):
        rest = dict(kwargs)
        default = rest.pop("default", None)
        _none(rest)
        items = _items(interp, args[0]) if len(args) == 1 else list(args)
        _weighed(interp, items)
        if not items and "default" in kwargs:
            return default
        return fn(items)
    return run


def _sorted(interp, args, kwargs):
    rest = dict(kwargs)
    reverse = bool(rest.pop("reverse", False))
    _none(rest)
    if len(args) != 1:
        raise TypeError("sorted takes one list")
    items = _items(interp, args[0])
    _weighed(interp, items)
    return sorted(items, reverse=reverse)


def _sum(interp, args, kwargs):
    _none(kwargs)
    if not 1 <= len(args) <= 2:
        raise TypeError("sum takes a list and an optional start")
    items = _items(interp, args[0])
    _weighed(interp, items)
    total = args[1] if len(args) > 1 else 0
    for item in items:
        if type(total) is str or type(item) is str:
            raise TypeError("sum() cannot add strings (use ''.join)")
        total = checked(total + item)
    return total


def text_of(interp, value):
    _weighed(interp, value)
    return checked(str(value))


def _str(interp, args, kwargs):
    _none(kwargs)
    if len(args) > 1:
        raise TypeError("str takes one value")
    return text_of(interp, args[0]) if args else ""


def _print(interp, args, kwargs):
    rest = dict(kwargs)
    sep = rest.pop("sep", " ")
    end = rest.pop("end", "\n")
    _none(rest)
    if not isinstance(sep, str) or not isinstance(end, str) or len(sep) > 40 or len(end) > 40:
        raise TypeError("sep and end must be short strings")
    interp.write(sep.join(text_of(interp, a) for a in args[:40]) + end)
    return None


def _plain(fn):
    def run(interp, args, kwargs):
        _none(kwargs)
        _weighed(interp, *args)
        return checked(fn(*args))
    return run


def _pow(interp, args, kwargs):
    _none(kwargs)
    if len(args) != 2:
        raise TypeError("pow takes two numbers here")
    return interp.power(args[0], args[1])


def _round(interp, args, kwargs):
    _none(kwargs)
    if len(args) == 2 and (type(args[1]) is not int or not -20 <= args[1] <= 20):
        raise TypeError("round: the number of places must be a small whole number")
    return checked(round(*args))


def _enumerate(interp, args, kwargs):
    start = dict(kwargs).get("start", args[1] if len(args) > 1 else 0)
    return [(start + i, v) for i, v in enumerate(_items(interp, args[0]))]


def _zip(interp, args, kwargs):
    _none(kwargs)
    return list(zip(*[_items(interp, a) for a in args]))


def _list_of(kind):
    def run(interp, args, kwargs):
        _none(kwargs)
        if len(args) > 1:
            raise TypeError("one value only")
        return kind(_items(interp, args[0])) if args else kind()
    return run


def _dict(interp, args, kwargs):
    if len(args) > 1:
        raise TypeError("dict takes one value")
    out = dict(args[0] if args and type(args[0]) is dict else _items(interp, args[0]) if args else ())
    out.update(kwargs)
    return checked(out)


BUILTINS = {name: Builtin(name, fn) for name, fn in {
    "abs": _plain(abs), "bool": _plain(bool), "chr": _plain(chr), "ord": _plain(ord), "int": _plain(int), "float": _plain(float),
    "len": _plain(len), "divmod": _plain(divmod), "str": _str, "print": _print, "pow": _pow, "round": _round, "range": _range,
    "min": _extreme(min), "max": _extreme(max), "sorted": _sorted, "sum": _sum, "enumerate": _enumerate, "zip": _zip,
    "reversed": lambda interp, args, kwargs: _items(interp, args[0])[::-1],
    "any": lambda interp, args, kwargs: any(_items(interp, args[0])), "all": lambda interp, args, kwargs: all(_items(interp, args[0])),
    "list": _list_of(list), "tuple": _list_of(tuple), "dict": _dict,
}.items()}

STR_METHODS = ("upper", "lower", "strip", "lstrip", "rstrip", "split", "join", "replace", "startswith", "endswith", "find", "rfind", "count",
               "index", "isdigit", "isalpha", "isalnum", "isupper", "islower", "isspace", "title", "capitalize", "swapcase")
LIST_METHODS = ("append", "extend", "insert", "pop", "remove", "index", "count", "sort", "reverse", "copy", "clear")
DICT_METHODS = ("get", "keys", "values", "items", "pop", "setdefault", "update", "copy", "clear")
TUPLE_METHODS = ("index", "count")
METHODS = {str: STR_METHODS, list: LIST_METHODS, dict: DICT_METHODS, tuple: TUPLE_METHODS}


def _guard(interp, obj, name, args):
    """Refuse, before doing it, a method call that would make something too big."""
    if type(obj) is str:
        if name == "join":
            parts = _items(interp, args[0])
            if sum(len(p) for p in parts if type(p) is str) + len(obj) * len(parts) > MAX_TEXT:
                raise too_big("That text")
            return [parts]
        if name == "replace" and len(args) >= 2 and type(args[0]) is str and type(args[1]) is str:
            if len(obj) + obj.count(args[0]) * len(args[1]) > MAX_TEXT:
                raise too_big("That text")
    if type(obj) is list:
        if name == "extend":
            args = [_items(interp, args[0])]
            if len(obj) + len(args[0]) > MAX_ITEMS:
                raise too_big("That list")
        if name in ("append", "insert") and len(obj) >= MAX_ITEMS:
            raise too_big("That list")
    if type(obj) is dict and len(obj) >= MAX_ITEMS and name in ("setdefault", "update"):
        raise too_big("That table")
    return args


def method(obj, name):
    allowed = METHODS.get(type(obj), ())
    if name not in allowed:
        raise AttributeError("'%s' object has no method '%s' on this ship" % (type(obj).__name__, name))

    def run(interp, args, kwargs):
        if name == "sort":
            rest = dict(kwargs)
            reverse = bool(rest.pop("reverse", False))
            _none(rest)
            _weighed(interp, obj)
            return obj.sort(reverse=reverse)
        _none(kwargs)
        _weighed(interp, *args)
        if type(obj) in (list, tuple) and name in ("index", "count", "remove"):
            _weighed(interp, obj)          # these compare every element
        args = _guard(interp, obj, name, list(args))
        out = getattr(obj, name)(*args)
        interp.tick(len(obj) // 64)
        if name in ("keys", "values", "items"):
            return list(out)
        checked(obj)
        return checked(out)

    return Builtin(name, run)


SPEC = re.compile(r"^(?:.?[<>^=])?[+\- ]?0?(\d{0,3}),?(?:\.(\d{1,2}))?[dfgs%]?$")


def formatted(interp, value, conversion, spec):
    """One {...} of an f-string, with the width and the decimal places kept small."""
    match = SPEC.match(spec)
    if not match or int(match.group(1) or 0) > 100 or int(match.group(2) or 0) > 20:
        raise Refused("That format inside the f-string is switched off. Try {value} or {value:.2f}.", "format spec not allowed: " + spec)
    _weighed(interp, value)
    if conversion == ord("r"):
        value = repr(value)
    elif conversion == ord("s"):
        value = str(value)
    if len(spec) == 0:
        return text_of(interp, value)
    if type(value) not in (int, float, str, bool):
        raise TypeError("only numbers and text can be formatted")
    return checked(format(value, spec))


__all__ = ["BUILTINS", "Builtin", "MATH", "MathModule", "formatted", "math_member", "method", "MAX_OUTPUT"]
