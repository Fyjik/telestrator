"""Exercise the private Commons preview and the handoff to the projector offline."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]), *sys.path]):
    import picture_search
    import tom


class PictureSearchTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.file = root / "pictures" / "c-0123456789.jpg"
        self.file.parent.mkdir()
        self.file.write_bytes(b"local preview fixture")
        self.hit = dict(
            found=True,
            src="pic/" + self.file.name,
            credit="Wikimedia Commons · Example, CC BY 4.0",
            source="https://commons.wikimedia.org/wiki/File:Harbor.jpg",
            ratio=1.5,
            what="Harbor",
            about="Two vessels entering the harbor",
            others=["Harbor plan.jpg"],
        )
        self.fetch = Mock(return_value=self.hit)
        self.enterContext(patch.object(tom, "ROOT", root))
        self.enterContext(patch.object(tom.Tom, "request", self.fetch))
        # Hold the worker until the test chooses to deliver its result.
        self.thread = self.enterContext(
            patch.object(picture_search, "threading")
        ).Thread
        self.use_board(tom.Tom(commons=True))

    def use_board(self, app):
        self.app = app
        app.issues = []
        app.sid = "test"
        app.request = self.board = Mock(return_value={})

    def turn(self, *ops, inspect=None):
        with patch.object(
            tom.fast_agent, "generate", return_value=json.dumps(ops)
        ) as gen:
            self.app._turn({"heardThrough": 1, "new": "Private lecture"}, inspect)
        return gen.call_args.args[2], gen.call_args.kwargs["images"]

    def finish(self):
        self.thread.return_value.start.assert_called_once_with()
        args = self.thread.call_args.kwargs
        args["target"](*args["args"])

    def test_source_file_distinguishes_images_from_background_reading(self):
        path = self.file.parent / "events.jsonl"
        link = "https://commons.wikimedia.org/wiki/File:Chart.jpg"
        input_data = dict(
            speech="private words",
            picture_results=[dict(source="unused photo")],
            web_results=[
                dict(sources=[dict(url="https://example.org/p", title="Study")])
            ],
        )
        image = dict(kind="image", source=link, credit="Artist · CC BY", byline="")
        path.write_text(json.dumps(dict(event="input", payload=input_data)) + "\n")
        with path.open("a") as f:
            for _ in range(2):
                print(json.dumps(dict(event="op", op=image)), file=f)
            print("{", file=f)
        out = tom.source_notes(path)
        data = out.read_text()
        self.assertEqual(data.count(link), 1)
        for term in (
            "Artist · CC BY",
            "may be unused",
            "Study",
            "https://example.org/p",
        ):
            self.assertIn(term, data)
        self.assertNotIn("private words", data)
        self.assertNotIn("unused photo", data)
        with self.assertRaises(FileExistsError):
            tom.source_notes(path)

    def test_full_source_is_independent_of_optional_projected_byline(self):
        op = {"op": "search", "q": "  harbor   maps ", "index": 2}
        self.turn(op, op)
        self.thread.assert_called_once()
        self.fetch.assert_not_called()
        pending, images = self.turn()
        self.assertIn("searching", pending)
        self.assertFalse(images)
        self.finish()
        path = urlsplit(self.fetch.call_args.args[0])
        self.assertEqual(path.path, "picture")
        self.assertEqual(
            parse_qs(path.query),
            {"q": ["harbor maps"], "where": ["commons"], "n": ["1"]},
        )
        data, images = self.turn()
        self.assertEqual(images, [self.file])
        (item,) = data["picture_results"]
        self.assertTrue(item["preview"])
        self.assertEqual(item["source"], self.hit["source"])
        ref = item["ref"]
        self.assertEqual(data["image_order"], [ref])
        self.assertNotIn(str(self.file), json.dumps(data))
        self.assertFalse(self.turn()[1])
        self.assertEqual(self.turn(inspect=(ref, 1))[1], [self.file])
        self.board.assert_not_called()

        show = dict(
            op="add",
            kind="image",
            id="plate",
            ref=ref,
            src="other",
            credit="other",
            ratio=2,
        )
        self.turn(show)
        (projected,) = self.board.call_args.args[1]["ops"]
        for key in ("src", "credit", "ratio"):
            self.assertEqual(projected[key], self.hit[key])
        self.assertTrue(projected["framed"])
        self.assertEqual(projected["source"], self.hit["source"])
        self.assertEqual(projected["byline"], "")
        self.turn(
            dict(show, id="detail", crop=[0, 0, 0.5, 1], byline="  Harbor   Archive ")
        )
        (detail,) = self.board.call_args.args[1]["ops"]
        self.assertNotIn("ratio", detail)
        self.assertEqual(detail["credit"], self.hit["credit"])
        self.assertEqual(detail["byline"], "Harbor Archive")
        self.fetch.assert_called_once()

    def test_invalid_query_or_rank_never_starts_a_worker(self):
        for op in (
            dict(q=""),
            dict(q="a@example.org"),
            dict(q="word " * 13),
            dict(q="harbor", index=True),
            dict(q="harbor", index=13),
        ):
            with self.subTest(op=op):
                self.assertTrue(self.app.search.start(op))
        self.thread.assert_not_called()
        self.fetch.assert_not_called()

    def test_bad_results_are_unavailable_and_release_pending_slot(self):
        cases = [
            None,
            {"found": False},
            dict(self.hit, src="pic/../other.jpg"),
            dict(self.hit, src="pic/c-aaaaaaabcd.jpg"),
            dict(self.hit, source=""),
        ]
        cases.extend(
            {k: v for k, v in self.hit.items() if k != key}
            for key in ("credit", "ratio", "what")
        )
        for result in cases:
            with self.subTest(result=result):
                self.use_board(tom.Tom(commons=True))
                self.thread.reset_mock()
                self.fetch.return_value = result
                self.turn(dict(op="search", q="harbor"))
                self.finish()
                data, images = self.turn()
                self.assertTrue(data["picture_results"][0]["unavailable"])
                self.assertFalse(images)
                self.assertNotIn("web_pictures", data)
                self.assertNotIn("searching", data)
        self.board.assert_not_called()

    def test_unknown_id_is_not_projected(self):
        self.turn(dict(op="add", kind="image", ref="commons-999", id="missing"))
        self.assertTrue(self.app.issues)
        self.board.assert_not_called()
        self.fetch.assert_not_called()

    def test_edit_cannot_replace_the_source_with_an_arbitrary_url(self):
        self.turn(dict(op="edit", id="plate", src="https://example.org/bad.png"))
        for message in self.board.call_args_list:
            for op in message.args[1]["ops"]:
                self.assertNotIn("src", op)

    def test_search_can_be_explicitly_disabled(self):
        self.assertIsNotNone(tom.Tom().search)
        self.use_board(tom.Tom(commons=False))
        self.assertIsNone(self.app.search)
        self.turn(dict(op="search", q="harbor"))
        self.assertTrue(self.app.issues)
        self.turn(dict(op="add", kind="image", ref="commons-1", id="missing"))
        self.thread.assert_not_called()
        self.fetch.assert_not_called()
        self.board.assert_not_called()


class BackgroundResults(unittest.TestCase):
    def test_parallel_evidence_does_not_block_or_draw(self):
        import threading
        from PIL import Image
        import web_notes

        with tempfile.TemporaryDirectory() as root:
            notify = threading.Event()
            release = threading.Event()
            seen = threading.Event()
            search = picture_search.PictureSearch(Mock(), Path(root))
            search.root.mkdir()
            search.wake = notify.set
            hits = []
            for i in range(3):
                name = f"c-{i:010x}.png"
                Image.new("RGB", (50, 32), ("#822", "#272", "#228")[i]).save(
                    search.root / name
                )
                hits.append(
                    dict(
                        src="pic/" + name,
                        credit="An artist",
                        what=name,
                        source="https://commons.wikimedia.org/wiki/File:" + name,
                        ratio=1.5625,
                    )
                )
            search.request.return_value = {"matches": hits}

            def lookup(q):
                seen.set()
                release.wait(4)
                return {
                    "answer": "Notes",
                    "sources": [{"title": "Source", "url": "https://example.org/"}],
                }

            with patch.object(web_notes, "lookup", side_effect=lookup) as web:
                try:
                    search.start({"op": "research", "q": "public subject"})
                    self.assertTrue(seen.wait(2))
                    search.start({"op": "search", "q": "boats"})
                    self.assertTrue(notify.wait(3))
                    packet = {}
                    attach = Mock(return_value=True)
                    search.collect(packet, attach)
                    self.assertNotIn("web_results", packet)
                    self.assertEqual(len(packet["picture_results"]), 3)
                    attach.assert_called_once()
                    self.assertIn("Left to right", attach.call_args.args[2])
                    self.assertTrue(attach.call_args.args[0].is_file())
                    op = dict(ref=packet["picture_results"][2]["ref"])
                    self.assertTrue(search.use(op))
                    self.assertEqual(op["src"], hits[2]["src"])
                    self.assertEqual(len(search.pending), 1)
                    notify.clear()
                finally:
                    release.set()
                self.assertTrue(notify.wait(2))
                search.collect(packet, attach)
                web.assert_called_once_with("public subject")
                self.assertEqual(
                    packet["web_results"][0]["sources"][0]["title"], "Source"
                )
                self.assertFalse(search.pending)
                self.assertFalse(search.ready.qsize())

    def test_tools_and_references_can_be_switched_off_independently(self):
        with (
            patch.object(
                tom.fast_agent,
                "generate",
                return_value='[{"op":"research","q":"weather"}]',
            ),
            patch.object(picture_search.web_notes, "lookup") as lookup,
        ):
            app = tom.Tom(commons=False)
            app.sid = "sid"
            app.issues = []
            app._turn({"heardThrough": 1, "new": "Here is a private talk."})
            self.assertTrue(app.issues)
            self.assertNotIn("web_results", app.system)
            self.assertNotIn("picture_results", app.system)
            lookup.assert_not_called()
