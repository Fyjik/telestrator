"""Offline Codex event fixtures for the live drawing bridge."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import queue
import sys
import threading
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import fast_agent as bridge


class FakeSession(bridge._Session):
    def __init__(self):
        super().__init__()
        self.model, self.tier = bridge.MODEL, "default"
        self.instructions, self.thread = "draw", "thread"
        self.events = queue.Queue()
        self.proc = Mock()
        self.proc.poll.return_value = None
        self.proc.terminate.side_effect = lambda: (
            setattr(self.proc.poll, "return_value", 0) if self.proc else None
        )
        self.started = threading.Event()
        self.received = []

    def notify(self, method, **data):
        self.events.put(dict(method=method, params=dict(threadId=self.thread, **data)))

    def start(self, item="m"):
        self.notify("item/started", turnId="t", item=dict(id=item, type="agentMessage"))

    def delta(self, text, item="m", turn="t"):
        self.notify("item/agentMessage/delta", turnId=turn, itemId=item, delta=text)

    def finish(self, text, item="m", *, complete=True):
        self.notify(
            "item/completed",
            turnId="t",
            item=dict(id=item, type="agentMessage", text=text),
        )
        if complete:
            self.notify("turn/completed", turn=dict(id="t", status="completed"))

    def _send(self, message):
        self.received.append(message)
        if message["method"] == "turn/start":
            self.notify("turn/started", turn=dict(id="t"))
            self.start()
            self.started.set()
        elif message["method"] == "turn/interrupt":
            self.events.put({"id": message["id"], "result": {}})
            self.delta("late ink")
            self.notify("turn/completed", turn=dict(id="t", status="interrupted"))
        else:
            self.events.put({"id": message["id"], "result": {"turnId": "t"}})
            self.delta("stale")
            self.finish("old stale", complete=False)
            self.start("replacement")
            self.delta("new", "replacement")
            self.finish("new drawing", "replacement")


class BridgeTests(unittest.TestCase):
    def test_stream_shorthand_decimals_preserve_svg_and_text(self):
        text = '[{"op":"draw","svg":"M 0 -.4 L .2 .5","x":-.4,"y":[.2,.5]},{"op":"listen"}]'
        output = []
        reader = bridge.Pieces(output.append, require_op=True)
        for c in text:
            reader.feed(c)
        self.assertEqual(output, bridge.parse_reply(text))
        self.assertEqual(output[0]["svg"], "M 0 -.4 L .2 .5")
        self.assertEqual(output[0]["x"], -0.4)
        with self.assertRaises(ValueError):
            bridge.parse_reply('[{"x":-.}]')

    def setUp(self):
        self.room = "test-live"
        self.s = FakeSession()
        with bridge._lock:
            bridge._pool[self.room] = self.s
        self.addCleanup(bridge.cancel, self.room)
        launch = patch.object(
            bridge, "_launch", side_effect=AssertionError("Offline test")
        )
        self.launch = launch.start()
        self.addCleanup(launch.stop)
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.addCleanup(self.pool.shutdown)

    def run_turn(self, **kwargs):
        return self.pool.submit(
            bridge.generate, self.room, "draw", {}, timeout=3, **kwargs
        )

    def test_a_slip_costs_one_operation(self):
        ops = [f'{{"op":"add","id":"{i}","text":"{i}"}}' for i in "abcd"]
        ops[1] = '{"op":"add","id":"b","text":"b"" }'
        for joint in (",", ",\n"):
            with self.subTest(joint=joint):
                got = []
                reader = bridge.Pieces(got.append, require_op=True)
                for ch in "[" + joint.join(ops) + "]":
                    reader.feed(ch)
                self.assertEqual([op["id"] for op in got], ["a", "c", "d"])
                self.assertIn('"id":"b"', reader.lost[0])

    def test_missing_suffix_is_recovered_once_and_stale_events_drop(self):
        chunks = []
        f = self.run_turn(on_delta=chunks.append)
        self.assertTrue(self.s.started.wait(1))
        self.s.delta("late", turn="last")
        self.s.notify("turn/completed", turn=dict(id="last", status="completed"))
        self.s.delta("first")
        self.s.finish("first + last")
        self.assertEqual(f.result(1), "first + last")
        self.assertEqual(chunks, ["first", " + last"])

    def test_trimmed_newline_does_not_cancel_a_completed_command(self):
        chunks = []
        f = self.run_turn(on_delta=chunks.append)
        self.assertTrue(self.s.started.wait(1))
        self.s.delta("[]\n")
        self.s.finish("[]")
        self.assertEqual(f.result(1), "[]")
        self.assertEqual(chunks, ["[]\n"])

    def test_acknowledged_interrupt_drops_abandoned_item(self):
        chunks = []
        first = threading.Event()

        def accept(chunk):
            chunks.append(chunk)
            first.set()

        f = self.run_turn(
            on_delta=accept, on_reset=lambda: chunks.append("reset"), turn_key="active"
        )
        self.assertTrue(self.s.started.wait(1))
        self.s.delta("old ")
        self.assertTrue(first.wait(1))
        self.assertFalse(bridge.steer(self.room, "too late", turn_key="last"))
        self.assertFalse(bridge.steer(self.room, "no key"))
        self.assertTrue(bridge.steer(self.room, "fix", turn_key="active"))
        self.assertEqual(f.result(1), "new drawing")
        self.assertEqual(chunks, ["old ", "reset", "new", " drawing"])
        self.assertFalse(bridge.steer(self.room, "late", turn_key="active"))

    def test_new_view_and_sound_move_together_only_on_ack(self):
        seen = []
        started = threading.Event()
        def receive(text):
            seen.append(text)
            started.set()
        turn = self.run_turn(on_delta=receive, on_reset=lambda: seen.append("reset"),
                             turn_key="live")
        self.assertTrue(self.s.started.wait(1))
        self.s.delta("old ")
        self.assertTrue(started.wait(1))
        media = [dict(type="image", url="camera"), dict(type="image", url="sound")]
        accepted = lambda: seen.append("new view")
        self.assertFalse(self.s.steer("late", turn_key="stale", media=media, accepted=accepted))
        self.assertTrue(self.s.steer("new", turn_key="live", media=media, accepted=accepted))
        self.assertEqual(self.s.received[-1]["params"]["input"][1:], media)
        self.assertEqual(turn.result(1), "new drawing")
        self.assertEqual(seen, ["old ", "new view", "reset", "new", " drawing"])

    def test_windows_wrapper_exits_before_directory_cleanup(self):
        proc = self.s.proc
        events = []
        proc.stdin.close.side_effect = lambda: events.append("eof")
        def wait(timeout):
            events.append("wait")
            proc.poll.return_value = 0
        proc.wait.side_effect = wait
        locked = PermissionError("in use")
        locked.winerror = 32
        directory = self.s.directory = Mock()
        directory.cleanup.side_effect = [locked, None]
        with patch.object(bridge.os, "name", "nt"), patch.object(bridge.time, "sleep"):
            self.s.stop()
        self.assertEqual(events, ["eof", "wait"])
        proc.terminate.assert_not_called()
        self.assertEqual(directory.cleanup.call_count, 2)

    def test_persistent_windows_lock_does_not_hide_startup_error(self):
        locked = PermissionError("directory still open")
        locked.winerror = 32
        directory = self.s.directory = Mock()
        directory.cleanup.side_effect = locked
        with patch.object(bridge.time, "sleep"), self.assertWarnsRegex(UserWarning, "temporary folder"):
            self.s.stop()
        self.assertEqual(directory.cleanup.call_count, 6)

    def test_cancel_unblocks_and_preserves_other_rooms(self):
        other = FakeSession()
        with bridge._lock:
            bridge._pool["test-second"] = other
        self.addCleanup(bridge.cancel, "test-second")
        f = self.run_turn()
        self.assertTrue(self.s.started.wait(1))
        process = self.s.proc
        self.assertTrue(bridge.cancel(self.room))
        with self.assertRaises(bridge.AgentError):
            f.result(1)
        self.assertFalse(bridge.cancel(self.room))
        process.terminate.assert_called()
        other.proc.terminate.assert_not_called()

    def test_native_compaction_and_usage_keep_thread_and_pen(self):
        chunks = []
        f = self.run_turn(on_delta=chunks.append)
        self.assertTrue(self.s.started.wait(1))
        self.s.notify(
            "thread/tokenUsage/updated",
            turnId="t",
            tokenUsage={
                "modelContextWindow": 250_000,
                "last": {"inputTokens": 200_000},
            },
        )
        for phase in ("started", "completed"):
            self.s.notify(
                "item/" + phase, turnId="t", item=dict(id="c", type="contextCompaction")
            )
        self.s.notify("thread/compacted", turnId="t")
        self.s.finish("ok")
        self.assertEqual(f.result(1), "ok")
        self.assertEqual(chunks, ["ok"])
        self.s.prepare("draw", bridge.MODEL)
        self.launch.assert_not_called()

    def test_failed_turn_keeps_the_process(self):
        proc = self.s.proc
        f = self.run_turn()
        self.assertTrue(self.s.started.wait(1))
        self.s.notify("error", turnId="t", willRetry=False)
        self.s.notify("turn/completed", turn=dict(id="t", status="failed"))
        with self.assertRaises(bridge.TurnFailed):
            f.result(1)
        self.s.started.clear()
        f = self.run_turn()
        self.assertTrue(self.s.started.wait(1))
        self.s.notify("error", turnId="t", willRetry=True)
        self.s.finish("back")
        self.assertEqual(f.result(1), "back")
        self.assertIs(proc, self.s.proc)
        self.launch.assert_not_called()

    def test_pipe_loss_requires_a_new_connection(self):
        f = self.run_turn()
        self.assertTrue(self.s.started.wait(1))
        self.s.events.put(None)
        with self.assertRaises(bridge.AgentError):
            f.result(1)
        self.assertIsNone(self.s.proc)
        with self.assertRaisesRegex(AssertionError, "Offline"):
            self.s.prepare("draw", bridge.MODEL)
        self.launch.assert_called_once()

    def test_owner_selects_personal_tools_at_launch(self):
        with self.assertWarnsRegex(UserWarning, "Personal tools"):
            self.assertEqual(bridge._client_args(".", {}, personal=True),
                             [str(bridge.CLI), "app-server", "-c", 'web_search="live"'])

    def test_native_tools_never_leak_to_ink(self):
        chunks, searches = [], []
        f = self.run_turn(on_delta=chunks.append, on_search=searches.append)
        self.assertTrue(self.s.started.wait(1))
        self.s.notify("item/completed", turnId="old", item=dict(id="x", type="webSearch"))
        for tool in ("webSearch", "commandExecution", "imageView", "mcpToolCall"):
            for event in ("item/started", "item/completed"):
                self.s.notify(event, turnId="t", item=dict(id="a", type=tool, query="subject"))
        self.s.finish("[]")
        self.assertEqual(f.result(1), "[]")
        self.assertEqual(chunks, ["[]"])
        self.assertEqual([s["query"] for s in searches], ["subject"])

    def test_no_search_remains_restricted(self):
        self.s.web_search = False
        f = self.run_turn(web_search=False)
        self.assertTrue(self.s.started.wait(1))
        self.s.notify(
            "item/started", turnId="t", item=dict(id="bad", type="commandExecution")
        )
        with self.assertRaisesRegex(bridge.AgentError, "unexpected action"):
            f.result(1)

    def test_long_talk_without_usage_reports_survives_intermission(self):
        with bridge._lock:
            bridge._pool["tom:lecture"] = bridge._pool.pop(self.room)
        self.room = "tom:lecture"
        self.addCleanup(bridge.cancel, self.room)
        for _ in range(30):
            self.s.started.clear()
            f = self.run_turn()
            self.assertTrue(self.s.started.wait(1))
            self.s.finish("[]")
            self.assertEqual(f.result(1), "[]")
        self.assertIsNone(self.s.timer)
        self.s.last = 0
        bridge._expire(self.room, self.s)
        self.assertIs(bridge._pool[self.room], self.s)
        self.launch.assert_not_called()

    def test_idle_timeout_interrupts_only_the_unresponsive_turn(self):
        with bridge._lock:
            bridge._pool["tom:stalled"] = bridge._pool.pop(self.room)
        self.room = "tom:stalled"
        self.addCleanup(bridge.cancel, self.room)
        chunks = []
        proc = self.s.proc
        with self.assertRaises(bridge.TurnFailed), patch.object(bridge, "link_slow", return_value=False):
            bridge.generate(self.room, "draw", {}, on_delta=chunks.append, timeout=0.08)
        request = self.s.received[-1]
        self.assertEqual(request["method"], "turn/interrupt")
        self.assertEqual(request["params"], {"threadId": "thread", "turnId": "t"})
        self.assertEqual(chunks, [])
        self.assertIs(self.s.proc, proc)
        self.s.started.clear()
        f = self.run_turn()
        self.assertTrue(self.s.started.wait(1))
        self.s.finish("ok")
        self.assertEqual(f.result(1), "ok")
        self.launch.assert_not_called()

    def test_a_stuck_connection_is_waited_for_and_not_asked_again(self):
        with bridge._lock:
            bridge._pool["tom:slow"] = bridge._pool.pop(self.room)
        self.room = "tom:slow"
        self.addCleanup(bridge.cancel, self.room)
        told = []
        with patch.object(bridge, "link_slow", side_effect=[True, False]), patch.object(bridge, "on_link", told.append):
            f = self.pool.submit(bridge.generate, self.room, "draw", {}, timeout=0.08)
            self.assertTrue(self.s.started.wait(1))
            end = time.monotonic() + 4
            while told != [True, False] and time.monotonic() < end:
                time.sleep(.02)
            self.s.finish("late but whole")
            self.assertEqual(f.result(2), "late but whole")
        self.assertEqual(told, [True, False])
        self.assertNotEqual(self.s.received[-1]["method"], "turn/interrupt")

    def test_live_idle_budget_follows_progress_and_preserves_long_work(self):
        # Advance a simulated clock between events. A healthy long drawing
        # may take much longer than the idle allowance.
        self.s.idle_timeout = 50
        self.s.end = 50
        gaps = []
        original = self.s._event
        with patch.object(bridge, "time") as clock:
            now = 0
            clock.monotonic.side_effect = lambda: now

            def read(*args):
                nonlocal now
                gaps.append(self.s.end - now)
                now += 4
                return original(*args)

            def prepare():
                for kind in ("reasoning", "contextCompaction"):
                    item = dict(type=kind, id=kind)
                    self.s.notify("item/started", turnId="t", item=item)
                    self.s.notify("item/completed", turnId="t", item=item)
                self.s.delta("ignored", turn="old")
                self.s.notify("error", turnId="t", willRetry=True)
                for char in "abcde":
                    self.s.delta(char)
                self.s.finish("abcde")

            with patch.object(self.s, "_event", read), patch.object(self.s, "start", prepare):
                self.assertEqual(self.s.turn("draw", None, None), "abcde")
        self.assertEqual(gaps[:7], [50, bridge.LIVE_START_IDLE, 50, bridge.LIVE_STREAM_IDLE, 50, bridge.LIVE_STREAM_IDLE, bridge.LIVE_STREAM_IDLE - 4])
        self.assertTrue(all(gap == bridge.LIVE_STREAM_IDLE for gap in gaps[7:]))
        self.assertEqual(self.s.reported_retries, 1)

    def test_unkeyed_client_still_works(self):
        first = threading.Event()
        f = self.run_turn(on_delta=lambda text: first.set(), on_reset=lambda: None)
        self.assertTrue(self.s.started.wait(1))
        self.s.delta("old ")
        self.assertTrue(first.wait(1))
        self.assertTrue(bridge.steer(self.room, "correction"))
        self.assertEqual(f.result(1), "new drawing")


if __name__ == "__main__":
    unittest.main()
