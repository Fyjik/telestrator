"""Exercise the search helper offline, including privacy and missing citations."""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]), *sys.path]):
    import web_notes


class WebNotesTests(unittest.TestCase):
    def setUp(self):
        self.session = self.enterContext(patch.object(web_notes.fast_agent, "_Session")).return_value
        self.session.searches = [{"type": "webSearch"}]
        self.cite = dict(title="Climate", url="https://example.org/a")
        self.result = dict(answer="Some fact. ([Source](https://example.org/a))",
                           sources=[self.cite, self.cite.copy()])
        self.session.turn.return_value = json.dumps(self.result)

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
        self.session.prepare.assert_not_called()

    def test_public_note_uses_signed_in_session(self):
        with patch.dict(os.environ, OPENAI_API_KEY=""):
            out = web_notes.lookup("  Pacific   Ocean")
        self.assertFalse(web_notes.fast_agent._Session.call_args.kwargs["personal"])
        self.session.turn.assert_called_once_with("Pacific Ocean", None, None)
        self.session.stop.assert_called_once()
        self.assertEqual(out["sources"], [self.cite])
        self.assertEqual(out["answer"], "Some fact. (Source)")

    def test_requires_search_and_citation(self):
        self.session.searches = []
        self.assertTrue(web_notes.lookup("weather")["unavailable"])
        self.session.searches = [{}]
        for refs in ([], [dict(url="javascript:bad")], [dict(url="https://name@site.test")], [None]):
            self.session.turn.return_value = json.dumps(dict(self.result, sources=refs))
            self.assertTrue(web_notes.lookup("weather")["unavailable"])

    def test_errors_are_private_and_close_the_session(self):
        for exc in (TimeoutError("private"), web_notes.Empty(), web_notes.fast_agent.AgentError("private")):
            self.session.turn.side_effect = exc
            out = web_notes.lookup("weather")
            self.assertTrue(out["unavailable"])
            self.assertNotIn("private", str(out))
            self.session.stop.assert_called()
