"""Puts a drawing on the board while the model is still writing it.

A good picture is one to three thousand characters, which takes the model ten seconds or more to
write, and it used to reach the board only when its last bracket closed. Here the opening shapes go
up as soon as they are whole and the rest join them, so the pen starts while the picture is still
being thought out. The board treats the joined strokes as one drawing ("grow").
"""

import json
import re
import time

from fast_agent import unfinished

TAG = re.compile(r"<!--.*?-->|<(/?)([\w:-]+)((?:[^>\"']|\"[^\"]*\"|'[^']*')*?)(/?)>", re.S)
STYLE = re.compile(r"""^(?:\s+(?:stroke|fill|stroke-width|stroke-linecap|stroke-linejoin|fill-opacity|stroke-opacity|font-size|text-anchor)\s*=\s*(?:"[^"]*"|'[^']*'))*\s*$""")
WHOLE = {"hold", "after", "from", "enter", "in", "cues"}  # drawings the board needs all at once
PLACE = {"at", "w", "x", "y"}
MOVES = {"animate", "motion"}


def text_so_far(raw):
    """The words of a JSON string that is still being written."""
    if not raw.startswith('"'):
        return ""
    raw = re.sub(r"\\(?:u[0-9a-fA-F]{0,3})?$", "", raw[1:]) if len(raw) - len(raw.rstrip("\\")) != 2 else raw[1:]
    try:
        return json.loads('"' + raw + '"', strict=False)
    except ValueError:
        return ""


def shapes(svg):
    """The opening tag of a drawing, and each shape in it that is already whole. A group that only
    sets colour and weight is opened up, so its shapes can go up one by one."""
    head = re.search(r"<svg\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*>", svg)
    if not head:
        return "", []
    found, stack, start, wrap = [], [], None, ""
    for m in TAG.finditer(svg, head.end()):
        close, name, attrs, alone = m.groups()
        if not name:
            continue
        if close:
            if not stack:
                break
            stack.pop()
            if start is None and not stack:
                wrap = ""  # the end of a group that was opened up
                continue
            if len(stack) == (1 if wrap else 0):
                found.append((wrap + svg[start:m.end()] + "</g>") if wrap else svg[start:m.end()])
                start = None
            continue
        if start is None and not stack and name == "g" and not alone and STYLE.match(attrs):
            stack.append(name)
            wrap = m.group(0)
            continue
        if start is None:
            start = m.start()
        if not alone:
            stack.append(name)
        elif len(stack) == (1 if wrap else 0):
            found.append((wrap + svg[start:m.end()] + "</g>") if wrap else svg[start:m.end()])
            start = None
    return head.group(0), found


class Inking:
    def __init__(self, send, gap=.5, clock=time.monotonic):
        self.send, self.gap, self.clock = send, gap, clock
        self.clear()

    def clear(self):
        self.head, self.count, self.at = None, 0, 0.

    def feed(self, text):
        """Look at an operation that is not finished, and put up what is whole."""
        if self.head is None and '"svg"' not in text:
            return
        if self.clock() < self.at:
            return
        fields, field, raw = unfinished(text)
        if self.head is not None and fields.get("id") != self.head["id"]:
            self.clear()  # the drawing before this one was given up unfinished
        svg = fields.pop("svg", None)
        if svg is None:
            svg = text_so_far(raw) if field == "svg" else ""
        if self.head is None and not self.ours(fields):
            return
        self.put(fields, svg)

    def ours(self, op):
        return (
            isinstance(op.get("id"), str)
            and (op.get("op") == "draw" or op.get("op") == "add" and op.get("kind") == "art")
            and not WHOLE & set(op)
        )

    def put(self, fields, svg):
        frame, found = shapes(svg)
        fresh = found[self.count:]
        if not fresh:
            return
        # A lone definition draws nothing: wait for something to see.
        if self.head is None and all(re.match(r"<defs\b", s) for s in fresh):
            return
        op = dict(fields, svg=frame + "".join(fresh) + "</svg>")
        if self.head is None:
            self.head = fields
        else:
            op = {"op": "draw", "id": self.head["id"], "svg": op["svg"], "grow": True}
        self.count = len(found)
        self.at = self.clock() + self.gap
        self.send(op)

    def rest(self, op):
        """The operation is whole. What still has to go to the board, as a list."""
        head, sent = self.head, self.count
        self.clear()
        if head is None or op.get("id") != head["id"]:
            return [op]
        frame, found = shapes(str(op.get("svg", "")))
        late = {k: v for k, v in op.items() if k not in head and k != "svg"}
        out, last = [], {"op": "draw", "id": head["id"], "grow": True}
        if found[sent:]:
            last["svg"] = frame + "".join(found[sent:]) + "</svg>"
        last.update({k: late.pop(k) for k in MOVES & set(late)})
        if len(last) > 3:
            out.append(last)
        if PLACE & set(late):
            out.append({"op": "move", "id": head["id"], **{k: late.pop(k) for k in PLACE & set(late)}})
        if late:
            out.append({"op": "edit", "id": head["id"], **late})
        return out
