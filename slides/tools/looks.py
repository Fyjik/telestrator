#!/usr/bin/env python3
"""Makes looks/NAME.jpg: one small picture of the same moment in each look, for the chooser on the opening page.

    python3 tools/looks.py PORT [NAME ...]     PORT: a board with nobody at it (python3 server.py 8832); needs Node with Playwright and ffmpeg

The same few things are drawn in every look (a heading, a small drawing, a number, a line of writing, a mark), so the
pictures differ only in what a look is: its surface, pen, lettering and colours. Run it again after a look changes.
"""
import json, os, subprocess, sys, time, urllib.request
PORT = int(sys.argv[1])
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LOOKS = sys.argv[2:] or ['night', 'chalk', 'blueprint', 'paper', 'whiteboard', 'neon', 'storybook', 'kraft', 'lecture', 'tablet', 'porcelain', 'cutout', 'transit', 'reef']
FFMPEG = next((p for p in ('/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg') if os.path.exists(p)), 'ffmpeg')
SEASONS = ("<svg viewBox='0 0 220 120'>"
           "<circle id='sun' cx='110' cy='60' r='15' stroke='nib' fill='water:amber'/>"
           "<path id='rays' d='M110 38 L110 30 M110 82 L110 90 M88 60 L80 60 M132 60 L140 60 M94 44 L89 39 M126 44 L131 39 M94 76 L89 81 M126 76 L131 81' stroke='nib' fill='none'/>"
           "<ellipse id='orbit' cx='110' cy='60' rx='92' ry='44' stroke='nib' fill='none' stroke-dasharray='3 6'/>"
           "<g id='june'><circle cx='18' cy='60' r='10' stroke='nib' fill='water:sky'/><path d='M12 44 L24 76' stroke='nib' fill='none'/></g>"
           "<g id='december'><circle cx='202' cy='60' r='10' stroke='nib' fill='water:sky'/><path d='M196 44 L208 76' stroke='nib' fill='none'/></g>"
           "<text x='6' y='92'>June</text><text x='216' y='92' text-anchor='end'>December</text></svg>")
MOMENT = [
    {'op': 'title', 'text': 'why we have seasons'},
    {'op': 'add', 'kind': 'art', 'id': 'orbit', 'at': [5, 28], 'w': 90, 'svg': SEASONS},
    {'op': 'add', 'kind': 'big', 'id': 'tilt', 'text': '23.5°', 'caption': 'the tilt of the Earth', 'at': [110, 27], 'w': 44, 'color': 'coral'},
    {'op': 'add', 'kind': 'text', 'id': 'why', 'text': 'tilt, not distance', 'at': [110, 66], 'size': 'large', 'w': 46},
    {'op': 'mark', 'on': 'why', 'how': 'underline', 'secs': 60},
]


def call(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (PORT, path), data=json.dumps(body).encode() if body is not None else None)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


os.makedirs(os.path.join(HERE, 'looks'), exist_ok=True)
for name in LOOKS:
    call('/new', {})
    r = call('/turn', {'name': 'Looks', 'role': 'author', 'post_only': True, 'ops': [{'op': 'look', 'name': name, 'over': 0}] + MOMENT})
    for w in r.get('warnings') or []:
        print('  ', name, w)
    time.sleep(9)      # the pen finishes
    r = call('/turn', {'name': 'Looks', 'role': 'author', 'post_only': True, 'ops': [], 'see': True})
    shot = (r.get('a_picture_of_the_board') or {})
    path = shot.get('path') or shot.get('file')
    if not path:
        sys.exit('no picture of the board: %s' % shot)
    out = os.path.join(HERE, 'looks', name + '.jpg')
    subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', path, '-vf', 'crop=iw:iw*9/16:0:0,scale=640:360', '-q:v', '4', out], check=True)
    print(name, os.path.getsize(out))
call('/new', {})
