"""The ready-made scenes (a real map, a crowd) become ordinary art the page can read."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import scenes  # noqa: E402


class MapTests(unittest.TestCase):
    def test_a_map_fits_what_the_page_reads(self):
        for op in (
            {"of": "world", "color": {"China": "coral", "India": "gold", "Brazil": "mint"}},
            {"of": "europe", "color": {"France": "sky", "Britain": "coral"}},
            {"of": "usa", "color": {"Texas": "coral"}},
            {"color": {"United States": "sky", "Mexico": "coral"}, "cities": ["Tijuana"]},
        ):
            art, warning = scenes.map_art({"op": "add", "kind": "map", "id": "m", **op})
            self.assertIsNone(warning)
            self.assertEqual(art["kind"], "art")
            self.assertLess(len(art["svg"]), 60000)
            self.assertLess(max(map(len, re.findall(r" d='([^']*)'", art["svg"]))), 6000)
            self.assertIn("id='land'", art["svg"])

    def test_places_and_later_layers(self):
        art, _ = scenes.map_art({"op": "add", "kind": "map", "id": "m", "of": "atlantic",
                                 "routes": [{"from": "London", "to": "Boston", "flow": True}]})
        self.assertIn("id='to-boston'", art["svg"])
        self.assertIn("name='beads'", art["svg"])
        later, warning = scenes.map_draw({"op": "draw", "id": "m", "color": {"Spain": "gold"}, "cities": ["Atlantis"]})
        self.assertIn("id='spain'", later["svg"])
        self.assertIn("Atlantis", warning)
        self.assertEqual(len(scenes.homeland("hi", "France")), 2)  # the mainland and Corsica, not Guiana


class CrowdTests(unittest.TestCase):
    def test_a_crowd_rearranges_without_losing_anyone(self):
        op = {"op": "add", "kind": "crowd", "id": "c", "arrange": "bell",
              "groups": [{"n": 50, "label": "a", "center": 0.4, "spread": 0.1}, {"n": 30, "label": "b"}]}
        art, _ = scenes.crowd_art(op)
        self.assertEqual(len(re.findall(r"<g id='m\d+'>", art["svg"])), 80)
        for how in ("split", "bars", "grid", "line", "ring", "pile", "scatter", "bell"):
            ops, _ = scenes.crowd_draw({"op": "draw", "id": "c", "arrange": how})
            moved = [p for o in ops if o["op"] == "move" for p in o["parts"]]
            self.assertLessEqual(len(moved), 80)
            self.assertTrue(all(len(o["parts"]) <= 30 for o in ops if o["op"] == "move"))
            self.assertEqual(len(scenes.CROWDS["c"]["pos"]), 80)
        ops, _ = scenes.crowd_draw({"op": "draw", "id": "c", "tint": {"n": 5, "where": "right", "color": "gold"}})
        self.assertIn("<paint on='", ops[0]["svg"])

    def test_a_large_crowd_is_scaled_down(self):
        art, _ = scenes.crowd_art({"op": "add", "kind": "crowd", "id": "big", "n": 5000})
        self.assertLessEqual(len(re.findall(r"<g id='m\d+'>", art["svg"])), 240)


class LaterTests(unittest.TestCase):
    def test_ops_with_after_are_kept_back_in_order(self):
        from unittest.mock import patch
        with patch.object(sys, "argv", ["server.py"]):
            import server as stage
        stage.fresh()
        body = {"name": "K", "role": "author", "ops": [
            {"op": "title", "text": "now"},
            {"op": "add", "kind": "text", "id": "a", "text": "later", "after": 170},
            {"op": "mark", "on": "a", "after": 170},
            {"op": "add", "kind": "text", "id": "b", "text": "not a time", "after": True},
        ]}
        stage.later_ops(body)
        self.assertEqual([o.get("id", o.get("text")) for o in body["ops"]], ["now", "b"])


if __name__ == "__main__":
    unittest.main()
