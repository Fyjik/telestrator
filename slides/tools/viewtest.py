#!/usr/bin/env python3
"""The view must not bounce: replays the warrant v4 sequence (1208-194244, 246 to 259 s) against a running slides server and checks what the page was sent.
   SLIDES_PORT=8832 python3 tools/viewtest.py
The scribe turns to a new board while the artist, who had last seen the old board moved one region right, sends a view move composed for that old board
with its drawing; then it tries to go back and forth. Expected: the stale move falls away, the back-and-forth is held and answered, every reply after a
change says which region the room sees, a line rides with the view once, and one new board means one view change, not four."""
import json, os, sys, time, glob, urllib.request

PORT = os.environ.get('SLIDES_PORT', '8832')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def post(path, body):
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%s%s' % (PORT, path), data=json.dumps(body).encode()), timeout=30).read())


def turn(name, role, ops):
    return post('/turn', {'name': name, 'role': role, 'ops': ops, 'wait': 0.2})


ok, bad = [], []
def check(what, cond, extra=''):
    (ok if cond else bad).append(what)
    print(('ok   ' if cond else 'FAIL ') + what + ('' if cond else '   ' + str(extra)[:300]))


sid = post('/new', {})['sid']
turn('VU', 'scribe', [])
turn('VV', 'artist', [])
turn('VV', 'artist', [{'op': 'view', 'go': 'right', 'sure': True}])      # the board as the artist last saw it: one region right
time.sleep(.3)
turn('VV', 'artist', [])
time.sleep(9)
r = turn('VU', 'scribe', [{'op': 'slide', 'title': 'two questions'}, {'op': 'add', 'kind': 'point', 'id': 'q1', 'n': 1, 'text': 'bald vs not bald: what is the difference?', 'at': 'top left'}])
time.sleep(2.2)
r1 = turn('VV', 'artist', [{'op': 'view', 'go': 'right'}, {'op': 'add', 'kind': 'art', 'id': 'a-bald', 'w': 60, 'at': [90, 20], 'svg': "<svg viewBox='0 0 240 130'><g id='bald' stroke='sky'><circle cx='70' cy='66' r='40'/></g><text id='vs' x='120' y='74'>vs</text></svg>"}])
check('a view composed for the old board falls away', any('view' in w for w in r1.get('warnings', [])), r1.get('warnings'))
check('the reply says which region the room sees', 'in_view' in r1 and 'home' in r1['in_view'] and 'board 2' in r1['in_view'], r1.get('in_view'))
time.sleep(2.2)
r2 = turn('VV', 'artist', [{'op': 'view', 'to': 'right 2'}])
check('a view within seconds of the other hand\'s new board is held and answered', any('view held' in w and 'new board' in w for w in r2.get('warnings', [])), r2.get('warnings'))
r3 = turn('VU', 'scribe', [])
check('the scribe is told where the room is looking', 'in_view' in r3 or 'in_view' in r, (r3.get('in_view'), r.get('in_view')))
time.sleep(7)
turn('VU', 'scribe', [{'op': 'add', 'kind': 'point', 'id': 'q2', 'n': 2, 'text': 'what am I trying to show?', 'at': 'under q1'}])
time.sleep(.5)
r4 = turn('VV', 'artist', [{'op': 'view', 'go': 'right'}])
check('a considered view later is made', not any('view held' in w for w in r4.get('warnings', [])), r4.get('warnings'))
time.sleep(2)
r5 = turn('VV', 'artist', [{'op': 'view', 'to': 'home'}])
check('going straight back is held and answered', any('going straight back' in w for w in r5.get('warnings', [])), r5.get('warnings'))
r6 = turn('VV', 'artist', [{'op': 'view', 'to': 'home', 'sure': True}])
check('"sure" goes back anyway', not r6.get('warnings'), r6.get('warnings'))
time.sleep(.5)
f = max(glob.glob(os.path.join(HERE, 'sessions', '%s*.jsonl' % sid)) or glob.glob(os.path.join(HERE, 'sessions', '*.jsonl')), key=os.path.getmtime)
ev = [json.loads(l) for l in open(f)]
views = [e for e in ev if e.get('k') == 'op' and e['op'].get('op') == 'view']
rides = [i for e in views for i in e['op'].get('ride', [])]
on2 = [e for e in views if e['t'] > next(x['t'] for x in ev if x.get('k') == 'op' and x['op'].get('op') == 'slide')]
check('one new board, then the view moved only when meant (2 moves: right, then back with sure)', len(on2) == 2, [(e['t'], e['op'].get('to')) for e in on2])
check('a line rides with the view at most once', all(rides.count(i) <= 1 for i in rides), rides)
print('%d ok, %d failed' % (len(ok), len(bad)))
sys.exit(1 if bad else 0)
