"""Draws a piece while the model is still writing it.

The model writes about 180 characters a second, so a good drawing takes it five seconds or more,
and a piece used to reach the glasses only when its last bracket closed. Here every item, every
part of a model, every part added to one later and every step of a film goes out as its own last
bracket closes, the way a hand draws. rest() gives what is left once the piece is whole.
"""

import json
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "slides" / "tom"))
from fast_agent import unfinished

_decode = json.JSONDecoder().raw_decode


def written(text):
    """A list still being written: its whole objects, and the text of the one that is not."""
    done, s = [], text.lstrip()
    if s.startswith("["):
        s = s[1:].lstrip()
        while s.startswith("{"):
            try:
                value, end = _decode(s)
            except (ValueError, RecursionError):
                return done, s
            done.append(value)
            s = s[end:].lstrip(" \n\t\r,")
    return done, ""


DRAWN = ("items", "steps", "act", "erase", "clear")
PLACE = ("subject", "depth", "style", "look_style", "hold", "ceiling_m", "moving")
END = {"pause", "more"}                        # what a piece says about its own end
SPEAKS = {"at_pause", "so_far", "scene"}       # a piece the page must have whole
# What a model can only be given once its parts are there, and what a change to it can carry.
LATER = {"animate", "handle", "labels", "explode", "pull", "build", "draw"}
CHANGE = {"animate", "handle", "touch", "grab", "perch", "throw", "blow", "travel", "to", "sway",
          "bob", "trail", "push", "follow", "circle", "centre", "hop", "dur", "loop", "face"}
TURNED = {"lathe", "revolve", "spindle", "egg", "drop", "dome", "bowl"}


def pen(parts):
    return round(min(1.2, .35 * len(parts)), 2)


class Growing:
    def __init__(self, send, gap=.4, clock=time.monotonic):
        self.send, self.gap, self.clock, self.serial = send, gap, clock, 0
        self.clear()

    def clear(self):
        self.begun, self.sent, self.count, self.at = False, set(), 0, 0.
        self.model = None                      # the one being built: its name, the fields it has, parts so far
        self.change, self.added = set(), 0     # an act still being written: the fields sent, parts so far

    def feed(self, text, fresh=False):
        """Send whatever has been finished since the last time. fresh: nothing is drawn yet in this answer."""
        now = self.clock()
        if now - self.at < (self.gap if self.begun else .1) or '"items"' not in text and '"act"' not in text and '"steps"' not in text:
            return
        fields, key, tail = unfinished(text)
        # Without a word about keep, a piece replaces what stands. Only the first can be taken at that word early.
        if SPEAKS & fields.keys() or key in SPEAKS or not self.begun and not fresh and "keep" not in fields:
            return
        out = self.take(fields, key, tail)
        if any(out.get(k) for k in DRAWN):
            self.put(fields, out, more=True)
            self.at = now

    def rest(self, piece):
        """What a piece still has to say, now that it is whole."""
        if self.begun:
            out = self.take(piece, final=True)
            piece = {**{k: piece[k] for k in PLACE if k in piece}, "keep": True, **out}
            if piece.keys() <= {"keep", *PLACE}:
                piece = {}
        self.clear()
        return piece

    def put(self, fields, out, **more):
        place = {k: fields[k] for k in PLACE if k in fields} if self.begun else {}
        keep = {"keep": True} if self.begun else {}
        self.begun = True
        self.send({**place, **out, **keep, **more})

    def take(self, fields, key="", tail="", final=False):
        out = {k: v for k, v in fields.items()
               if k not in ("items", "steps", "act") and k not in self.sent and (final or k not in END)}
        acts = []
        for name in ("items", "steps"):
            if name in fields or key == name:
                things, half = (fields[name], "") if name in fields else written(tail)
                things = things if isinstance(things, list) else []
                new = things[self.count:]
                if new and self.model:
                    acts.append(self.finish(new.pop(0)))
                self.count = len(things)
                if half and name == "items":
                    kind, thing = self.build(half)
                    (new if kind == "item" else acts).append(thing) if thing else None
                if new:
                    out[name] = new
        if "act" in fields:
            if "act" not in self.sent:
                left = self.changed(fields["act"])
                acts += left if isinstance(left, list) else [left] if left else []
        elif key == "act" and tail.startswith("{"):
            thing = self.changing(tail)
            acts.append(thing) if thing else None
        if acts:
            out["act"] = acts if len(acts) > 1 else acts[0]
        if final or any(out.get(k) for k in DRAWN):
            self.sent |= out.keys() - {"items", "steps", "act"} | ({"act"} if "act" in fields else set())
        return out

    def build(self, text):
        """A model still being written goes up with the parts it has, and gains the others as they come."""
        fields, key, tail = unfinished(text)
        parts = written(tail)[0] if key == "parts" else []
        if self.model:
            new = parts[self.model["parts"]:]
            self.model["parts"] += len(new)
            return "act", new and dict(name=self.model["name"], add=new, draw=pen(new))
        if fields.get("type") != "model" or not parts or not fields.keys() & {"at", "off"}:
            return "item", None
        self.serial += 1
        name = fields.get("name") if isinstance(fields.get("name"), str) else f"drawing{self.serial}"
        shown = {k: v for k, v in fields.items() if k not in LATER}
        self.model = dict(name=name, fields=set(shown), parts=len(parts))
        return "item", dict(shown, name=name, parts=parts, draw=pen(parts), growing=True)

    def finish(self, item):
        model, self.model = self.model, None
        parts = item.get("parts") or []
        new, left = parts[model["parts"]:], {k: v for k, v in item.items() if k not in model["fields"] | {"parts", "draw", "build", "name"}}
        spins = {a.get("part") for a in left.get("animate") or [] if isinstance(a, dict) and a.get("loop") and isinstance(a.get("part"), str)}
        if left.keys() <= CHANGE and not any(p.get("name") in spins and p.get("kind") in TURNED for p in parts if isinstance(p, dict)):
            return dict(left, name=model["name"], grown=True, **(dict(add=new, draw=pen(new)) if new else {}))
        return dict(name=model["name"], whole={k: v for k, v in item.items() if k not in ("draw", "build", "name")})

    def changing(self, text):
        """Parts being added to something that already stands."""
        fields, key, tail = unfinished(text)
        if key != "add" or not isinstance(fields.get("name"), str):
            return None
        new = written(tail)[0][self.added:]
        if not new:
            return None
        first = {k: v for k, v in fields.items() if k not in LATER and k not in self.change}
        self.change |= first.keys()
        self.added += len(new)
        return dict(first, name=fields["name"], add=new, draw=pen(new))

    def changed(self, act):
        if not self.added or not isinstance(act, dict):
            return act
        left = {k: v for k, v in act.items() if k not in self.change | {"add", "draw", "name"}}
        new = (act.get("add") or [])[self.added:]
        if new:
            left.update(add=new, draw=pen(new))
        return dict(left, name=act["name"]) if left else None
