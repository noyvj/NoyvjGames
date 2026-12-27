"""Assembly Line -- the things that travel on the belts and the pieces that move and change them.

An item is a short text: a shape, or a shape and a paint ("wheel", "wheel.red"). A tool is a piece the player can put on the floor: it covers
`span` squares in a straight line from the square it is placed on, sends what enters it `reach` squares that way, and costs `cost` coins.
`ops` are the changes a machine makes, in order. Nothing here has a DOM, a clock or luck."""

RAW = ("block", "sheet", "wire", "cloth")

# shape -> the words for it
SHAPES = {
    "block": "wood block", "sheet": "tin sheet", "wire": "wire", "cloth": "cloth",
    "plank": "plank", "peg": "peg", "cup": "tin cup", "tube": "tin tube", "spring": "spring", "sail": "sail", "fin": "tail fin",
    "wheel": "wheel", "frame": "frame", "bell": "bell", "whistle": "whistle", "ring": "ring",
    "top": "spinning top", "boat": "sail boat", "drum": "drum", "rattle": "rattle", "jack": "bouncing jack", "rocket": "rocket",
    "cart": "cart", "kite": "kite",
    "steamer": "paddle steamer", "yacht": "land yacht", "popup": "jack-in-a-cup", "drummer": "drummer", "comet": "comet car", "chime": "wind chime",
}
SHAPE_IDS = tuple(SHAPES)

PAINTS = ("red", "blue", "yellow")

# operation -> {shape in: shape out}. A paint takes any shape and changes only its colour.
OPS = {
    "saw": {"block": "plank", "tube": "ring"},
    "lathe": {"block": "peg", "plank": "wheel"},
    "press": {"sheet": "cup"},
    "roll": {"sheet": "tube"},
    "drill": {"plank": "frame", "cup": "bell", "tube": "whistle"},
    "wind": {"wire": "spring"},
    "shear": {"cloth": "sail", "sheet": "fin"},
}
PAINT_OPS = {"red": "paint red", "blue": "paint blue", "yellow": "paint yellow"}

# the joiner: an unordered pair of shapes -> the toy
RECIPES = {
    frozenset(("wheel", "peg")): "top",
    frozenset(("plank", "sail")): "boat",
    frozenset(("cup", "cloth")): "drum",
    frozenset(("cup", "peg")): "rattle",
    frozenset(("spring", "peg")): "jack",
    frozenset(("tube", "fin")): "rocket",
    frozenset(("frame", "wheel")): "cart",
    frozenset(("frame", "sail")): "kite",
    frozenset(("boat", "wheel")): "steamer",
    frozenset(("cart", "sail")): "yacht",
    frozenset(("jack", "cup")): "popup",
    frozenset(("drum", "peg")): "drummer",
    frozenset(("rocket", "wheel")): "comet",
    frozenset(("frame", "bell")): "chime",
}


def shape_of(item):
    return item.split(".", 1)[0]


def paint_of(item):
    return item.split(".", 1)[1] if "." in item else None


def make(shape, paint=None):
    return shape + "." + paint if paint else shape


def item_name(item):
    paint = paint_of(item)
    name = SHAPES.get(shape_of(item), shape_of(item))
    return paint + " " + name if paint else name


def apply_op(op, item):
    """The item after one operation, or None when the machine cannot work it."""
    if op in PAINTS:
        return make(shape_of(item), op)
    out = OPS[op].get(shape_of(item))
    return make(out, paint_of(item)) if out else None


def join(a, b):
    """The toy two items make, or None: unknown pair, or two different paints."""
    out = RECIPES.get(frozenset((shape_of(a), shape_of(b))))
    if out is None or shape_of(a) == shape_of(b):
        return None
    paints = {p for p in (paint_of(a), paint_of(b)) if p}
    if len(paints) > 1:
        return None
    return make(out, paints.pop() if paints else None)


# ---- the pieces ----------------------------------------------------------------------------------------------------------------
OP_NAMES = {"saw": "saw", "lathe": "lathe", "press": "press", "roll": "roller", "drill": "drill", "wind": "winder", "shear": "shears",
            "red": "red paint", "blue": "blue paint", "yellow": "yellow paint"}
OP_IDS = ("saw", "lathe", "press", "roll", "drill", "wind", "shear") + PAINTS

# the combo machines that exist (two operations in one square)
COMBOS = (("saw", "lathe"), ("saw", "drill"), ("press", "drill"), ("roll", "drill"), ("roll", "saw"), ("lathe", "red"), ("shear", "blue"),
          ("press", "yellow"))


# One character per tool in saved designs, in the order the tools are listed below. Only ever add to the end.
_ALPHABET = "=+^jslprdwheuyABCDEFGHIJKLMNOPQRTUVWXYZ0123456789"


def _tool(tid, name, cost, span, reach, ops=()):
    return {"id": tid, "name": name, "cost": cost, "span": span, "reach": reach, "ops": tuple(ops)}


def _build_tools():
    tools = [_tool("belt", "Belt", 1, 1, 1), _tool("long", "Long belt", 4, 3, 3), _tool("thrower", "Thrower", 4, 1, 2), _tool("joiner", "Joiner", 5, 1, 1)]
    for op in OP_IDS:
        tools.append(_tool(op, "Small " + OP_NAMES[op], 6, 1, 1, (op,)))
        tools.append(_tool("bench-" + op, "Bench " + OP_NAMES[op], 3, 2, 2, (op,)))
    for a, b in COMBOS:
        tools.append(_tool("combo-%s-%s" % (a, b), "Combo %s and %s" % (OP_NAMES[a], OP_NAMES[b]), 13, 1, 1, (a, b)))
    for tool, code in zip(tools, _ALPHABET):
        tool["code"] = code
    return tools


_LIST = _build_tools()
TOOLS = {t["id"]: t for t in _LIST}
TOOL_IDS = tuple(t["id"] for t in _LIST)
BY_CODE = {t["code"]: t["id"] for t in _LIST}


def describe(tool_id):
    """One plain sentence about a piece."""
    t = TOOLS[tool_id]
    if tool_id == "belt":
        return "Moves a part 1 square. 1 square, 1 coin."
    if tool_id == "long":
        return "Moves a part 3 squares in one straight piece. 3 squares, 4 coins."
    if tool_id == "thrower":
        return "Tosses a part 2 squares ahead, over anything. 1 square, 4 coins."
    if tool_id == "joiner":
        return "Waits for two parts, from the back or sides, and sends out the toy. 1 square, 5 coins."
    words = " then ".join(_what(op) for op in t["ops"])
    return "%s. %d square%s, %d coins." % (words[0].upper() + words[1:], t["span"], "" if t["span"] == 1 else "s", t["cost"])


def _what(op):
    if op in PAINTS:
        return "paints a part " + op
    return ", ".join("turns %s into %s" % (SHAPES[a], SHAPES[b]) for a, b in OPS[op].items())
