#!/bin/bash
# tools/words.sh NAME : the talk as it is spoken, one settled phrase per line ("[12.3s] the words"), until the talk stops. Any agent can run it,
# read it, or tail it; a Claude agent can run it under its Monitor tool so phrases arrive while it works. With NAME, the author's own turns then
# leave out what this stream has already given it. SLIDES_PORT picks the board (default 8830).
NAME="${1:-}"; PORT="${SLIDES_PORT:-8830}"
. "$(dirname "$0")/py.sh"
"$PY" -I -u - "$NAME" "$PORT" <<'PY'
import json, sys, time, urllib.request
name, port = sys.argv[1], sys.argv[2]
after, talk = None, None
while True:
    try:
        if after is None:     # begin at the present: what was said before comes with the first turn
            r = json.loads(urllib.request.urlopen('http://127.0.0.1:%s/words?after=999999&wait=0' % port, timeout=10).read()); after, talk = r['next'], r['talk']
        r = json.loads(urllib.request.urlopen('http://127.0.0.1:%s/words?after=%d&wait=25&name=%s' % (port, after, name), timeout=40).read())
    except Exception as e:
        time.sleep(2); continue
    if r['talk'] != talk:
        talk = r['talk']; print('[a new talk began]', flush=True)
    for ph in r['phrases']:
        print('[%.1fs] %s' % (ph['t'], ph['text']), flush=True)
    after = r['next']
    if r.get('stop'):
        print('[the talk has stopped]', flush=True); break
PY
