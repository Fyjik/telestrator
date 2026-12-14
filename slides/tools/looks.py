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
        text('q', 'closer to the Sun?', [6, 16], size=1.45),
        {'op': 'mark', 'on': 'q', 'how': 'strike', 'color': 'coral', 'secs': 90},
        text('no', 'nearest in January!', [6, 27], size=1.1, color='sky'),
        art('globe', [50, 12], 106, "<svg viewBox='0 0 220 150'>"
            "<circle cx='30' cy='76' r='20' stroke='chalk:gold' fill='wash:gold'/><path d='M30 44 L30 36 M30 108 L30 116 M8 54 L2 48 M8 98 L2 104 M52 54 L58 48 M52 98 L58 104' stroke='chalk:gold' fill='none'/>"
            "<path d='M62 52 L112 52 M62 76 L104 76 M62 100 L112 100' stroke='chalk:amber' fill='none'/><path d='M104 46 L113 52 L104 58 M96 70 L105 76 L96 82 M104 94 L113 100 L104 106' stroke='chalk:amber' fill='none'/>"
            "<g transform='rotate(-23 160 76)'><circle cx='160' cy='76' r='44' stroke='chalk' fill='wash:sky'/><path d='M160 14 L160 138' stroke='chalk:gold' fill='none'/>"
            "<path d='M116 76 Q160 92 204 76' stroke='chalk' fill='none' stroke-dasharray='5 5'/><path d='M128 46 Q160 58 192 46' stroke='chalk:pink' fill='none'/></g>"
            "<path d='M160 22 L160 6' stroke='chalk' fill='none' stroke-dasharray='3 4'/><text x='168' y='12'>23.5°</text><text x='92' y='34'>north gets it full</text></svg>"),
        text('so', "it's the tilt", [6, 58], size=1.9, color='gold'),
        {'op': 'mark', 'on': 'so', 'how': 'box', 'secs': 90},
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
        {'op': 'add', 'kind': 'point', 'id': 'a', 'n': 1, 'text': 'not distance', 'at': [6, 16], 'size': 1.6},
        text('a2', 'closest in January!', [18, 27], size=1.2, color='grey'),
        {'op': 'add', 'kind': 'point', 'id': 'b', 'n': 2, 'text': 'the tilt: 23.5°', 'at': [6, 40], 'size': 1.6},
        {'op': 'mark', 'on': 'b', 'how': 'highlight', 'secs': 90},
        text('b2', 'June: north leans in', [18, 52], size=1.25, color='teal'),
        text('b3', 'December: leans away', [18, 62], size=1.25, color='coral'),
        art('doodle', [72, 10], 86, "<svg viewBox='0 0 200 130'><ellipse cx='100' cy='66' rx='86' ry='40' stroke='pencil' fill='none'/>"
            "<circle cx='100' cy='66' r='17' stroke='nib:amber' fill='water:gold'/><path d='M100 40 L100 33 M100 92 L100 99 M74 66 L67 66 M126 66 L133 66 M82 48 L77 43 M118 48 L123 43 M82 84 L77 89 M118 84 L123 89' stroke='nib:amber' fill='none'/>"
            "<circle cx='22' cy='58' r='15' stroke='nib' fill='water:teal'/><path d='M15 38 L29 78' stroke='nib:coral' fill='none'/>"
            "<circle cx='178' cy='74' r='15' stroke='nib' fill='water:sky'/><path d='M171 54 L185 94' stroke='nib:coral' fill='none'/>"
            "<text x='22' y='96' text-anchor='middle'>Dec.</text><text x='178' y='112' text-anchor='middle'>June</text></svg>"),
        text('note', 'south: the other way round!', [96, 70], card='sticky', tilt=-3, size=1.2),
    ],
    # a whiteboard comparison with bold marker arrows and the tilt circled
    'whiteboard': [
        text('t', 'axis tilted 23.5°', [58, 5], size=1.5, color='green'),
        {'op': 'mark', 'on': 't', 'how': 'ring', 'color': 'green', 'secs': 90},
        art('pair', [10, 20], 140, "<svg viewBox='0 0 280 76'>"
            "<circle cx='140' cy='38' r='16' stroke='marker:#d98a00' fill='marker:#f2b632'/><path d='M140 14 L140 6 M140 62 L140 70 M116 38 L108 38 M164 38 L172 38 M123 21 L117 15 M157 21 L163 15 M123 55 L117 61 M157 55 L163 61' stroke='marker:#d98a00' fill='none'/>"
            "<g transform='rotate(23 52 38)'><circle cx='52' cy='38' r='24' stroke='marker:#c8102e' fill='tint:#c8102e'/><path d='M52 6 L52 70' stroke='marker:#c8102e' fill='none'/></g>"
            "<g transform='rotate(23 228 38)'><circle cx='228' cy='38' r='24' stroke='marker:#0b5cab' fill='tint:#0b5cab'/><path d='M228 6 L228 70' stroke='marker:#0b5cab' fill='none'/></g>"
            "<path d='M118 38 L84 38 M92 32 L84 38 L92 44' stroke='marker:#d98a00' fill='none'/><path d='M162 38 L196 38 M188 32 L196 38 L188 44' stroke='marker:#d98a00' fill='none'/></svg>"),
        text('j', 'June: north leans in', [10, 62], color='red', size=1.15),
        text('d', 'December: leans away', [104, 62], color='blue', size=1.15),
        text('j3', 'SUMMER', [20, 76], size=1.6, color='red'),
        text('d3', 'WINTER', [114, 76], size=1.6, color='blue'),
        {'op': 'link', 'from': 'j', 'to': 'j3', 'color': 'red'}, {'op': 'link', 'from': 'd', 'to': 'd3', 'color': 'blue'},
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
        art('fig', [6, 15], 104, "<svg viewBox='0 0 300 150'><path d='M30 108 C62 100 96 44 140 35 C186 30 232 100 272 113 L272 132 L30 132 Z' fill='tint:gold' stroke='none'/>"
            "<path d='M30 12 L30 132 L284 132' stroke='nib' fill='none'/><path d='M30 76 L284 76' stroke='pencil' fill='none' stroke-dasharray='3 5'/>"
            "<path d='M30 108 C62 100 96 44 140 35 C186 30 232 100 272 113' stroke='nib:coral' fill='none'/>"
            "<circle cx='140' cy='35' r='4' fill='coral' stroke='none'/><circle cx='272' cy='113' r='4' fill='sky' stroke='none'/>"
            "<text x='140' y='24' text-anchor='middle'>21 June · 16 h 38</text><text x='262' y='102' text-anchor='end'>21 Dec · 7 h 50</text><text x='36' y='72'>12 h</text>"
            "<text x='30' y='146' text-anchor='middle'>J</text><text x='74' y='146' text-anchor='middle'>M</text><text x='118' y='146' text-anchor='middle'>M</text><text x='162' y='146' text-anchor='middle'>J</text><text x='206' y='146' text-anchor='middle'>S</text><text x='250' y='146' text-anchor='middle'>N</text></svg>"),
        text('cap', 'Hours of daylight, London (51.5° N)', [22, 78], size=1, color='grey'),
        {'op': 'add', 'kind': 'big', 'id': 'n', 'text': '23.5°', 'caption': 'axial tilt', 'at': [116, 20], 'w': 38, 'color': 'coral'},
        text('f2', 'Not distance: the Earth is nearest the Sun in January.', [116, 54], size=1.05, w=40, color='grey'),
    ],
    # the lesson at a kitchen table: a sum worked by hand
    'tablet': [
        text('l1', 'noon sun = 90° − latitude ± 23.5°', [5, 5], pen=True, size=1.3),
        text('l2', 'London: 51.5° N', [5, 22], pen=True, color='sky', size=1.2),
        text('l3', 'June: 90 − 51.5 + 23.5 = 62°', [5, 40], pen=True, color='gold', size=1.2),
        text('l4', 'Dec: 90 − 51.5 − 23.5 = 15°', [5, 56], pen=True, color='coral', size=1.2),
        art('sky', [84, 16], 72, "<svg viewBox='0 0 180 120'><path d='M6 100 L174 100' stroke='nib' fill='none'/>"
            "<path d='M18 100 Q90 -44 162 100' stroke='nib:gold' fill='none'/><path d='M44 100 Q90 54 136 100' stroke='nib:coral' fill='none'/>"
            "<circle cx='90' cy='28' r='10' stroke='nib:gold' fill='glow:gold'/><circle cx='90' cy='77' r='8' stroke='nib:coral' fill='glow:coral'/>"
            "<path d='M84 100 L84 92 L90 86 L96 92 L96 100' stroke='nib:sky' fill='none'/>"
            "<text x='106' y='30'>June, 62° up</text><text x='104' y='74'>Dec., 15°</text><text x='8' y='114'>east</text><text x='154' y='114'>west</text></svg>"),
        {'op': 'mark', 'on': 'l3', 'how': 'underline', 'secs': 90},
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
        art('line', [14, 15], 132, "<svg viewBox='0 0 288 140'>"
            "<path d='M90 28 H212 a44 44 0 0 1 0 88 H198' stroke='#0b5cab' stroke-width='5' fill='none'/><path d='M198 116 H76 a44 44 0 0 1 0 -88 H90' stroke='#00843d' stroke-width='5' fill='none'/>"
            "<path d='M76 38 H212 a34 34 0 0 1 0 68 H76 a34 34 0 0 1 0 -68 Z' stroke='#c8102e' stroke-width='7' fill='none'/>"
            "<circle cx='90' cy='33' r='9' stroke='#182339' stroke-width='3' fill='#fffef7' fill-opacity='1'/><circle cx='198' cy='111' r='9' stroke='#182339' stroke-width='3' fill='#fffef7' fill-opacity='1'/><circle cx='246' cy='72' r='7' stroke='#182339' stroke-width='3' fill='#fffef7' fill-opacity='1'/><circle cx='42' cy='72' r='7' stroke='#182339' stroke-width='3' fill='#fffef7' fill-opacity='1'/>"
            "<circle cx='144' cy='72' r='13' fill='#151a1e' fill-opacity='1' stroke='none'/><circle cx='144' cy='72' r='5' fill='#ffffff' fill-opacity='1' stroke='none'/><text x='144' y='100' text-anchor='middle'>the Sun</text>"
            "<text x='90' y='16' text-anchor='middle'>March</text><text x='198' y='134' text-anchor='middle'>September</text><text x='258' y='76'>June</text><text x='30' y='76' text-anchor='end'>Dec.</text></svg>"),
        text('k1', 'Long days line', [118, 20], size=1, color='blue'),
        text('k2', 'Short days line', [10, 70], size=1, color='green'),
        text('t', 'Tilt 23.5°: change at the equinox', [52, 80], size=1.05),
    ],
    # light in water: the same beam, spread thin or falling full
    'reef': [
        art('light', [8, 3], 144, "<svg viewBox='0 0 288 150'><path d='M0 10 Q24 4 48 10 T96 10 T144 10 T192 10 T240 10 T288 10' stroke='glow:sky' fill='none'/>"
            "<path d='M40 12 L166 50' stroke='glow:gold' fill='none'/><path d='M14 14 L158 66' stroke='glow:gold' fill='none'/><path d='M4 36 L156 86' stroke='glow:amber' fill='none'/><path d='M4 62 L162 106' stroke='glow:teal' fill='none'/><path d='M4 90 L176 126' stroke='glow:teal' fill='none'/>"
            "<g transform='rotate(-23 210 84)'><circle cx='210' cy='84' r='46' stroke='glow:sky' fill='light:sky'/><path d='M210 26 L210 142' stroke='glow:white' fill='none'/><path d='M166 84 Q210 100 254 84' stroke='glow:mint' fill='none' stroke-dasharray='3 6'/></g>"
            "<circle cx='270' cy='34' r='3' stroke='glow:mint' fill='none'/><circle cx='276' cy='22' r='2' stroke='glow:mint' fill='none'/>"
            "<path d='M40 120 q9 -7 18 0 q-9 7 -18 0 M58 120 l6 -5 l0 10 Z' stroke='glow:coral' fill='none'/><path d='M84 138 q7 -5 14 0 q-7 5 -14 0 M98 138 l5 -4 l0 8 Z' stroke='glow:coral' fill='none'/>"
            "<path d='M268 150 Q260 136 268 124 Q276 112 268 100 M280 150 Q286 140 280 130' stroke='glow:teal' fill='none'/></svg>"),
        text('a', 'full on the north, thin on the south', [70, 80], size=1.3, color='gold', w=84),
    ],
    # One observation, a headline and an engraved sun. Rounded hours at Helsinki's solstices.
    'press': [
        art('column', [8, 7], 144,
            "<svg viewBox='0 0 300 150'><g stroke='none' fill-opacity='1'>"
            "<text x='9' y='22' font-size='12' fill='red'>HELSINKI</text>"
            "<text x='8' y='55' font-size='28' fill='white'>The longest day</text>"
            "<path d='M8 66H292M8 70H292M8 138H292' stroke='fine:white'/>"
            "<path d='M11 115A40 40 0 0 1 91 115Z' fill='red'/>"
            "<path d='M7 115H98M13 120H94M20 125H86M30 130H70' stroke='fine:white'/>"
            "<text x='113' y='101' font-size='21' fill='red'>19 hours</text>"
            "<text x='114' y='126' font-size='13' fill='white'>of June daylight</text>"
            "</g></svg>"),
    ],
    # The sun falls behind the far ridge and leaves the lake alight.
    'cinema': [
        art('lake', [4, 8], 152,
            "<svg viewBox='0 0 320 150'><g stroke='none' fill-opacity='1'>"
            "<rect width='320' height='150' fill='#835040'/><path d='M0 29Q160 4 320 28V111H0Z' fill='#c47846'/>"
            "<path d='M0 61Q190 25 320 55V104H0Z' fill='#e5a052'/>"
            "<circle cx='202' cy='68' r='32' fill='#ffdf89'/>"
            "<path d='M0 80L78 46L104 66L129 57L173 76L213 68L258 41L320 59V101H0Z' fill='#8e5040'/>"
            "<path d='M0 63L45 54L124 83L190 93L254 63L320 45V98H0Z' fill='#4e3334'/>"
            "<path d='M0 96H320V150H0Z' fill='#93583d'/>"
            "<path d='M160 99H237M182 104H224M166 109H229M195 115H212M181 122H224M168 131H230' stroke='#ffd581' stroke-width='2'/>"
            "<path d='M0 64L37 74L44 58L51 76L59 71L66 80L90 89L115 108L78 113L135 133L212 147H0Z"
            "M320 61L303 79L293 59L285 81L277 75L267 91L230 99L289 102L243 118L320 130Z' fill='#201d22'/>"
            "<path d='M114 35Q120 32 126 38Q130 31 136 32M143 27Q148 25 151 30Q156 24 160 26' stroke='#351e25' stroke-width='1.8' fill='none'/>"
            "</g></svg>"),
        text('caption','A winter sun', [11, 62], color='white', size=1.8, over=True),
    ],
    # A botanical study. Keep the same outline as chlorophyll recedes.
    'fern': [
        art('leaves', [9, 9], 142,
            "<svg viewBox='0 0 300 150'><text x='150' y='20' font-size='15' text-anchor='middle'>A shorter day</text>"
            + ''.join(
                f"<g transform='translate({x},33) rotate({a},40,50)'>"
                f"<path d='M40 90Q-1 67 17 25Q25 12 40 0Q78 32 65 61Q60 77 40 90Z' stroke='fine:{c}' fill='water:{c}' shade='hatch 30'/>"
                f"<path d='M38 105Q47 56 40 5M42 75L16 48M43 62L66 40M42 47L20 29M42 34L55 21M42 82L60 64' stroke='fine:{c}' fill='none'/></g>"
                for x,a,c in [(18,-21,'green'), (110,-4,'gold'), (200,17,'red')])
            + "</svg>"),
    ],
    'pop': [
        art('tilt', [7, 7], 146,
            "<svg viewBox='0 0 300 150'><g fill-opacity='1' stroke='none'>"
            "<circle cx='231' cy='75' r='59' fill='pink'/><circle cx='211' cy='75' r='59' fill='lime'/>"
            "<path d='M221 17A59 59 0 0 0 221 133A59 59 0 0 0 221 17' fill='#ff8861'/>"
            "<path d='M181 146L242 4M157 52L265 98' stroke='#171649' stroke-width='6'/>"
            "<text x='4' y='42' font-size='22' fill='white'>The tilt</text>"
            "<text x='1' y='103' font-size='47' fill='lime'>23.4°</text></g></svg>"),
    ],
    'arcade': [
        art('game', [8, 7], 144,
            "<svg viewBox='0 0 300 150'><g stroke='none' fill-opacity='1'>"
            "<text x='77' y='23' font-size='16' text-anchor='middle' fill='sky'>Winter</text>"
            "<text x='221' y='23' font-size='16' text-anchor='middle' fill='gold'>Summer</text>"
            + ''.join(
                f"<g transform='translate({x} 0)'><path d='M0 118H31V110H62V103H78V110H119V118H138V132H0Z' fill='{c}'/>"
                f"<path d='M99 109V82H106V109Z' fill='white'/><path d='M85 84V73H92V64H99V57H106V64H113V73H120V84Z' fill='{c}'/>"
                f"<path d='M34 {y}h18v6h6v18h-6v6h-18v-6h-6v-18h6Z' fill='gold'/>"
                "<path d='M72 40h8v4h-8ZM12 92h6v5h-6Z' fill='pink'/></g>"
                for x,c,y in [(4,'sky',73),(158,'mint',34)])
            + "</g></svg>"),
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
