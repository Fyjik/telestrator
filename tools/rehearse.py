#!/usr/bin/env python3
# tools/rehearse.py LOOK[:words] ... -> replays stored pictures from looks/ to whoever is watching, one at a time, as test looks (Mac voice, no credits),
# and prints every reply. A way to try a change to WATCHER.md without the glasses. Example: tools/rehearse.py "1201-0317:Why do torchlights look like that?" 1201-0315 "1203-0177|hand_in_the_way=true|speech=faint"
import base64, json, os, sys, time, urllib.request
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
get = lambda p: json.loads(urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('TELE_PORT', '8822') + p, timeout=10).read())
def post(p, d): return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:' + os.environ.get('TELE_PORT', '8822') + p, data=json.dumps(d).encode()), timeout=20).read())
for arg in sys.argv[1:]:
    arg, *more = arg.split('|')                      # LOOK:words|key=value|key=value adds fields to the look (speech=faint, hand_in_the_way=true, held_s=2.1)
    src, _, said = arg.partition(':')
    old = json.load(open(os.path.join(R, 'looks', src + '.json')))
    t = time.time()
    while get('/state')['watcher_waiting'] < int(os.environ.get('NEED', '1')):      # NEED=2 waits until two watchers are free
        if time.time() - t > float(os.environ.get('WAIT_S', '300')): sys.exit('no watcher')
        time.sleep(1)
    body = {k: old[k] for k in ('pointing', 'size', 'mode', 'depth_m', 'depths', 'drawn', 'held_s', 'zoom') if k in old}
    body.update(test=True, why='ask', said=said or None, voice=True, jpeg='data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(R, 'looks', src + '.jpg'), 'rb').read()).decode())
    for kv in more:
        k, _, v = kv.partition('=')
        try: body[k] = json.loads(v)
        except ValueError: body[k] = v
    look = post('/look', body)['look']; print('\n== %s replayed as %s  said=%r' % (src, look, said or None), flush=True)
    f = os.path.join(os.environ.get('TELE_DIR') or R, 'looks', look + '.draws.jsonl');      # with TELE_DIR=stage the replies are read from the staging server's own records
    seen = 0; t = time.time(); last = t
    while time.time() - t < 150 and time.time() - last < 60:
        rows = [json.loads(l) for l in open(f)] if os.path.exists(f) else []
        for d in rows[seen:]:
            last = time.time(); print('  +%ds %s' % (time.time() - t, json.dumps({k: v for k, v in d.items() if k not in ('look', 'seq')})[:1800]), flush=True)
        seen = len(rows)
        if seen and not rows[-1].get('more') and seen >= 3: break
        time.sleep(1)
