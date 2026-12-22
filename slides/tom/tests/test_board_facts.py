"""The facts an author judges its own pace by: page turns, how long boards stood, what a board holds."""

import json
import os
import random
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

with (
    patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]), *sys.path]),
    patch.object(sys, "argv", ["server.py"]),
):
    import tom
    import server as stage


class BoardFacts(unittest.TestCase):
    def setUp(self):
        self.clock = Mock(wraps=time)
        self.clock.time.return_value = 1000
        self.enterContext(
            patch.multiple(
                stage,
                time=self.clock,
                log=Mock(),
                random=random.Random(1),
                recent_openings=[],
                S={},
                TOUCH={},
                PAGES={},
                EAR=dict(pid="", at=0, said=0, how=""),
                EYE=dict(pid="", at=0),
                NOTE=dict(text=""),
            )
        )
        stage.fresh()
        self.post()

    def post(self, *ops, **more):
        return stage.turn(dict(tom.AUTHOR, ops=list(ops), post_only=True, **more))

    @patch.dict("os.environ", SLIDES_OPENING_LOOK="")
    def test_opening_varies_between_talks_and_respects_a_chosen_look(self):
        for _ in range(10):
            previous = stage.recent_openings[:]
            self.clock.time.return_value += 10
            stage.fresh(keep_agents=True)
            op = stage.S["feed"][-1]["op"]
            self.assertIn(op["opening"], stage.OPENINGS)
            self.assertNotIn(op["opening"], previous)
            self.assertIsNone(stage.S["look_open"])
            stage.opening_look()
            self.assertEqual(stage.S["feed"][-1]["op"], op)
        stage.NOTE["look"] = "paper"
        stage.fresh(keep_agents=True)
        self.assertEqual(stage.S["look_open"], "paper")
        self.assertNotIn("opening", stage.S["feed"][-1]["op"])

    def test_a_page_turn_works_and_records_how_long_the_board_stood(self):
        self.post({"op": "add", "kind": "text", "id": "a", "text": "one"})
        self.clock.time.return_value = 1030
        self.post({"op": "slide", "title": "Second"}, {"op": "add", "kind": "text", "id": "b", "text": "two"})
        self.assertEqual(len(stage.S["slides"]), 2)
        self.clock.time.return_value = 1042
        self.post({"op": "show", "slide": 1})
        earlier = stage.listing()["earlier_slides"]
        self.assertEqual([(s["title"], s.get("stood_s")) for s in earlier], [("Second", 12)])
        self.clock.time.return_value = 1050
        self.post({"op": "show", "slide": 2})
        earlier = stage.listing()["earlier_slides"]
        self.assertEqual(earlier[0].get("stood_s"), 38)   # 30 s before the turn, 8 on the return

    def test_an_earlier_board_says_what_it_holds(self):
        self.post({"op": "slide", "title": "The bank"})
        self.post({"op": "add", "kind": "art", "id": "vault", "svg": "<svg viewBox='0 0 9 9'><path d='M0 0L5 5'/></svg>"})
        self.post({"op": "add", "kind": "text", "id": "t", "text": "Fewer loans"})
        self.post({"op": "slide", "title": "The shop"})
        earlier = stage.listing()["earlier_slides"]
        self.assertEqual(earlier[-1]["has"], ["vault", "Fewer loans"])

    def test_the_look_is_reported_as_unchosen_until_the_author_chooses(self):
        self.assertIn("none chosen", stage.listing()["look"])
        self.post({"op": "look", "name": "chalk"})
        self.assertEqual(stage.listing()["look"], "chalk")

    def test_a_new_talk_is_told_what_the_last_ones_wore(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(stage, "SESS", folder):
            for i, (name, by) in enumerate((("press", "Tom"), ("reef", "Tom"), ("whiteboard", "server"))):
                log = Path(folder) / f"{i}.jsonl"
                log.write_text(json.dumps({"t": 1, "k": "op", "by": by, "op": {"op": "look", "name": name}}) + "\n")
                os.utime(log, (i, i))
            stage.S.pop("worn_sid", None)
            self.assertTrue(stage.listing()["look"].endswith("wore: press, reef"))

    def test_several_overlaps_with_one_thing_become_one_note_with_the_ways_out(self):
        notes = stage.no_room([
            "q and east overlap: move, shrink or tuck one of them",
            "uk and east overlap: move, shrink or tuck one of them",
            "colonies and east overlap: move, shrink or tuck one of them",
            "sub was lying across treaty and has been moved clear",
        ])
        self.assertEqual(len(notes), 2)
        self.assertTrue(notes[0].startswith("east has no clear room"))
        self.assertIn('"op":"slide"', notes[0])
        one = ["a and b overlap: move, shrink or tuck one of them"]
        self.assertEqual(stage.no_room(one), one)


    def test_a_map_takes_a_place_and_a_drawing_in_one_go(self):
        self.post({"op": "add", "kind": "map", "id": "m", "of": "usa"})
        self.post({"op": "draw", "id": "m", "cities": ["New Orleans, Louisiana"],
                   "svg": "<svg viewBox='0 0 400 232'><g id='river'><path d='M1 1 L9 9'/></g></svg>"})
        parts = stage.S["slides"][0]["things"]["m"]["shapes"]
        self.assertEqual((parts.count("river"), sum("orleans" in p for p in parts)), (1, 1))


if __name__ == "__main__":
    unittest.main()
