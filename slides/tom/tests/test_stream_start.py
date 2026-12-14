"""Start the real board and streaming author against an offline Codex client."""

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest


def client(args):
    if args == ["login", "status"]:
        return
    if args == ["features", "list"]:
        print("shell_tool     stable  true")
        print("apps           stable  true")
        print("computer_use   stable  true")
        return
    if args[-3:] == ["mcp", "list", "--json"]:
        assert "apps" in args and "computer_use" in args
        print('[{"name":"test_apps"}]')
        return
    assert args[0] == "app-server"
    restricted = Path(os.environ["CODEX_HOME"], "no-search").exists()
    assert ('web_search="disabled"' if restricted else 'web_search="live"') in args
    assert ("shell_tool" in args) == restricted and "pets" not in args
    assert "mcp_servers.node_repl.enabled=false" not in args
    assert "mcp_servers.test_apps.enabled=false" in args
    if Path(os.environ["CODEX_HOME"], "broken").exists():
        sys.exit("SQLite (code: 14) unable to open database file /private/path")

    def emit(**fields):
        print(json.dumps(fields), flush=True)

    mode = Path(os.environ["CODEX_HOME"], "mode")
    problem = mode.read_text() if mode.exists() else ""
    for line in sys.stdin:
        req = json.loads(line)
        method = req["method"]
        result = {}
        if method == "initialized":
            continue
        if method == "model/list":
            tiers = [{"id": "priority"}] if problem else []
            result = {"data": [{"id": "gpt-6.2-sol", "serviceTiers": tiers}]}
        if method == "thread/start":
            result = {"model": "gpt-6.2-sol", "thread": {"id": "one"}}
            if problem != "downgrade":
                result["serviceTier"] = req["params"]["serviceTier"]
        if method == "turn/start":
            if problem == "refuse" and req["params"]["serviceTier"]:
                emit(id=req["id"], error={"message": "The priority service tier is not available on your plan."})
                continue
            assert json.loads(req["params"]["input"][0]["text"]) == {"_warmup": True}
            time.sleep(0.7)   # longer than one launcher poll
            Path(os.environ["CODEX_HOME"], "replied").touch()
            emit(method="turn/started", params=dict(threadId="one", turn=dict(id="t")))
            emit(method="item/completed", params=dict(threadId="one", turnId="t",
                 item=dict(type="agentMessage", id="m", text='{"ready":true}')))
            emit(method="turn/completed", params=dict(threadId="one", turn=dict(id="t", status="completed")))
        emit(id=req["id"], result=result)


class Launch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="board test ")
        self.addCleanup(tmp.cleanup)
        root = self.root = Path(tmp.name)
        source = Path(__file__).resolve().parents[2]
        (root / "tom").mkdir()
        for pattern in ("*.py", "tom/*.py", "lucide.json"):
            for item in source.glob(pattern):
                shutil.copy(item, root / item.relative_to(source))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = str(sock.getsockname()[1])
        stub = root / ("codex.cmd" if os.name == "nt" else "codex")
        command = f'"{sys.executable}" -B "{Path(__file__).resolve()}" --client'
        stub.write_text(("@echo off\n" + command + " %*\n") if os.name == "nt"
                        else ('#!/bin/sh\nexec ' + command + ' "$@"\n'))
        stub.chmod(0o700)
        self.env = dict(os.environ, CODEX=str(stub), CODEX_HOME=str(root),
                        TOM_MODEL="auto", TOM_TIER="", SLIDES_DECK="0", TELE_PERSONAL_TOOLS="0")

    def go(self, *args):
        cmd = [sys.executable, "-B", str(self.root / "go.py"), "--port", self.port, *args]
        return subprocess.run(cmd, env=self.env, timeout=35, text=True, capture_output=True)

    def test_no_search_reaches_the_real_client(self):
        (self.root / "no-search").touch()
        try:
            run = self.go("--no-open", "--author", "codex", "--no-search")
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        finally:
            if (self.root / ".go.json").exists():
                self.go("stop")

    def test_waits_for_real_reply_before_offer_to_start(self):
        try:
            run = self.go("--no-open", "--author", "codex", "--private")
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertTrue((self.root / "replied").exists())
            self.assertIn("gpt-6.2-sol at Standard", run.stdout)
        finally:
            if (self.root / ".go.json").exists():
                self.go("stop")

    def test_automatic_retry_at_standard_on_refused_or_missing_tier(self):
        for issue in ["downgrade", "refuse"]:
            with self.subTest(issue=issue):
                (self.root / "mode").write_text(issue)
                try:
                    run = self.go("--no-open", "--author", "codex", "--private")
                    self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                    self.assertIn("at Standard speed", run.stdout)
                    self.assertIn("faster speed was unavailable", run.stdout)
                finally:
                    if (self.root / ".go.json").exists():
                        self.go("stop")

    def test_no_substitution_for_explicit_fast(self):
        self.env["TOM_TIER"] = "fast"
        (self.root / "mode").write_text("refuse")
        run = self.go("--no-open", "--author", "codex", "--private")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("rejected the requested speed", run.stdout)
        self.assertNotIn("FOR THE PERSON", run.stdout)

    def test_broken_database_has_a_reason_and_no_success_message(self):
        (self.root / "broken").touch()
        run = self.go("--no-open", "--author", "codex", "--private")
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("SQLite 14", run.stdout)
        self.assertNotIn("/private/path", run.stdout)
        self.assertNotIn("FOR THE PERSON", run.stdout)
        self.assertFalse((self.root / ".go.json").exists())


if __name__ == "__main__":
    if sys.argv[1:2] == ["--client"]:
        client(sys.argv[2:])
    else:
        unittest.main()
