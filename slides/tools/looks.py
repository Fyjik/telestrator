#!/usr/bin/env python3
"""Makes looks/NAME.jpg: one small picture for each look, for the chooser on the opening page.

    python3 tools/looks.py PORT [NAME ...]     PORT: a board with nobody at it (python3 server.py 8832); needs Node with Playwright and ffmpeg

Every picture is of the same idea (why we have seasons), and each look tells it its own way: a mechanism that moves, a
teacher's working, a draughtsman's section, a page of notes, a flow of boxes and arrows, a sign, a scene, a joke, a
chart, a worked sum, a painted plate, a paper theatre, a route map, light in water. So the chooser shows what a look is
(its surface, pen, lettering and colours) and also that a look is no layout: any of these forms could be drawn in any look.
Run it again after a look's rendering changes.
"""
import json, os, subprocess, sys, time, urllib.request
PORT = int(sys.argv[1])
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FFMPEG = next((p for p in ('/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg') if os.path.exists(p)), 'ffmpeg')


def art(i, at, w, svg, **more):
    return dict({'op': 'add', 'kind': 'art', 'id': i, 'at': at, 'w': w, 'svg': svg}, **more)


def text(i, s, at, **more):
    return dict({'op': 'add', 'kind': 'text', 'id': i, 'text': s, 'at': at}, **more)


EARTH = "<g id='%s'><circle cx='%d' cy='%d' r='%d' stroke='nib' fill='%s'/><path d='M%d %d L%d %d' stroke='nib' fill='none'/></g>"     # a globe with its leaning axis
MOMENTS = {
    # things that move: the mechanism itself, large, with almost no words
    'night': [
        art('orbit', [14, 8], 132, "<svg viewBox='0 0 260 140'><ellipse cx='130' cy='70' rx='112' ry='50' stroke='glow:sky' fill='none' stroke-dasharray='2 7'/>"
            "<part name='beads' along='M18 70 A112 50 0 0 1 242 70 A112 50 0 0 1 18 70' n='5' dur='9'/>"
            "<circle id='sun' cx='130' cy='70' r='19' stroke='glow:amber' fill='glow:amber'/>"
            + EARTH % ('june', 18, 70, 12, 'glow:sky', 11, 50, 25, 90) + EARTH % ('december', 242, 70, 12, 'glow:sky', 235, 50, 249, 90) +
            "<text x='18' y='104' text-anchor='middle'>June</text><text x='242' y='104' text-anchor='middle'>December</text></svg>"),
        text('same', 'the same lean, all the way round', [44, 80], color='gold', size=1.2),
    ],
    # a teacher working it out: line under line, a wrong idea struck, the answer boxed
    'chalk': [
        {'op': 'title', 'text': 'why is June warm?'},
        text('q', 'closer to the Sun?', [10, 20], size=1.5),
        text('no', 'January: 147 million km (closest!)', [10, 32], size=1.1, color='sky'),
        {'op': 'mark', 'on': 'q', 'how': 'strike', 'color': 'coral', 'secs': 90},
        text('so', 'so it is the tilt', [10, 48], size=1.7, color='gold'),
        {'op': 'mark', 'on': 'so', 'how': 'box', 'secs': 90},
        art('globe', [98, 24], 52, "<svg viewBox='0 0 120 120'><circle cx='70' cy='62' r='34' stroke='chalk' fill='none'/><path d='M56 22 L84 102' stroke='chalk:gold' fill='none'/>"
            "<path d='M40 74 Q70 88 102 62' stroke='chalk' fill='none' stroke-dasharray='4 5'/><path d='M4 40 L30 46 M4 62 L30 62 M4 84 L30 78' stroke='chalk:amber' fill='none'/><text x='86' y='20'>23.5°</text></svg>"),
    ],
    # how a thing is built: a section, dimensioned
    'blueprint': [
        art('section', [10, 6], 140, "<svg viewBox='0 0 280 150'><circle cx='170' cy='76' r='46' stroke='pencil' fill='tint:sky'/>"
            "<path d='M170 14 L170 138' stroke='pencil' fill='none' stroke-dasharray='5 5'/><path d='M145 19 L195 133' stroke='nib:amber' fill='none'/>"
            "<path d='M127 94 L213 58' stroke='pencil' fill='none' stroke-dasharray='2 4'/><path d='M170 34 A42 42 0 0 0 153 37' stroke='nib:amber' fill='none'/>"
            "<path d='M12 50 L118 50 M12 76 L122 76 M12 102 L118 102' stroke='nib' fill='none'/><path d='M110 46 L118 50 L110 54 M114 72 L122 76 L114 80 M110 98 L118 102 L110 106' stroke='nib' fill='none'/>"
            "<text x='14' y='40'>SUNLIGHT</text><text x='146' y='10'>23.5°</text><text x='222' y='54'>EQUATOR</text><text x='200' y='138'>AXIS</text><text x='226' y='100'>N. SUMMER</text></svg>"),
    ],
    # someone's own notes: a list with points tucked under, a highlight, a sketch in the corner
    'paper': [
        {'op': 'title', 'text': 'seasons: why?'},
        {'op': 'add', 'kind': 'point', 'id': 'a', 'n': 1, 'text': 'not distance', 'at': [8, 18], 'size': 1.5},
        text('a2', 'closest in January!', [20, 29], size=1.15, color='grey'),
        {'op': 'add', 'kind': 'point', 'id': 'b', 'n': 2, 'text': 'the tilt: 23.5°', 'at': [8, 42], 'size': 1.5},
        text('b2', 'June: north leans in', [20, 53], size=1.15, color='teal'),
        text('b3', 'December: leans away', [20, 62], size=1.15, color='teal'),
        {'op': 'mark', 'on': 'b', 'how': 'highlight', 'secs': 90},
        art('doodle', [100, 14], 48, "<svg viewBox='0 0 100 100'><circle cx='50' cy='52' r='30' stroke='nib' fill='water:sky'/><path d='M38 14 L62 90' stroke='nib:coral' fill='none'/><path d='M24 62 Q50 74 78 50' stroke='pencil' fill='none'/></svg>"),
        text('note', 'south: the other way round!', [92, 66], card='sticky', tilt=-3, size=1.15),
    ],
    # a meeting getting somewhere: boxes and arrows, the number circled
    'whiteboard': [
        text('t', 'axis tilted 23.5°', [8, 10], size=1.3, color='blue'),
        text('j', 'June: north leans in', [8, 36], color='red'),
        text('d', 'December: leans away', [8, 62], color='blue'),
        text('j2', 'high sun, long days', [92, 36], color='red'),
        text('d2', 'low sun, short days', [92, 62], color='blue'),
        text('j3', 'SUMMER', [100, 22], size=1.5, color='red'),
        text('d3', 'WINTER', [100, 76], size=1.5, color='blue'),
        {'op': 'link', 'from': 't', 'to': 'j', 'color': 'grey'}, {'op': 'link', 'from': 'j', 'to': 'j2', 'color': 'red'}, {'op': 'link', 'from': 'j2', 'to': 'j3', 'color': 'red'},
        {'op': 'link', 'from': 'j', 'to': 'd', 'color': 'grey', 'label': '6 months'}, {'op': 'link', 'from': 'd', 'to': 'd2', 'color': 'blue'}, {'op': 'link', 'from': 'd2', 'to': 'd3', 'color': 'blue'},
        {'op': 'mark', 'on': 't', 'how': 'ring', 'color': 'green', 'secs': 90},
    ],
    # a sign: one number, very large
    'neon': [
        {'op': 'add', 'kind': 'big', 'id': 'n', 'text': '23.5°', 'caption': 'is why we have seasons', 'at': [30, 14], 'w': 100, 'color': 'coral'},
    ],
    # a scene: the same house in June and in December
    'storybook': [
        art('scene', [8, 6], 144, "<svg viewBox='0 0 288 140'>"
            "<path d='M0 112 Q70 92 144 110 L144 140 L0 140 Z' stroke='nib' fill='water:green'/><path d='M144 110 Q214 92 288 112 L288 140 L144 140 Z' stroke='nib' fill='water:sky'/>"
            "<path d='M144 8 L144 136' stroke='pencil' fill='none' stroke-dasharray='3 6'/>"
            "<circle cx='96' cy='26' r='15' stroke='nib' fill='water:amber'/><path d='M96 4 L96 0 M74 26 L68 26 M118 26 L124 26 M80 10 L76 6 M112 10 L116 6' stroke='nib' fill='none'/>"
            "<circle cx='262' cy='84' r='11' stroke='nib' fill='water:amber'/>"
            "<g id='h1'><path d='M40 104 L40 78 L62 62 L84 78 L84 104 Z' stroke='nib' fill='water:coral'/><rect x='56' y='86' width='12' height='18' stroke='nib' fill='none'/></g>"
            "<g id='h2'><path d='M186 104 L186 78 L208 62 L230 78 L230 104 Z' stroke='nib' fill='water:coral'/><rect x='202' y='86' width='12' height='18' stroke='nib' fill='none'/><path d='M182 79 L208 60 L234 79' stroke='brush:white' fill='none'/></g>"
            "<path d='M118 104 L118 84 M118 84 Q108 70 118 62 Q128 70 118 84' stroke='nib' fill='water:green'/><path d='M258 106 L258 82 M258 92 L250 84 M258 88 L266 80' stroke='nib' fill='none'/>"
            "<text x='70' y='132' text-anchor='middle'>June</text><text x='216' y='132' text-anchor='middle'>December</text></svg>"),
        text('cap', 'In June the sun climbs high over the house. In December it barely clears the hill.', [16, 80], size=.95, w=128),
    ],
    # a child's drawing with a comedian's timing
    'kraft': [
        art('pals', [6, 12], 96, "<svg viewBox='0 0 200 130'><circle cx='44' cy='58' r='30' stroke='crayon:amber' fill='crayon:amber'/>"
            "<circle cx='34' cy='52' r='3' fill='#4a2f1a' fill-opacity='1' stroke='none'/><circle cx='54' cy='52' r='3' fill='#4a2f1a' fill-opacity='1' stroke='none'/><path d='M30 66 Q44 80 58 66' stroke='crayon:#4a2f1a' fill='none'/>"
            "<g transform='rotate(23 150 70)'><circle cx='150' cy='70' r='24' stroke='crayon:sky' fill='crayon:sky'/><path d='M150 34 L150 106' stroke='crayon:white' fill='none'/>"
            "<circle cx='142' cy='64' r='2.5' fill='#1d3a52' fill-opacity='1' stroke='none'/><circle cx='158' cy='64' r='2.5' fill='#1d3a52' fill-opacity='1' stroke='none'/><path d='M142 78 Q150 84 158 78' stroke='crayon:#1d3a52' fill='none'/></g>"
            "<path d='M112 22 Q128 26 138 40' stroke='crayon:pink' fill='none'/><path d='M130 38 L139 41 L140 31' stroke='crayon:pink' fill='none'/></svg>"),
        text('guy', 'this guy leans', [56, 6], color='pink', size=1.2),
        text('punch', "it's the LEAN", [100, 40], size=2.1, color='gold', w=56),
        text('not', '(not the distance)', [104, 66], size=1, color='white'),
    ],
    # the evidence, properly presented
    'lecture': [
        {'op': 'title', 'text': 'Day length through the year'},
        {'op': 'add', 'kind': 'chart', 'id': 'c', 'type': 'line', 'at': [6, 16], 'w': 100, 'unit': ' h', 'title': 'Hours of daylight, London (51.5° N)',
         'labels': ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'], 'values': [8.4, 10, 11.9, 13.9, 15.6, 16.6, 16.1, 14.6, 12.7, 10.7, 8.9, 7.9], 'source': 'approximate, from sunrise and sunset tables'},
        text('f1', 'Axial tilt: 23.5°', [112, 26], size=1.4),
        text('f2', 'Distance to the Sun varies by about 3%, and is least in January.', [112, 40], size=1, w=42, color='grey'),
    ],
    # the lesson at a kitchen table: a sum worked by hand
    'tablet': [
        text('l1', 'noon sun = 90° − latitude ± 23.5°', [6, 6], pen=True, size=1.6),
        text('l2', 'London: 51.5° N', [6, 26], pen=True, color='sky', size=1.4),
        text('l3', 'June: 90 − 51.5 + 23.5 = 62°', [6, 44], pen=True, color='gold', size=1.6),
        text('l4', 'Dec: 90 − 51.5 − 23.5 = 15°', [6, 62], pen=True, color='coral', size=1.6),
        {'op': 'mark', 'on': 'l3', 'how': 'box', 'secs': 90},
        art('sky', [106, 26], 50, "<svg viewBox='0 0 100 80'><path d='M6 70 L96 70' stroke='nib' fill='none'/><path d='M50 70 L88 16' stroke='nib:gold' fill='none'/><path d='M50 70 L92 58' stroke='nib:coral' fill='none'/>"
            "<circle cx='88' cy='16' r='6' stroke='nib:gold' fill='none'/><circle cx='92' cy='58' r='5' stroke='nib:coral' fill='none'/><text x='60' y='34'>62°</text><text x='66' y='68'>15°</text></svg>"),
    ],
    # a painted plate: the year as a medallion
    'porcelain': [
        art('plate', [42, 4], 76, "<svg viewBox='0 0 160 160'><circle cx='80' cy='80' r='74' stroke='brush' fill='none'/><circle cx='80' cy='80' r='66' stroke='nib' fill='none' stroke-dasharray='2 5'/>"
            "<circle cx='80' cy='80' r='14' stroke='nib:amber' fill='water:amber'/><path d='M80 58 L80 50 M80 102 L80 110 M58 80 L50 80 M102 80 L110 80 M64 64 L59 59 M96 64 L101 59 M64 96 L59 101 M96 96 L101 101' stroke='nib:amber' fill='none'/>"
            + EARTH % ('n', 80, 26, 9, 'water:blue', 76, 14, 84, 38) + EARTH % ('e', 134, 80, 9, 'water:blue', 130, 68, 138, 92) + EARTH % ('s', 80, 134, 9, 'water:blue', 76, 122, 84, 146) + EARTH % ('w', 26, 80, 9, 'water:blue', 22, 68, 30, 92) +
            "<path d='M96 30 Q124 38 130 64 M130 96 Q124 122 96 130 M64 130 Q36 122 30 96 M30 64 Q36 38 64 30' stroke='nib' fill='none'/>"
            "<text x='80' y='50' text-anchor='middle'>March</text><text x='110' y='84' text-anchor='middle'>June</text><text x='80' y='116' text-anchor='middle'>Sept.</text><text x='50' y='84' text-anchor='middle'>Dec.</text></svg>"),
        text('cap', 'one year, one lean', [14, 36], size=1.3, w=30), text('cap2', 'four seasons', [124, 40], size=1.3, w=30),
    ],
    # a paper theatre: bold flat shapes, almost no words
    'cutout': [
        art('stage', [8, 4], 144, "<svg viewBox='0 0 288 150'><path d='M-10 40 L150 58 L150 96 L-10 118 Z' fill='#ffd76a' fill-opacity='.9' stroke='none'/>"
            "<circle cx='20' cy='78' r='30' fill='#ffb23f' fill-opacity='1' stroke='none'/>"
            "<g transform='rotate(23 196 78)'><circle cx='196' cy='78' r='46' fill='#3fb6c9' fill-opacity='1' stroke='none'/><path d='M150 78 A46 46 0 0 1 196 32 L196 124 A46 46 0 0 1 150 78 Z' fill='#bfeef2' fill-opacity='1' stroke='none'/>"
            "<path d='M196 20 L196 136' stroke='#fff4ce' stroke-width='3' fill='none'/><path d='M160 60 Q196 70 232 60' stroke='#1b6f7d' stroke-width='2' fill='none'/></g></svg>"),
        text('lean', 'leaning into the light', [84, 76], size=1.3, color='gold'),
    ],
    # a route map: the year as a line with four stations
    'transit': [
        {'op': 'title', 'text': 'The Year Line'},
        art('line', [8, 20], 144, "<svg viewBox='0 0 288 90'><path d='M20 46 L268 46' stroke='#c8102e' stroke-width='7' fill='none'/><path d='M82 46 L82 70 L206 70 L206 46' stroke='#0b5cab' stroke-width='5' fill='none'/>"
            "<circle cx='20' cy='46' r='8' fill='#ffffff' fill-opacity='1' stroke='#151a1e' stroke-width='3'/><circle cx='102' cy='46' r='8' fill='#ffffff' fill-opacity='1' stroke='#151a1e' stroke-width='3'/>"
            "<circle cx='186' cy='46' r='8' fill='#ffffff' fill-opacity='1' stroke='#151a1e' stroke-width='3'/><circle cx='268' cy='46' r='8' fill='#ffffff' fill-opacity='1' stroke='#151a1e' stroke-width='3'/>"
            "<text x='20' y='28' text-anchor='middle'>March</text><text x='102' y='28' text-anchor='middle'>June</text><text x='186' y='28' text-anchor='middle'>September</text><text x='268' y='28' text-anchor='middle'>December</text>"
            "<text x='144' y='86' text-anchor='middle'>northern summer</text></svg>"),
        text('t', 'Tilt 23.5°: change here for long days', [44, 72], size=1),
    ],
    # light in water: the same beam, spread thin or falling full
    'reef': [
        art('light', [10, 4], 140, "<svg viewBox='0 0 280 150'><path d='M0 18 L188 44 L188 66 L0 54 Z' fill='glow:amber' stroke='none'/><path d='M0 66 L174 76 L174 98 L0 102 Z' fill='glow:gold' stroke='none'/><path d='M0 114 L196 108 L196 126 L0 146 Z' fill='glow:teal' stroke='none'/>"
            "<g transform='rotate(23 214 82)'><circle cx='214' cy='82' r='48' stroke='glow:sky' fill='light:sky'/><path d='M214 22 L214 142' stroke='glow:white' fill='none'/><path d='M168 82 Q214 98 260 82' stroke='glow:mint' fill='none' stroke-dasharray='3 6'/></g></svg>"),
        text('a', 'the same light, spread thin or falling full', [14, 76], size=1.25, color='gold', w=120),
    ],
}
LOOKS = [n for n in sys.argv[2:] if n in MOMENTS] or list(MOMENTS)


def call(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (PORT, path), data=json.dumps(body).encode() if body is not None else None)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


os.makedirs(os.path.join(HERE, 'looks'), exist_ok=True)
for name in LOOKS:
    call('/new', {})
    r = call('/turn', {'name': 'Looks', 'role': 'author', 'post_only': True, 'ops': [{'op': 'look', 'name': name, 'over': 0}] + MOMENTS[name]})
    for w in r.get('warnings') or []:
        print('  ', name, w)
    time.sleep(13)      # the pen finishes
    r = call('/turn', {'name': 'Looks', 'role': 'author', 'post_only': True, 'ops': [], 'see': True})
    shot = (r.get('a_picture_of_the_board') or {})
    path = shot.get('path') or shot.get('file')
    if not path:
        sys.exit('no picture of the board: %s' % shot)
    out = os.path.join(HERE, 'looks', name + '.jpg')
    subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', path, '-vf', 'crop=iw:iw*9/16:0:0,scale=640:360', '-q:v', '4', out], check=True)
    print(name, os.path.getsize(out))
call('/new', {})
