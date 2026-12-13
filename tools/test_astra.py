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
import unittest
from unittest.mock import Mock

from astra import ROOT, Watcher, codex, images


class WatcherTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.w = Watcher(0, "Astra", self.root)

    def test_handoff(self):
        shutil.copy(ROOT / "server.py", self.root)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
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
            self.assertIn("shadow", other.result()["earlier"][-1]["you_said"])
            both = [pool.submit(req, "next", who=n, wait=4) for n in names]
            for _ in range(100):
                if req("state")["watcher_waiting"] == 2:
                    break
                time.sleep(0.02)
            req("stop")
            self.assertTrue(all(w.result().get("stop") for w in both))
            self.assertTrue(req("next", who="New", wait=0)["none"])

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


if __name__ == "__main__":
    unittest.main()
