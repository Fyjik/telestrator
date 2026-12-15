"""A private session: nothing of the talk stays on the computer once it ends. Off unless asked for."""
import importlib
import json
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

    @mock.patch.dict(os.environ, {"SLIDES_DECK": "0"})
    def test_recent_talks_restore_words_and_ink_but_not_audio_or_old_requests(self):
        s = load()
        self.place(s)
        s.fresh()
        ids = []
        with s.lock:
            s.start_board(end=True)
            self.assertEqual(s.recent_talks(), [])
            for n in range(4):
                ids.append(s.S["sid"])
                s.said("Hello " + str(n), True, typed=True)
                s.turn(dict(name="Tom", role="author", post_only=True,
                            ops=[dict(op="add", kind="text", at="top", id="idea", text=str(n))]))
                s.HEAR["buf"].append((0, b"test"))
                s.start_board(end=True)
            self.assertEqual([x["id"] for x in s.recent_talks()], ids[::-1])
            self.assertEqual(s.S["heard"], [])
            s.start_board(resume=ids[2])
            self.assertNotIn(s.S["sid"], ids)
            self.assertEqual(s.S["heard"][-1]["text"], "Hello 2")
            self.assertEqual(s.S["feed"][-1]["op"]["text"], "2")
            self.assertEqual(s.HEAR["buf"], [])
            self.assertEqual(s.S["continued_from"], ids[2])
            self.assertEqual(s.S["agents"]["Tom"]["seen"], 1)

    @mock.patch.dict(os.environ, {"SLIDES_DECK": "0", "SLIDES_PRIVATE": ""})
    def test_last_setting_decides_for_the_whole_take(self):
        s = load()
        self.place(s)
        s.fresh()
        with s.lock:
            s.private_set(True)
            s.private_set(False)
            s.said("Before", True, typed=True)
            sid = s.S["sid"]
            s.private_set(True)
            s.said("During", True, typed=True)
            self.assertEqual(s.recent_talks(), [])
            s.private_set(False)
            s.said("After", True, typed=True)
            s.start_board(end=True)
            self.assertEqual(s.recent_talks()[0]["id"], sid)
            s.start_board(resume=sid)
            self.assertEqual([x["text"] for x in s.S["heard"]], ["Before", "During", "After"])
            s.said("Another thought", True, typed=True)
            s.private_set(True)
            folder = s.S["folder"]
            (folder / "Recording 01.webm").write_bytes(b"sound")
            s.start_board(end=True)
            self.assertFalse(folder.exists())
            self.assertEqual([item['id'] for item in s.recent_talks(True)], [sid])
            self.assertFalse(s.PRIVATE['on'])

    @mock.patch.dict(os.environ, {"SLIDES_DECK": "0"})
    def test_long_talk_after_preflight_toggle_quit_restart_and_continue(self):
        s = load()
        self.place(s)
        s.fresh()
        with s.lock:
            s.private_set(True)
            s.private_set(False)
            sid = s.S['sid']
            s.turn(dict(name='Tom', role='author', post_only=True, ops=[dict(op='title', text='Interest rates')]))
            for i in range(1200):
                s.said('Here is example %d' % i, True, typed=True)
            s.S['archive_start'] -= 3725
            s.start_board(end=True)
        folder = next((self.root / 'sessions' / 'Talks').iterdir())
        self.assertIn('Interest rates', folder.name)
        self.assertIn('Here is example 1199', (folder / 'Transcript.txt').read_text(encoding='utf-8'))
        s = load()
        self.place(s)
        s.fresh()
        with s.lock:
            self.assertGreaterEqual(s.recent_talks()[0]['seconds'], 3725)
            s.start_board(resume=sid)
            self.assertEqual(len(s.S['heard']), 1200)
            self.assertEqual(s.S['slides'][0]['title'], 'Interest rates')
            s.said('More', True, typed=True)
            s.start_board(end=True)
            newest, original = s.recent_talks()
            self.assertEqual(original['id'], sid)
            self.assertEqual(newest['continued_from'], sid)
            self.assertNotIn('More', (folder / 'Transcript.txt').read_text(encoding='utf-8'))

    @mock.patch.dict(os.environ, {"SLIDES_DECK": "0"})
    def test_map_survives_checkpoint_restart_and_new_layers(self):
        def draw(op):
            result = s.turn(dict(name='Tom', role='author', post_only=True, ops=[op]))
            self.assertFalse(result.get('warnings'))

        s = load()
        self.place(s)
        s.fresh()
        with s.lock:
            sid = s.S['sid']
            s.said('Across the border', True, typed=True)
            draw(dict(op='add', kind='map', id='border', of=[-74, 42, -70, 46], w=52,
                      states=True, color={'Vermont': 'teal', 'New Hampshire': 'gold'},
                      cities=[dict(name='West bank', at=[-72.4, 43.7])]))
            s.S['next_save'] = 0
            s.checkpoint()
            self.assertFalse(s.S.get('save_error'))
            draw(dict(op='draw', id='border', cities=[dict(name='East bank', at=[-72.2, 43.7])]))
            s.start_board(end=True)
        s = load()
        self.place(s)
        s.fresh()
        with s.lock:
            s.start_board(resume=sid)
            draw(dict(op='draw', id='border', routes=[['West bank', 'East bank']]))
            self.assertIn('data-route', s.S['feed'][-1]['op']['svg'])
            self.assertNotIn('_scene', json.dumps(s.S['feed']))
            s.start_board(end=True)
            self.assertEqual(s.recent_talks()[0]['continued_from'], sid)

    def test_crash_replays_last_words_and_marks_after_checkpoint(self):
        s = load()
        self.place(s)
        s.fresh()
        sid = s.S['sid']
        s.said("At the checkpoint", True, typed=True)
        s.said("Just before the crash", True, typed=True)
        s.turn(dict(name='Tom', post_only=True, ops=[dict(op='title', text='Solar system')]))
        with open(Path(s.SESS, sid + '.jsonl'), 'ab') as f:
            f.write(b'{"partial"')
        new = load()
        self.place(new)
        new.fresh()
        with new.lock:
            self.assertFalse(new.recent_talks()[0]['finished'])
            new.start_board(resume=sid)
            self.assertEqual(new.S['heard'][-1]['text'], 'Just before the crash')
            self.assertEqual(new.S['slides'][0]['title'], 'Solar system')

    def test_legacy_records_are_recoverable_and_never_overwritten(self):
        s = load()
        self.place(s)
        s.fresh()
        sid = '1213-134500-8839'
        earlier = Path(s.SESS, sid + '.jsonl')
        events = [dict(t=0,k='op',op=dict(op='title',text='Trees')),
                  dict(t=3500,k='say',text='birches')]
        raw = ''.join(json.dumps(e) + '\n' for e in events)
        earlier.write_text(raw)
        self.assertFalse(s.recent_talks())
        self.assertEqual(s.recent_talks(True)[0]['title'], 'Trees')
        with s.lock:
            s.start_board(resume=sid)
            self.assertEqual(s.S['heard'][0]['text'], 'birches')
            self.assertEqual(s.S['slides'][0]['title'], 'Trees')
        self.assertEqual(earlier.read_text(), raw)
        with self.assertRaises(ValueError):
            s.restore('../unsafe')

    def test_locked_folder_does_not_block_ending_or_resuming(self):
        s = load()
        self.place(s)
        s.fresh()
        s.said('My first talk', True, typed=True)
        sid, folder = s.S['sid'], s.S['folder']
        Path(s.SESS, sid + '.pdf').write_bytes(b'handout')
        with s.lock, mock.patch.object(Path, 'rename', side_effect=PermissionError):
            s.start_board(end=True)
            self.assertEqual((folder / 'Slides.pdf').read_bytes(), b'handout')
            s.start_board(resume=sid)
            self.assertEqual(s.S['heard'][0]['text'], 'My first talk')

    def test_failed_write_does_not_clear_the_active_talk(self):
        s = load()
        self.place(s)
        s.fresh()
        s.said('Keep me', True, typed=True)
        with s.lock, mock.patch.object(s.library, 'save', side_effect=OSError('no space')):
            with self.assertRaises(OSError):
                s.start_board(end=True)
            self.assertEqual(s.S['heard'][0]['text'], 'Keep me')
            self.assertTrue(s.S['save_error'])

    def test_crash_while_private_discards_only_the_active_take(self):
        s = load()
        self.place(s)
        s.fresh()
        s.said('Test', True, typed=True)
        path = s.S['folder']
        s.private_set(True)
        (path / 'Recording 01.webm').write_bytes(b'test')
        new = load()
        self.place(new)
        new.private_leftovers()
        new.fresh()
        self.assertFalse(path.exists())
        self.assertEqual(new.recent_talks(True), [])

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

    def test_switching_back_off_retains_the_whole_replay(self):
        timeline = str(self.root / "sessions" / "native.jsonl")
        server = load(timeline=timeline)
        self.place(server)
        server.fresh()
        server.log("say", text="before")
        record = Path(server.SESS) / (server.S["sid"] + ".jsonl")
        self.assertTrue(record.is_file() and Path(timeline).is_file())
        server.private_set(True)
        self.assertTrue(Path(server.PRIVATE_MARK).is_file())
        server.log("say", text="during")
        self.assertNotIn("during", record.read_text())
        server.private_set(False)
        self.assertFalse(Path(server.PRIVATE_MARK).exists())
        server.log("say", text="after")
        self.assertIn("after", record.read_text())
        self.assertIn("before", record.read_text())
        self.assertIn("during", record.read_text())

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
