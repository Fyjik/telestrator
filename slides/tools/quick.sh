#!/bin/bash
# tools/quick.sh NAME WHAT ... : the quick, passing layer. Put up at once, without waiting for a turn; it stays long enough to be seen and leaves by itself.
#   Pointing (at whatever on the board says those words, or the thing or part with that id):
#     tools/quick.sh K highlight "triangle of Koch"            a marker dragged over it (also scribble, ring, underline, box, arrow, star)
#     tools/quick.sh K laser "AV node" for 5                   a soft glowing pointer on it;  spotlight: the rest of the board dims round it
#     tools/quick.sh K ring ecg "the long pause" size 1.5      a ring with a short note beside it; "size" 0.5 to 3 makes the mark bigger or finer
#   Passing things beside the board's work:
#     tools/quick.sh K note "26s vs 1s a head" near coins      a post-it in the board's look, peeled away when its time is up
#     tools/quick.sh K label "posterior" near his              a few words set beside a thing, faded away after
#     tools/quick.sh K icon ship near map                      a small icon from the look's pack beside a thing
#     tools/quick.sh K say "It's pronounced Wooster."    the same aloud, when the moment wants to be heard ("alice" after it for another voice)
#     tools/quick.sh K reply "I read it: the bubble is what you still judge"    Tom talks back when someone speaks to him: written in flowing ink, then it sinks into the page
#   "for N" sets the seconds it stays (marks 7, notes 9, labels and icons 7 by default); "near WORDS OR ID" says beside what.
#   tools/quick.sh K <<'J'                                     or any operations as a JSON list, each at once at the quick pen's pace:
#   [{"op":"add","kind":"art","id":"q1","life":8,"leave":"slide","at":"right of map","w":20,"svg":"..."}]   "life": seconds; "leave": fade | peel | slide | rub
#   J
# Prints only what was put up and any warnings: the words still come with your turns (or the stream). SLIDES_PORT picks the board.
NAME="${1:-A}"; PORT="${SLIDES_PORT:-8830}"
if [ -n "$2" ]; then OPS=""; else OPS="$(cat)"; fi
. "$(dirname "$0")/py.sh"
QOPS="$OPS" "$PY" -I - "$PORT" "$@" <<'PY'
import json, os, random, sys, time, urllib.request
port, name, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
raw = os.environ.get('QOPS', '')
MARKS = ('ring', 'highlight', 'scribble', 'underline', 'double', 'box', 'arrow', 'star', 'bracket', 'laser', 'spotlight', 'check', 'cross', 'strike')
if rest:
    what, args, opt = rest[0], [], {}
    i = 1
    while i < len(rest):     # "for N", "size K", "near X" anywhere after WHAT
        if rest[i] in ('for', 'size', 'near') and i + 1 < len(rest):
            opt[rest[i]] = rest[i + 1]; i += 2
        else:
            args.append(rest[i]); i += 1
    def num(k, d):
        try: return max(1.0, min(120.0, float(opt[k])))
        except (KeyError, ValueError): return d
    n = 'q%d' % (int(time.time() * 10) % 100000)
    near = opt.get('near')
    at = {'at': 'right of ' + near} if near else {}
    if what in MARKS:
        on = args[0] if args else (near or '')
        mk = {'op': 'mark', 'on': on, 'how': what, 'secs': num('for', 7), 'fast': True}
        if 'size' in opt:
            try: mk['size'] = max(.5, min(3.0, float(opt['size'])))
            except ValueError: pass
        ops = [mk]
        if len(args) > 1:
            ops.append({'op': 'add', 'kind': 'text', 'id': n, 'text': args[1], 'at': 'right of ' + on, 'size': 'medium', 'life': num('for', 7), 'fast': True, 'enter': 'fade', 'color': 'gold'})
    elif what == 'note':
        ops = [dict({'op': 'add', 'kind': 'text', 'id': n, 'text': args[0] if args else '', 'card': 'sticky', 'tilt': round(random.uniform(-4, 4), 1), 'size': 'medium', 'w': 26, 'life': num('for', 9), 'leave': 'peel', 'fast': True, 'enter': 'stamp'}, **(at or {'at': 'top right'}))]
    elif what == 'label':
        ops = [dict({'op': 'add', 'kind': 'text', 'id': n, 'text': args[0] if args else '', 'size': 'medium', 'life': num('for', 7), 'leave': 'fade', 'fast': True, 'enter': 'fade', 'color': 'gold'}, **(at or {'at': 'right'}))]
    elif what == 'reply':     # Tom talks back, in flowing ink that soaks into the page once read
        ops = [dict({'op': 'reply', 'text': args[0] if args else ''}, **({'for': num('for', 8)} if 'for' in opt else {}), **({'near': near} if near else {}))]
    elif what == 'say':     # aloud, through the speakers, at the next gap in the talk
        ops = [{'op': 'say', 'text': args[0] if args else '', **({'voice': args[1]} if len(args) > 1 else {})}]
    elif what == 'icon':
        ops = [dict({'op': 'add', 'kind': 'icon', 'id': n, 'name': args[0] if args else '', 'w': 9, 'life': num('for', 7), 'leave': 'fade', 'fast': True, 'enter': 'stamp'}, **(at or {'at': 'right'}))]
    else:     # the old form: quick.sh NAME HOW "WORDS" ["NOTE"], for any mark the board knows
        ops = [{'op': 'mark', 'on': args[0] if args else '', 'how': what, 'secs': num('for', 7), 'fast': True}]
        if len(args) > 1:
            ops.append({'op': 'add', 'kind': 'text', 'id': n, 'text': args[1], 'at': 'right of ' + args[0], 'size': 'medium', 'life': num('for', 7), 'fast': True, 'enter': 'fade', 'color': 'gold'})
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
if isinstance(r, dict) and not r.get('error') and 'n' in globals():
    r['id'] = n     # its id, to erase or move it before its time is up
print(json.dumps(r, ensure_ascii=False))
PY
