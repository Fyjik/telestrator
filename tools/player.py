#!/usr/bin/env python3
"""tools/player.py PORT SET.json: a stand-in watcher that gives written answers at a live agent's pace.
Each scene in SET.json may carry "answer": the lines of an answer, or a file holding them. When its
question is asked they are written out at RATE characters a second (180, as measured from Astra),
beginning after 1.7 s, and each happens as it is finished, exactly as a live answer does.
For filming a worked example without spending a model on it. Used by tools/scenes.cjs, AGENT=script."""
import json, os, sys, time
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lines import Lines, carry

port, scenes = sys.argv[1], json.load(open(sys.argv[2]))
rate = float(os.environ.get("RATE", 180))
base = "http://127.0.0.1:%s/" % port
plain = lambda s: "".join(c for c in (s or "").lower() if c.isalnum())


def ask(path, body=None):
    with urlopen(Request(base + path, data=json.dumps(body).encode() if body is not None else None), timeout=190) as r:
        return json.load(r)


def play(scene, look):
    text = scene["answer"] if "\n" in scene["answer"] else Path(scene["answer"]).read_text(encoding="utf-8")
    start, pen = time.time(), {}

    def send(piece):
        got = ask("draw?look=" + look, carry(pen, piece))
        print(scene["name"], "+%.1f" % (time.time() - start), ",".join(piece), got.get("warnings") or "", flush=True)

    lines = Lines(send, lambda text: print(scene["name"], "unreadable:", text[:200], flush=True))
    for n in range(0, len(text), 24):
        time.sleep(max(0, start + 1.7 + n / rate - time.time()))
        lines.feed(text[n:n + 24])
    lines.end()
    ask("draw?look=" + look, {"skip": True})


try:
    while True:
        look = ask("next?who=S&stream=1&wait=120")
        if look.get("stop"):
            break
        if look.get("none") or look.get("so_far") or look.get("why") == "glance":
            continue
        scene = next((s for s in scenes if plain(s.get("say")) == plain(look.get("said"))), None)
        if not scene or "answer" not in scene:
            print("no written answer for", repr(look.get("said")), look.get("why"), flush=True)
            ask("draw?look=" + look["look"], {"skip": True})
            continue
        play(scene, look["look"])
except KeyboardInterrupt:
    pass
