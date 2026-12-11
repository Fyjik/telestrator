import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]), *sys.path]):
    from plot_tool import BRIEF, expand


class NumericShapes(unittest.TestCase):
    def test_native_shapes_pass_through(self):
        for op in [
            {"op": "look"},
            {"op": "add", "shapes": [dict(s="plot", fn="sin(x)")]},
        ]:
            self.assertIs(expand(op), op)

    def test_example_is_native_after_expansion(self):
        op = json.loads(BRIEF.splitlines()[-1])
        result = expand(op)["shapes"]
        self.assertEqual(len(result), 12)
        self.assertEqual(result[3], dict(s="circle", id="orb3", p=[80, 70, 2]))
        self.assertEqual(len(op["shapes"]), 1)
        self.assertEqual(op["shapes"][0]["each"], 12)

    def test_series_styles_motion_and_paths(self):
        shape = dict(
            s="rect",
            id="r",
            each=[8, 10],
            p=["5+10*i", "50-v", 8, "v"],
            c="sky",
            sway=2,
        )
        line = dict(s="poly", id="line", each=[8, 10], p=["9+10*i", "50-v"], flow=2)
        a, b, c = expand(dict(op="draw", shapes=[shape, line]))["shapes"]
        self.assertEqual(a, dict(s="rect", id="r0", p=[5, 42, 8, 8], c="sky", sway=2))
        self.assertEqual(b["p"], [15, 40, 8, 10])
        self.assertEqual(c, dict(s="poly", id="line", p=[9, 42, 19, 40], flow=2))

    def test_grid(self):
        grid = dict(s="person", each=8, p=["5+8*(i%4)", "20+20*floor(i/4)", 12])
        self.assertEqual(expand(dict(shapes=[grid]))["shapes"][-1]["p"], [29, 40, 12])

    def test_malformed_or_unbounded(self):
        for x in [
            "i.__class__",
            "open('test')",
            "x",
            "2**200",
            "10/0",
            "",
            "sin(i,3)",
            "1e999",
            "1e300*1e300",
            "600",
            "True",
            "[]",
            "i" * 200,
            False,
            {},
            None,
        ]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                expand(dict(shapes=[dict(s="dot", each=5, p=[x, 0])]))
        for n in [0, -1, None, True, 41, [1, "2"], [float("nan")], {}, [], 2.2]:
            with self.subTest(n=n), self.assertRaises(ValueError):
                expand(dict(shapes=[dict(s="dot", each=n, p=[0, 0])]))
        with self.assertRaises(ValueError):
            expand(dict(shapes=[dict(s="dot", each=21, p=[0, 0])] * 2))
