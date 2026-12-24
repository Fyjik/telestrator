"""Run the GPT adapter against the actual Telestrator state machine, offline."""

import sys
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tom

with patch.object(sys, "argv", ["server.py"]):
    import server as stage
stage.log = lambda *a, **kw: None


def add(name):
    return {"op": "add", "id": name, "kind": "text", "text": name.capitalize()}


def reply(n, *text):
    return {"next": n, "phrases": [{"text": t} for t in text]}


class Spare(unittest.TestCase):
    def test_reset_during_warmup_keeps_one_spare_and_closes_it(self):
        app = tom.Tom(commons=False)
        started, finish = threading.Event(), threading.Event()

        def slow(room, *_, web_search):
            self.assertFalse(web_search)
            started.set()
            finish.wait(2)

        with patch.object(tom.fast_agent, "warmup", side_effect=slow) as warm, \
             patch.object(tom.fast_agent, "cancel") as cancel:
            worker = threading.Thread(target=app._spare)
            worker.start()
            try:
                self.assertTrue(started.wait(2))
                app._spare()  # another reset while the first is opening
                self.assertIsNone(app.spare)
            finally:
                finish.set()
                worker.join(2)
            app._spare()  # or after it became ready
            warm.assert_called_once()
            room = warm.call_args.args[0]
            self.assertEqual(app.spare, room)
            app.close()
            cancel.assert_any_call(room)

    def test_failed_warmup_frees_the_room_and_allows_a_retry(self):
        app = tom.Tom(commons=False)
        with patch.object(tom.fast_agent, "warmup", side_effect=[RuntimeError(), None]) as warm, \
             patch.object(tom.fast_agent, "cancel") as cancel:
            app._spare()
            cancel.assert_called_once_with(warm.call_args.args[0])
            self.assertIsNone(app.spare)
            app._spare()
            self.assertIsNotNone(app.spare)
            app.close()

    def test_shutdown_cancels_a_spare_even_before_it_is_ready(self):
        app = tom.Tom(commons=False)
        with patch.object(tom.fast_agent, "warmup", side_effect=lambda *_, web_search: app.close()) as warm, \
             patch.object(tom.fast_agent, "cancel") as cancel:
            app._spare()
            app._spare()
            warm.assert_called_once()
            cancel.assert_any_call(warm.call_args.args[0])
            self.assertIsNone(app.spare)


class Board(unittest.TestCase):
    def setUp(self):
        stage.fresh()
        self.app = tom.Tom()
        self.app.sid = stage.S["sid"]
        self.app.issues = []
        self.app.request = lambda path, body, **kw: stage.turn(body)
        self.post()
        self.a = stage.S["agents"]["Tom"]

    def post(self, *ops, **kw):
        return stage.turn(
            dict(
                tom.AUTHOR,
                ops=list(ops),
                post_only=True,
                expected_talk=stage.S["sid"],
                **kw,
            )
        )

    def pull(self, **kw):
        kw.setdefault("immediate", True)
        return stage.turn(dict(tom.AUTHOR, ops=[], expected_talk=stage.S["sid"], **kw))

    def test_default_reply_can_float_but_explicit_placement_wins(self):
        stage.said("Tom, are you there?", True)
        self.assertTrue(stage.S["feed"][-1]["op"]["aside"])
        self.post({"op": "reply", "id": "answer", "text": "Yes."})
        self.assertTrue(stage.S["feed"][-1]["op"]["aside"])
        self.post({"op": "reply", "id": "here", "text": "Here.", "at": [12, 15]})
        self.assertNotIn("aside", stage.S["feed"][-1]["op"])

    def test_another_author_cannot_join_during_warmup(self):
        self.assertTrue(stage.turn(dict(tom.AUTHOR, name="Other", join=True))["busy"])
        self.assertEqual(list(stage.S["agents"]), ["Tom"])

    def test_next_mark_clock_ignores_acknowledgement_and_resets_between_talks(self):
        with patch.object(stage.time, "time", return_value=time.time()) as clock:
            stage.said("Tom, draw a circle.", True, typed=True)
            self.assertEqual(stage.status()["next_mark_s"], {})
            clock.return_value += 1
            self.post({"op": "erase", "ids": ["tom-hears"]})
            self.assertEqual(stage.status()["next_mark_s"], {})
            clock.return_value += 1
            self.post(add("circle"))
            clock.return_value += 2
            self.post(add("extra"))
            stage.said("Tom, draw a triangle.", False)
            clock.return_value += 1
            stage.said("Tom, draw a triangle.", True)
            clock.return_value += 2
            self.post(add("triangle"))
            self.assertNotIn("tom-hears", stage.S["slides"][0]["things"])
            self.assertEqual(stage.status()["next_mark_s"], {"typed": 2, "spoken": 3})
            stage.fresh(keep_agents=True)
            self.assertEqual(stage.status()["next_mark_s"], {})

    def test_opening_style_sets_the_first_surface_without_locking_it(self):
        for name in tom.LOOKS:
            with patch.dict("os.environ", {"SLIDES_OPENING_LOOK": name}):
                stage.fresh()
                self.app.sid = stage.S["sid"]
                self.post()
                self.assertEqual(stage.S["look"]["name"], name)
                next_name = "chalk" if name != "chalk" else "night"
                self.post({"op": "look", "name": next_name})
                self.assertEqual(stage.S["look"]["name"], next_name)
        with self.assertRaises(ValueError):
            tom.Tom(opening_look="not a theme")

    def test_explicit_wipe_keeps_exactly_the_requested_own_ink(self):
        self.post(add("snail"), add("pea"), add("bowl"))
        self.post({"op": "move", "id": "pea", "at": [138, 69]})
        slide = stage.S["slides"][stage.S["cur"]]
        self.assertTrue(slide["things"]["pea"]["pinned"])
        stage.TOUCH["bowl"] = ("Other", time.time())
        self.post({"op": "wipe", "keep": ["snail"]})
        self.assertEqual(set(slide["things"]), {"snail", "bowl"})

    def test_implicit_wipe_keeps_the_native_shelf(self):
        self.post(add("pea"), {"op": "move", "id": "pea", "at": [138, 69]})
        self.post({"op": "wipe"})
        slide = stage.S["slides"][stage.S["cur"]]
        self.assertIn("tucked", slide["things"]["pea"])

    def test_recent_ink_is_local_to_current_page_and_expires(self):
        self.post(
            add("anchor"), {"op": "mark", "on": "anchor", "how": "spotlight", "secs": 4}
        )
        items = self.pull()["recent_ink"]
        self.assertEqual([item["op"] for item in items], ["add", "mark"])
        self.assertNotIn("text", items[0])
        self.assertEqual(items[-1]["how"], "spotlight")
        self.post({"op": "slide", "title": "New idea"})
        self.assertNotIn("recent_ink", self.pull())
        self.post(add("here"))
        with patch.object(stage.time, "time", return_value=time.time() + 14):
            self.assertNotIn("recent_ink", self.pull())

    def test_launcher_imports_server_in_isolated_python(self):
        subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-c",
                "import runpy; runpy.run_path('server.py')",
            ],
            cwd=tom.ROOT,
            check=True,
            timeout=5,
        )

    def test_new_talk_drops_address_pending_stream_and_old_output(self):
        old = stage.S["sid"]
        for i in [1, 2]:
            stage.said("Tom, draw it again.", True)
            self.assertIn("addressed_to_you", self.pull())
            self.assertEqual(self.a["addr_seen"], i)
        self.a.update(streamed=808, checked={"stale": True})
        stage.fresh(keep_agents=True)
        self.assertNotEqual(old, stage.S["sid"])
        self.assertIs(self.a, stage.S["agents"]["Tom"])
        self.assertNotIn("addr_seen", self.a)
        self.assertNotIn("streamed", self.a)
        self.assertNotIn("checked", self.a)
        self.assertFalse(stage.EAR["said"])
        stale = stage.turn(
            dict(tom.AUTHOR, ops=[add("stale")], expected_talk=old, post_only=True)
        )
        self.assertIn("ignored", stale)
        self.pull()
        stage.said("Tom, please draw a tree.", True)
        now = self.pull()
        self.assertIn("tree", now["new"])
        self.assertIn("addressed_to_you", now)
        self.assertEqual(now["heardThrough"], 1)

    def test_a_name_in_the_talk_is_not_a_request(self):
        stage.said("Tom", False)
        stage.said("Tom Cruise discussed Claude and GPT.", True)
        self.assertNotIn("addr", stage.S)
        stage.said("Hey Tom, draw this.", True)
        self.assertIn("addressed_to_you", self.pull())

    def test_checking_on_a_student_leaves_the_decision_to_tom(self):
        for words in ("Maggie, are you there?", "Can you hear me?", "are you still listening", "Next slide", "Write this down", "what do you think Tom"):
            stage.said(words, True)
            turn = self.pull()
            self.assertEqual(turn.get("perhaps_to_you"), words)
            self.assertNotIn("addressed_to_you", turn)
        self.assertFalse(any(f["op"].get("id") == "tom-hears" for f in stage.S["feed"]))
        for words in ("Tom, are you there?", "Hey Tom can you hear me"):
            stage.said(words, True)
            self.assertEqual(self.pull().get("addressed_to_you"), words)

    def test_deliberate_wait_counts_words_across_boundaries(self):
        stage.said("A long and still unfinished phrase", False)
        self.pull()
        stage.said("A long and still unfinished phrase ends", True)
        stage.said("Here comes the comparison", False)
        with patch.object(
            stage.lock,
            "wait",
            side_effect=AssertionError("subtracted the prefix twice"),
        ):
            answer = self.pull(pull="words", parg=5, immediate=False)
        self.assertEqual(answer["new"], "ends")
        self.assertEqual(answer["unfinished"], "Here comes the comparison")

    def test_a_request_that_settles_in_fewer_words_wakes_an_author_waiting_for_words(self):
        # 23 Dec: "say hi to one friend and two more" settled in fewer words than were half heard, and the last two were never greeted.
        stage.said("say hi to Ann and to go to Bea and", False)
        self.pull(bridge=False)
        stage.said("say hi to Ann Bea and Cleo", True)
        stage.S["heard"][-1]["t"] -= 2     # said two seconds ago
        with patch.object(stage.lock, "wait", side_effect=AssertionError("asleep on the end of a request")):
            answer = self.pull(bridge=False, immediate=False, pull="words", parg=4)
        self.assertIn("Cleo", answer["new"])

    def test_correction_breaks_wait_without_acknowledgment_ink(self):
        self.pull()
        seq = stage.S["seq"]
        stage.said("Sorry, I meant six.", True)
        with patch.object(
            stage.lock, "wait", side_effect=AssertionError("missed correction")
        ):
            answer = self.pull(pull="until", parg="next example", immediate=False)
        self.assertIn("six", answer["new"])
        self.assertEqual(stage.S["seq"], seq)

    def test_same_length_revision_and_final_wake(self):
        stage.said("There are three", False)
        self.assertEqual(self.pull()["unfinished"], "There are three")
        stage.said("There are five", False)
        # A short fallback timeout makes a regression observable without hanging.
        with patch.object(
            stage.lock, "wait", side_effect=AssertionError("blocked on revised words")
        ):
            self.assertEqual(self.pull(immediate=False)["unfinished"], "There are five")
            stage.said("There are five", True)
            self.assertIn("ended", self.pull(immediate=False))

    def test_long_prep_break_and_explicit_stop(self):
        self.a["born"] -= 1500
        with patch.object(
            stage.lock, "wait", side_effect=AssertionError("blocked on continue")
        ):
            self.assertFalse(self.pull().get("stop"))
            stage.S["page"]["seen"] = time.time() - 1400
            self.assertFalse(self.pull().get("stop"))
            stage.S["stop"] = True
            self.assertTrue(self.pull()["stop"])

    def test_link_follows_destination_across_canvas(self):
        self.post(add("source"), add("target"))
        stage.S["page"]["where"] = {"source": [22, 32], "target": [190, 48]}
        self.post({"op": "link", "from": "source", "to": "target", "follow": True})
        self.assertEqual(stage.S["slides"][0]["off"], [160, 0])

    def test_can_inspect_later_pages_but_not_outside_refs(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d).resolve()
            sub = base / "slides"
            sub.mkdir()
            for n in range(1, 7):
                (sub / f"{n}.jpg").touch()
            (base / "private.jpg").touch()
            self.app.refs = sub
            pages = [{"img": f"{n}.jpg", "page": n} for n in range(1, 7)] + [
                {"img": "../private.jpg", "page": 7}
            ]
            index = {
                "references": {
                    "decks": [{"deck": "D", "page_images": str(sub), "pages": pages}]
                }
            }
            self.assertEqual(len(self.app._resolve_images(index)), 5)
            self.assertEqual(self.app._resolve_images({}, ("D", 6)), [sub / "6.jpg"])
            self.assertEqual(self.app._resolve_images({}, ("D", 7)), [])

    def test_ordinary_speech_does_not_interrupt_but_can_supply_context(self):
        self.app.flight = f = tom.Flight(7, "room", "sid", 0, "")
        with patch.object(tom.fast_agent, "steer", return_value=True) as steer:
            self.app._follow(f, reply(1, "Tom Cruise said a lot of things today. " * 3))
            with patch.object(tom.time, "monotonic", return_value=10**12):
                self.app._follow(f, reply(1))
                self.app._follow(f, reply(2, "another sentence " * 15))
            steer.assert_not_called()
            self.assertEqual(f.consumed, 0)
            self.app._follow(f, reply(3, "Tom, draw a square."))
            steer.assert_called_once()
            self.assertEqual(steer.call_args.kwargs["turn_key"], 7)
            self.assertIn("another sentence", steer.call_args.args[1]["new"])
            self.assertEqual(f.consumed, 3)

    def test_identical_confirmation_does_not_interrupt_and_startup_refusal_retries(
        self,
    ):
        self.app.flight = f = tom.Flight(7, "room", "sid", 0, "Tom draw a square")
        with patch.object(tom.fast_agent, "steer", side_effect=[False, True]) as steer:
            self.app._follow(f, reply(1, "Tom, draw a square."))
            steer.assert_not_called()
            self.app._follow(f, reply(2, "Sorry, I meant a circle."))
            self.assertEqual(f.consumed, 0)
            self.app._follow(f, reply(2))
            self.assertEqual(f.consumed, 2)
            self.assertIn("circle", steer.call_args.args[1]["correction"])

    def test_a_group_is_heard_through_the_letters_of_its_voices(self):
        self.app.flight = f = tom.Flight(7, "room", "sid", 0, "Yeah, exactly. Can you draw the water cycle")
        with patch.object(tom.fast_agent, "steer", return_value=True) as steer:
            self.app._follow(f, reply(1, "(voice A) Yeah, exactly."))
            self.app._follow(f, reply(2, "(voice B) Can you draw the water cycle?"))
            steer.assert_not_called()       # he has this already
            self.app._follow(f, reply(3, "(voice B) Tom, stop."))
            self.assertIn("stop", steer.call_args.args[1]["addressed_to_you"])

    def test_uncertain_interrupt_is_not_repeated_or_consumed(self):
        self.app.flight = f = tom.Flight(3, "room", "sid", 0, "")
        with patch.object(
            tom.fast_agent,
            "steer",
            side_effect=tom.fast_agent.AgentError("unconfirmed"),
        ) as steer:
            self.app._follow(f, reply(1, "Tom, draw it please."))
            self.app._follow(f, reply(1))
            steer.assert_called_once()
            self.assertEqual(f.consumed, 0)

    def test_a_rest_ends_for_the_second_half_of_a_request(self):
        self.pull()
        stage.said("Tom, could you draw", False)
        stage.S["interim_upd"] -= 1
        self.assertIn("addressed_to_you", self.pull(rest=30))
        stage.said("Tom, could you draw the supply curve for me", True)
        with patch.object(stage.lock, "wait", side_effect=AssertionError("rested")):
            self.assertIn("supply curve", self.pull(rest=30)["new"])
        stage.said("And prices are what we turn to now.", True)
        with patch.object(stage.lock, "wait", side_effect=AssertionError("rested")):
            self.assertRaises(AssertionError, self.pull, rest=30)

    def test_someone_being_answered_does_not_wait_for_a_rest(self):
        rests, news = [], iter(["Tom, show us page three.", "", "", "Now to prices."])
        def request(path, body, **kw):
            rests.append(body["rest"])
            new = next(news, None)
            return {"stop": True} if new is None else {"talk": self.app.sid, "heardThrough": 1, "new": new, **({"addressed_to_you": new} if new.startswith("Tom") else {})}
        self.app.request = request
        more = {"immediate": True, "force": True}
        with patch.object(tom.fast_agent.allowance, "ease", return_value=6), patch.object(self.app.stopped, "wait", return_value=False), patch.object(tom.sys, "stderr"), \
             patch.object(self.app, "_turn", side_effect=[tom.fast_agent.AgentError("stalled"), more, {}, {}]):
            self.app.run()
        # it failed, asked for the page, and answered: only then is there a rest
        self.assertEqual(rests, [6, 0, 0, 6, 6])

    def test_connection_loss_keeps_the_live_board_and_direct_request(self):
        calls = []
        speech = "Tom, could you draw a small bird?"
        original = self.app.request

        def request(path, body, **kw):
            msg = original(path, dict(body, immediate=True), **kw)
            if "heardThrough" in msg and not body.get("post_only"):
                calls.append((body, msg))
            return msg

        self.app.request = request
        stage.said(speech, True)
        attempts = []

        def generate(room, system, data, *, on_delta, **kw):
            attempts.append(data)
            if len(attempts) == 1:
                on_delta(
                    '[{"op":"title","text":"Orchard"},{"op":"wipe"'
                )
                raise tom.fast_agent.AgentError("simulated disconnection")
            self.app.stopped.set()
            return "[]"

        with (
            patch.object(tom.fast_agent, "generate", generate),
            patch.object(self.app.stopped, "wait", return_value=False),
            patch.object(tom.sys, "stderr"),
        ):
            self.app.run()
        self.assertEqual(len(attempts), 2)
        self.assertTrue(calls[-1][0]["see"])
        second = attempts[-1]
        self.assertEqual(second["board"]["title"], "Orchard")
        self.assertEqual(second["addressed_to_you"], speech)
        self.assertEqual(second["unanswered_speech"], speech)

    def test_untitled_transition_waits_for_the_first_visible_piece(self):
        def generate(*args, on_delta, **kw):
            start = '[{"op":"slide","how":"fade"},{"op":"look","name":"cinema"},'
            finish = '{"op":"add","kind":"text","id":"dawn","text":"Light"}]'
            on_delta(start)
            self.assertEqual(self.app.flight.posted, [])
            on_delta(finish)
            self.assertEqual([op["op"] for op in self.app.flight.posted], ["slide", "look", "add"])
            return start + finish

        with patch.object(tom.fast_agent, "generate", generate):
            self.app._turn(self.pull())

    def test_surface_and_waiting_dots_do_not_count_as_first_ink(self):
        def generate(*args, on_delta, **kw):
            start = self.app.flight.started
            with patch.object(tom.time, "monotonic", return_value=start + 1):
                on_delta('[{"op":"look","name":"paper"},{"op":"erase","ids":["tom-hears"]},')
            with patch.object(tom.time, "monotonic", return_value=start + 5):
                on_delta('{"op":"add","kind":"text","id":"one","text":"One"}]')
            return "[]"
        stage.said("Tom, write one.", True)
        with patch.object(tom.fast_agent, "generate", generate):
            self.app._turn(self.pull())
        self.assertEqual([round(t, 6) for t in self.app.first_ink], [5])

    def test_mid_command_interrupt_preserves_ink_and_later_words(self):
        def generate(*args, on_delta, on_reset, **kw):
            on_delta(
                '[{"op":"title","text":"Stable"},{"op":"add","text":"unfinished'
            )
            msg = "Could you show a map?"
            stage.said(msg, True)
            self.app._follow(self.app.flight, reply(1, msg))
            on_reset()
            answer = '[{"op":"add","kind":"text","id":"map","text":"Map"},{"op":"continue"}]'
            on_delta(answer)
            return answer

        with (
            patch.object(tom.fast_agent, "generate", generate),
            patch.object(tom.fast_agent, "steer", return_value=True),
        ):
            due = self.app._turn(self.pull())
        self.assertTrue(due.pop("force"))
        self.assertTrue(due["immediate"])
        self.assertEqual(self.a["seen"], 0)
        self.assertEqual(stage.S["slides"][0]["title"], "Stable")
        self.assertIn("map", stage.S["slides"][0]["things"])
        stage.said("Later words", True)
        self.assertEqual(self.pull(**due)["new"], "Later words")

    def test_broken_batch_cannot_wipe_or_acknowledge_interruption(self):
        def generate(*args, on_delta, **kw):
            stage.said("Tom, please change it.", True)
            self.app.flight.consumed = 1
            answer = '[{"op":"title","text":"Fine"},{"op":"wipe"'
            on_delta(answer)
            return answer

        with patch.object(tom.fast_agent, "generate", generate):
            due = self.app._turn(self.pull())
        self.assertNotIn("consumed", due)
        self.assertTrue(self.app.issues)
        self.assertEqual(stage.S["slides"][0]["title"], "Fine")
        self.assertIn("change it", self.pull()["new"])

    def test_starting_approach_is_a_preference_once_per_conversation(self):
        with patch.dict(stage.NOTE, approach="pictures", look="paper", text="For my class"):
            first = self.pull()
            self.assertEqual(first["the_speaker_typed_this_for_you"], "For my class")
            self.assertIn("paper", first["the_speaker_chose_a_look_to_start_in"])
            self.assertEqual(first["starting_approach"], stage.APPROACHES["pictures"])
            # Quiet polls come before the first words, including after a reset.
            responses = [first, dict(first, new="An oak tree"),
                         dict(first, new="Tom, just give me notes now"),
                         dict(first, talk="next"), dict(first, talk="next", new="Hello"),
                         {"stop": True}]
            self.app.spare = "ready"
            with patch.object(self.app, "request", side_effect=responses), patch.object(
                self.app, "_turn", return_value={}
            ) as turn, patch.object(tom.fast_agent, "cancel"), patch.object(self.app, "_spare"):
                self.app.run()
            seen = [call.args[0] for call in turn.call_args_list]
            self.assertEqual([d.get("starting_approach") for d in seen],
                             [stage.APPROACHES["pictures"], None, stage.APPROACHES["pictures"]])
            self.assertIn("just give me notes", seen[1]["new"])

    def test_default_sends_no_approach_or_example(self):
        self.assertNotIn("starting_approach", self.pull())
        for approach in stage.APPROACHES:
            with patch.dict(stage.NOTE, approach=approach):
                self.assertEqual(self.pull()["starting_approach"], stage.APPROACHES[approach])

    def test_wait_wakes_once_in_silence(self):
        requests = []

        def request(path, body, **kw):
            requests.append(body)
            if len(requests) == 3:
                return {"stop": True}
            return {
                "talk": self.app.sid,
                "heardThrough": 1,
                "new": "Begin" if len(requests) == 1 else "",
            }

        self.app.request = request
        with patch.object(
            self.app, "_turn", side_effect=[{"pull": "wait", "parg": 2}, {}]
        ) as turn:
            self.app.run()
        self.assertNotIn("immediate", requests[1])
        self.assertEqual(turn.call_count, 2)


class ResearchWake(unittest.TestCase):
    def test_background_wake_preserves_cursor_and_stays_private(self):
        stage.fresh()
        sid = stage.S["sid"]
        stage.turn(dict(tom.AUTHOR, ops=[], post_only=True, expected_talk=sid))
        stage.said("Keep this phrase for the next ordinary turn.", True)
        state = stage.S["agents"]["Tom"]
        seen = state["seen"]
        seq = stage.S["seq"]
        signal = dict(tom.AUTHOR, research_ready=True, expected_talk=sid)
        self.assertTrue(stage.turn(signal)["ok"])
        self.assertEqual((state["seen"], stage.S["seq"]), (seen, seq))
        self.assertTrue(state["research_ready"])
        data = stage.turn(dict(tom.AUTHOR, ops=[], expected_talk=sid, immediate=True))
        self.assertFalse(state.get("research_ready"))
        self.assertIn("phrase", data["new"])
        self.assertEqual(stage.S["seq"], seq)
        signal["expected_talk"] = "stale"
        self.assertIn("ignored", stage.turn(signal))
        self.assertFalse(state.get("research_ready"))

    def test_a_finding_ends_any_wait(self):
        stage.fresh()
        ready = dict(tom.AUTHOR, research_ready=True, expected_talk=stage.S["sid"])
        for pull in ("words", "pause", "until"):
            with self.subTest(pull=pull):
                stage.turn(ready)
                began = time.monotonic()
                stage.turn(dict(tom.AUTHOR, ops=[], expected_talk=stage.S["sid"], pull=pull, parg="9"))
                self.assertLess(time.monotonic() - began, 1.5)

    def test_a_finding_that_came_with_another_turn_does_not_end_the_next_wait(self):
        stage.fresh()
        stage.turn(dict(tom.AUTHOR, research_ready=True, expected_talk=stage.S["sid"]))
        stage.S["addressed"] = dict(n=99, sid=stage.S["sid"], final=True, t=time.time(), text="Tom, a teapot")
        ask = dict(tom.AUTHOR, ops=[], expected_talk=stage.S["sid"], pull="pause", parg="1")
        stage.turn(ask)
        began = time.monotonic()
        stage.turn(ask)
        self.assertGreater(time.monotonic() - began, .8)


class PresentationPower(unittest.TestCase):
    def test_both_windows_share_one_hold_and_a_crash_expires(self):
        power = stage.PresentationPower()
        self.addCleanup(power.close)
        with (
            patch.object(stage.subprocess, "Popen") as launch,
            patch.object(stage.threading, "Timer"),
            patch.object(stage.time, "monotonic") as clock,
        ):
            proc = launch.return_value
            proc.poll.return_value = None
            clock.return_value = 100
            self.assertTrue(power.update("a", True))
            self.assertTrue(power.update("b", True))
            self.assertTrue(power.update("a", False))
            proc.terminate.assert_not_called()
            launch.assert_called_once()
            self.assertEqual(launch.call_args.args[0][1:], ["-di", "-w", str(stage.os.getpid())])
            clock.return_value = 136
            power.update("b", True)
            clock.return_value = 151
            power.check()
            proc.terminate.assert_not_called()
            clock.return_value = 184
            power.check()
            proc.terminate.assert_called_once()
            self.assertFalse(power.pages)

    def test_manual_end_and_a_missing_system_tool(self):
        power = stage.PresentationPower()
        self.addCleanup(power.close)
        with patch.object(stage.subprocess, "Popen") as launch:
            launch.side_effect = OSError()
            self.assertFalse(power.update("tab", True))
            launch.side_effect = None
            launch.return_value.poll.return_value = None
            self.assertTrue(power.update("tab", True))
            self.assertFalse(power.update("tab", False))
            launch.return_value.terminate.assert_called_once()
