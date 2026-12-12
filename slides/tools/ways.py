#!/usr/bin/env python3
"""Makes way-NAME.jpg: one small picture for each way of telling, for the second chooser on the opening page.

    python3 ways.py PORT [NAME ...]     PORT: a board with nobody at it (python3 server.py 8832); needs Node with Playwright and ffmpeg; Pillow for the moving copy

Every picture is of the same subject (how a seed leaves home), drawn by the board itself in one look (paper), so the
six differ only in how the story is told: that is what the chooser offers, and a look is chosen separately. Each is the
ops a real author could send, photographed once the pen has finished. Sister of tools/looks.py; run it again when the
paper look's rendering changes. way-motion also gets way-motion.webp, a short loop of the same board moving.
"""
import json, os, subprocess, sys, time, urllib.request
PORT = int(sys.argv[1])
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'looks')
FFMPEG = next((p for p in ('/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg') if os.path.exists(p)), 'ffmpeg')
LOOK = 'paper'


def art(i, at, w, svg, **more):
    return dict({'op': 'add', 'kind': 'art', 'id': i, 'at': at, 'w': w, 'svg': svg}, **more)


def text(i, s, at, **more):
    return dict({'op': 'add', 'kind': 'text', 'id': i, 'text': s, 'at': at}, **more)


# a small dandelion seed: a stalk, a tuft of hairs, the seed at the foot. (x, y) is the seed; s scales it; r leans it
def seed(x, y, s=1.0, r=0):
    return ("<g transform='translate(%s %s) rotate(%s) scale(%s)'><path d='M0 0 Q3 -16 0 -34' stroke='pencil' fill='none'/>"
            "<path d='M0 -34 L-17 -46 M0 -34 L-10 -51 M0 -34 L-3 -54 M0 -34 L5 -53 M0 -34 L12 -50 M0 -34 L18 -44' stroke='pencil' fill='none'/>"
            "<ellipse cx='0' cy='3' rx='2.4' ry='6' stroke='nib' fill='water:coral'/></g>") % (x, y, r, s)


# the same seed drawn large, for the one that fills a picture: every hair its own fine stroke. The seed is at (150, 98)
BIG = ("<path d='M150 98 Q168 70 178 40' stroke='nib' fill='none'/>"
       "<path d='M178 40 L132 30 M178 40 L138 18 M178 40 L148 8 M178 40 L160 2 M178 40 L174 0 M178 40 L188 2 M178 40 L201 8 M178 40 L212 17 M178 40 L220 29 M178 40 L224 42' stroke='pencil' fill='none'/>"
       "<path d='M132 30 l-4 -3 M138 18 l-4 -4 M148 8 l-3 -5 M160 2 l-2 -5 M188 2 l2 -5 M201 8 l4 -4 M212 17 l5 -3 M220 29 l5 -1' stroke='pencil' fill='none'/>"
       "<path d='M150 98 Q143 104 141 114 Q150 112 155 103 Z' stroke='nib' fill='water:coral'/>")

# a maple key: the round seed at (0,0) and its one long papery wing, veined
KEY = ("<path d='M2 -5 Q30 -26 66 -22 Q50 -2 6 6 Z' stroke='nib' fill='water:amber'/><path d='M8 -2 Q34 -16 60 -19 M22 -4 L34 -12 M34 -6 L46 -14' stroke='pencil' fill='none'/>"
       "<ellipse cx='0' cy='0' rx='7' ry='6' stroke='nib' fill='water:coral'/>")

WAYS = {
    # Tom's choice: no one form. A drawing, a question and a passing note share the board, as they would in a talk that wanders
    'auto': [
        art('puff', [6, 10], 74, "<svg viewBox='0 0 148 116'><path d='M36 114 Q42 76 34 46' stroke='nib:green' fill='none'/>"
            "<circle cx='34' cy='38' r='6' stroke='nib' fill='water:amber'/>"
            "<path d='M34 38 L10 26 M34 38 L16 12 M34 38 L34 6 M34 38 L52 12 M34 38 L8 46 M34 38 L56 30 M34 38 L22 8 M34 38 L46 8' stroke='pencil' fill='none'/>"
            + seed(84, 52, .8, 26) + seed(124, 34, .62, 38) +
            "<path d='M56 34 Q70 20 80 34 M96 28 Q110 14 120 22' stroke='pencil:sky' fill='none' stroke-dasharray='2 5'/></svg>"),
        {'op': 'add', 'kind': 'big', 'id': 'far', 'text': 'Lift off!', 'at': [82, 12], 'size': 1.45, 'color': 'teal'},
        text('farcap', 'A parachute made of hairs', [84, 38], size=1.28, color='grey'),
        text('note', 'why leave home at all?', [92, 56], card='sticky', tilt=-3, size=1.35),
    ],
    # Formal: one claim, the one figure that carries it, time to read
    'formal': [
        {'op': 'title', 'text': 'More time in the air means a longer ride'},
        art('bars', [8, 22], 104, "<svg viewBox='0 0 208 92'><path d='M56 4 L56 76 L204 76' stroke='pencil' fill='none'/>"
            "<rect x='58' y='10' width='30' height='16' stroke='nib' fill='water:grey'/><rect x='58' y='32' width='60' height='16' stroke='nib' fill='water:sky'/><rect x='58' y='54' width='120' height='16' stroke='nib' fill='water:teal'/>"
            "<text x='50' y='23' text-anchor='end'>1 s</text><text x='50' y='45' text-anchor='end'>2 s</text><text x='50' y='67' text-anchor='end'>4 s</text>"
            "<text x='93' y='23'>2 m</text><text x='123' y='45'>4 m</text><text x='183' y='67'>8 m</text>"
            "<text x='130' y='90' text-anchor='middle'>distance travelled</text></svg>"),
        text('so', 'Drifting at 2 metres per second', [116, 30], size=1.35, w=38, color='teal'),
    ],
    # Playful: the same fact with a character and a punchline
    'playful': [
        art('sheep', [6, 8], 148, "<svg viewBox='0 0 296 118'>"
            "<path d='M104 92 L102 116 M126 96 L126 117 M160 96 L162 117 M182 90 L186 116' stroke='nib' fill='none'/><g transform='translate(20 2) scale(.88)'>"
            "<path d='M84 62 Q70 40 96 36 Q104 16 130 28 Q150 12 168 30 Q196 26 196 52 Q214 68 196 84 Q192 106 164 100 Q142 114 120 100 Q92 108 88 86 Q70 78 84 62 Z' stroke='nib' fill='none'/>"
            "<path d='M190 40 Q222 30 234 54 Q238 80 214 84 Q194 82 190 62 Z' stroke='nib' fill='water:violet'/>"
            "<path d='M194 42 L180 32 M232 48 L246 40' stroke='nib' fill='none'/>"
            "<circle cx='210' cy='56' r='4.5' stroke='nib' fill='water:white'/><circle cx='224' cy='58' r='4.5' stroke='nib' fill='water:white'/><circle cx='211' cy='57' r='1.3' stroke='nib' fill='nib'/><circle cx='225' cy='59' r='1.3' stroke='nib' fill='nib'/>"
            "<g id='burr'><path d='M128 52 L135 38 L140 52 L154 47 L147 59 L159 68 L145 71 L145 85 L135 76 L124 85 L126 71 L112 67 L124 59 L117 47 Z' stroke='nib' fill='water:green'/>"
            "<circle cx='131' cy='62' r='1.7' stroke='nib' fill='nib'/><circle cx='140' cy='62' r='1.7' stroke='nib' fill='nib'/><path d='M130 68 Q136 73 142 68' stroke='nib' fill='none'/></g>"
            "</g><path d='M6 4 Q2 28 24 30 L84 30 L124 48 L100 30 Q118 28 116 4 Z' stroke='nib' fill='water:amber'/><text x='60' y='22' text-anchor='middle'>going my way?</text>"
            "<text x='262' y='104' text-anchor='middle'>a burr</text><path d='M246 98 Q200 94 156 70' stroke='pencil' fill='none'/></svg>",
            animate=[{'id': 'burr', 'rotate': [-8, 8], 'about': [136, 64], 'dur': 1.4, 'loop': True}]),
    ],
    # Picture book: one seed, large, mid-flight; the hill small beneath it; hardly a word
    'pictures': [
        art('flight', [4, 6], 152, "<svg viewBox='0 0 304 122'>"
            "<circle cx='262' cy='30' r='17' stroke='nib' fill='water:amber'/>"
            "<path d='M0 100 Q60 84 130 98 Q210 114 304 92 L304 122 L0 122 Z' stroke='none' fill='water:green'/><path d='M0 100 Q60 84 130 98 Q210 114 304 92' stroke='nib' fill='none'/>"
            "<path d='M0 112 Q90 100 170 114 Q240 124 304 108 L304 122 L0 122 Z' stroke='none' fill='water:teal'/>"
            "<path d='M26 98 L26 76 M26 76 L16 64 M26 76 L26 58 M26 76 L36 64' stroke='nib' fill='none'/>"
            "<path d='M40 70 Q84 34 130 74' stroke='pencil:sky' fill='none' stroke-dasharray='3 7'/>"
            + "<g transform='translate(22 0) scale(.8)'>" + BIG + "</g>" + seed(246, 78, .42, 34) + seed(280, 62, .3, 40) + "</svg>"),
    ],
    # In motion: the thing happens. A maple key spins down its path and lands
    'motion': [
        art('fall', [4, 6], 152, "<svg viewBox='0 0 304 122'>"
            "<path d='M0 114 Q80 106 170 112 Q240 116 304 108' stroke='nib:green' fill='none'/>"
            "<path d='M26 0 L26 34 M26 14 L4 6 M26 24 L52 10' stroke='nib' fill='none'/>"
            "<path d='M54 12 Q104 14 122 44 Q138 74 190 80 Q228 86 244 108' stroke='pencil:sky' fill='none' stroke-dasharray='3 7'/>"
            "<g opacity='.3' transform='translate(88 20) rotate(35)'>" + KEY + "</g><g opacity='.45' transform='translate(132 62) rotate(160)'>" + KEY + "</g>"
            "<g transform='translate(168 80) scale(.9)'><g id='key'>" + KEY + "</g></g>"
            "<text x='222' y='30' text-anchor='middle'>the spin slows the fall</text><path d='M244 36 Q252 50 240 62' stroke='nib:coral' fill='none'/><path d='M239 54 L240 63 L248 59' stroke='nib:coral' fill='none'/></svg>",
            animate=[{'id': 'key', 'rotate': [0, 360], 'about': [30, -10], 'dur': 1.6, 'loop': True}]),
    ],
    # Detailed notes: the reasoning kept in view, point under point, the key term marked
    'notes': [
        {'op': 'title', 'text': 'seed dispersal'},
        {'op': 'add', 'kind': 'point', 'id': 'a', 'n': 1, 'text': 'why leave the parent?', 'at': [8, 18], 'size': 1.5},
        text('a2', 'less crowding, more light', [20, 29], size=1.15, color='grey'),
        {'op': 'add', 'kind': 'point', 'id': 'b', 'n': 2, 'text': 'how: wind, water, animals', 'at': [8, 42], 'size': 1.5},
        text('b2', 'wind: light, winged or tufted', [20, 53], size=1.15, color='teal'),
        text('b3', 'animals: hooks, or a tasty fruit', [20, 62], size=1.15, color='teal'),
        {'op': 'mark', 'on': 'b', 'how': 'highlight', 'secs': 90},
        art('doodle', [112, 12], 40, "<svg viewBox='0 0 68 76'><g transform='translate(34 62) rotate(10)'><path d='M0 0 Q3 -16 0 -34' stroke='nib' fill='none'/><path d='M0 -34 L-17 -46 M0 -34 L-10 -51 M0 -34 L-3 -54 M0 -34 L5 -53 M0 -34 L12 -50 M0 -34 L18 -44' stroke='pencil' fill='none'/><ellipse cx='0' cy='3' rx='2.6' ry='6.5' stroke='nib' fill='water:coral'/></g></svg>"),
        text('note', 'coconuts go by sea', [104, 66], card='sticky', tilt=-3, size=1.25),
    ],
}
# Leave a top margin around the scenes and the handwritten notes.
for name in ('playful', 'pictures', 'motion', 'notes'):
    for o in WAYS[name]:
        if isinstance(o.get('at'), list):
            o['at'] = [o['at'][0], o['at'][1] + 8]
NAMES = [n for n in (sys.argv[2:] or WAYS) if n in WAYS]


def call(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (PORT, path), data=json.dumps(body).encode() if body is not None else None)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def shot():
    r = call('/turn', {'name': 'Ways', 'role': 'author', 'post_only': True, 'ops': [], 'see': True})
    s = r.get('a_picture_of_the_board') or {}
    p = s.get('path') or s.get('file')
    if not p:
        sys.exit('no picture of the board: %s' % s)
    return p


CROP = 'crop=iw:iw*9/16:0:0,scale=800:450'
for name in NAMES:
    call('/new', {})
    r = call('/turn', {'name': 'Ways', 'role': 'author', 'post_only': True, 'ops': [{'op': 'look', 'name': LOOK, 'over': 0}] + WAYS[name]})
    for w in (r.get('warnings') or []) + (r.get('look_again') or []):
        print('  ', name, w)
    time.sleep(14)      # the pen finishes
    out = os.path.join(OUT, 'way-%s.jpg' % name)
    subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', shot(), '-vf', CROP, '-q:v', '3', out], check=True)
    print(name, os.path.getsize(out))
    if name == 'motion':      # a short loop of the same board: sixteen pictures across one turn of the key
        frames = []
        for i in range(16):
            f = os.path.join(OUT, '.m%02d.png' % i)
            subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', shot(), '-vf', CROP, f], check=True)
            frames.append(f)
        try:
            from PIL import Image
            ims = [Image.open(f).convert('RGB') for f in frames]
            ims[0].save(os.path.join(OUT, 'way-motion.webp'), save_all=True, append_images=ims[1:], duration=110, loop=0, quality=72)
            print('motion.webp', os.path.getsize(os.path.join(OUT, 'way-motion.webp')))
        except ImportError:
            print('   no Pillow here: way-motion.webp not made (the still is)')
        for f in frames:
            os.remove(f)
call('/new', {})
