"""Exercise the launcher and Codex handshake without an account or microphone."""

import io
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tom
import go


class Startup(unittest.TestCase):
    def test_version_advice_uses_the_selected_client_and_is_optional(self):
        for version, old in (("0.174.0", True), ("0.177.1", False), ("0.180.0", False)):
            result = Mock(returncode=0, stdout="codex-cli " + version)
            with patch.object(go.subprocess, "run", return_value=result) as run, \
                 patch("sys.stdout", new_callable=io.StringIO) as out:
                go.check_version("chosen")
                self.assertEqual(run.call_args.args[0], ["chosen", "--version"])
                self.assertIn(version, out.getvalue())
                self.assertEqual("Check for an update" in out.getvalue(), old)
        with patch.object(go.subprocess, "run", side_effect=OSError()), \
             patch("sys.stdout", new_callable=io.StringIO) as out:
            go.check_version("unavailable")
            self.assertIn("version unknown", out.getvalue())

    def test_mac_finds_bundled_cli_even_without_a_shell_shortcut(self):
        path = os.path.join("/Applications", "ChatGPT.app", "Contents", "Resources", "codex-cli",
                            "CodexCLI.app/Contents/MacOS/codex")
        with patch.object(go, "MAC", True), patch.object(go, "WIN", False), \
             patch.object(go.os.path, "isfile", side_effect=lambda p: p == path):
            self.assertEqual(go.find_codex(), path)

    def choose(self, requested, tiers):
        bridge = tom.fast_agent
        session = bridge._Session()
        self.addCleanup(session.stop)
        sol = {"id": "gpt-6.2-sol", "serviceTiers": [{"id": t} for t in tiers]}

        def request(method, params):
            if method == "model/list":
                return {"data": [sol]}
            if method == "thread/start":
                return dict(params, thread={"id": "connected"})
            return {}

        with patch.dict(os.environ, TOM_TIER=requested), \
             patch.object(bridge, "_launch", return_value=Mock(stdout=io.StringIO())), \
             patch.object(session, "_send"), patch.object(session, "_request", request):
            session.prepare("draw", "auto")
        return session.model, session.tier

    def test_fast_picker_name_is_priority_even_if_ultrafast_is_offered(self):
        self.assertEqual(self.choose("fast", ["ultrafast", "priority"]),
                         ("gpt-6.2-sol", "priority"))
        self.assertEqual(self.choose("", ["ultrafast", "priority"]),
                         ("gpt-6.2-sol", "ultrafast"))

    def test_standard_only_account_works_in_auto_and_explains_an_explicit_failure(self):
        self.assertEqual(self.choose("", []), ("gpt-6.2-sol", "default"))
        with self.assertRaisesRegex(tom.fast_agent.AgentError, "Remove TOM_TIER"):
            self.choose("fast", [])

    def test_failed_handshake_never_registers_an_author(self):
        app = tom.Tom(port=0, commons=False, private=True)
        with patch.object(tom.fast_agent, "available", return_value=True), \
             patch.object(tom.fast_agent, "warmup", side_effect=RuntimeError("no speed")), \
             patch.object(tom.subprocess, "Popen") as launch, \
             patch.object(app, "request", return_value={"talk": "test"}) as send:
            launch.return_value.poll.return_value = None
            with self.assertRaisesRegex(RuntimeError, "no speed"):
                app.start()
            self.assertNotIn("turn", [call.args[0] for call in send.call_args_list])

    def test_server_or_unrelated_agent_alone_is_never_ready(self):
        proc = Mock()
        proc.poll.return_value = None
        pending = {"agents": {"K": {"role": "aide"}}}
        with patch.object(go, "state", return_value=pending):
            self.assertFalse(go.wait_for(1, proc, 0, want_author=True))
        ready = {"author": "Tom", "agents": {"Tom": {"engine": {
            "model": "gpt-6.2-sol", "tier": "priority"}}}}
        with patch.object(go, "state", side_effect=[pending, ready]), patch.object(go.time, "sleep"):
            self.assertEqual(go.wait_for(1, proc, 2, want_author=True), ready)
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            go.say_engine(ready)
            self.assertIn("gpt-6.2-sol at Fast", out.getvalue())
