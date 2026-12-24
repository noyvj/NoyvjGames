"""Repair the Ship's Code: which pieces of Python the sandbox reads at all. Anything not on the list is refused before a single line runs."""

import ast

from sandbox_limits import MAX_DEPTH, MAX_NODES, MAX_SOURCE, Refused, SandboxError

_ALLOWED_NAMES = (
    "Module FunctionDef arguments arg Return Assign AugAssign For While If Expr Pass Break Continue Import ImportFrom alias "
    "BoolOp BinOp UnaryOp Compare IfExp Call keyword Constant Name Load Store List Tuple Dict Subscript Slice Index Attribute "
    "ListComp GeneratorExp DictComp comprehension JoinedStr FormattedValue "
    "And Or Not UAdd USub Invert Add Sub Mult Div FloorDiv Mod Pow LShift RShift BitAnd BitOr BitXor "
    "Eq NotEq Lt LtE Gt GtE Is IsNot In NotIn"
).split()
ALLOWED = tuple(getattr(ast, name) for name in _ALLOWED_NAMES if hasattr(ast, name))

FRIENDLY = {
    "ClassDef": "classes", "Try": "try and except", "With": "with blocks", "Lambda": "lambda", "Global": "global", "Nonlocal": "nonlocal",
    "Yield": "yield", "YieldFrom": "yield", "Await": "await", "AsyncFunctionDef": "async", "Delete": "del", "Raise": "raise",
    "Assert": "assert", "Set": "sets", "SetComp": "sets", "Starred": "the * unpacking", "NamedExpr": "the := operator",
    "AnnAssign": "type notes", "Match": "match", "MatMult": "the @ operator",
}


def _bad(node, plain, raw):
    return Refused(plain, raw, getattr(node, "lineno", 0))


def _check_node(node):
    if not isinstance(node, ALLOWED):
        name = type(node).__name__
        word = FRIENDLY.get(name, name)
        raise _bad(node, "The ship's computer does not run %s." % word, "not allowed in the sandbox: " + name)
    if isinstance(node, ast.Name) and node.id.startswith("__"):
        raise _bad(node, "Names with two underscores are switched off.", "name not allowed: " + node.id)
    if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
        raise _bad(node, "Hidden attributes are switched off.", "attribute not allowed: " + node.attr)
    if isinstance(node, ast.Constant) and not (node.value is None or type(node.value) in (bool, int, float, str)):
        raise _bad(node, "That kind of value is switched off.", "constant not allowed: " + type(node.value).__name__)
    if isinstance(node, ast.FunctionDef):
        args = node.args
        if node.decorator_list or args.vararg or args.kwarg or args.kwonlyargs or getattr(args, "posonlyargs", None) or node.returns:
            raise _bad(node, "Keep the function's first line simple: names in brackets, nothing else.", "function form not allowed")
        if node.name.startswith("__") or any(a.arg.startswith("__") or a.annotation for a in args.args):
            raise _bad(node, "Names with two underscores and type notes are switched off.", "parameter not allowed")
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
        if any(n != "math" for n in names) or any(a.asname for a in node.names):
            raise _bad(node, "Only the math module can be imported on this ship.", "ImportError: import not allowed")


def load(source):
    """The checked syntax tree of `source`, or a SandboxError saying in plain words why not."""
    if not isinstance(source, str) or len(source) > MAX_SOURCE:
        raise Refused("The code is too long for this system (the limit is %d characters)." % MAX_SOURCE)
    try:
        tree = ast.parse(source, "system.py", "exec")
    except SyntaxError as err:
        what = err.msg or "invalid syntax"
        raise SandboxError("Python cannot read line %d yet: check the colons, brackets, quotes and indenting." % (err.lineno or 1),
                           "SyntaxError: " + what, err.lineno or 1)
    except (ValueError, MemoryError, RecursionError):
        raise Refused("That code is too tangled to read. Try something shorter.")
    stack = [(tree, 0)]
    count = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if count > MAX_NODES or depth > MAX_DEPTH:
            raise _bad(node, "That code is too long or too deeply nested for this system.", "the sandbox limit on code size was reached")
        _check_node(node)
        for child in ast.iter_child_nodes(node):
            stack.append((child, depth + 1))
    return tree
