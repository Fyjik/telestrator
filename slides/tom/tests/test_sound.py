"""The room's own sound, for an author whose model can hear: kept in memory, cut to the last seconds, gone with the talk."""
import importlib
import io
import os
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

SLIDES = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SLIDES / "tom"))


def load():
    sys.path.insert(0, str(SLIDES))
    with mock.patch.object(sys, "argv", ["server.py", "8839"]), mock.patch.dict(os.environ, {"SLIDES_PRIVATE": ""}):
        sys.modules.pop("server", None)
        return importlib.import_module("server")


class SoundTests(unittest.TestCase):
    def tearDown(self):
        sys.modules.pop("server", None)

    def test_the_last_seconds_come_back_as_one_wav(self):
        server = load()
        self.assertEqual(server.heard_wav(10), b"")
        for value in (1, 2, 3):
            server.heard_add(int(value).to_bytes(2, "little", signed=True) * 16000)
        with wave.open(io.BytesIO(server.heard_wav(2))) as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, 16000))
            frames = w.readframes(w.getnframes())
        self.assertEqual(len(frames), 2 * 16000 * 2)
        self.assertEqual(frames[:2], (2).to_bytes(2, "little"))
        self.assertEqual(frames[-2:], (3).to_bytes(2, "little"))

    def test_old_sound_is_dropped_and_stale_sound_is_not_offered(self):
        server = load()
        server.HEAR["buf"].append((server.time.time() - 200, b"\0\0" * 16000))
        server.heard_add(b"\1\0" * 16000)
        self.assertEqual(len(server.HEAR["buf"]), 1)
        server.HEAR["buf"][0] = (server.time.time() - 30, server.HEAR["buf"][0][1])
        self.assertEqual(server.heard_wav(10), b"")

    def test_a_new_talk_forgets_it(self):
        server = load()
        with tempfile.TemporaryDirectory() as d:
            server.SESS = d
            server.heard_add(b"\1\0" * 16000)
            server.fresh()
        self.assertEqual(server.HEAR["buf"], [])

    def test_the_author_client_passes_a_wav_as_audio(self):
        import fast_agent

        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "room.wav"
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(b"\0\0" * 1600)
            self.assertEqual(fast_agent._images([path]), [{"type": "localAudio", "path": str(path)}])


if __name__ == "__main__":
    unittest.main()
