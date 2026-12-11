"""The local author should only be taught actions this board can execute."""

import ast
import json
from pathlib import Path
import re
import runpy
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tom import Ops, instructions  # noqa: E402


class AuthorBriefTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prompt = instructions()
        decoder = json.JSONDecoder()
        cls.examples = [
            decoder.raw_decode(cls.prompt, start.start())[0]
            for start in re.finditer(r'\{\s*"op"\s*:', cls.prompt)
        ]

    def test_icon_rows_and_every_live_look(self):
        from tom_brief import LOOKS
        path = ROOT.parent / "server.py"
        with patch.object(sys, "argv", [str(path)]), patch.object(sys, "path", sys.path[:]):
            stage = runpy.run_path(str(path), run_name="test_board")
        self.assertEqual(tuple(stage["LOOKS"]), LOOKS)
        for look in LOOKS:
            self.assertIn(look, stage["PACKS"])
            self.assertIn(look, stage["LOOK_LINES"])
            for search in (True, False):
                prompt = instructions(search, look)
                self.assertIn("several hours", prompt)
                self.assertIn("Borrow freely", prompt)
                self.assertIn("who’s talking to whom", prompt)
                self.assertIn("opens in " + look, prompt)
            for name in ("ladder", "history", "laptop-code", "message-circle-question", "circle-help"):
                out, warning = stage["icon_art"](
                    dict(op="add", kind="icon", names=[name, name], anim="sway", stagger=.3), look
                )
                self.assertIsNone(warning)
                groups = [child.get("id") for child in ElementTree.fromstring(out["svg"])]
                self.assertEqual(len(set(groups)), 2)
                self.assertEqual([a["id"] for a in out["animate"]], groups)
                self.assertEqual([a["delay"] for a in out["animate"]], [0, .3])
                self.assertTrue(all(a["swing"] for a in out["animate"]))

    def test_examples_match_the_local_protocol(self):
        # Read the board's own vocabulary without starting a server or scanning a deck.
        src = (ROOT.parent / "server.py").read_text()
        fields = {
            st.targets[0].id: set(ast.literal_eval(st.value))
            for st in ast.parse(src).body
            if isinstance(st, ast.Assign)
            and isinstance(st.targets[0], ast.Name)
            and st.targets[0].id in {"KINDS", "OPS", "LOOKS"}
        }
        bridge = {"continue", "listen", "inspect", "see", "hear", "refs", "research", "search"}
        preprocessed = {"plan", "unhold", "reveal", "cue", "reply", "check"}
        names = {op["op"] for op in self.examples}
        self.assertFalse(names - fields["OPS"] - bridge - preprocessed)
        self.assertFalse(bridge - names)
        self.assertFalse(preprocessed - names)
        for op in self.examples:
            if op["op"] == "look":
                self.assertIn(op.get("name", op.get("toward")), fields["LOOKS"])
            if op["op"] == "add":
                self.assertIn(op["kind"], fields["KINDS"] | {"icon", "map", "crowd"})
                if op["kind"] == "image":
                    if str(op.get("ref")).startswith("commons-"):
                        self.assertRegex(op["ref"], r"^commons-\d+(-\d+)?$")
                    else:
                        self.assertTrue(op.get("ref") and op.get("page"))
                    self.assertNotIn("q", op)
                    self.assertNotIn("src", op)
            if "svg" in op:
                self.assertEqual(ElementTree.fromstring(op["svg"]).tag, "svg")
        for look in fields["LOOKS"]:
            self.assertRegex(self.prompt, rf"\b{look}\b")
        for forbidden in ("tools/", ".sh ", "/Users/", "WebSearch", "ToolSearch"):
            self.assertNotIn(forbidden, self.prompt)

    def test_examples_stream_including_mid_string_breaks(self):
        # Small chunks split inside JSON text, SVG attributes and nested arrays.
        for example in self.examples:
            output = []
            parser = Ops(output.append)
            message = json.dumps([example])
            for i in range(0, len(message), 3):
                parser.feed(message[i : i + 3])
            self.assertEqual(output, [example])
            self.assertFalse(parser.pending.strip())
            self.assertFalse(parser.invalid)


if __name__ == "__main__":
    unittest.main()
