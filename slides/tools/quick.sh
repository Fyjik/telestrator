#!/bin/bash
# tools/quick.sh NAME [HOW "WORDS OR ID" ["NOTE"]]  : a passing mark, put up at once without waiting for a turn, and gone by itself after a few seconds.
#   tools/quick.sh K ring "triangle of Koch"          ring (or highlight, underline, arrow, box, star) whatever on the board says those words, or the thing with that id
#   tools/quick.sh K arrow ecg "the long pause"        an arrow at it with a short note beside, both gone after six seconds
#   tools/quick.sh K <<'J'                             or any operations as a JSON list: each goes up at once at the quick pen's pace,
#   [{"op":"add","kind":"art","id":"q1","life":6,"at":"right of map","w":20,"svg":"..."}]      "life": seconds before it fades away by itself
#   J
# Prints only what was put up and any warnings: the words still come with your turns (or the stream). SLIDES_PORT picks the board.
NAME="${1:-A}"; HOW="${2:-}"; ON="${3:-}"; NOTE="${4:-}"; PORT="${SLIDES_PORT:-8830}"
if [ -n "$HOW" ]; then OPS=""; else OPS="$(cat)"; fi
QOPS="$OPS" python3 -I - "$NAME" "$HOW" "$ON" "$NOTE" "$PORT" <<'PY'
import json, os, sys, time, urllib.request
name, how, on, note, port = sys.argv[1:6]
raw = os.environ.get('QOPS', '')
if how:
    n = 'q%d' % (int(time.time() * 10) % 100000)
    ops = [{'op': 'mark', 'on': on, 'how': how, 'secs': 6, 'fast': True}]
    if note:
        ops.append({'op': 'add', 'kind': 'text', 'id': n, 'text': note, 'at': 'right of ' + on, 'size': 'medium', 'life': 6, 'fast': True, 'enter': 'fade', 'color': 'gold'})
    body = {'name': name, 'role': 'author', 'ops': ops}
else:
    body = {'name': name, 'role': 'author'}
    try:
        o = json.loads(raw or '[]'); o = [o] if isinstance(o, dict) else o
        body['ops'] = [dict(x, fast=x.get('fast', True)) if isinstance(x, dict) else x for x in o]
    except ValueError:
        body['ops_text'] = raw
body['post_only'] = True
try:
    r = json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%s/turn' % port, data=json.dumps(body).encode()), timeout=20).read())
except Exception as e:
    r = {'error': 'the slides server did not answer (%s)' % str(e)[:80]}
print(json.dumps(r, ensure_ascii=False))
PY
