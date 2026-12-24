"""Repair the Ship's Code: one call of the player's function, and every way it can go wrong said in plain words first."""

from sandbox import Function, Interpreter
from sandbox_limits import SandboxError, weigh


def _name_in(message):
    parts = message.split("'")
    return parts[1] if len(parts) > 2 else "that name"


def plain_words(err):
    """The plain sentence for a Python error raised while the code ran."""
    text = str(err)
    if isinstance(err, UnboundLocalError):
        return "`%s` was used before anything was put in it" % _name_in(text)
    if isinstance(err, NameError):
        return "`%s` was not defined" % _name_in(text)
    if isinstance(err, ZeroDivisionError):
        return "something was divided by zero"
    if isinstance(err, IndexError):
        return "a position that does not exist was asked for"
    if isinstance(err, KeyError):
        return "the table has no entry called %s" % text[:40]
    if isinstance(err, TypeError):
        return "two kinds of value that do not go together were used, or a function got the wrong number of values"
    if isinstance(err, ValueError):
        return "a value of the right kind but the wrong contents was used"
    if isinstance(err, AttributeError):
        return "that kind of value has no such method here"
    if isinstance(err, OverflowError):
        return "a number grew too large"
    return "something went wrong"


def error_info(err, line):
    if isinstance(err, SandboxError):
        return {"line": err.line or line, "plain": err.plain, "raw": err.raw[:200], "kind": err.kind}
    words = plain_words(err)
    return {"line": line, "plain": words[:1].upper() + words[1:] + ".", "raw": ("%s: %s" % (type(err).__name__, err))[:200], "kind": "error"}


def _copy(value):
    """A fresh copy of a test's arguments, so that code which changes a list cannot spoil the next test."""
    if type(value) is list:
        return [_copy(v) for v in value]
    if type(value) is tuple:
        return tuple(_copy(v) for v in value)
    if type(value) is dict:
        return {k: _copy(v) for k, v in value.items()}
    return value


def call_once(tree, helpers, name, args):
    """Run the module and then name(*args). Returns (value, error_info or None, printed text)."""
    interp = Interpreter()
    try:
        for helper in helpers:
            interp.run_module(helper, own=False)
        interp.run_module(tree)
        fn = interp.globals.values.get(name)
        if not isinstance(fn, Function):
            missing = SandboxError("There is no function called `%s` any more. Press Reset to get it back." % name,
                                   "NameError: name '%s' is not defined" % name)
            return None, error_info(missing, 0), "".join(interp.output)
        value = interp.run_function(fn, _copy(list(args)))
        weigh(value)
        return value, None, "".join(interp.output)
    except SandboxError as err:
        return None, error_info(err, interp.line), "".join(interp.output)
    except RecursionError:
        return None, {"line": interp.line, "plain": "That went too deep and was stopped.", "raw": "RecursionError", "kind": "steps"}, ""
    except MemoryError:
        return None, {"line": interp.line, "plain": "That needed too much memory and was stopped.", "raw": "MemoryError", "kind": "big"}, ""
    except Exception as err:          # every ordinary Python error the code can raise
        return None, error_info(err, interp.line), "".join(interp.output)
