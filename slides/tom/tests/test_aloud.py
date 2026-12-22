"""The board's own voice: it waits for a gap, gives way to people, and is never taken for the room."""

import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
with patch.object(sys, "argv", ["server.py"]):
    import aloud
    import server

LINE = "The washing machine gave back about a day a week to every household that had one"


def until(what, secs=3):
    end = time.monotonic() + secs
    while time.monotonic() < end:
        with server.lock:
            got = what()
        if got:
            return got
        time.sleep(.01)
    return None


class OwnWords(unittest.TestCase):
    def test_its_own_line_heard_back_is_not_the_room(self):
        self.assertEqual(aloud.without("the washing machine gave back about a day", LINE), "")
        self.assertEqual(aloud.without("The washing machine gave black about a day a week", LINE), "")
        self.assertEqual(aloud.without("the washing", LINE), "")
        self.assertEqual(aloud.without("Worcester. Two um", "Worcester. Two syllables, Worcester."), "")

    def test_a_person_talking_over_it_is_kept(self):
        self.assertEqual(aloud.without("the washing machine gave back hang on what about the fridge", LINE), "hang on what about the fridge")
        self.assertEqual(aloud.without("excuse wait wait hold on let me stop you there", "[cheerful] Excuse me, sir, is this the road?"), "wait wait hold on let me stop you there")
        self.assertEqual(aloud.without("what about the fridge then", LINE), "what about the fridge then")
        self.assertEqual(aloud.without("no I disagree with that", LINE), "no I disagree with that")
        heat = "A quarter of the heat goes out of the window in the winter."
        for over in (False, True):
            for answer in ("most of the loss is in the roof", "I think it goes out of my wallet in the winter"):
                self.assertEqual(aloud.without(answer, heat, over), answer)
            self.assertEqual(aloud.without("a quarter of the heat goes out of the window", heat, over), "")


class Speaking(unittest.TestCase):
    def setUp(self):
        for p in (patch.object(server, "voice_key", lambda: "k"), patch.object(server.VOICE, "key", lambda: "k"),
                  patch.object(server.VOICE, "_make", lambda line: b"x" * 900), patch.object(server, "log", lambda *a, **k: None)):
            p.start()
            self.addCleanup(p.stop)
        server.fresh()
        self.addCleanup(server.fresh)
        server.S["agents"]["Tom"] = dict(role="author", seen=0, seen_ops=0, given="", turns=1, first=False, born=time.time(), last=time.time())
        with server.lock:
            server.seen_page("ear")
            server.EAR.update(pid="ear", at=time.time(), said=0)

    def turn(self, *ops):
        return server.turn({"name": "Tom", "role": "author", "ops": list(ops), "post_only": True})

    def lines(self):
        return [f["op"] for f in server.S["feed"] if f["op"]["op"] == "say"]

    def play(self, n, state):
        with server.lock:
            return server.VOICE.spoke(self.lines()[n]["id"], state)

    def test_an_exchange_plays_line_by_line_and_draws_as_each_begins(self):
        self.turn({"op": "say", "lines": [{"voice": "alice", "text": "You sold my cow?"},
                                          {"voice": "don", "text": "For beans.", "do": [{"op": "title", "text": "Beans"}]}]})
        first = until(self.lines)
        self.assertEqual(first[0]["page"], "ear")
        self.assertEqual(len(first), 1)
        self.play(0, "began")
        self.play(0, "ended")
        self.assertTrue(until(lambda: len(self.lines()) == 2))
        self.assertEqual(server.S["slides"][0]["title"], "")
        self.play(1, "began")
        self.assertTrue(until(lambda: server.S["slides"][0]["title"] == "Beans"))
        with server.lock:
            self.assertEqual([x.get("as") for x in server.VOICE.told()], ["alice", "don"])

    def test_it_waits_for_a_gap(self):
        server.EAR["said"] = time.time() + 3600
        with patch.object(aloud, "PATIENCE", .2):
            self.turn({"op": "say", "text": "Hello there."})
            self.assertTrue(until(lambda: server.VOICE.news))
        self.assertEqual(self.lines(), [])
        self.assertIn("no gap", server.VOICE.news[0]["why"])

    def test_it_stops_for_a_person_and_their_words_are_heard(self):
        self.turn({"op": "say", "text": LINE})
        until(self.lines)
        self.play(0, "began")
        server.said("the washing machine gave back about", False, "ear")
        self.assertEqual(server.S["interim"], "")
        server.said("the washing machine gave back wait what about the fridge", False, "ear")
        self.assertEqual(server.S["interim"], "wait what about the fridge")
        self.assertEqual(server.S["feed"][-1]["op"], {"op": "hush"})

    def test_without_a_key_it_says_so_and_offers_ink(self):
        with patch.object(server.VOICE, "key", lambda: ""):
            self.assertIn("in ink", self.turn({"op": "say", "text": "Hello."})["warnings"][0])
            self.assertEqual(server.VOICE.voices(), {})


if __name__ == "__main__":
    unittest.main()
