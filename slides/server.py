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
import base64, hashlib, json, os, random, re, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
TELE = os.path.dirname(ROOT)
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8830
PICS = os.path.join(ROOT, 'pictures')
REFS = os.path.join(ROOT, os.environ.get('SLIDES_REFS') or 'refs')   # the speaker's own material; SLIDES_REFS=refs/avnrt keeps one talk's in a folder of its own
SESS = os.path.join(ROOT, 'sessions')
RELAY_AFTER = int(os.environ.get('SLIDES_RELAY', '140'))     # turns before a scribe hands over to the one standing by

COLOURS = ['gold', 'coral', 'sky', 'mint', 'pink', 'violet', 'amber', 'white', 'red', 'blue', 'green', 'orange', 'teal', 'lime', 'grey']
KINDS = ['text', 'point', 'big', 'formula', 'quote', 'sketch', 'art', 'model', 'chart', 'image', 'group', 'steps', 'cycle', 'timeline', 'cite', 'wait']
LOOKS = ['night', 'chalk', 'blueprint', 'paper', 'whiteboard', 'neon', 'storybook', 'kraft', 'lecture', 'tablet']
NOTE = {'text': ''}   # a word from the speaker to the scribe, typed on the opening page; kept across talks until changed
OPS = ['add', 'draw', 'edit', 'erase', 'move', 'tuck', 'swap', 'wipe', 'camera', 'mark', 'unmark', 'link', 'focus', 'lead', 'title', 'slide', 'show', 'ask', 'fill', 'clear', 'look', 'next', 'shed', 'view']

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
    return {'n': n, 'title': '', 'things': {}, 'order': [], 'gen': 0, 'idea': {}, 'off': [0, 0], 'titles': {}}


# ---------- the canvas: a board is a broad surface of board-sized regions, and the room sees one frame of it. "home" is where a board begins; the others are named
# from it ("below", "right", "below right", "right 2"). The frame's place ("off") is in board units from home; the page keeps every thing's place relative to the frame.

def region_of(off, was=(0, 0)):
    """The region the frame is mostly over; exactly half way, the one it came from."""
    def one(v, size, w):
        f = v / float(size)
        return w if abs(f - w) == .5 else int((f + .5) // 1)
    return one(off[0], 160, was[0]), one(off[1], 90, was[1])


def region_name(c, r):
    if (c, r) == (0, 0):
        return 'home'
    v = ('below' if r > 0 else 'above') + (' %d' % abs(r) if abs(r) > 1 else '') if r else ''
    h = ('right' if c > 0 else 'left') + (' %d' % abs(c) if abs(c) > 1 else '') if c else ''
    return ' '.join(x for x in (v, h) if x)


def region_at(name):
    """(c, r) for a region's name as the replies give it, or None."""
    w = re.findall(r'[a-z]+|\d+', str(name).lower())
    if w == ['home']:
        return 0, 0
    c = r = 0
    last, ok = None, False
    for t in w:
        if t.isdigit() and last:
            c, r = c + last[0] * (int(t) - 1), r + last[1] * (int(t) - 1)
        elif t in ('below', 'above', 'right', 'left'):
            last = {'below': (0, 1), 'above': (0, -1), 'right': (1, 0), 'left': (-1, 0)}[t]
            c, r, ok = c + last[0], r + last[1], True
        elif t not in ('and', 'of', 'the', 'region'):
            return None
    return (c, r) if ok else None


def away(sl):
    """The things whose middle is outside the frame the room sees: in another region of the canvas, left alone by wipe, shed, tuck and lead."""
    wh, o = S['page'].get('where') or {}, sl.get('off') or [0, 0]
    return {i for i, p in wh.items() if i in sl['things'] and not (o[0] <= p[0] <= o[0] + 160 and o[1] <= p[1] <= o[1] + 90)}


def view_note(sl):
    """Where the frame is and what each region of the canvas holds, compactly; None while the board has never been moved off its one region."""
    wh, o = S['page'].get('where') or {}, sl.get('off') or [0, 0]
    regs = {}
    for i in sl['order']:
        if i in wh and not sl['things'][i].get('in'):
            regs.setdefault((int(wh[i][0] // 160), int(wh[i][1] // 90)), []).append(i)
    cur = tuple(sl.get('region') or region_of(o))
    if o == [0, 0] and not sl.get('wide') and set(regs) <= {(0, 0)}:
        return None
    titles = {tuple(map(int, k.split(','))): v.get('title') for k, v in (sl.get('titles') or {}).items()}
    titles[cur] = sl['title']
    exact = o == [cur[0] * 160, cur[1] * 90]
    at = region_name(*cur) + ('' if exact else ' (part way: the frame starts [%d, %d] from home)' % tuple(o)) + (', pulled back to show them all' if sl.get('wide') else '')
    return {'at': at, 'regions': {region_name(*k): ('"%s": ' % titles[k] if titles.get(k) else '') + (', '.join(v[-8:]) or 'empty')
                                  for k, v in sorted(({k: [] for k in titles if titles[k]} | regs).items())}}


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


def resolve(sl, tid):
    """(the full name of a thing or part, or None; a warning when a bare part name belongs to several drawings)."""
    tid = clip(tid or '', 48)
    if not tid or tid in sl['things']:
        return (tid or None), None
    a, _, b = tid.partition('.')
    if b:
        if a in sl['things'] and b not in sl['things'][a].get('shapes', []):
            return None, 'no part called "%s" in %s (its parts: %s)' % (b, a, ', '.join(sl['things'][a].get('shapes', [])[-20:]) or 'none: give a group or a shape an id to make one')
        return (tid if a in sl['things'] else None), None
    if tid in sl['things'].get('board', {}).get('shapes', []):
        return 'board.' + tid, None
    hits = [i for i, th in sl['things'].items() if tid in th.get('shapes', [])]
    if len(hits) == 1:
        return hits[0] + '.' + tid, None
    if hits:
        return None, '"%s" is a part of %s: say which, as %s' % (tid, ' and of '.join(hits), ' or '.join('"%s.%s"' % (h, tid) for h in hits))
    return None, None


def has(sl, tid):
    return resolve(sl, tid)[0] is not None


def svg_parts(o, th):
    """The named groups inside a free drawing are parts either hand can mark, point at, rub out, or redraw in place; its written words are listed as its labels."""
    if isinstance(o.get('svg'), str):
        for m in re.findall(r"""\bid=['\"]([\w.-]{1,24})['\"]""", o['svg'])[:60]:
            if m not in th.setdefault('shapes', []):
                th['shapes'].append(m)
    words = labels_of(o)
    if words:
        th['labels'] = (th.get('labels', []) + [w for w in words if w not in th.get('labels', [])])[-12:]


def labels_of(o):
    out = []
    if isinstance(o.get('svg'), str):
        out += [clip(re.sub(r'<[^>]*>', '', m), 24) for m in re.findall(r'<text\b[^>]*>(.*?)</text>', o['svg'], re.S)]
    for sh in (o.get('shapes') or []):
        if isinstance(sh, dict) and isinstance(sh.get('t'), str):
            out.append(clip(sh['t'], 24))
    return [w for w in out if w][:16]


def compact(op):
    """Another hand's operation as the other hand needs to know it: the svg and long shape lists replaced by their names and words."""
    o = dict(op)
    if isinstance(o.get('svg'), str):
        o['svg'] = '(%d characters of drawing)' % len(o['svg'])
        ps = re.findall(r"""\bid=['\"]([\w.-]{1,24})['\"]""", op['svg'])[:20]
        if ps:
            o['parts'] = ps
    if isinstance(o.get('shapes'), list) and len(o['shapes']) > 4:
        ids = [sh['id'] for sh in o['shapes'] if isinstance(sh, dict) and sh.get('id')][:12]
        o['shapes'] = '%d shapes%s' % (len(o['shapes']), (': named ' + ', '.join(map(str, ids))) if ids else '')
    w = labels_of(op)
    if w:
        o['labels'] = w
    if isinstance(o.get('animate'), list) and len(json.dumps(o['animate'])) > 300:
        o.pop('animate')
    return o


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
    if k == 'next':     # a hand says what it is about to draw (and, if it says where or how big, the page holds that room for it), so that the other does not write the same labels or fill the place in the meantime. Never drawn itself
        S['next_up'] = {'what': clip(o.get('what') or o.get('text') or '', 160), 'by': by, 't': time.time(), 'labels': [clip(x, 24) for x in (o.get('labels') or [])[:12] if isinstance(x, str)]}
        if o.get('at') is not None or o.get('w'):
            return {'op': 'hold', 'by': by, 'at': o.get('at'), 'w': o.get('w'), 'h': o.get('h'), 'what': S['next_up']['what'], 'labels': S['next_up']['labels'], 'secs': 40}, None
        log('next', by=by, what=S['next_up']['what'], labels=S['next_up']['labels'])      # never drawn, but kept in the record
        return None, None
    if k == 'view':     # the frame moves over the canvas: by a board (or part of one) in a direction, to a region, to a thing, home, or back to see every region at once
        o0 = list(sl.get('off') or [0, 0])
        dur = max(.2, min(6.0, float(o['dur']))) if isinstance(o.get('dur'), (int, float)) else 1.4
        go, to = str(o.get('go') or '').lower(), o.get('to')
        if to == 'all' or go == 'all':
            sl['wide'] = True
            return {'op': 'view', 'go': 'all', 'dur': dur}, None
        if go in ('down', 'up', 'left', 'right'):
            try:
                n = max(.1, min(4.0, float(o.get('by', 1))))
            except Exception:
                n = 1.0
            d = {'down': (0, 90), 'up': (0, -90), 'right': (160, 0), 'left': (-160, 0)}[go]
            new = [round(o0[0] + d[0] * n), round(o0[1] + d[1] * n)]
        elif isinstance(to, str) and region_at(to):
            c, r = region_at(to)
            new = [c * 160, r * 90]
        elif isinstance(to, str) and to:
            full, amb = resolve(sl, to)
            p = (S['page'].get('where') or {}).get((full or '').partition('.')[0])
            if not p:
                return None, 'view: ' + (amb or 'no region or thing called "%s" (regions are named home, below, right, below right, right 2 ...; or "go": "down" with "by": 0.5 for half a board)' % clip(to, 24))
            new = [round(p[0] - 80), round(p[1] - 45)] if o.get('centre') or o.get('center') else [int(p[0] // 160) * 160, int(p[1] // 90) * 90]
        else:
            return None, 'view needs "go" (down, up, left, right, with "by" for part of a board) or "to" (a region, a thing, "home" or "all")'
        far = away(sl)
        fresh = [i for i in sl['order'] if i not in far and i != 'board' and TOUCH.get(i, ('', 0))[0] not in (by, '', 'server') and time.time() - TOUCH[i][1] < SPARE_S]
        if fresh and not o.get('sure'):     # the same courtesy as for rubbing out: the other hand's work of the last half minute is not swept out of the room's sight
            return None, 'view: not moved, because the other hand put up %s in this view %d s ago and the room has barely seen it. Send it again with "sure": true if the talk has moved on' % (', '.join(fresh[-3:]), time.time() - max(TOUCH[i][1] for i in fresh))
        sl['wide'] = False
        a = sl.get('region') or region_of(o0)
        b = region_of(new, a)
        sl['region'] = b
        out = {'op': 'view', 'to': new, 'dur': dur}
        if a != b:      # each region keeps its own heading, which slides away with it
            ts = sl.setdefault('titles', {})
            ts['%d,%d' % a] = {q: v for q, v in sl.items() if q.startswith('title') and q != 'titles'}
            back = ts.pop('%d,%d' % b, None)
            for q in [q for q in sl if q.startswith('title') and q != 'titles']:
                sl.pop(q)
            sl.update(back or {'title': ''})
            if back is None:
                headed(sl, '', by)
            out['title'] = sl['title']
        sl['off'] = new
        for n2, a2 in S['agents'].items():
            if n2 != by:
                a2['view_moved'] = '%s moved the view to %s%s. What you sent before seeing this still lands where you meant it; what you send now goes into the new view' % (
                    'the artist' if S['agents'].get(by, {}).get('role') == 'aide' else 'the scribe', region_name(*b) if new == [b[0] * 160, b[1] * 90] else 'part way, [%d, %d] from home' % tuple(new),
                    ' (its heading: "%s")' % sl['title'] if sl['title'] else '')
        return out, None
    if k == 'shed':     # one call for "rub out my writing that has stood its time": older than so many seconds, or everything of mine but what is kept
        keep, older, every = set(map(str, o.get('keep') or [])), o.get('older'), bool(o.get('all'))
        try:
            older = float(older) if older is not None else (0 if keep or every else 90)
        except Exception:
            older = 90
        far = away(sl)
        ids = [i for i in sl['order'] if i != 'board' and i not in keep and i not in far and TOUCH.get(i, ('', 0))[0] == by and time.time() - TOUCH[i][1] >= older
               and not sl['things'][i].get('in') and (every or sl['things'][i].get('kind') not in PICTURES)]
        ids += [i for i, (who, t) in list(TOUCH.items()) if i.startswith('board.') and who == by and i not in keep and i[6:] not in keep and time.time() - t >= older and i[6:] in sl['things'].get('board', {}).get('shapes', [])]
        if not ids:
            return None, 'shed: nothing of yours to rub out (older than %ds%s)' % (older, ', not kept' if keep else '')
        e, w = tidy({'op': 'erase', 'ids': ids}, by)
        S['agents'].get(by, {}).setdefault('done', []).append('shed: rubbed out %s' % ', '.join(ids))
        return e, w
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
    if k == 'move' and isinstance(o.get('parts'), list) and not o.get('id'):     # several named parts glide at once
        got, miss = [], []
        for q in o['parts'][:30]:
            q = {'id': q} if isinstance(q, str) else q
            full, amb = resolve(sl, q.get('id') if isinstance(q, dict) else '')
            if full and '.' in full:
                got.append(dict(q, id=full))
            else:
                miss.append(amb or 'no part called "%s"' % clip(q.get('id') if isinstance(q, dict) else q, 24))
        o['parts'] = got
        return (o if got else None), ('; '.join(miss) or None)
    if k in ('edit', 'fill', 'draw', 'move', 'mark', 'unmark', 'focus', 'lead'):
        key = 'id' if o.get('id') else ('on' if o.get('on') else 'in')
        tid = o.get(key)
        if k == 'focus' and not tid:
            return o, None
        full, amb = resolve(sl, tid)
        if amb:
            return None, k + ': ' + amb
        if k == 'move' and full:
            ok, spare = guarded(sl, [full], by, o.get('sure'))
            if spare:
                return None, spare
        if not full:
            return None, 'nothing called "%s" on this board (it has: %s)%s' % (clip(tid, 24), ', '.join(sl['order'][-14:]) or 'nothing yet', where_else(tid))
        o[key] = tid = full
        if '.' in full and k in ('mark', 'focus', 'lead', 'edit', 'move'):
            sl.setdefault('ref', {})[full.partition('.')[0]] = time.time()
        if k in ('mark', 'focus', 'lead'):
            sl.setdefault('ref', {})[full] = time.time()
        th = sl['things'].get(tid)
        if th is not None and k in ('edit', 'fill'):
            if k == 'fill':
                S['asks'].pop(tid, None)
                if o.get('kind') in KINDS:
                    th['kind'] = o['kind']
            th['text'] = words_of(o) or th.get('text', '')
        if th is not None and k in ('draw', 'edit', 'fill', 'move', 'lead') and tid != 'board' and TOUCH.get(tid, ('', 0))[0] in (by, ''):
            TOUCH[tid] = (by, time.time())
        if th is not None and k == 'lead':
            far = away(sl)
            others = [i for i in sl['order'] if i not in (tid, 'board') and i not in far and not sl['things'][i].get('tucked') and not sl['things'][i].get('in')]
            o['guard'] = [i for i in others if i not in guarded(sl, others, by, False)[0]]   # what the lead must land clear of rather than across: the other hand's fresh work and its lead picture
            sl['lead'] = {'id': tid, 'by': by}
        if th is not None and (k == 'lead' or (k == 'move' and (o.get('w') or o.get('size') or o.get('at')))):
            th.pop('tucked', None)
            th.pop('shelved_by', None)
            th['pinned'] = True
        if th is not None and k in ('draw', 'edit', 'fill'):
            svg_parts(o, th)
        if th is not None and k in ('draw', 'fill'):
            for sh in (o.get('shapes') or []):
                if isinstance(sh, dict) and sh.get('id'):
                    if clip(sh['id'], 24) not in th.setdefault('shapes', []):
                        th['shapes'].append(clip(sh['id'], 24))
                    if tid == 'board':
                        TOUCH['board.' + clip(sh['id'], 24)] = (by, time.time())
        return o, None
    if k == 'erase':
        ids = [o['id']] if o.get('id') else list(o.get('ids') or [])
        ids, spare = guarded(sl, [resolve(sl, i)[0] or i for i in ids], by, o.get('sure'))
        if not ids:
            return None, spare
        o.pop('id', None)
        o['ids'] = ids
        miss = [i for i in ids if not has(sl, i)]
        for i in ids:
            pa, _, pb = str(i).partition('.')
            if pb and pa in sl['things'] and pb in sl['things'][pa].get('shapes', []):
                sl['things'][pa]['shapes'].remove(pb)       # a rubbed-out part is no longer listed
                if pa == 'board':
                    TOUCH.pop(i, None)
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
        return o, ('; '.join(filter(None, ['nothing called %s to erase' % ', '.join(map(str, miss)) if miss else None, spare])) or None)
    if k == 'link':
        for end in ('from', 'to'):
            full, amb = resolve(sl, o.get(end))
            if not full:
                return None, 'link: ' + (amb or 'nothing called "%s" on this board%s' % (clip(o.get(end), 24), where_else(o.get(end))))
            o[end] = full
            sl.setdefault('ref', {})[full.partition('.')[0]] = time.time()
        return o, None
    if k == 'camera':
        if isinstance(o.get('to'), str):
            full, amb = resolve(sl, o['to'])
            if not full:
                return None, 'camera: ' + (amb or 'nothing called "%s" on this board (leave "to" out to see the whole board again)' % clip(o['to'], 24))
            o['to'] = full
        return o, None
    if k == 'tuck':
        ids = [o['id']] if o.get('id') else list(o.get('ids') or [])
        miss, far = [i for i in ids if i not in sl['things']], away(sl)
        o['ids'], spare = guarded(sl, [i for i in ids if i in sl['things'] and i not in far], by, o.get('sure'))
        if far & set(ids):
            spare = '; '.join(filter(None, [spare, 'left where it is, in another region of the canvas (tuck works on what is in view): %s' % ', '.join(sorted(far & set(ids)))]))
        for n, i in enumerate(o['ids']):
            if not sl['things'][i].get('tucked'):
                sl['things'][i].update(tucked=time.time() + n / 1000.0, shelved_by=by)
        o.pop('id', None)
        off = shelf_overflow(sl, by)
        if off:
            o['drop'] = off
        note = (['nothing called %s to tuck away' % ', '.join(map(str, miss))] if miss else []) + ([spare] if spare else [])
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
        keep = [i for i in (o.get('keep') or []) if i in sl['things']] + sorted(away(sl))    # the cloth goes over the view: the canvas's other regions are left as they are
        drop = set(o.get('drop') or [])
        # what the other hand put up or was still drawing a moment ago is left where it is: two hands at one board do not rub out each other's wet ink
        theirs = [i for i in sl['things'] if i not in keep and i not in drop and i != 'board' and TOUCH.get(i, (by, 0))[0] not in (by, 'server') and not sl['things'][i].get('in')]
        stay = [i for i in theirs if time.time() - TOUCH[i][1] < SPARE_S]
        # what is kept stays where it is. On the shelf, what a hand put there or brought back on purpose stays until it is rubbed out or wiped by name ("drop");
        # only what an earlier wipe shelved by itself goes now. The other hand's finished pictures, and anything brought back with lead, are shelved rather than rubbed out
        lasting = [i for i in sl['things'] if i not in keep and i not in drop and i not in stay and not sl['things'][i].get('in') and (sl['things'][i].get('pinned') or (sl['things'][i].get('tucked') and sl['things'][i].get('shelved_by') != 'the last wipe'))]
        aside = [i for i in theirs + lasting if i not in stay and not sl['things'][i].get('tucked') and (i in lasting or sl['things'][i].get('kind') in PICTURES)]
        aside = list(dict.fromkeys(aside))
        for n, i in enumerate(aside):
            sl['things'][i].update(tucked=time.time() + .5 + n / 1000.0, shelved_by=sl['things'][i].get('shelved_by') if i in lasting else 'the last wipe')
        old = sorted([i for i in aside if sl['things'][i]['shelved_by'] == 'the last wipe'], key=lambda i: sl['things'][i]['tucked'])
        aside = [i for i in aside if i not in old[:-SHELF]]   # the shelf holds a few of what a wipe put there: beyond that, the oldest go with it
        keep = list(dict.fromkeys(keep + aside + [i for i in lasting if sl['things'][i].get('tucked')]))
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
        headed(sl, o.get('title', ''), by)
        sl['gen'] += 1
        sl['idea'] = {}
        sl['wide'] = False
        sl['fresh_at'], sl['fresh_words'], sl['said_stood'] = time.time(), None, False
        o['keep'], o['tuck'] = keep, aside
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
            note.append('stood small on the shelf and not rubbed out: %s (the other hand\'s finished pictures, or things brought back on purpose)' % ', '.join(aside))
        if stay or aside:
            note.append('They are the other hand\'s work for what is being said now, and take it many seconds to draw: leave them be and build the new board round them')
        if often:
            note.append(often)
        return o, ('. '.join(note) or None)
    if k == 'slide':
        S['slides'].append(new_slide(len(S['slides']) + 1))
        S['cur'] = len(S['slides']) - 1
        headed(S['slides'][S['cur']], o.get('title', ''), by)
        S['page']['used'] = 0
        S['page']['overflow'] = False
        S['page']['notes'] = []
        S['page']['boxes'] = {}
        S['page']['where'] = {}
        return o, None
    if k == 'title':
        headed(sl, o.get('text', ''), by)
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
    # the oldest of what wipes shelved by themselves, beyond what the shelf holds (a hand's own tucks last): taken off the board's model here, rubbed out by the page ("drop" on the op), and their makers told
    shelf = sorted([i for i, th in sl['things'].items() if th.get('tucked') and th.get('shelved_by') == 'the last wipe' and not th.get('in')], key=lambda i: sl['things'][i]['tucked'])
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


def headed(sl, text, by):
    """A heading set or rewritten, by whichever way it came (title, wipe, slide): who set it, when, and how much had been said by then."""
    sl.update(title=clip(text, 80), title_by=by, title_at=time.time(), title_words=S['heard_words'], title_said=0, title_gap=60)


def heading_note(sl, a):
    """A heading that has outlived the talk that set it, told to either hand: once after two minutes and 250 words, then less and less often."""
    if not sl.get('title') or not sl.get('title_at'):
        return None
    now, words = time.time(), S['heard_words'] - sl.get('title_words', 0)
    if now - sl['title_at'] < 120 or words < 250 or now - a.get('heading_said', 0) < sl.get('title_gap', 60):
        return None
    a['heading_said'] = now
    sl['title_gap'] = min(sl.get('title_gap', 60) * 2, 480) if sl.get('title_said') else sl.get('title_gap', 60)
    sl['title_said'] = sl.get('title_said', 0) + 1
    return ('the heading "%s" was set %d min and about %d words ago. If the talk has left it, rewrite it ({"op":"title","text":...}) or clear it ({"op":"title","text":""}); either hand may. '
            'If it still names what is being said, leave it' % (sl['title'], round((now - sl['title_at']) / 60) or 1, words))


def guarded(sl, ids, by, sure):
    """Of the whole things a hand asks to tuck, erase or move, those it should leave be: the other hand's work from the last half minute, and the picture the other hand
    has leading the board. Returns (the ids to go ahead with, a line saying what was spared and why, or None). "sure": true goes ahead anyway."""
    if sure:
        return ids, None
    now, bx, ld = time.time(), S['page'].get('boxes') or {}, sl.get('lead') or {}
    lead = ld.get('id') if ld.get('id') in sl['things'] and not sl['things'][ld['id']].get('tucked') else None
    if not lead:      # no picture was led: the largest picture over a fifth of the board leads, as the page reckons it
        big = [(bx[i][2] * bx[i][3], i) for i in sl['order'] if i in bx and sl['things'].get(i, {}).get('kind') in PICTURES and not sl['things'][i].get('tucked')]
        lead = max(big)[1] if big and max(big)[0] > 160 * 90 / 5 else None
    go, why = [], []
    for i in ids:
        who, t = TOUCH.get(i, ('', 0))
        if '.' in str(i) or i not in sl['things'] or who in ('', by, 'server'):
            go.append(i)
        elif now - t < SPARE_S:
            why.append('%s (the other hand put it up or changed it %d s ago)' % (i, now - t))
        elif i == lead and ld.get('by', who) != by:
            why.append('%s (the picture the other hand has leading the board)' % i)
        else:
            go.append(i)
    return go, ('left as it is: %s. Send it again with "sure": true if you mean it' % '; '.join(why) if why else None)


def standing(sl, name):
    """This hand's things on the board, longest unreferenced first, for a quiet nudge: (id, seconds) for those over 90 s."""
    ref, now, out, far = sl.get('ref', {}), time.time(), [], away(sl)
    for i in sl['order']:
        th = sl['things'].get(i)
        if not th or i == 'board' or i in far or th.get('tucked') or th.get('in') or TOUCH.get(i, ('', 0))[0] != name:
            continue
        out.append((i, now - max(TOUCH[i][1], ref.get(i, 0))))
    return sorted([q for q in out if q[1] > 90], key=lambda q: -q[1])[:4]


def listing():
    """What is on the board, short enough to hand over every time it is asked for."""
    sl = S['slides'][S['cur']]
    boxes, far = S['page'].get('boxes') or {}, away(sl)
    return {'board': sl['n'], 'of': len(S['slides']), 'title': sl['title'],
            'things': [dict(id=i, **{('parts' if k == 'shapes' else k): (v[-14:] if k == 'shapes' else v) for k, v in sl['things'][i].items() if v}, **({'box': boxes[i]} if i in boxes else {})) for i in sl['order'] if i in sl['things'] and i not in far],
            **({'view': view_note(sl)} if view_note(sl) else {}),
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
            got = ref_page(str(o.get('ref')), int(o.get('page') or 1), o.get('crop'))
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


# ---------- reference decks: the speaker's own material, put in refs/ before or during a talk (PDF decks and papers, PowerPoint, Keynote and Word files when
# LibreOffice is on the Mac, pictures, .txt and .md notes). Both hands are told what each page says, whether it is mostly a picture, and where its page image is
# on disk, so that they can look before using it. A page can be shown whole, a region of it lifted out (`crop`), or redrawn by the artist in the board's own way.
# SLIDES_REFS names another folder (one talk's material, say refs/avnrt). Folders inside it are not read (refs/zoom holds private frames).

REF = {'decks': [], 'at': 0, 'ver': 0, 'sig': None, 'fresh': [], 'gone': []}
REF_DPI = 120
OFFICE = ('.pptx', '.ppt', '.key', '.docx', '.doc', '.odp', '.odt', '.rtf')


def soffice():
    import shutil
    return shutil.which('soffice') or next((p for p in ('/Applications/LibreOffice.app/Contents/MacOS/soffice',) if os.path.exists(p)), None)


def refs_sig():
    try:
        return tuple(sorted((f, int(os.path.getmtime(os.path.join(REFS, f))), os.path.getsize(os.path.join(REFS, f))) for f in os.listdir(REFS) if not f.startswith('.') and os.path.isfile(os.path.join(REFS, f))))
    except OSError:
        return ()


def page_looks(pdf, out, n):
    """For each page, a rough word on what it is: 'mostly a picture', 'words and a picture', or 'words'. From a tiny grey render (ink outside the text blocks) and the text blocks' area."""
    looks = []
    try:
        subprocess.run(['pdftoppm', '-gray', '-r', '10', pdf, os.path.join(out, 'tiny')], timeout=120, check=True, capture_output=True)
        bbox = subprocess.run(['pdftotext', '-bbox-layout', pdf, '-'], capture_output=True, text=True, timeout=60).stdout
        pages = re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', bbox, re.S)
        tiny = sorted(x for x in os.listdir(out) if x.startswith('tiny') and x.endswith('.pgm'))
        for i in range(n):
            pw, ph, body = pages[i] if i < len(pages) else ('1', '1', '')
            pw, ph = float(pw), float(ph)
            blocks = [tuple(float(v) for v in m) for m in re.findall(r'<block xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">', body)]
            text_area = sum((b[2] - b[0]) * (b[3] - b[1]) for b in blocks) / (pw * ph)
            pic = 0.0
            if i < len(tiny):
                raw = open(os.path.join(out, tiny[i]), 'rb').read()
                hd = re.match(rb'P5\s+(\d+)\s+(\d+)\s+(\d+)\s', raw)
                w, h = int(hd.group(1)), int(hd.group(2))
                px = raw[hd.end():hd.end() + w * h]
                bg = max(set(px[::7]), key=px[::7].count) if px else 255
                grid = {}
                for y in range(1, h - 1):           # the outermost pixels are left out: a page's edge is often a hairline
                    for x in range(1, w - 1):
                        if abs(px[y * w + x] - bg) > 30:
                            fx, fy = x / w * pw, y / h * ph
                            if not any(b[0] - 8 <= fx <= b[2] + 8 and b[1] - 8 <= fy <= b[3] + 8 for b in blocks):
                                k = (x * 8 // w, y * 6 // h)
                                grid[k] = grid.get(k, 0) + 1
                ks = [k for k, v in grid.items() if v > w * h / 48.0 * .05]
                if ks:      # how much of the page the ink that is not writing spans
                    pic = (max(k[0] for k in ks) - min(k[0] for k in ks) + 1) * (max(k[1] for k in ks) - min(k[1] for k in ks) + 1) / 48.0
            looks.append('mostly a picture' if (pic > .6 and text_area < .2) or (pic > .25 and text_area < .09) else 'words and a picture' if pic > .08 else 'words')
        for x in tiny:
            os.remove(os.path.join(out, x))
    except Exception as e:
        log('ref-looks-failed', file=os.path.basename(pdf), why=str(e)[:160])
    return looks + ['?'] * (n - len(looks))


def read_pdf(p, stem, cache):
    out = os.path.join(cache, '%s@%d' % (stem, REF_DPI))
    meta = os.path.join(out, 'meta.json')
    if os.path.exists(meta) and os.path.getmtime(meta) >= os.path.getmtime(p):
        return json.load(open(meta))
    import shutil
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    subprocess.run(['pdftoppm', '-png', '-r', str(REF_DPI), '-l', '120', p, os.path.join(out, 'p')], timeout=600, check=True, capture_output=True)
    imgs = sorted(x for x in os.listdir(out) if x.startswith('p-') and x.endswith('.png'))
    txt = subprocess.run(['pdftotext', '-l', '120', p, '-'], capture_output=True, text=True, timeout=60).stdout.split('\f')
    looks = page_looks(p, out, len(imgs))
    d = {'deck': stem, 'folder': out, 'pages': [{'page': i + 1, 'says': clip(txt[i] if i < len(txt) else '', 400), 'looks': looks[i], 'img': pg} for i, pg in enumerate(imgs)]}
    json.dump(d, open(meta, 'w'))
    return d


def office_text(p, ext):
    """Without LibreOffice: the words of a .docx (macOS textutil) or the words of each slide of a .pptx, so that at least what it says is known."""
    if ext in ('.docx', '.doc', '.rtf', '.odt'):
        return subprocess.run(['textutil', '-convert', 'txt', '-stdout', p], capture_output=True, text=True, timeout=60).stdout
    if ext == '.pptx':
        import zipfile
        z = zipfile.ZipFile(p)
        slides = sorted((n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)), key=lambda n: int(re.findall(r'\d+', n)[0]))
        import html
        return '\n'.join('slide %d: %s' % (i + 1, html.unescape(' '.join(re.findall(r'<a:t>([^<]*)</a:t>', z.read(n).decode('utf8', 'replace'))))) for i, n in enumerate(slides))
    return ''


def read_refs():
    """Everything in the folder, read (slow the first time: pages are rendered and cached in refs/.cache). Runs outside the lock."""
    decks = []
    if not os.path.isdir(REFS):
        return decks
    cache = os.path.join(REFS, '.cache')
    for f in sorted(os.listdir(REFS)):
        p = os.path.join(REFS, f)
        stem, ext = os.path.splitext(f)
        ext = ext.lower()
        if f.startswith('.') or not os.path.isfile(p):
            continue
        try:
            if ext in OFFICE:
                so = soffice()
                pdf = os.path.join(cache, 'converted', stem + '.pdf')
                if so and not (os.path.exists(pdf) and os.path.getmtime(pdf) >= os.path.getmtime(p)):
                    os.makedirs(os.path.dirname(pdf), exist_ok=True)
                    subprocess.run([so, '--headless', '--convert-to', 'pdf', '--outdir', os.path.dirname(pdf), p], timeout=300, capture_output=True)
                if os.path.exists(pdf):
                    d = read_pdf(pdf, stem, cache)
                    decks.append(dict(d, kind=ext[1:]))
                    continue
                log('ref-unconverted', file=f, why='no LibreOffice (soffice) on this Mac' if not so else 'conversion failed')
                words = office_text(p, ext)
                why = 'its pages cannot be shown: there is no converter on this Mac (LibreOffice); export it to PDF into the same folder to have the pages' if not so else 'it could not be converted to pages'
                decks.append({'deck': stem, 'kind': ext[1:], 'unread': why, **({'notes': words[:6000]} if words.strip() else {})})
            elif ext == '.pdf':
                decks.append(read_pdf(p, stem, cache))
            elif ext in ('.png', '.jpg', '.jpeg'):
                decks.append({'deck': stem, 'folder': REFS, 'pages': [{'page': 1, 'says': 'a picture: ' + stem.replace('-', ' ').replace('_', ' '), 'looks': 'a picture', 'img': f}]})
            elif ext in ('.txt', '.md'):
                decks.append({'deck': stem, 'notes': open(p, errors='replace').read()[:6000]})
        except Exception as e:
            log('ref-failed', file=f, why=str(e)[:160])
    return decks


def scan_refs(announce=False):
    """Reads the folder and, if anything was added, changed or taken away while the talk runs, keeps a note to tell each hand once."""
    sig = refs_sig()
    decks = read_refs()
    with lock:
        old = {d['deck']: d for d in REF['decks']}
        if announce:
            olds = dict((f, (m, s)) for f, m, s in (REF['sig'] or ()))
            changed = {os.path.splitext(f)[0] for f, m, s in sig if olds.get(f) != (m, s)}
            fresh = [d['deck'] for d in decks if d['deck'] in changed]
            gone = [k for k in old if k not in {d['deck'] for d in decks}]
            if fresh or gone:
                REF['ver'] += 1
                REF['fresh'], REF['gone'] = fresh, gone
                log('refs-changed', new=fresh, gone=gone)
        REF['decks'], REF['sig'], REF['at'] = decks, sig, time.time()


def watch_refs():
    while True:
        time.sleep(3)
        try:
            if refs_sig() != REF['sig']:
                scan_refs(announce=True)
        except Exception as e:
            log('ref-watch-failed', why=str(e)[:160])


def ref_page(deck, page, crop=None):
    for d in REF['decks']:
        if d['deck'] == deck:
            for pg in d.get('pages', []):
                if pg['page'] == page:
                    wh = img_size(os.path.join(d['folder'], pg['img'])) or (4, 3)
                    got = {'src': 'ref/%s/%d' % (urllib.parse.quote(deck, safe=''), page), 'credit': deck + ('' if len(d['pages']) == 1 else ', p. %d' % page), 'framed': True}
                    c = crop if isinstance(crop, list) and len(crop) == 4 and all(isinstance(v, (int, float)) for v in crop) else None
                    if c:
                        x, y = min(max(c[0], 0), .98), min(max(c[1], 0), .98)
                        c = [round(x, 4), round(y, 4), round(min(max(c[2], .02), 1 - x), 4), round(min(max(c[3], .02), 1 - y), 4)]
                        got['crop'] = c
                    got['ratio'] = round(wh[0] * (c[2] if c else 1) / float(wh[1] * (c[3] if c else 1)), 3)
                    return got
    return None


def refs_listing(only=None):
    """What the hands are told: per deck, where its page images are, and per page what it says and whether it is mostly a picture."""
    out = []
    for d in REF['decks']:
        if only is not None and d['deck'] not in only:
            continue
        e = {'deck': d['deck']}
        for k in ('kind', 'unread', 'notes'):
            if d.get(k):
                e[k] = d[k]
        if d.get('pages'):
            e['page_images'] = d['folder']
            e['pages'] = [{'page': p['page'], 'looks': p.get('looks', '?'), 'says': p['says'], 'img': p['img']} for p in d['pages']]
        out.append(e)
    return out


REFS_HOW = ('material the speaker left for this talk. Each page: what it says, how it looks, and its picture on disk (page_images + img), which you can Read to see it. '
            'Within reach, if a moment wants it: show a page as it is ({"op":"add","kind":"image","ref":DECK,"page":N}), lift one region out of it ("crop":[x,y,w,h] in fractions of the page), '
            'or look at it and draw it again in the board\'s own way. What it says may be used as fact, with the deck\'s name as the source. A page is not shown merely because it exists. '
            '{"op":"refs"} (or turn.sh NAME ROLE refs) lists it again')


# ---------- sound to words, for browsers without speech recognition of their own (ElevenLabs, the telestrator's key; off unless the page asks for it)

def stt(data, mime):
    kf = key_file('elevenlabs.key')
    if not kf:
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


# ---------- live transcription (stt.js): a token for one session of a real-time service, never the key itself
# Local only unless the server was started with SLIDES_STT_PUBLIC=1; then only the page that is the ear may ask, and public tokens
# stop after SLIDES_STT_DAY_MINUTES (120) minutes of sessions a day, so a link that got out cannot run the account down.
STT_PUBLIC = os.environ.get('SLIDES_STT_PUBLIC') == '1'
STT_DAY_MIN = float(os.environ.get('SLIDES_STT_DAY_MINUTES') or 120)
STT_SESSION_S = {'local': 900, 'public': 300}      # each session closes itself after this; the page reconnects without a seam
STT_LEDGER = os.path.join(ROOT, 'sessions', 'stt_minted.json')
STT_MINTS = []
STOPWORDS = set('about above after again against because before being below between could doing during every from further have having here hers itself just more most other ourselves over same should some such than that their theirs them themselves then there these they this those through under until very were what when where which while whom with would your yours into only also does like make made many much each both thing things'.split())


def key_file(name):
    """The keys live in the telestrator folder; a staging copy is one level further down."""
    for d in (TELE, os.path.dirname(TELE)):
        f = os.path.join(d, name)
        if os.path.exists(f):
            return f
    return None


def board_terms():
    """Words the hands have written on the board, for the transcriber's bias list: names, acronyms and longer words, most used first."""
    with lock:
        texts = [str(th.get('text') or '') for sl in S['slides'] for th in sl['things'].values()]
    count, keep = {}, {}
    for w in re.findall(r"[A-Za-z][A-Za-z0-9'-]{1,29}", ' '.join(texts)):
        lw = w.lower().strip("'-")
        if lw in STOPWORDS or not (len(lw) >= 7 or (w.isupper() and len(w) >= 2) or (w[0].isupper() and len(w) >= 4)):
            continue
        count[lw] = count.get(lw, 0) + 1
        keep.setdefault(lw, w if w[0].isupper() else lw)      # names and acronyms as written
    out, n = [], 0
    for lw in sorted(count, key=lambda k: -count[k]):
        if n + len(keep[lw]) > 900 or len(out) >= 60:
            break
        out.append(keep[lw])
        n += len(keep[lw]) + 1
    return out


def stt_ledger(add=0.0, public=False):
    day = time.strftime('%Y-%m-%d')
    try:
        led = json.load(open(STT_LEDGER))
    except (OSError, ValueError):
        led = {}
    d = led.setdefault(day, {'public_min': 0.0, 'local_min': 0.0})
    if add:
        d['public_min' if public else 'local_min'] = round(d['public_min' if public else 'local_min'] + add, 1)
        led = {k: v for k, v in led.items() if k >= time.strftime('%Y-%m-%d', time.localtime(time.time() - 30 * 86400))}
        try:
            os.makedirs(os.path.dirname(STT_LEDGER), exist_ok=True)
            json.dump(led, open(STT_LEDGER, 'w'))
        except OSError:
            pass
    return d


def stt_post(url, headers, body=b''):
    req = urllib.request.Request(url, data=body, headers=headers, method='POST')
    try:
        r = urllib.request.urlopen(req, timeout=10)
        return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b'{}')
        except ValueError:
            return e.code, {}
    except Exception:
        return 0, {}


def stt_live(engine, public):
    """(status, body) for the page: a single-use ElevenLabs token or a ten-minute OpenAI client secret, with the board's words."""
    now = time.time()
    STT_MINTS[:] = [t for t in STT_MINTS if now - t < 60]
    if len(STT_MINTS) >= 12:
        return 429, {'error': 'too many sessions in a minute'}
    secs = STT_SESSION_S['public' if public else 'local']
    if public and stt_ledger()['public_min'] + secs / 60 > STT_DAY_MIN:
        return 403, {'error': "today's minutes of live transcription from the public link are used up"}
    if engine not in ('openai', 'elevenlabs'):
        return 404, {'error': 'no such engine'}
    kf = key_file(engine + '.key')
    if not kf:
        return 503, {'error': 'no %s key on the Mac (telestrator/%s.key)' % ('OpenAI' if engine == 'openai' else 'ElevenLabs', engine)}
    STT_MINTS.append(now)
    terms = board_terms()
    if engine == 'openai':
        body = {'expires_after': {'anchor': 'created_at', 'seconds': 600},
                'session': {'type': 'transcription', 'audio': {'input': {'format': {'type': 'audio/pcm', 'rate': 24000},
                            'transcription': {'model': 'gpt-live-transcribe', 'languages': ['en'], 'keywords': terms, 'delay': 'low'}, 'turn_detection': None}}}}
        code, r = stt_post('https://api.openai.com/v1/realtime/client_secrets', {'Authorization': 'Bearer ' + open(kf).read().strip(), 'Content-Type': 'application/json'}, json.dumps(body).encode())
        tok, ws = r.get('value'), 'wss://api.openai.com/v1/realtime?intent=transcription'
    else:
        code, r = stt_post('https://api.elevenlabs.io/v1/single-use-token/realtime_scribe?max_session_duration_seconds=%d' % secs, {'xi-api-key': open(kf).read().strip()})
        tok, ws = r.get('token'), 'wss://api.elevenlabs.io/v1/speech-to-text/realtime'
    log('stt-live', engine=engine, public=public, ok=bool(code == 200 and tok), status=code, terms=len(terms))     # never the token
    if code == 200 and tok:
        stt_ledger(secs / 60, public)
        return 200, {'engine': engine, 'token': tok, 'ws': ws, 'keyterms': terms, 'session_s': secs}
    if code in (401, 403):
        return 502, {'error': 'the service refused the key'}      # the page falls back to the browser's recogniser
    return 504, {'error': 'the service did not answer' if code == 0 else 'the service said %d' % code}      # the page tries again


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


def loose_json(raw):
    """A hand's operations as it meant them, when its JSON is not quite JSON: line breaks and tabs inside strings, curly quotes used as quotes,
    a comma before a closing bracket, a quotation mark left unescaped inside a word. Returns (operations, None) or ([], a one-line reason with where it broke)."""
    def bare_quotes(t):    # a " inside a string that is not followed by , : } ] (or the end) is a quotation mark in the words, not the string's end
        out, inside, i = [], False, 0
        while i < len(t):
            c = t[i]
            if inside and c == '\\':
                out.append(t[i:i + 2]); i += 2; continue
            if c == '"':
                if inside and t[i + 1:].lstrip()[:1] not in ('', ',', ':', '}', ']'):
                    out.append('\\"'); i += 1; continue
                inside = not inside
            out.append(c); i += 1
        return ''.join(out)
    fixes = [lambda t: t, lambda t: re.sub(r',\s*([\]}])', r'\1', t), bare_quotes, lambda t: bare_quotes(t.replace('\u201c', '"').replace('\u201d', '"'))]   # each on top of the last
    t, err = raw.strip(), None
    for fix in fixes:
        t = fix(t)
        try:
            ops = json.loads(t, strict=False)
            return ([ops] if isinstance(ops, dict) else ops if isinstance(ops, list) else []), None
        except ValueError as e:
            err = err or e
    at = getattr(err, 'pos', 0) or 0
    return [], 'your operations could not be read as JSON (%s, near: %s): nothing was drawn; send them again' % (str(err).split(':')[0][:60], clip(raw[max(0, at - 30):at + 30].replace('\n', ' '), 60))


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
        if isinstance(b.get('ops_text'), str):      # what tools/turn.sh could not read as JSON: read more forgivingly here
            ops, bad = loose_json(b['ops_text'])
            if bad:
                warnings.append(bad)
                b['wait'] = 1.5      # back at once with whatever has been said, so the hand can send again
        if role == 'aide' and ops and a.get('saw_slide') and a['saw_slide'] != (S['slides'][S['cur']]['n'], S['slides'][S['cur']]['gen']) and not b.get('anyway'):
            late = [op.get('id') or op.get('on') for op in ops if isinstance(op, dict) and op.get('op') in ('move', 'lead', 'mark', 'camera', 'focus')]
            ops = [op for op in ops if not (isinstance(op, dict) and op.get('op') in ('move', 'lead', 'mark', 'camera', 'focus'))]     # arranging was meant for the board you last saw: it falls away rather than landing on the new one
            warnings.append('the board was wiped or changed for a new one while you were drawing: what you drew has gone onto the board as it is now%s (anything aimed at a thing that has gone is named below). Look at the listing, and move or drop what no longer belongs'
                            % ('; your moves and marks (%s) were meant for the old board and were not made' % ', '.join(map(str, late)) if late else ''))
        if (S.get('next_up') or {}).get('by') == name and (role == 'aide' or any(isinstance(op, dict) and op.get('op') in ('add', 'draw', 'fill') and op.get('kind', 'sketch') in PICTURES + ('steps', 'timeline', 'cycle', 'group') for op in ops)):
            S['next_up'] = None            # the hand is back with it: what it said was next is now drawn, or dropped (the scribe, at its next picture)
        ask_refs = b.get('refs')
        for op in ops[:40]:
            if isinstance(op, dict) and op.get('op') == 'refs':     # the reference material listed again (all of it, or "deck": one)
                ask_refs = op.get('deck') or True
                continue
            sl_ = S['slides'][S['cur']]
            if isinstance(op, dict) and op.get('op') != 'view' and a.get('seen_off') and a['seen_off'][0] == sl_['n'] and a['seen_off'][1] != sl_.get('off', [0, 0]):
                op = dict(op, frame=a['seen_off'][1])      # written for the view as this hand last saw it, before the other hand moved it: the page places it there
            try:
                clean, w = tidy(op, name)
            except Exception as e:
                clean, w = None, 'could not read %s: %s' % (clip(json.dumps(op), 60), str(e)[:80])
            if w:
                warnings.append(w)
            if clean:
                push(clean, name)
                if clean['op'] == 'view' and clean.get('to'):
                    a['seen_off'] = (S['slides'][S['cur']]['n'], clean['to'])
                if clean['op'] == 'link' and op.get('follow'):     # the view follows the arrow to where it leads
                    v, w2 = tidy({'op': 'view', 'to': clean['to']}, name)
                    if v:
                        push(v, name)
                        a['seen_off'] = (S['slides'][S['cur']]['n'], v['to'])
                if clean['op'] in ('add', 'fill', 'swap') and clean.get('kind') == 'image' and not clean.get('src'):
                    threading.Thread(target=find_picture, args=(clean['id'], clean, S['slides'][S['cur']]['n']), daemon=True).start()
        if b.get('bye'):
            if S['scribe'] == name:
                S['scribe'] = None
            S['agents'].pop(name, None)
            lock.notify_all()
            return {'bye': True}
        lock.notify_all()
        # ---- now wait for something to say back
        end = time.time() + (0.1 if ask_refs else float(b.get('wait', 50)))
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
            log('warnings', by=name, said=warnings[:6])
        if a.get('done'):
            out['done'] = a.pop('done')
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
            out['drawn_by_others'] = [dict(compact(f['op']), hand=f['by']) for f in others if f['op'].get('op') != 'hold'][-12:]
        nx = S.get('next_up')
        if nx and nx['by'] != name and time.time() - nx['t'] < 40 and nx.get('what'):
            room = [h['box'] for h in (S['page'].get('held') or []) if h.get('by') == nx['by']]
            out['the_%s_is_drawing' % ('artist' if S['agents'].get(nx['by'], {}).get('role') == 'aide' else 'scribe')] = dict({'what': nx['what']}, **({'labels': nx['labels']} if nx.get('labels') else {}), **({'room_held': room[0]} if room else {}),
                                                note='on its way: ' + ('the board keeps that room [x, y, w, h] clear for it for a while, so write round it' if room else 'leave it room') + ('; its labels are its own, so write other things' if nx.get('labels') else ', and do not write its labels yourself'))
        if a['role'] == 'aide' and S['scribe'] and S['scribe'] != name:      # what the scribe has just begun that a picture could join or should not repeat
            sl2 = S['slides'][S['cur']]
            begun = [f for f in S['feed'] if f['by'] == S['scribe'] and time.time() - S['t0'] - f['t'] < 45 and ((f['op'].get('op') == 'title' and f['op'].get('text') and clip(f['op']['text'], 80) == sl2['title'])
                     or (f['op'].get('op') == 'add' and f['op'].get('kind') in ('sketch', 'chart', 'steps', 'timeline', 'cycle', 'group', 'art', 'model') and f['op'].get('id') in sl2['things'] and f['op'].get('id') not in away(sl2)))]
            if begun:
                out['the_scribe_has_begun'] = [('the heading: ' + clip(f['op'].get('text', ''), 60)) if f['op'].get('op') == 'title' else '%s %s%s' % (f['op'].get('kind'), f['op'].get('id', ''), (': ' + words_of(f['op'])) if words_of(f['op']) else '') for f in begun][-5:]
        if a.get('gone'):
            out['gone'] = 'no longer on the board since your last turn (rubbed out by the other hand, or a picture that could not be found, or a frame nobody filled): %s' % ', '.join(a.pop('gone')[-12:])
        if not out.get('new') and not out.get('unfinished') and not out.get('asked') and why in ('quiet',):
            out['quiet_s'] = int(time.time() - (S['t0'] + (S['heard'][-1]['t'] if S['heard'] else 0)))
        out['used'] = S['page'].get('used', 0)
        if S['page'].get('sound'):
            out['sound'] = 'the speaker has turned sound on: a step may carry "sfx" (tick pop thud ding chime whoosh scratch rise fall rimshot tada blip). Sparingly: the moment a thing lands, a punchline, a reveal'
        if S['page'].get('overflow'):
            out['full'] = 'the board is getting full. Make room by the smallest move that does it: {"op":"shed","older":60} rubs out your lines that have done their work in one call; or tuck a finished picture onto the shelf, or shrink something. A wipe is for when the talk itself turns'
        if S['page'].get('free') and a['role'] in ('scribe', 'aide'):
            out['free_room'] = S['page']['free']
        if a['role'] in ('scribe', 'aide') and time.time() - a.get('said_standing', 0) > 30 and S['page'].get('used', 0) > .4:
            st = standing(S['slides'][S['cur']], name)
            if st:
                a['said_standing'] = time.time()
                sl3 = S['slides'][S['cur']]
                out['yours_standing_longest'] = ', '.join('%s%s (%d min)' % (i, ' "%s"' % clip(sl3['things'][i].get('text', ''), 24) if sl3['things'][i].get('text') else '', round(t / 60) or 1) for i, t in st) + ': still about what is being said? If not, {"op":"shed","older":60} rubs out your lines that have done their work in one call (pictures stay), or tuck'
        vn = view_note(S['slides'][S['cur']]) if a['role'] in ('scribe', 'aide') else None
        if vn:
            out['view'] = vn
        if a.get('view_moved'):
            out['the_view_moved'] = a.pop('view_moved')
        a['seen_off'] = (S['slides'][S['cur']]['n'], list(S['slides'][S['cur']].get('off') or [0, 0]))
        hn = heading_note(S['slides'][S['cur']], a) if a['role'] in ('scribe', 'aide') else None
        if hn:
            out['the_heading_has_stood'] = hn
        if S['page'].get('notes'):
            out['look_again'] = S['page']['notes'][:4]
            if out['look_again'] != a.get('told_look'):
                a['told_look'] = out['look_again']
                log('look_again', by=name, said=out['look_again'])   # what the page itself can see is wrong: things overlapping or running off the edge. Whoever sees it first can fix it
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
                out['references'] = {'what': REFS_HOW, 'decks': refs_listing()}
            a['refs_ver'] = REF['ver']
            if NOTE['text']:
                out['the_speaker_typed_this_for_you'] = NOTE['text']
        elif ask_refs and REF['decks']:
            out['references'] = {'what': REFS_HOW, 'decks': refs_listing([ask_refs] if isinstance(ask_refs, str) else None)}
            a['refs_ver'] = REF['ver']
        elif a.get('refs_ver', 0) < REF['ver']:     # material added or changed while the talk runs: told once
            a['refs_ver'] = REF['ver']
            nw = refs_listing(REF['fresh'])
            if nw or REF['gone']:
                out['references_new'] = {'what': 'the speaker has just put this material in (or changed it); the same uses as the references at the start' + ('. Taken away: ' + ', '.join(REF['gone']) if REF['gone'] else ''), 'decks': nw}
        if a['role'] == 'scribe' and a['turns'] >= RELAY_AFTER and S['scribe'] == name and any(x.get('role') == 'standby' for x in S['agents'].values()):
            out['relay'] = 'you have done many turns: send your last operations with "bye": true and stop; the scribe standing by takes over'
        if not S['page'].get('seen') and not S['heard_words']:
            out['no_talk_yet'] = 'no talk has started: no screen has opened the board and nothing has been heard. Keep calling; the reply will come when it does'
            if time.time() - a['born'] > 900:
                out.update(stop=True, why='no screen opened the board and nothing was heard for fifteen minutes')
        elif time.time() - S['page'].get('seen', time.time()) > 1200 and time.time() - a['born'] > 1200:
            out.update(stop=True, why='no screen has shown the board for twenty minutes')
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
            if p == '/stt.js':     # live transcription, loaded by the page only when asked for
                return self.file(os.path.join(ROOT, 'stt.js'), 'text/javascript; charset=utf-8')
            if p == '/board.js':
                return self.file(os.path.join(ROOT, 'board.js'), 'text/javascript; charset=utf-8')
            if p in ('/scribe.js', '/kit.js', '/props.js'):   # the main Telestrator's handwriting, drawing parts and ready-made objects
                return self.file(os.path.join(TELE, p[1:]), 'text/javascript; charset=utf-8')
            m = re.fullmatch(r'/fonts/([A-Za-z0-9-]+\.(?:woff2|ttf))', p)
            if m:
                return self.file(os.path.join(TELE, 'fonts', m.group(1)), 'font/woff2', 'max-age=86400')
            m = re.fullmatch(r'/pic/(p-[0-9a-f]{10}\.(jpg|png))', p)
            if m:
                here = [d for d in (PICS, os.path.join(TELE, 'slides', 'pictures'), os.path.join(TELE, 'stage', 'slides', 'pictures'), os.path.join(os.path.dirname(TELE), 'slides', 'pictures')) if os.path.exists(os.path.join(d, m.group(1)))]
                return self.file(os.path.join((here or [PICS])[0], m.group(1)), 'image/jpeg' if m.group(2) == 'jpg' else 'image/png', 'max-age=3600')   # a picture fetched through the live board or the staging one is shown by either
            m = re.fullmatch(r'/ref/([^/]+)/(\d+)', p)
            if m:
                deck = urllib.parse.unquote(m.group(1))
                for d in REF['decks']:     # only a page the scan listed is served: the name never becomes a path
                    if d['deck'] == deck:
                        for pg in d.get('pages', []):
                            if pg['page'] == int(m.group(2)):
                                return self.file(os.path.join(d['folder'], pg['img']), 'image/png' if pg['img'].lower().endswith('.png') else 'image/jpeg', 'max-age=600')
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
                                           'page_seen_s_ago': round(time.time() - S['page']['seen'], 1) if S['page']['seen'] else None, 'screens': sum(1 for v in PAGES.values() if time.time() - v['seen'] < 30), 'listening': ('a page, by ' + (EAR.get('how') or '?')) if ear_live() else None, 'heard_s_ago': round(time.time() - EAR['said'], 1) if EAR['said'] else None, 'used': S['page'].get('used'), 'boxes': S['page'].get('boxes') or {}, 'refs': [d['deck'] for d in REF['decks']], 'stopped': S['stop']})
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
            if p == '/sttlive':      # a token for one live-transcription session (stt.js): the Mac only, unless SLIDES_STT_PUBLIC=1
                qq = parse_qs(u.query)
                pid = clip(qq.get('pid', [''])[0], 16)
                pub = not self.local()
                if pub and not STT_PUBLIC:
                    return self.send(403, {'error': 'live transcription from the public link is off (it spends credits)'})
                if pub:      # only the page that is the ear may ask; one that has just claimed it is given a moment for its claim to land
                    with lock:
                        until = time.time() + 2
                        while pid and EAR['pid'] != pid and time.time() < until:
                            lock.wait(.25)
                        if not pid or EAR['pid'] != pid:
                            return self.send(403, {'error': 'only the screen that is listening may ask'})
                code, body = stt_live(qq.get('engine', ['elevenlabs'])[0], pub)
                return self.send(code, body)
            if p == '/stt':
                if not self.local() and not os.environ.get('SLIDES_STT_ANYWHERE'):      # transcription spends ElevenLabs credits: only for the Mac itself unless said otherwise
                    return self.send(403, {'error': 'only on the Mac'})
                if not key_file('elevenlabs.key'):
                    return self.send(503, {'error': 'no ElevenLabs key on the Mac: transcription needs telestrator/elevenlabs.key'})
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
                        S['page']['held'] = [h for h in (b.get('held') or [])[:4] if isinstance(h, dict) and isinstance(h.get('box'), list)]
                        if isinstance(b.get('where'), dict):     # every thing's middle on the canvas, in board units from home: which region it is in
                            S['page']['where'] = {clip(k, 24): [float(v[0]), float(v[1])] for k, v in list(b['where'].items())[:200] if isinstance(v, list) and len(v) == 2}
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
                    lock.notify_all()
                threading.Thread(target=scan_refs, daemon=True).start()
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
    threading.Thread(target=watch_refs, daemon=True).start()
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    srv.daemon_threads = True
    print('live slides on http://127.0.0.1:%d' % PORT, flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
