#!/usr/bin/env python3
"""Live slides: a board that sketches itself as someone talks.

The page (index.html, board.js) listens to the speaker, sends the words here, and draws whatever comes back.
A scribe (a Claude sub-agent looping on tools/turn.sh, briefed by SCRIBE.md) reads the words as they arrive and
answers with small operations on the board: add a point, start a sketch, draw more into it, cross something out,
turn the page. An aide, if one is running, fills in the slower things the scribe asks for (a figure looked up, a
careful drawing). Nothing here knows what a good slide is; that is the scribe's job. This file keeps the talk,
the board and the record, and hands each to whoever needs it.

    python3 server.py [port]        (8830 unless given)
"""
import base64, hashlib, json, os, random, re, subprocess, sys, threading, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
TELE = os.path.dirname(ROOT)
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8830
PICS = os.path.join(ROOT, 'pictures')
REFS = os.path.join(ROOT, 'refs')
SESS = os.path.join(ROOT, 'sessions')
RELAY_AFTER = int(os.environ.get('SLIDES_RELAY', '140'))     # turns before a scribe hands over to the one standing by

COLOURS = ['gold', 'coral', 'sky', 'mint', 'pink', 'violet', 'amber', 'white', 'red', 'blue', 'green', 'orange', 'teal', 'lime', 'grey']
KINDS = ['text', 'point', 'big', 'formula', 'quote', 'sketch', 'art', 'model', 'chart', 'image', 'group', 'steps', 'cycle', 'timeline', 'cite', 'wait']
LOOKS = ['night', 'chalk', 'blueprint', 'paper', 'whiteboard', 'neon', 'storybook', 'kraft', 'lecture', 'tablet']
NOTE = {'text': ''}   # a word from the speaker to the scribe, typed on the opening page; kept across talks until changed
OPS = ['add', 'draw', 'edit', 'erase', 'move', 'tuck', 'swap', 'wipe', 'camera', 'mark', 'unmark', 'link', 'focus', 'lead', 'title', 'slide', 'show', 'ask', 'fill', 'clear', 'look', 'next']

lock = threading.Condition()
S = {}


PAGES = {}      # every open copy of the page, by its own id: when last seen, whether it is a board or was opened to listen. Kept across talks
EAR = {'pid': '', 'at': 0, 'said': 0, 'how': ''}       # the one page whose microphone is the talk's: the last one where someone pressed start (or space) to listen
EYE = {'pid': '', 'at': 0}                 # the one page whose survey of the board (boxes, room, overlaps) the hands are told about: a screen that is showing, by preference not a phone
TOUCH = {}      # id -> (who last worked on it, when): so that a wipe by one hand spares what the other has only just drawn
SPARE_S = 30
PICTURES = ('art', 'sketch', 'model', 'image', 'chart')
SHELF = 4   # how many tucked things the shelf holds; a fifth pushes the oldest off


def fresh(keep_agents=False):
    """A new talk: an empty board and an empty record."""
    old = S.get('agents', {}) if keep_agents else {}
    S.clear()
    TOUCH.clear()
    S.update(t0=time.time(), heard=[], interim='', interim_t=0, feed=[], seq=0, slides=[new_slide(1)], cur=0, agents=old, scribe=None,
             page={'used': 0, 'overflow': False, 'seen': 0}, asks={}, nid=0, sid=time.strftime('%m%d-%H%M%S') + ('' if PORT == 8830 else '-%d' % PORT), stop=False, heard_words=0)
    for a in old.values():
        a.update(seen=0, seen_ops=0, given='', first=True)


def new_slide(n):
    return {'n': n, 'title': '', 'things': {}, 'order': [], 'gen': 0, 'idea': {}}


# One thought offered with each fresh board, drawn at random, to take or leave: so that boards do not all come out alike.
IDEAS = {
    'scribe': [
        'this board could be one drawing that keeps growing, with words only as labels on it',
        'no heading this time: start writing where a teacher would, top left, and let it sprawl across',
        'work it like a worked example: one line, then the next line under it, crossing out and correcting as the speaker does',
        'start in the middle with the one thing this is about, and let the rest grow outward from it with arrows',
        'let one huge word or number have the board to itself for a moment, then tuck it into a corner and carry on',
        'two halves: a line down the middle, one side each, in two colours',
        'margin notes: the main thing large on the left, small asides in another colour down the right',
        'a spine across the board (a road, a timeline, a river) that everything hangs from',
        'hardly any words on this one: marks, arrows and rings on what the artist draws',
        'a quick rough doodle of the thing now, to be swapped for the real picture or figure when the artist has it',
        'a small drawing in place of every bullet this time: the thing each line names, in a few strokes',
        'keep the middle empty for one big picture and write only round its edges',
    ],
    'aide': [
        'draw the simple version in a few strokes first, then come back and add the detail to the same drawing over the next turns',
        'a turning three-dimensional model, if the thing has a shape worth walking round',
        'free-hand art (kind "art"): a real little picture of the thing, not a diagram of it',
        'a rough sketch now and the real evidence in its place when you have found it (swap), the sketch tucked in a corner',
        'something that moves: flow along the path, a part that swings, a figure that walks across',
        'a small comic: two figures and a speech bubble can carry a joke or a scene better than a diagram',
        'the real photograph, looked at first, with one thing ringed on it',
        'exact where exactness is the point: a plotted function, real figures with their source',
        'tidy the board for the scribe: tuck what is finished into a corner, fix what overlaps',
        'one illustration as the centrepiece, most of the board, with everything else as labels on it',
        'start close in on one detail (camera) and pull back to show what it is part of, or the other way round',
        'small quiet pictures in the margins: an icon or two that set the mood without asking to be looked at',
        'the same subject as last time would be drawn, but from an unexpected side: a cross-section, a view from above, a close-up, a silhouette',
    ],
}


LOOK_LINES = {
    'night': 'lines of light on dark; things that move',
    'chalk': 'a teacher working it out line by line on a green slate',
    'blueprint': 'how the thing is built: sections, dimensions, capitals, a title block',
    'paper': "someone's own notebook: lists, margin notes, small sketches, a highlighter",
    'whiteboard': 'four fat markers: boxes, arrows, crossings-out, a meeting getting somewhere',
    'neon': 'a sign on a wall: one idea a board, very few words, one emblem drawn large',
    'storybook': 'sepia and watercolour: scenes, characters, speech balloons, a line of narrative',
    'kraft': 'crayon on brown paper: big, silly, faces on things, a comic beside the talk',
    'lecture': 'the formal one: type, photographs with captions, charts with sources',
    'tablet': "a teacher's drawing tablet: black, bright pens, written and drawn by hand at a hand's pace as the words are said, one thing after another, nothing wiped",
}


def drift_note():
    # a long talk in one manner: now and then, one thought that the board may begin to travel. His words (8 Dec): "over the course of a longer presentation ... slowly and subtly evolve the presentation format, almost like it's moving from one style to another ... it's just like another nudge"
    if len(S['heard']) < 2:
        return None
    lk, now_t = S.setdefault('look', {}), time.time() - S['t0']
    span = S['heard'][-1]['t'] - S['heard'][0]['t']
    since = now_t - max(lk.get('t', S['heard'][0]['t']), lk.get('said', 0), S['heard'][0]['t'])
    if span < 300 or since < 240:
        return None
    lk['said'] = now_t
    to = random.choice([k for k in LOOKS if k not in (lk.get('name'), lk.get('toward'))])
    return ('%d minutes in, and the board has looked much the same for the last %d. Unless this talk wants one steady manner (something formal, or a speaker who asked for consistency), it may begin to travel, slowly enough that nobody could say when it changed: the look leaning a step toward another ({"op":"look","toward":"%s","mix":0.3}, further later, and one day all the way), the lettering, the kinds of thing you draw, how full the board runs. Toward %s (%s) is one direction, picked at random. A thought to take or leave'
            % (span // 60, since // 60, to, to, LOOK_LINES[to].split(':')[0]))


def look_seed():
    # one look at random for this talk, never one of the last four offered; the home look twice as likely as any other
    f = os.path.join(SESS, 'looks_lately.json')
    try:
        lately = json.load(open(f))
    except Exception:
        lately = []
    pool = [k for k in LOOKS + ['night'] if k not in lately[-4:]] or LOOKS
    pick = random.choice(pool)
    try:
        json.dump((lately + [pick])[-12:], open(f, 'w'))
    except Exception:
        pass
    return pick


def idea_for(sl, role):
    key = 'aide' if role == 'aide' else 'scribe'
    if sl['idea'].get(key):
        return None
    lately = S.setdefault('ideas_lately', [])
    pool = [i for i in IDEAS[key] if i not in lately] or IDEAS[key]
    pick = random.choice(pool)
    lately.append(pick)
    del lately[:-8]
    sl['idea'][key] = pick
    return pick


def has(sl, tid):
    if tid in sl['things'] or any(tid == x for th in sl['things'].values() for x in th.get('shapes', [])):
        return True
    a, _, b = str(tid).partition('.')      # "thing.part": a named part of a drawing
    return bool(b) and a in sl['things'] and b in sl['things'][a].get('shapes', [])


def svg_parts(o, th):
    """The named groups inside a free drawing are parts either hand can mark, point at, rub out, or redraw in place."""
    if isinstance(o.get('svg'), str):
        for m in re.findall(r"""\bid=['\"]([\w.-]{1,24})['\"]""", o['svg'])[:30]:
            if m not in th.setdefault('shapes', []):
                th['shapes'].append(m)


def where_else(tid):
    for other in S['slides']:
        if other is not S['slides'][S['cur']] and has(other, tid):
            return ' ("%s" is on board %d: bring that board back with show, or point at something here)' % (clip(tid, 24), other['n'])
    return ''


def log(kind, **kw):
    """One line of the talk's record: sessions/ID.jsonl. tools/replay.py and the page's demo mode play these back."""
    try:
        os.makedirs(SESS, exist_ok=True)
        with open(os.path.join(SESS, S['sid'] + '.jsonl'), 'a') as f:
            f.write(json.dumps(dict(t=round(time.time() - S['t0'], 2), k=kind, **kw), ensure_ascii=False) + '\n')
    except Exception:
        pass


# ---------- the board, as far as the server needs to know it (ids, kinds, a few words of each): for checking operations and for telling a scribe what is up

def clip(v, n):
    return re.sub(r'\s+', ' ', str(v)).strip()[:n]


def tidy(op, by):
    """Checks one operation and returns (clean op or None, warning or None). Unknown fields pass through to the page, which draws only what it understands."""
    if not isinstance(op, dict) or op.get('op') not in OPS:
        return None, 'not an operation I know: %s (ops are %s)' % (clip(json.dumps(op), 80), ', '.join(OPS))
    o = dict(op)
    k = o['op']
    sl = S['slides'][S['cur']]
    if k == 'next':     # the artist says what it is about to draw, so that the scribe does not write the same labels in the meantime. Never drawn
        S['artist_next'] = {'what': clip(o.get('what') or o.get('text') or '', 160), 'by': by, 't': time.time()}
        return None, None
    for key in ('color', 'colour'):
        if key in o and o[key] not in COLOURS:
            warn = 'colour "%s" is not on the palette (%s): left in the default' % (clip(o[key], 20), ', '.join(COLOURS[:11]))
            o.pop(key)
            return tidy(o, by)[0], warn
    if 'colour' in o:
        o['color'] = o.pop('colour')
    if k == 'add' or k == 'ask':
        if k == 'ask':
            o['kind'] = 'wait'
            o['want'] = clip(o.get('want', ''), 300)
        if o.get('kind') not in KINDS:
            return None, 'add needs a kind: %s' % ', '.join(KINDS[:-1])
        if not o.get('id'):
            S['nid'] += 1
            o['id'] = 'x%d' % S['nid']
        o['id'] = clip(o['id'], 24)
        if o['id'] in sl['things']:
            return None, 'there is already a thing called "%s" on this slide: edit it, or pick another id' % o['id']
        if o.get('in') and o['in'] not in sl['things']:
            w = 'no group called "%s" here: put in the main column' % clip(o['in'], 24)
            o.pop('in')
            sl['things'][o['id']] = dict(kind=o['kind'], text=words_of(o))
            sl['order'].append(o['id'])
            TOUCH[o['id']] = (by, time.time())
            return o, w
        same = same_words(sl, o)
        sl['things'][o['id']] = dict(kind=o['kind'], text=words_of(o), **({'in': o['in']} if o.get('in') else {}))
        sl['order'].append(o['id'])
        TOUCH[o['id']] = (by, time.time())
        if same:
            return o, '"%s" says the same as "%s", which is already up: erase one, or point at the first (mark, link) instead of writing it twice' % (o['id'], same)
        parts = [clip(sh['id'], 24) for sh in (o.get('shapes') or []) if isinstance(sh, dict) and sh.get('id')]
        if parts:
            sl['things'][o['id']]['shapes'] = parts   # the named parts of a sketch can be marked, erased and pointed at by either hand
        svg_parts(o, sl['things'][o['id']])
        if k == 'ask':
            S['asks'][o['id']] = dict(want=o['want'], slide=sl['n'], t=time.time(), given=False)
        return o, None
    if k == 'draw' and not (o.get('id') or o.get('in')):
        o['id'] = 'board'
    if k == 'draw' and o['id' if o.get('id') else 'in'] == 'board' and 'board' not in sl['things']:
        sl['things']['board'] = dict(kind='sketch', text='strokes drawn straight on the board')
        sl['order'].append('board')
    if k in ('edit', 'fill', 'draw', 'move', 'mark', 'unmark', 'focus', 'lead'):
        tid = o.get('id') or o.get('on') or o.get('in')
        if k == 'focus' and not tid:
            return o, None
        if not has(sl, tid):
            return None, 'nothing called "%s" on this board (it has: %s)%s' % (clip(tid, 24), ', '.join(sl['order'][-14:]) or 'nothing yet', where_else(tid))
        th = sl['things'].get(tid)
        if th is not None and k in ('edit', 'fill'):
            if k == 'fill':
                S['asks'].pop(tid, None)
                if o.get('kind') in KINDS:
                    th['kind'] = o['kind']
            th['text'] = words_of(o) or th.get('text', '')
        if th is not None and k in ('draw', 'edit', 'fill', 'move') and tid != 'board' and TOUCH.get(tid, ('', 0))[0] in (by, ''):
            TOUCH[tid] = (by, time.time())
        if th is not None and (k == 'lead' or (k == 'move' and (o.get('w') or o.get('size') or o.get('at')))):
            th.pop('tucked', None)
        if th is not None and k in ('draw', 'edit'):
            svg_parts(o, th)
        if th is not None and k == 'draw':
            for sh in (o.get('shapes') or []):
                if isinstance(sh, dict) and sh.get('id'):
                    th.setdefault('shapes', []).append(clip(sh['id'], 24))
        return o, None
    if k == 'erase':
        ids = [o['id']] if o.get('id') else list(o.get('ids') or [])
        miss = [i for i in ids if not has(sl, i)]
        for i in ids:
            pa, _, pb = str(i).partition('.')
            if pb and pa in sl['things'] and pb in sl['things'][pa].get('shapes', []):
                sl['things'][pa]['shapes'].remove(pb)       # a rubbed-out part is no longer listed
            if i in sl['things']:
                for j in [j for j, th in sl['things'].items() if th.get('in') == i]:
                    sl['things'].pop(j, None)
                    if j in sl['order']:
                        sl['order'].remove(j)
                sl['things'].pop(i, None)
                if i in sl['order']:
                    sl['order'].remove(i)
                S['asks'].pop(i, None)
                who = TOUCH.pop(i, (by, 0))[0]
                if who != by and who in S['agents']:
                    S['agents'][who].setdefault('gone', []).append(i)
        return o, ('nothing called %s to erase' % ', '.join(map(str, miss)) if miss else None)
    if k == 'link':
        for end in ('from', 'to'):
            if not has(sl, o.get(end)):
                return None, 'link: nothing called "%s" on this board%s' % (clip(o.get(end), 24), where_else(o.get(end)))
        return o, None
    if k == 'camera':
        if isinstance(o.get('to'), str) and not has(sl, o['to']):
            return None, 'camera: nothing called "%s" on this board (leave "to" out to see the whole board again)' % clip(o['to'], 24)
        return o, None
    if k == 'tuck':
        ids = [o['id']] if o.get('id') else list(o.get('ids') or [])
        miss = [i for i in ids if i not in sl['things']]
        o['ids'] = [i for i in ids if i in sl['things']]
        for n, i in enumerate(o['ids']):
            if not sl['things'][i].get('tucked'):
                sl['things'][i]['tucked'] = time.time() + n / 1000.0
        o.pop('id', None)
        off = shelf_overflow(sl, by)
        if off:
            o['drop'] = off
        note = ['nothing called %s to tuck away' % ', '.join(map(str, miss))] if miss else []
        if off:
            note.append('the shelf holds %d: the oldest thing on it, %s, has gone to make room' % (SHELF, ', '.join(off)))
        return (o if o['ids'] else None), ('; '.join(note) or None)
    if k == 'swap':
        tid = clip(o.get('id', ''), 24)
        if o.get('kind') not in KINDS:
            return None, 'swap needs the id of what is there and the kind of what replaces it: %s' % ', '.join(KINDS[:-1])
        if tid not in sl['things']:
            return tidy(dict(o, op='add'), by)
        old = sl['things'][tid]
        if o.get('old') == 'tuck':
            sl['things'][tid + '_was'] = old
            sl['order'].insert(sl['order'].index(tid), tid + '_was')
        sl['things'][tid] = dict(kind=o['kind'], text=words_of(o))
        parts = [clip(sh['id'], 24) for sh in (o.get('shapes') or []) if isinstance(sh, dict) and sh.get('id')]
        if parts:
            sl['things'][tid]['shapes'] = parts
        S['asks'].pop(tid, None)
        return o, None
    if k == 'wipe':
        keep = [i for i in (o.get('keep') or []) if i in sl['things']]
        drop = set(o.get('drop') or [])
        # what the other hand put up or was still drawing a moment ago is left where it is: two hands at one board do not rub out each other's wet ink
        theirs = [i for i in sl['things'] if i not in keep and i not in drop and i != 'board' and TOUCH.get(i, (by, 0))[0] not in (by, 'server') and not sl['things'][i].get('in')]
        stay = [i for i in theirs if time.time() - TOUCH[i][1] < SPARE_S]
        aside = [i for i in theirs if i not in stay and sl['things'][i].get('kind') in PICTURES and not sl['things'][i].get('tucked')]
        if o.get('tuck') is not False:
            for n, i in enumerate(keep):
                if not sl['things'][i].get('tucked'):
                    sl['things'][i]['tucked'] = time.time() + n / 1000.0
        keep = keep + aside
        for n, i in enumerate(aside):
            sl['things'][i]['tucked'] = time.time() + .5 + n / 1000.0
        shelf = sorted([i for i in keep if sl['things'][i].get('tucked')], key=lambda i: sl['things'][i]['tucked'])
        keep = [i for i in keep if i not in shelf[:-SHELF]]   # the shelf holds a few: the oldest beyond that go with the wipe
        aside = [i for i in aside if i in keep]
        kept = set(keep) | set(stay) | {i for i, th in sl['things'].items() if th.get('in') in keep}
        lost = {}
        for i in list(sl['things']):
            if i not in kept:
                sl['things'].pop(i)
                S['asks'].pop(i, None)
                who = TOUCH.pop(i, (by, 0))[0]
                if who != by and i != 'board':
                    lost.setdefault(who, []).append(i)
        for who, ids in lost.items():
            if who in S['agents']:
                S['agents'][who].setdefault('gone', []).extend(ids)
        o['stay'] = stay
        sl['order'] = [i for i in sl['order'] if i in kept]
        sl['title'] = clip(o.get('title', ''), 80)
        sl['gen'] += 1
        sl['idea'] = {}
        sl['fresh_at'], sl['fresh_words'], sl['said_stood'] = time.time(), None, False
        o['keep'] = keep
        o.pop('drop', None)
        S['page']['used'] = 0
        S['page']['overflow'] = False
        S['page']['notes'] = []
        note, often = [], None
        ws = S.setdefault('wipes', [])
        ws.append(time.time())
        if len(ws) >= 3 and ws[-1] - ws[-3] < 150:   # a nudge, as the rest are: wiping at every new thought makes slides of a board
            often = ('that is the third wipe in %d seconds. A board wiped at every new thought is a slide deck again, and he asked for "a much more dynamic thing than a slide": often the better move is smaller (tuck the last picture, rub out two lines, let the new thing lead beside what is still there), keeping the wipe for a real turn in the talk. A thought, not a rule' % (ws[-1] - ws[-3]))
        if stay:
            note.append('left in place, because the other hand had only just put them up or was still drawing them: %s. Work round them' % ', '.join(stay))
        if aside:
            note.append('stood small on the shelf and not rubbed out, because they are the other hand\'s finished pictures: %s (the next wipe takes them)' % ', '.join(aside))
        if stay or aside:
            note.append('They are the other hand\'s work for what is being said now, and take it many seconds to draw: leave them be and build the new board round them')
        if often:
            note.append(often)
        return o, ('. '.join(note) or None)
    if k == 'slide':
        S['slides'].append(new_slide(len(S['slides']) + 1))
        S['cur'] = len(S['slides']) - 1
        S['slides'][S['cur']]['title'] = clip(o.get('title', ''), 80)
        S['page']['used'] = 0
        S['page']['overflow'] = False
        S['page']['notes'] = []
        S['page']['boxes'] = {}
        return o, None
    if k == 'title':
        sl['title'] = clip(o.get('text', ''), 80)
        return o, None
    if k == 'show':
        n = o.get('slide')
        if not isinstance(n, int) or not 1 <= n <= len(S['slides']):
            return None, 'show needs a slide number from 1 to %d' % len(S['slides'])
        S['cur'] = n - 1
        S['slides'][S['cur']].update(fresh_at=time.time(), fresh_words=None, said_stood=False)
        return o, None
    if k == 'look':
        lk = S.setdefault('look', {})
        if o.get('toward') is not None and o.get('toward') not in LOOKS:
            return None, 'look: "toward" is one of %s' % ', '.join(LOOKS)
        if not o.get('name') and o.get('toward'):
            o['name'] = lk.get('name') or 'night'   # a lean alone: the look stays, its colours and ground go part of the way to another's
        if o.get('name') not in LOOKS:
            return None, 'look needs a name: %s' % ', '.join(LOOKS)
        if o.get('toward') == o['name']:
            o.pop('toward')
        if o.get('toward'):
            try:
                o['mix'] = round(max(0.0, min(1.0, float(o.get('mix', .3)))), 2)
            except Exception:
                o['mix'] = .3
            if o['mix'] >= .97:   # all the way over is simply the other look
                o['name'] = o.pop('toward')
                o.pop('mix')
        else:
            o.pop('mix', None)
        if 'over' in o:
            try:
                o['over'] = max(0.0, min(20.0, float(o['over'])))
            except Exception:
                o.pop('over')
        lk.update(name=o['name'], toward=o.get('toward'), mix=o.get('mix'), t=time.time() - S['t0'])
        return o, None
    if k == 'clear':
        sl['things'].clear()
        sl['order'].clear()
        return o, None
    return o, None




def shelf_overflow(sl, by):
    # the oldest tucked things beyond what the shelf holds: taken off the board's model here, rubbed out by the page ("drop" on the op), and their makers told
    shelf = sorted([i for i, th in sl['things'].items() if th.get('tucked') and not th.get('in')], key=lambda i: sl['things'][i]['tucked'])
    off = shelf[:-SHELF] if len(shelf) > SHELF else []
    for i in off:
        sl['things'].pop(i, None)
        S['asks'].pop(i, None)
        who = TOUCH.pop(i, (by, 0))[0]
        if who != by and who in S['agents']:
            S['agents'][who].setdefault('gone', []).append(i)
    if off:
        sl['order'] = [i for i in sl['order'] if i not in off]
    return off


def same_words(sl, o):
    """The id of a thing already up that says just what this new one says (a scribe after a wipe writes a kept line again)."""
    if o.get('kind') not in ('text', 'point', 'big', 'formula', 'quote') or not o.get('text'):
        return None
    w = re.sub(r'[^a-z0-9 ]', '', str(o['text']).lower()).strip()
    if len(w) < 6:
        return None
    for i, th in sl['things'].items():
        if th.get('kind') in ('text', 'point', 'big', 'formula', 'quote') and re.sub(r'[^a-z0-9 ]', '', str(th.get('text', '')).split(' | ')[0].lower()).strip() == w:
            return i
    return None


def words_of(o):
    """A few words that stand for a thing in the listing given to a scribe."""
    bits = [o.get('title'), o.get('text'), o.get('sub'), o.get('caption'), o.get('want'), o.get('q')]
    if isinstance(o.get('items'), list):
        bits.append(' > '.join(clip(i if not isinstance(i, list) else ' '.join(map(str, i)), 30) for i in o['items'][:6]))
    if isinstance(o.get('labels'), list):
        bits.append(', '.join(clip(i, 16) for i in o['labels'][:8]))
    return clip(' | '.join(str(b) for b in bits if b), 90)


def listing():
    """What is on the board, short enough to hand over every time it is asked for."""
    sl = S['slides'][S['cur']]
    boxes = S['page'].get('boxes') or {}
    return {'board': sl['n'], 'of': len(S['slides']), 'title': sl['title'],
            'things': [dict(id=i, **{('parts' if k == 'shapes' else k): (v[-14:] if k == 'shapes' else v) for k, v in sl['things'][i].items() if v}, **({'box': boxes[i]} if i in boxes else {})) for i in sl['order'] if i in sl['things']],
            'free_room': S['page'].get('free') or [],
            'earlier_slides': [{'n': s['n'], 'title': s['title']} for s in S['slides'] if s is not sl][-8:]}


def push(op, by):
    """Puts one operation into the feed the page reads."""
    S['seq'] += 1
    S['feed'].append({'seq': S['seq'], 't': round(time.time() - S['t0'], 2), 'by': by, 'op': op})
    log('op', by=by, op=op)


# ---------- pictures: the lead picture of the best-matching Wikipedia article (free licences), fetched small. Only the search words leave the Mac.

def img_size(path):
    try:
        b = open(path, 'rb').read(200000)
        if b[:8] == b'\x89PNG\r\n\x1a\n':
            return int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')
        i = 2
        while i < len(b) - 9:
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                return int.from_bytes(b[i + 7:i + 9], 'big'), int.from_bytes(b[i + 5:i + 7], 'big')
            i += 2 + int.from_bytes(b[i + 2:i + 4], 'big')
    except Exception:
        pass
    return None


def picture(query, skip=0):
    UA = {'User-Agent': 'live-slides-reference/1.0'}

    def get(url, cap=4000000):
        if urlparse(url).scheme != 'https' or not re.search(r'(^|\.)(wikipedia|wikimedia)\.org$', urlparse(url).hostname or ''):
            raise ValueError('not a Wikimedia address')
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=6) as r:
            b = r.read(cap + 1)
        if len(b) > cap:
            raise ValueError('too large')
        return b
    api = 'https://en.wikipedia.org/w/api.php?format=json&action=query&'
    d = json.loads(get(api + urllib.parse.urlencode({'generator': 'search', 'gsrsearch': query, 'gsrlimit': 5, 'prop': 'pageimages', 'pithumbsize': 800, 'piprop': 'thumbnail|name'})))
    pages = sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda q: q.get('index', 99))
    pages = [q for q in pages if (q.get('thumbnail') or {}).get('source') and q.get('pageimage')]
    if not pages:
        return None
    q = pages[min(max(0, skip), len(pages) - 1)]
    credit = ''
    try:
        d2 = json.loads(get(api + urllib.parse.urlencode({'titles': 'File:' + q['pageimage'], 'prop': 'imageinfo', 'iiprop': 'extmetadata', 'iiextmetadatafilter': 'Artist|LicenseShortName'})))
        for p in (d2.get('query') or {}).get('pages', {}).values():
            em = ((p.get('imageinfo') or [{}])[0].get('extmetadata') or {})
            who = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', (em.get('Artist') or {}).get('value', ''))).strip()[:40]
            credit = ', '.join(x for x in (who, (em.get('LicenseShortName') or {}).get('value', '')[:20]) if x)
    except Exception:
        pass
    b = get(q['thumbnail']['source'])
    ext = 'jpg' if b[:2] == b'\xff\xd8' else 'png' if b[:8] == b'\x89PNG\r\n\x1a\n' else None
    if not ext:
        return None
    os.makedirs(PICS, exist_ok=True)
    name = 'p-' + hashlib.sha1(q['pageimage'].encode()).hexdigest()[:10] + '.' + ext
    open(os.path.join(PICS, name), 'wb').write(b)
    wh = img_size(os.path.join(PICS, name)) or (4, 3)
    return {'src': 'pic/' + name, 'credit': ('Wikipedia · ' + credit).rstrip(' ·'), 'ratio': round(wh[0] / float(wh[1]), 3), 'what': q.get('title', ''), 'others': [x.get('title', '') for x in pages if x is not q][:4]}


def find_picture(tid, o, slide_n):
    """Runs beside the talk: the frame is already on the board; the picture lands in it when found, or the frame is rubbed out."""
    try:
        if o.get('ref'):
            got = ref_page(o.get('ref'), o.get('page', 1))
        else:
            got = picture(clip(o.get('q') or o.get('caption') or '', 80))
    except Exception as e:
        got = None
        log('picture-failed', why=str(e)[:160])
    with lock:
        if S['slides'][S['cur']]['n'] != slide_n or tid not in S['slides'][S['cur']]['things']:
            return
        if got:
            push(dict(op='edit', id=tid, **got), 'server')
        else:
            tidy({'op': 'erase', 'id': tid}, 'server')
            push({'op': 'erase', 'id': tid}, 'server')
        lock.notify_all()


# ---------- reference decks: PDFs, pictures and notes put in refs/ before a talk. The scribe is told what is in them and can show a page or use what it says.

REF = {'decks': [], 'at': 0}


def scan_refs():
    decks = []
    if os.path.isdir(REFS):
        cache = os.path.join(REFS, '.cache')
        for f in sorted(os.listdir(REFS)):
            p = os.path.join(REFS, f)
            stem, ext = os.path.splitext(f)
            ext = ext.lower()
            if f.startswith('.') or not os.path.isfile(p):
                continue
            if ext == '.pdf':
                out = os.path.join(cache, stem)
                try:
                    if not os.path.isdir(out) or os.path.getmtime(out) < os.path.getmtime(p):
                        os.makedirs(out, exist_ok=True)
                        subprocess.run(['pdftoppm', '-png', '-r', '70', p, os.path.join(out, 'p')], timeout=120, check=True)
                    pages = sorted(x for x in os.listdir(out) if x.endswith('.png'))
                    txt = subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True, timeout=60).stdout.split('\f')
                    decks.append({'deck': stem, 'pages': [{'page': i + 1, 'says': clip(txt[i] if i < len(txt) else '', 220), 'file': os.path.join(out, pg)} for i, pg in enumerate(pages)][:80]})
                except Exception as e:
                    log('ref-failed', file=f, why=str(e)[:160])
            elif ext in ('.png', '.jpg', '.jpeg'):
                decks.append({'deck': stem, 'pages': [{'page': 1, 'says': 'a picture: ' + stem.replace('-', ' ').replace('_', ' '), 'file': p}]})
            elif ext in ('.txt', '.md'):
                try:
                    decks.append({'deck': stem, 'notes': open(p, errors='replace').read()[:6000]})
                except Exception:
                    pass
    REF['decks'] = decks
    REF['at'] = time.time()


def ref_page(deck, page):
    for d in REF['decks']:
        if d['deck'] == deck:
            for pg in d.get('pages', []):
                if pg['page'] == page:
                    wh = img_size(pg['file']) or (4, 3)
                    return {'src': 'ref/%s/%d' % (urllib.parse.quote(deck), page), 'credit': deck, 'ratio': round(wh[0] / float(wh[1]), 3), 'framed': True}
    return None


def refs_for_scribe():
    return [{'deck': d['deck'], **({'notes': d['notes']} if 'notes' in d else {'pages': [{'page': p['page'], 'says': p['says']} for p in d['pages']]})} for d in REF['decks']]


# ---------- sound to words, for browsers without speech recognition of their own (ElevenLabs, the telestrator's key; off unless the page asks for it)

def stt(data, mime):
    kf = os.path.join(TELE, 'elevenlabs.key')
    if not os.path.exists(kf):
        return None
    try:
        key = open(kf).read().strip()
        bd = '----slides%d' % int(time.time() * 1000)
        ext = 'mp4' if 'mp4' in mime else ('wav' if 'wav' in mime else 'webm')
        parts = [b'--' + bd.encode() + b'\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v2\r\n',
                 b'--' + bd.encode() + b'\r\nContent-Disposition: form-data; name="tag_audio_events"\r\n\r\nfalse\r\n',
                 b'--' + bd.encode() + ('\r\nContent-Disposition: form-data; name="file"; filename="q.%s"\r\nContent-Type: %s\r\n\r\n' % (ext, mime.split(';')[0])).encode() + data + b'\r\n',
                 b'--' + bd.encode() + b'--\r\n']
        req = urllib.request.Request('https://api.elevenlabs.io/v1/speech-to-text', data=b''.join(parts), headers={'xi-api-key': key, 'Content-Type': 'multipart/form-data; boundary=' + bd})
        return clip(json.loads(urllib.request.urlopen(req, timeout=12).read()).get('text', ''), 2000)
    except Exception as e:
        log('stt-failed', why=str(e)[:200])
        return None


# ---------- a turn: a scribe hands in what it wants drawn and is given the next words

def seen_page(pid, **kw):
    """A copy of the page has been in touch. (Hold the lock.)"""
    if not pid:
        return {}
    for k in [k for k, v in PAGES.items() if time.time() - v['seen'] > 120]:
        del PAGES[k]
    pg = PAGES.setdefault(pid, {'born': time.time(), 'small': False})
    pg['seen'] = time.time()
    pg.update({k: v for k, v in kw.items() if v is not None})
    return pg


def ear_live():
    pg = PAGES.get(EAR['pid'])
    return bool(pg and time.time() - pg['seen'] < 30)


def status(pid=''):
    """What any open page may know about the set-up, for its status view: nothing here is private to the Mac."""
    now = time.time()
    roles = [a['role'] for a in S['agents'].values() if now - a.get('last', 0) < 400]
    return {'scribe': bool(S['scribe']), 'artist': 'aide' in roles, 'ear': 'here' if EAR['pid'] and EAR['pid'] == pid else ('other' if ear_live() else ''),
            'heard_s_ago': round(now - EAR['said'], 1) if EAR['said'] else None, 'screens': sum(1 for v in PAGES.values() if now - v['seen'] < 30), 'words': S['heard_words'], 'eye': bool(EYE['pid'] and EYE['pid'] == pid)}


def said(text, final, pid='', claim=False, typed=False, how=''):
    """Words from the page. A final piece is kept; an unfinished one replaces the last unfinished one.
    Only one page is the talk's ear: the last one where someone chose to listen. Words from any other page's microphone are dropped (two open laptops would write everything twice); a typed line is always taken."""
    text = clip(text, 1500)
    with lock:
        if pid and not typed:
            seen_page(pid)
            if claim or not ear_live() or EAR['pid'] == pid:
                if EAR['pid'] != pid:
                    log('ear', page=pid[:6], how=how)
                EAR.update(pid=pid, at=time.time(), how=how or EAR.get('how', ''))
            else:
                return False
        if text:
            EAR['said'] = time.time()
        S['cap'] = S.get('cap', 0) + 1
        if final:
            if text:
                S['heard'].append({'t': round(time.time() - S['t0'], 1), 'text': text})
                S['heard_words'] += len(text.split())
                log('say', text=text)
            S['interim'] = ''
        else:
            if text and not S['interim']:
                S['interim_t'] = time.time()
            S['interim'] = text
        lock.notify_all()
    return True


def turn(b):
    name = clip(b.get('name') or 'A', 12)
    role = {'artist': 'aide', 'illustrator': 'aide'}.get(b.get('role'), b.get('role'))
    role = role if role in ('scribe', 'aide', 'standby') else 'scribe'
    warnings = []
    with lock:
        a = S['agents'].setdefault(name, dict(role=role, seen=0, seen_ops=S['seq'], given='', turns=0, first=True, born=time.time()))
        if a.get('gave_at'):
            log('turn', by=name, think_s=round(time.time() - a['gave_at'], 1), ops=len(b.get('ops') or []), had=a.get('gave_words', 0))
        a['last'] = time.time()
        a['turns'] += 1
        if role == 'scribe' and S['scribe'] in (None, name):
            S['scribe'] = name
        elif role == 'scribe' and S['scribe'] != name:
            other = S['agents'].get(S['scribe'], {})
            if time.time() - other.get('last', 0) > 90:
                S['scribe'] = name
            else:
                role = 'standby'
        a['role'] = role
        ops = b.get('ops') if isinstance(b.get('ops'), list) else []
        if role == 'aide' and ops and a.get('saw_slide') and a['saw_slide'] != (S['slides'][S['cur']]['n'], S['slides'][S['cur']]['gen']) and not b.get('anyway'):
            warnings.append('the board was wiped or changed for a new one while you were drawing: what you sent has gone onto the board as it is now (anything aimed at a thing that has gone is named below). Look at the listing, and move or drop what no longer belongs')
        if (S.get('artist_next') or {}).get('by') == name:
            S['artist_next'] = None            # the artist is back with it: what it said was next is now drawn, or dropped
        for op in ops[:40]:
            try:
                clean, w = tidy(op, name)
            except Exception as e:
                clean, w = None, 'could not read %s: %s' % (clip(json.dumps(op), 60), str(e)[:80])
            if w:
                warnings.append(w)
            if clean:
                push(clean, name)
                if clean['op'] in ('add', 'fill') and clean.get('kind') == 'image' and not clean.get('src'):
                    threading.Thread(target=find_picture, args=(clean['id'], clean, S['slides'][S['cur']]['n']), daemon=True).start()
        if ops:
            a['seen_ops'] = S['seq']
        if b.get('bye'):
            if S['scribe'] == name:
                S['scribe'] = None
            S['agents'].pop(name, None)
            lock.notify_all()
            return {'bye': True}
        lock.notify_all()
        # ---- now wait for something to say back
        end = time.time() + float(b.get('wait', 50))
        if time.time() - (S['t0'] + (S['heard'][-1]['t'] if S['heard'] else 0)) > 150 and not S['interim']: end = max(end, time.time() + 240)   # a silent room: nobody has spoken for a while, so a turn waits four minutes instead of one (words still wake it at once), and an idle pair costs a quarter as much
        why = 'quiet'
        while True:
            now = time.time()
            if S['stop']:
                why = 'stop'
                break
            if a.get('sid') not in (None, S['sid']):
                why = 'new talk'
                break
            if a['role'] == 'standby':
                act = S['agents'].get(S['scribe'] or '', {})
                if S['scribe'] is None or (now - act.get('last', 0) > 45 and len(S['heard']) > act.get('seen', 0)):
                    S['scribe'] = name
                    a['role'] = 'scribe'
                    a['first'] = True
                    a['seen'] = max(0, len(S['heard']) - 2)
                    why = 'you are the scribe now'
                    break
            elif a['role'] == 'scribe':
                if len(S['heard']) > a['seen']:
                    why = 'words'
                    break
                it = S['interim']
                if it and it != a['given'] and len(it.split()) - len(a['given'].split()) >= 9 and now - S['interim_t'] > 1.2:
                    why = 'words'
                    break
            else:   # the illustrator: wakes when asked for something, or when there is a fair stretch of new talk to draw from
                if any(not q['given'] for q in S['asks'].values()):
                    why = 'asked'
                    break
                fresh_words = sum(len(h['text'].split()) for h in S['heard'][a['seen']:])
                if fresh_words >= 30 or (fresh_words >= 8 and now - a.get('gave_at', a['born']) > 16):
                    why = 'words'
                    break
            if now >= end:
                break
            lock.wait(min(end - now, 5))
        a['sid'] = S['sid']
        a['last'] = time.time()
        for i, q in list(S['asks'].items()):   # a pencilled frame nobody filled in three quarters of a minute is rubbed out again: an empty frame is not left hanging on the board
            if time.time() - q['t'] > 45 and i in S['slides'][S['cur']]['things']:
                tidy({'op': 'erase', 'id': i}, 'server')
                push({'op': 'erase', 'id': i}, 'server')
        out = {}
        if warnings:
            out['warnings'] = warnings[:6]
        if why == 'stop':
            return dict(out, stop=True)
        new = S['heard'][a['seen']:]
        if a['role'] == 'scribe':
            if new:
                out['new'] = ' '.join(h['text'] for h in new)
                a['given'] = ''
            it = S['interim']
            if it and (len(it.split()) >= 5 or not new):
                out['unfinished'] = it
                a['given'] = it
            a['seen'] = len(S['heard'])
        elif a['role'] == 'aide':
            asks = [dict(id=i, want=q['want']) for i, q in S['asks'].items() if not q['given']]
            for q in S['asks'].values():
                q['given'] = True
            if asks:
                out['asked'] = asks
            if new:
                out['new'] = ' '.join(h['text'] for h in new)
            out['said_before_that'] = ' '.join(h['text'] for h in S['heard'][:a['seen']])[-700:]
            out['board'] = listing()
            a['saw_slide'] = (S['slides'][S['cur']]['n'], S['slides'][S['cur']]['gen'])
            a['seen'] = len(S['heard'])
        others = [f for f in S['feed'] if f['seq'] > a['seen_ops'] and f['by'] != name]
        a['seen_ops'] = S['seq']
        if others:
            out['drawn_by_others'] = [dict(f['op'], hand=f['by']) for f in others][-12:]
        nx = S.get('artist_next')
        if nx and nx['by'] != name and time.time() - nx['t'] < 40 and nx.get('what'):
            out['the_artist_is_drawing'] = nx['what'] + '  (on its way: leave it room, and do not write its labels yourself)'
        if a.get('gone'):
            out['gone'] = 'no longer on the board since your last turn (rubbed out by the other hand, or a picture that could not be found, or a frame nobody filled): %s' % ', '.join(a.pop('gone')[-12:])
        if not out.get('new') and not out.get('unfinished') and not out.get('asked') and why in ('quiet',):
            out['quiet_s'] = int(time.time() - (S['t0'] + (S['heard'][-1]['t'] if S['heard'] else 0)))
        out['used'] = S['page'].get('used', 0)
        if S['page'].get('sound'):
            out['sound'] = 'the speaker has turned sound on: a step may carry "sfx" (tick pop thud ding chime whoosh scratch rise fall rimshot tada blip). Sparingly: the moment a thing lands, a punchline, a reveal'
        if S['page'].get('overflow'):
            out['full'] = 'the board is getting full. Make room by the smallest move that does it: rub out lines that have done their work, tuck a finished picture onto the shelf, shrink something. A wipe is for when the talk itself turns'
        if S['page'].get('free') and a['role'] in ('scribe', 'aide'):
            out['free_room'] = S['page']['free']
        if S['page'].get('notes'):
            out['look_again'] = S['page']['notes'][:4]   # what the page itself can see is wrong: things overlapping or running off the edge. Whoever sees it first can fix it
        if a['role'] == 'aide' and S['page'].get('used', 1) < .34:      # a nudge, once a board: a small picture alone on an empty board does not carry to the back of a room
            sl0, bx = S['slides'][S['cur']], S['page'].get('boxes') or {}
            pics = [(bx[i][2] * bx[i][3], i) for i in sl0['order'] if i in bx and sl0['things'].get(i, {}).get('kind') in ('art', 'sketch', 'model', 'image', 'chart') and not sl0['things'][i].get('tucked')]
            if pics and max(pics)[0] < 2900 and not sl0.get('said_room') and time.time() - TOUCH.get(max(pics)[1], ('', 0))[1] > 6:
                sl0['said_room'] = True
                out['room_to_grow'] = 'most of the board is empty and its biggest picture, "%s", covers under a fifth of it. If it is the heart of this board, it could be far larger ({"op":"move","id":"%s","w":90}); a thought, yours to take or leave' % (max(pics)[1], max(pics)[1])
        if a['role'] == 'aide':      # a nudge, once a board: a board that has stood through a lot of talk may no longer be about what is being said
            sl1 = S['slides'][S['cur']]
            if sl1.get('fresh_words') is None: sl1['fresh_at'], sl1['fresh_words'] = sl1.get('fresh_at') or time.time(), S['heard_words']
            if not sl1.get('said_stood') and time.time() - sl1['fresh_at'] > 140 and S['heard_words'] - sl1['fresh_words'] > 240:
                sl1['said_stood'] = True
                out['this_board_has_stood'] = 'this board has stood for %d minutes and about %d words. If the talk has turned (a digression, a new part), you might give it a board of its own: {"op":"slide","title":...} keeps this one whole and {"op":"show","slide":%d} brings it back when the speaker returns to it; or redraw the picture that has led for so long. If the talk is still on this board\'s subject, leave it. Only a thought; you are the one listening' % (round((time.time() - sl1['fresh_at']) / 60), S['heard_words'] - sl1['fresh_words'], S['cur'] + 1)
        idea = idea_for(S['slides'][S['cur']], a['role']) if a['role'] in ('scribe', 'aide') else None
        if idea:
            out['an_idea_for_this_board'] = idea + '  (one thought at random, to take or leave)'
        drift = drift_note() if a['role'] == 'aide' else None
        if drift:
            out['a_thought_for_a_long_talk'] = drift
        out['t'] = int(time.time() - S['t0'])
        a['gave_at'] = time.time()
        a['gave_words'] = len((out.get('new') or '').split()) + len((out.get('unfinished') or '').split())
        if a['first'] or b.get('board'):
            out['board'] = listing()
        if a['first']:
            a['first'] = False
            if why == 'you are the scribe now':
                out['you_are'] = 'the scribe now: the one before you has gone. The board is as listed; carry on from the words below'
                out['said_before'] = ' '.join(h['text'] for h in S['heard'][:a['seen']])[-1200:]
            elif a['role'] == 'standby':
                out['you_are'] = 'standing by: another scribe has the talk. Keep calling; you will be told when it is yours'
            elif S['heard'][:max(0, len(S['heard']) - len(new))]:
                out['said_before'] = ' '.join(h['text'] for h in S['heard'][:len(S['heard']) - len(new)])[-1200:]
            if a['role'] == 'aide' and S.get('look_seed_for') != S['sid'] and not S['heard_words'] > 400:
                S['look_seed_for'] = S['sid']
                k = look_seed()
                out['a_look_for_this_talk'] = '%s (%s). One seed at random, described in LOOKS.md: take it, bend it, or choose another once you hear what the talk is. Whatever the speaker asks for comes first' % (k, LOOK_LINES[k])
            if REF['decks']:
                out['references'] = refs_for_scribe()
            if NOTE['text']:
                out['the_speaker_typed_this_for_you'] = NOTE['text']
        if a['role'] == 'scribe' and a['turns'] >= RELAY_AFTER and S['scribe'] == name and any(x.get('role') == 'standby' for x in S['agents'].values()):
            out['relay'] = 'you have done many turns: send your last operations with "bye": true and stop; the scribe standing by takes over'
        if time.time() - S['page'].get('seen', time.time()) > 1200 and time.time() - a['born'] > 1200:
            out['stop'] = True
        return out


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def local(self):
        return self.client_address[0] in ('127.0.0.1', '::1') and not any(h in self.headers for h in ('Cf-Connecting-Ip', 'Cf-Ray', 'X-Forwarded-For'))

    def send(self, code, body, ctype='application/json', cache=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', cache or 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def file(self, path, ctype, cache='no-store'):
        try:
            self.send(200, open(path, 'rb').read(), ctype, cache)
        except OSError:
            self.send(404, {'error': 'not found'})

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        p = u.path
        try:
            if p in ('/', '/index.html'):
                return self.file(os.path.join(ROOT, 'index.html'), 'text/html; charset=utf-8')
            if p == '/board.js':
                return self.file(os.path.join(ROOT, 'board.js'), 'text/javascript; charset=utf-8')
            if p in ('/scribe.js', '/kit.js', '/props.js'):   # the main Telestrator's handwriting, drawing parts and ready-made objects
                return self.file(os.path.join(TELE, p[1:]), 'text/javascript; charset=utf-8')
            m = re.fullmatch(r'/fonts/([A-Za-z0-9-]+\.(?:woff2|ttf))', p)
            if m:
                return self.file(os.path.join(TELE, 'fonts', m.group(1)), 'font/woff2', 'max-age=86400')
            m = re.fullmatch(r'/pic/(p-[0-9a-f]{10}\.(jpg|png))', p)
            if m:
                return self.file(os.path.join(PICS, m.group(1)), 'image/jpeg' if m.group(2) == 'jpg' else 'image/png', 'max-age=3600')
            m = re.fullmatch(r'/ref/([^/]+)/(\d+)', p)
            if m:
                deck = urllib.parse.unquote(m.group(1))
                for d in REF['decks']:
                    if d['deck'] == deck:
                        for pg in d.get('pages', []):
                            if pg['page'] == int(m.group(2)):
                                return self.file(pg['file'], 'image/png' if pg['file'].lower().endswith('.png') else 'image/jpeg', 'max-age=600')
                return self.send(404, {'error': 'no such page'})
            m = re.fullmatch(r'/demo/([a-z0-9-]+)', p)
            if m:
                return self.file(os.path.join(ROOT, 'demos', m.group(1) + '.json'), 'application/json')
            if p == '/demos':
                d = os.path.join(ROOT, 'demos')
                return self.send(200, sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json')) if os.path.isdir(d) else [])
            if p == '/feed':
                after = int((q.get('after') or ['0'])[0])
                sid = (q.get('sid') or [''])[0]
                pid = clip((q.get('pid') or [''])[0], 16)
                cap = int((q.get('cap') or ['-1'])[0])
                end = time.time() + (8 if pid else 20)
                with lock:
                    S['page']['seen'] = time.time()
                    seen_page(pid, small=(q.get('small') or [''])[0] == '1' if pid else None)
                    was = status(pid)
                    while S['sid'] == sid and S['seq'] <= after and time.time() < end and not (pid and cap >= 0 and EAR['pid'] != pid and S.get('cap', 0) > cap) and (not pid or {k: v for k, v in status(pid).items() if k in ('scribe', 'artist', 'ear')} == {k: v for k, v in was.items() if k in ('scribe', 'artist', 'ear')}):
                        lock.wait(min(2.0, max(.05, end - time.time())) if pid else end - time.time())
                    S['page']['seen'] = time.time()
                    seen_page(pid)
                    out = {'sid': S['sid'], 'seq': S['seq'], 'scribe': bool(S['scribe'])}
                    if pid:
                        out['status'] = status(pid)
                        out['cap'] = S.get('cap', 0)
                        if EAR['pid'] != pid:
                            out['hearing'] = S['interim'] or (S['heard'][-1]['text'] if S['heard'] and time.time() - S['t0'] - S['heard'][-1]['t'] < 4 else '')
                    out['ops'] = S['feed'] if S['sid'] != sid else [f for f in S['feed'] if f['seq'] > after]
                    return self.send(200, out)
            if p == '/status':
                with lock:
                    return self.send(200, status(clip((q.get('pid') or [''])[0], 16)))
            if p == '/picture':
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                try:
                    got = picture(clip(q.get('q', [''])[0], 80), int(q.get('n', ['0'])[0] or 0))
                except Exception as e:
                    return self.send(200, {'found': False, 'why': str(e)[:120]})
                if not got:
                    return self.send(200, {'found': False})
                return self.send(200, dict(got, found=True, file=os.path.join(PICS, got['src'][4:])))
            if p == '/state':
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                with lock:
                    return self.send(200, {'talk': S['sid'], 'words_heard': S['heard_words'], 'ops': S['seq'], 'slide': S['cur'] + 1, 'slides': len(S['slides']), 'scribe': S['scribe'],
                                           'agents': {n: {'role': a['role'], 'turns': a['turns'], 'idle_s': int(time.time() - a.get('last', 0))} for n, a in S['agents'].items()},
                                           'page_seen_s_ago': round(time.time() - S['page']['seen'], 1) if S['page']['seen'] else None, 'screens': sum(1 for v in PAGES.values() if time.time() - v['seen'] < 30), 'listening': ('a page, by ' + (EAR.get('how') or '?')) if ear_live() else None, 'heard_s_ago': round(time.time() - EAR['said'], 1) if EAR['said'] else None, 'used': S['page'].get('used'), 'boxes': S['page'].get('boxes') or {}, 'refs': [d['deck'] for d in REF['decks']]})
            if p == '/stop':
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                with lock:
                    S['stop'] = True
                    lock.notify_all()
                return self.send(200, {'ok': True})
            return self.send(404, {'error': 'not found'})
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        u = urlparse(self.path)
        p = u.path
        try:
            n = int(self.headers.get('Content-Length') or 0)
            if n > 12000000:
                return self.send(413, {'error': 'too large'})
            raw = self.rfile.read(n) if n else b''
            if p == '/stt':
                if not self.local() and not os.environ.get('SLIDES_STT_ANYWHERE'):      # transcription spends ElevenLabs credits: only for the Mac itself unless said otherwise
                    return self.send(403, {'error': 'only on the Mac'})
                text = stt(raw, self.headers.get('Content-Type') or 'audio/webm')
                if text:
                    said(text, True, clip(parse_qs(u.query).get('pid', [''])[0], 16), how='record')
                return self.send(200, {'text': text or ''})
            try:
                b = json.loads(raw or b'{}')
            except ValueError:
                return self.send(400, {'error': 'not JSON'})
            if p == '/say':
                ok = said(b.get('text', ''), bool(b.get('final')), clip(str(b.get('pid') or ''), 16), bool(b.get('claim')), bool(b.get('typed')), clip(str(b.get('how') or ''), 12))
                return self.send(200, {'ok': ok, **({} if ok else {'ear': 'other'})})
            if p == '/ear':     # a page says it is the one listening now (start, or space), or that it has stopped
                with lock:
                    pid = clip(str(b.get('pid') or ''), 16)
                    seen_page(pid)
                    if b.get('off'):
                        if EAR['pid'] == pid:
                            EAR.update(pid='', at=time.time())
                    elif pid:
                        EAR.update(pid=pid, at=time.time(), how=clip(str(b.get('how') or ''), 12))
                        log('ear', page=pid[:6], how=EAR['how'])
                    lock.notify_all()
                    return self.send(200, status(pid))
            if p == '/page':
                with lock:
                    pid = clip(str(b.get('pid') or ''), 16)
                    if pid:     # several screens may be open (a projector, a phone): one of them is the board's eye, a full screen by preference, and the others' surveys are not mixed in
                        pg, eye = seen_page(pid), PAGES.get(EYE['pid'])
                        if not eye or time.time() - eye['seen'] > 12 or (eye.get('small') and not pg.get('small')):
                            EYE.update(pid=pid, at=time.time())
                        if EYE['pid'] != pid:
                            return self.send(200, {'ok': True, 'eye': False})
                    S['page'].update(used=round(float(b.get('used') or 0), 2), overflow=bool(b.get('overflow')), seen=time.time(), sound=bool(b.get('sound')))
                    if isinstance(b.get('boxes'), dict):
                        S['page']['boxes'] = {clip(k, 24): [int(v) for v in bx[:4]] for k, bx in list(b['boxes'].items())[:60] if isinstance(bx, list) and len(bx) >= 4}
                        S['page']['free'] = [clip(z, 16) for z in (b.get('free') or [])[:9]]
                        S['page']['notes'] = [clip(z, 120) for z in (b.get('notes') or [])[:6]]
                return self.send(200, {'ok': True})
            if p == '/note':
                with lock:
                    NOTE['text'] = clip(str(b.get('text') or ''), 300)
                    for a in S['agents'].values():
                        a['first'] = True
                return self.send(200, {'ok': True})
            if p == '/new':
                with lock:
                    fresh(keep_agents=True)
                    scan_refs()
                    lock.notify_all()
                return self.send(200, {'sid': S['sid']})
            if p == '/turn':
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                return self.send(200, turn(b))
            return self.send(404, {'error': 'not found'})
        except (BrokenPipeError, ConnectionResetError):
            pass


if __name__ == '__main__':
    fresh()
    scan_refs()
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    srv.daemon_threads = True
    print('live slides on http://127.0.0.1:%d' % PORT, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
