#!/bin/bash
# One turn of an author: hands in the operations given on standard input (a JSON list; may be empty) and waits for the next words.
#   tools/turn.sh NAME [author|proposer] [WHAT] <<'J'     (author unless told; a proposer's drawings are held as options for the author, see PROPOSER.md)
#   [{"op":"add","kind":"point","id":"p1","text":"..."}]
#   J
# It comes back at once, with whatever is new, unless WHAT gives a condition for waiting: "wait N" seconds, "words N", "pause" (the next pause or end of a sentence) or "until PHRASE [CAP seconds]".
# WHAT can also be "bye" on the last turn, "refs" to have the reference material listed again, or "see" for a picture of the board taken now. Prints what the server says: the new words, what else changed, any warnings.
NAME="${1:-A}"; ROLE="${2:-author}"; WHAT="${3:-}"; ARG4="${4:-}"; ARG5="${5:-}"
PORT="${SLIDES_PORT:-8830}"
OPS="$(cat)"; [ -z "$OPS" ] && OPS="[]"
. "$(dirname "$0")/py.sh"
TURN_OPS="$OPS" "$PY" - "$NAME" "$ROLE" "$WHAT" "$PORT" "$ARG4" "$ARG5" <<'PY'
import json, os, sys, urllib.request
name, role, what, port, arg4, arg5 = sys.argv[1:7]
raw = os.environ['TURN_OPS']   # passed through untouched: backslashes, quotes and dollar signs arrive as they were written
body = {'name': name, 'role': role}
try:
    ops = json.loads(raw)
    body['ops'] = [ops] if isinstance(ops, dict) else ops
except ValueError:
    body['ops_text'] = raw   # the server reads it more forgivingly, and says where it broke if it still cannot
if what in ('bye', 'refs', 'see'): body[what] = True   # "see": the picture's path is in the reply's a_picture_of_the_board
if ' ' in what:     # "words 10", or 'until PHRASE 20', given as one argument
    what, _, arg4 = what.partition(' ')
    last = arg4.rpartition(' ')
    if what == 'until' and last[0] and last[2].isdigit(): arg4, arg5 = last[0], last[2]
if what == 'listen': what = 'wait'
if what in ('wait', 'words', 'pause', 'until'): body['pull'] = what
if arg4: body['parg'] = arg4
if arg5: body['cap'] = arg5
try:
    r = json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%s/turn' % port, data=json.dumps(body).encode()), timeout=300).read())
except Exception as e:
    r = {'error': 'the slides server did not answer (%s). Wait a few seconds and call again; if it fails three times, stop.' % str(e)[:80]}
print(json.dumps(r, ensure_ascii=False))
PY
