"""A name defined twice in one Python file silently keeps only the last one: a second test function hides the first,
and a second list replaces the first. Merging two branches that each added to the same place has done exactly that
here (two `ENGINE_GAMES = [...]` lines, so half the games stopped being tested), so it is checked everywhere."""
import ast
import collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATTERNS = ("shared/**/*.py", "scripts/**/*.py", "app/**/*.py", "games/*/tests/**/*.py", "games/*/tools/**/*.py")
DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
LITERALS = (ast.List, ast.Dict, ast.Set, ast.Tuple)


def _counted(body, module_level):
    names = collections.Counter()
    for node in body:
        if isinstance(node, DEFINITIONS):
            if not any(isinstance(d, ast.Attribute) and d.attr in ("setter", "deleter") for d in node.decorator_list):
                names[node.name] += 1
        elif module_level and isinstance(node, ast.Assign) and isinstance(node.value, LITERALS):
            for target in node.targets:
                # `X = [*X, more]` builds on the first one, so nothing is lost
                if isinstance(target, ast.Name) and not any(isinstance(n, ast.Name) and n.id == target.id for n in ast.walk(node.value)):
                    names[target.id] += 1
    return [name for name, count in names.items() if count > 1]


def duplicates(source):
    """What `source` defines more than once: names in the module or in one class, and keys in one dict literal."""
    tree = ast.parse(source)
    found = list(_counted(tree.body, True))
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            found += ["%s.%s" % (node.name, name) for name in _counted(node.body, False)]
        elif isinstance(node, ast.Dict):
            keys = collections.Counter(k.value for k in node.keys if isinstance(k, ast.Constant))
            found += ["key %r" % key for key, count in keys.items() if count > 1]
    return found


def test_no_python_file_defines_a_name_twice():
    paths = [p for pattern in PATTERNS for p in ROOT.glob(pattern)]
    assert len(paths) > 1000
    bad = {}
    for path in paths:
        found = duplicates(path.read_text(encoding="utf-8"))
        if found:
            bad[path.relative_to(ROOT).as_posix()] = found
    assert not bad, bad


def test_the_check_sees_each_kind_of_repeat():
    assert duplicates("A = [1]\nA = [2]") == ["A"]
    assert duplicates("def test_x(): pass\ndef test_x(): pass") == ["test_x"]
    assert duplicates("class C:\n    def f(self): pass\n    def f(self): pass") == ["C.f"]
    assert duplicates("D = {'a': 1, 'a': 2}") == ["key 'a'"]
    assert duplicates("A = [1]\nA = [*A, 2]\nx = 1\nx = 2") == []
