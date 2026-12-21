"""Local AR queue and watcher protocol. No network service, camera or login needed."""
from concurrent.futures import ThreadPoolExecutor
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

import moment

from growing import Growing
from astra import ROOT, Watcher, brief, codex, first_sentence, images, opening_line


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
            self.w.stream_piece({"scene":"missing"})
            self.assertFalse(self.w.finished)
            seq = req("state")["seq"]
            self.w.stream_piece({"items":[{"type":"circle","at":[.5,.3]}]})
            self.assertTrue(self.w.finished)
            self.assertEqual(req("feed", since=seq)["cmds"][-1]["items"][0]["type"], "circle")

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

    def test_live_brief_includes_the_choices_available_to_the_wearer(self):
        manual = brief()
        for example in ("style_wish", "pointing_at", '"wait":"company"', "wield"):
            self.assertIn(example, manual, example)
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
        self.assertTrue(req("look/said", phrase)["ignored"])
        self.assertEqual(req("state")["looks"], 1)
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
        self.assertTrue(req("draw", {"say":"Missed."}, look=root)["superseded"])
        req("draw", dict(say="Higher.", more=True), look=mid)
        self.words(req, "if I put water in it, does the note go higher", 3, root, True)
        self.assertEqual(req("next", **poll)["sent_so_far"], dict(lines=["Higher."], drew=True))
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
        self.assertTrue(req("draw", dict(at_pause=True, say="Too late."), look=mid)["superseded"])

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
                req("draw", dict(at_pause=True, say="Late rewrite."), look=root)
                update = req("next", **poll)
                self.assertEqual(update["sent_so_far"],
                                 dict(lines=["239,000 miles.", "About thirty Earths."], drew=False))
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
                req("draw", dict(at_pause=not immediate, say="The small one."), look=root)
                self.words(req, "the big one, sorry the small one", 2, root, final=True)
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
        self.assertNotIn("try", second)
        self.assertTrue(req("draw", {"say":"A bow", "more":True}, look=changed)["ok"])
        both = req("feed", since=0)["cmds"]
        self.assertEqual([(x["phrase"], x["look"]) for x in both], [(root, root), (root, changed)])
        self.assertTrue(req("draw", {"say":"late"}, look=root)["superseded"])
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
        cmd = dict(look=new, piece={"erase":"sun", "more":True})
        reply = self.w.handle("draw", cmd)
        self.assertEqual(reply["he_has_moved"]["travel_mps"]["right"], 1.3)
        piece = req("feed", since=0)["cmds"][-1]
        self.assertEqual((piece["look"], piece["phrase"]), (new, root))
        self.assertTrue(piece["keep"])
        req("cancel", {}, look=root)
        self.assertTrue(req("look", view)["ignored"])
        self.assertTrue(self.w.handle("draw", cmd)["superseded"])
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
            self.w.lead_in(dict(stream=True, continues="a", spoke_s=4, quiet_s=.5),
                           dict(audio=[first, second, third]))
            self.assertEqual(listen.call_args.args[:3], ([second, third], 1.5, 3.5))
            self.w.lead_in(dict(why="heard", classic=True), dict(audio=[first, second]))
            self.assertEqual(listen.call_args.args[:3], ([first, second], 0, 3))
            self.w.lead_in(dict(why="ask"), dict(audio=[first, second]))
            self.assertEqual(listen.call_args.args[:3], ([first, second], -9, 12))

    def test_sound_overlap_uses_the_last_heard_window_even_after_a_gap(self):
        self.w.temp = str(self.root)
        self.w.can_hear = True
        media = {"audio": [{"t0": 0, "t1": 12}]}
        with patch.object(moment, "listen", return_value="audio.wav"), patch.object(self.w, "evidence", return_value=({"frame_seconds":[]}, [])):
            def play(**data):
                self.w.lead_in(data, media)
                return data["audio_duration_s"]
            self.assertEqual(play(stream=True, look="a", spoke_s=3), 12)
            self.assertEqual(play(stream=True, look="c", continues="a", spoke_s=10, quiet_s=.5), 9)
            self.assertEqual(play(stream=True, look="d", spoke_s=11), 12)

    def test_early_voice_survives_revisions_once_and_never_guesses_control_commands(self):
        w = self.w
        w.begin("one")
        w.request = Mock(return_value={"ok":True})
        for fragment in ('{"say":"no', '{"say":"no","skip":', '{"say":"no","wait":'):
            w.early_line(fragment)
        self.assertFalse(w.request.called)
        self.assertEqual(opening_line('[{"at_pause":true,"say":"One.","items":['),
                         {"say":"One.", "at_pause":True})
        partial = '[{"say":"A \\"bow\\".","items":['
        w.early_line(partial)
        w.begin("two", "one")
        w.early_line(partial)
        w.stream_piece({"say":'A "bow".', "items":[]})
        w.begin("three")
        w.early_line(partial)
        pieces = [(c.kwargs["look"], c.args[1].get("say")) for c in w.request.call_args_list]
        self.assertEqual(pieces, [("one",'A "bow".'), ("two",None), ("three",'A "bow".')])

    def test_first_sentence_is_voiced_while_the_line_is_still_being_written(self):
        self.assertIsNone(first_sentence('[{"say":"It pushes the air'))
        self.assertIsNone(first_sentence('[{"say":"It pushes the air.'))
        self.assertIsNone(first_sentence('[{"say":"In the U.S. people'))
        self.assertIsNone(first_sentence('[{"items":[],"say":"It pushes the air. Then'))
        self.assertEqual(first_sentence('[{"say":"It pushes the air. Then it'), {"say": "It pushes the air."})
        w = self.w
        w.begin("wrapped")
        w.request = Mock(return_value={"ok": True})
        w.early_line('[{"say":"It pushes the air. Then it')
        w.stream_piece({"say": "It pushes the air. Then it falls back.", "items": []})
        self.assertEqual([c.args[1].get("say") for c in w.request.call_args_list],
                         ["It pushes the air.", "Then it falls back."])

    def test_say_speaks_at_once_and_is_not_repeated_by_the_answer(self):
        w = self.w
        w.begin("one")
        w.request = Mock(return_value={"ok": True, "silence_in_s": 1.8})
        self.assertEqual(w.handle("say", {"line": "It's pushing the cold air down."})["silence_in_s"], 1.8)
        w.request.assert_called_with("draw", {"say": "It's pushing the cold air down.", "more": True, "keep": True}, look="one")
        w.stream_piece({"say": "It's pushing the cold air down.", "items": [{"type": "circle"}]})
        self.assertNotIn("say", w.request.call_args.args[1])
        self.assertEqual(len(w.request.call_args.args[1]["items"]), 1)
        w.begin("two")
        with self.assertRaises(ValueError):
            w.handle("say", {"line": " "})

    def test_the_worked_examples_are_in_the_brief_and_pass_the_server(self):
        import re
        with patch.object(sys, "argv", ["server.py"]), patch.object(sys, "path", [str(ROOT), *sys.path]):
            import server
        text = (ROOT / "EXAMPLES.md").read_text(encoding="utf-8")
        self.assertIn(text, brief())
        blocks = re.findall(r"```json\n(.*?)```", text, re.S)
        self.assertGreaterEqual(len(blocks), 6)
        for block in blocks:
            pieces = json.loads(block)
            for i, piece in enumerate(pieces):
                self.assertEqual(piece.get("more") is True, i < len(pieces) - 1)
                self.assertEqual(server.prepare(piece, .5625), [])

    def test_a_drawing_goes_up_while_it_is_being_written(self):
        """Whatever arrives early plus what is left is the whole answer, once each, in order."""
        def redraw(sent):
            standing, extras = [], {}
            for piece in sent:
                for item in piece.get("items", []) + piece.get("steps", []):
                    standing.append({k: v for k, v in item.items() if k not in ("growing", "draw", "build")})
                acts = piece.get("act") or []
                for act in acts if isinstance(acts, list) else [acts]:
                    thing = next((i for i in standing if i.get("name") == act["name"]), None)
                    if "whole" in act:
                        thing.update({k: v for k, v in act["whole"].items()})
                    elif thing:
                        thing["parts"] = thing["parts"] + act.get("add", [])
                        thing.update({k: v for k, v in act.items() if k not in ("add", "draw", "grown", "name")})
                    else:
                        standing.append(act)
                extras.update({k: v for k, v in piece.items() if k not in ("items", "steps", "act", "more", "keep")})
            return standing, extras
        parts = [{"kind": "box", "size": [1, .2, .3], "name": f"p{n}"} for n in range(9)]
        pieces = [
            {"more": True, "depth": 2.5, "items": [{"type": "model", "name": "car", "at": [.5, .4, 2.5], "parts": parts,
                                                    "animate": [{"part": "p1", "move": [0, .1, 0]}]}, {"type": "circle", "at": [.2, .3], "r": .05}]},
            {"keep": True, "more": True, "say": "One. Two.", "items": [{"type": "model", "at": "near", "name": "cup", "parts": parts, "labels": {"p1": "rim"}}]},
            {"keep": True, "steps": [{"say": "a", "items": []}, {"say": "b", "items": []}], "pause": 2},
        ]
        for piece in pieces:
            now, sent = [0.], []
            grow = Growing(sent.append, clock=lambda: now[0])
            text = json.dumps(piece)
            for n in range(1, len(text)):
                now[0] += .006
                grow.feed(text[:n], fresh=True)
            early = len(sent)
            self.assertGreaterEqual(early, 1)
            self.assertTrue(all(p["more"] is True for p in sent))
            self.assertFalse(any("pause" in p for p in sent))
            sent.append(grow.rest(piece))
            self.assertEqual(sent[-1].get("more"), piece.get("more"))
            standing, extras = redraw(sent)
            whole, others = redraw([piece])
            for a, b in zip(standing, whole, strict=True):
                self.assertEqual(a, b)
            self.assertEqual(extras, others)
        # Parts added to a thing that already stands arrive the same way, and only once.
        piece = {"keep": True, "act": {"name": "car", "add": parts, "animate": [{"part": "p8", "rot": [0, 9, 0]}]}, "sfx": "pop"}
        now, sent = [0.], []
        grow = Growing(sent.append, clock=lambda: now[0])
        text = json.dumps(piece)
        for n in range(1, len(text)):
            now[0] += .006
            grow.feed(text[:n])
        sent.append(grow.rest(piece))
        self.assertGreater(len(sent), 2)
        self.assertEqual([p for s in sent for p in s.get("act", {}).get("add", [])], parts)
        self.assertEqual([s["act"]["animate"] for s in sent if "animate" in s.get("act", {})], [piece["act"]["animate"]])
        self.assertEqual(sent[-1]["sfx"], "pop")
        # A piece that has not said whether it replaces the scene waits, unless it is the first.
        grow = Growing(sent.append)
        grow.feed('{"more":true,"items":[{"type":"circle","at":[0.5,0.3]},')
        self.assertFalse(grow.begun)
        self.assertEqual(grow.rest(piece), piece)

    def test_change_of_topic_can_speak_before_the_replacement_is_built(self):
        self.w.begin("new")
        self.w.request = Mock(return_value={"ok": True})
        scene = {"now": True, "erase": "all", "say": "Watch the swing.",
                 "subject": [.5, .4], "style": "blueprint", "items": [{"type": "model"}]}
        stream = codex.Pieces(self.w.stream_piece)
        pending = json.dumps(scene)
        head, rest = pending.split("[{", 1)
        stream.feed(head)
        self.w.early_line(stream.pending)
        self.w.request.assert_called_once_with("draw", {"say": scene["say"], "now": True,
                                                       "keep": True, "more": True}, look="new")
        stream.feed("[{" + rest)
        self.assertEqual(self.w.request.call_count, 2)
        ink = self.w.request.call_args.args[1]
        self.assertEqual(ink, {k: v for k, v in scene.items() if k not in ("say", "now")})

    def test_narrated_steps_do_not_replay_the_line_already_sent(self):
        self.w.begin("wrapped")
        self.w.request = Mock(return_value={"ok": True})
        line = "That sells out too."
        action = {"name": "paper", "into": [.4, .4]}
        piece = {"say": line, "keep": True, "steps": [
            {"say": line, "act": action}, {"say": "Watch."}, {"say": line}]}
        stream = codex.Pieces(self.w.stream_piece)
        for char in json.dumps([piece]):
            stream.feed(char)
            self.w.early_line(stream.pending)
        opening, rest = [call.args[1] for call in self.w.request.call_args_list]
        self.assertEqual(opening["say"], line)
        self.assertNotIn("say", rest)
        self.assertEqual(rest["steps"], [{"act": action}, {"say": "Watch."}, {"say": line}])

    def test_voice_can_precede_a_large_drawing_with_placement_metadata(self):
        self.w.begin("one")
        self.w.request = Mock(return_value={"ok":True})
        for invalid in ('{"subject":["say","fake"],"items":', '{"hold":1,"say":"wait","pause":2,"items":',
                        '{"items":[{"say":"nested","items":', '{"say":"wait","hold":4,"skip":'):
            self.w.early_line(invalid)
        self.assertFalse(self.w.request.called)
        data = '{"keep":true,"subject":[0.5,0.7],"hold":120,"say":"Look here.","depth":1.8,"items":[{"type":"model"}]}'
        for end in range(len(data)):
            self.w.early_line(data[:end])
        self.w.request.assert_called_once()
        self.w.stream_piece(json.loads(data))
        self.assertEqual(self.w.request.call_count,2)
        self.assertNotIn("say", self.w.request.call_args.args[1])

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
                        sent.append((options["look"], body["say"]))
                        return {"ok": True}
                    if turns or options["wait"] == 1:
                        self.assertTrue(started.wait(2))
                        return dict(look="new", live=True, said="other one")
                    return dict(look="old", why=first, live=first == "heard", said="which one")
                def turn(text, schema, delta, **kw):
                    turns.append(json.loads(text)["look"])
                    if turns[-1] == "old":
                        delta('[{"say":"First","more":true},{"say":"bro')
                        started.set()
                        self.assertTrue(resume.wait(2))
                        if not accepted:
                            return
                        kw["on_reset"]()
                    delta('[{"say":"Second"}]')
                def steer(text, **kw):
                    self.assertEqual(json.loads(text)["interrupt"], "old")
                    if accepted:
                        kw["accepted"]()
                    resume.set()
                    return accepted
                session.turn.side_effect = turn
                session.steer.side_effect = steer
                with patch.object(self.w, "request", request):
                    self.assertEqual(self.w.converse(session, {}, 2), 2)
                self.assertEqual(sent, [("old", "First"), ("new", "Second")])
                self.assertEqual(turns, ["old"] if accepted else ["old", "new"])

    def test_unfinished_drawing_closes_the_wait_without_repeating_the_voice(self):
        session = Mock(searches=[])
        def turn(text, schema, delta, **kw):
            delta('[{"say":"Here.","subject":[0.5,0.6],"depth":1.8,"items":[')
        session.turn.side_effect = turn
        def request(name, body=None, **kw):
            if name == "next":
                return {"look":"pinch", "why":"ask"}
            sent.append((kw["look"], body))
            return {"ok":True}
        sent = []
        with patch.object(self.w, "request", request):
            self.w.converse(session, {}, 1)
        self.assertEqual(sent, [("pinch", {"say":"Here.", "more":True, "keep":True}),
                                ("pinch", {"skip":True})])
        self.assertTrue(self.w.finished)

    def test_stream_plays_complete_pieces_before_the_array_ends(self):
        self.w.begin("now")
        self.w.request = Mock(return_value={"ok": True})
        stream = codex.Pieces(self.w.stream_piece)
        stream.feed('[{"say":"Look","more":true},{"it')
        self.w.request.assert_called_once_with("draw", {"say":"Look", "more":True}, look="now")
        stream.feed('ems":[],"say":"Here."},{"say":"late"}]')
        self.assertEqual(self.w.request.call_count, 2)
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

    def test_only_current_look_and_no_replay_after_interruption(self):
        self.w.request = Mock(return_value={"superseded": True})
        self.w.begin("1212-0044")
        piece = {"piece": {"more": True, "say": "Look here."}}
        self.assertFalse(self.w.call("draw", dict(piece, look="1212-0043"))[0]["success"])
        self.assertFalse(self.w.call("stop", {})[0]["success"])
        self.w.call("draw", piece)
        self.w.call("draw", piece)
        self.w.request.assert_called_once_with("draw", piece["piece"], look="1212-0044")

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
