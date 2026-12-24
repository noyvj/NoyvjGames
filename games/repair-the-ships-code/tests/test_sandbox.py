"""The ship's computer: the Python it runs behaves like Python, and everything that could hurt the page is refused or stopped."""

import time

import pytest

from run import call_once
from sandbox import load
from sandbox_limits import SandboxError


def run(body, *args, name="f"):
    code = body if body.startswith(("def ", "import ", "from ", "x =")) else "def f():\n    " + body.replace("\n", "\n    ")
    try:
        tree = load(code)
    except SandboxError as err:
        return None, {"kind": err.kind, "plain": err.plain, "raw": err.raw, "line": err.line}, ""
    return call_once(tree, [], name, args)


@pytest.mark.parametrize("body", [
    "return 2 + 3 * 4 - 1", "return 7 // 2 + 7 % 3 + 2 ** 5", "return 7 / 2", "return [n * n for n in range(5) if n % 2]",
    "return {c: ord(c) for c in 'abc'}", "return ' '.join(sorted('the cat sat'.split(), reverse=True))", "return f'{3}/{2.5:.2f} {\"a\"!r}'",
    "total = 0\nfor i, v in enumerate([3, 4]):\n    total += i * v\nreturn total", "a, b = 1, 2\na, b = b, a\nreturn (a, b)",
    "d = {'x': 1}\nd['y'] = d.get('y', 0) + 2\nreturn sorted(d.items())", "return max(1, 2), min([4, 3]), sum([1, 2]), len('abc'), abs(-2)",
    "n = 0\nwhile True:\n    n += 1\n    if n > 3:\n        break\nreturn n", "return 1 < 2 <= 2, not (True and False), 'a' in 'cat', 5 if 0 else 6",
    "xs = [1, 2, 3]\nxs.append(4)\nxs.pop(0)\nxs[0] += 10\nreturn xs[::-1], xs[1:]", "return round(2.675, 2), int('42'), str(3.5), list(zip('ab', (1, 2)))",
])
def test_it_answers_like_python(body):
    scope = {}
    exec("def f():\n    " + body.replace("\n", "\n    "), {}, scope)          # exec is only used here, in the test, on fixed strings
    value, error, _out = run(body)
    assert error is None, error
    assert value == scope["f"]() and type(value) is type(scope["f"]())


def test_functions_call_each_other_and_math_is_the_only_import():
    value, error, _ = run("import math\ndef g(x):\n    return math.floor(x) + 1\ndef f(x=2.5):\n    return g(x)")
    assert error is None and value == 3
    value, error, _ = run("from math import ceil\ndef f():\n    return ceil(2.1)")
    assert value == 3
    for bad in ("import os\ndef f():\n    return 1", "from os import path\ndef f():\n    return 1", "import math as m\ndef f():\n    return 1",
                "return __import__('os')"):
        assert run(bad)[1], bad


@pytest.mark.parametrize("body", [
    "return open('/etc/passwd')", "return eval('1')", "return exec('1')", "return compile('1', 'a', 'eval')", "return globals()", "return locals()",
    "return getattr(1, 'real')", "return vars()", "return input()", "return object", "return type(1)", "return __builtins__", "return ().__class__",
    "return (1).__class__.__mro__", "return ''.__class__", "return [].__class__.__base__.__subclasses__()", "x = 'a'\nreturn x.format(1)",
    "return '{0.__class__}'.format(1)", "return '%s' % 1", "return 'a'.encode()", "return b'abc'", "return 1j", "return ...",
    "return lambda: 1", "class A:\n    pass", "try:\n    pass\nexcept Exception:\n    pass", "with 1:\n    pass", "global x", "yield 1",
    "del x", "raise 1", "assert False", "return {1, 2}", "return [*range(3)]", "return (y := 2)", "x = [1]\nx[0:0] = [2]\nreturn x",
    "x = 1\nx.real = 2", "return f'{1:>100000000}'", "return (-8) ** 0.5", "return math.factorial(5)", "return print.name",
    "def g():\n    pass\nreturn g.__code__", "return id(1)", "return memoryview(b'')", "return help()", "return exit()",
])
def test_escapes_and_unknown_things_are_refused(body):
    value, error, _out = run(body)
    assert error and error["plain"], (body, value)


@pytest.mark.parametrize("body", [
    "while True:\n    pass", "while True:\n    x = 1", "n = 0\nfor a in range(5000):\n    for b in range(5000):\n        n += 1\nreturn n",
    "return f()", "return [0 for a in range(5000) for b in range(5000)]", "x = [1]\nfor v in x:\n    x.append(v)",
    "return 10 ** 10 ** 10", "return 2 ** 100000000", "return 1 << 10 ** 9", "x = 3\nwhile True:\n    x = x * x", "return 'a' * 10 ** 9",
    "return [0] * 10 ** 9", "return range(10 ** 12)", "return list(range(10 ** 7))", "s = 'ab'\nwhile True:\n    s += s", "x = [0]\nwhile True:\n    x += x",
    "s = 'a' * 5000\nreturn s.replace('a', s)", "s = 'a' * 4000\nreturn s.join(['b'] * 4000)", "a = [0] * 4000\nb = [a] * 4000\nc = [b] * 4000\nreturn c == c[:]",
    "a = [0] * 4000\nb = [a] * 4000\nreturn str(b)", "a = [0] * 4000\nb = [a] * 4000\nreturn sum(b, [])", "a = []\na.append(a)\nreturn a == a[0]",
    "t = ()\nfor i in range(100):\n    t = (t, t)\nreturn {t: 1}", "x = []\nwhile True:\n    x = [x]", "return int('9' * 5000)",
    "return math.floor(1e308)", "return sorted([['a' * 5000] * 5000] * 100)", "n = 0\nwhile n < 10 ** 9:\n    n = n + 1\nreturn n",
])
def test_runaway_code_is_stopped_quickly(body):
    if "math." in body:
        body = "import math\ndef f():\n    " + body.replace("\n", "\n    ")
    start = time.perf_counter()
    value, error, _out = run(body)
    assert error and error["kind"] in ("steps", "big", "error", "refused"), (body, error, type(value))
    assert time.perf_counter() - start < 2.0, body


def test_an_endless_loop_is_named_as_one():
    _v, error, _o = run("while 1:\n    pass")
    assert error["kind"] == "steps" and "did not end" in error["plain"]


def test_output_is_capped():
    _v, error, out = run("for i in range(600):\n    print('x' * 50)")
    assert error is None and len(out) < 900 and out.endswith("(output cut)")


def test_errors_say_the_line_in_plain_words():
    _v, error, _o = run("def f():\n    a = 1\n    return a + fuel")
    assert error["line"] == 3 and error["plain"] == "`fuel` was not defined." and "NameError" in error["raw"]
    assert "zero" in run("return 1 / 0")[1]["plain"]
    assert "position" in run("return [1][5]")[1]["plain"]
    assert "no entry" in run("return {}['a']")[1]["plain"]
    error = run("def f(:\n    pass")[1]
    assert error["line"] == 1 and "cannot read line 1" in error["plain"] and "SyntaxError" in error["raw"]
    assert "used before" in run("x = 1\ndef f():\n    y = x\n    x = 2")[1]["plain"]


def test_a_missing_function_says_so():
    _v, error, _o = run("def g():\n    return 1")
    assert "no function called `f`" in error["plain"]


def test_very_long_or_very_deep_code_is_refused():
    for code in ("def f():\n    return " + "1+" * 300 + "1", "def f():\n    return " + "(" * 80 + "1" + ")" * 80 + "+" * 1,
                 "x = 1\n" * 2000, "def f():\n    return " + "-" * 3000 + "1"):
        with pytest.raises(SandboxError):
            load(code)


def test_the_same_code_gives_the_same_result_and_arguments_are_copied():
    xs = [3, 1, 2]
    first = run("def f(xs):\n    xs.sort()\n    return xs", xs)
    assert first[0] == [1, 2, 3] and xs == [3, 1, 2]
    assert run("def f(xs):\n    xs.sort()\n    return xs", xs) == first
