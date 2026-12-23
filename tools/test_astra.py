"""Local AR queue and watcher protocol. No network service, camera or login needed."""
from concurrent.futures import Future, ThreadPoolExecutor
from http.client import IncompleteRead
import json
from pathlib import Path
import queue
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import threading
import unittest
from unittest.mock import Mock, patch
import wave
from urllib.error import HTTPError
from urllib.request import urlopen

import astra
import moment

from astra import ROOT, Watcher, brief, codex, images, Mind
from lines import Lines, piece


class WatcherTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.w = Watcher(0, "Astra", self.root)

    def server(self):
        shutil.copy(ROOT / "server.py", self.root)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.port = port
        proc = subprocess.Popen([sys.executable, "-B", "server.py", str(port)], cwd=self.root)
        self.addCleanup(proc.wait, 5)
        self.addCleanup(proc.terminate)
        req = Watcher(port, "Astra", self.root).request
        for _ in range(100):
            try:
                req("state")
                break
            except OSError:
                time.sleep(0.05)
        return req

    def test_report_distinguishes_intermediate_audio_from_unanswered_questions(self):
        crumbs, events = self.root / 'crumbs.log', self.root / 'events.log'
        now = time.time()
        stamp = time.strftime('%H:%M:%S', time.localtime(now))
        crumbs.write_text(stamp + ' {"step":"hands-free: between lines","gap_s":0.24}\n')
        looks = [dict(kind='look', why='heard', look=str(i), t=now,
                      continues='0' if i in (1, 2) else None, so_far=i < 2)
                 for i in range(4)]
        looks.append(dict(t=now, kind='draw', look='2', say='Yes'))
        events.write_text(''.join(json.dumps(x) + '\n' for x in looks))
        report = subprocess.check_output([sys.executable, str(ROOT / 'tools' / 'after.py'),
                                          str(crumbs), str(events)], text=True)
        self.assertEqual(report.count('continued in a later update'), 2)
        self.assertEqual(report.count('NO ANSWER'), 1)
        self.assertIn('longest 0.24 s', report)

    def test_missing_scene_can_be_replaced_and_modes_can_switch(self):
        req = self.server()
        self.w.request = req
        for live in (False, True):
            req("look", dict(why="ask", test=True, live=live, voice=False,
                             jpeg="/9j/2Q==", size=[1000,563]))
            q = req("next", who="Astra", wait=1, listen=1, stream=1, native=1)
            self.assertEqual(bool(q.get("classic")), not live)
            self.w.accept(q)
            Lines(self.w.write, self.w.not_drawn).feed('{"scene":"missing"}\n')
            self.assertFalse(self.w.finished)
            seq = req("state")["seq"]
            Lines(self.w.write, self.w.not_drawn).feed('{"type":"circle","at":[0.5,0.3]}\n')
            self.assertEqual(req("feed", since=seq)["cmds"][-1]["items"][0]["type"], "circle")
            self.w.close()
            self.assertTrue(self.w.finished)

    def test_scene_is_a_normal_drawing_with_the_watchers_own_words(self):
        shutil.copytree(ROOT / "tools/examples", self.root / "tools/examples")
        req = self.server()
        for name in ("conduct", "meadow", "orbit", "violin", "violin-play", "butterfly", "football"):
            seq = req("state")["seq"]
            self.assertTrue(req("draw", {"scene":name, "voice":False, "hold":80})["ok"])
            cmd = req("feed", since=seq)["cmds"][-1]
            self.assertFalse(cmd.get("say"))
            self.assertEqual(cmd["hold"], 80)
            self.assertTrue(cmd.get("items") or cmd.get("act"))
            self.assertNotIn("scene",cmd)
        with self.assertRaises(OSError):
            req("draw", {"scene":"../other"})

    def test_launch_and_landing_use_the_picture_but_motion_stays_in_metres(self):
        req = self.server()
        look = req("look", dict(test=True, voice=False, jpeg="/9j/2Q==", size=[1000,563]))["look"]
        move = {"name": "liner", "to": [.1, .2, .3], "centre": [.2, .3, .4]}
        item = {"type": "model", "name": "liner", "spring": [.63, .22], "at": "near"}
        req("draw", {"items": [item], "act": move, "steps": [
            {"act": [{"name": "liner", "into": [.39, .42]}, move]},
            {"act": {"name": "liner", "into": True}}]}, look=look)
        cmd = req("feed", since=0)["cmds"][0]
        self.assertEqual(cmd["items"][0]["spring"], [.63, .3908])
        self.assertEqual(cmd["act"], move)
        self.assertEqual(cmd["steps"][0]["act"][0]["into"], [.39, .746])
        self.assertEqual(cmd["steps"][0]["act"][1], move)
        self.assertIs(cmd["steps"][1]["act"]["into"], True)

    def test_the_brief_names_what_can_be_learned_nowhere_else(self):
        manual = brief()
        for name in ("style_wish", "pointing_at", '"wait":"company"', "wield"):
            self.assertIn(name, manual)
        self.assertNotIn("## The loop", manual)

    def test_ask_without_a_gesture_and_reject_a_stale_completion(self):
        req = self.server()
        view = dict(why="hearing", utter="one", live=True, test=True, voice=False,
                    jpeg="/9j/2Q==", size=[800, 400], gaze=[.5, .5],
                    pointing_at=[.7, .4], style_wish="field")
        look = req("look", view)["look"]
        self.assertFalse(req("state")["queued"])
        self.assertEqual(req("state")["looks"], 0)
        self.assertTrue(req("draw", {"say": "early"}, look=look)["superseded"])
        self.assertEqual(req("state")["seq"], 0)
        self.assertTrue(req("look/said", dict(look=look, utter="other", said="hello"))["ignored"])
        phrase = dict(look=look, utter="one", said="Again")
        self.assertEqual(req("look/said", phrase)["look"], look)
        self.assertEqual(req("look/said", phrase)["look"], look)        # sent again, since the reply was lost on the way
        self.assertEqual((req("state")["looks"], req("state")["queued"]), (1, [look]))
        ask = req("next", who="Claude", wait=0)
        self.assertEqual((ask["why"], ask["said"], ask["style_wish"]), ("heard", "Again", "field"))
        self.assertEqual((ask["pointing_at"], ask["gaze"]), ([.7, .2], [.5, .25]))
        self.assertTrue(req("draw", {"wait": "company", "guest": "butterfly"}, look=look)["ok"])
        wait, = req("feed", since=0)["cmds"]
        self.assertTrue(wait["more"])
        self.assertEqual((wait["wait"], wait["guest"], wait["wait_only"]), ("company", "butterfly", True))
        req("look", dict(view, why="heard", said="The other thing"))
        self.assertTrue(req("draw", {"say":"too late"}, look=look)["superseded"])
        self.assertEqual(req("state")["seq"], 1)

    def test_false_start_cancel_and_stop_never_queue(self):
        req = self.server()
        for action in ("drop", "cancel", "stop"):
            i = req("look", dict(why="hearing", utter=action, test=True, jpeg="/9j/2Q=="))["look"]
            if action == "cancel":
                req("cancel", {}, look=i)
            if action == "stop":
                req("stop")
            d = req("look/said", dict(look=i, utter=action, drop=action=="drop", said="Hello"))
            self.assertTrue(d["ignored"])
            self.assertFalse((self.root / "looks" / (i + ".jpg")).exists())
        self.assertEqual(req("state")["queued"], [])

    def words(self, req, text, n, root=None, final=False, **facts):
        view = dict(why="hearing", utter=str(n), live=True, test=True, voice=False,
                    jpeg="/9j/2Q==", size=[800, 400])
        look = req("look", view)["look"]
        return req("look/said", dict(look=look, utter=str(n), stream=True,
                   stream_seq=n, said=text, continues=root, so_far=not final, final=final, **facts))

    def test_phrase_receipt_distinguishes_sent_lines_from_unsent_intent(self):
        req = self.server()
        poll = dict(who="Astra", stream=1, wait=0)
        root = self.words(req, "if I put water", 1)["look"]
        req("next", **poll)
        req("draw", dict(items=[dict(type="circle", at=[.5,.2])], more=True), look=root)
        mid = self.words(req, "if I put water in it", 2, root)["look"]
        self.assertEqual(req("next", **poll)["sent_so_far"], dict(lines=[], drew=True))
        # A line about the beginning of the sentence may still be on its way.
        self.assertTrue(req("draw", {"say":"Now listen.", "now":True, "more":True}, look=root)["ok"])
        req("draw", dict(say="Higher.", more=True), look=mid)
        self.words(req, "if I put water in it, does the note go higher", 3, root, True)
        self.assertEqual(req("next", **poll)["sent_so_far"], dict(lines=["Now listen.", "Higher."], drew=True))
        self.words(req, "now the other one", 1)
        self.assertNotIn("sent_so_far", req("next", **poll))

    def test_preparing_and_withdrawing_an_opening_does_not_claim_it_played(self):
        req = self.server()
        poll = dict(who="Astra", stream=1, wait=0)
        root = self.words(req, "point to that", 1)["look"]
        req("next", **poll)
        req("draw", dict(at_pause=True, say="On the left.", more=True), look=root)
        self.assertTrue(req("feed", since=0)["cmds"][0]["at_pause"])
        mid = self.words(req, "point to that, sorry", 2, root)["look"]
        update = req("next", **poll)
        self.assertEqual(update["sent_so_far"], dict(lines=[], drew=False, at_pause="On the left."))
        self.assertNotIn("opening_started", update)
        req("draw", dict(at_pause=False, more=True), look=mid)
        self.assertFalse(req("feed", since=0)["cmds"][-1]["at_pause"])
        self.words(req, "the other one, silently", 3, root, True)
        self.assertEqual(req("next", **poll)["sent_so_far"], dict(lines=[], drew=False))

    def test_opening_and_followup_crossing_the_pause_are_both_in_the_receipt(self):
        req = self.server()
        poll = dict(who="Astra", stream=1, wait=0)
        for late in (True, False):
            with self.subTest(late=late):
                root = self.words(req, "how far", 1)["look"]
                req("next", **poll)
                if late:
                    self.words(req, "how far is the moon", 2, root, final=True)
                req("draw", dict(at_pause=True, say="239,000 miles.", more=True), look=root)
                if not late:
                    self.words(req, "how far is the moon", 2, root, final=True)
                req("draw", dict(say="About thirty Earths.", more=True), look=root)
                req("draw", dict(at_pause=True, say="Light takes a second."), look=root)
                update = req("next", **poll)
                self.assertEqual(update["sent_so_far"],
                                 dict(lines=["239,000 miles.", "About thirty Earths.", "Light takes a second."], drew=False))
                self.assertNotIn("opening_started", update)
                req("draw", dict(skip=True), look=update["look"])

    def test_only_the_last_opening_before_the_pause_survives(self):
        req = self.server()
        poll = dict(who="Astra", stream=1, wait=0)
        for immediate in (False, True):
            with self.subTest(immediate=immediate):
                root = self.words(req, "the big one", 1)["look"]
                req("next", **poll)
                req("draw", dict(at_pause=True, say="The big one.", more=True), look=root)
                req("draw", dict(at_pause=True, say="It hums.", more=True), look=root)
                mid = self.words(req, "the big one, sorry", 2, root)["look"]
                self.assertEqual(req("next", **poll)["sent_so_far"]["at_pause"], "The big one. It hums.")
                self.assertEqual({c["answers"] for c in req("feed", since=0)["cmds"][-2:]}, {root})
                req("draw", dict(at_pause=not immediate, say="The small one.", more=True), look=mid)
                self.words(req, "the big one, sorry the small one", 3, root, final=True)
                final = req("next", **poll)
                self.assertEqual(final["sent_so_far"], dict(lines=["The small one."], drew=False))
                req("draw", dict(skip=True), look=final["look"])

    def test_classic_voice_and_follow_up_use_direct_ears_without_requiring_extra_frames(self):
        req = self.server()
        clip = dict(data="data:audio/webm;base64,QQ==", t0=-1, t1=0)
        poll = dict(who="Astra", stream=1, listen=1, wait=0)
        req("next", **poll)
        for why in ("ask", "heard"):
            answer = req("look", dict(why=why, held_s=1, test=True, voice=False,
                                      jpeg="/9j/2Q==", audio=[clip]))
            self.assertEqual(answer["stt"], "native")
            got = req("next", **poll)
            self.assertTrue(got["classic"])
            self.assertEqual(got["media"], dict(direct=True, audio=[clip], frames=[]))
            self.assertNotIn("live", got)
            req("draw", {"skip":True}, look=got["look"])

    def test_classic_without_a_dedicated_listener_keeps_transcription(self):
        req = self.server()
        clip = dict(data="data:audio/webm;base64,QQ==", t0=-1, t1=0)
        pinch = dict(test=True, voice=False, jpeg="/9j/2Q==", audio=[clip])
        for watchers in [("Claude",), ("Astra", "Claude")]:
            with ThreadPoolExecutor(len(watchers)) as pool:
                pending = [pool.submit(req, "next", who=w, listen=int(w == "Astra"), wait=4)
                           for w in watchers]
                for _ in range(100):
                    if req("state")["watcher_waiting"] == len(watchers):
                        break
                    time.sleep(.02)
                self.assertEqual(req("look", pinch)["stt"], "ok")
                for _ in range(100):
                    if any(w.done() for w in pending):
                        break
                    time.sleep(.02)
                req("stop")
                got, = [w.result() for w in pending if "look" in w.result()]
                self.assertNotIn("media", got)

    def test_follow_gets_latest_words_and_view_without_interrupting_a_drawing(self):
        req = self.server()
        root = self.words(req, "draw a", 1)["look"]
        first = req("next", who="Astra", wait=0)
        self.assertTrue(first["so_far"])
        self.words(req, "draw a bus", 2, root)
        changed = self.words(req, "draw a bow", 3, root)["look"]
        self.assertTrue(self.words(req, "draw a bus", 2, root)["ignored"])
        self.assertTrue(req("next", who="Astra", wait=0, during=root)["none"])
        self.assertTrue(req("draw", {"say":"Here", "more":True}, look=root)["ok"])
        self.w.request, self.w.options = req, {"who":"Astra"}
        self.w.accept(first)
        second = self.w.handle("follow", {})
        self.assertEqual((second["look"], second["said"], second["continues"]), (changed, "draw a bow", root))
        self.assertIn("an_idea", first)
        self.assertNotIn("an_idea", second)
        self.assertTrue(req("draw", {"say":"A bow", "more":True}, look=changed)["ok"])
        both = req("feed", since=0)["cmds"]
        self.assertEqual([(x["phrase"], x["look"]) for x in both], [(root, root), (root, changed)])
        self.assertEqual(self.w.count, 0)
        self.words(req, "draw a bow", 4, root, final=True, opening_started="Here")
        pause = self.w.handle("follow", {})
        self.assertTrue(pause["final"])
        self.assertEqual(pause["opening_started"], "Here")
        self.assertEqual(self.w.count, 1)
        self.assertTrue(self.words(req, "late", 5, root)["ignored"])
        self.assertFalse(req("state")["queued"])

    def test_interrupting_an_answer_preserves_the_rest_of_the_correction(self):
        req = self.server()
        root = self.words(req, "no no sorry", 1)["look"]
        req("next", who="Astra", stream=1, wait=0)
        partial = self.words(req, "no no sorry I meant", 2, root)["look"]
        req("next", who="Astra", stream=1, wait=0, follow=root)
        self.words(req, "no no sorry I meant the right one", 3, root, final=True)
        req("draw", {"now": True, "more": True}, look=partial)
        final = req("next", who="Astra", stream=1, wait=0, follow=root)
        self.assertEqual(final["said"], "no no sorry I meant the right one")
        self.assertTrue(final["final"])

    def test_stream_is_negotiated_independently_of_native_audio(self):
        req = self.server()
        self.assertFalse(req("hello")["live_words"])
        req("next", who="Astra", wait=0, stream=1, listen=0)
        self.assertTrue(req("hello")["live_words"])
        self.assertFalse(req("hello")["direct"])
        req("next", who="shell", wait=0)
        self.assertFalse(req("hello")["live_words"])

    def test_follow_after_a_complete_question_does_not_need_browser_recognition(self):
        req = self.server()
        self.w.request, self.w.options = req, {"who":"Astra", "stream":1, "listen":1}
        root = req("look", dict(why="hearing", utter="u", live=True, test=True,
                                  jpeg="/9j/2Q==", size=[800,400]))["look"]
        req("look/said", dict(look=root, utter="u", said="what is over there"))
        self.w.accept(req("next", wait=0, **self.w.options))
        view = req("look", dict(why="view", source=root, jpeg="/9j/2Q==",
                                test=True, view_change={"left_deg":80}))["look"]
        result = self.w.handle("follow", {})
        self.assertEqual(result["view"], view)
        self.assertTrue(result["final"])
        self.assertEqual(self.w.look, root)
        self.assertFalse(req("state")["queued"])

    def test_head_turn_replaces_only_the_optional_view_and_keeps_ownership(self):
        req = self.server()
        root = self.words(req, "show me", 1)["look"]
        req("next", who="Astra", wait=0, stream=1)
        src = self.words(req, "show me what moved", 2, root, final=True)["look"]
        self.w.request, self.w.options = req, {"who":"Astra", "stream":1}
        self.w.accept(req("next", wait=0, **self.w.options))
        view = dict(why="view", source=src, jpeg="/9j/2Q==", test=True,
                    size=[800,400], in_room=[{"name":"kite"}], view_change={"left_deg":70})
        old = req("look", view)["look"]
        new = req("look", view)["look"]
        self.assertFalse(req("state")["queued"])
        self.assertFalse((self.root / "looks" / (old+".jpg")).exists())
        self.assertTrue(req("next", who="other", wait=0, follow=root)["none"])
        updated = self.w.handle("follow", {})
        self.assertEqual(updated["view"], new)
        self.assertEqual(updated["in_room"], view["in_room"])
        self.assertTrue(updated["final"])
        self.assertEqual(self.w.look, src)
        self.assertEqual(self.w.count, 1)
        self.assertTrue(self.w.handle("follow", {})["none"])
        req("motion", dict(look=root, moved_m=2, turned_deg=70, travel_mps={"right":1.3}))
        Lines(self.w.write, self.w.not_drawn).feed('{"erase":"sun"}\n')
        self.assertEqual(self.w.news["he_has_moved"]["travel_mps"]["right"], 1.3)
        piece = req("feed", since=0)["cmds"][-1]
        self.assertEqual((piece["look"], piece["phrase"]), (new, root))
        self.assertTrue(piece["keep"])
        req("cancel", {}, look=root)
        self.assertTrue(req("look", view)["ignored"])
        Lines(self.w.write, self.w.not_drawn).feed('{"erase":"sun"}\n')
        self.assertTrue(self.w.finished)
        self.assertEqual(len(req("feed", since=0)["cmds"]), 1)

    def test_words_win_over_a_simultaneous_head_turn_and_edits_are_local(self):
        req = self.server()
        root = self.words(req, "please draw", 1)["look"]
        req("next", who="agent", stream=1, wait=0)
        req("look", dict(why="view", source=root, jpeg="/9j/2Q==", test=True))
        last = self.words(req, "please draw the moon", 2, root, final=True)["look"]
        self.assertEqual(req("next", who="agent", stream=1, follow=root, wait=0)["look"], last)
        self.assertTrue(req("next", who="agent", stream=1, follow=root, wait=0)["none"])
        for piece in ({"act":{"name":"moon","follow":True}},
                      {"erase":"moon","items":[{"name":"sun","type":"model"}]},
                      {"erase":"all"}, {"act":{"name":"sun"},"keep":False}):
            req("draw", piece, look=last)
        keeps = [bool(c.get("keep")) for c in req("feed", since=0)["cmds"]]
        self.assertEqual(keeps, [True,True,False,False])

    def test_stop_by_phrase_after_camera_moves_drops_unread_and_inflight(self):
        req = self.server()
        root = self.words(req, "Why is", 1)["look"]
        req("next", who="Astra", wait=0)
        current = self.words(req, "Why is the sky", 2, root)["look"]
        req("next", who="Astra", follow=root, wait=0)
        self.words(req, "Why is the sky blue", 3, root)
        req("cancel", {}, look=root)
        self.assertFalse(req("state")["queued"])
        self.assertTrue(req("draw", {"say":"late"}, look=current)["superseded"])
        self.assertTrue(self.words(req, "Why is the sky blue?", 4, root, True)["ignored"])

    def test_follow_does_not_take_a_reversal_or_revive_a_cancelled_phrase(self):
        req = self.server()
        root = self.words(req, "draw the ship", 1)["look"]
        req("next", who="Astra", wait=0)
        new = self.words(req, "actually stop", 1)["look"]
        self.assertTrue(req("next", who="Astra", wait=0, follow=root)["none"])
        self.assertTrue(self.words(req, "draw the ship here", 2, root, True)["ignored"])
        self.assertEqual(req("next", who="Astra", wait=0, during=root)["look"], new)
        self.assertTrue(req("draw", {"say":"late"}, look=root)["superseded"])
        req("cancel", {}, look=new)
        self.assertTrue(self.words(req, "actually stop", 2, new, True)["ignored"])

    def test_room_changes_leave_the_interrupt_listener_free_for_speech(self):
        req = self.server()
        poll = dict(who="Astra", stream=1, wait=0)
        def glance():
            return req("look", dict(why="glance", test=True, jpeg="/9j/2Q=="))["look"]
        glance()
        latest = glance()
        self.assertTrue(req("next", during="painting", **poll)["none"])
        self.assertEqual(req("next", **poll)["look"], latest)
        glance()
        self.assertTrue(req("next", during=latest, **poll)["none"])
        correction = self.words(req, "actually the other one", 1, final=True)["look"]
        self.assertEqual(req("next", during=latest, **poll)["look"], correction)
        self.assertTrue(req("next", **poll)["none"])

    def test_pause_can_reach_the_active_agent_once_between_pieces(self):
        req = self.server()
        root = self.words(req, "draw a", 1)["look"]
        req("next", who="Astra", wait=0, stream=1)
        poll = dict(who="Astra", stream=1, during=root, wait=0)
        self.words(req, "draw a bow", 2, root)
        self.assertTrue(req("next", settled=1, **poll)["none"])
        last = self.words(req, "draw a boat", 3, root, final=True)["look"]
        self.assertTrue(req("next", settled=0, **poll)["none"])
        self.assertEqual(req("next", settled=1, **poll)["look"], last)
        self.assertTrue(req("next", who="Astra", follow=root, growing=1, wait=1)["none"])
        self.assertFalse(req("state")["queued"])

    def test_hands_free_question_omits_old_audio_but_pinch_keeps_its_lead_in(self):
        self.w.temp = str(self.root)
        self.w.can_hear = True
        # A half second before speech is already included from time zero.
        first = dict(t0=-9, t1=1)
        second = dict(t0=1, t1=3)
        third = dict(t0=3, t1=5)
        with patch.object(moment, "listen", return_value="audio.wav") as listen, \
             patch.object(self.w, "evidence", return_value=({"frame_seconds":[]}, [])):
            self.w.lead_in(dict(stream=True, look="a", spoke_s=2.5), dict(audio=[first, second]))
            self.assertEqual(listen.call_args.args[:3], ([first, second], 0, 3))
            self.w.lead_in(dict(stream=True, continues="a", so_far=True, spoke_s=4, quiet_s=.5),
                           dict(audio=[first, second, third]))
            # Always from the start of the question: the copy that takes it may not have heard any of it.
            self.assertEqual(listen.call_args.args[:3], ([first, second, third], 0, 5))
            self.w.lead_in(dict(stream=True, continues="a", spoke_s=4, quiet_s=.5),
                           dict(audio=[first, second, third]))
            self.assertEqual(listen.call_args.args[:3], ([first, second, third], 0, 5))
            self.w.lead_in(dict(why="heard", classic=True), dict(audio=[first, second]))
            self.assertEqual(listen.call_args.args[:3], ([first, second], 0, 3))
            self.w.lead_in(dict(why="ask"), dict(audio=[first, second]))
            self.assertEqual(listen.call_args.args[:3], ([first, second], -9, 12))

    def test_a_line_of_words_is_spoken_and_a_line_of_json_is_drawn(self):
        text = """I'd slide one in there.
{"type":"model","name":"car","at":[0.5,0.3,7],"depth":7,"parts":[{"kind":"box"}]}
{"add":"car","part":{"kind":"wheel"},"draw":0.4,"sfx":"pop"}
[laughs] It would barely fit. {"name":"car","pose":"wave"}
{"type":"circle","at":[0.1,
{"items":[{"type":"text","text":"a \\"b\\" {"}],
 "sfx":"pop"}}
{"erase":"all"}
{"pause":2}
{"skip":true}
done
Done."""
        want = [
            {"say": "I'd slide one in there."},
            {"depth": 7, "items": [{"type": "model", "name": "car", "at": [.5, .3, 7], "parts": [{"kind": "box"}]}]},
            {"sfx": "pop", "act": {"name": "car", "add": [{"kind": "wheel"}], "draw": .4}},
            {"say": "[laughs] It would barely fit."},
            {"act": {"name": "car", "pose": "wave"}},
            {"items": [{"type": "text", "text": 'a "b" {'}], "sfx": "pop"},
            {"erase": "all"}, {"pause": 2}]
        want = [dict(w, more=True, **({} if w.get("erase") else {"keep": True})) for w in want]
        for size in (1, 7, 10000):
            sent, lost = [], []
            lines = Lines(sent.append, lost.append)
            for n in range(0, len(text), size):
                lines.feed(text[n:n + size])
            lines.end()
            self.assertEqual(sent, want)
            self.assertEqual(lost, ['{"type":"circle","at":[0.1,'])

    def test_a_part_is_added_the_same_way_wherever_it_is_said(self):
        wheel = {"kind": "wheel"}
        self.assertEqual(piece({"add": "car", "part": wheel})["act"], {"name": "car", "add": [wheel]})
        inside = piece({"type": "model", "name": "car", "touch": {"act": {"add": "car", "parts": [wheel]}}})["items"][0]
        self.assertEqual(inside["touch"], {"act": {"name": "car", "add": [wheel]}})

    def test_a_field_goes_where_the_page_reads_it(self):
        whole = piece({"type": "circle", "at": [.1, .2], "moving": True, "guide": True, "ceiling_m": 3, "subject": [.1, .2]})
        self.assertEqual((whole["moving"], whole["guide"], whole["ceiling_m"], whole["subject"]), (True, True, 3, [.1, .2]))
        self.assertEqual(whole["items"], [{"type": "circle", "at": [.1, .2]}])
        own = piece({"type": "model", "name": "earth", "zoom": {"to": .05}, "follow": True})
        self.assertEqual(own["items"], [{"type": "model", "name": "earth", "zoom": {"to": .05}, "follow": True}])
        self.assertEqual(piece({"name": "pip", "bring": True, "follow": True})["act"], {"name": "pip", "bring": True, "follow": True})
        self.assertEqual(piece({"type": "circle", "zoom": {"name": "earth", "to": .1}})["zoom"], {"name": "earth", "to": .1})
        self.assertIs(piece({"follow": True, "subject": [.1, .2]})["follow"], True)

    def test_each_line_leaves_as_it_is_finished_and_nothing_is_said_twice(self):
        w = self.w
        lines = Lines(w.write, w.not_drawn)
        w.begin("one")
        w.request = Mock(return_value={"ok": True})
        lines.feed("It pushes the cold air")
        self.assertFalse(w.request.called)
        lines.feed(' down.\n{"type":"cir')
        w.request.assert_called_once_with("draw", {"keep": True, "say": "It pushes the cold air down.", "more": True}, look="one")
        lines.feed('cle"}\n')
        self.assertEqual(w.request.call_count, 2)
        lines.end()
        w.close()
        w.close()
        self.assertEqual(w.request.call_args_list[2:], [unittest.mock.call("draw", {"skip": True}, look="one")])

    def test_words_wait_for_the_speakers_pause_and_marks_do_not(self):
        w = self.w
        lines = Lines(w.write, w.not_drawn)
        w.request = Mock(return_value={"ok": True})
        sent = lambda: w.request.call_args.args[1]
        w.accept({"look": "a", "live": True, "so_far": True})
        lines.feed("The left one.\n")
        self.assertEqual((sent()["say"], sent()["at_pause"]), ("The left one.", True))
        lines.feed("It is cracked.\n")
        self.assertEqual((sent()["say"], sent()["at_pause"]), ("It is cracked.", True))
        lines.feed('{"type":"circle","at":[0.2,0.3]}\n')
        self.assertNotIn("at_pause", sent())
        w.accept({"look": "b", "continues": "a", "live": True, "so_far": True})
        lines.feed("No, the right one.\n")
        self.assertEqual(sent()["say"], "No, the right one.")
        w.accept({"look": "c", "continues": "a", "live": True})
        lines.feed("Look at its rim.\n")
        self.assertNotIn("at_pause", sent())

    def test_the_first_sentence_does_not_wait_for_the_second(self):
        w = self.w
        lines = Lines(w.write, w.not_drawn)
        w.begin("one")
        w.request = Mock(return_value={"ok": True})
        said = lambda: [c.args[1].get("say") for c in w.request.call_args_list]
        lines.feed("It's a vent, about 3.4 metres up. A")
        self.assertEqual(said(), ["It's a vent, about 3.4 metres up."])
        lines.feed("ir goes in there. Dr. Snow would know.\n")
        self.assertEqual(said()[1:], ["Air goes in there. Dr. Snow would know."])

    def test_a_pen_and_a_distance_hold_until_another_is_chosen(self):
        w = self.w
        w.begin("one")
        w.request = Mock(return_value={"ok": True})
        Lines(w.write, w.not_drawn).feed('{"type":"circle","style":"chalk","depth":7}\n{"type":"ring"}\n{"add":"car","part":{}}\n{"type":"x","depth":2}\n')
        kept = [(c.args[1].get("style"), c.args[1].get("depth")) for c in w.request.call_args_list]
        self.assertEqual(kept, [("chalk", 7), ("chalk", 7), (None, None), ("chalk", 2)])

    def test_the_end_of_a_sentence_waits_for_the_thought_it_began(self):
        # The ear hears "how far is the" and later "moon?". The first thought is
        # let out before the rest is handed over, and a late line is not lost.
        polls, started, done = [], threading.Event(), threading.Event()
        def request(name, body=None, **kw):
            if name == "draw":
                return {"ok": True}
            if "during" not in kw:
                return dict(look="a", live=True, so_far=True)
            polls.append(kw["settled"])
            if not kw["settled"]:
                started.set()
                return {"none": True}
            return dict(look="b", live=True, final=True, continues="a")
        def turn(text, schema, delta, **kw):
            self.assertTrue(started.wait(2))
            delta("A long way.\n")
            self.assertTrue(done.wait(2))
        def steer(text, **kw):
            self.assertNotIn("interrupt", json.loads(text))
            kw["accepted"]()
            done.set()
            return True
        session = Mock(searches=[])
        session.turn.side_effect, session.steer.side_effect = turn, steer
        with patch.object(self.w, "request", request):
            self.assertEqual(self.w.converse([Mind(self.w, session)], {}, 1), 1)
        self.assertEqual((polls[0], polls[-1]), (0, 1))
        session.steer.assert_called_once()

    def test_a_question_that_retires_a_line_still_interrupts(self):
        # The server had already moved on when this line reached it.
        refused, done = threading.Event(), threading.Event()
        def request(name, body=None, **kw):
            if name == "draw":
                refused.set()
                return {"superseded": True} if kw["look"] == "old" else {"ok": True}
            if "during" in kw:
                self.assertTrue(refused.wait(2))
                return dict(look="new", live=True, said="and that?")
            return dict(look="old", live=True, said="what is this?")
        def turn(text, schema, delta, **kw):
            delta("A pipe.\n")
            self.assertTrue(done.wait(2))
            self.assertFalse(self.w.finished)
        def steer(text, **kw):
            kw["accepted"]()
            done.set()
            return True
        session = Mock(searches=[])
        session.turn.side_effect, session.steer.side_effect = turn, steer
        with patch.object(self.w, "request", request):
            self.assertEqual(self.w.converse([Mind(self.w, session)], {}, 2), 2)
        session.steer.assert_called_once()

    def test_a_look_up_never_holds_the_voice_and_comes_back_when_it_is_done(self):
        for tool_first in (True, False):
            with self.subTest(tool_first=tool_first), ThreadPoolExecutor(1) as self.w.runner:
                self.w.finder, found, turns, sent = None, threading.Event(), [], []
                looks, written = iter([dict(look="a", live=True, final=True)]), threading.Event()
                def lookup(q, session):
                    self.assertTrue(found.wait(2))
                    return dict(answer="1.165 m", sources=[])
                def request(name, body=None, **kw):
                    if name == "draw":
                        sent.append(body.get("say") or "end")
                        return {"ok": True, "silence_in_s": 4}
                    if name == "next" and "during" not in kw:
                        return next(looks, {"stop": True})
                    if name == "next" and kw["settled"] and written.is_set():
                        found.set()
                    return {"none": True}
                def turn(text, schema, delta, **kw):
                    turns.append(json.loads(text))
                    if len(turns) > 1:
                        return delta("So it's 1.165.\ndone\n")
                    delta("Low.\n")
                    reply = self.w.call("look_up", {"q": "Huracan height"})[0]
                    self.assertTrue(json.loads(reply["contentItems"][0]["text"])["looking"])
                    if tool_first:
                        found.set()
                        while not self.w.errands[0][1].done():
                            time.sleep(.01)
                        got = json.loads(self.w.call("hear", {})[0]["contentItems"][0]["text"])
                        self.assertEqual(got["found"][0]["answer"], "1.165 m")
                        self.assertGreater(got["silence_in_s"], 3)
                        delta("It's 1.165.\n")
                    written.set()
                session = Mock(searches=[])
                session.turn.side_effect = turn
                with patch.object(self.w, "request", request), patch("astra.web_notes.lookup", lookup):
                    self.w.converse([Mind(self.w, session)], {}, 0)
                self.assertEqual(sent, ["Low.", "It's 1.165." if tool_first else "So it's 1.165.", "end"])
                if not tool_first:
                    self.assertEqual(turns[1]["found"], [dict(you_asked="Huracan height", answer="1.165 m", sources=[])])

    used = 0        # of the minute's answers, before a test begins

    def two(self, turns, looks, during, refuse=False):
        """Run the watcher with stand-in copies, two or more. turns[i](data, write, dropped) plays copy i."""
        sent, told, asked, stop = [], [[] for _ in turns], [[] for _ in turns], {"stop": True}
        self.draws, self.steered, self.woken, self.played = [], [[] for _ in turns], [0] * len(turns), []
        def request(name, body=None, **kw):
            if name == "draw":
                self.draws.append((kw["look"], body))
                if body.get("say"):
                    sent.append(body["say"])
                return {"ok": True}
            if name == "next":
                time.sleep(.01)
                return during(kw, sent) or {"none": True} if "during" in kw else next(looks, stop)
            return {"ok": True}
        def copy(i):
            session, dropped = Mock(searches=[]), threading.Event()
            def turn(text, schema, delta, **kw):
                data = json.loads(text)
                asked[i].append(data)
                self.played.append([m["path"] for m in kw["images"]])
                dropped.clear()
                turns[i](data, delta, dropped)
                if dropped.is_set():
                    raise codex.TurnFailed("broken off")
            session.turn.side_effect = turn
            def steer(text, accepted=None, **kw):
                self.steered[i].append(json.loads(text))
                if refuse:
                    raise codex.AgentError("not confirmed")
                accepted()
                return True
            def prepare(*args):
                self.woken[i] += 1
            session.drop.side_effect = lambda key: dropped.set()
            session.tell.side_effect = told[i].extend
            session.steer.side_effect, session.prepare.side_effect = steer, prepare
            return Mind(self.w, session)
        with patch.object(self.w, "request", request), patch("astra.AGAIN", .02), patch("astra.codex.allowance", codex.Allowance()) as self.minute, ThreadPoolExecutor(1) as self.w.runner:
            self.minute.used, self.minute.since = self.used, time.monotonic()
            self.w.converse([copy(i) for i in range(len(turns))], {}, 0)
        return sent, asked, told

    def growing(self, play, parts, copies=4):
        """A question heard in parts, 50 ms apart, by several copies. play(data, write, dropped, n): n is which part it was given."""
        names = "abcdefgh"
        rest = [dict(look=names[i], live=True, continues="a", **(dict(final=True) if i == parts - 1 else dict(so_far=True))) for i in range(1, parts)]
        began, lock = time.monotonic(), threading.Lock()
        def during(kw, sent):
            with lock:
                if kw["settled"] == 1 and time.monotonic() - began > .05 * (parts - 1):
                    del rest[:-1]       # the end is wanted, and it is there
                if rest and time.monotonic() - began > .05 * (parts - len(rest)) and (kw["settled"] == 2 or kw["settled"] == 1 and rest[0].get("final")):
                    return rest.pop(0)
        turn = lambda data, write, dropped: play(data, write, dropped, names.index(data["look"]))
        return self.two([turn] * copies, iter([dict(look="a", live=True, so_far=True)]), during)

    def test_a_question_is_heard_again_as_it_grows_and_begun_before_it_ends(self):
        def play(data, write, dropped, n):
            time.sleep(.2)          # the time to a first word, whatever is asked
            write(f"From part {n}.\ndone\n" if n else "done\n")       # the first part says too little
        sent, asked, told = self.growing(play, 4)
        heard = [x["look"] for who in asked for x in who if "look" in x]
        self.assertEqual(sorted(heard)[:4], ["a", "b", "c", "d"])           # each to a copy of its own, one kept for the whole
        self.assertEqual(len({i for i, who in enumerate(asked) if any("look" in x for x in who)}), 4)
        self.assertEqual(sent[0], "From part 1.")

    def test_an_opening_from_more_of_the_question_takes_the_earlier_ones_place_until_they_pause(self):
        parts = [dict(look="b", live=True, so_far=True, continues="a"), dict(look="c", live=True, final=True, continues="a")]
        said = []
        def during(kw, sent):
            said[:] = sent
            if len(parts) == 2 and sent == ["From a."] and kw["settled"] == 2 or len(parts) == 1 and sent[-1:] == ["From b."]:
                return parts.pop(0)
        def play(data, write, dropped):
            if "a" == data["look"]:
                write("From a.\n")
                dropped.wait(2)
                write("More from a.\n")
            else:
                write(f"From {data['look']}.\ndone\n")
        sent, asked, told = self.two([play] * 4, iter([dict(look="a", live=True, so_far=True)]), during)
        self.assertEqual(sent, ["From a.", "From b.", "From c."])
        story = [text for who in told + [mind.missed for mind in self.w.minds] for role, text in who]
        self.assertNotIn("From a.", story)          # nobody ever heard that one
        self.assertIn("From b.", story)

    def test_what_follows_a_breath_reaches_whoever_is_speaking(self):
        # Words only, so no copy has caught up and any of them looks free to take it.
        rest = [dict(look="b", live=True, final=True, continues="a")]
        def play(data, write, dropped):
            write("One.\n")
            dropped.wait(.4)
            write("Two.\ndone\n")
        sent, asked, told = self.two([play] * 4, iter([dict(look="a", live=True, final=True)]),
                                     lambda kw, sent: rest.pop() if rest and sent else None)
        given = [x["look"] for who in asked + self.steered for x in who if "look" in x]
        self.assertEqual(given, ["a", "b"])

    def test_the_rescue_of_a_slow_second_turn_is_heard_out(self):
        looks, turns = [dict(look="b", live=True, final=True, continues="a")], []
        def play(data, write, dropped):
            turns.append(data["look"])
            if data.get("so_far"):
                while "b" not in turns:
                    time.sleep(.005)
                write("Good one.\n")
            elif turns.count("b") < 3:
                dropped.wait(2)         # broken off the first time, silent the second
            else:
                time.sleep(.1)
                write("The rest.\ndone\n")
        with patch.object(astra, "STUCK", .2):
            sent, _, _ = self.two([play] * 4, iter([dict(look="a", live=True, so_far=True)]), lambda kw, sent: looks.pop() if looks else None)
        self.assertEqual(sent, ["Good one.", "The rest."])

    def test_any_copy_that_is_lost_is_begun_again(self):
        def play(data, write, dropped):
            write("Yes.\ndone\n")
        real, once = Mind.catch_up, []
        def catch_up(mind, story, sound=()):
            if mind is self.w.minds[2] and not once:
                once.append(1)
                def lost():
                    raise codex.AgentError("gone")
                mind.job = mind.hand.submit(lost)
            else:
                real(mind, story, sound)
        def looks():
            for name in "abc":
                time.sleep(.05)
                yield dict(look=name, live=True, final=True)
        with patch.object(Mind, "catch_up", catch_up):
            self.two([play] * 4, looks(), lambda kw, sent: None)
        self.assertEqual(self.woken[2], self.woken[1] + 1)

    def test_a_copy_that_opens_anew_takes_its_first_opening_back(self):
        w = self.w
        w.partial, w.told, mind = True, 0, Mind(w, Mock())
        now = json.dumps(dict(say="Careful!", now=True))
        w.story, mind.turn = [("user", "a")], 1
        w.claim(mind)
        w.story += [("assistant", now), ("assistant", "From a.")]
        w.claim(mind)
        self.assertEqual(len(w.story), 3)       # more of the same opening
        mind.turn = 2
        w.claim(mind)
        self.assertEqual(w.story, [("user", "a"), ("assistant", now)])      # what was said at once was heard

    def test_a_silent_second_thought_does_not_have_the_answer_given_again(self):
        # Told how its drawing came out, it looks for a while and has nothing to add.
        def first(data, write, dropped):
            if "look" in data and "how_it_came_out" not in data:
                write('It is a kettle.\n{"type":"circle","at":[0.5,0.3]}\ndone\n')
            else:
                dropped.wait(.6)
                write("done\n")
        def other(data, write, dropped):
            write("It is a kettle, again.\ndone\n")
        self.used = codex.Allowance.MINUTE - 5
        with patch.object(astra, "STUCK", .2), patch.object(self.w, "more", side_effect=[({"how_it_came_out": "see"}, [])] + [(None, [])] * 9):
            sent, _, _ = self.two([first, other, other], iter([dict(look="a", live=True, final=True)]), lambda kw, sent: None)
        self.assertEqual(sent, ["It is a kettle."])

    def test_the_answers_kept_for_the_whole_question_are_kept_when_a_copy_has_nothing_to_say(self):
        self.used = codex.Allowance.MINUTE - astra.KEEP
        looks = [dict(look=n, live=True, so_far=True, continues="a") for n in "bcdef"] + [dict(look="g", live=True, final=True, continues="a")]
        asked = []
        def play(data, write, dropped):
            asked.append(data["look"])
            write("done\n" if data.get("so_far") else "Yes.\ndone\n")
        def during(kw, sent):
            if kw["settled"] == 1:
                del looks[:-1]
            return looks.pop(0) if looks and kw["settled"] else None
        self.two([play] * 4, iter([dict(look="a", live=True, so_far=True)]), during)
        self.assertEqual(asked, ["a", "g"])

    def test_with_few_answers_left_this_minute_the_rest_of_the_question_is_waited_for(self):
        self.used = codex.Allowance.MINUTE - astra.KEEP
        _, asked, _ = self.growing(lambda data, write, dropped, n: dropped.wait(.4) if data.get("so_far") else write("Yes.\ndone\n"), 4)
        self.assertEqual(sorted(x["look"] for who in asked for x in who if "look" in x), ["a", "d"])

    def test_a_minute_begins_with_its_first_request_and_holds_twenty_five(self):
        with patch("astra.codex.time.monotonic") as now:
            now.return_value = 1000
            minute = codex.Allowance()
            for _ in range(26):
                minute.spend()
            now.return_value = 1040
            self.assertEqual((minute.left(), minute.wait()), (0, 20))
            minute.used, minute.last = 21, 1038         # four left for twenty seconds, one every four
            self.assertAlmostEqual(minute.ease(), 2.4)
            minute.used = 31
            now.return_value = 1061
            self.assertEqual((minute.left(), minute.wait()), (19, 0))       # six had to wait, and are the first of this one
            now.return_value = 1121
            self.assertEqual(minute.left(), 25)

    def test_a_silence_after_the_opening_is_given_to_another_copy(self):
        def play(data, write, dropped):
            if data.get("so_far"):
                write("Good one.\ndone\n")
            elif asked_whole.append(1) or len(asked_whole) == 1:
                dropped.wait(3)             # a turn that never begins
            else:
                self.assertEqual(data["sent_so_far"]["lines"], ["Good one."])
                write("The rest.\ndone\n")
        asked_whole, rest = [], [dict(look="b", live=True, final=True, continues="a", sent_so_far=dict(lines=["Good one."], drew=False))]
        def looks():
            yield dict(look="a", live=True, so_far=True)
            yield from rest and [rest.pop()]
        with patch.object(astra, "STUCK", .2):
            sent, asked, told = self.two([play] * 3, looks(), lambda kw, sent: rest.pop() if rest and sent else None)
        self.assertEqual(sent, ["Good one.", "The rest."])

    def test_the_last_words_can_interrupt_an_extra_sentence_but_preserve_ink(self):
        # A copy that heard only the beginning took the floor just as the last
        # words became available. The next line has already started in the same chunk.
        for ink in (False, True):
            with self.subTest(ink=ink):
                whole = threading.Event()
                last = iter([dict(look="b", live=True, final=True, continues="a")])
                def during(kw, sent):
                    return next(last, None) if kw["settled"] else None
                def full(data, write, dropped):
                    whole.set()
                    self.assertTrue(dropped.wait(3))
                def early(data, write, dropped):
                    if data["look"] != "a":
                        return
                    self.assertTrue(whole.wait(3))
                    write('Otter.\n' + ('{"type":"circle",' if ink else 'It likes to'))
                    until = time.monotonic() + .4
                    while not self.steered[1] and time.monotonic() < until:
                        time.sleep(.01)
                    if not self.steered[1]:
                        write('"at":[0.5,0.3]}\n' if ink else ' swim.\n')
                    write("done\n")
                sent, _, _ = self.two([full, early], iter([dict(look="a", live=True, so_far=True)]), during)
                self.assertEqual(sent, ["Otter."])
                self.assertEqual(sum(bool(p.get("items")) for _, p in self.draws), int(ink))

    def test_a_winning_half_respects_the_receipt_at_the_pause(self):
        # An earlier update withdrew its words, but its drawing is still up.
        # While one copy reads the full question, the other gets a line in.
        import runpy
        room = runpy.run_path(str(ROOT / "server.py"))
        whole = threading.Event()
        updates = iter([dict(look="a", live=True, so_far=True),
                        dict(look="b", live=True, so_far=True, continues="a"),
                        dict(look="c", live=True, so_far=True, continues="a")])

        def during(kw, sent):
            if self.w.look == "c" and kw["settled"]:
                for seq, (look, body) in enumerate(self.draws, 1):
                    room["feed"].append(dict(body, seq=seq, phrase="a", answers=look, so_far=True))
                receipt = room["sent_so_far"]("a", len(self.draws))
                self.assertEqual(receipt, dict(lines=[], drew=["cup"]))
                return dict(look="d", live=True, final=True, continues="a", sent_so_far=receipt)

        def reply(data, write, dropped):
            if data["look"] == "a":
                write('The big one.\n{"type":"model","name":"cup","parts":[{"kind":"box"}]}\n')
            elif data["look"] == "b":
                write('{"at_pause":false}\n')
            elif data["look"] == "c":
                self.assertTrue(whole.wait(3))
                write("The small one.\ndone\n")
            elif not whole.is_set():
                whole.set()
                self.assertTrue(dropped.wait(3))

        _, asked, _ = self.two([reply, reply], updates, during)
        handoffs = [x["sent_so_far"] for copy in asked + self.steered for x in copy if x.get("look") == "d"]
        self.assertCountEqual(handoffs, [dict(lines=[], drew=["cup"]), dict(lines=["The small one."], drew=["cup"])])

    def test_a_short_question_does_not_wait_for_the_thought_on_its_first_words(self):
        whole = iter([dict(look="b", live=True, final=True, continues="a")])
        def slow(data, write, dropped):
            if data.get("so_far"):
                time.sleep(.2)
                write("Too late.\n")
        def quick(data, write, dropped):
            write("About 239,000 miles.\ndone\n")
        def during(kw, sent):
            return next(whole, None) if kw["settled"] else None
        # The first copy had the floor last, so half a sentence goes to the second.
        sent, asked, told = self.two([quick, slow], iter([dict(look="a", live=True, so_far=True)]), during)
        self.assertEqual(sent, ["About 239,000 miles."])
        self.assertEqual([x["look"] for x in asked[0]], ["b"])
        self.assertIn("239,000", json.dumps(self.w.minds[1].missed))

    def test_an_opening_already_written_keeps_the_floor(self):
        def early(data, write, dropped):
            write("Low and wide.\n" if data.get("so_far") else "Here it is.\ndone\n")
        def other(data, write, dropped):
            self.fail("the one that began goes on")
        looks = iter([dict(look="a", live=True, so_far=True), dict(look="b", live=True, final=True, continues="a")])
        sent, asked, told = self.two([other, early], looks, lambda kw, sent: None)
        self.assertEqual(sent, ["Low and wide.", "Here it is."])
        self.assertFalse(asked[0])

    def test_a_new_question_is_never_answered_with_the_old_one(self):
        new, began = threading.Event(), time.monotonic()
        def answer(i):
            def turn(data, write, dropped):
                while not (self.steered[i] or dropped.is_set()) and time.monotonic() < began + 3:
                    time.sleep(.01)
                time.sleep(.1)
                write(f"To {(self.steered[i] or [data])[-1]['look']}.\ndone\n")
            return turn
        def during(kw, sent):
            if not new.is_set() and time.monotonic() > began + .25:
                new.set()
                return dict(look="b", live=True, final=True)
        sent, asked, told = self.two([answer(0), answer(1)], iter([dict(look="a", live=True, final=True)]), during)
        self.assertEqual(sent, ["To b."])

    def test_a_mark_goes_on_the_picture_its_maker_saw(self):
        whole = iter([dict(look="b", live=True, final=True, continues="a")])
        given = threading.Event()
        def early(data, write, dropped):
            if data.get("so_far"):
                self.assertTrue(given.wait(3))
                write('{"type":"circle","at":[0.2,0.3]}\n')
                write("There.\n")
        def late(data, write, dropped):
            given.set()
            dropped.wait(3)
        self.two([late, early], iter([dict(look="a", live=True, so_far=True)]),
                 lambda kw, sent: next(whole, None) if kw["settled"] else None)
        self.assertEqual([look for look, body in self.draws if body.get("items") or body.get("type")][0], "a")

    def test_a_hand_over_that_is_refused_is_asked_once_and_answered_next(self):
        whole = iter([dict(look="b", live=True, final=True, continues="a")])
        given = threading.Event()
        def early(data, write, dropped):
            if data.get("so_far"):
                self.assertTrue(given.wait(3))
                write("Low.\n")
                time.sleep(.3)
            else:
                write("And wide.\ndone\n")
        def late(data, write, dropped):
            given.set()
            dropped.wait(3)
        sent, asked, told = self.two([late, early], iter([dict(look="a", live=True, so_far=True)]),
                                     lambda kw, sent: next(whole, None) if kw["settled"] else None, refuse=True)
        self.assertEqual(sent, ["Low.", "And wide."])
        self.assertEqual(len(self.steered[1]), 1)
        self.assertEqual(asked[1][-1]["sent_so_far"]["lines"], ["Low."])

    def test_one_lost_copy_leaves_the_other_with_all_that_was_said(self):
        def one(data, write, dropped):
            if data["look"] == "a":
                write("Hello.\n")
                raise codex.AgentError("gone")
        def other(data, write, dropped):
            write("Bigger.\ndone\n")
        sent, asked, told = self.two([one, other], iter([dict(look="a", live=True, final=True), dict(look="b", live=True, final=True)]), lambda kw, sent: None)
        self.assertEqual(sent, ["Hello.", "Bigger."])
        self.assertEqual(self.woken, [1, 0])
        self.assertIn(("assistant", "Hello."), told[1])

    def test_the_end_of_a_sentence_arrives_before_anything_is_said(self):
        # "Now draw it on the table" ... "no talking": a breath was taken for the end.
        for so_far in (True, False):
            with self.subTest(so_far=so_far):
                began, given = time.monotonic(), []
                def think(data, write, dropped):
                    if data["look"] == "b":
                        given.append(time.monotonic() - began)
                        write('{"type":"circle","at":[0.2,0.3]}\ndone\n')
                    elif not dropped.wait(2):
                        write("Right there.\ndone\n")
                end = iter([dict(look="b", live=True, final=True, continues="a")])
                def during(kw, sent):
                    return next(end, None) if kw["settled"] and time.monotonic() > began + .3 else None
                first = dict(look="a", live=True, **({"so_far": True} if so_far else {"final": True}))
                sent, asked, told = self.two([think, think], iter([first]), during)
                self.assertEqual(sent, [])
                self.assertLess(given[0], .8)

    def test_breaking_in_does_not_wait_for_the_thought_on_the_first_words(self):
        """They speak while it is talking. The end of what they say is anyone's to answer."""
        clock, out = time.monotonic(), []
        def speaking(data, write, dropped):
            if data["look"] == "a":
                write("One.\n")
                time.sleep(.1)
                write("Two.\n")
                until = time.monotonic() + 3         # the half is in hand now, and gets a long thought
                while time.monotonic() < until and not dropped.is_set():
                    time.sleep(.01)
            write("done\n")
        def idle(data, write, dropped):
            write("The cup.\ndone\n")
        def during(kw, sent):
            now = time.monotonic() - clock
            if len(out) == 0 and "Two." in sent:
                out.append(now)
                return dict(look="b", live=True, so_far=True)
            if len(out) == 1 and self.steered[0] and now > out[0] + .1 and kw["settled"]:
                out.append(now)
                return dict(look="c", live=True, final=True, continues="b")
        sent, asked, told = self.two([speaking, idle], iter([dict(look="a", live=True, final=True)]), during)
        self.assertEqual(sent, ["One.", "Two.", "The cup."])
        self.assertLess(out[1] - out[0], 1)
        self.assertIn(("assistant", "Two."), told[1])       # and it knows what was being said

    def test_a_question_drawn_behind_an_answer_does_not_stop_the_ear(self):
        out, seen = [], []
        def play(data, write, dropped):
            if data["look"] == "a":
                write("One.\n")
                time.sleep(.1)
                write("Two.\n")
                until = time.monotonic() + 1
                while time.monotonic() < until and not self.steered[0]:
                    time.sleep(.01)
                seen.append(bool(self.steered[0]))
            write("The cup.\ndone\n" if data["look"] == "a" else "The pinch.\ndone\n")
        def during(kw, sent):
            if "Two." in sent and len(out) < 2:
                out.append(1)
                return [dict(look="b", behind="a"), dict(look="c", live=True, final=True)][len(out) - 1]
        sent, asked, told = self.two([play, play], iter([dict(look="a", live=True, final=True)]), during)
        self.assertEqual(seen, [True])
        self.assertEqual(sent, ["One.", "Two.", "The cup."])

    def test_what_was_found_waits_until_they_have_finished_speaking(self):
        found, out = Future(), []
        def one(data, write, dropped):
            if data["look"] == "a":
                self.w.errands.append(("how tall", found))
            write("done\n" if data.get("so_far") else "Here.\ndone\n")
        def during(kw, sent):
            if not out:
                out.append(1)
                return dict(look="b", live=True, so_far=True)
            if len(out) == 1:
                out.append(1)
                found.set_result({"text": "42 metres"})
                return None
            if len(out) == 2 and kw["during"] == "b":
                out.append(1)
                return dict(look="c", live=True, final=True, continues="b")
        sent, asked, told = self.two([one, one], iter([dict(look="a", live=True, final=True)]), during)
        for data in asked[0] + asked[1]:
            self.assertFalse("found" in data and data["look"] == "b")

    def test_a_question_that_was_only_heard_goes_with_the_next_thing_a_copy_is_asked(self):
        clip = dict(type="localAudio", path="q.wav")
        def play(data, write, dropped):
            write("430.\ndone\n")
        with patch.object(self.w, "opening", lambda data: [clip]):
            sent, asked, told = self.two([play, play], iter([dict(look="a", live=True, final=True)]), lambda kw, sent: None)
        self.assertEqual(sent, ["430."])
        first, other = self.w.minds
        self.assertEqual((first.unheard, other.unheard), ([], [clip]))
        self.assertEqual(other.missed[-1], ("assistant", "430."))
        self.assertFalse(asked[1])      # and costs none of the minute's answers until then

    def test_nobody_is_cut_short_who_is_not_needed(self):
        """After a cut the whole conversation is sent again, and the next answer begins seconds later."""
        cut = []
        def half(data, write, dropped):
            cut.append(dropped.wait(.2))
            write("Too late.\ndone\n")
        def whole(data, write, dropped):
            write("One.\n")
            time.sleep(.4)
            write("Two.\ndone\n")
        rest = [dict(look="b", live=True, final=True, continues="a")]
        sent, asked, told = self.two([whole, half], iter([dict(look="a", live=True, so_far=True)]), lambda kw, sent: rest.pop() if rest else None)
        self.assertEqual(sent, ["One.", "Two."])
        self.assertEqual(cut, [False])
        self.assertEqual([text for role, text in self.w.minds[1].missed if role == "assistant"], ["One.", "Two."])     # it is to know what was heard instead

    def test_when_all_are_taken_a_new_question_breaks_off_the_one_nobody_hears(self):
        cut, began = [], time.monotonic()
        def play(data, write, dropped):
            write(data["look"] + ".\n")
            cut.append((data["look"], dropped.wait(3 if data["look"] == "a" else 0)))
            write("done\n")
        nexts = [dict(look="b")]
        sent, asked, told = self.two([play], iter([dict(look="a", live=True, final=True)]), lambda kw, sent: nexts.pop() if nexts and sent else None)
        self.assertEqual(sent, ["a.", "b."])
        self.assertIn(("a", True), cut)
        self.assertLess(time.monotonic() - began, 2)

    def test_a_pinch_in_the_middle_of_an_answer_does_not_wait_for_the_rest_of_it(self):
        """The answer it replaces is finishing for nobody. Somebody else is free."""
        cut, began, asked_at = [], time.monotonic(), []
        def play(data, write, dropped):
            if data["look"] == "a":
                write("A long one.\n")
                cut.append(dropped.wait(1))
                write("Nobody hears this.\ndone\n")
            else:
                asked_at.append(time.monotonic() - began)
                write("Yours.\ndone\n")
        nexts = [dict(look="b", why="ask")]
        sent, asked, told = self.two([play] * 3, iter([dict(look="a", live=True, final=True)]), lambda kw, sent: nexts.pop() if nexts and sent else None)
        self.assertEqual(sent, ["A long one.", "Yours."])
        self.assertLess(asked_at[0], .7)
        # The one that was speaking knows how far it was heard.
        speaker = next(i for i, who in enumerate(asked) if who and who[0]["look"] == "a")
        self.assertIn(("assistant", "A long one."), self.w.minds[speaker].missed + told[speaker])

    def test_to_the_others_it_is_one_plain_conversation(self):
        def play(data, write, dropped):
            write("done\n" if data.get("so_far") else "It hums.\ndone\n")
        parts = [dict(look="b", live=True, so_far=True, continues="a", said="why does", head_start="x"),
                 dict(look="c", live=True, final=True, continues="a", said="why does it hum", told_before=["x"], stream=True)]
        sent, asked, told = self.two([play] * 4, iter([dict(look="a", live=True, so_far=True, said="why", an_idea="x")]), lambda kw, sent: parts.pop(0) if parts and kw["settled"] else None)
        self.assertEqual(sent, ["It hums."])
        for i, mind in enumerate(self.w.minds):
            if mind is not self.w.holder:
                self.assertEqual(told[i] + mind.missed, [("user", json.dumps(dict(look="c", said="why does it hum"))), ("assistant", "It hums.")])
        self.assertFalse(any("stream" in x for who in asked for x in who))

    def test_an_opening_that_was_replaced_was_never_said(self):
        """Each copy has finished before there is more of the sentence, and the openings take each other's place."""
        def play(data, write, dropped):
            write(f"From {data['look']}.\ndone\n")
        def parts():
            for part in (dict(look="a", so_far=True), dict(look="b", so_far=True, continues="a"), last):
                time.sleep(.1)
                yield dict(part, live=True, said=part["look"])
        for last, heard in ((dict(look="c", final=True, continues="a"), ["From b.", "From c."]), (dict(look="p", why="ask"), ["From p."])):
            with self.subTest(last=last["look"]):
                sent, asked, told = self.two([play] * 4, parts(), lambda kw, sent: None)
                self.assertEqual(sent, ["From a.", "From b.", f"From {last['look']}."])
                for i, mind in enumerate(self.w.minds):
                    lines = [text for role, text in told[i] + mind.missed if role == "assistant"]
                    self.assertNotIn("From a.", lines)
                    if mind is not self.w.holder:
                        self.assertEqual(lines, heard)

    def test_where_he_stopped_hearing_is_told_to_every_copy(self):
        nexts = [dict(look="b", live=True, final=True, said="wait", never_heard=["Two a."])]
        def play(data, write, dropped):
            write(f"One {data['look']}.\nTwo {data['look']}.\ndone\n")
        sent, asked, told = self.two([play] * 3, iter([dict(look="a", live=True, final=True), *nexts]), lambda kw, sent: None)
        for i, mind in enumerate(self.w.minds):
            if mind is not self.w.holder:
                self.assertTrue(any("never_heard" in text for role, text in told[i] + mind.missed if role == "user"))

    def test_a_request_cut_in_two_by_a_breath_is_heard_whole_by_the_copy_that_answers(self):
        """"Don't say anything." A breath. "Just show me." The second copy had not heard the first half."""
        out, sounds = [], []
        def play(data, write, dropped):
            while not dropped.is_set() and data["look"] != "c":
                time.sleep(.005)
            if data["look"] == "c":
                write("Shown.\ndone\n")
        def during(kw, sent):
            if len(out) < 2:
                out.append(1)
                return [dict(look="b", live=True, so_far=True), dict(look="c", live=True, final=True, continues="b")][len(out) - 1]
        real = Mind.ask
        def spy(mind, data, media=()):
            sounds.append((data["look"], [m["path"] for m in media], [m["path"] for m in mind.unheard]))
            real(mind, data, media)
        with patch.object(self.w, "opening", lambda data: [dict(type="localAudio", path=data["look"])]), patch.object(Mind, "ask", spy):
            sent, asked, told = self.two([play, play], iter([dict(look="a", live=True, final=True)]), during)
        self.assertEqual(sent, ["Shown."])
        self.assertEqual(sounds[-1], ("c", ["c"], ["a"]))
        self.assertIn("earlier_sound", next(x for x in asked[1] if x.get("look") == "c"))
        self.assertEqual(self.played[-1], ["a", "c"])       # in the order they were said

    def test_a_turn_that_never_begins_is_given_to_the_other_copy(self):
        def stuck(data, write, dropped):
            dropped.wait(2)
        def well(data, write, dropped):
            write("Here.\ndone\n")
        with patch.object(astra, "STUCK", .1):
            began = time.monotonic()
            sent, asked, told = self.two([stuck, well], iter([dict(look="a", live=True, final=True)]), lambda kw, sent: None)
        self.assertEqual(sent, ["Here."])
        self.assertLess(time.monotonic() - began, 1.5)
        self.assertEqual([x["look"] for x in asked[1] if "look" in x], ["a"])

    def test_a_whole_question_that_never_begins_is_rescued_though_the_other_had_the_half(self):
        def half(data, write, dropped):
            time.sleep(.15)
            write("done\n" if data.get("so_far") else "Here.\ndone\n")
        def stuck(data, write, dropped):
            dropped.wait(3)
        rest = [dict(look="b", live=True, final=True, continues="a")]
        with patch.object(astra, "STUCK", .3):
            began = time.monotonic()
            sent, asked, told = self.two([stuck, half], iter([dict(look="a", live=True, so_far=True)]), lambda kw, sent: rest.pop() if rest else None)
        self.assertEqual(sent, ["Here."])
        self.assertLess(time.monotonic() - began, 2)
        self.assertEqual([[x["look"] for x in who if "look" in x] for who in asked], [["b"], ["a", "b"]])

    def test_words_added_after_a_pinch_are_handed_on(self):
        self.w.partial = True
        self.w.news["he_added"] = "how old is it?"
        found, seen = self.w.more(None)
        self.assertEqual(found, {"he_added": "how old is it?"})

    def test_a_line_with_a_wrong_entry_does_not_end_the_company(self):
        for bad in ({"items": ["the mug"]}, {"items": {"type": "circle"}}, {"steps": None}, {"act": True}):
            self.assertIsInstance(astra.things(bad.get("items")) + astra.things(bad.get("steps")) + astra.things(bad.get("act")), list)
        def play(data, write, dropped):
            write(json.dumps({"items": [{"type": "circle", "at": "near"}, "the mug"]}) + "\n" + json.dumps({"items": [], "steps": None, "act": True}) + "\nHere.\ndone\n")
        sent, asked, told = self.two([play, play], iter([dict(look="a", live=True, final=True)]), lambda kw, sent: None)
        self.assertEqual(sent[-1:], ["Here."])

    def test_a_turn_that_is_using_its_senses_is_left_alone(self):
        def looking(data, write, dropped):
            self.w.tool(self.w.minds[0], "zoom", dict(u=.5, v=.5))
            time.sleep(.4)
            write("Here.\ndone\n")
        with patch.object(astra, "STUCK", .1):
            sent, asked, told = self.two([looking, looking], iter([dict(look="a", live=True, final=True)]), lambda kw, sent: None)
        self.assertEqual(sent, ["Here."])
        self.assertEqual([x["look"] for x in asked[1] if "look" in x], [])

    def test_the_question_outlives_a_copy_that_only_opened(self):
        """One opens on the half and is lost. The whole question is still owed an answer."""
        out, sent_whole = [], []
        def play(data, write, dropped):
            if data.get("so_far"):
                while not out:
                    time.sleep(.01)
                time.sleep(.1)
                write("Good question.\n")
                time.sleep(.05)
                raise codex.AgentError("lost")
            if len(sent_whole) == 0:        # the first time, it is broken off by the opening
                sent_whole.append(1)
                while not dropped.is_set():
                    time.sleep(.005)
                return
            write("The answer.\ndone\n")
        def during(kw, sent):
            if not out:
                out.append(1)
                return dict(look="b", live=True, final=True, continues="a")
        sent, asked, told = self.two([play, play], iter([dict(look="a", live=True, so_far=True)]), during)
        self.assertEqual(sent, ["Good question.", "The answer."])

    def test_one_copy_that_cannot_go_on_does_not_end_the_company(self):
        def broken(data, write, dropped):
            raise codex.AgentError("gone")
        def well(data, write, dropped):
            until = time.monotonic() + 1
            while data.get("so_far") and data["look"] not in whole and time.monotonic() < until:
                time.sleep(.005)
            time.sleep(.03)
            if any(x["look"] == data["look"].upper() for x in self.steered[0]):
                data = dict(look=data["look"].upper())
            write("done\n" if data.get("so_far") else data["look"] + "\ndone\n")
        names, whole = "abcdefgh", set()
        def during(kw, sent):       # every question begins with a half, which is the lost one's to take
            if kw["during"] not in whole:
                whole.add(kw["during"])
                return dict(look=kw["during"].upper(), live=True, final=True, continues=kw["during"])
        sent, asked, told = self.two([well, broken], iter([dict(look=x, live=True, so_far=True) for x in names]), during)
        self.assertEqual(sent, list(names.upper()))

    def stepping_back(self, says, peeks, talk):
        """An answer that builds something, then sees how it came out. talk: seconds of voice left after each piece."""
        asked, drawn, clock = [], [], {"until": 0}
        def request(name, body=None, **kw):
            if name == "draw":
                drawn.append((kw["look"], body))
                if body.get("say"):
                    clock["until"] = time.monotonic() + talk
                return {"ok": True, "silence_in_s": max(0, clock["until"] - time.monotonic())}
            if name == "peek":
                return dict(peeks.pop(0)) if peeks else {"none": True}
            time.sleep(.01)
            return {"none": True} if "during" in kw else next(looks, {"stop": True})
        looks = iter([dict(look="a", live=True, final=True)])
        def turn(text, schema, delta, **kw):
            asked.append(json.loads(text))
            delta(says.pop(0) + "\ndone\n")
        session = Mock(searches=[])
        session.turn.side_effect = turn
        with patch.object(self.w, "request", request), patch.object(self.w, "opening", lambda data: []), ThreadPoolExecutor(1) as self.w.runner:
            self.w.converse([Mind(self.w, session)], {}, 0)
        return asked, drawn

    MOON = '{"items":[{"type":"model","name":"earth","parts":[]},{"type":"model","name":"moon","parts":[]}]}'

    def test_it_sees_how_its_drawing_came_out_and_mends_it_under_the_voice(self):
        view = dict(look="p1", your_drawing_is_showing=True, in_room=[dict(name="earth")], view_deg=dict(yaw=[-36, 36], pitch=[-40, 4]))
        asked, drawn = self.stepping_back([self.MOON + "\nHere it is.", '{"act":{"name":"earth","to":[-0.2,0,0]}}', ""],
                                          [view, dict(view, look="p2")], 2.6)
        self.assertEqual(asked[1]["how_it_came_out"]["still_to_come"], ["moon"])
        self.assertEqual(asked[1]["how_it_came_out"]["view_deg"]["pitch"], [-40, 4])
        mend = next((look, body) for look, body in drawn if body.get("act"))
        self.assertEqual((mend[0], mend[1]["now"]), ("p1", True))
        self.assertEqual(len(asked), 2)     # once is enough: after that a peek is theirs to take

    def test_a_mark_or_a_word_is_not_stepped_back_from(self):
        asked, drawn = self.stepping_back(['{"items":[{"type":"arrow","to":[0.2,0.3]}]}\nThere.'], [dict(look="p1", your_drawing_is_showing=True)], 0)
        self.assertEqual(len(asked), 1)

    def test_nothing_to_see_ends_the_answer_as_before(self):
        asked, drawn = self.stepping_back([self.MOON], [{"none": True}], 0)
        self.assertEqual(len(asked), 1)
        self.assertTrue(drawn[-1][1].get("skip"))

    def test_a_question_survives_the_copy_that_had_it_whole(self):
        whole, lost = iter([dict(look="b", live=True, final=True, continues="a")]), threading.Event()
        def fails(data, write, dropped):
            lost.set()
            raise codex.AgentError("gone")
        def half(data, write, dropped):
            if data.get("so_far"):
                self.assertTrue(lost.wait(3))
                time.sleep(.1)      # and has nothing to say to half of it
            else:
                write("Here it is.\ndone\n")
        sent, asked, told = self.two([fails, half], iter([dict(look="a", live=True, so_far=True)]),
                                     lambda kw, sent: next(whole, None) if kw["settled"] else None)
        self.assertEqual(sent, ["Here it is."])

    def test_silence_is_an_answer_even_while_a_look_up_is_out(self):
        found = threading.Event()
        def lookup(q, session):
            found.wait(2)
            return dict(answer="12", sources=[])
        def one(data, write, dropped):
            if data.get("said") == "ask":
                self.w.tool(self.w.minds[0], "look_up", {"q": "how many"})
                write("Some.\n")
        def other(data, write, dropped):
            self.fail("nobody else should speak")
        began = time.monotonic()
        def during(kw, sent):
            if time.monotonic() > began + .4:
                found.set()
        self.w.finder = None
        with patch("astra.web_notes.lookup", lookup):
            sent, asked, told = self.two([one, other], iter([dict(look="a", said="ask", live=True, final=True)]), during)
        self.assertEqual(sent, ["Some."])
        self.assertEqual(asked[0][-1]["found"][0]["answer"], "12")

    def test_a_break_reaches_a_copy_that_is_busy_with_a_picture(self):
        s, sent = codex._Session(on_tool=lambda name, args: (s.drop("k"), ({"success": True}, [{"type": "image"}]))[1]), []
        s.thread, s.events, s.in_turn, s.turn_key, s.active = "t", queue.Queue(), True, "k", "one"
        s.end = time.monotonic() + 2
        def send(message):
            sent.append(message.get("method") or "result")
            if message.get("method") == "turn/steer":
                s.events.put(dict(id=message["id"], result=dict(turnId="one")))
            if message.get("method") is None:
                s.events.put(dict(method="turn/completed"))
        s._send = send
        s.events.put(dict(id="x", method="item/tool/call", params=dict(threadId="t", turnId="one", tool="peek")))
        s._event("one")
        self.assertIn("turn/interrupt", sent)

    def test_the_other_copy_hears_what_was_said(self):
        def one(data, write, dropped):
            write("Hello.\ndone\n")
        def other(data, write, dropped):
            write("And again.\ndone\n")
        sent, asked, told = self.two([one, other], iter([dict(look="a", live=True, final=True), dict(look="b", live=True, so_far=True)]), lambda kw, sent: None)
        self.assertIn(("assistant", "Hello."), told[1])

    def test_one_bad_turn_does_not_end_the_company(self):
        for spoken in (False, True):
            with self.subTest(spoken=spoken):
                asked, sent, looks = [], [], iter([dict(look="a", live=True, final=True), dict(look="b", live=True, final=True)])
                def request(name, body=None, **kw):
                    if name == "draw":
                        sent.append((kw["look"], body.get("say")))
                        return {"ok": True}
                    return {"none": True} if "during" in kw else next(looks)
                def turn(text, schema, delta, **kw):
                    asked.append(json.loads(text)["look"])
                    if len(asked) == 1:
                        if spoken:
                            delta("Well.\n")
                        raise codex.TurnFailed("no reply")
                    delta("Here.\n")
                session = Mock(searches=[])
                session.turn.side_effect = turn
                self.w.count = 0
                with patch.object(self.w, "request", request):
                    self.w.converse([Mind(self.w, session)], {}, 2)
                self.assertEqual(asked, ["a", "b"] if spoken else ["a", "a", "b"])
                session.prepare.assert_called_once()

    def test_the_next_question_survives_the_turn_it_ended(self):
        # b was already in hand when a's turn died, and a had spoken.
        asked, sent, polls = [], [], iter([dict(look="a", live=True, final=True)])
        taken = threading.Event()
        def request(name, body=None, **kw):
            if name == "draw":
                sent.append((kw["look"], body.get("say")))
                return {"ok": True}
            if "during" in kw:
                if kw["during"] == "a" and not taken.is_set():
                    taken.set()
                    return dict(look="b", live=True, final=True)
                return {"none": True}
            return next(polls, {"stop": True})
        def turn(text, schema, delta, **kw):
            asked.append(json.loads(text)["look"])
            if asked[-1] == "a":
                delta("A vent.\n")
                taken.wait(2)
                time.sleep(.1)
                raise codex.TurnFailed("no reply")
            delta("Here.\n")
        session = Mock(searches=[])
        session.turn.side_effect = turn
        session.steer.side_effect = codex.AgentError("gone")
        with patch.object(self.w, "request", request):
            self.w.converse([Mind(self.w, session)], {}, 0)
        self.assertEqual(asked, ["a", "b"])
        self.assertEqual(sent, [("a", "A vent."), ("a", None), ("b", "Here."), ("b", None)])

    def test_a_question_that_cannot_be_answered_is_let_go_and_the_next_is_taken(self):
        asked, looks = [], iter([dict(look="a", live=True, final=True), dict(look="b", live=True, final=True)])
        def request(name, body=None, **kw):
            return {"ok": True} if name == "draw" else {"none": True} if "during" in kw else next(looks, {"stop": True})
        def turn(text, schema, delta, **kw):
            asked.append(json.loads(text)["look"])
            if asked[-1] == "a":
                raise codex.TurnFailed("no reply")
            delta("Here.\n")
        session = Mock(searches=[])
        session.turn.side_effect = turn
        with patch.object(self.w, "request", request):
            self.w.converse([Mind(self.w, session)], {}, 0)
        self.assertEqual(asked, ["a", "a", "b"])
        self.assertEqual(session.prepare.call_count, 2)

    def test_words_that_were_not_for_it_give_the_voice_back_at_once(self):
        # It is interrupted, lets the words pass, and goes on drawing. The voice does not wait for the end of that.
        sent, asked, let_go = [], threading.Event(), threading.Event()
        looks = iter([dict(look="a", live=True, final=True)])
        def request(name, body=None, **kw):
            if name == "draw":
                sent.append((kw["look"], body.get("say") or ("skip and more" if body.get("more") else "skip")))
                return {"ok": True}
            if "during" in kw:
                if not asked.is_set():
                    asked.set()
                    return dict(look="b", live=True, final=True, reply_on_hold=dict(heard_up_to="A", not_yet_heard=["pipe."]))
                return {"none": True}
            return next(looks, {"stop": True})
        def turn(text, schema, delta, **kw):
            delta("A pipe.\n")
            self.assertTrue(let_go.wait(2))
            delta('{"skip":true}\nIt goes up.\ndone\n')
        def steer(text, **kw):
            self.assertIn("pipe.", text)
            kw["accepted"]()
            let_go.set()
            return True
        session = Mock(searches=[])
        session.turn.side_effect, session.steer.side_effect = turn, steer
        with patch.object(self.w, "request", request):
            self.w.converse([Mind(self.w, session)], {}, 0)
        self.assertEqual(sent, [("a", "A pipe."), ("b", "skip and more"), ("b", "It goes up."), ("b", "skip")])

    def test_only_a_copy_that_heard_it_all_can_let_it_pass(self):
        # One knows the first half and thinks it was not meant for it. The other has the whole question.
        whole, passed = threading.Event(), threading.Event()
        last = iter([dict(look="b", live=True, final=True, continues="a")])
        def half(data, write, dropped):
            if data["look"] == "a":
                self.assertTrue(whole.wait(3))
                write('{"skip":true}\n')
                passed.set()
        def full(data, write, dropped):
            whole.set()
            self.assertTrue(passed.wait(3))
            write("The real answer.\ndone\n")
        sent, _, _ = self.two([full, half], iter([dict(look="a", live=True, so_far=True)]), lambda kw, sent: next(last, None))
        self.assertEqual(sent, ["The real answer."])
        self.assertFalse(any(piece.get("skip") and piece.get("more") for _, piece in self.draws))

    def test_when_the_one_that_heard_it_all_lets_it_pass_the_other_is_quiet(self):
        whole, passed, ended = threading.Event(), threading.Event(), threading.Event()
        last = iter([dict(look="b", live=True, final=True, continues="a")])
        def half(data, write, dropped):
            if data["look"] == "a":
                self.assertTrue(passed.wait(3))
                write("An answer to half of it.\n")
                ended.set()
        def full(data, write, dropped):
            write('{"skip":true}\n')
            passed.set()
            self.assertTrue(ended.wait(3))
            write("done\n")
        sent, _, _ = self.two([full, half], iter([dict(look="a", live=True, so_far=True)]), lambda kw, sent: next(last, None))
        self.assertEqual(sent, [])

    def test_an_answer_cut_off_by_the_server_going_is_a_lost_connection(self):
        class Cut:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): raise IncompleteRead(b"{")
        with patch("astra.urlopen", return_value=Cut()), self.assertRaises(ConnectionError):
            self.w.request("next")

    def test_a_page_that_knew_the_server_before_it_was_restarted_misses_nothing(self):
        req = self.server()
        req("draw", {"say": "Hello.", "voice": False})
        run = req("feed", since=0)["run"]
        self.assertEqual(len(req("feed", since=1, run="earlier")["cmds"]), 1)
        self.assertEqual(len(req("feed", since=0, run=run)["cmds"]), 1)

    def test_a_long_drawing_after_words_it_let_pass_is_not_taken_for_silence(self):
        calls = iter([dict(look="b", live=True, final=True)])
        def first(data, write, dropped):
            write("A pipe.\n")
            while not self.steered[0]:
                time.sleep(.01)
            write('{"skip":true}\n')
            self.assertFalse(dropped.wait(.6))
            write("It goes up.\ndone\n")
        def other(data, write, dropped):
            write("done\n")
        with patch("astra.STUCK", .2):
            sent, _, _ = self.two([first, other], iter([dict(look="a", live=True, final=True)]),
                                  lambda kw, sent: next(calls, None) if sent else None)
        self.assertEqual(sent, ["A pipe.", "It goes up."])

    def test_a_server_that_goes_in_the_middle_of_an_answer_does_not_end_it(self):
        gone = []
        def during(kw, sent):
            if sent and not gone:
                gone.append(1)
                raise ConnectionRefusedError("refused")
        def turn(data, write, dropped):
            write("One.\n" if data["look"] == "a" else "Two.\n")
            dropped.wait(.3)
            write("done\n")
        sent, _, _ = self.two([turn, turn], iter([dict(look=name, live=True, final=True) for name in "ab"]), during)
        self.assertEqual((sent, gone), (["One.", "Two."], [1]))

    def test_a_server_begun_again_finds_its_watcher_still_there(self):
        polls = iter([OSError("refused"), OSError("refused"), dict(look="a", live=True, final=True)])
        def request(name, body=None, **kw):
            if name == "draw":
                return {"ok": True}
            reply = {"none": True} if "during" in kw else next(polls, {"stop": True})
            if isinstance(reply, OSError):
                raise reply
            return reply
        session = Mock(searches=[])
        session.turn.side_effect = lambda text, schema, delta, **kw: delta("Here.\n")
        with patch.object(self.w, "request", request), patch.object(astra.time, "sleep"):
            self.assertEqual(self.w.converse([Mind(self.w, session)], {}, 0), 1)

    def test_what_the_room_left_out_comes_back_to_be_mended(self):
        turns = []
        def request(name, body=None, **kw):
            return {"warnings": ['unknown item type "tree"; it was left out']} if name == "draw" and body.get("items") else {"ok": True} if name == "draw" else {"none": True} if "during" in kw else dict(look="a", live=True, final=True)
        def turn(text, schema, delta, **kw):
            turns.append(json.loads(text))
            delta('{"type":"tree"}\nA tree.\n' if len(turns) == 1 else "done\n")
        session = Mock(searches=[])
        session.turn.side_effect = turn
        with patch.object(self.w, "request", request):
            self.w.converse([Mind(self.w, session)], {}, 1)
        self.assertEqual(len(turns), 2)
        self.assertIn("tree", turns[1]["not_drawn"][0])

    def test_what_was_never_heard_reaches_the_watcher(self):
        req = self.server()
        for live in (False, True):
            look = req("look", dict(jpeg="/9j/2Q==", live=live, test=True, said="and?", never_heard=["It is a mango."]))["look"]
            self.assertEqual(req("next", who="Astra", wait=0)["never_heard"], ["It is a mango."], look)

    def test_a_line_that_could_not_be_drawn_comes_back_once(self):
        turns = []
        def request(name, body=None, **kw):
            return {"ok": True} if name == "draw" else {"none": True} if "during" in kw else dict(look="a", live=True, final=True)
        def turn(text, schema, delta, **kw):
            turns.append(json.loads(text))
            delta('{"type":"model","parts":[\nA car.\n')
        session = Mock(searches=[])
        session.turn.side_effect = turn
        with patch.object(self.w, "request", request):
            self.w.converse([Mind(self.w, session)], {}, 1)
        self.assertEqual(len(turns), 2)
        self.assertIn("model", turns[1]["not_drawn"][0])

    def test_a_limit_still_waits_for_what_was_promised(self):
        turns = []
        def lookup(q, session):
            time.sleep(.2)
            return dict(answer="Yes.", sources=[])
        def request(name, body=None, **kw):
            return {"ok": True} if name == "draw" else dict(look="a", live=True, final=True)
        def turn(text, schema, delta, **kw):
            turns.append(json.loads(text))
            if len(turns) == 1:
                delta("Checking.\n")
                self.w.call("look_up", {"q": "x"})
        session = Mock(searches=[])
        session.turn.side_effect = turn
        with ThreadPoolExecutor(1) as self.w.runner, patch.object(self.w, "request", request), patch("astra.web_notes.lookup", lookup):
            self.w.finder = None
            self.assertEqual(self.w.converse([Mind(self.w, session)], {}, 1), 1)
        self.assertEqual(turns[1]["found"][0]["answer"], "Yes.")

    def test_a_new_question_begins_in_silence(self):
        self.w.accept(dict(look="a", live=True))
        self.w.quiet_at = time.monotonic() + 20
        self.w.accept(dict(look="b", live=True, why="glance"))
        self.assertGreater(self.w.silence(), 15)
        self.w.accept(dict(look="c", live=True, why="heard"))
        self.assertEqual(self.w.silence(), 0)

    def test_a_steer_during_a_picture_does_not_lose_the_picture(self):
        s = codex._Session.__new__(codex._Session)
        s.serial, replies = 4, iter([None, dict(id=5, result="kept")])
        s._send = lambda message: None
        def event(turn_id=None):
            got = next(replies)
            if got is None:         # a question was handed over meanwhile
                s.serial += 1
                return {}
            return got
        s._event = event
        self.assertEqual(s._request("turn/steer", {}), "kept")

    def test_a_loose_number_and_a_wrapped_list_are_still_drawings(self):
        sent, lost = [], []
        lines = Lines(sent.append, lost.append)
        lines.feed('{"type":"circle","at":[.5,-.3]}\n{"type":"stroke","pts":[\n[0.1,0.2],\n[.3,0.4]\n]}\n60 hertz.\n')
        self.assertEqual(lost, [])
        self.assertEqual(sent[0]["items"][0]["at"], [.5, -.3])
        self.assertEqual(sent[1]["items"][0]["pts"], [[.1, .2], [.3, .4]])
        self.assertEqual([p.get("say") for p in sent], [None, None, "60 hertz."])

    def test_a_refused_line_from_the_shell_does_not_stop_the_rest(self):
        req = self.server()
        look = req("look", dict(why="ask", live=True, test=True, said="this", jpeg="/9j/2Q==", size=[800, 400]))["look"]
        req("next", who="A", stream=1, wait=0)
        done = subprocess.run([sys.executable, str(ROOT / "tools" / "lines.py"), look], text=True, capture_output=True,
                              env={**__import__("os").environ, "TELE_PORT": str(self.port)},
                              input='One.\n{"scene":"no such scene"}\n{"type":"circle","at":[0.5,0.5],"depth":0.8}\n{"type":"circle","at":[0.6,0.5]}\nTwo.\ndone\n')
        self.assertEqual(done.returncode, 0, done.stderr)
        cmds = req("feed", since=0)["cmds"]
        self.assertEqual([c["say"] for c in cmds if c.get("say")], ["One.", "Two."])
        self.assertEqual([c["depth"] for c in cmds if c.get("items")], [.8, .8])
        self.assertTrue(cmds[-1]["skip"])

    def test_a_voice_has_its_address_before_it_exists(self):
        req = self.server()
        look = req("look", dict(why="ask", live=True, test=True, said="how far", jpeg="/9j/2Q==", size=[800, 400]))["look"]
        req("next", who="Astra", stream=1, wait=0)
        req("draw", dict(say="A long way.", more=True), look=look)
        cmd = next(c for c in req("feed", since=0)["cmds"] if c.get("say"))
        self.assertTrue(cmd["voice"].startswith("audio/"))
        (self.root / "audio" / "kept.mp3").write_bytes(b"ID3 a voice")
        with urlopen(f"http://127.0.0.1:{self.port}/audio/kept", timeout=20) as r:
            self.assertEqual(r.read(3), b"ID3")
        with self.assertRaises(HTTPError):      # none can be made: said at once, for the page to speak it
            urlopen(f"http://127.0.0.1:{self.port}/audio/nobody", timeout=20)

        with patch.object(sys, "argv", ["server.py"]), patch.object(sys, "path", [str(ROOT), *sys.path]):
            import server
        for made in ("audio/late.mp3", None):
            def speak(*args, **kw):
                time.sleep(.2)
                return made
            server.COMING["late"] = None
            with patch.object(server, "speak", speak), ThreadPoolExecutor(1) as voice:
                began = time.monotonic()
                voice.submit(server.speak_later, "A long way.", "late", True)
                self.assertEqual(server.audio_at("late") or None, made)
                self.assertGreater(time.monotonic() - began, .15)

    def test_what_was_begun_at_a_breath_is_still_waiting(self):
        req = self.server()
        poll = dict(who="Astra", stream=1, wait=0)
        root = self.words(req, "how does this", 1)["look"]
        req("next", **poll)
        req("draw", dict(at_pause=True, say="Ah, the fridge.", more=True), look=root)
        breath = self.words(req, "how does this", 2, root, True, dip=True)["look"]
        self.assertEqual(req("next", **poll)["sent_so_far"]["lines"], ["Ah, the fridge."])
        req("draw", dict(say="It moves heat out the back.", more=True), look=breath)
        self.words(req, "how does this keep cold", 3, root)
        waiting = "Ah, the fridge. It moves heat out the back."
        self.assertEqual(req("next", **poll)["sent_so_far"], dict(lines=[], drew=False, at_pause=waiting))
        self.words(req, "how does this keep cold in summer", 4, root, True)
        self.assertEqual(req("next", **poll)["sent_so_far"]["lines"], ["Ah, the fridge.", "It moves heat out the back."])

    def test_a_first_word_cut_short_by_a_breath_is_told_as_waiting_too(self):
        req = self.server()
        poll = dict(who="Astra", stream=1, wait=0)
        root = self.words(req, "what's", 1, None, True, dip=True)["look"]
        self.assertNotIn("breath", req("next", **poll))
        req("draw", dict(say="A kettle.", more=True), look=root)
        self.words(req, "what's that thing doing", 2, root)
        self.assertEqual(req("next", **poll)["sent_so_far"], dict(lines=[], drew=False, at_pause="A kettle."))

    def two_hear(self, final):
        """A is thinking about the beginning of a sentence when B is given more of it."""
        req = self.server()
        root = self.words(req, "what is", 1)["look"]
        self.assertEqual(req("next", who="A", stream=1, wait=0)["look"], root)
        later = self.words(req, "what is that", 2, root, final)["look"]
        self.assertEqual(req("next", who="B", stream=1, wait=0)["look"], later)
        return req, root, later, lambda: [c["say"] for c in req("feed", since=0)["cmds"] if c.get("say")]

    def test_two_watchers_never_answer_one_sentence_together(self):
        for final in (False, True):         # the first to write has the floor, however much of it he had heard
            with self.subTest(final=final):
                req, root, later, said = self.two_hear(final)
                self.assertTrue(req("draw", dict(say="B says.", more=True), look=later)["ok"])
                self.assertTrue(req("draw", dict(say="A says.", more=True), look=root).get("superseded"))
                self.assertEqual(said(), ["B says."])
        req, root, later, said = self.two_hear(True)        # once they have finished it is his who heard all of it
        self.assertTrue(req("draw", dict(say="A says.", more=True), look=root).get("superseded"))
        self.assertFalse(req("draw", dict(say="B says.", more=True), look=later).get("superseded"))
        self.assertEqual(said(), ["B says."])

    def test_until_the_pause_a_watcher_who_has_heard_more_may_open_instead(self):
        req, root, later, said = self.two_hear(False)
        req("draw", dict(say="A says.", more=True), look=root)
        self.assertTrue(req("feed", since=0)["cmds"][-1]["at_pause"])       # not over the speaker
        self.assertFalse(req("draw", dict(say="B says.", more=True), look=later).get("superseded"))
        self.assertTrue(req("draw", dict(say="A again.", more=True), look=root).get("superseded"))
        req, root, later, said = self.two_hear(False)       # not over a drawing that is already up
        req("draw", dict(items=[dict(type="circle", at=[.5, .2])], more=True), look=root)
        self.assertTrue(req("draw", dict(say="B says.", more=True), look=later).get("superseded"))

    def test_an_opening_that_is_being_heard_is_not_replaced(self):
        req, root, later, said = self.two_hear(False)       # though the end of the question is still on its way up
        req("draw", dict(say="A says.", more=True), look=root)
        req("look/said", dict(opened=root, answers=root))
        self.assertTrue(req("next", who="B", stream=1, wait=0, during=root)["ended"])
        self.assertTrue(req("draw", dict(say="B says.", more=True), look=later).get("superseded"))
        self.assertEqual(said(), ["A says."])

    def test_no_other_copy_of_one_watcher_speaks_beside_it_either(self):
        req = self.server()
        root = self.words(req, "what is", 1)["look"]
        later = self.words(req, "what is that", 2, root, False)["look"]
        self.assertEqual(req("next", who="A", stream=1, wait=0)["look"], later)
        req("draw", dict(say="Now this.", now=True, more=True), look=later)
        more = self.words(req, "what is that thing", 3, root, False)["look"]
        req("next", who="A", stream=1, wait=0)
        req("look/said", dict(opened=root, answers=later))
        refused = req("draw", dict(say="Too late.", more=True), look=more)
        self.assertTrue(refused["superseded"] and refused["opened"])
        late = self.words(req, "what is that thing there", 4, root, False)["look"]      # slow on its way up
        req("next", who="A", stream=1, wait=0)
        self.assertTrue(req("draw", dict(say="Too late.", more=True), look=late).get("opened"))
        self.assertFalse(req("draw", dict(say="And so.", more=True), look=later).get("superseded"))

    def test_picking_up_more_of_a_question_does_not_stop_a_drawing(self):
        req, root, later, said = self.two_hear(False)
        shape = lambda: req("draw", dict(items=[dict(type="circle", at=[.5, .2])], more=True), look=root)
        shape()
        more = self.words(req, "what is that thing", 3, root, False)["look"]
        self.assertEqual(req("next", who="B", stream=1, wait=0)["look"], more)
        self.assertFalse(shape().get("superseded"))

    def test_letting_it_pass_leaves_the_floor_to_the_other(self):
        req, root, later, said = self.two_hear(True)
        req("draw", dict(skip=True), look=root)
        self.assertFalse(req("draw", dict(say="B says.", more=True), look=later).get("superseded"))
        self.assertEqual(said(), ["B says."])

    def test_an_answer_waiting_its_turn_stays_the_watchers(self):
        req = self.server()
        shot = dict(why="ask", live=True, test=True, jpeg="/9j/2Q==", size=[800, 400])
        first = req("look", dict(shot, said="this"))["look"]
        req("next", who="Astra", stream=1, wait=0)
        req("draw", dict(say="One.", more=True), look=first)
        second = req("look", dict(shot, said="and that", behind=first))["look"]
        self.assertEqual(req("next", who="Astra", stream=1, wait=0)["look"], second)
        req("draw", dict(say="Two.", more=True), look=second)
        req("draw", dict(skip=True), look=second)
        self.assertNotIn("superseded", req("draw", dict(say="And more.", more=True), look=second))

    def test_a_clearer_picture_comes_with_the_next_tool(self):
        w = self.w
        (self.root / "looks").mkdir()
        clear = self.root / "looks" / "a.clear.jpg"
        clear.write_bytes(b"\xff\xd8\xff\xd9")
        w.accept({"look": "a", "live": True})
        w.request = Mock(return_value={"ok": True, "clearer_picture": str(clear)})
        w.write({"say": "Look."})
        w.request = Mock(return_value={"none": True})
        reply, photos = w.call("peek", {})
        self.assertEqual(len(photos), 1)
        self.assertNotIn(str(clear), json.dumps(reply))
        self.assertIn("clearer_picture", reply["contentItems"][0]["text"])

    def test_a_look_through_their_eyes_keeps_to_its_question_when_pinched_for(self):
        w = self.w
        w.accept({"look": "a", "why": "ask"})
        w.unseen, w.request = True, Mock(return_value={"look": "peeked", "your_drawing_is_showing": True})
        self.assertIn("how_it_came_out", w.step_back(Mock())[0])
        w.view, w.request = "peeked", Mock(return_value={"ok": True})
        w.write({"act": {"name": "earth"}})
        self.assertEqual(w.request.call_args.kwargs, {"look": "peeked", "answer_to": "a"})
        w.accept({"look": "b", "why": "ask", "behind": {"of": "a"}})
        w.unseen = True
        self.assertEqual(w.step_back(Mock()), ({}, []))        # it is not on show yet

    def test_a_tool_the_room_refuses_does_not_end_the_watcher(self):
        w = self.w
        w.accept({"look": "a", "live": True})
        w.request = Mock(side_effect=HTTPError("u", 400, "no such picture", {}, None))
        self.assertFalse(w.call("picture", {"q": "?"})[0]["success"])

    def test_a_fresh_view_is_where_the_next_line_is_drawn(self):
        w = self.w
        w.accept({"look": "a", "live": True})
        w.request = Mock(return_value={"look": "peeked"})
        w.handle("peek", {})
        w.request = Mock(return_value={"ok": True})
        Lines(w.write, w.not_drawn).feed('{"type":"circle","at":[0.2,0.3]}\n{"type":"circle","at":[0.2,0.3],"look":"a"}\n')
        self.assertEqual([c.kwargs for c in w.request.call_args_list], [{"look": "peeked", "answer_to": "a"}, {"look": "a"}])

    def test_the_worked_examples_are_in_the_brief_and_pass_the_server(self):
        import re
        with patch.object(sys, "argv", ["server.py"]), patch.object(sys, "path", [str(ROOT), *sys.path]):
            import server
        text = (ROOT / "EXAMPLES.md").read_text(encoding="utf-8")
        self.assertIn(text, brief())
        blocks = re.findall(r"```\n(.*?)```", text, re.S)
        self.assertTrue(blocks)
        for block in blocks:
            sent, lost = [], []
            lines = Lines(sent.append, lost.append)
            lines.feed(block)
            lines.end()
            self.assertEqual(lost, [])
            self.assertTrue(any(p.get("say") for p in sent) and len(sent) > 1)
            for piece in sent:
                self.assertEqual(server.prepare(dict(piece), .5625), [], piece)

    def test_everything_the_model_writes_is_heard_across_its_tool_calls(self):
        s = codex._Session(aloud=True, on_tool=Mock())
        s.thread, s.model, s.tier, s.directory = "t", "m", "fast", Mock()
        s._send, s.end = Mock(), time.monotonic() + 9
        message = lambda id, text, phase: [
            dict(method="item/started", params=dict(threadId="t", item=dict(type="agentMessage", id=id, text="", phase=phase))),
            dict(method="item/agentMessage/delta", params=dict(threadId="t", itemId=id, delta=text[:4])),
            dict(method="item/completed", params=dict(threadId="t", item=dict(type="agentMessage", id=id, text=text, phase=phase)))]
        tool = [dict(method="item/" + m, params=dict(threadId="t", item=dict(type="dynamicToolCall", id="z"))) for m in ("started", "completed")]
        events = [dict(method="turn/started", params=dict(threadId="t", turn=dict(id="u"))),
                  *message("a", "It's a vent.", "commentary"), *tool, *message("b", "See?\ndone", "final_answer"),
                  dict(method="turn/completed", params=dict(threadId="t", turn=dict(id="u", status="completed")))]
        s._event = Mock(side_effect=events)
        heard = []
        s.turn("{}", None, heard.append, on_reset=Mock())
        self.assertEqual("".join(heard), "It's a vent.\nSee?\ndone\n")

        cut, late = message("a", "A soundbar tricks", ""), message("b", "Mango.", "")
        s._event = Mock(side_effect=[events[0], *cut[:2], *late, cut[2], late[2], events[-1]])
        heard.clear()       # a message cut off by news is dropped, and its late ending is not heard
        s.turn("{}", None, heard.append, on_reset=lambda: heard.append("|"))
        self.assertEqual("".join(heard), "A so|Mango.\n")

    def test_live_words_watcher_leaves_untranscribed_sound_for_astra(self):
        req = self.server()
        with ThreadPoolExecutor(2) as pool:
            text = pool.submit(req, "next", who="Shell", wait=5, stream=1)
            sound = pool.submit(req, "next", who="Astra", wait=5, stream=1, listen=1)
            try:
                for _ in range(100):
                    if req("state")["watcher_waiting"] == 2:
                        break
                    time.sleep(.01)
                self.assertEqual(req("state")["watcher_waiting"], 2)
                clip = dict(data="data:audio/webm;base64,QQ==", t0=0, t1=2.5)
                req("look", dict(why="heard", live=True, stream=True, so_far=True,
                                 test=True, jpeg="/9j/2Q==", audio=[clip], prefer="Shell"))
                self.assertEqual(sound.result()["media"]["audio"], [clip])
                self.assertFalse(text.done())
            finally:
                req("stop")

    def test_hands_free_audio_reaches_a_listener_without_transcription(self):
        req = self.server()
        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(req, "next", who="Astra", wait=4, listen=1)
            for _ in range(100):
                if req("state")["watcher_waiting"]:
                    break
                time.sleep(.01)
            self.assertTrue(req("hello")["direct"])
            i = req("look", dict(why="hearing", utter="sound", test=True, jpeg="/9j/2Q=="))["look"]
            clip = dict(data="data:audio/webm;base64,QQ==", t0=0, t1=1)
            self.assertEqual(req("look/said", dict(look=i, utter="sound", audio=[clip], spoke_s=2.4, quiet_s=.72, asked_while_you_spoke=True))["stt"], "native")
            got = future.result()
            self.assertEqual(got["media"]["audio"], [clip])
            self.assertTrue(got["live"])
            self.assertEqual((got["spoke_s"], got["quiet_s"], got["asked_while_you_spoke"]), (2.4, .72, True))
            self.assertNotIn("base64", (self.root / "looks" / (i + ".json")).read_text())
            # A second phrase while the watcher is busy must also reach it.
            req("look", dict(why="heard", live=True, test=True, jpeg="/9j/2Q==", audio=[clip]))
            self.assertEqual(req("next", who="Astra", wait=0, listen=1)["media"]["audio"], [clip])

    def test_live_pinch_then_spoken_acceptance_use_the_same_listener(self):
        req = self.server()
        clip = dict(data="data:audio/webm;base64,QQ==", t0=-1, t1=0)
        pinch = dict(why="ask", live=True, test=True, voice=False, jpeg="/9j/2Q==",
                     audio=[clip], pointing=[.4, .3], depth_m=1.8)
        with ThreadPoolExecutor(1) as pool:
            future = pool.submit(req, "next", who="Astra", wait=4, listen=1, stream=1)
            for _ in range(100):
                if req("state")["watcher_waiting"]:
                    break
                time.sleep(.01)
            self.assertEqual(req("look", pinch)["stt"], "native")
            received = future.result()
        self.assertTrue(received["live"])
        self.assertEqual(received["why"], "ask")
        self.assertNotIn("stream", received)
        self.assertEqual(received["pointing"][0], .4)
        self.assertEqual(received["depth_m"], 1.8)
        self.assertEqual(received["media"]["audio"], [clip])
        self.assertEqual(req("state")["mode"], "handsfree")
        offer = "What makes the chimney draw?"
        i = req("look", dict(why="hearing", utter="next", offer_showing=offer,
                             test=True, jpeg="/9j/2Q=="))["look"]
        req("look/said", dict(look=i, utter="next", audio=[clip]))
        reply = req("next", who="Astra", wait=0, listen=1)
        self.assertEqual(reply["offer_showing"], offer)
        self.assertNotIn("accepted_offer", reply)
        self.assertEqual(reply["media"]["audio"], [clip])

    def test_live_correction_in_flight_and_just_after_turn_end(self):
        # A rejected steer must get a normal turn, never vanish or draw twice.
        for accepted, first in ((True, "heard"), (False, "heard"), (True, "ask")):
            with self.subTest(accepted=accepted, first=first):
                started, resume = threading.Event(), threading.Event()
                session = Mock(searches=[])
                sent, turns = [], []
                def request(name, body=None, **options):
                    if name == "draw":
                        if not body.get("skip"):
                            sent.append((options["look"], body["say"]))
                        return {"ok": True}
                    if turns or options["wait"] == 1:
                        self.assertTrue(started.wait(2))
                        return dict(look="new", live=True, said="other one")
                    return dict(look="old", why=first, live=first == "heard", said="which one")
                def turn(text, schema, delta, **kw):
                    turns.append(json.loads(text)["look"])
                    if turns[-1] == "old":
                        delta('First\nbro')
                        started.set()
                        self.assertTrue(resume.wait(2))
                        if not accepted:
                            return
                        kw["on_reset"]()
                    delta('Second\n')
                def steer(text, **kw):
                    self.assertEqual(json.loads(text)["interrupt"], "old")
                    if accepted:
                        kw["accepted"]()
                    resume.set()
                    return accepted
                session.turn.side_effect = turn
                session.steer.side_effect = steer
                with patch.object(self.w, "request", request):
                    self.assertEqual(self.w.converse([Mind(self.w, session)], {}, 2), 2)
                self.assertEqual(sent, [("old", "First"), ("new", "Second")])
                self.assertEqual(turns, ["old"] if accepted else ["old", "new"])

    def test_the_end_of_the_writing_closes_the_wait(self):
        session = Mock(searches=[])
        session.turn.side_effect = lambda text, schema, delta, **kw: delta('Here.\n{"type":"model","parts":[')
        sent = []
        def request(name, body=None, **kw):
            if name == "next":
                return {"look":"pinch", "why":"ask"}
            sent.append((kw["look"], body))
            return {"ok":True}
        with patch.object(self.w, "request", request):
            self.w.converse([Mind(self.w, session)], {}, 1)
        # The cut-off drawing is handed back once, then the wait is closed.
        here = ("pinch", {"keep":True, "say":"Here.", "more":True})
        self.assertEqual(sent, [here, here, ("pinch", {"skip":True})])
        self.assertTrue(self.w.finished)

    def test_closed_watcher_cannot_take_the_next_question(self):
        req = self.server()
        with socket.create_connection(("127.0.0.1", self.port)) as client:
            client.sendall(b"GET /next?who=Gone&wait=40 HTTP/1.0\r\nHost: localhost\r\n\r\n")
            for _ in range(100):
                if "Gone" in req("state")["watchers_waiting"]:
                    break
                time.sleep(.01)
            else:
                self.fail("watcher didn't start")
        look = req("look", dict(test=True, voice=False, jpeg="/9j/2Q==", said="Again"))["look"]
        for _ in range(100):
            if "Gone" not in req("state")["watchers_waiting"]:
                break
            time.sleep(.01)
        self.assertEqual(req("next", who="Back", wait=.2).get("look"), look)

    def test_handoff(self):
        req = self.server()
        with ThreadPoolExecutor(2) as pool:
            claude = pool.submit(req, "next", who="Claude", wait=4)
            astra = pool.submit(req, "next", who="Astra", wait=4)
            for _ in range(100):
                names = req("state")["watchers_waiting"]
                if len(names) == 2:
                    break
                time.sleep(0.02)
            self.assertEqual(set(names), {"Claude", "Astra"})
            look = req("look", dict(test=True, voice=False, jpeg="/9j/2Q==", said="First"))["look"]
            for _ in range(100):
                if claude.done() or astra.done():
                    break
                time.sleep(0.02)
            first, other = (claude, astra) if claude.done() else (astra, claude)
            self.assertEqual(first.result()["look"], look)
            self.assertFalse(other.done())
            req("draw", dict(say="Watch the shadow."), look=look)
            req("look", dict(test=True, voice=False, jpeg="/9j/2Q==", said="Second"))
            earlier = other.result()["earlier"][-1]
            self.assertIn("shadow", earlier["said"])
            self.assertEqual(earlier["by"], "Claude" if first is claude else "Astra")
            both = [pool.submit(req, "next", who=n, wait=4) for n in names]
            for _ in range(100):
                if req("state")["watcher_waiting"] == 2:
                    break
                time.sleep(0.02)
            req("stop")
            self.assertTrue(all(w.result().get("stop") for w in both))
            self.assertTrue(req("next", who="New", wait=0)["none"])

    def test_what_was_drawn_is_remembered_as_well_as_what_was_said(self):
        req = self.server()
        shot = dict(jpeg="/9j/2Q==", voice=False, live=True)
        first = req("look", dict(shot, said="how does it work?"))["look"]
        req("next", who="Astra", wait=0)
        for piece in (dict(say="[warmly] Watch the shadow."), dict(style="chalk", items=[dict(type="model", name="sun")]), dict(items=[dict(type="circle", at=[.5, .2])])):
            req("draw", dict(piece, more=True), look=first)
        now = req("feed", since=0)["seq"]
        with ThreadPoolExecutor(1) as pool:         # and a mark on a fresher view belongs to the same answer
            peek = pool.submit(req, "peek", who="Astra")
            cmd, = req("feed", since=now)["cmds"]
            seen = req("look", dict(shot, why="peek", peek=cmd["id"]))["look"]
            self.assertEqual(peek.result()["look"], seen)
        req("draw", dict(items=[dict(type="arrow", to=[.5, .2])], more=True), look=seen, answer_to=first)
        req("draw", {"skip": True}, look=first)
        req("look", dict(shot, said="and that?"))
        asked = req("next", who="Astra", wait=0)
        earlier, = asked["earlier"]
        self.assertEqual((earlier["said"], earlier["drew"], earlier["style"], earlier["by"]), ("Watch the shadow.", ['model "sun"', "circle", "arrow"], "chalk", "Astra"))
        self.assertEqual(asked["told_before"], ["Watch the shadow."])
        for words in ("shadow", "the sun you drew"):
            past, = req("recall", q=words)["found"]
            self.assertEqual((past["he_asked"], past["drew"]), ("how does it work?", ['model "sun"', "circle", "arrow"]))

    def test_moment_is_single_use_and_can_be_cancelled(self):
        req = self.server()
        req("feed", w=1)  # open page, no watcher yet
        with ThreadPoolExecutor(1) as pool:
            review = pool.submit(req, "moment", secs=30, frames=9, sound=0)
            feed = req("feed", since=0)
            cmd, = feed["cmds"]
            self.assertEqual((cmd["type"], cmd["secs"], cmd["frames"], cmd["sound"]),
                             ("moment", 20, 6, False))
            reply = dict(id=cmd["id"], frames=[], audio=["ignored"], ended_ago=0,
                         file="/not/a/path", words="ignored")
            self.assertTrue(req("moment", reply)["ok"])
            self.assertEqual(review.result(), dict(frames=[], seconds=20, ended_ago=0))
            self.assertFalse(req("moment", reply)["ok"])
            self.assertEqual(req("feed", since=0, w=1)["cmds"], [])
            waiting = pool.submit(req, "moment", secs=7, ahead=1)
            record, = req("feed", since=feed["seq"])["cmds"]
            self.assertEqual(record["secs"], 4)
            req("stop")
            self.assertTrue(waiting.result(timeout=2)["none"])
            self.assertFalse(req("moment", dict(id=record["id"], movie="late"))["ok"])

    def test_follow_supplies_native_audio_and_keeps_the_latest_picture(self):
        req = self.server()
        self.w.request = req
        self.w.options = dict(who="Astra", stream=1, listen=1)
        req("next", wait=0, **self.w.options)
        def window(n, root=None):
            look = req("look", dict(why="hearing", utter=str(n), test=True,
                                     jpeg="/9j/2Q==", voice=False))["look"]
            clip = dict(data="data:audio/webm;base64,QQ==", t0=0, t1=n)
            response = req("look/said", dict(look=look, utter=str(n), stream=True, stream_seq=n,
                            continues=root, so_far=n<3, final=n==3, audio=[clip]))
            self.assertEqual(response["stt"], "native")
            return look

        first = window(1)
        self.w.accept(req("next", wait=0, **self.w.options))
        window(2, first)
        last = window(3, first)
        with patch.object(self.w, "lead_in", return_value=["sound"]) as lead:
            result, attachments = self.w.call("follow", {})
        self.assertEqual(lead.call_args.args[1]["audio"][0]["t1"], 3)
        self.assertEqual(attachments[-1], "sound")
        self.assertEqual((self.w.look,self.w.phrase,self.w.partial), (last,first,False))
        self.assertNotIn("base64", json.dumps(result))
        self.assertEqual(self.w.count, 1)
        self.assertFalse(req("state")["queued"])

    def test_direct_ask_uses_sound_only_for_opted_in_listener(self):
        req = self.server()
        clip = dict(data="data:audio/webm;base64,QQ==", t0=-1, t1=0)
        frame = dict(jpeg="data:image/jpeg;base64,/9j/2Q==", s=1)
        question = dict(test=True, voice=False, jpeg="/9j/2Q==", audio=[clip], lead_in=[frame])
        for native in (True, False):
            with ThreadPoolExecutor(1) as pool:
                watcher = pool.submit(req, "next", who="Astra", wait=5, senses=int(native))
                for _ in range(100):
                    if req("state")["watcher_waiting"]:
                        break
                    time.sleep(.02)
                answer = req("look", question)
                result = watcher.result()
            self.assertEqual(answer["stt"] == "native", native)
            if native:
                self.assertEqual(result["media"], dict(direct=True, audio=[clip], frames=[frame]))
            else:
                self.assertNotIn("media", result)
            saved = (self.root/"looks"/(answer["look"]+".json")).read_text()
            self.assertNotIn("base64", saved)
            req("draw", dict(say="Hello."), look=result["look"])

    def test_mixed_listeners_keep_the_written_question(self):
        req = self.server()
        with ThreadPoolExecutor(2) as pool:
            tasks = [pool.submit(req, "next", who=who, wait=4, senses=int(who == "Astra"))
                     for who in ("Claude", "Astra")]
            for _ in range(100):
                if req("state")["watcher_waiting"] == 2:
                    break
                time.sleep(.02)
            res = req("look", dict(test=True, voice=False, jpeg="/9j/2Q==", said="Which one?",
                                   audio=[dict(data="data:audio/webm;base64,QQ==", t0=-1, t1=0)]))
            for _ in range(100):
                if any(t.done() for t in tasks):
                    break
                time.sleep(.02)
            req("stop")
            look, = [t.result() for t in tasks if "look" in t.result()]
            self.assertEqual(look["look"], res["look"])
            self.assertEqual(look["said"], "Which one?")
            self.assertFalse(look.get("media", {}).get("direct"))
            self.assertNotEqual(res["stt"], "native")

    def test_inspect_part_of_a_movie_without_recording_twice(self):
        self.w.temp = self.root
        self.w.begin("first")
        self.w.request = Mock(return_value=dict(seconds=3, movie="data:video/webm;base64,QQ=="))
        with patch.object(moment, "read_media") as ff:
            self.w.call("moment", dict(ahead=True, secs=3, sound=False))
            reply, _ = self.w.call("moment", dict(replay_from=1.25, secs=.5, sound=False))
            data = json.loads(reply["contentItems"][0]["text"])
            self.assertEqual(data["movie_start_s"], 1.25)
            self.assertEqual(data["seconds"], .5)
            self.assertIn("trim=start=1.25", str(ff.call_args))
            self.w.request.assert_called_once()
            self.assertFalse(self.w.call("moment", dict(replay_from=5))[0]["success"])
            self.w.begin("second")
            result = self.w.handle("moment", dict(replay_from=1))
            self.assertTrue(result["none"])

    def test_moment_sound_preserves_timing_and_silence(self):
        # A chunk overlaps the start. Another comes after a gap.
        parts = [dict(raw=b"a", t0=-.25), dict(raw=b"b", t0=.75)]
        with patch.object(moment, "read_media", side_effect=lambda raw,*_: raw*moment.RATE):
            path = moment.listen(parts, 0, 1, self.root/"test.wav")
        with wave.open(str(path), "rb") as f:
            self.assertEqual(f.getnframes(), moment.RATE)
            self.assertEqual(f.readframes(moment.RATE), b"a"*8000 + bytes(16000) + b"b"*8000)

    def test_malformed_media_leaves_the_measured_picture(self):
        self.w.temp = self.root
        self.w.begin("test")
        self.w.can_hear = True
        data = dict(media=dict(audio=[None]))
        self.assertEqual(self.w.opening(data), [])
        self.assertIn("media_missing", data)
        self.w.request = Mock(return_value=dict(frames=[dict(s=0,jpeg="oops")]))
        self.assertFalse(self.w.call("moment", {})[0]["success"])
        self.assertFalse(self.w.call("moment", {"look":"unseen"})[0]["success"])

    def test_nothing_more_is_sent_once_they_have_moved_on(self):
        self.w.request = Mock(return_value={"superseded": True})
        self.w.begin("1212-0044")
        self.assertFalse(self.w.call("draw", {})[0]["success"])
        Lines(self.w.write, self.w.not_drawn).feed("Look here.\nAnd here.\n")
        self.w.close()
        self.w.request.assert_called_once()

    def test_crop_reaches_active_turn_as_an_image(self):
        (self.root / "looks").mkdir()
        crop = self.root / "looks" / "zoom.jpg"
        crop.write_bytes(b"\xff\xd8\xff\xd9")
        self.w.request = Mock(return_value={"picture": str(crop)})
        self.w.begin("1212-0002")
        s = codex._Session(on_tool=self.w.call)
        s.thread, s.in_turn, s.end = "thread", True, time.monotonic() + 1
        s.events, s._send = queue.Queue(), Mock()
        def ask(turn):
            s.events.put(dict(id=51, method="item/tool/call", params=dict(
                threadId="thread", turnId=turn, tool="zoom", arguments=dict(u=0.4, v=0.3))))
        ask("old")
        with self.assertRaises(codex.AgentError):
            s._event("current")
        ask("current")
        s.events.put(dict(id=1, result={"turnId": "current"}))
        s.events.put(dict(method="turn/completed"))
        s._event("current")
        steer, reply = [x.args[0] for x in s._send.call_args_list]
        self.assertEqual(steer["method"], "turn/steer")
        self.assertTrue(steer["params"]["input"][-1]["url"].startswith("data:image/jpeg;"))
        self.assertNotIn("base64", json.dumps(reply))
        with self.assertRaises(ValueError):
            images({"picture": str(ROOT / "elsewhere.jpg")}, self.root)



class LiveVoiceTests(unittest.TestCase):
    def setUp(self):
        from live_voice import Bridge, Voice
        self.bridge = Bridge()
        self.voice = self.bridge.current = Voice("call-0001")
        self.voice.answer = "answer"
        self.key = dict(call=self.voice.call, key=self.bridge.key)
        self.addCleanup(self.bridge.close)

    def test_transcripts_are_bounded_and_distinct_from_delegation(self):
        v = self.voice
        for role, text in [('user', 'Why?'), ('assistant', 'The'), ('assistant', ' rim'), ('user', 'Wait')]:
            v.observe("thread/realtime/transcript/delta", {"role":role, "delta":text})
        v.observe("thread/realtime/itemAdded", {"item":{"type":"delegation"}})
        ctx = v.context()
        self.assertEqual(ctx["recent"], [{"wearer":"Why?"}, {"voice":"The rim"}, {"wearer":"Wait"}])
        self.assertLess(ctx["requested_help_s_ago"], 1)
        v.observe("thread/realtime/transcript/delta", {"role":"user", "delta":"x"*1000})
        self.assertEqual(len(v.context()["recent"][-1]["wearer"]), 400)
        self.assertEqual(ctx["recent"][-1]["wearer"], "Wait")

    def test_stale_stop_and_expired_lease(self):
        self.assertFalse(self.bridge.handle(dict(self.key, op='stop', call='previous')))
        self.assertFalse(self.bridge.handle(dict(self.key, op='stop', key='other')))
        self.assertTrue(self.bridge.for_call(self.voice.call))
        self.voice.until = time.monotonic() - 1
        self.assertFalse(self.bridge.handle(dict(self.key, op='alive')))
        self.assertFalse(self.bridge.for_call(self.voice.call))

    def test_first_ink_then_label_never_repeat_voice_or_invent_a_mark(self):
        v = self.voice
        cmd = dict(seq=3, live_call=v.call, live_line="The rim is cracked.",
                   items=[dict(type="circle"), dict(type="label", text="hairline")])
        self.assertFalse(self.bridge.handle(dict(self.key, op="presented", key="wrong", step=-1, visible=[0]), cmd))
        v.presented(dict(cmd, live_call="previous"), -1, [0])
        self.assertTrue(v.pending.empty())
        v.presented(cmd, -1, [0])
        v.presented(cmd, -1, [0])
        v.presented(cmd, -1, [0, 1, 999], True)
        v.presented(cmd, -1, [0, 1], True)
        first = v.pending.get_nowait()
        self.assertEqual(first[0], "appendText")
        self.assertIn("circle", first[1])
        self.assertNotIn("hairline", first[1])
        self.assertEqual(v.pending.get_nowait(), ("appendSpeech", "The rim is cracked."))
        self.assertIn("hairline", v.pending.get_nowait()[1])
        self.assertTrue(v.pending.empty())

    def test_final_phrase_can_speak_even_after_its_first_frame_retires(self):
        # Real browser/server routes with just the external call replaced.
        import importlib.util
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "looks").mkdir()
            spec = importlib.util.spec_from_file_location("local_xr", shutil.copy(ROOT / "server.py", root))
            room = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(room)
            with patch.object(socket, "getfqdn", side_effect=AssertionError("XR must bind without DNS")):
                bound = room.LocalServer(("127.0.0.1", 0), room.H)
            with bound as server:
                runner = threading.Thread(target=server.serve_forever, daemon=True)
                runner.start()
                # The simulated call joins an already running server, as on the glasses.
                self.voice.until = time.monotonic() + 25
                room.voice_bridge = self.bridge
                req = Watcher(server.server_port, "Astra", root).request
                def ask(n, prior=None):
                    image = dict(why="hearing", utter=str(n), live=True, test=True, live_call=self.voice.call,
                                 jpeg="/9j/2Q==", size=[800,400])
                    look = req("look", image)["look"]
                    req("look/said", dict(look=look, utter=str(n), stream=True, stream_seq=n,
                                          said="a bowl", continues=prior, so_far=not prior, final=bool(prior)))
                    obs = req("next", who="Astra", wait=0, stream=1)
                    self.assertIn("live_voice", obs)
                    return obs["look"]
                try:
                    first = ask(1)
                    final = ask(2, first)
                    self.voice.observe("thread/realtime/transcript/delta", {"role":"assistant", "delta":"Look here."})
                    fresh = req("next", who="Astra", wait=0, stream=1, follow=first)
                    self.assertTrue(fresh["none"])
                    self.assertEqual(fresh["live_voice"]["recent"], [{"voice":"Look here."}])
                    req("draw", {"say":"It is blue.", "more":True}, look=final)
                    d = req("feed", since=0)["cmds"][0]
                    self.assertEqual(d["phrase"], first)
                    self.assertNotIn("say", d)
                    self.assertNotIn("voice_coming", d)
                    receipt = dict(self.key, op="presented", step=-1, visible=[], seq=d["seq"])
                    req("live-voice", receipt)
                    self.assertEqual(self.voice.pending.get_nowait(), ("appendSpeech","It is blue."))
                    req("draw", {"say":"Old answer."}, look=final)
                    newer = req("feed", since=d["ord"])["cmds"][0]
                    ask(3)
                    req("live-voice", dict(receipt, seq=newer["seq"]))
                    self.assertTrue(self.voice.pending.empty())
                finally:
                    server.shutdown()
                    runner.join(2)

    def test_step_order_and_quiet_observations(self):
        v = self.voice
        cmd = dict(seq=4, live_call=v.call, voice_context="The cup is blue.",
                   steps=[dict(live_line="Try tapping it."), dict(live_line="Hear that?")])
        for i in (0, 0, 1, 1):
            v.presented(cmd, i, [])
        self.assertEqual(v.pending.get_nowait()[0], "appendText")
        self.assertEqual(v.pending.get_nowait(), ("appendSpeech", "Try tapping it."))
        self.assertEqual(v.pending.get_nowait(), ("appendSpeech", "Hear that?"))
        self.assertTrue(v.pending.empty())


if __name__ == "__main__":
    unittest.main()
