"""Exercise the search helper offline, including privacy and missing citations."""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]), *sys.path]):
    import web_notes


class WebNotesTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, OPENAI_API_KEY="dummy-test-key"))
        self.send = self.enterContext(patch.object(web_notes, "urlopen"))
        self.cite = dict(
            type="url_citation", title="Climate", url="https://example.org/a"
        )
        self.part = dict(
            type="output_text",
            text="Some fact. ([Source](https://example.org/a))",
            annotations=[self.cite, self.cite.copy()],
        )
        self.call = dict(type="web_search_call", status="completed")
        self.result = dict(
            status="completed",
            output=[self.call, dict(type="message", content=[self.part])],
        )
        self.send.return_value.__enter__.return_value.read.side_effect = lambda n: (
            json.dumps(self.result).encode()
        )

    def test_public_keywords_only(self):
        for q in [
            "",
            "  ",
            "word " * 13,
            "https://example.org",
            "a@example.org",
            "1" * 97,
            "sk-example",
            "data\nfrom a speaker",
            {"audio": "secret"},
        ]:
            self.assertTrue(web_notes.lookup(q)["unavailable"])
        with patch.dict(os.environ, OPENAI_API_KEY=""):
            self.assertTrue(web_notes.lookup("weather")["unavailable"])
        self.send.assert_not_called()

    def test_public_note(self):
        out = web_notes.lookup("  Pacific   Ocean")
        request = self.send.call_args.args[0]
        body = json.loads(request.data)
        self.assertFalse(body["store"])
        self.assertEqual(body["input"], "Pacific Ocean")
        self.assertNotIn("dummy-test-key", str(body))
        self.assertEqual(body["tools"][0]["type"], "web_search")
        self.assertEqual(len(out["sources"]), 1)
        self.assertEqual(out["sources"][0]["url"], self.cite["url"])
        self.assertEqual(out["answer"], "Some fact. (Source)")

    def test_requires_search_and_citation(self):
        self.call["status"] = "failed"
        self.assertTrue(web_notes.lookup("weather")["unavailable"])
        self.call["status"] = "completed"
        for annotations in (
            [],
            [dict(self.cite, url="javascript:bad")],
            [dict(self.cite, url="https://name@site.test")],
        ):
            self.part["annotations"] = annotations
            self.assertTrue(web_notes.lookup("weather")["unavailable"])

    def test_network_errors_are_private(self):
        for exc in (
            TimeoutError("dummy-test-key"),
            HTTPError("https://example.org", 429, "dummy-test-key", {}, None),
        ):
            self.send.side_effect = exc
            out = web_notes.lookup("weather")
            self.assertTrue(out["unavailable"])
            self.assertNotIn("dummy-test-key", str(out))

    def test_wall_timeout(self):
        with (
            patch.object(web_notes, "Queue") as queue,
            patch.object(web_notes, "Thread"),
        ):
            queue.return_value.get.side_effect = web_notes.Empty
            self.assertTrue(web_notes.lookup("weather")["unavailable"])
            self.assertLess(queue.return_value.get.call_args.kwargs["timeout"], 15)
