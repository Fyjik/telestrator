#!/bin/bash
# One turn of a scribe: hands in the operations given on standard input (a JSON list; may be empty) and waits for the next words.
#   tools/turn.sh NAME [scribe|aide|standby] <<'J'
#   [{"op":"add","kind":"point","id":"p1","text":"..."}]
#   J
# A third argument: "bye" on the last turn, "board" to be given the whole board again, or "more" (come back within two seconds: for adding to a drawing over several turns). Prints what the server says: the new words, what else changed, any warnings.
NAME="${1:-A}"; ROLE="${2:-scribe}"; BYE="${3:-}"
PORT="${SLIDES_PORT:-8830}"
OPS="$(cat)"; [ -z "$OPS" ] && OPS="[]"
python3 - "$NAME" "$ROLE" "$BYE" "$PORT" <<PY
import json, sys, urllib.request
name, role, bye, port = sys.argv[1:5]
raw = '''$(printf '%s' "$OPS" | sed "s/'''/ /g")'''
try:
    ops = json.loads(raw)
    if isinstance(ops, dict): ops = [ops]
    bad = None
except ValueError as e:
    ops, bad = [], 'your operations were not valid JSON (%s): nothing was drawn. Send a JSON list.' % str(e)[:80]
body = {'name': name, 'role': role, 'ops': ops}
if bye == 'bye': body['bye'] = True
if bye == 'board': body['board'] = True
if bye == 'more': body['wait'] = 1.5   # the artist, in the middle of a drawing: come straight back with whatever has been said
if bad: body['wait'] = 0.1
try:
    r = json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%s/turn' % port, data=json.dumps(body).encode()), timeout=300).read())
except Exception as e:
    r = {'error': 'the slides server did not answer (%s). Wait a few seconds and call again; if it fails three times, stop.' % str(e)[:80]}
if bad: r['warnings'] = [bad] + r.get('warnings', [])
print(json.dumps(r, ensure_ascii=False))
PY
