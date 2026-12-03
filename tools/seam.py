#!/usr/bin/env python3
# TELE_PORT=8824 tools/seam.py -> checks the server's care over the seam between the parts of an answer: a thin first part (one line, with "more")
# is kept back a moment (a second and a half at most); it goes out the moment the rest arrives, ahead of it; a first part long enough to cover the wait is not kept back at all.
# Uses test looks (Mac voice, no credits). Run it against a server with no watcher waiting.
import base64, json, os, sys, time, urllib.request, glob
R = os.environ.get('TELE_DIR') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = 'http://127.0.0.1:' + os.environ.get('TELE_PORT', '8822')
get = lambda p: json.loads(urllib.request.urlopen(U + p, timeout=40).read())
def post(p, d): return json.loads(urllib.request.urlopen(urllib.request.Request(U + p, data=json.dumps(d).encode()), timeout=20).read())
pic = sorted(glob.glob(os.path.join(R, 'looks', '*.jpg')) or glob.glob(os.path.join(os.path.dirname(R), 'looks', '*.jpg')))[0]
fails = 0
def ok(name, v, x=None):
    global fails; fails += 0 if v else 1; print(('ok   ' if v else 'FAIL ') + name + ('  ' + json.dumps(x) if x is not None else ''), flush=True)
def look():
    lk = post('/look', {'test': True, 'why': 'ask', 'voice': True, 'size': [1000, 563], 'jpeg': 'data:image/jpeg;base64,' + base64.b64encode(open(pic, 'rb').read()).decode()})['look']
    got = get('/next?who=X&wait=5'); assert got.get('look') == lk, got; return lk
def drawings(since, lk, want=1, patience=9):   # the feed waits until there is something new, so this also measures when it came
    t = time.time(); d = []
    while time.time() - t < patience and len(d) < want:
        d = [c for c in get('/feed?since=%d' % since)['cmds'] if c.get('look') == lk and c.get('type') not in ('audio', 'found')]
    return d
thin = {'more': True, 'subject': [.5, .3], 'depth': 2, 'steps': [{'say': 'It starts life flat, as a curved strip of card.', 'items': [{'type': 'glow', 'at': [.5, .3], 'r': .07}]}]}
rest = {'keep': True, 'subject': [.5, .3], 'depth': 2, 'steps': [{'say': 'Then it is rolled into a cone.', 'items': []}, {'say': 'And the lip is curled over.', 'items': []}]}
full = {'more': True, 'subject': [.5, .3], 'depth': 2, 'steps': [{'say': 'It starts life flat, as a curved strip of card cut from a wide roll of paperboard.', 'items': []}, {'say': 'One face carries a thin skin of plastic, and that skin is what will later hold the seam shut.', 'items': []}]}
seq0 = get('/state')['seq']
lk = look(); r = post('/draw?look=' + lk, thin); t0 = time.time()
ok('the watcher is not scolded for a thin first part', not any('kept back' in w for w in r.get('warnings') or []), r.get('warnings'))
d = drawings(seq0, lk); dt = time.time() - t0
ok('a one-line first part is kept back a moment (about a second and a half), then goes out by itself', len(d) == 1 and 1.0 < dt < 2.6, round(dt, 1))
seq0 = get('/state')['seq']
lk = look(); post('/draw?look=' + lk, thin); time.sleep(1.2); t0 = time.time(); post('/draw?look=' + lk, rest); d = drawings(seq0, lk, 2); dt = time.time() - t0
ok('when the rest arrives first, both go out at once, first part first', len(d) == 2 and d[0].get('more') is True and d[0]['seq'] < d[1]['seq'] and dt < 1.5, [round(dt, 1)] + [[c.get('seq'), bool(c.get('more'))] for c in d])
seq0 = get('/state')['seq']
lk = look(); t0 = time.time(); r = post('/draw?look=' + lk, full); d = drawings(seq0, lk); dt = time.time() - t0
ok('a first part of two full steps is not kept back', len(d) == 1 and dt < 1 and not any('kept back' in w for w in r.get('warnings') or []), round(dt, 1))
print('all passed' if not fails else '%d FAILED' % fails)
