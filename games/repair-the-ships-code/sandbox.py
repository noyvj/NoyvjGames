"""Repair the Ship's Code: the ship's computer. It runs the player's code by walking the syntax tree itself, one counted operation at a time.

There is no exec, eval or compile-and-run anywhere: the code can only do what the functions below do. Names come from the code, from sandbox_calls'
short list or from nowhere; there are no files, no network, no imports but math, and no way to reach Python's own objects."""

import ast
import operator

import sandbox_calls as calls
from sandbox_limits import (MAX_CALL_DEPTH, MAX_ITEMS, MAX_OUTPUT, STEP_BUDGET, OutOfSteps, Refused, SandboxError, TooBig, checked, too_big, weigh)
from sandbox_nodes import load

BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
          ast.Mod: operator.mod, ast.LShift: operator.lshift, ast.RShift: operator.rshift, ast.BitAnd: operator.and_, ast.BitOr: operator.or_,
          ast.BitXor: operator.xor}
COMPARE = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
           ast.Is: operator.is_, ast.IsNot: operator.is_not, ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}
UNARY = {ast.Not: operator.not_, ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Invert: operator.invert}


class Function:
    def __init__(self, node, own):
        self.node = node
        self.own = own          # False for the helper functions the level brings with it: errors point at the player's line, not theirs
        self.name = node.name
        self.params = [a.arg for a in node.args.args]
        self.defaults = []
        self.locals = set(self.params)
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                self.locals.add(sub.id)

    def __repr__(self):
        return "<function %s>" % self.name


class _Break(Exception):
    pass


class _Continue(Exception):
    pass


class _Return(Exception):
    def __init__(self, value):
        Exception.__init__(self)
        self.value = value


class Frame:
    def __init__(self, values, names=None, parent=None):
        self.values = values
        self.names = names          # the names that are local to a function (None at the top level)
        self.parent = parent


class Interpreter:
    def __init__(self, budget=STEP_BUDGET):
        self.budget = budget
        self.steps = 0
        self.depth = 0
        self.line = 0
        self.own = True
        self.output = []
        self.printed = 0
        self.globals = Frame({})

    def tick(self, n=1):
        self.steps += n
        if self.steps > self.budget:
            raise OutOfSteps("That loop did not end. The ship's computer stopped after %d steps." % self.budget, "step budget used up")

    def write(self, text):
        room = MAX_OUTPUT - self.printed
        if room > 0:
            self.output.append(text[:room])
            if len(text) > room:
                self.output.append("\n(output cut)")
        self.printed += len(text)

    # ---- statements -------------------------------------------------------------------------------------------------
    def block(self, body, frame):
        for node in body:
            self.statement(node, frame)

    def statement(self, node, frame):
        self.tick()
        if self.own:
            self.line = node.lineno
        kind = type(node)
        if kind is ast.Return:
            if frame.parent is None:
                raise SandboxError("A return only works inside a function.", "SyntaxError: 'return' outside function")
            raise _Return(None if node.value is None else self.value(node.value, frame))
        if kind is ast.Assign:
            value = self.value(node.value, frame)
            for target in node.targets:
                self.assign(target, value, frame)
        elif kind is ast.AugAssign:
            self.augment(node, frame)
        elif kind is ast.If:
            self.block(node.body if self.value(node.test, frame) else node.orelse, frame)
        elif kind in (ast.For, ast.While):
            self.loop(node, frame)
        elif kind is ast.Expr:
            self.value(node.value, frame)
        elif kind is ast.FunctionDef:
            fn = Function(node, self.own)
            fn.defaults = [self.value(d, frame) for d in node.args.defaults]
            frame.values[node.name] = fn
        elif kind is ast.Break:
            raise _Break()
        elif kind is ast.Continue:
            raise _Continue()
        elif kind is ast.Import:
            frame.values["math"] = calls.MATH
        elif kind is ast.ImportFrom:
            for alias in node.names:
                frame.values[alias.name] = calls.math_member(alias.name)
        elif kind is not ast.Pass:
            raise Refused("The ship's computer does not run that line.", "statement not allowed: " + kind.__name__)

    def loop(self, node, frame):
        broke = False
        if type(node) is ast.While:
            while True:
                self.tick()
                if self.own:
                    self.line = node.lineno
                if not self.value(node.test, frame):
                    break
                try:
                    self.block(node.body, frame)
                except _Break:
                    broke = True
                    break
                except _Continue:
                    pass
        else:
            source = self.value(node.iter, frame)
            if type(source) is dict:
                source = list(source)
            elif type(source) not in (list, tuple, str, range):
                raise TypeError("'%s' object is not iterable" % type(source).__name__)
            for item in source:
                self.tick()
                self.assign(node.target, item, frame)
                try:
                    self.block(node.body, frame)
                except _Break:
                    broke = True
                    break
                except _Continue:
                    pass
        if not broke:
            self.block(node.orelse, frame)

    def assign(self, target, value, frame):
        self.tick()
        kind = type(target)
        if kind is ast.Name:
            frame.values[target.id] = value
        elif kind is ast.Subscript:
            box = self.value(target.value, frame)
            key = self.key(target.slice, frame)
            if type(box) not in (list, dict):
                raise TypeError("'%s' object does not support item assignment" % type(box).__name__)
            if type(box) is list and isinstance(key, slice):
                raise Refused("Writing into a slice is switched off.", "slice assignment not allowed")
            box[key] = value
            checked(box)
        elif kind in (ast.Tuple, ast.List):
            if type(value) not in (list, tuple, str, range) or len(value) != len(target.elts):
                raise ValueError("cannot unpack: the number of names and values differs")
            for sub, item in zip(target.elts, value):
                self.assign(sub, item, frame)
        else:
            raise Refused("That cannot be written to.", "assignment target not allowed")

    def augment(self, node, frame):
        target = node.target
        if type(target) is ast.Name:
            old = self.name(target.id, frame)
            frame.values[target.id] = self.combine(node.op, old, self.value(node.value, frame), in_place=True)
        elif type(target) is ast.Subscript:
            box = self.value(target.value, frame)
            key = self.key(target.slice, frame)
            if type(box) not in (list, dict) or isinstance(key, slice):
                raise TypeError("'%s' object does not support item assignment" % type(box).__name__)
            box[key] = self.combine(node.op, box[key], self.value(node.value, frame), in_place=True)
        else:
            raise Refused("That cannot be written to.", "assignment target not allowed")

    # ---- values -----------------------------------------------------------------------------------------------------
    def name(self, name, frame):
        if name in frame.values:
            return frame.values[name]
        if frame.names is not None and name in frame.names:
            raise UnboundLocalError("local variable '%s' referenced before assignment" % name)
        scope = frame.parent
        while scope is not None:
            if name in scope.values:
                return scope.values[name]
            scope = scope.parent
        if name in calls.BUILTINS:
            return calls.BUILTINS[name]
        raise NameError("name '%s' is not defined" % name)

    def key(self, node, frame):
        if type(node) is ast.Slice:
            parts = [None if p is None else self.value(p, frame) for p in (node.lower, node.upper, node.step)]
            return slice(*parts)
        if type(node).__name__ == "Index":          # only older Pythons wrap a subscript this way
            node = node.value
        out = self.value(node, frame)
        weigh(out)
        return out

    def power(self, a, b):
        if type(a) in (int, bool) and type(b) in (int, bool) and b > 0 and abs(a) > 1 and b * a.bit_length() > 600:
            raise too_big("That number")
        return checked(a ** b)

    def combine(self, op, a, b, in_place=False):
        kind = type(op)
        if kind is ast.Pow:
            return self.power(a, b)
        if kind is ast.Mult:
            for seq, count in ((a, b), (b, a)):
                if type(seq) in (str, list, tuple):
                    if type(count) not in (int, bool):
                        break
                    if len(seq) * count > MAX_ITEMS:
                        raise too_big("That text" if type(seq) is str else "That list")
                    self.tick(len(seq) * max(count, 0) // 8)
        elif kind is ast.Mod and type(a) is str:
            raise Refused("The %-style of formatting is switched off. Use an f-string.", "% formatting not allowed")
        elif kind is ast.LShift and type(b) is int and b > 500:
            raise too_big("That number")
        elif kind is ast.Add and type(a) in (str, list, tuple) and type(b) is type(a):
            if len(a) + len(b) > MAX_ITEMS:
                raise too_big("That text" if type(a) is str else "That list")
            self.tick((len(a) + len(b)) // 8)
        if kind not in BINARY:
            raise Refused("That operator is switched off.", "operator not allowed")
        if in_place and type(a) is list and kind is ast.Add:
            a.extend(calls.BUILTINS["list"].fn(self, [b], {}))
            return checked(a)
        return checked(BINARY[kind](a, b))

    def value(self, node, frame):
        self.tick()
        if self.own and hasattr(node, "lineno"):
            self.line = node.lineno
        kind = type(node)
        if kind is ast.Constant:
            return checked(node.value)
        if kind is ast.Name:
            return self.name(node.id, frame)
        if kind is ast.BinOp:
            a = self.value(node.left, frame)
            return self.combine(node.op, a, self.value(node.right, frame))
        if kind is ast.Compare:
            left = self.value(node.left, frame)
            for op, right_node in zip(node.ops, node.comparators):
                right = self.value(right_node, frame)
                if type(op) not in (ast.Is, ast.IsNot):
                    self.tick((weigh(left) + weigh(right)) // 8)
                if not COMPARE[type(op)](left, right):
                    return False
                left = right
            return True
        if kind is ast.BoolOp:
            stop = type(node.op) is ast.Or
            out = None
            for item in node.values:
                out = self.value(item, frame)
                if bool(out) is stop:
                    return out
            return out
        if kind is ast.UnaryOp:
            return checked(UNARY[type(node.op)](self.value(node.operand, frame)))
        if kind is ast.IfExp:
            return self.value(node.body if self.value(node.test, frame) else node.orelse, frame)
        if kind is ast.Call:
            return self.call(node, frame)
        if kind in (ast.List, ast.Tuple):
            items = [self.value(e, frame) for e in node.elts]
            return checked(items if kind is ast.List else tuple(items))
        if kind is ast.Dict:
            out = {}
            for k, v in zip(node.keys, node.values):
                if k is None:
                    raise Refused("The ** unpacking is switched off.", "** not allowed")
                key = self.value(k, frame)
                weigh(key)
                out[key] = self.value(v, frame)
            return checked(out)
        if kind is ast.Subscript:
            box = self.value(node.value, frame)
            if type(box) not in (list, tuple, str, dict, range):
                raise TypeError("'%s' object is not subscriptable" % type(box).__name__)
            key = self.key(node.slice, frame)
            out = box[key]
            if isinstance(key, slice):
                self.tick(len(out) // 8)
            return out
        if kind in (ast.ListComp, ast.GeneratorExp, ast.DictComp):
            return self.comprehension(node, frame)
        if kind is ast.JoinedStr:
            text = "".join(self.value(part, frame) for part in node.values)
            return checked(text)
        if kind is ast.FormattedValue:
            spec = "" if node.format_spec is None else self.value(node.format_spec, frame)
            return calls.formatted(self, self.value(node.value, frame), node.conversion, spec)
        if kind is ast.Attribute:
            obj = self.value(node.value, frame)
            if obj is calls.MATH:
                return calls.math_member(node.attr)
            raise Refused("A dot is only for calling a method, like name.upper(), or for math.", "attribute access not allowed: " + node.attr)
        raise Refused("The ship's computer does not run that.", "expression not allowed: " + kind.__name__)

    def comprehension(self, node, frame):
        inner = Frame({}, None, frame)
        out = {} if type(node) is ast.DictComp else []

        def walk(index):
            if index == len(node.generators):
                if len(out) >= MAX_ITEMS:
                    raise too_big("That list")
                if type(node) is ast.DictComp:
                    key = self.value(node.key, inner)
                    weigh(key)
                    out[key] = self.value(node.value, inner)
                else:
                    out.append(self.value(node.elt, inner))
                return
            gen = node.generators[index]
            source = self.value(gen.iter, inner if index else frame)
            if type(source) not in (list, tuple, str, range, dict):
                raise TypeError("'%s' object is not iterable" % type(source).__name__)
            for item in source:
                self.tick()
                self.assign(gen.target, item, inner)
                if all(self.value(test, inner) for test in gen.ifs):
                    walk(index + 1)

        walk(0)
        return out

    def call(self, node, frame):
        func = node.func
        if type(func) is ast.Attribute:
            obj = self.value(func.value, frame)
            target = calls.math_member(func.attr) if obj is calls.MATH else calls.method(obj, func.attr)
        else:
            target = self.value(func, frame)
        args = [self.value(a, frame) for a in node.args]
        kwargs = {}
        for word in node.keywords:
            if word.arg is None or word.arg.startswith("_"):
                raise Refused("The ** unpacking is switched off.", "** not allowed")
            kwargs[word.arg] = self.value(word.value, frame)
        if self.own:
            self.line = node.lineno
        if isinstance(target, Function):
            return self.run_function(target, args, kwargs)
        if isinstance(target, calls.Builtin):
            return target.fn(self, args, kwargs)
        raise TypeError("'%s' object is not callable" % type(target).__name__)

    def run_function(self, fn, args, kwargs=None):
        kwargs = dict(kwargs or {})
        if self.depth >= MAX_CALL_DEPTH:
            raise OutOfSteps("A function kept calling itself and was stopped.", "RecursionError: maximum call depth reached")
        if len(args) > len(fn.params):
            raise TypeError("%s() takes %d values but %d were given" % (fn.name, len(fn.params), len(args)))
        values = dict(zip(fn.params, args))
        first_default = len(fn.params) - len(fn.defaults)
        for i, name in enumerate(fn.params[len(args):], len(args)):
            if name in kwargs:
                values[name] = kwargs.pop(name)
            elif i >= first_default:
                values[name] = fn.defaults[i - first_default]
            else:
                raise TypeError("%s() is missing a value for '%s'" % (fn.name, name))
        if kwargs:
            raise TypeError("%s() got an unexpected named value" % fn.name)
        frame = Frame(values, fn.locals, self.globals)
        was_own, self.own = self.own, fn.own
        self.depth += 1
        try:
            self.block(fn.node.body, frame)
            result = None
        except _Return as out:
            result = out.value
        except (_Break, _Continue):
            raise SandboxError("break and continue only work inside a loop.", "SyntaxError: not inside a loop")
        self.depth -= 1
        self.own = was_own
        return result

    def run_module(self, tree, own=True):
        was_own, self.own = self.own, own
        try:
            self.block(tree.body, self.globals)
        except (_Break, _Continue):
            raise SandboxError("break and continue only work inside a loop.", "SyntaxError: not inside a loop")
        self.own = was_own


__all__ = ["Interpreter", "Function", "load", "SandboxError", "OutOfSteps", "Refused", "TooBig"]
