#!/usr/bin/env python3
"""Makes demos/welcome.json: the half minute Tom plays the first time the page is opened on a computer (and behind "what Tom does").

    python3 tools/welcome.py PORT        PORT: a board with nobody at it (python3 server.py 8832)

Each thing below is drawn on that board so the server turns it into ordinary strokes, then written out with the moment it should
appear. The "say" lines are shown at the foot as if someone had just said them, so a newcomer sees words become a drawing.
To change the welcome, change the list and run this again.
"""
import json, os, sys, urllib.request
PORT = int(sys.argv[1])
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SUN = ("<svg viewBox='0 0 200 150'><circle id='sun' cx='100' cy='75' r='17' stroke='nib' fill='water:amber'/>"
       "<path id='rays' d='M100 50 L100 42 M100 100 L100 108 M75 75 L67 75 M125 75 L133 75 M82 57 L77 52 M118 57 L123 52 M82 93 L77 98 M118 93 L123 98' stroke='nib' fill='none'/>"
       "<ellipse id='orbit' cx='100' cy='75' rx='82' ry='52' stroke='nib' fill='none' stroke-dasharray='3 5'/>"
       "<g id='earth'><circle cx='182' cy='75' r='8' stroke='nib' fill='water:sky'/><path d='M177 73 q4 -4 8 0 M178 78 q3 3 7 0' stroke='nib' fill='none'/></g></svg>")
WELCOME = [      # seconds in, then a line someone says or a thing Tom puts up
    (0.6, {'op': 'add', 'kind': 'text', 'id': 'hi', 'text': "hi, I'm Tom.", 'at': [17, 7], 'size': 'huge', 'pen': True}),
    (2.8, {'op': 'add', 'kind': 'text', 'id': 'line', 'text': 'you talk, and I draw along with you.', 'at': [18, 24], 'size': 'large', 'w': 130}),
    (5.6, 'so the Earth goes round the Sun once a year'),
    (6.6, {'op': 'add', 'kind': 'art', 'id': 'sun', 'at': [14, 38], 'w': 40, 'svg': SUN, 'animate': [{'id': 'earth', 'rotate': [0, 360], 'about': [100, 75], 'dur': 6, 'loop': True}]}),
    (9.8, 'most of Brazil lives near the coast, in São Paulo and Rio'),
    (10.8, {'op': 'add', 'kind': 'map', 'id': 'br', 'of': 'Brazil', 'at': [62, 36], 'w': 36, 'color': {'Brazil': 'mint'}, 'cities': ['Sao Paulo', 'Rio de Janeiro']}),
    (14.0, 'and heights follow a bell curve: most of us in the middle, a few at each end'),
    (15.0, {'op': 'add', 'kind': 'crowd', 'id': 'c', 'at': [104, 42], 'w': 44, 'mark': 'person', 'arrange': 'bell', 'groups': [{'n': 70, 'color': 'coral'}], 'axis': ['shorter', 'taller']}),
    (18.8, {'op': 'add', 'kind': 'text', 'id': 'more', 'text': 'pictures, maps, numbers, ideas: whatever you talk about.', 'at': [18, 71], 'size': 'medium', 'w': 130}),
    (21.2, {'op': 'add', 'kind': 'text', 'id': 'how', 'text': 'say “Tom, …” to ask me for anything. Space pauses me.', 'at': [18, 79], 'size': 'medium', 'w': 130}),
]


def call(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (PORT, path), data=json.dumps(body).encode() if body is not None else None)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


call('/new', {})
events = []
for t, what in WELCOME:
    if isinstance(what, str):
        events.append({'t': t, 'k': 'say', 'text': what}); continue
    seen = len(call('/feed?after=0&sid=')['ops'])
    r = call('/turn', {'name': 'welcome', 'role': 'author', 'post_only': True, 'ops': [what]})
    for k in ('warnings', 'error'):
        if r.get(k): print(k, json.dumps(r[k])[:300])
    for o in call('/feed?after=0&sid=')['ops'][seen:]:
        if o['op'].get('op') != 'look':
            events.append({'t': t, 'k': 'op', 'op': o['op']})
call('/turn', {'name': 'welcome', 'role': 'author', 'bye': True, 'ops': []})
out = os.path.join(HERE, 'demos', 'welcome.json')
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump({'from': 'tools/welcome.py', 'events': events}, open(out, 'w'), ensure_ascii=False)
print('%d events, %.0f s -> demos/welcome.json' % (len(events), events[-1]['t']))
