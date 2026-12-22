"""A drawing goes up while the author is still writing it, once and in order."""

import json
from pathlib import Path
import re
import sys
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parents[1])]
from inking import Inking, shapes


def play(op, step=7):
    """Feed an operation a few characters at a time; what went out early, and what was left."""
    now = [0.0]
    early = []
    ink = Inking(early.append, clock=lambda: now[0])
    text = json.dumps(op)
    for n in range(step, len(text), step):
        now[0] += step / 180
        ink.feed(text[:n])
    return early, ink.rest(op)


def marks(ops):
    return re.findall(r"<(?:path|circle|text|rect)[^>]*>", "".join(o.get("svg", "") for o in ops))


SVG = (
    "<svg viewBox='0 0 300 180'><path d='M10 90 Q80 20 150 90 T290 90' stroke='nib:teal' fill='none'/>"
    "<g stroke='gold' fill='none'><circle cx='40' cy='40' r='12'/><path d='M40 10 L40 22'/></g>"
    "<g id='sail'><path d='M73 55V24Q57 35 58 55Z' fill='gouache:gold'/><text x='80' y='40'>the \"sail\"</text></g>"
    "<path d='M0 170 L300 170' stroke='ink'/></svg>"
)


class InkingTest(unittest.TestCase):
    def test_the_opening_shapes_go_up_early_and_each_shape_once(self):
        early, rest = play(dict(op="add", kind="art", id="boat", w=90, at="centre", svg=SVG))
        self.assertEqual(early[0]["op"], "add")
        self.assertEqual((early[0]["w"], early[0]["at"]), (90, "centre"))
        self.assertGreater(len(early), 1)
        for op in early[1:] + rest:
            self.assertEqual((op["op"], op["id"], op["grow"]), ("draw", "boat", True))
        self.assertEqual(marks(early + rest), marks([dict(svg=SVG)]))
        self.assertTrue(all("viewBox='0 0 300 180'" in o["svg"] for o in early + rest))

    def test_shapes_of_a_drawing_never_land_on_the_one_given_up_before_it(self):
        now, early = [0.0], []
        ink = Inking(early.append, clock=lambda: now[0])
        for name in ("sun", "boat"):        # the sun never got its closing bracket
            text = json.dumps(dict(op="add", kind="art", id=name, svg=SVG))
            for n in range(7, len(text), 7):
                now[0] += .04
                ink.feed(text[:n])
        self.assertEqual({"sun", "boat"}, {op["id"] for op in early})
        self.assertEqual(marks(op for op in early if op["id"] == "boat"),
                         marks(op for op in early if op["id"] == "sun"))

    def test_a_named_group_arrives_whole(self):
        early, rest = play(dict(op="add", kind="art", id="boat", svg=SVG), step=3)
        sent = [o["svg"] for o in early + rest if "id='sail'" in o["svg"]]
        self.assertEqual(len(sent), 1)
        self.assertIn("</text></g>", sent[0])

    def test_movement_waits_for_the_parts(self):
        op = dict(op="draw", id="boat", svg=SVG, animate=[dict(id="sail", rotate=[-4, 4], dur=2)])
        early, rest = play(op)
        self.assertNotIn("grow", early[0])
        self.assertTrue(all("animate" not in o for o in early))
        self.assertEqual(rest[-1]["animate"], op["animate"])

    def test_some_drawings_wait_until_they_are_whole(self):
        for extra in (dict(hold="next"), dict(after=3), dict(cues=True)):
            op = dict(op="add", kind="art", id="boat", **extra, svg=SVG)
            self.assertEqual(play(op), ([], [op]))
        for op in (dict(op="add", kind="art", svg=SVG, id="late"), dict(op="add", kind="text", id="t", text="svg")):
            self.assertEqual(play(op), ([], [op]))

    def test_an_unclosed_shape_is_not_sent(self):
        self.assertEqual(shapes("<svg viewBox='0 0 9 9'><path d='M0 0'/><path d='M1")[1], ["<path d='M0 0'/>"])
        self.assertEqual(shapes("<svg><defs><g")[1], [])


if __name__ == "__main__":
    unittest.main()
