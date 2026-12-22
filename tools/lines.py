"""What an agent writes happens as it writes it: a line of words is spoken, a line of JSON is drawn.

Astra's answer is read this way as it streams (tools/astra.py). From a shell: tools/draw.sh LOOK < lines."""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "slides" / "tom"))
from fast_agent import take  # noqa: E402

# What belongs to a whole piece rather than to one thing in it.
WHOLE = {"say", "look", "subject", "depth", "style", "look_style", "hold", "keep", "more", "now", "erase", "clear", "sfx", "sfx_at",
         "motif", "tune", "under", "pause", "zoom", "point", "finale", "follow", "revisit", "wait", "guest", "note", "wish",
         "moving", "guide", "ceiling_m", "at_pause"}
BODY = {"items", "act", "steps", "scene", "erase", "clear", "offer", "zoom", "wait", "skip", "pause", "note", "voice_context", "wish", "at_pause"}


def adding(x):
    """{"add": NAME, "part": ...}, as a line writes it, in the one form the page reads. The same words mean the same inside an act, a touch or a landing."""
    if isinstance(x, list):
        return [adding(v) for v in x]
    if not isinstance(x, dict):
        return x
    x = {k: adding(v) for k, v in x.items()}
    if isinstance(x.get("add"), str) and x.keys() & {"part", "parts"}:
        parts = [p for key in ("part", "parts") for p in (lambda v: v if isinstance(v, list) else [v])(x.pop(key, []))]
        x = {"name": x.pop("add"), "add": parts, **x}
    return x


def piece(line):
    """One line as the server takes it. A thing, or a change to a named thing, can stand on its own."""
    line, own = adding(line), set()
    if line.keys() & {"type", "add", "name"}:       # these two can be the thing's own: it swells, it comes along
        own = {"follow"} | ({"zoom"} if isinstance(line.get("zoom"), dict) and "name" not in line["zoom"] else set())
    whole = {k: v for k, v in line.items() if k in WHOLE - own}
    rest = {k: v for k, v in line.items() if k not in WHOLE - own}
    if "type" in rest:
        line = {**whole, "items": [rest]}
    elif "name" in rest and not rest.keys() & BODY:
        line = {**whole, "act": rest}
    line = {"keep": True, **line, "more": True}
    if line.get("erase") in ("all", True) or line.get("clear"):
        line.pop("keep")
    return line


def carry(pen, piece):
    """A pen and a distance hold until another is chosen."""
    if not piece.keys() & {"items", "steps"}:
        return piece
    pen.update({k: piece[k] for k in ("style", "look_style", "depth") if k in piece})
    return {**pen, **piece}


class Lines:
    def __init__(self, send, lost=lambda text: None, let_go=lambda: None):
        self.send, self.lost, self.let_go = send, lost, let_go
        self.clear()

    def clear(self):
        self.text, self.begun = "", False

    def feed(self, delta):
        self.text += delta
        while self.one():
            pass

    def end(self):
        """The writing has stopped, so its last line is whole."""
        self.feed("\n")
        rest, self.text = self.text.strip(), ""
        if rest:
            self.lost(rest)

    def one(self):
        s = self.text = re.sub(r"^(?:[\s,\]}]|\[(?=\s*\{)|```[a-z]*\n)+", "", self.text)
        if not s.startswith("{"):
            # The very first sentence leaves as soon as it is whole. After that
            # there is a voice to follow, and a line is the better breath.
            found = re.search(r'\n|\{"' + ("" if self.begun else r'|(?<=[a-z\d]{2}[.!?…])(?=\s+[A-Z“"])'), s)
            if not found:
                return False
            self.text = s[found.start():]
            words = s[:found.start()].strip()
            self.begun |= len(words) > 1
            if re.search(r"\w", words) and not re.fullmatch(r"(?:done\W*)+", words, re.I):
                self.send(piece({"say": words}))
            return True
        # Still being written, unless another line has begun after it.
        line, self.text, lost = take(s, r'(?<=\n)(?=[^\s"\[\]}\d.-])')
        if lost:
            self.lost(lost.rstrip("\n"))
            return True
        if line is None:
            return False
        if line.get("skip"):
            self.let_go()
        else:
            self.send(piece(line))
        return True


if __name__ == "__main__":
    import os
    from urllib.error import HTTPError
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen
    look, text = sys.argv[1], sys.stdin.read()
    pen = {}

    def post(body):
        body = carry(pen, body)
        try:
            with urlopen(Request("http://127.0.0.1:%s/draw?" % os.getenv("TELE_PORT", "8822") + urlencode({"look": body.pop("look", look)}),
                                 data=json.dumps(body).encode()), timeout=40) as r:
                print(r.read().decode(), flush=True)
        except HTTPError as refused:        # the rest of the answer still goes
            print(refused.read().decode(), flush=True)
    lines = Lines(post, lambda bad: print(json.dumps({"error": "not a whole line of JSON, not sent: " + bad[:200]})))
    lines.feed(text)
    lines.end()
    if re.search(r'(?:^|\n)\W*done\W*$|\{\s*"skip"\s*:\s*true\s*\}', text, re.I):
        post({"skip": True})
