"""What was armed for one board stays with that board."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
with patch.object(sys, "argv", ["server.py"]):
    import server


class ItsOwnBoard(unittest.TestCase):
    def setUp(self):
        for p in (patch.object(server, "log", lambda *a, **k: None), patch.object(server, "soon", lambda ops, by: self.went.append(ops[0]))):
            p.start(); self.addCleanup(p.stop)
        self.went = []
        server.fresh()

    def send(self, *ops):
        server.turn({"name": "K", "role": "author", "ops": list(ops), "post_only": True})

    def say(self, text):
        with server.lock:
            server.cue_check(text, True)

    def test_a_cue_waits_for_its_board_to_come_back(self):
        self.send({"op": "add", "kind": "text", "id": "pay", "text": "$101"},
                  {"op": "cue", "when": ["inflation"], "do": [{"op": "add", "kind": "text", "id": "less", "text": "one per cent less", "at": [90, 40]}]})
        self.send({"op": "slide", "title": "Twenty years"})
        self.say("so with inflation at two per cent")
        self.assertEqual(self.went, [])
        self.send({"op": "show", "slide": 1})
        self.say("and inflation again")
        self.assertEqual([o["id"] for o in self.went], ["less"])

    def test_one_that_brings_a_board_or_is_about_something_here_goes_up(self):
        self.send({"op": "cue", "when": ["housing"], "do": [{"op": "slide", "title": "Housing"}]},
                  {"op": "cue", "when": ["the loop"], "do": [{"op": "draw", "id": "loop.house", "motion": "hop"}]})
        self.send({"op": "slide", "title": "Now"}, {"op": "add", "kind": "text", "id": "loop", "text": "round and round"})
        self.say("housing, and then the loop")
        self.assertEqual({o["op"] for o in self.went}, {"slide", "draw"})

    def test_a_reveal_waits_for_what_is_still_being_drawn(self):
        self.send({"op": "cue", "when": ["second experiment"], "reveal": "exp"})
        self.say("now the second experiment")
        self.assertEqual(self.went, [])
        self.send({"op": "add", "kind": "text", "id": "t", "text": "two", "hold": "exp2"})
        self.say("the second experiment was larger")
        self.assertEqual([o["id"] for o in self.went], ["exp"])

    def test_what_was_composed_for_a_board_since_left_is_kept_off_the_new_one(self):
        def add(i, **k): return {"op": "add", "kind": "text", "id": i, "text": i, **k}
        def stream(*ops): return server.turn({"name": "K", "role": "author", "bridge": True, "post_only": True, "ops": list(ops)})
        def on(): return set(server.S["slides"][server.S["cur"]]["things"])
        def look(): server.turn({"name": "K", "role": "author", "bridge": True, "immediate": True})
        look()
        stream(add("old"))
        server.turn({"name": "page", "ops": [{"op": "slide"}, add("chart")], "post_only": True})     # as a cue does
        told = stream(add("fan"))
        stream(add("note", at="right of chart"))
        self.assertEqual((on(), "fan" in told["warnings"][0]), ({"chart", "note"}, True))
        look()
        stream(add("here"), {"op": "reveal", "id": "late"})
        self.assertEqual(on(), {"chart", "note", "here", "fan"})
        stream({"op": "slide"})
        stream(add("next"))
        self.assertEqual(on(), {"next"})

    def test_a_call_that_settles_as_two_voices_is_one_call(self):
        said = lambda text, final, who="": server.said(text, final, typed=True, speaker=who)
        said("Yeah, exactly right. Tom, draw us a cell", False)
        first = server.S["addr"]["n"]
        said("Yeah, exactly right.", True, "s:1")
        said("Tom, draw us a cell", True, "s:2")
        self.assertEqual((server.S["addr"]["n"], server.S["addr"]["final"]), (first, True))
        said("Tom, draw us a cell", True, "s:2")
        self.assertEqual(server.S["addr"]["n"], first + 1)

    def test_nothing_goes_up_for_an_author_who_has_left(self):
        self.send()
        server.turn({"name": "K", "bye": True})
        server.put_up({"name": "K", "role": "author", "post_only": True, "expected_talk": server.S["sid"], "ops": [{"op": "slide"}]})
        self.assertEqual((server.S["agents"], len(server.S["slides"])), ({}, 1))

    def test_what_goes_up_by_itself_is_taken_as_a_turn_is(self):
        self.send()
        server.put_up({"name": "K", "role": "author", "post_only": True, "expected_talk": server.S["sid"], "ops": [
            {"op": "add", "kind": "icon", "id": "r", "name": "rocket"}, {"op": "add", "kind": "text", "id": "t1", "text": "now"},
            {"op": "add", "kind": "text", "id": "t2", "text": "later", "after": 60}]})
        things = server.S["slides"][server.S["cur"]]["things"]
        self.assertEqual((things["r"]["kind"], "t1" in things, "t2" in things), ("art", True, False))

    def test_waiting_cues_can_be_dropped(self):
        self.send({"op": "cue", "when": ["a horse"], "do": [{"op": "slide", "title": "A horse"}]},
                  {"op": "cue", "when": ["a cart"], "do": [{"op": "slide", "title": "A cart"}]})
        self.send({"op": "uncue", "when": "a horse"})
        self.say("a horse and a cart")
        self.assertEqual([o["title"] for o in self.went], ["A cart"])


if __name__ == "__main__":
    unittest.main()
