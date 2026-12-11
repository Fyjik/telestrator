"""Optional numeric arrays for native sketch shapes. No interpreter or I/O."""

import ast
import math
import operator

BRIEF = """For geometry, crowds or data, a sketch shape can have each (count or number list, up to 40). In p use arithmetic, %, sin, cos, floor, pi, zero-based i, count n and value v. Repeated ids gain suffixes 0, 1, 2 and so on. For curve or poly a single [x,y] formula joins the samples into one path.
{"op":"draw","shapes":[{"s":"circle","each":12,"id":"orb","p":["80+25*cos(2*pi*i/n)","45+25*sin(2*pi*i/n)",2]}]}"""

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
}
_FUNC = {"sin": math.sin, "cos": math.cos, "floor": math.floor}
_SIZE = {
    "person": 3,
    "figure": 3,
    "line": 4,
    "arrow": 4,
    "circle": 3,
    "ellipse": 4,
    "rect": 4,
    "box": 4,
    "doodle": 3,
    "dot": 2,
    "text": 2,
    "label": 2,
    "curve": 2,
    "poly": 2,
}


def _number(v):
    if type(v) not in (int, float) or not -1e15 <= v <= 1e15:
        raise ValueError("Use finite numbers for each.")
    return float(v)


def _formula(coord):
    """Translate only the specified math grammar to numeric functions."""

    def read(node):
        if isinstance(node, ast.Constant):
            v = _number(node.value)
            return lambda env: v
        if isinstance(node, ast.Name) and node.id in ("i", "v", "n", "pi"):
            return operator.itemgetter(node.id)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            sign = -1 if isinstance(node.op, ast.USub) else 1
            arg = read(node.operand)
            return lambda env: sign * arg(env)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            op, a, b = _OPS[type(node.op)], read(node.left), read(node.right)
            return lambda env: op(a(env), b(env))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in _FUNC
            and len(node.args) == 1
            and not node.keywords
        ):
            fn, arg = _FUNC[node.func.id], read(node.args[0])
            return lambda env: fn(arg(env))
        raise ValueError("Use i, n, v, pi, sin, cos, floor and basic arithmetic in p.")

    if not isinstance(coord, str):
        return read(ast.Constant(coord))
    if len(coord) > 96:
        raise ValueError("Shorten the coordinate formula.")
    try:
        return read(ast.parse(coord.strip(), mode="eval").body)
    except (SyntaxError, UnicodeError) as exc:
        raise ValueError("Invalid coordinate formula in p.") from exc


def _sample(shape):
    count, kind, p = shape["each"], shape.get("s"), shape.get("p")
    if type(count) is int and 1 <= count <= 40:
        values = range(count)
    elif isinstance(count, list) and 1 <= len(count) <= 40:
        values = count
    else:
        raise ValueError("each needs a count or a numeric list of length 1 to 40.")
    if (
        not isinstance(kind, str)
        or kind not in _SIZE
        or not isinstance(p, list)
        or (len(p) != _SIZE[kind] and not (kind == "dot" and len(p) == 3))
    ):
        raise ValueError(
            "Use a simple sketch shape and its usual p, or [x,y] for a path."
        )
    base = shape.copy()
    del base["each"]
    path = kind in ("poly", "curve")
    if path and len(values) < 2:
        raise ValueError("A path needs at least two points.")
    name = base.get("id")
    if name is not None and (not isinstance(name, str) or not 1 <= len(name) <= 22):
        raise ValueError("Use a short part name for each.")
    formulas = [_formula(x) for x in p]
    points = []
    for i, v in enumerate(values):
        env = dict(i=i, v=_number(v), n=len(values), pi=math.pi)
        try:
            pos = [round(f(env), 5) for f in formulas]
        except (ArithmeticError, ValueError) as exc:
            raise ValueError(f"Undefined coordinate at i={i}.") from exc
        if not all(-500 <= x <= 500 for x in pos):
            raise ValueError("Scale each result to sketch coordinates.")
        if path:
            points.extend(pos)
        else:
            item = dict(base, p=pos)
            if name:
                item["id"] = name + str(i)
            yield item
    if path:
        yield dict(base, p=points)


def expand(op):
    """Turn each into ordinary named board shapes, or leave a native op alone."""
    shapes = op.get("shapes")
    if not isinstance(shapes, list) or not any(
        isinstance(s, dict) and "each" in s for s in shapes
    ):
        return op
    result = []
    for s in shapes:
        if not isinstance(s, dict):
            raise ValueError("Each sketch entry must be a shape object.")
        result.extend(_sample(s) if "each" in s else [s])
        if len(result) > 40:
            raise ValueError("Split the drawing into groups of 40 shapes or fewer.")
    return dict(op, shapes=result)
