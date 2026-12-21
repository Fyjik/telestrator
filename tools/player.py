#!/usr/bin/env python3
"""tools/player.py PORT SET.json: a stand-in watcher that gives written answers at a live agent's pace.
Each scene in SET.json may carry "answer": a list of pieces (or a file holding one). When its question
is asked, the first line goes out at 1.7 s and the rest is written out at RATE characters a second
(180, as measured from Astra), each thing going up as it is finished, exactly as a live answer does.
For filming a worked example without spending a model on it. Used by tools/scenes.cjs, AGENT=script."""
import json, os, sys, time
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))
from growing import Growing

port, scenes = sys.argv[1], json.load(open(sys.argv[2]))
rate = float(os.environ.get("RATE", 180))
base = "http://127.0.0.1:%s/" % port
plain = lambda s: "".join(c for c in (s or "").lower() if c.isalnum())


def ask(path, body=None):
    with urlopen(Request(base + path, data=json.dumps(body).encode() if body is not None else None), timeout=190) as r:
        return json.load(r)


def play(scene, look):
    pieces = scene["answer"] if isinstance(scene["answer"], list) else json.load(open(scene["answer"]))
    start, size = time.time(), 0

    def send(piece):
        if piece:
            got = ask("draw?look=" + look, piece)
            print(scene["name"], "+%.1f" % (time.time() - start), ",".join(piece), got.get("warnings") or "", flush=True)

    growing = Growing(send)
    for i, piece in enumerate(pieces):
        said = {}
        if i == 0 and piece.get("say"):                   # what the say tool does
            time.sleep(1.7)
            send({"say": piece["say"], "more": True, "keep": True})
            said = {"say"}
            time.sleep(1.5)
            start, size = start, int((time.time() - start) * rate)
        text = json.dumps({k: v for k, v in piece.items() if k not in said}, separators=(",", ":"))
        for n in range(24, len(text), 24):
            time.sleep(max(0, start + (size + n) / rate - time.time()))
            growing.feed(text[:n], fresh=i == 0)
        size += len(text)
        send(growing.rest({k: v for k, v in piece.items() if k not in said}))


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
