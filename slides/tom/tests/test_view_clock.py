"""Exercise the timing signals without a browser, sockets or a running author."""

import io
import json
import random
import sys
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


class ViewClock(unittest.TestCase):
    def setUp(self):
        self.clock = Mock(wraps=time)
        self.clock.time.return_value = 1000
        self.enterContext(
            patch.multiple(
                stage,
                time=self.clock,
                log=Mock(),
                look_seed=lambda: "whiteboard",
                random=random.Random(1),
                S={},
                TOUCH={},
                PAGES={},
                EAR=dict(pid="", at=0, said=0, how=""),
                EYE=dict(pid="", at=0),
                NOTE=dict(text=""),
                AUTHOR_PULL=True,
                AUTHOR_NUDGES=False,
            )
        )
        stage.fresh()
        self.post()

    def post(self, *ops):
        return stage.turn(dict(tom.AUTHOR, ops=list(ops), post_only=True))

    def pull(self):
        return stage.turn(dict(tom.AUTHOR, ops=[], immediate=True))

    def report(self, path, **body):
        raw = json.dumps(body).encode()
        req = Mock(
            path=path, headers={"Content-Length": str(len(raw))}, rfile=io.BytesIO(raw)
        )
        req.trusted.return_value = True
        stage.H.do_POST(req)
        self.assertEqual(req.send.call_args.args[0], 200)

    def test_first_ink_and_last_writing_age_independently(self):
        self.assertNotIn("first_ink_ago_s", self.pull()["this_board"])
        self.clock.time.return_value = 1004
        self.post({"op": "add", "kind": "text", "id": "x", "text": "One"})
        self.clock.time.return_value = 1006
        self.post({"op": "edit", "id": "x", "text": "Two"})
        self.clock.time.return_value = 1007.5
        self.post({"op": "mark", "on": "x", "how": "spotlight"})
        age = self.pull()["this_board"]
        self.assertEqual(age["up_s"], 7)
        self.assertEqual(age["first_ink_ago_s"], 3.5)
        self.assertEqual(age["writing_ago_s"], 1.5)

    def test_new_view_drops_old_clock_and_stale_screenshot(self):
        self.post({"op": "title", "text": "First"})
        self.post({"op": "slide", "title": "Second"})
        self.assertEqual(self.pull()["this_board"]["writing_ago_s"], 0)
        self.clock.time.return_value = 1006
        self.post({"op": "wipe"})
        self.assertNotIn("first_ink_ago_s", self.pull()["this_board"])
        self.clock.time.return_value = 1007
        self.post({"op": "show", "slide": 1})
        stage.S["shot"] = dict(path="board.jpg", sid=stage.S["sid"], t=1005)
        first = self.pull()
        self.assertNotIn("a_picture_of_the_board", first)
        self.assertEqual(first["this_board"]["first_ink_ago_s"], 0)
        self.assertNotIn("writing_ago_s", first["this_board"])
        self.clock.time.return_value = 1008
        stage.S["shot"]["t"] = 1008
        self.assertIn("a_picture_of_the_board", self.pull())

    def test_pen_estimate_belongs_to_one_talk_and_feed_position(self):
        self.post({"op": "title", "text": "First"})
        seq, sid = stage.S["seq"], stage.S["sid"]
        self.report("/page", talk="past", seq=seq, pen_ms=1000)
        self.report("/page", talk=sid, seq=seq - 1, pen_ms=1000)
        self.assertNotIn("pen_done_ago_s", self.pull()["this_board"])
        self.report("/page", talk=sid, seq=seq, pen_ms=1500)
        self.assertEqual(self.pull()["this_board"]["pen_done_ago_s"], -1.5)
        self.clock.time.return_value = 1004
        self.report("/page", talk=sid, seq=seq, pen_ms=0)
        self.assertEqual(self.pull()["this_board"]["pen_done_ago_s"], 2.5)
        self.post({"op": "title", "text": "Second"})
        self.assertNotIn("pen_done_ago_s", self.pull()["this_board"])

    def test_only_live_finals_contribute_to_transcription_delay(self):
        self.report("/say", text="Partial", final=False, final_ms=9000)
        self.report("/say", text="Typed", final=True, typed=True, final_ms=8000)
        self.assertNotIn("timing", self.pull())
        for delay in (410, 1200, 250):
            self.report("/say", text="Spoken", final=True, final_ms=delay)
        self.assertEqual(self.pull()["timing"]["commit_to_final_s"], 0.41)

    def test_next_turn_gets_one_sample_per_published_turn(self):
        app = tom.Tom()
        app.sid = stage.S["sid"]
        app.issues = []
        app.request = lambda path, body, **kw: stage.turn(body)
        self.enterContext(patch.object(tom, "time", self.clock))
        self.clock.monotonic.return_value = 0

        def generate(room, system, data, *, on_delta, **kw):
            self.clock.monotonic.return_value += 0.5
            draft = '[{"op":"add","kind":"text","id":"x","text":"Later","hold":"draft"}'
            on_delta(draft)
            self.clock.monotonic.return_value += 1
            first = ',{"op":"title","text":"Now"}'
            on_delta(first)
            self.clock.monotonic.return_value += 2
            last = ',{"op":"add","kind":"text","id":"y","text":"Second"}]'
            on_delta(last)
            return draft + first + last

        with patch.object(tom.fast_agent, "generate", generate):
            app._turn(self.pull())
        self.assertEqual(app.first_ink, [1.5])
        app.first_ink = [8.0, 2.3, *app.first_ink]
        self.report("/say", text="Next", final=True, final_ms=240)
        with patch.object(tom.fast_agent, "generate", return_value="[]") as listen:
            app._turn(self.pull())
        self.assertEqual(
            listen.call_args.args[2]["timing"],
            {"commit_to_final_s": 0.24, "turn_to_first_op_s": 2.3},
        )
        self.assertEqual(app.first_ink, [8.0, 2.3, 1.5])
