"""A private session: nothing of the talk stays on the computer once it ends. Off unless asked for."""
import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SLIDES = Path(__file__).resolve().parents[2]


def load(private=False, timeline=None):
    env = {"SLIDES_PRIVATE": "1" if private else "", "SLIDES_TIMELINE": timeline or ""}
    sys.path.insert(0, str(SLIDES))
    with mock.patch.object(sys, "argv", ["server.py", "8839"]), mock.patch.dict(os.environ, env):
        sys.modules.pop("server", None)
        server = importlib.import_module("server")
    return server


class PrivateTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()
        sys.modules.pop("server", None)

    def place(self, server):
        server.SESS = str(self.root / "sessions")
        server.PICS = str(self.root / "pictures")
        server.ROOT = str(self.root)
        server.PRIVATE_MARK = os.path.join(server.SESS, ".private-test")
        for name in ("sessions", "pictures", "shots"):
            (self.root / name).mkdir(exist_ok=True)

    def test_off_by_default_and_the_record_is_kept(self):
        server = load()
        self.place(server)
        self.assertFalse(server.PRIVATE["on"])
        server.fresh()
        server.log("say", text="hello")
        record = Path(server.SESS) / (server.S["sid"] + ".jsonl")
        self.assertTrue(record.is_file())
        server.fresh()  # a new talk leaves the old record where it was
        self.assertTrue(record.is_file())

    def test_a_private_talk_writes_no_record_and_takes_its_files_away(self):
        timeline = str(self.root / "sessions" / "native.jsonl")
        server = load(private=True, timeline=timeline)
        self.place(server)
        self.assertTrue(server.PRIVATE["on"])
        server.fresh()
        server.log("say", text="hello")
        self.assertEqual(os.listdir(server.SESS), [])
        picture = Path(server.made(os.path.join(server.PICS, "p-abc.jpg")))
        picture.write_bytes(b"x")
        shot = self.root / "shots" / "see-board.jpg"
        shot.write_bytes(b"x")
        audit = self.root / "shots" / "audit-keep.md"
        audit.write_text("mine")
        server.fresh()
        self.assertFalse(picture.exists())
        self.assertFalse(shot.exists())
        self.assertTrue(audit.exists())  # only the talk's own pictures go

    def test_switched_on_halfway_removes_what_was_written_and_off_keeps_from_then(self):
        timeline = str(self.root / "sessions" / "native.jsonl")
        server = load(timeline=timeline)
        self.place(server)
        server.fresh()
        server.log("say", text="before")
        record = Path(server.SESS) / (server.S["sid"] + ".jsonl")
        self.assertTrue(record.is_file() and Path(timeline).is_file())
        removed = server.private_set(True)
        self.assertGreaterEqual(removed, 2)
        self.assertFalse(record.exists() or Path(timeline).exists())
        self.assertTrue(Path(server.PRIVATE_MARK).is_file())
        server.log("say", text="during")
        self.assertFalse(record.exists())
        server.private_set(False)
        self.assertFalse(Path(server.PRIVATE_MARK).exists())
        server.log("say", text="after")
        self.assertIn("after", record.read_text())
        self.assertNotIn("during", record.read_text())

    def test_leftovers_of_a_private_talk_that_crashed_go_at_the_next_start(self):
        server = load()
        self.place(server)
        old = Path(server.PICS) / "p-old.jpg"
        old.write_bytes(b"x")
        os.utime(old, (1, 1))
        Path(server.PRIVATE_MARK).write_text("1000")
        left = Path(server.PICS) / "p-left.jpg"
        left.write_bytes(b"x")
        server.private_leftovers()
        self.assertTrue(old.exists())
        self.assertFalse(left.exists())
        self.assertFalse(Path(server.PRIVATE_MARK).exists())


if __name__ == "__main__":
    unittest.main()
