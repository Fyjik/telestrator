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
import hashlib, json, os, random, re, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
import signal
import socketserver
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import tempfile
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
if __package__:
    from .tom_address import ADDRESS, CORRECTION
    from . import scenes, deck as handout, talk_archive as library
else:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from tom_address import ADDRESS, CORRECTION
    import scenes
    import deck as handout
    import talk_archive as library

ROOT = os.path.dirname(os.path.abspath(__file__))
TELE = os.path.dirname(ROOT)
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8830
PICS = os.path.join(ROOT, 'pictures')
REFS = os.path.join(ROOT, os.environ.get('SLIDES_REFS') or 'refs')   # the speaker's own material; SLIDES_REFS=refs/avnrt keeps one talk's in a folder of its own
SESS = os.path.join(ROOT, 'sessions')
RELAY_AFTER = int(os.environ.get('SLIDES_RELAY', '140'))
FFMPEG = os.environ.get('SLIDES_FFMPEG') or ('/opt/homebrew/bin/ffmpeg' if os.path.exists('/opt/homebrew/bin/ffmpeg') else 'ffmpeg')
TIMELINE = os.environ.get('SLIDES_TIMELINE')
LOCAL_ONLY = os.environ.get('SLIDES_LOCAL_ONLY') == '1'
AUTHOR_NUDGES = os.environ.get('SLIDES_AUTHOR_NUDGES') == '1'     # 9 Dec, first principles: an author is given facts, not thoughts about pace or content (set to 1 for the old nudges)
AUTHOR_WORDS = int(os.environ.get('SLIDES_AUTHOR_WORDS', '14'))
AUTHOR_MAXWAIT = float(os.environ.get('SLIDES_AUTHOR_MAXWAIT', '12'))     # 9 Dec night (the Judgement Bubble demo: an author asking for 20 to 30 words sat 30 to 70 s at a time while people talked): whatever an author waits for, once there is new talk it is back within this many seconds
TOM = re.compile(r"\b(tom|thom|tommy|tomm|claude)\b", re.I)     # the board's name is Tom (9 Dec night); a recogniser may hear Claude, or a near miss
# A check-in can be for someone else in the room. Wake the author just
# as quickly, but let the author decide before putting anything on the board.
TOM_MAYBE = re.compile(r"\b(are you (still )?(there|listening|awake|with us|following)|can you hear (us|me)|(want|need) you to (draw|show|put|write|sketch|add)|(can|could|would|will) (you|the board|we) (please )?(draw|show|sketch|illustrate|put|write|add|make|zoom|go back|bring|clear|erase|redo|fix|label|highlight|point|explain|give)|(hey|okay|ok|so) (board|telestrator)|telestrator|the board (should|could|can|is)|(show|draw|give) (us|me) (a|an|the|that|this|some)|(that|this) (drawing|picture|diagram|board|slide) (is|was|isn't|wasn't|looks)|thank you board|thanks board|nice drawing|good drawing)\b", re.I)     # perhaps to the board, perhaps not: the author is woken with the words and judges; no mark of having heard goes up
TOM_META = re.compile(r"\b(speed (it |things )?up|you're (too )?slow|next slide|previous slide|new slide|change (the )?slide|go back to (the )?(last|previous|first|other) (board|slide|one)|(write|put|draw) (that|this|it) (on|down|up)|on the board please)\b", re.I)
AUTHOR_PULL = os.environ.get('SLIDES_AUTHOR_WAKE') != 'server'     # 9 Dec: the author decides when it comes back (turn.sh: now, wait N, words N, pause, until PHRASE); SLIDES_AUTHOR_WAKE=server brings back the server's wake rule     # an author is woken on about a sentence of new talk unless it asks otherwise ("words" or "listen" on a turn)
AUTHOR_QUIET = ('still_moving', 'the_board_is_still_empty', 'room_to_grow', 'this_board_has_stood', 'the_heading_has_stood', 'yours_standing_longest', 'an_idea_for_this_board',
                'a_thought_for_a_long_talk', 'many_loose_lines', 'this_drawing_is_crowded', 'the_talk_names_something_on_the_shelf', 'a_look_for_this_talk', 'full', 'seeing_the_board')     # turns before a scribe hands over to the one standing by

COLOURS = ['gold', 'coral', 'sky', 'mint', 'pink', 'violet', 'amber', 'white', 'red', 'blue', 'green', 'orange', 'teal', 'lime', 'grey']
KINDS = ['text', 'point', 'big', 'formula', 'quote', 'sketch', 'art', 'model', 'chart', 'image', 'group', 'steps', 'cycle', 'timeline', 'cite', 'wait']
LOOKS = ['night', 'chalk', 'blueprint', 'paper', 'whiteboard', 'neon', 'storybook', 'kraft', 'lecture', 'tablet', 'porcelain', 'cutout', 'transit', 'reef', 'press', 'cinema', 'fern', 'pop', 'arcade']
# A starting preference, separate from the surface and from anything said aloud.
APPROACHES = {
    'formal': 'Formal. Think of a beautifully illustrated lecture. Let the eye see how the evidence supports the claim. Align related elements, give the type room to breathe. A spare drawing or a quiet shift of emphasis can carry the argument.',
    'playful': 'Playful. Give the argument a little wit. A surprising comparison, a character or a reveal can make the point stick.',
    'pictures': 'Lead with pictures. Paint the scene, find a striking point of view and let the illustration tell the story. Words can be sparse.',
    'motion': 'Show it in motion. Let people watch cause become effect. Carry the same actors through the changes and let the result settle.',
    'notes': 'Detailed notes. Let a page of well organised writing grow with the talk, keeping definitions, reasoning and worked examples easy to find.',
}
NOTE = {'text': '', 'look': '', 'approach': ''}   # a word from the speaker to the scribe, typed on the opening page; kept across talks until changed
WRITING = ('text', 'point', 'big', 'quote', 'cite', 'steps', 'formula')     # kinds of thing that are read rather than looked at
OPS = ['add', 'draw', 'edit', 'erase', 'move', 'tuck', 'swap', 'wipe', 'camera', 'mark', 'unmark', 'link', 'focus', 'lead', 'title', 'slide', 'show', 'ask', 'fill', 'clear', 'look', 'next', 'shed', 'view', 'labels', 'calm', 'fade']

lock = threading.Condition()
S = {}


PAGES = {}      # every open copy of the page, by its own id: when last seen, whether it is a board or was opened to listen. Kept across talks
# Ultra privacy is off by default. Keep the live take usable whichever way
# the speaker flips the switch. Its final value decides whether to discard
# this take, including temporary recording files, or archive it in full.
PRIVATE = {'on': os.environ.get('SLIDES_PRIVATE') == '1', 'since': time.time()}
MADE = set()     # every file this talk has put on disk, private or not, so that a talk made private halfway can still take all of them away
PRIVATE_MARK = os.path.join(SESS, '.private-%d' % PORT)     # holds the start time and session ID: if the server dies in a private talk, the next start clears what was left


def made(path):
    MADE.add(path)
    return path


def private_sweep(why=''):
    """Take away everything this talk has put on this computer. Returns how many files went."""
    folder = S.pop('folder', None)
    if folder:
        library.discard(folder)
    S.pop('held_log', None)
    paths = set(MADE)
    MADE.clear()
    if S.get('sid'):
        paths.add(os.path.join(SESS, S['sid'] + '.jsonl'))
    if TIMELINE:
        paths.update((TIMELINE, os.path.splitext(TIMELINE)[0] + '.sources.txt'))
    since = min(S.get('t0') or time.time(), PRIVATE['since'])
    shots = os.path.join(ROOT, 'shots')     # pictures of the board a hand took for itself (tools/see.sh, look.sh) while the talk ran
    try:
        paths.update(os.path.join(shots, f) for f in os.listdir(shots) if f.startswith(('see-', 'look-')) and os.path.getmtime(os.path.join(shots, f)) >= since - 1)
    except OSError:
        pass
    n = 0
    for f in paths:
        try:
            os.remove(f)
            n += 1
        except OSError:
            pass
    if why:
        print('private session (%s): %d file%s of this talk removed; nothing of it is kept on this computer' % (why, n, '' if n == 1 else 's'), flush=True)
    return n


def private_set(on):
    """The setting at End applies to this entire take, including earlier speech."""
    on = bool(on)
    if on == PRIVATE['on']:
        return 0
    if on:
        job = S.pop('handout', None)
        if job:
            job['cancelled'] = True
        PRIVATE.update(on=True, since=S.get('started', time.time()))
        private_mark()
    else:
        PRIVATE['on'] = False
        Path(PRIVATE_MARK).unlink(missing_ok=True)
        held = S.pop('held_log', [])
        if held:
            with open(os.path.join(SESS, S['sid'] + '.jsonl'), 'a', encoding='utf-8') as f:
                f.writelines(held)
        S.pop('next_save', None)
        if 'heard' in S:
            checkpoint()
    return 0


def private_mark():
    try:
        os.makedirs(SESS, exist_ok=True)
        with open(PRIVATE_MARK, 'w') as f:
            f.write('%f %s' % (PRIVATE['since'], S.get('sid','')))
    except OSError:
        pass


def private_leftovers():
    """At start: if a private talk ended without its sweep (a crash, the power), clear the interrupted take, including any temporary sound."""
    try:
        with open(PRIVATE_MARK) as f:
            when, _, sid = f.read().strip().partition(' ')
            since = float(when)
        if library.valid(sid, PORT):
            for suffix in ('.jsonl', '.pdf'):
                (Path(SESS) / (sid + suffix)).unlink(missing_ok=True)
            for folder in library.root(SESS).glob('*'):
                if folder.name.endswith('[' + sid + ']'):
                    library.discard(folder)
    except (OSError, ValueError):
        return
    n = 0
    for d, starts in ((PICS, ('p-', 'c-')), (os.path.join(ROOT, 'shots'), ('see-', 'look-'))):
        try:
            for f in os.listdir(d):
                if f.startswith(starts) and os.path.getmtime(os.path.join(d, f)) >= since - 1:
                    os.remove(os.path.join(d, f))
                    n += 1
        except OSError:
            pass
    try:
        os.remove(PRIVATE_MARK)
    except OSError:
        pass
    if n:
        print('a private session ended without its tidy-up last time: %d leftover file%s removed now' % (n, '' if n == 1 else 's'), flush=True)


HEAR = {'want': False, 'buf': [], 'rate': 16000}      # the room's own sound for an author that can hear: its last minute and a half, in memory only, never on disk
EAR = {'pid': '', 'at': 0, 'said': 0, 'how': ''}       # the one page whose microphone is the talk's: the last one where someone pressed start (or space) to listen
EYE = {'pid': '', 'at': 0}                 # the one page whose survey of the board (boxes, room, overlaps) the hands are told about: a screen that is showing, by preference not a phone
TOUCH = {}      # id -> (who last worked on it, when): so that a wipe by one hand spares what the other has only just drawn
SPARE_S = 30
PICTURES = ('art', 'sketch', 'model', 'image', 'chart')
SHELF = 4   # how many tucked things the shelf holds; a fifth pushes the oldest off


def fresh(keep_agents=False):
    """A new talk: an empty board and an empty record."""
    old = S.get('agents', {}) if keep_agents else {}
    previous = S.get('sid')
    if PRIVATE['on'] and previous:
        private_sweep('a new talk')
    HEAR['buf'].clear()
    MADE.clear()
    S.clear()
    TOUCH.clear()
    EAR['said'] = 0
    S.update(t0=time.time(), heard=[], interim='', interim_t=0, feed=[], seq=0, slides=[new_slide(1)], cur=0, agents=old, scribe=None,
             page={'used': 0, 'overflow': False, 'seen': 0}, asks={}, held_ops={}, nid=0, sid=time.strftime('%m%d-%H%M%S') + ('' if PORT == 8830 else '-%d' % PORT), stop=False, heard_words=0, voices={})
    S.update(started=S['t0'], record_key=os.urandom(8).hex())
    # A restarted process can reuse the same port in the very same second.
    if ((previous and previous.split('-', 2)[:2] == S['sid'].split('-', 2)[:2]) or
            any(os.path.exists(os.path.join(SESS, S['sid'] + ext)) for ext in ('.jsonl', '.pdf'))):
        S['sid'] += '-%d' % time.time_ns()
    if PRIVATE['on'] and (__name__ == '__main__' or previous):
        PRIVATE['since'] = S['started']
        private_mark()
    for a in old.values():
        # A waiting pull owns this dict. Keep its identity, never its previous
        # transcript cursor, address number, board state or prepared work.
        identity = {k: a[k] for k in ('role', 'propose', 'bridge', 'engine') if k in a}
        a.clear()
        a.update(**identity, sid=previous, seen=0, seen_ops=0,
                 given='', first=True, born=time.time(), turns=0, last=time.time())
    opening_look()


LOOK_CHOSEN = '%s. The speaker picked this look on the opening page for this talk, as a host might hand you their favourite pens: it is their taste, or what suits their room. The board is already in it. Begin there and make it yours (bend it, lean it toward another, mix one in); a different look is still yours to choose when the talk plainly wants one, or when they ask'


OPENINGS = ('harbour', 'hills', 'flight', 'tale', 'sunrise', 'marker')
recent_openings = []


def opening_look():
    """A talk with an artist at the board opens in the look seeded for it, at once: the room does not watch a dark board while the artist listens and composes. The artist keeps it, bends it or changes it."""
    if S.get('look_seed_for') == S.get('sid') or S.get('heard_words') or not any(a.get('role') in ('aide', 'author') for a in S.get('agents', {}).values()):
        return
    S['look_seed_for'] = S['sid']
    # A starting material, deliberately not a presenter-pinned theme.
    start = NOTE.get('look') or os.environ.get('SLIDES_OPENING_LOOK')     # the speaker's pick on the opening page, else the launcher's
    if start in LOOKS:
        S['look_open'] = start
        o, _ = tidy({'op': 'look', 'name': start, 'over': 0}, 'server')
        if o:
            push(o, 'server')
        return
    if not AUTHOR_NUDGES and not any(a.get('role') == 'aide' for a in S.get('agents', {}).values()):     # an author alone: a quiet neutral surface, not a dark screen, until it chooses a look
        S['look_open'] = None
        o, _ = tidy({'op': 'look', 'name': 'whiteboard', 'surface': '#e8e6e1', 'over': 0}, 'server')
        if o:
            # Choose once per room so a second screen sees the same drawing.
            o['opening'] = random.choice([k for k in OPENINGS if k not in recent_openings])
            recent_openings[:] = recent_openings[-2:] + [o['opening']]
            push(o, 'server')
        return
    k = S['look_open'] = look_seed()
    o, _ = tidy({'op': 'look', 'name': k}, 'server')
    if o:
        push(o, 'server')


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


NUDGES = ('still_moving', 'full', 'look_again', 'gone', 'yours_standing_longest', 'this_board_has_stood', 'the_heading_has_stood', 'this_drawing_is_crowded', 'many_loose_lines', 'the_talk_names_something_on_the_shelf',
          'the_room_is_quiet', 'the_view_moved', 'in_view', 'the_board_is_still_empty', 'the_artist_is_drawing', 'the_artist_is_composing', 'the_scribe_is_drawing', 'the_scribe_has_begun', 'room_to_grow', 'a_thought_for_a_long_talk', 'an_idea_for_this_board',
          'a_look_for_this_talk', 'references_new', 'the_speaker_typed_this_for_you', 'relay', 'no_talk_yet')


def next_door(sl):
    """The nearest empty region beside the one in view, and the ops to go there and to come back, offered when the frame in view is full."""
    wh, cur = S['page'].get('where') or {}, tuple(sl.get('region') or region_of(sl.get('off') or [0, 0]))
    used = {(int(p[0] // 160), int(p[1] // 90)) for i, p in wh.items() if i in sl['things']}
    for dc, dr in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        c = (cur[0] + dc, cur[1] + dr)
        if c not in used:
            return ' Or there is empty ground next door: {"op":"view","to":"%s"} glides there (draw into it as you arrive), and {"op":"view","to":"%s"} comes back.' % (region_name(*c), region_name(*cur))
    return ''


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
    'cutout': 'overlapping shapes cut from brightly coloured paper on deep plum, a little theatre of silhouettes',
    'transit': 'bold ink and coloured routes on a warm yellow sign, graphic comparisons and maps of a system',
    'porcelain': 'cobalt brushwork on pale glaze, copper accents, room around a finely drawn figure and its labels',
    'reef': 'luminous mint, blue and living coral against deep ocean teal, flowing systems and patterns that emerge from small parts',
    'press': 'black type on salmon newsprint, sharp rules, etched figures and a red editorial accent',
    'cinema': 'a widescreen charcoal stage, soft amber light, silhouettes and restrained ivory captions',
    'fern': 'a naturalist’s pale green plate, detailed specimens in forest ink, rust and soft washes',
    'pop': 'an ultramarine poster, giant lime type, flat candy colours and decisive graphic shapes',
    'arcade': 'pixel sprites and squared lettering on midnight violet, a world built from cells',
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
    key = 'aide' if role in ('aide', 'author') else 'scribe'
    if sl['idea'].get(key):
        return None
    lately = S.setdefault('ideas_lately', [])
    whole = IDEAS[key] if role != 'author' else [i for i in IDEAS['aide'] + IDEAS['scribe'] if 'artist' not in i and 'scribe' not in i]     # the one hand draws from both lists, less what assumes two hands
    pool = [i for i in whole if i not in lately] or whole
    pick = random.choice(pool)
    lately.append(pick)
    del lately[:-8]
    sl['idea'][key] = pick
    return pick


def resolve(sl, tid, by=None):
    """(the full name of a thing or part, or None; a warning when a bare part name belongs to several drawings). A bare name that is both a thing and a part
    of a drawing means the sender's own one first, and the sender is told which it was taken to be."""
    tid = clip(tid or '', 48)
    if tid and tid in sl['things'] and by and '.' not in tid and TOUCH.get(tid, ('', 0))[0] not in (by, '', 'server'):
        mine = [i for i, th in sl['things'].items() if tid in th.get('shapes', []) and TOUCH.get(i, ('', 0))[0] == by]
        if len(mine) == 1:
            S['agents'].get(by, {}).setdefault('done', []).append('"%s" is both the other hand\'s %s and a part of your %s: taken as yours, %s.%s (say "%s" in full to mean the other)' % (tid, sl['things'][tid].get('kind', 'thing'), mine[0], mine[0], tid, tid))
            return mine[0] + '.' + tid, None
    if not tid or tid in sl['things']:
        if tid and by and any(tid in th.get('shapes', []) for th in sl['things'].values()) and TOUCH.get(tid, ('', 0))[0] not in (by, '', 'server'):
            S['agents'].get(by, {}).setdefault('done', []).append('"%s" names a thing and a part of a drawing: taken as the thing %s; "DRAWING.%s" means the part' % (tid, tid, tid))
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
        pt, later = th.setdefault('pt', {}), o.get('op') not in ('add', 'swap') and not o.get('grow')     # "grow": the same drawing, still arriving from an author who is writing it
        if later:
            th['overlays'] = th.get('overlays', 0) + 1
        stack, kids = [], th.setdefault('kids', {})
        for close, attrs, selfc in re.findall(r'<(/?)[\w:-]+([^>]*?)(/?)>', o['svg']):
            if close:
                stack and stack.pop()
                continue
            m = re.search(r"""\bid=['\"]([\w.-]{1,24})['\"]""", attrs)
            par = next((x for x in reversed(stack) if x), None)
            if m and par:
                kids.setdefault(par, [])
                if m.group(1) not in kids[par]:
                    kids[par].append(m.group(1))
            if not selfc:
                stack.append(m.group(1) if m else None)
        for m in re.findall(r"""\bid=['\"]([\w.-]{1,24})['\"]""", o['svg'])[:260]:     # a crowd has up to 240 marks
            if m not in th.setdefault('shapes', []):
                th['shapes'].append(m)
            pt[m] = [time.time(), pt[m][1] if m in pt else int(later)]     # when it came (a redraw in place counts as new), and whether it was laid over the first drawing
    lm = th.setdefault('labmap', {})
    if isinstance(o.get('svg'), str):     # the words as they stand now, by the id of each text: a redrawn group or a reworded label replaces what it said, it is not added beside it
        for g in re.findall(r"""<g\b[^>]*\bid=['\"]([\w.-]{1,24})['\"]""", o['svg']):
            now_ids = set(re.findall(r"""\bid=['\"]([\w.-]{1,24})['\"]""", o['svg']))
            for c in list(th.get('kids_was', {}).get(g, [])):
                lm.pop(c, None)
                if c not in now_ids and c in th.get('shapes', []):
                    th['shapes'].remove(c)
        for tid_, txt in re.findall(r"""<text\b[^>]*?\bid=['\"]([\w.-]{1,24})['\"][^>]*>(.*?)</text>""", o['svg'], re.S):
            w = clip(re.sub(r'<[^>]*>', '', txt), 24)
            if w:
                lm[tid_] = w
        th['kids_was'] = {k: list(v) for k, v in th.get('kids', {}).items()}
    words = labels_of(o)
    if isinstance(o.get('svg'), str):     # words with no id of their own stay listed beside the named ones (a later named label once dropped them from the list while they stood on the board)
        free = [clip(re.sub(r'<[^>]*>', '', m), 24) for m in re.findall(r'<text\b(?![^>]*\bid=)[^>]*>(.*?)</text>', o['svg'], re.S)]
        th['labfree'] = list(dict.fromkeys(th.get('labfree', []) + [w for w in free if w]))[-12:]
    if lm or th.get('labfree'):
        th['labels'] = list(dict.fromkeys(th.get('labfree', []) + list(lm.values())))[-12:]
    elif words:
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
        ps = re.findall(r"""\bid=['\"]([\w.-]{1,24})['\"]""", op['svg'])
        if ps:
            o['parts'] = ps[:20] + (['... and %d more in this layer (the board listing has them all)' % (len(ps) - 20)] if len(ps) > 20 else [])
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
    if kind in ('say','ear') or (kind == 'op' and kw['op'].get('op') not in ('look','wait')):
        S.setdefault('archive_start', time.time())
    line = json.dumps(dict(t=round(time.time() - S['t0'], 2), k=kind, **kw), ensure_ascii=False) + '\n'
    if PRIVATE['on']:
        S.setdefault('held_log', []).append(line)
        return
    try:
        os.makedirs(SESS, exist_ok=True)
        if TIMELINE and kind in ('op','say','new','reply','words','heard'):
            with open(TIMELINE, 'a') as out:
                out.write(json.dumps(dict(at=time.time(), event=kind, sid=S['sid'], **kw),ensure_ascii=False)+'\n')
        with open(os.path.join(SESS, S['sid'] + '.jsonl'), 'a', encoding='utf-8') as f:
            f.write(line)
    except OSError as exc:
        print('Could not write the replay log:', exc, flush=True)
    if kind in ('op', 'say'):
        checkpoint()


# ---------- the board, as far as the server needs to know it (ids, kinds, a few words of each): for checking operations and for telling a scribe what is up

def clip(v, n):
    return re.sub(r'\s+', ' ', str(v)).strip()[:n]


def win_of(w):
    """A picture's window in the listing; for a crop, one plain line on which frame its coordinates are in (two artists read a crop's px and fractions two different ways)."""
    w = dict(w or {})
    if w.get('shows'):
        x, y, cw, ch = w['shows']
        w['coords'] = 'px, spots, "at" and an overlay\'s viewBox are all in the WHOLE page (%dx%d), not the crop: the crop shows page fractions x %.2f-%.2f, y %.2f-%.2f, so a point at u,v of what is shown is [%.2f+u*%.2f, %.2f+v*%.2f]' % (w['px'][0], w['px'][1], x, x + cw, y, y + ch, x, cw, y, ch)
    return w


def no_room(notes):
    """Several "A and B overlap" notes about one thing are one fact: that thing has no clear room on this board. Said once, with the ways out."""
    pairs = [m.groups() for m in (re.match(r'(\S+) and (\S+) overlap:', z) for z in notes) if m]
    count = {}
    for x, y in pairs:
        count[x] = count.get(x, 0) + 1; count[y] = count.get(y, 0) + 1
    big = [i for i, n in sorted(count.items(), key=lambda c: -c[1]) if n >= 3][:1]
    if not big:
        return notes
    rest = [z for z in notes if not any(big[0] in g for g in [m.groups() for m in [re.match(r'(\S+) and (\S+) overlap:', z)] if m])]
    return ['%s has no clear room on this board and lies across %d other things. It could have a board of its own ({"op":"slide"}, and this one comes back with "show"), or room made for it first (wipe with "keep", tuck, shrink or erase what has served)' % (big[0], count[big[0]])] + rest


def note_owner(z):
    """The hand that put up the thing a page note is about ("in a-heart ...", "t4 went to ..."), or '' when it cannot be told."""
    m = re.match(r'(?:in )?([A-Za-z0-9_\-]+)', z or '')
    return TOUCH.get(m.group(1), ('', 0))[0] if m else ''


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
            full, amb = resolve(sl, to, by)
            p = (S['page'].get('where') or {}).get((full or '').partition('.')[0])
            if not p:
                return None, 'view: ' + (amb or 'no region or thing called "%s" (regions are named home, below, right, below right, right 2 ...; or "go": "down" with "by": 0.5 for half a board)' % clip(to, 24))
            new = [round(p[0] - 80), round(p[1] - 45)] if o.get('centre') or o.get('center') else [int(p[0] // 160) * 160, int(p[1] // 90) * 90]
        else:
            return None, 'view needs "go" (down, up, left, right, with "by" for part of a board) or "to" (a region, a thing, "home" or "all")'
        if not o.get('sure'):     # a view move answered with what has just happened rather than obeyed blindly: the board does not bounce between regions
            vl, now_ = sl.get('vlog') or [], time.time()
            who_ = lambda n2: 'the artist' if S['agents'].get(n2, {}).get('role') == 'aide' else 'the scribe'
            here_ = region_name(*(sl.get('region') or region_of(o0))) + (' (its heading: "%s")' % clip(sl['title'], 30) if sl.get('title') else '')
            oth = next((v for v in reversed(vl) if v[1] != by and now_ - v[0] < 8), None)
            own = next((v for v in reversed(vl) if v[1] == by and now_ - v[0] < 15), None)
            if oth:
                return None, 'view held: %s %s %d s ago, so the room has only just arrived there. The room sees %s, and what you send now lands there. If you still mean to move it, send the view again with "sure": true' % (
                    who_(oth[1]), 'turned to a new board' + (' ("%s")' % clip(sl['title'], 30) if sl.get('title') else '') if oth[4] == 'slide' else 'moved the view to ' + region_name(*region_of(oth[3])), now_ - oth[0], here_)
            if own and oth is None and own[2] is not None and region_of(new) == region_of(own[2]) and region_of(new) != region_of(o0):
                return None, 'view held: you moved the view from %s to here %d s ago, and going straight back makes the board jump. The room sees %s; what you send now lands here. "sure": true goes back anyway' % (region_name(*region_of(own[2])), now_ - own[0], here_)
        far = away(sl)
        fresh = [i for i in sl['order'] if i not in far and i != 'board' and TOUCH.get(i, ('', 0))[0] not in (by, '', 'server') and time.time() - TOUCH[i][1] < SPARE_S]
        # a move of the view is never refused: it is how a topic turn is made, and the other hand has nearly always just written. Its writing of the last few seconds
        # comes along to the same place on the screen; its older or larger fresh work stays where it is, and its hand is told where, with the move that brings a thing along
        ride = [i for i in fresh if sl['things'][i].get('kind') in ('text', 'point', 'big', 'formula', 'quote', 'cite') and time.time() - TOUCH[i][1] < 12 and i != (sl.get('lead') or {}).get('id') and time.time() - sl['things'][i].get('rode', 0) > 30]     # a line rides once: carried back and forth it would be written and rubbed out each time
        left = [i for i in fresh if i not in ride]
        for i in ride:
            sl['things'][i]['rode'] = time.time()
            wh_ = S['page'].get('where') or {}
            if i in wh_:      # where it now is, before the page next says so
                wh_[i] = [wh_[i][0] + new[0] - o0[0], wh_[i][1] + new[1] - o0[1]]
        sl.setdefault('vlog', []).append((time.time(), by, list(o0), list(new), 'view'))
        sl['vlog'] = sl['vlog'][-8:]
        sl['wide'] = False
        a = sl.get('region') or region_of(o0)
        b = region_of(new, a)
        sl['region'] = b
        out = {'op': 'view', 'to': new, 'dur': dur, **({'ride': ride} if ride else {})}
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
                mine_r = [i for i in ride if TOUCH.get(i, ('', 0))[0] == n2]
                wh2, inb = S['page'].get('where') or {}, lambda p, v: v[0] - 2 <= p[0] < v[0] + 158 and v[1] - 2 <= p[1] < v[1] + 88
                mine_l = [i for i in sl['order'] if i != 'board' and i not in ride and TOUCH.get(i, ('', 0))[0] == n2 and i in wh2 and inb(wh2[i], o0) and not inb(wh2[i], new)][-8:] or [i for i in left if TOUCH.get(i, ('', 0))[0] == n2]     # all of its lines the move left out of view, not only the newest
                a2['view_moved'] = '%s moved the view to %s%s. What you sent before seeing this still lands where you meant it; what you send now goes into the new view%s%s' % (
                    'the artist' if S['agents'].get(by, {}).get('role') == 'aide' else 'the scribe', region_name(*b) if new == [b[0] * 160, b[1] * 90] else 'part way, [%d, %d] from home' % tuple(new),
                    ' (its heading: "%s")' % sl['title'] if sl['title'] else '',
                    '. Your just-written %s came along, at the same place on the screen' % ', '.join(mine_r) if mine_r else '',
                    '. Your %s stayed behind in %s; {"op":"move","id":"%s","at":"top left"} brings one into this view, or let it stay where it was said' % (', '.join(mine_l), region_name(*a), mine_l[-1]) if mine_l else '')
        return out, None
    if k == 'labels':     # a drawing's labels laid out afresh: clear of each other and of the lines, with leaders where they had to go far
        full, amb = resolve(sl, o.get('id') or o.get('in'), by)
        if not full:
            return None, 'labels: ' + (amb or 'nothing called "%s" on this board' % clip(o.get('id'), 24))
        return {'op': 'labels', 'id': full.partition('.')[0]}, None
    if k == 'shed' and o.get('in'):     # inside one drawing: its later overlays (named parts, and unnamed labels and strokes) that have stood their time fade out; the first drawing stays
        full, amb = resolve(sl, o['in'], by)
        d = (full or '').partition('.')[0]
        if d not in sl['things']:
            return None, 'shed: ' + (amb or 'no drawing called "%s" on this board' % clip(o['in'], 24))
        who = TOUCH.get(d, ('', 0))[0]
        if who not in (by, '', 'server') and not o.get('sure'):
            return None, 'shed: %s is the other hand\'s drawing; send it again with "sure": true if you mean it' % d
        try:
            older = float(o.get('older', 60))
        except Exception:
            older = 60.0
        keep = {str(x).rpartition('.')[2] for x in (o.get('keep') or [])}
        th, ref, now = sl['things'][d], sl.get('ref', {}), time.time()
        parts = [p for p, (t0, later) in (th.get('pt') or {}).items() if later and p in th.get('shapes', []) and p not in keep and now - max(t0, ref.get(d + '.' + p, 0)) >= older]
        core = lambda x: re.sub(r'^(lbl|lab|l)[-_]?|[-_]?(lbl|lab|label)$', '', x) or x
        pair = lambda x, y: x != y and (core(x) != x or core(y) != y) and len(core(x)) >= 2 and len(core(y)) >= 2 and (core(x).startswith(core(y)) or core(y).startswith(core(x)))
        split = {p for p in parts for q in th.get('shapes', []) if q not in parts and pair(p, q)}
        parts = [p for p in parts if p not in split]     # a label and the thing it names go together: if one stays, so does the other
        for p in parts:
            th['shapes'].remove(p)
            th['pt'].pop(p, None)
        if split:
            S['agents'].get(by, {}).setdefault('done', []).append('shed in %s: kept %s with what they name or label; name both to take them' % (d, ', '.join(sorted(split))))
        if not parts:
            ages = [now - max(t0, ref.get(d + '.' + p, 0)) for p, (t0, later) in (th.get('pt') or {}).items() if later and p in th.get('shapes', []) and p not in keep]
            if ages:
                S['agents'].get(by, {}).setdefault('done', []).append('shed in %s: its oldest named overlay has stood %ds since last referred to; "older":%d would take it' % (d, max(ages), max(5, int(max(ages)) - 2)))
        S['agents'].get(by, {}).setdefault('done', []).append('shed in %s: %s, and its unnamed overlays older than %ds' % (d, 'faded ' + ', '.join(parts) if parts else 'no named parts old enough', older))
        return {'op': 'shed', 'in': d, 'older': older, 'keep': sorted(keep), 'parts': parts}, None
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
            mine = [time.time() - TOUCH[i][1] for i in sl['order'] if i != 'board' and i not in keep and i not in far and TOUCH.get(i, ('', 0))[0] == by and not sl['things'][i].get('in') and (every or sl['things'][i].get('kind') not in PICTURES)]
            return None, 'shed: nothing of yours older than %ds%s%s' % (older, ', not kept' if keep else '', ('; your oldest writing here has stood %ds, so {"op":"shed","older":%d} would take it' % (max(mine), max(5, int(max(mine)) - 2))) if mine else '; nothing of yours stands here but pictures ("all": true takes those too)')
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
    if isinstance(o.get('svg'), str) and k in ('add', 'draw', 'swap'):      # every word written in a drawing can be named, moved or rubbed out alone
        def _nm(m):
            S['nid'] += 1
            return "<text id='w%d'" % S['nid']
        o['svg'] = re.sub(r'<text(?![^>]*\bid=)', _nm, o['svg'])
        def _top(svg):     # every shape standing by itself at the top of a drawing (not inside a group) gets a name, so it can be rubbed out alone
            out, depth, pos = [], 0, 0
            for m in re.finditer(r'<(/?)([\w:-]+)([^>]*?)(/?)>', svg):
                out.append(svg[pos:m.start()]); pos = m.end()
                close, tag, attrs, selfc = m.groups()
                t = m.group(0)
                if close:
                    depth -= 1
                else:
                    if depth == 1 and tag in ('path', 'line', 'polyline', 'polygon', 'circle', 'ellipse', 'rect') and not re.search(r'\bid=', attrs):
                        S['nid'] += 1
                        t = "<%s id='o%d'%s%s>" % (tag, S['nid'], attrs, selfc)
                    if not selfc:
                        depth += 1
                out.append(t)
            return ''.join(out) + svg[pos:]
        o['svg'] = _top(o['svg'])
        if k == 'draw' and not o.get('grow'):     # a later layer's unnamed groups and beads get names too, so that an overlay can be rubbed out by itself
            def _ng(m):
                S['nid'] += 1
                return "<%s id='o%d'" % (m.group(1), S['nid'])
            o['svg'] = re.sub(r'<(g|circle|path|ellipse|rect)\b([^>]*)>', lambda m: m.group(0) if re.search(r'\bid=', m.group(2)) or (m.group(1) != 'g' and not re.search(r'\b(data-along|in)=', m.group(2))) else _ng(m) + m.group(2) + '>', o['svg'])
    if isinstance(o.get('shapes'), list):
        for sh in o['shapes']:
            if isinstance(sh, dict) and not sh.get('id') and isinstance(sh.get('s'), str) and sh['s']:      # every shape, a stray arrow or line included, can be named and so rubbed out alone
                S['nid'] += 1
                sh['id'] = '%s%d' % ({'person': 'fig', 'figure': 'fig', 'text': 'w', 'label': 'w', 'big': 'w'}.get(sh['s'], re.sub(r'[^a-z]', '', sh['s'].lower())[:4] or 'sh'), S['nid'])
    if k == 'add' or k == 'ask':
        if k == 'ask':
            o['kind'] = 'wait'
            o['want'] = clip(o.get('want', ''), 300)
        if o.get('kind') not in KINDS:
            if o.get('kind') in ('bubble', 'balloon', 'person', 'figure', 'doodle', 'arrow', 'line', 'curve', 'plot', 'ecg'):
                return None, '"%s" is a shape, not a kind: {"op":"draw","shapes":[{"s":"%s","p":[x,y,...]%s}]} draws it straight on the board, or put it in a sketch\'s "shapes"' % (o['kind'], 'bubble' if o['kind'] == 'balloon' else o['kind'], ',"t":"..."' if o['kind'] in ('bubble', 'balloon') else '')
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
        lab_ = (re.search(r' \(its label "(.*)"\)$', str(same or '')) or [None, ''])[1]
        if same and lab_ and TOUCH.get(str(same).split(' ')[0], ('', 0))[0] not in (by, '', 'server') and o.get('kind') in ('text', 'big') and dupable(o.get('text')) and dupable(lab_) and not o.get('in') and (not (headsize(o) or o.get('kind') == 'big') or norm_w(o.get('text')) == norm_w(lab_)):     # a large line or a big number is a heading unless it is the label word for word (bar case and punctuation)     # the other hand's drawing already labels it (a heading is not a label: it stays): the page keeps that one and does not write the line twice
            return None, 'not written: %s already says "%s" in the other hand\'s drawing, and the page keeps that one. Point at it (mark) if the room should look there' % (str(same).split(' ')[0], clip(o.get('text'), 40))
        sl['things'][o['id']] = dict(kind=o['kind'], text=words_of(o), **({'in': o['in']} if o.get('in') else {}), **({'size': o['size']} if o.get('size') in ('large', 'huge') or (isinstance(o.get('size'), (int, float)) and o['size'] >= 1.3) else {}))
        sl['order'].append(o['id'])
        TOUCH[o['id']] = (by, time.time())
        if same:
            own = TOUCH.get(str(same).split(' ')[0], ('', 0))[0] == by
            return o, ('you already have this line: ' if own else '') + '"%s" says the same as %s, which is already up: erase one, or point at the first (mark, link) instead of writing it twice' % (o['id'], same if ' ' in str(same) else '"%s"' % same)
        parts = [clip(sh['id'], 24) for sh in (o.get('shapes') or []) if isinstance(sh, dict) and sh.get('id')]
        if parts:
            sl['things'][o['id']]['shapes'] = parts   # the named parts of a sketch can be marked, erased and pointed at by either hand
        svg_parts(o, sl['things'][o['id']])
        if o.get('kind') in ('art', 'sketch'):
            bow_out(sl, o, by)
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
            full, amb = resolve(sl, q.get('id') if isinstance(q, dict) else '', by)
            if full and '.' in full:
                got.append(dict(q, id=full))
            else:
                miss.append(amb or 'no part called "%s"' % clip(q.get('id') if isinstance(q, dict) else q, 24))
        o['parts'] = got
        return (o if got else None), ('; '.join(miss) or None)
    if k == 'mark' and isinstance(o.get('on'), list):     # one ring or box round several things or board strokes together
        got, miss = [], []
        for q in o['on'][:12]:
            full, amb = resolve(sl, q, by)
            (got.append(full) if full else miss.append(amb or 'nothing called "%s"' % clip(q, 24)))
        if not got:
            return None, 'mark: ' + '; '.join(miss)
        o['on'] = got
        for g in got:
            sl.setdefault('ref', {})[g] = time.time()
        return o, ('; '.join(miss) or None)
    if k == 'lead' and isinstance(o.get('id'), list):     # two or three pictures laid out side by side, once
        got = [resolve(sl, q, by)[0] for q in o['id'][:3]]
        got = [g for g in got if g and '.' not in g]
        if len(got) < 1:
            return None, 'lead: nothing called %s on this board' % ', '.join(map(str, o['id'][:3]))
        o['id'] = got
        for g in got:
            sl.setdefault('ref', {})[g] = time.time()
            if g in sl['things']:
                sl['things'][g].pop('tucked', None)
                sl['things'][g]['pinned'] = True
        sl['lead'] = {'id': got[0], 'by': by}
        return o, None
    if k == 'fade':     # a layer comes and goes: things or parts fade to "to" (0 to 1) over "dur" s, and come back after "for" s if given
        ids, ok = (o.get('ids') if isinstance(o.get('ids'), list) else [o.get('id')]), []
        for i in ids[:24]:
            full, amb = resolve(sl, i, by)
            if full: ok.append(full)
        if not ok:
            return None, 'fade: nothing called %s on this board' % ', '.join(map(str, ids[:6]))
        num = lambda v, d, lo, hi: max(lo, min(hi, float(v))) if isinstance(v, (int, float)) else d
        return {'op': 'fade', 'ids': ok, 'to': num(o.get('to'), 0.0, 0, 1), 'dur': num(o.get('dur'), .6, .1, 4), 'for': num(o.get('for'), 0, 0, 120)}, None
    if k in ('edit', 'fill', 'draw', 'move', 'mark', 'unmark', 'focus', 'lead', 'calm'):
        key = 'id' if o.get('id') else ('on' if o.get('on') else 'in')
        tid = o.get(key)
        if k == 'focus' and not tid:
            return o, None
        full, amb = resolve(sl, tid, by)
        if amb:
            return None, k + ': ' + amb
        if k == 'move' and full:
            ok, spare = guarded(sl, [full], by, o.get('sure'))
            if spare:
                return None, spare
        if not full:
            return None, 'nothing called "%s" on this board (it has: %s)%s' % (clip(tid, 24), ', '.join(sl['order'][-14:]) or 'nothing yet', where_else(tid))
        o[key] = tid = full
        if '.' not in full and k == 'edit' and isinstance(o.get('text'), str) and (sl['things'].get(full) or {}).get('kind') in ('text', 'point', 'big'):     # a line reworded to say just what the other hand's drawing already labels: not done twice
            nw = norm_w(o['text'])
            for i2, th2 in sl['things'].items():
                if i2 != full and TOUCH.get(i2, ('', 0))[0] not in (by, '', 'server') and dupable(o['text']) and any(norm_w(l2) == nw for l2 in th2.get('labels', [])):
                    return None, 'not reworded: %s already labels "%s" in the other hand\'s drawing, and the page keeps that one; mark it if the room should look there' % (i2, clip(o['text'], 40))
        if '.' in full and k == 'edit' and isinstance(o.get('text'), str):     # a reworded label is listed as it now reads
            pa, _, pb = full.partition('.')
            lm = sl['things'].get(pa, {}).get('labmap')
            if lm is not None:
                tk = pb if pb in lm else next((c for c in sl['things'][pa].get('kids', {}).get(pb, []) if c in lm), pb)
                lm[tk] = clip(o['text'], 24)
                sl['things'][pa]['labels'] = list(dict.fromkeys(lm.values()))[-12:]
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
            o['guard'] = [i for i in others if i not in guarded(sl, others, by, False)[0] and sl['things'][i].get('kind') in PICTURES]   # what the lead must land clear of rather than across: the other hand's fresh pictures and its lead picture. Loose writing steps aside for a picture that leads (a returning heart came back at less than half its size between two guarded notes)
            sl['lead'] = {'id': tid, 'by': by}
        if th is not None and (k == 'lead' or (k == 'move' and (o.get('w') or o.get('size') or o.get('at')))):
            th.pop('tucked', None)
            th.pop('shelved_by', None)
            th['pinned'] = True
        if th is not None and k in ('draw', 'edit', 'fill'):
            svg_parts(o, th)
            if k in ('draw', 'fill'):
                bow_out(sl, dict(o, id=tid), by)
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
        ids = [resolve(sl, i, by)[0] or i for i in ids]
        kept = [i for i in ids if i in sl.get('kept', {}) and time.time() - sl['kept'][i][0] < 20 and not o.get('sure')]
        if kept:     # both hands tidying the same duplicate at once: the page already chose, so the kept one stays
            ids = [i for i in ids if i not in kept]
            S['agents'].get(by, {}).setdefault('done', []).append('kept %s: the page already took the other hand\'s line (%s) away and kept your label, so both are not lost; "sure": true rubs it out anyway' % (', '.join(kept), ', '.join(sl['kept'][i][1] for i in kept)))
            if not ids:
                return None, None
        ids, spare = guarded(sl, ids, by, o.get('sure'))
        if not ids:
            return None, spare
        o.pop('id', None)
        o['ids'] = ids
        miss = [i for i in ids if not has(sl, i) and i not in sl.get('links', {})]     # an arrow is rubbed out by its id like anything else
        for i in ids:
            sl.get('links', {}).pop(i, None)
        for i in ids:
            pa, _, pb = str(i).partition('.')
            if pb and pa in sl['things'] and pb in sl['things'][pa].get('shapes', []):
                sl['things'][pa]['shapes'].remove(pb)       # a rubbed-out part is no longer listed, nor the named parts inside it
                todo, kd = list(sl['things'][pa].get('kids', {}).pop(pb, [])), sl['things'][pa].get('kids', {})
                lm = sl['things'][pa].get('labmap')
                if lm is not None:
                    for c in [pb] + todo:
                        lm.pop(c, None)
                    sl['things'][pa]['labels'] = list(dict.fromkeys(lm.values()))[-12:]
                while todo:
                    c = todo.pop()
                    todo += kd.pop(c, [])
                    if c in sl['things'][pa]['shapes']:
                        sl['things'][pa]['shapes'].remove(c)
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
            full, amb = resolve(sl, o.get(end), by)
            if not full:
                return None, 'link: ' + (amb or 'nothing called "%s" on this board%s' % (clip(o.get(end), 24), where_else(o.get(end))))
            o[end] = full
            sl.setdefault('ref', {})[full.partition('.')[0]] = time.time()
        if not o.get('id'):     # every arrow has a name, so it can be rubbed out by itself
            S['nid'] += 1
            o['id'] = 'ln%d' % S['nid']
        sl.setdefault('links', {})[o['id']] = [o['from'], o['to']]
        S['agents'].get(by, {}).setdefault('done', []).append('link %s -> %s is "%s" (erase it by that id)' % (o['from'], o['to'], o['id']))
        return o, None
    if k == 'camera':
        if isinstance(o.get('to'), str):
            full, amb = resolve(sl, o['to'], by)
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
        svg_parts(o, sl['things'][tid])     # the new drawing's named parts and labels, as for an add
        TOUCH[tid] = (by, time.time())
        S['asks'].pop(tid, None)
        return o, None
    if k == 'wipe':
        keep = [i for i in (o.get('keep') or []) if i in sl['things']] + sorted(away(sl))    # the cloth goes over the view: the canvas's other regions are left as they are
        drop = set(o.get('drop') or [])
        # A move pins the object in the shared-board protocol. With one GPT
        # author, honor an explicit wipe keep-list for that author's own ink.
        # Without a keep-list preserve the native shelf and hand-off behavior.
        author = S['agents'].get(by, {})
        if isinstance(o.get('keep'), list) and author.get('bridge') and author.get('role') == 'author':
            drop.update(i for i in sl['things'] if i not in keep and TOUCH.get(i, ('', 0))[0] == by)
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
        old = sl
        nu = (S.get('next_up') or {})
        held = nu.get('by') and nu['by'] != by and time.time() - nu.get('t', 0) < 45
        begun = {f['op'].get('id') for f in S['feed'][-80:] if f.get('by') not in (by, None) and f['op'].get('op') in ('add', 'swap') and time.time() - S['t0'] - f['t'] < 8}     # put up in the last seconds: a picture still being drawn
        carry = [i for i in old['order'] if i in begun and i in old['things'] and old['things'][i].get('kind') in PICTURES and not old['things'][i].get('tucked')]
        S['slides'].append(new_slide(len(S['slides']) + 1))
        S['cur'] = len(S['slides']) - 1
        headed(S['slides'][S['cur']], o.get('title', ''), by)
        S['slides'][S['cur']]['vlog'] = [(time.time(), by, None, [0, 0], 'slide')]
        if carry or held:     # the other hand is in the middle of a picture: it comes along to the new board, and the room it held holds there, rather than being stranded on the old one
            ns = S['slides'][S['cur']]
            for i in carry:
                ns['things'][i] = old['things'].pop(i)
                old['order'].remove(i)
                ns['order'].append(i)
            o['carry'] = carry
            for nm, ag in S['agents'].items():
                if nm != by and ag.get('role') == 'aide' or (nm != by and nm == nu.get('by')):
                    ag.setdefault('done', []).append('the other hand turned to a new board%s while you were drawing; %s came with it%s. What you send now goes on this board' % (
                        (' ("%s")' % clip(o.get('title'), 40)) if o.get('title') else '', ', '.join(carry) if carry else 'nothing of yours was up yet, but', ' and the room you held is held here' if held else ''))
                    ag['saw_slide'] = (ns['n'], ns['gen'])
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
        if by != 'server':
            S['look_chosen'] = True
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


STOP = set('a an the of to in on and or for is are be it its this that with as at by from per vs'.split())


def norm_w(t):
    """Words as a near-duplicate is judged: case, punctuation and a leading article do not count."""
    return re.sub(r'^(the|a|an) ', '', re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9$% ]', ' ', str(t).lower())).strip())


def dupable(t):
    """Words with enough in them to be a duplicate of something: never empty, punctuation, one character, or one short common word."""
    w = norm_w(t)
    a = re.sub(r'[^a-z0-9]', '', w)
    if len(a) < 2 or (' ' not in w and len(a) < 4 and not re.search(r'\d', a)):
        return False
    return True


def headsize(th):
    return str(th.get('size')) in ('large', 'huge') or (isinstance(th.get('size'), (int, float)) and th['size'] >= 1.3)


def says_same(line, label):
    """A free-standing line and a label in a drawing say the same thing: the same words, one inside the other, or the same figure with most of the line's other words."""
    w = re.sub(r'[^a-z0-9 ]', '', str(line).lower()).strip()
    lw = re.sub(r'[^a-z0-9 ]', '', str(label).lower()).strip()
    if not w or not lw:
        return False
    if len(lw) >= 6 and len(w) >= 6 and (w == lw or (lw in w and len(lw) >= .6 * len(w)) or (w in lw and len(w) >= .6 * len(lw))):
        return True
    tok = lambda t: [x for x in re.findall(r'[a-z0-9]+', re.sub(r'(?<=\d),(?=\d{3})', '', t.lower())) if x not in STOP]
    a, b = tok(str(line)), set(tok(str(label)))
    figs = [x for x in a if re.search(r'\d', x)]
    return bool(figs) and all(f in b for f in figs) and sum(x in b for x in a) >= .6 * len(a)


def same_words(sl, o):
    """The id of a thing already up that says just what this new one says (a scribe after a wipe writes a kept line again)."""
    if o.get('kind') not in ('text', 'point', 'big', 'formula', 'quote') or not o.get('text'):
        return None
    w = re.sub(r'[^a-z0-9 ]', '', str(o['text']).lower()).strip()
    if len(w) < 6 and not re.search(r'\d', w):
        return None
    for i, th in sl['things'].items():
        if len(w) >= 6 and th.get('kind') in ('text', 'point', 'big', 'formula', 'quote') and re.sub(r'[^a-z0-9 ]', '', str(th.get('text', '')).split(' | ')[0].lower()).strip() == w:
            return i
    for i, th in sl['things'].items():      # a label inside a drawing already says it
        for lab in th.get('labels', []):
            if says_same(o['text'], lab):
                return '%s (its label "%s")' % (i, clip(lab, 24))
    return None


def bow_out(sl, o, by):
    """A drawing has just brought a label that says what the other hand wrote as a free-standing line in the last 40 s: the line fades, its hand is told why."""
    gone, now, far = [], time.time(), away(sl)
    for lab in labels_of(o):
        for i in list(sl['order']):
            th = sl['things'].get(i) or {}
            who, t = TOUCH.get(i, ('', 0))
            if i in gone or i in far or th.get('in') or th.get('kind') not in ('text', 'big') or who in (by, '', 'server') or now - t > 40:     # a point, step or other structure is never taken by the catcher
                continue
            ln = str(th.get('text', '')).split(' | ')[0]
            if not dupable(ln) or not dupable(lab):
                continue
            if (headsize(th) or th.get('kind') == 'big') and norm_w(ln) != norm_w(lab):     # a heading or a big number is not a duplicate label unless it says the label word for word
                continue
            if says_same(ln, lab) or norm_w(ln) == norm_w(lab):
                gone.append(i)
                pid = next((m.group(1) for m in re.finditer(r"""<text\b[^>]*?\bid=['\"]([\w.-]{1,24})['\"][^>]*>(.*?)</text>""", str(o.get('svg') or ''), re.S) if clip(re.sub(r'<[^>]*>', '', m.group(2)), 24) == lab), None) or next((clip(sh['id'], 24) for sh in (o.get('shapes') or []) if isinstance(sh, dict) and sh.get('id') and clip(str(sh.get('t', '')), 24) == lab), None)
                if pid:
                    sl.setdefault('kept', {})['%s.%s' % (o.get('id'), pid)] = (now, i)     # the label the page kept: its own hand rubbing it out a moment later would leave the room with neither
                e, _ = tidy({'op': 'erase', 'ids': [i], 'sure': True}, 'server')
                if e:
                    push(e, 'server')
                if who in S['agents']:
                    g = S['agents'][who].setdefault('gone', [])
                    if i in g:
                        g.remove(i)
                    g.append('%s (the drawing %s now labels it "%s", so your line bowed out)' % (i, o.get('id'), clip(lab, 24)))
                S['agents'].get(by, {}).setdefault('done', []).append('your label "%s" in %s is the one kept; the other hand\'s line %s saying the same has gone, so leave yours' % (clip(lab, 24), o.get('id'), i))
    return gone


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
        for p, (t0, later) in (th.get('pt') or {}).items():      # the labels and marks laid over one's own drawing, each on its own
            if later and p in th.get('shapes', []):
                out.append((i + '.' + p, now - max(t0, ref.get(i + '.' + p, 0))))
    return sorted([q for q in out if q[1] > 90], key=lambda q: -q[1])[:4]


AUTO = re.compile(r'^(w|fig|[a-z]{1,4})\d+$')


def parts_for(i, v, who, th=None):
    """a thing's named parts: the names the hands gave all, and the names the server gave (w12, fig13, arro14) only on the asker's own things of the last minute, where it may want to erase a stray one.
    The parts of the first drawing are always listed, whatever has been laid over it since; then the latest of the rest. The listing stays the same from one turn to the next unless a part is drawn or rubbed out"""
    own = not who or (TOUCH.get(i, ('', 0))[0] == who and time.time() - TOUCH[i][1] < 60)
    ps = [p for p in v if own or not AUTO.match(p)]
    pt = (th or {}).get('pt') or {}
    base = [p for p in ps if not (pt.get(p) or [0, 0])[1]][:24]
    rest = [p for p in ps if p not in base]
    if not who:     # asked for the whole board ("board" on turn.sh): every part
        return ps
    keep = set(base + rest[-max(8, 32 - len(base)):])
    out = [p for p in ps if p in keep]
    if len(out) < len(ps):     # a cut listing says so: parts left out of it are still on the board
        out.append('... and %d more parts, still drawn (turn.sh NAME ROLE board lists them all)' % (len(ps) - len(out)))
    return out


def expire_notes():
    """Remove only the objects that actually went up with a finite lifetime."""
    if not S.get('lives'):
        return
    now, pending = time.time(), []
    for until, i, thing in S['lives']:
        if now < until:
            pending.append((until, i, thing))
            continue
        for sl in S['slides']:
            if sl['things'].get(i) is thing:
                del sl['things'][i]
                if i in sl['order']:
                    sl['order'].remove(i)
                break
    S['lives'] = pending


def listing(who=None):
    """What is on the board, short enough to hand over every time it is asked for."""
    sl = S['slides'][S['cur']]
    boxes, far, wins = S['page'].get('boxes') or {}, away(sl), S['page'].get('wins') or {}
    return {'board': sl['n'], 'of': len(S['slides']), 'title': sl['title'],
            'look': (S.get('look') or {}).get('name') if S.get('look_chosen') or S.get('look_open') else 'none chosen yet: a plain neutral surface',
            'things': [dict(id=i, **{('parts' if k == 'shapes' else k): (parts_for(i, v, who, sl['things'][i]) if k == 'shapes' else v) for k, v in sl['things'][i].items() if v and k not in ('pt', 'kids', 'overlays', 'labmap', 'kids_was', 'labfree', 'pinned', '_scene')}, **({'box': boxes[i]} if i in boxes else {}), **win_of(wins.get(i))) for i in sl['order'] if i in sl['things'] and i not in far],
            **({'view': view_note(sl)} if view_note(sl) else {}),
            'free_room': S['page'].get('free') or [],
            'earlier_slides': [dict({'n': s['n'], 'title': s['title']}, **({'stood_s': S['stood'][s['n']]} if s['n'] in S.get('stood', {}) else {})) for s in S['slides'] if s is not sl][-8:]}


def recent_ink():
    """Short factual history for the author. The feed clocks ink, not finished animations."""
    now = time.time() - S['t0']
    result = []
    for event in reversed(S['feed'][-32:]):
        age = max(0, now - event['t'])
        if age > 12 or len(result) == 5:
            break
        op = event['op']
        kind = op.get('op')
        if kind in ('show', 'slide', 'wipe', 'clear'):
            break
        if kind not in ('add', 'edit', 'swap', 'title', 'draw', 'link', 'move',
                        'mark', 'unmark', 'fade', 'camera', 'focus', 'erase'):
            continue
        item = {'ago_s': round(age, 1), 'op': kind}
        for key in ('id', 'ids', 'on', 'from', 'to', 'how', 'life', 'for', 'secs', 'motion', 'dur', 'times'):
            if key in op and (key != 'to' or kind in ('camera', 'link')):
                v = op[key]
                item[key] = v[:4] if isinstance(v, list) else v
        result.append(item)
    return result[::-1]


def push(op, by):
    """Puts one operation into the feed the page reads."""
    if isinstance(op, dict) and op.get('op') in ('slide', 'show', 'wipe'):
        was = S.get('board_since') or (S['t0'], 0)     # how long the board being left stood (all its visits together), a fact the author can weigh its own pace by
        left = S.get('board_n', S['slides'][0]['n'])
        stood = S.setdefault('stood', {})
        stood[left] = stood.get(left, 0) + int(time.time() - max(was[0], S['t0']))
        S['board_n'] = S['slides'][S['cur']]['n']
        S['board_since'] = (time.time(), S.get('heard_words', 0))
        S.pop('view_clock', None)
    # These are observations for the hand. No action waits on them.
    if isinstance(op, dict):
        kind = op.get('op')
        clock = S.setdefault('view_clock', {})
        # In the status panel, time a direct request from its first recognized
        # address to the next author mark. The server's dots and erases don't count.
        address = S.get('addr') or {}
        if (address.get('source') and S['agents'].get(by, {}).get('role') == 'author'
                and kind in ('add', 'draw', 'fill', 'edit', 'swap', 'title', 'link', 'show')):
            # A response can be a drawing alone. Retire the waiting ink
            # on the first visible answer, just as for a spoken reply.
            if 'tom-hears' in S['slides'][S['cur']]['things']:
                erase = {'op': 'erase', 'ids': ['tom-hears']}
                tidy(erase, 'server')
                push(erase, 'server')
            source = address.pop('source')
            S.setdefault('next_mark_s', {})[source] = round(max(0, time.time() - address['t']), 2)
        if (kind in ('add','fill','swap','link','draw','title','show') or op.get('title') or
                (kind == 'wipe' and (op.get('keep') or op.get('stay')))):
            clock.setdefault('first_ink_ago_s', time.time())
        if (kind in ('title','slide','add','fill','edit','swap','link','wipe') and
                any(op.get(key) for key in ('title','label','text','caption','items'))):
            clock['writing_ago_s'] = time.time()
    if isinstance(op, dict) and op.get('op') == 'add' and op.get('life'):
        # Only accepted, named operations get a timer. A turn can change
        # slides, and names may be reused during the exit animation.
        life = cnum(op['life'], 0, 0, 120)
        i = op.get('id')
        thing = S['slides'][S['cur']]['things'].get(i)
        if life and thing is not None:
            exit_s = 1.65 if op.get('leave') == 'sink' else 0 if op.get('leave') == 'rub' else .95
            S.setdefault('lives', []).append((time.time() + max(life, 1) + exit_s, i, thing))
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


def picture(query, skip=0, where='', choices=1):
    UA = {'User-Agent': 'live-slides-reference/1.0'}

    def get(url, cap=4000000):
        if urlparse(url).scheme != 'https' or not re.search(r'(^|\.)(wikipedia|wikimedia)\.org$', urlparse(url).hostname or ''):
            raise ValueError('not a Wikimedia address')
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=6) as r:
            b = r.read(cap + 1)
        if len(b) > cap:
            raise ValueError('too large')
        return b
    if where == 'commons':      # any picture on Wikimedia Commons (photographs, diagrams, maps, engravings, scans), not only an article's lead picture
        d = json.loads(get('https://commons.wikimedia.org/w/api.php?format=json&action=query&' + urllib.parse.urlencode({'generator': 'search', 'gsrnamespace': 6, 'gsrsearch': query, 'gsrlimit': 12, 'prop': 'imageinfo', 'iiprop': 'url|extmetadata|mime', 'iiurlwidth': 900, 'iiextmetadatafilter': 'Artist|LicenseShortName|ImageDescription'})))
        pages = sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda q: q.get('index', 99))
        pages = [q for q in pages if ((q.get('imageinfo') or [{}])[0].get('thumburl') or '') and (q['imageinfo'][0].get('mime') or '').split('/')[-1] in ('jpeg', 'png', 'svg+xml', 'gif', 'tiff', 'webp')]
        if not pages:
            return None
        def fetch(q):
            import html
            ii = q['imageinfo'][0]; em = ii.get('extmetadata') or {}
            def tx(k, n=None):
                body = (em.get(k) or {}).get('value', '')
                return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', body)).split())[:n]
            b = get(ii['thumburl'])
            ext = 'jpg' if b[:2] == b'\xff\xd8' else 'png' if b[:8] == b'\x89PNG\r\n\x1a\n' else None
            if not ext:
                return None
            os.makedirs(PICS, exist_ok=True)
            name = 'c-' + hashlib.sha1(q['title'].encode()).hexdigest()[:10] + '.' + ext
            import tempfile
            with tempfile.NamedTemporaryFile(dir=PICS, delete=False) as f:
                f.write(b)
            os.replace(f.name, made(os.path.join(PICS, name)))
            wh = img_size(os.path.join(PICS, name)) or (4, 3)
            return {'src': 'pic/' + name, 'credit': ('Wikimedia Commons · ' + ', '.join(x for x in (tx('Artist'), tx('LicenseShortName')) if x)).rstrip(' ·'), 'ratio': round(wh[0] / float(wh[1]), 3),
                    'source': 'https://commons.wikimedia.org/wiki/' + urllib.parse.quote(q['title'].replace(' ', '_'), safe=':()'),
                    'what': q['title'][5:].rsplit('.', 1)[0], 'about': tx('ImageDescription', 160), 'others': [x['title'][5:] for x in pages if x is not q][:6]}
        if choices <= 1:
            return fetch(pages[min(max(0, skip), len(pages) - 1)])
        # A single index lookup, concurrent downloads, one private comparison.
        from concurrent.futures import ThreadPoolExecutor
        def candidate(q):
            try:
                return fetch(q)
            except (OSError, ValueError, KeyError, TypeError):
                return None
        with ThreadPoolExecutor(max_workers=3) as pool:
            matches = list(pool.map(candidate, pages[:min(choices, 3)]))
        return {'matches': [m for m in matches if m]}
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
    open(made(os.path.join(PICS, name)), 'wb').write(b)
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
            c = got.get('crop')
            if c and o.get('_by') in S['agents']:
                S['agents'][o['_by']].setdefault('done', []).append('%s shows part of the page: x %.2f to %.2f, y %.2f to %.2f of the whole page. Its "spots", and a mark "at" on it, are fractions of the WHOLE page (as in the page image you read), not of the part shown; x of its width, y of its HEIGHT (from pixels: x/width, y/height)' % (tid, c[0], c[0] + c[2], c[1], c[1] + c[3]))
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


def not_a_transcript(f):
    """The board hears the talk as it is given, never ahead: a transcript or captions of a talk left in the folder are not read (.vtt, .srt, *.words.json, and .txt/.md that are timestamped, longer than notes run, or named as a transcript)"""
    low = f.lower()
    if low.endswith(('.vtt', '.srt', '.words.json')) or re.search(r'transcript|caption|subtitle', low):
        return False
    if low.endswith(('.txt', '.md')):
        try:
            body = open(os.path.join(REFS, f), errors='ignore').read(200000)
        except OSError:
            return False
        if len(re.findall(r'(?m)(^|\s)\d{1,2}:\d{2}(:\d{2})?\s', body[:6000])) > 12 or len(body.split()) > 1500:      # timestamps, or long running speech: notes are short
            return False
    return True


def refs_sig():
    try:
        return tuple(sorted((f, int(os.path.getmtime(os.path.join(REFS, f))), os.path.getsize(os.path.join(REFS, f))) for f in os.listdir(REFS) if not f.startswith('.') and os.path.isfile(os.path.join(REFS, f)) and not_a_transcript(f)))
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
        with open(meta) as f:
            cached = json.load(f)
        # Older releases stopped at 120. Recheck just those ambiguous caches.
        if cached.get('complete') or len(cached['pages']) != 120:
            return cached
    import shutil
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    subprocess.run(['pdftoppm', '-png', '-r', str(REF_DPI), p, os.path.join(out, 'p')], timeout=600, check=True, capture_output=True)
    imgs = sorted(x for x in os.listdir(out) if x.startswith('p-') and x.endswith('.png'))
    txt = subprocess.run(['pdftotext', p, '-'], capture_output=True, text=True, timeout=60).stdout.split('\f')
    looks = page_looks(p, out, len(imgs))
    d = {'deck': stem, 'folder': out, 'pages': [{'page': i + 1, 'says': clip(txt[i] if i < len(txt) else '', 400), 'looks': looks[i], 'img': pg} for i, pg in enumerate(imgs)]}
    d['complete'] = True
    with open(meta, 'w') as f:
        json.dump(d, f)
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
        if f.startswith('.') or not os.path.isfile(p) or not not_a_transcript(f):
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


def refs_sheet(decks, sig):
    """One picture of every page offered (up to 32), four across in reading order, so a hand can see what the material holds in one Read (9 Dec: authors read six pages one by one before a first mark)."""
    if REF.get('sheet_sig') == sig:
        return
    REF['sheet_sig'], REF['sheet'] = sig, None
    pages = [(d['deck'], pg['page'], os.path.join(d['folder'], pg['img'])) for d in decks for pg in (d.get('pages') or []) if d.get('folder') and pg.get('img')][:32]
    if len(pages) < 2:
        return
    try:
        tmp = os.path.join(REFS, '.cache', 'sheet')
        os.makedirs(tmp, exist_ok=True)
        for f in os.listdir(tmp):
            os.remove(os.path.join(tmp, f))
        for i, (_, _, img) in enumerate(pages):
            subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', img, '-vf', 'scale=480:300:force_original_aspect_ratio=decrease,pad=480:300:(ow-iw)/2:(oh-ih)/2:color=white', os.path.join(tmp, '%03d.jpg' % i)], timeout=30, capture_output=True)
        out = os.path.join(REFS, '.cache', 'contact-sheet.jpg')
        rows = (len(pages) + 3) // 4
        subprocess.run([FFMPEG, '-v', 'error', '-y', '-framerate', '1', '-i', os.path.join(tmp, '%03d.jpg'), '-vf', 'tile=4x%d:padding=6:color=gray' % rows, '-frames:v', '1', out], timeout=60, capture_output=True)
        if os.path.exists(out):
            REF['sheet'] = {'path': out, 'how': 'Opening pages, four across in reading order. The deck listing includes the remaining pages.',
                            'order': ['%s p%d' % (dk, n) for dk, n, _ in pages]}
    except Exception as e:
        log('ref-sheet-failed', why=str(e)[:160])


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
    refs_sheet(decks, sig)


def shoot_board():
    """A picture of the board as the room sees it, taken in the background at most once a minute while a drawing hand (artist or author) is at the board and the board has
    changed: the hand is handed its path and may Read it. About 2 s of a headless browser on this Mac, off the turn's path. SLIDES_SHOTS=0 turns it off."""
    if os.environ.get('SLIDES_SHOTS') == '0':
        return
    last = {'seq': -1, 't': 0}
    while True:
        time.sleep(5)
        with lock:
            now = time.time()
            want = any(a.get('role') in ('aide', 'author') and now - a.get('last', 0) < 120 for a in S['agents'].values()) and S['seq'] != last['seq'] and now - last['t'] >= 60 and (S['heard_words'] or S['seq'] > 3)
            seq, sid = S['seq'], S['sid']
        if not want:
            continue
        last.update(seq=seq, t=time.time())
        path = (see_now('board-%d' % PORT) or {}).get('path', '')
        if path and os.path.exists(path):
            with lock:
                if S['sid'] == sid:
                    S['shot'] = {'path': path, 't': time.time(), 'sid': sid}
                    log('shot', path=path)


EYE_PROC = {'p': None, 't': 0}


def eye_shot(name, start=True):
    """A picture from the eye (tools/eye.cjs: one quiet copy of the board kept open, so a picture is a snapshot of a fraction of a second, not a browser started and the
    board replayed). Starts the eye on first need; returns a path, or None while it is not up yet (the caller then takes the slow way once)."""
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/shot?name=%s' % (PORT + 100, urllib.parse.quote(name)), timeout=8) as r:
            p = json.loads(r.read().decode()).get('path')
            return p if p and os.path.exists(p) else None
    except Exception:
        pass
    p = EYE_PROC['p']
    if start and (p is None or p.poll() is not None) and time.time() - EYE_PROC['t'] > 20:
        EYE_PROC['t'] = time.time()
        try:     # its stdin is ours: it ends when this server does
            EYE_PROC['p'] = subprocess.Popen(['node', os.path.join(ROOT, 'tools', 'eye.cjs'), str(PORT)], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    return None


def see_now(name=None):
    """A picture of the board as the room sees it, taken now for a hand that asked ({"op":"see"} or turn.sh's third argument "see"), with the panel of recent talk under it.
    The server takes it, so a hand whose own sandbox cannot run a browser (Codex) sees exactly what a Claude hand sees with tools/see.sh."""
    name = name or 'now-%d' % PORT
    t0 = time.time()
    path = eye_shot(name)
    if not path:
        try:
            r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'see.cjs'), name], cwd=ROOT, env=dict(os.environ, SLIDES_PORT=str(PORT), SEE_EYE='0'), capture_output=True, text=True, timeout=25)
            path = (r.stdout or '').strip().splitlines()[-1] if (r.stdout or '').strip() else ''
        except FileNotFoundError:
            return {'error': 'no picture on this computer: looking at the board needs Node with Playwright, which is not installed here. The board listing in each reply says what is up and where; work from that.'}
        except Exception as e:
            return {'error': 'no picture: %s' % e}
        if not path or not os.path.exists(path):
            why = (r.stderr or 'see.cjs printed nothing').strip()
            if 'playwright' in why.lower() or 'Cannot find module' in why:     # a computer without Node and Playwright: say so plainly, once, not as a stack trace
                return {'error': 'no picture on this computer: looking at the board needs Node with Playwright, which is not installed here. The board listing in each reply says what is up and where; work from that.'}
            return {'error': 'no picture: %s' % clip(why, 200)}
    log('shot', path=path, asked=True, s=round(time.time() - t0, 2))
    return {'path': path, 'taken_s_ago': 0, 'shows': 'the board as the room sees it at this moment (what you just sent may still be being drawn), and under it the last minute of talk, newest at the end'}


def watch_refs():
    while True:
        try:
            if refs_sig() != REF['sig']:
                scan_refs(announce=True)
        except Exception as e:
            log('ref-watch-failed', why=str(e)[:160])
        time.sleep(3)


def ref_page(deck, page, crop=None):
    for d in REF['decks']:
        if d['deck'] == deck:
            for pg in d.get('pages', []):
                if pg['page'] == page:
                    wh = img_size(os.path.join(d['folder'], pg['img'])) or (4, 3)
                    got = {'src': 'ref/%s/%d' % (urllib.parse.quote(deck, safe=''), page), 'credit': '', 'framed': True}     # the speaker's own page: no source tag under it (a hand may give a real caption)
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


def refs_gist():
    """One line saying what the speaker's material is, so opening a page is an informed choice: per deck its pages, how they look, and the words that recur."""
    bits = []
    for d in REF['decks']:
        pg = d.get('pages') or []
        if not pg:
            bits.append('%s (%s, not read)' % (d['deck'], d.get('kind') or 'a file'))
            continue
        looks = {}
        for p in pg:
            looks[p.get('looks', '?')] = looks.get(p.get('looks', '?'), 0) + 1
        cnt = {}
        for p in pg:
            for w in set(re.findall(r'[a-z][a-z\-]{3,}', str(p.get('says', '')).lower())):
                if w not in STOP and w not in ('this', 'that', 'with', 'from', 'have', 'which', 'there', 'their', 'what', 'when', 'into', 'more', 'also', 'page', 'slide'):
                    cnt[w] = cnt.get(w, 0) + 1
        top = [w for w, n in sorted(cnt.items(), key=lambda q: -q[1]) if n >= 2][:5]
        bits.append('%s: %d page%s (%s)%s' % (d['deck'], len(pg), '' if len(pg) == 1 else 's', ', '.join('%d %s' % (n, k) for k, n in sorted(looks.items(), key=lambda q: -q[1])),
                                              ', about ' + ', '.join(top) if top else ''))
    return '; '.join(bits) + '. tools/look.sh ref/DECK/N shows a page to Read'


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
    supplied = os.environ.get('OPENAI_API_KEY') if engine == 'openai' and not public else None
    if not kf and not supplied:
        return 503, {'error': 'no %s key on the Mac (telestrator/%s.key)' % ('OpenAI' if engine == 'openai' else 'ElevenLabs', engine)}
    STT_MINTS.append(now)
    terms = board_terms()
    if engine == 'openai':
        body = {'expires_after': {'anchor': 'created_at', 'seconds': 600},
                'session': {'type': 'transcription', 'audio': {'input': {'format': {'type': 'audio/pcm', 'rate': 24000},
                            'transcription': {'model': 'gpt-live-transcribe', 'delay': 'low', **({'prompt':'Lecture terminology: ' + ', '.join(terms)[:550]} if terms else {})}, 'turn_detection': None}}}}
        code, r = stt_post('https://api.openai.com/v1/realtime/client_secrets', {'Authorization': 'Bearer ' + (supplied or open(kf).read().strip()), 'Content-Type': 'application/json'}, json.dumps(body).encode())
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


def hand_state(now):
    """What the hand at the board is doing, for the page's status: listening (waiting on the talk), drawing (composing what it was last given), or gone quiet."""
    hands = [a for a in S['agents'].values() if a.get('role') in ('author', 'aide', 'scribe') and not a.get('propose')]
    if not hands:
        return ''
    a = max(hands, key=lambda x: max(x.get('last', 0), x.get('gave_at', 0)))
    if a.get('waiting'):
        return 'listening'
    since = now - max(a.get('last', 0), a.get('gave_at', 0))
    return 'drawing' if since < 75 else 'quiet'


def active_author():
    return next((n for n, a in S['agents'].items()
                 if a['role'] == 'author' and time.time() - a.get('last', 0) < 400), None)


def status(pid=''):
    """What any open page may know about the set-up, for its status view: nothing here is private to the Mac."""
    now = time.time()
    roles = [a['role'] for a in S['agents'].values() if now - a.get('last', 0) < 400]
    return {'next_mark_s': dict(S.get('next_mark_s', {})),
            'hear': HEAR['want'], 'scribe': bool(S['scribe']), 'artist': 'aide' in roles, 'author': 'author' in roles, 'ear': 'here' if EAR['pid'] and EAR['pid'] == pid else ('other' if ear_live() else ''),
            'heard_s_ago': round(now - max(EAR['said'], EAR.get('at') or 0), 1) if EAR['said'] else None, 'hand': hand_state(now), 'tom_n': (S.get('addr') or {}).get('n', 0) if (S.get('addr') or {}).get('sure') else 0, 'screens': sum(1 for v in PAGES.values() if now - v['seen'] < 30), 'words': S['heard_words'], 'eye': bool(EYE['pid'] and EYE['pid'] == pid), 'private': PRIVATE['on'], 'record_key': S.get('record_key'),
            'save_error': S.get('save_error', False), 'handout': os.environ.get('SLIDES_DECK') != '0'}


def said(text, final, pid='', claim=False, typed=False, how='', speaker=''):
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
        if text and S.get('talk_began', (None,))[0] != S['sid']:
            S['talk_began'] = (S['sid'], time.time())     # when the speaker first began, for the one thought about an empty board
        if final:
            if text:
                n, mark = len(text.split()), ''
                if speaker:      # live transcription with ?voices=1: 'session:speaker_N'. A phrase in a voice other than the one with most words so far in this session is marked for the hands
                    v = S.setdefault('voices', {}); v[speaker] = v.get(speaker, 0) + n
                    mine = {k: c for k, c in v.items() if k.split(':')[0] == speaker.split(':')[0]}
                    mark = '(another voice) ' if sum(mine.values()) - n >= 20 and max(mine, key=mine.get) != speaker else ''
                S['heard'].append({'t': round(time.time() - S['t0'], 1), 'text': mark + text})
                S['heard_words'] += n
                log('say', text=text, **({'voice': speaker, 'marked': bool(mark)} if speaker else {}))
            S['interim'] = ''
        else:
            if text and not S['interim']:
                S['interim_t'] = time.time()
            S['interim'] = text
        if not final and text:
            S['interim_upd'] = time.time()
        named = TOM.search(text)
        bridge = any(a.get('bridge') for a in S['agents'].values())
        if bridge:
            # Avoid an on-screen acknowledgment for "Tom Cruise", or a
            # mention of Claude in an AI talk. A lone interim name can grow.
            named = ADDRESS.search(text)
            if named and not final and named.end() == len(text):
                named = None
        sure = bool(text and (named or TOM_META.search(text)))
        if text and (sure or TOM_MAYBE.search(text) or (bridge and final and CORRECTION.search(text))):     # someone speaking to the board: the author is woken at once, with the words
            key = (S['sid'], len(S['heard']) - int(final))  # one address per utterance, even for typed or final-only input
            ad = S.get('addr') or {'n': 0}
            if ad.get('key') != key or (sure and not ad.get('sure')):
                ad = {'n': ad['n'] + 1, 'key': key, 't': time.time(), 'sure': sure}
                log('addressed' if sure else 'maybe_addressed', text=text[:120], interim=not final)
                if sure and any(x.get('role') == 'author' for x in S['agents'].values()):     # a drop of ink at once, so the room sees Tom heard; the author's answer replaces it
                    ad['source'] = 'typed' if typed else 'spoken'
                    S.get('next_mark_s', {}).pop(ad['source'], None)
                    ack = {'op': 'add', 'kind': 'text', 'id': 'tom-hears', 'text': '...', 'pen': True, 'size': 'huge', 'at': 'bottom', 'life': 10, 'leave': 'sink', 'fast': True, 'over': True}
                    ack['aside'] = True
                    tidy(ack, 'server'); push(ack, 'server')
            ad.update(text=text, final=final, sid=S['sid'])
            S['addr'] = ad
        if text and S.get('cues'):
            cue_check(text, final)
        lock.notify_all()
    return True


def cnum(v, d, lo, hi):
    return max(lo, min(hi, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) else d


def cue_words(t):
    return ' ' + re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9' ]+", ' ', str(t).lower().replace('-', ' '))).strip() + ' '


def cue_check(text, final):
    """An armed mark or animation starts on the speaker’s phrase, matched on the
    unfinished words as they come, so it lands within a second of being said rather than after the author's next turn. Called under the lock."""
    now, sl, go = time.time(), S['slides'][S['cur']], []
    for c in S['cues']:
        if c.get('done') or c['sid'] != S['sid'] or now > c['until'] or now < c.get('next', 0):
            continue
        t = text[len(c['it']):] if c['it'] and text.startswith(c['it']) else text     # words already in the air when it was armed do not fire it
        if final:
            c['it'] = ''
        hit = next((w for w in c['when'] if w in cue_words(t)), None)
        if not hit:
            continue
        if 'animate' in c:
            # This changes the existing drawing only. A later board can reuse its id.
            if sl['things'].get(c['on']) is not c['target']:
                c['done'] = now
                continue
            push(dict(op='draw', id=c['on'], animate=c['animate'], fast=True), c['by'])
            log('cue', by=c['by'], words=hit.strip(), on=c['on'], armed_s=round(now - c['armed'], 1), interim=not final)
            c['done'] = now
            continue
        root = str(c['mark'].get('on', '')).split('.')[0]
        if root not in sl['things'] and not resolve(sl, c['mark'].get('on'), c['by'])[0] and not any(root.lower() in str(th.get('text', '')).lower() for th in sl['things'].values()):
            continue     # what it points at is not on this board (yet): it waits
        if c.get('again'):
            c['next'], c['it'] = now + 12, text
        else:
            c['done'] = now
        go.append((c, hit.strip()))
    S['cues'] = [c for c in S['cues'] if not c.get('done') and now < c['until'] and c['sid'] == S['sid']][-40:]
    for c, hit in go:
        ops = [dict(c['mark'], op='mark', fast=True)]
        if c.get('note'):
            ops.append({'op': 'add', 'kind': 'text', 'id': 'cue%d' % int(now * 1000 % 1e6), 'text': c['note'], 'at': 'right of ' + str(c['mark'].get('on')), 'fast': True, 'life': cnum(c['mark'].get('secs'), 6, 2, 30), 'enter': 'fade', 'color': c['mark'].get('color') or 'gold'})
        log('cue', by=c['by'], words=hit, on=c['mark'].get('on'), armed_s=round(now - c['armed'], 1), interim=not final)
        threading.Thread(target=lambda o=ops, n=c['by'], sid=S['sid']: turn({'name': n, 'role': 'author', 'ops': o, 'post_only': True, 'expected_talk':sid}), daemon=True).start()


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


# ---- icons and small illustrations in each look's own style (packs/): one op, {"op":"add","kind":"icon","name":"rocket"}, becomes a drawing the pen draws
PACKS = {      # per look: the icon sets that suit it, first choice first; any look may borrow another's with "pack"
    'cutout': ['fluent-emoji-flat', 'game-icons', 'streamline-plump-color'],
    'transit': ['tabler', 'carbon', 'ph'],
    'porcelain': ['ph', 'icon-park-outline', 'tabler'],
    'reef': ['tabler', 'healthicons', 'ph'],
    'press': ['ph','tabler','mdi'],
    'cinema': ['ph','lucide','tabler'],
    'fern': ['ph','tabler','icon-park-outline'],
    'pop': ['mdi','ph','tabler'],
    'arcade': ['tabler','mdi','ph'],
    'whiteboard': ['streamline-freehand', 'doodle-icons', 'ph', 'streamline-freehand-color'],
    'chalk': ['streamline-freehand', 'doodle-icons', 'ph', 'game-icons'],
    'blueprint': ['tabler', 'carbon', 'icon-park-outline'],
    'paper': ['streamline-freehand-color', 'streamline-freehand', 'doodle-icons', 'fluent-emoji-flat'],
    'storybook': ['fluent-emoji-flat', 'streamline-plump-color', 'streamline-freehand-color'],
    'kraft': ['game-icons', 'doodle-icons', 'streamline-freehand'],
    'neon': ['ph', 'tabler', 'streamline-freehand'],
    'lecture': ['icon-park-outline', 'healthicons', 'tabler'],
    'night': ['ph', 'streamline-freehand', 'tabler'],
    'tablet': ['tabler', 'ph', 'streamline-freehand'],
}
PACK_SETS = sorted({x for v in PACKS.values() for x in v})
PACK_FILE = os.path.join(ROOT, 'packs', 'icons.json')
try:
    with open(PACK_FILE) as stream:
        ICONS = json.load(stream)
except Exception:
    ICONS = {}
ICON_LOCK = threading.Lock()


def icon_rank(q, names):
    """Icons whose name is the word itself first, then the word as one part of a short name, then the word inside a part; others not at all."""
    out = []
    for i, n in enumerate(names):
        nm = n.split(':', 1)[1]
        parts = nm.split('-')
        score = None
        for t in [x for x in q.split() if len(x) > 2] or [q]:
            if nm == t or nm in (t + 's', t + '-line', t + '-outline', t + '-1', t + '-alt'): score = 0
            elif t in parts or t + 's' in parts: score = min(score if score is not None else 9, 1 + len(parts) * .5)
            elif any(p.startswith(t[:5]) for p in parts): score = min(score if score is not None else 9, 4 + len(parts) * .5)
        if score is not None and (score == 0 or len(parts) <= 2): out.append((score, i, n))     # an icon of several things at once (a house with a wifi sign) is not the thing
    return [n for _, _, n in sorted(out)]


# Lucide under its upstream license, packed for talks with no internet access.
try:
    with open(os.path.join(ROOT, 'lucide.json')) as stream:
        LOCAL_ICONS = json.load(stream)
except OSError:
    LOCAL_ICONS = {}


# The looks' own icon sets, bundled (packs/sets, licences in packs/LICENSES.md): about twenty thousand pictures a board can find by a word with no network, at once.
SETS_DIR = os.path.join(ROOT, 'packs', 'sets')
BUNDLED = {}
ICON_NOISE = ('flat', 'outline', 'alternate', 'alt', 'line', 'symbol', 'sign')


def bundled(st):
    """One bundled set, read on first use: its icons, and each name split into the words that matter."""
    if st not in BUNDLED:
        try:
            import gzip
            with gzip.open(os.path.join(SETS_DIR, st + '.json.gz'), 'rt', encoding='utf-8') as f:
                d = json.load(f)
            d['names'] = [(n, tuple(p for p in n.split('-') if not p.isdigit() and p not in ICON_NOISE)) for n in list(d['icons']) + list(d['aliases'])]
        except Exception:
            d = None
        BUNDLED[st] = d
    return BUNDLED[st]


def bundled_warm():
    for st in bundled_sets(): bundled(st)


def bundled_sets():
    try: return sorted(x[:-8] for x in os.listdir(SETS_DIR) if x.endswith('.json.gz'))
    except OSError: return []


def bundled_find(q, sets, exact=False):
    """The best picture for these words in the first of these bundled sets that has a good one: the name itself, else the words among a short name's parts (the thing named last counts most)."""
    words = [w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w for w in q.replace('-', ' ').split() if len(w) > 1] or [q]
    found = None
    for rank, st in enumerate(sets):
        d = bundled(st)
        if not d:
            continue
        best = None
        for n, parts in d['names']:
            if not parts: continue
            ps = [p[:-1] if len(p) > 3 and p.endswith('s') and not p.endswith('ss') else p for p in parts]
            if ps == words: score = 0
            elif all(w in ps for w in words):
                score = 1 + (len(ps) - len(words)) * .7 - (.35 if ps[-1] == words[-1] else .15 if ps[0] == words[0] else 0)
            elif len(words) > 1 and words[-1] in ps and any(w in ps for w in words[:-1]): score = 2.4 + (len(ps) - 2) * .5
            else: continue
            if best is None or score < best[0] or (score == best[0] and len(n) < len(best[1])):
                v = d['icons'][d['aliases'].get(n, n)]; body = v if isinstance(v, str) else v[0]
                if len(body) <= 9000 and '<defs' not in body and 'url(#' not in body and '<image' not in body: best = (score, n)      # the pen can draw it
        if best and best[0] <= (0 if exact else 2.5) and (found is None or best[0] + rank * .8 < found[0]):      # a plain "heart" in the look's second set beats a heart-in-a-speech-bubble in its first
            found = (best[0] + rank * .8, st, best[1])
            if found[0] < .8: break
    if found:
        _, st, n = found; d = bundled(st)
        n = d['aliases'].get(n, n); v = d['icons'][n]
        body, w, h = (v, d['w'], d['h']) if isinstance(v, str) else v
        style = 'colour' if re.search(r'(fill|stroke)="#', body) else ('line' if 'stroke' in body and 'fill="none"' in body or 'stroke-width' in body else 'solid')
        return [st + ':' + n, body, w, h, style]
    return None


# A few common drawing requests have no local match. Keep a named
# silhouette ready in the same 24-unit system as the offline line icons.
EXTRA_INK = {
    'ladder': '<path d="M5 2v20M19 2v20M5 5h14M5 10h14M5 15h14M5 20h14" />',
    'laptop-code': '<path d="M4 17V4H20V17M4 17h16l2 3H2Z M10 8l-3 3 3 3M14 8l3 3-3 3"/>',
    'history': '<path d="M3 4v6h6M3 10a9 9 0 1 1 1.3 7M12 7v5l3 2"/>',
}


def icon_find(query, sets, timeout=4.0):
    """The best icon for a word, from the first of these sets that has one: from packs/icons.json, else from Iconify (kept for next time). (name, body, w, h, style) or None."""
    q = re.sub(r'[^a-z0-9 -]', '', str(query).lower()).strip()[:40]
    if not q:
        return None
    key = q.replace(' ', '-')
    if key in EXTRA_INK:
        return ['ink:'+key, EXTRA_INK[key], 24, 24, 'line']
    hit = bundled_find(q, sets)          # the look's own packs, from the disk: a name that says the word beats an old search's guess
    if hit:
        return hit
    hit = bundled_find(q, [x for x in bundled_sets() if x not in sets], True)      # the very thing in another set's manner, before a near thing in this one's
    if hit:
        return hit
    for st in sets:
        hit = ICONS.get(st + '|' + q)
        if hit and hit != 'none':
            return hit
    if LOCAL_ICONS:
        key = {'circle-help':'circle-question-mark', 'message-circle-question':'message-circle-question-mark'}.get(key, key)
        if key not in LOCAL_ICONS:
            key = {'money':'banknote','ship':'ship','person':'user','students':'users','people':'users','building-2':'building','company':'building','house':'house','bulb':'lightbulb','heart rate':'heart-pulse','car':'car-front','tree':'tree-deciduous','question':'circle-question-mark','brain':'brain','globe':'earth','light bulb':'lightbulb','factory':'factory','dollar':'dollar-sign','school':'school','human':'user','chart':'chart-column','cog':'settings','rocket':'rocket','government':'landmark','city':'building-complex','world':'earth','magnifying glass':'search','graph':'chart-line','worker':'hard-hat'}.get(q,key)
        if key not in LOCAL_ICONS and key.endswith('s'): key = key[:-1]
        if key in LOCAL_ICONS:
            return ['lucide:'+key, LOCAL_ICONS[key],24,24,'line']
    hit = bundled_find(q, [x for x in bundled_sets() if x not in sets])      # any other bundled picture rather than none
    if hit:
        return hit
    if LOCAL_ONLY:
        return None
    for st in sets:
        if ICONS.get(st + '|' + q):
            continue      # known to have none
        try:
            names = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.iconify.design/search?' + urllib.parse.urlencode({'query': q, 'limit': 24, 'prefix': st}), headers={'User-Agent': 'slides-board/1'}), timeout=timeout).read()).get('icons', [])
            for nm in icon_rank(q, names)[:3]:
                pre, ic = nm.split(':', 1)
                d = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.iconify.design/%s.json?icons=%s' % (pre, ic), headers={'User-Agent': 'slides-board/1'}), timeout=timeout).read())
                v = (d.get('icons') or {}).get(ic)
                if not v or '<defs' in v['body'] or 'url(#' in v['body'] or '<image' in v['body'] or len(v['body']) > 9000:
                    continue
                body = v['body']
                style = 'colour' if re.search(r'(fill|stroke)="#', body) else ('line' if 'stroke' in body and 'fill="none"' in body or 'stroke-width' in body else 'solid')
                hit = [nm, body, v.get('width', d.get('width', 24)), v.get('height', d.get('height', 24)), style]
                with ICON_LOCK:
                    ICONS[st + '|' + q] = hit
                return hit
            with ICON_LOCK:
                ICONS[st + '|' + q] = 'none'
        except Exception:
            continue
    return None


def icon_art(op, look=None):
    """An icon op made into an art op: the icon's shapes in a group the pen draws in the look's own line, with a ready motion if asked ("anim")."""
    look = look or (S.get('look') or {}).get('name') or 'whiteboard'
    pk = op.get('pack')
    sets = PACKS.get(pk) if pk in PACKS else ([pk] if isinstance(pk, str) and pk in PACK_SETS else PACKS.get(look, PACKS['whiteboard']))
    names = op.get('names') if isinstance(op.get('names'), list) else [op.get('name') or op.get('q') or op.get('text')]
    lab0 = op.get('labels') if isinstance(op.get('labels'), list) else []
    got = [(n, icon_find(n, sets), lab0[j] if j < len(lab0) else '') for j, n in enumerate(names[:8]) if n]
    miss = [n for n, h, _ in got if not h]
    got = [(n, h, l) for n, h, l in got if h]
    if not got:
        return None, 'no icon found for %s in %s' % (', '.join(map(str, names[:4])), ', '.join(sets))
    col = op.get('color') or 'ink'
    gap, parts, x, ids = 6, [], 0, []
    lab = [l for _, _, l in got] if any(l for _, _, l in got) else []
    for j, (n, (nm, body, w, h, style), _) in enumerate(got):
        k = 24.0 / max(w, h)
        body = re.sub(r'\s(fill|stroke)="currentColor"', '', body).replace('"', "'")
        # a silhouette is a solid shape: filled at full strength with only a hairline round it (a plain fill is a faint tint, and the pen's usual line clogs a small glyph)
        paint = "stroke='%s' fill='none'" % col if style == 'line' else ("fill='%s' fill-opacity='.92' stroke='%s' stroke-width='%.2f'" % (col, col, .4 / k) if style == 'solid' else '')
        pid = re.sub(r'[^a-z0-9]', '', str(n).lower())[:14] or 'ic%d' % j
        if pid in ids:
            root, ncopy = pid, 2
            while pid in ids:
                pid = root + str(ncopy)
                ncopy += 1
        ids.append(pid)
        lb = ("<text x='%.1f' y='%.1f' font-size='4.2' text-anchor='middle'>%s</text>" % (x + 12, 30.5, html_esc(str(lab[j])[:24]))) if j < len(lab) and lab[j] else ''
        parts.append("<g id='%s'><g transform='translate(%.1f 0) scale(%.4f)' %s>%s</g>%s</g>" % (pid, x, k, paint, body, lb))
        x += 24 + gap
    vw, vh = x - gap, (32 if lab else 24)
    anim = str(op.get('anim') or '')
    out = {k: v for k, v in op.items() if k not in ('kind', 'name', 'names', 'pack', 'anim', 'labels', 'q')}
    out.update(kind='art', svg="<svg viewBox='-2 -2 %d %d'>%s</svg>" % (vw + 4, vh + 4, ''.join(parts)))
    A = {'bob': dict(move=[0, -3], dur=1.2, loop=True, swing=True), 'sway': dict(rotate=[-10, 10], dur=1.6, loop=True, swing=True), 'spin': dict(rotate=[0, 360], dur=4, loop=True),
         'pulse': dict(scale=[1, 1.18], dur=.7, times=2), 'beat': dict(scale=[1, 1.25], dur=.5, times=3), 'hop': dict(move=[0, -5], dur=.45, times=3),
         'shake': dict(rotate=[-6, 6], dur=.25, times=4), 'grow': dict(scale=[.4, 1], dur=.8, loop=False)}
    if anim in A:
        stagger = op.get('stagger')
        gap_s = max(0, min(10, stagger)) if isinstance(stagger, (int, float)) else 0
        out['animate'] = [dict(A[anim], id=i, delay=j*gap_s) for j, i in enumerate(ids)]
    elif anim in ('pop', 'fade', 'settle', 'spread'):
        out['svg'] = out['svg'].replace("<g id='", "<g in='%s' id='" % anim)
    out.setdefault('w', max(8, min(60, 9 * len(got))))
    return out, ('no icon for %s in %s: draw it, or try another word' % (', '.join(map(str, miss)), ', '.join(sets)) if miss else None)


def html_esc(t):
    return t.replace('&', 'and').replace('<', '').replace('>', '')


def later_ops(b):
    """An op with "after": seconds is kept back and put up then, so a sequence sent in one turn plays out as a small film while its author listens on.
    Seconds count from the turn's arrival; ops that share a moment keep their order; a new talk drops what is still waiting."""
    ops = b.get('ops')
    if not isinstance(ops, list):
        return
    now, later, sid = [], {}, S['sid']
    for op in ops:
        a = op.get('after') if isinstance(op, dict) else None
        if isinstance(a, (int, float)) and not isinstance(a, bool) and a > 0:
            later.setdefault(round(min(float(a), 180.0), 2), []).append({k: v for k, v in op.items() if k != 'after'})
        else:
            now.append(op)
    b['ops'] = now
    def go(group):
        if S['sid'] != sid:
            return
        bb = {'name': b.get('name'), 'role': b.get('role') or 'author', 'ops': group, 'post_only': True, 'expected_talk': sid}
        try:
            icons_in(bb); turn(bb)
        except Exception as e:
            log('later_failed', error=str(e)[:120])
    for secs, group in later.items():
        t = threading.Timer(secs, go, [group]); t.daemon = True; t.start()


def icons_in(b):
    """Before the lock: icon ops in a turn are made into drawings (a miss may ask Iconify, which can take a moment)."""
    ops = b.get('ops')
    if not isinstance(ops, list):
        return []
    warn, n0, look = [], len(ICONS), None
    for i, op in enumerate(ops):
        if isinstance(op, dict) and op.get('op') == 'look' and op.get('name') in PACKS:
            look = op['name']     # a look sent in the same turn: its icons come from its pack
        if isinstance(op, dict) and op.get('op') in ('add', 'swap', 'fill') and op.get('kind') == 'icon':
            art, w = icon_art(op, look)
            if w: warn.append(w)
            ops[i] = art
    b['ops'] = [o for x in ops if x is not None for o in (x if isinstance(x, list) else [x])]
    if len(ICONS) != n0:
        try:
            with ICON_LOCK:
                if not PRIVATE['on']:
                    json.dump(ICONS, open(PACK_FILE + '.tmp', 'w')); os.replace(PACK_FILE + '.tmp', PACK_FILE)
        except Exception:
            pass
    return warn


def scene_ops(ops, warnings):
    """Expand one op at a time under the board lock. A preceding show, swap or
    reveal in this very turn may have changed which drawing owns this id."""
    room = 40
    for op in ops[:40]:
        if not room:
            break
        if not isinstance(op, dict):
            room -= 1
            yield op, None
            continue
        k, kind = op.get('op'), op.get('kind')
        th = S['slides'][S['cur']]['things'].get(str(op.get('id')), {})
        scene, w = None, None
        try:
            if k in ('add', 'swap', 'fill') and kind in ('map', 'crowd'):
                art, w, state = (scenes.map_art if kind == 'map' else scenes.crowd_art)(op)
                scene = dict(scene=kind, _scene=state.snapshot() if kind == 'map' else state)
                if kind == 'map':
                    scene['bounds'] = list(state.box)
                out = [art]
            elif (k == 'draw' and not op.get('svg') and not op.get('shapes')
                  and th.get('scene') == 'map' and any(key in op for key in ('color', 'cities', 'routes'))):
                frame = scenes.Frame.from_snapshot(th['_scene'])
                layer, w = scenes.map_draw(op, frame)
                out, scene = [layer], dict(_scene=frame.snapshot())
            elif (k == 'draw' and not op.get('svg') and th.get('scene') == 'crowd'
                  and any(key in op for key in ('arrange', 'tint', 'groups', 'center', 'spread'))):
                crowd = deepcopy(th['_scene'])
                out, w = scenes.crowd_draw(op, crowd)
                if len(out) > room:   # never advance the whole crowd while moving only part of it
                    warnings.append('the crowd would take this turn past 40 operations. Send its change again separately')
                    continue
                th['_scene'] = crowd
            else:
                out = [op]
        except Exception as e:
            warnings.append('could not draw that %s (%s)' % (th.get('scene') or kind, clip(str(e), 60)))
            continue
        if w: warnings.append(w)
        room -= len(out)
        for layer in out:
            yield layer, scene


def turn(b):
    name = clip(b.get('name') or 'A', 12)
    role = {'artist': 'aide', 'illustrator': 'aide', 'solo': 'author', 'proposer': 'author', 'lead': 'author'}.get(b.get('role'), b.get('role'))     # a proposer hears and sees all an author does, but everything it sends is held for the lead
    role = role if role in ('scribe', 'aide', 'standby', 'author') else 'scribe'     # an author is the one hand: words and pictures alike, and everything either hand is told
    warnings = []
    with lock:
        if b.get('expected_talk') and b['expected_talk'] != S['sid']:
            return {'ignored': 'previous talk'}
        if b.get('join') and (active_author() or S['stop']):
            return {'busy': True}
        expire_notes()
        a = S['agents'].setdefault(name, dict(role=role, seen=0, seen_ops=S['seq'], given='', turns=0, first=True, born=time.time()))
        if b.get('bridge') and b.get('research_ready') and b.get('expected_talk') == S['sid']:
            # A private result can wake the next ordinary pull. It cannot
            # interrupt an active drawing or advance the speech cursor.
            a['research_ready'] = True
            lock.notify_all()
            return {'ok': True}
        # /words is an observer. Advance the author only after the bridge
        # confirms the interrupted turn consumed those specific finals.
        if b.get('bridge') and not b.get('post_only') and b.get('expected_talk') == S['sid'] and b.get('consumed'):
            upto = min(len(S['heard']), int(b['consumed']))
            if upto > a['seen']:
                a.update(seen=upto, given='')
                address = S.get('addr') or {}
                if address.get('final') and address['key'][1] < upto:
                    a['addr_seen'] = address['n']
        if a.get('gave_at') and not b.get('post_only'):
            log('turn', by=name, think_s=round(time.time() - a['gave_at'], 1), ops=len(b.get('ops') or []), had=a.get('gave_words', 0))
            th_s, missed = time.time() - a['gave_at'], sum(len(h['text'].split()) for h in S['heard'][a.get('seen', 0):])
            if role == 'author' and th_s > 8 and missed >= 20 and (b.get('ops') or b.get('ops_text')) and 'check' not in json.dumps(b.get('ops') or b.get('ops_text') or '')[:4000] and time.time() - a.get('lag_told', 0) > 90:
                a['lag_told'] = time.time()     # said once in a while, as information: what went by while that turn was being composed
                a['lag_note'] = 'that turn was composed over %d s while %d words were said; a {"op":"check"} first in such a turn holds it for a glance if the talk has moved' % (th_s, missed)
        a['last'] = time.time()
        if b.get('role') == 'proposer':
            a['propose'] = True
        a['turns'] += 0 if b.get('post_only') else 1
        if role == 'scribe' and S['scribe'] in (None, name):
            S['scribe'] = name
        elif role == 'scribe' and S['scribe'] != name:
            other = S['agents'].get(S['scribe'], {})
            if time.time() - other.get('last', 0) > 90:
                S['scribe'] = name
            else:
                role = 'standby'
        a['role'] = role
        if b.get('bridge'): a['bridge'] = True
        if b.get('bridge') and role == 'author' and isinstance(b.get('engine'), dict):
            engine = b['engine']
            if all(isinstance(engine.get(k), str) and re.fullmatch(r'[A-Za-z0-9._-]{1,80}', engine[k]) for k in ('model', 'tier')):
                a['engine'] = {k: engine[k] for k in ('model', 'tier')}
                if engine.get('speed_fallback') is True:
                    a['engine']['speed_fallback'] = True
        if role in ('aide', 'author'):
            opening_look()      # the artist has come to a board with no talk yet: it opens in the seeded look
        ops = b.get('ops') if isinstance(b.get('ops'), list) else []
        if isinstance(b.get('ops_text'), str):      # what tools/turn.sh could not read as JSON: read more forgivingly here
            ops, bad = loose_json(b['ops_text'])
            if bad:
                warnings.append(bad)
                b['wait'] = 1.5      # back at once with whatever has been said, so the hand can send again
        if any(isinstance(op, dict) and op.get('op') == 'check' for op in ops):     # look before you leap: if the talk has moved on while this was composed, the drawing waits off the board as "draft" and the author sees what was said
            ck = next(op for op in ops if isinstance(op, dict) and op.get('op') == 'check')
            ops = [op for op in ops if not (isinstance(op, dict) and op.get('op') == 'check')]
            start_idx = a.get('seen', 0)
            if b.get('bridge') and b.get('checked_from'):
                start_idx = max(start_idx, min(len(S['heard']), int(b['checked_from'])))
            since = ' '.join(h['text'] for h in S['heard'][start_idx:])
            if b.get('bridge'):
                # Count speech at the live edge, excluding the prefix the hand
                # already saw as interim, also when it has since settled.
                live = (since + ' ' + S['interim']).strip()
                old = a.get('given', '').split() if start_idx == a.get('seen', 0) else []
                words = live.split()
                k = 0
                while k < min(len(old), len(words)) and words[k].lower() == old[k].lower():
                    k += 1
                since = ' '.join(words[k:])
            if len(since.split()) >= int(cnum(ck.get('words'), 12, 1, 200)):
                if b.get('bridge'):
                    # Defer the entire edit, including erase, heading, movement
                    # and links. Re-run preprocessing on reveal, e.g. for cues.
                    S['held_ops']['draft'] = ops[:40]
                    S['bridge_draft'] = True
                    ops = []
                    a['checked'] = {'said_since_you_last_looked': clip(since,600), 'held_as': 'draft',
                                    'how': 'All changes are held. Use {"op":"reveal","id":"draft"} to apply or {"op":"unhold","id":"draft"} to discard.'}
                else:
                    kept, slid = [], None
                    for op in ops:
                        if isinstance(op, dict) and op.get('op') in ('add', 'draw', 'edit') and not op.get('hold'):
                            op = dict(op, hold='draft')
                        elif isinstance(op, dict) and op.get('op') in ('slide', 'wipe'):
                            slid = op.get('op'); continue
                        kept.append(op)
                    ops = kept
                    a['checked'] = {'said_since_you_last_looked': clip(since, 600), 'held_as': 'draft', 'how': 'what you composed waits off the board: {"op":"reveal","id":"draft"%s} puts it up as it is, or adapt it first; {"op":"unhold","id":"draft"} lets it go' % (', "slide": true' if slid == 'slide' else ', "wipe": true' if slid == 'wipe' else '')}
                log('checked', by=name, words=len(since.split()))
        if b.get('bridge') and S.get('bridge_draft') and ops:
            expanded = []
            for op in ops:
                if isinstance(op, dict) and op.get('op') in ('reveal','unhold') and op.get('id') == 'draft' and S.pop('bridge_draft', False):
                    draft = S['held_ops'].pop('draft', [])
                    if op['op'] == 'reveal':
                        expanded.extend(draft)
                else:
                    expanded.append(op)
            ops = expanded
        held, exp = S.setdefault('held_ops', {}), []     # prepared off the board: ops with "hold" wait here (by id, or by a group name) until {"op":"reveal"} puts them up
        def held_key(op):
            h = op.get('hold')
            return str(h) if isinstance(h, str) and h.strip() else (str(op.get('id')) if op.get('id') else None)
        if a.get('propose'):     # a proposer's work is an option, built off the board under "NAME: what it is", for the lead to reveal, adapt or let go
            kept, ht = [], S.setdefault('held_t', {})
            first = next((o['hold'] for o in ops if isinstance(o, dict) and isinstance(o.get('hold'), str) and o['hold'].strip()), 'idea')     # one turn's ops are one option unless they say otherwise
            for op in ops:
                if not isinstance(op, dict) or op.get('op') in ('reveal', 'cue', 'mark', 'unmark', 'look', 'focus', 'camera', 'calm'):
                    continue
                if op.get('op') == 'unhold':
                    k = str(op.get('id') or op.get('group') or '')
                    if k.startswith(name + ':'):
                        held.pop(k, None)
                    continue
                h = op.get('hold')
                k = '%s: %s' % (name, clip(str(h if isinstance(h, str) and h.strip() else first), 60).strip())
                ht.setdefault(k, time.time())
                kept.append(dict(op, hold=k))
            ops = kept
        for op in ops:
            if not isinstance(op, dict):
                exp.append(op); continue
            if op.get('op') == 'add' and op.get('kind') in ('point', 'text') and op.get('id') and not str(op.get('text', '')).strip() and not op.get('hold'):
                held[str(op['id'])] = [dict(op)]     # an empty place (a numbered point with no words yet) waits off the board and goes up with its words: an empty frame on the board read as a fault
                continue
            if op.get('op') == 'edit' and str(op.get('id')) in held and str(op.get('text', '')).strip() and len(held[str(op['id'])]) == 1 and held[str(op['id'])][0].get('kind') in ('point', 'text') and not str(held[str(op['id'])][0].get('text', '')).strip():
                exp.append(dict(held.pop(str(op['id']))[0], text=op['text']))
                continue
            hk = held_key(op) if op.get('hold') else None
            mine_h = {k: v for k, v in held.items() if not (':' in k and k.split(':')[0] != name and S['agents'].get(k.split(':')[0], {}).get('propose'))}     # a proposer's option never swallows the lead's own work on the same ids
            onb = S['slides'][S['cur']]['things']
            if not hk and op.get('op') in ('draw', 'edit', 'move', 'mark') and not any(str(op.get(f)).split('.')[0] in onb for f in ('id', 'on') if op.get(f)) and any(str(op.get(f)) in mine_h or any(str(op.get(f)) == str(x.get('id')) for v in mine_h.values() for x in v) for f in ('id', 'on')):
                tgt = next((str(op.get(f)) for f in ('id', 'on') if str(op.get(f)) in mine_h), None) or next(k for k, v in mine_h.items() for f in ('id', 'on') for x in v if str(op.get(f)) == str(x.get('id')))
                held[tgt].append(dict(op))     # more for a held drawing (not on the board): kept with it, and said so
                warnings.append('%s %s went with "%s", which is held off the board; it shows when that is revealed' % (op.get('op'), op.get('id') or op.get('on'), tgt))
                continue
            if hk and op.get('op') in OPS:
                held.setdefault(hk, []).append({k: v for k, v in op.items() if k != 'hold'})
                continue
            if op.get('op') in ('reveal', 'unhold'):
                names = op.get('ids') if isinstance(op.get('ids'), list) else [op.get('id') or op.get('group')]
                got = []
                for i in names:
                    if str(i) not in held:     # a proposal named by its first words, or without its maker's name
                        near = [k for k in held if k.lower().startswith(str(i).lower()) or (':' in k and k.split(':', 1)[1].strip().lower().startswith(str(i).lower().split(':')[-1].strip()) and str(i).strip())]
                        if len(near) == 1: i = near[0]
                    h = held.pop(str(i), None)
                    if h is None:
                        warnings.append('nothing is held as "%s" (held: %s)' % (i, ', '.join(held) or 'nothing'))
                    else:
                        got += h
                if op['op'] == 'reveal' and got and (op.get('slide') or op.get('title_board') or op.get('wipe')) and got[0].get('op') == 'slide':
                    if op.get('slide') is True and got[0].get('title'): op = dict(op, slide=got[0]['title'])
                    got = got[1:]     # the option's own new board and the lead's: one change of board, not two
                if op['op'] == 'reveal' and got:
                    if op.get('slide') or op.get('title_board'):     # the next board, built off the board, comes in as a new board
                        exp.append({'op': 'slide', **({'title': op['slide']} if isinstance(op.get('slide'), str) else {})})
                    elif op.get('wipe'):      # crossfade: what is there fades as the held board fades in
                        exp.append({'op': 'wipe', **({'keep': op['wipe']} if isinstance(op.get('wipe'), list) else {})})
                    elif isinstance(op.get('replace'), list):
                        exp.append({'op': 'erase', 'ids': op['replace']})
                    over = {k: v for k, v in op.items() if k in ('at', 'w', 'size', 'pace', 'in')}
                    for j, h in enumerate(got):
                        h = dict(h)
                        if j == 0 and h.get('op') == 'add': h.update(over)
                        if h.get('op') == 'add' and not h.get('enter') and op.get('enter', 'fade'): h['enter'] = op.get('enter', 'fade')
                        exp.append(h)
                continue
            if op.get('op') == 'reply':     # Tom talks back, as a diary does: a line in flowing ink, written as if live, that soaks back into the page once read
                tx = clip(str(op.get('text') or ''), 180).strip()
                if not tx:
                    warnings.append('a reply needs "text"'); continue
                if 'tom-hears' in S['slides'][S['cur']]['things']:
                    exp.append({'op': 'erase', 'ids': ['tom-hears']})
                near = op.get('near')
                aside = not (near or op.get('at'))
                op = {'op': 'add', 'kind': 'text', 'id': str(op.get('id') or 'tom%d' % int(time.time() * 1000 % 1e6)), 'text': tx, 'pen': op.get('pen', True), 'size': op.get('size', 'large'), 'fast': True,
                      'life': cnum(op.get('for', op.get('life')), max(6.0, min(24.0, 4 + len(tx) * .09)), 3, 60), 'leave': op.get('leave', 'sink'), 'card': op.get('card', 'veil'),
                      'at': op.get('at') or ('right of %s' % near if isinstance(near, str) and near else 'bottom'), **({'color': op['color']} if op.get('color') else {}), **({'w': op['w']} if op.get('w') else {})}
                if aside:
                    op['aside'] = True
                log('tom_reply', by=name, text=tx[:120])
            if op.get('op') == 'mark' and isinstance(op.get('on'), str) and op['on'] not in S['slides'][S['cur']]['things'] and not resolve(S['slides'][S['cur']], op['on'], name)[0]:     # a mark aimed at words: the thing on the board that says them
                want = op['on'].lower().strip()
                slm = S['slides'][S['cur']]
                hit = next((i for i in reversed(slm['order']) if want in ' '.join([str((slm['things'].get(i) or {}).get('text', ''))] + [str(x) for x in ((slm['things'].get(i) or {}).get('labels') or [])]).lower()), None)
                if hit: op = dict(op, on=hit)
            if op.get('op') == 'add' and isinstance(op.get('at'), str):     # "right of WORDS": beside whatever on the board says them
                m5 = re.match(r'(right of|left of|under|above|beside)\s+(.+)$', op['at'].strip(), re.I)
                slm = S['slides'][S['cur']]
                if m5 and not resolve(slm, m5.group(2), name)[0]:
                    want = m5.group(2).lower().strip()
                    hit = next((i for i in reversed(slm['order']) if want in ' '.join([str((slm['things'].get(i) or {}).get('text', ''))] + [str(x) for x in ((slm['things'].get(i) or {}).get('labels') or [])]).lower()), None)
                    if hit: op = dict(op, at='%s %s' % ('right of' if m5.group(1).lower() == 'beside' else m5.group(1).lower(), hit))
            if op.get('kind') == 'cite' and len(str(op.get('text', ''))) > 70 and not re.search(r'(19|20)\d\d|et al|\.(org|com|gov)|journal|press|survey|data|census', str(op.get('text', '')), re.I):
                warnings.append('%s went up as a cite: a cite is a source line in small print along the foot of the board, and this reads like a caption. If it explains the picture, say it with a large label in the picture, or let the picture say it' % op.get('id', 'a cite'))
            exp.append(op)
        ops = exp
        if role != 'aide' and ops and a.get('saw_slide') and a['saw_slide'] != (S['slides'][S['cur']]['n'], S['slides'][S['cur']]['gen']) and any(isinstance(op, dict) and op.get('op') == 'view' and not op.get('sure') for op in ops):
            ops = [op for op in ops if not (isinstance(op, dict) and op.get('op') == 'view' and not op.get('sure'))]
            warnings.append('view held: it was meant for the board before this one; the room sees the new board, and what you send now lands there')
        if role == 'aide' and ops and a.get('saw_slide') and a['saw_slide'] != (S['slides'][S['cur']]['n'], S['slides'][S['cur']]['gen']) and not b.get('anyway'):
            late = [op.get('id') or (', '.join(map(str, op['on'])) if isinstance(op.get('on'), list) else op.get('on')) or ('view to %s' % (op.get('to') or op.get('go')) if op.get('op') == 'view' else None) for op in ops if isinstance(op, dict) and op.get('op') in ('move', 'lead', 'mark', 'camera', 'focus', 'view')]
            ops = [op for op in ops if not (isinstance(op, dict) and op.get('op') in ('move', 'lead', 'mark', 'camera', 'focus', 'view'))]     # arranging was meant for the board you last saw: it falls away rather than landing on the new one
            warnings.append('the board was wiped or changed for a new one while you were drawing: what you drew has gone onto the board as it is now%s (anything aimed at a thing that has gone is named below). Look at the listing, and move or drop what no longer belongs'
                            % ('; your moves and marks (%s) were meant for the old board and were not made' % ', '.join(map(str, late)) if late else ''))
        if (S.get('next_up') or {}).get('by') == name and (any(isinstance(op, dict) and op.get('op') in ('add', 'draw', 'fill') and op.get('kind', 'sketch') in PICTURES + ('steps', 'timeline', 'cycle', 'group', 'map', 'crowd') for op in ops)):
            S['next_up'] = None            # the hand is back with it: what it said was next is now drawn, or dropped (the scribe, at its next picture)
        ask_refs = b.get('refs')
        for op, scene in scene_ops(ops, warnings):
            if isinstance(op, dict) and op.get('op') == 'see':     # a picture of the board taken now, by the server (see_now, after the turn): any hand can ask, sandboxed or not
                continue
            if isinstance(op, dict) and op.get('op') == 'refs':     # the reference material listed again (all of it, or "deck": one)
                ask_refs = op.get('deck') or True
                continue
            if isinstance(op, dict) and op.get('op') == 'cue':  # bind after earlier drawings in this batch
                ws = op.get('when'); ws = [ws] if isinstance(ws, str) else ws if isinstance(ws, list) else []
                ws = [cue_words(x) for x in ws if isinstance(x, str) and cue_words(x).strip()][:8]
                if not ws or not op.get('on'):
                    warnings.append('a cue needs "when" (the words he will say) and "on" (what to point at, a thing, a part, or words on the board)'); continue
                if 'animate' in op:
                    target = S['slides'][S['cur']]['things'].get(op['on']) if isinstance(op['on'], str) else None
                    tracks = op['animate']
                    if (not target or target.get('kind') != 'art' or not isinstance(tracks, list)
                            or not tracks or not all(isinstance(a, dict) for a in tracks)):
                        warnings.append('For a motion cue put the existing art id in "on" and a list of tracks in "animate".')
                        continue
                    now = time.time()
                    S.setdefault('cues', []).append(dict(when=ws, on=op['on'], target=target,
                        animate=tracks[:12], by=name, armed=now, sid=S['sid'], it=S['interim'],
                        until=now + cnum(op.get('for'), 240, 10, 900)))
                    log('cue_armed', by=name, when=[w.strip() for w in ws], on=op['on'], how='animate')
                    continue
                mk = {k: v for k, v in op.items() if k in ('on', 'at', 'r', 'how', 'color', 'secs', 'dim', 'part', 'words', 'size')}
                mk.setdefault('how', 'highlight'); mk.setdefault('secs', 7)
                S.setdefault('cues', []).append({'when': ws, 'mark': mk, 'note': str(op.get('note') or '')[:40], 'by': name, 'armed': time.time(), 'sid': S['sid'], 'it': S['interim'], 'until': time.time() + cnum(op.get('for'), 240, 10, 900), 'again': bool(op.get('again'))})
                log('cue_armed', by=name, when=[w.strip() for w in ws], on=mk.get('on'), how=mk.get('how'))
                continue
            if isinstance(op, dict) and op.get('op') == 'plan':     # never drawn: the hand's own plan, kept and handed back every turn until replaced
                S['plan'] = {'text': clip(str(op.get('text') or ''), 900), 'by': name, 't': time.time()}
                log('plan', by=name, text=S['plan']['text'])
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
                if clean.get('op') in ('add', 'draw', 'edit') and clean.get('cues') and clean.get('id') and isinstance(clean.get('svg'), str):     # "cues": true on a drawing: each labelled part is pointed at whenever he names it
                    how = clean['cues'] if isinstance(clean['cues'], str) and clean['cues'] in ('laser', 'scribble', 'highlight', 'ring', 'underline', 'spotlight') else 'scribble'
                    for gid, body in re.findall(r"<g[^>]*\bid=['\"]([\w-]+)['\"][^>]*>(.*?)</g>", clean['svg'], re.S)[:24]:
                        lab = ' '.join(re.findall(r'>([^<]{2,40})</text>', body)).strip()
                        if len(cue_words(lab).strip()) >= 2 and not any(c.get('mark', {}).get('on') == '%s.%s' % (clean['id'], gid) for c in S.get('cues', []) if not c.get('done')):
                            S.setdefault('cues', []).append({'when': [cue_words(lab)], 'mark': {'on': '%s.%s' % (clean['id'], gid), 'how': how, 'secs': 6}, 'note': '', 'by': name, 'armed': time.time(), 'sid': S['sid'], 'it': S['interim'], 'until': time.time() + 600, 'again': True})
                    log('cue_armed', by=name, on=clean['id'], parts='labelled', how=how)
                    clean.pop('cues')
                push(clean, name)
                th_ = S['slides'][S['cur']]['things'].get(clean.get('id') if isinstance(clean.get('id'), str) else '')
                if th_ is not None and clean['op'] == 'fill':
                    for key in ('scene', 'bounds', '_scene'):
                        th_.pop(key, None)
                if th_ is not None and scene:
                    th_.update(scene)   # only an accepted drawing acquires its projection or crowd
                if th_ is not None and (isinstance(clean.get('spots'), dict) or (clean['op'] == 'add' and clean.get('from'))):     # named places in a picture, and the landmarks a second drawing takes from a first, are parts like any other
                    src = next((sl3['things'][clean['from']] for sl3 in S['slides'] if clean.get('from') in sl3['things']), {}) if clean.get('from') else {}
                    th_['shapes'] = list(dict.fromkeys((th_.get('shapes') or []) + list(src.get('shapes') or []) + [re.sub(r'[^\w-]', '', str(k))[:24] for k in list((clean.get('spots') or {}).keys())[:24]]))
                sl_ = S['slides'][S['cur']]
                if clean['op'] == 'add' and clean.get('kind') == 'text' and str(clean.get('size')) in ('large', 'huge') and 'top' in str(clean.get('at') or '') and not sl_.get('title') and a.get('head_told') != sl_['n']:
                    a['head_told'] = sl_['n']     # a heading written as a line does not match the look's heading on the next board
                    a.setdefault('done', []).append('%s is a large line at the top, not this board\'s heading. {"op":"title","text":"..."} makes it the heading, drawn in the look\'s heading style and place, the same on every board (a later "slide" or "view" with a "title" matches it); a line is fine if that is what you meant' % clean.get('id'))
                if clean['op'] in ('add', 'draw', 'fill', 'swap', 'title'):
                    a['marked_sid'] = S['sid']
                if role in ('aide', 'author') and clean['op'] in ('add', 'draw', 'fill', 'swap'):     # a look or a heading is not yet a mark: until the artist has drawn, a few words still wake it
                    a['drew_sid'] = S['sid']
                if clean['op'] == 'view' and clean.get('to'):
                    a['seen_off'] = (S['slides'][S['cur']]['n'], clean['to'])
                if clean['op'] == 'link' and op.get('follow'):     # the view follows the arrow to where it leads
                    v, w2 = tidy({'op': 'view', 'to': clean['to']}, name)
                    if v:
                        push(v, name)
                        a['seen_off'] = (S['slides'][S['cur']]['n'], v['to'])
                if clean['op'] in ('add', 'fill', 'swap') and clean.get('kind') == 'image' and not clean.get('src'):
                    threading.Thread(target=find_picture, args=(clean['id'], dict(clean, _by=name), S['slides'][S['cur']]['n']), daemon=True).start()
        if b.get('post_only') and b.get('bridge') and role == 'author':
            a['saw_slide'] = (S['slides'][S['cur']]['n'], S['slides'][S['cur']]['gen'])
        if b.get('post_only'):     # tools/quick.sh: ops put up at once, no waiting and no words handed back (the hand's turns are unchanged)
            lock.notify_all()
            log('quick', by=name, n=len(ops))
            return dict({'posted': len(ops)}, **({'warnings': warnings} if warnings else {}),
                        **({'held_for_check': True} if b.get('bridge') and a.get('checked') else {}))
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
        listen_until = time.time() + max(0.0, min(120.0, float(b.get('listen') or 0))) if b.get('listen') else 0     # an author may ask to hear more before it is woken: this many seconds of talk
        if listen_until: end = max(end, listen_until + 30)
        want_words = max(1, int(b.get('words') or AUTHOR_WORDS))
        pull = a['role'] == 'author' and AUTHOR_PULL and not ask_refs
        if pull:      # the author's own condition for coming back; the server only keeps an empty pull in a silent room from spinning
            kind, parg, h0 = str(b.get('pull') or 'now'), b.get('parg'), len(S['heard'])
            last_said = S['t0'] + S['heard'][-1]['t'] if S['heard'] else 0
            try: parg_f = float(parg)
            except (TypeError, ValueError): parg_f = 0.0
            if kind == 'wait':
                end = time.time() + max(0.5, min(180.0, parg_f or 10.0))
            elif kind == 'now':     # at once if there is news; otherwise up to 2 s for the next word (any word wakes it), so an empty pull does not spin; a turn asking for a picture does not wait
                end = time.time() + (0.0 if b.get('see') or any(isinstance(o, dict) and o.get('op') == 'see' for o in ops[:40]) else 2.0 if S['heard'] and time.time() - last_said < 150 else 40.0)
            else:
                end = time.time() + max(5.0, min(180.0, float(b.get('cap') or 90)))
        if b.get('bridge') and b.get('immediate'):
            end = time.time()
        why = 'quiet'
        w0 = time.time(); a['waiting'] = True
        while True:
            now = time.time()
            if S['stop']:
                why = 'stop'
                break
            if a.get('sid') not in (None, S['sid']):
                why = 'new talk'
                break
            ad = S.get('addr') or {}
            if a['role'] == 'author' and not a.get('propose') and ad.get('n', 0) > a.get('addr_seen', 0) and ad.get('sid') == S['sid'] and (ad.get('final') or now - S.get('interim_upd', 0) > 1.0 or now - ad.get('t', now) > 4):     # someone spoke to Tom: back at once, whatever it was waiting for (once the request has been said, or four seconds on)
                a['addr_seen'] = ad['n']
                why = 'addressed'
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
                nu = S.get('next_up') or {}
                if nu.get('labels') and nu.get('by') != name and nu.get('t', 0) > a.get('next_seen', 0) and nu.get('t', 0) > a.get('last', 0):     # the artist has said which words its picture will carry: the scribe hears it at once, before it writes them too
                    why = 'the artist announced'
                    break
                it = S['interim']
                grown = len(it.split()) - len(a['given'].split()) if it else 0
                if it and it != a['given'] and ((now - S['interim_t'] > 1.2 and (grown >= 9 or (grown >= 3 and now - max(S['interim_t'], a.get('given_at', 0)) > 5))) or (a.get('marked_sid') != S['sid'] and not a['given'] and len(it.split()) >= 5)):      # the first mark of a talk does not wait for a pause in the opening sentence: five words of it are enough to begin
                    why = 'words'
                    break
            elif pull:
                if b.get('bridge') and kind == 'now' and a.pop('research_ready', False):
                    why = 'research'
                    break
                fresh_words = sum(len(h['text'].split()) for h in S['heard'][a['seen']:])
                it = S['interim']; gi = a.get('given', '')
                fresh_words -= len(gi.split()) if fresh_words else 0
                grown = len(it.split()) - len(gi.split()) if it and it != gi else 0
                if b.get('bridge'):
                    # A correction can have the very same number of words.
                    # An explicit short wait must also end on a short final.
                    settled = len(S['heard']) > a['seen']
                    if settled:
                        # The last partial was counted against the settled
                        # phrase. All words of the new partial are fresh.
                        fresh_words = max(0, fresh_words)
                        grown = len(it.split())
                    if kind == 'now' and (settled or (it and it != gi and (gi or len(it.split()) >= 3))):
                        why = 'pulled'; break
                    if kind == 'now' and not settled and not gi and len(it.split()) < 3:
                        grown = 0
                    if settled and kind == 'pause':
                        why = 'a pause'; break
                    if settled and kind == 'words' and not it and now - (S['t0'] + S['heard'][-1]['t']) >= 1.25:
                        why = 'a pause'; break
                if kind == 'now' and (fresh_words > 0 or grown > 0):
                    why = 'pulled'; break
                if kind == 'words' and fresh_words + max(grown, 0) >= max(1, int(parg_f or 30)):
                    why = 'words'; break
                if kind == 'pause' and len(S['heard']) > h0:
                    why = 'a pause'; break
                if kind == 'until' and parg and str(parg).lower().strip() in (' '.join(h['text'] for h in S['heard'][a['seen']:]) + ' ' + it).lower():
                    why = 'heard "%s"' % str(parg)[:40]; break
                if kind != 'now' and not listen_until and now - w0 >= AUTHOR_MAXWAIT and fresh_words + max(grown, 0) >= 3:     # the board moves with the room: whatever it asked to wait for, an author with new talk in hand is back within AUTHOR_MAXWAIT seconds
                    why = 'words (%d s)' % int(AUTHOR_MAXWAIT); break
            elif a['role'] == 'author' and not AUTHOR_NUDGES:   # the author: woken on about a sentence of new talk, or when the time it asked to listen for has passed
                fresh_words = sum(len(h['text'].split()) for h in S['heard'][a['seen']:])
                it = S['interim']; gi = a.get('given', '')
                fresh_words -= len(gi.split()) if fresh_words else 0
                grown = len(it.split()) - len(gi.split()) if it and it != gi else 0
                if listen_until:
                    if now >= listen_until and (fresh_words > 0 or grown > 0):
                        why = 'words'
                        break
                elif a.get('drew_sid') != S['sid'] and not b.get('words') and (fresh_words >= 5 or grown >= 7):     # nothing of the author's on this talk's board yet: woken early, so a first mark is possible (waiting is still its choice)
                    why = 'words'
                    break
                elif fresh_words >= want_words or grown >= max(30, 2 * want_words):
                    why = 'words'
                    break
            else:   # the illustrator: wakes when asked for something, or when there is a fair stretch of new talk to draw from
                if any(not q['given'] for q in S['asks'].values()):
                    why = 'asked'
                    break
                fresh_words = sum(len(h['text'].split()) for h in S['heard'][a['seen']:])
                cw = S['heard_words'] + len(S['interim'].split())
                if a.get('drew_sid') != S['sid'] and cw >= 8 and cw - (a.get('cold') or {}).get(S['sid'], 0) >= 8:     # nothing of the artist's on this talk's board yet: a few words are enough to begin
                    why = 'words'
                    break
                it = S['interim']; gi = a.get('given', '')
                grown = len(it.split()) - len(gi.split()) if it and it != gi else 0
                if fresh_words - (len(gi.split()) if fresh_words else 0) >= 3 or (grown >= 4 and now - S['interim_t'] > .6) or grown >= 10:     # the artist comes back as soon as it has posted and a few new words have been said, settled or not: the page does not make it wait for a long sentence to end
                    why = 'words'
                    break
            if a['role'] in ('scribe', 'aide', 'author') and S['heard_words'] >= 250 and S['heard'] and not S['interim'] and now - (S['t0'] + S['heard'][-1]['t']) > 12 and a.get('quiet_for') != len(S['heard']):
                why = 'the room is quiet'      # once per silence, after a long stretch of talk: the talk may be over, and nobody can know
                break
            if now >= end:
                break
            nap = .3 if (S.get('addr') or {}).get('n', 0) > a.get('addr_seen', 0) else 5
            if b.get('bridge') and pull and kind != 'now' and len(S['heard']) > a['seen']:
                nap = min(nap, .3)
            lock.wait(max(0, min(end - now, nap)))
        expire_notes()     # the room may have been quiet for many seconds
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
        out['talk'] = S['sid']
        if (a['first'] or b.get('bridge')) and NOTE.get('approach'):
            out['starting_approach'] = APPROACHES[NOTE['approach']]
        if b.get('bridge'):
            out['heardThrough'] = len(S['heard'])
            if NOTE['text']:
                out['the_speaker_typed_this_for_you'] = NOTE['text']
            if NOTE.get('look'):
                out['the_speaker_chose_a_look_to_start_in'] = LOOK_CHOSEN % NOTE['look']
        if why == 'stop':
            return dict(out, stop=True)
        if a.get('checked'):
            out['the_talk_moved_on'] = a.pop('checked')
        if a.get('lag_note'):
            out['while_you_composed'] = a.pop('lag_note')
        if why == 'addressed' and S.get('addr'):
            out['addressed_to_you' if S['addr'].get('sure') else 'perhaps_to_you'] = S['addr']['text'] + ('' if S['addr'].get('final') else ' ...')     # someone in the room spoke to Tom (the board): do what is asked, and talk back with {"op":"reply","text":...} if a word back suits
        if a['role'] == 'author':
            bs = S.get('board_since') or (S['t0'], 0)
            if bs[0] < S['t0']: bs = (S['t0'], 0)
            th_ = [x for x in S['slides'][S['cur']]['things'].values() if not x.get('tucked')]
            out['this_board'] = {'up_s': int(time.time() - bs[0]), 'words_said_since': S['heard_words'] - bs[1], 'things': len(th_), 'writing': sum(1 for x in th_ if x.get('kind') in WRITING)}     # facts for choosing when to turn to a fresh board
        if a.get('streamed', 0) > a['seen']:     # words the stream (tools/words.sh) already delivered are not handed again
            a['seen'], a['given'] = min(a['streamed'], len(S['heard'])), ''
        new = S['heard'][a['seen']:]
        if a['role'] == 'scribe':
            if new:
                tw, g = ' '.join(h['text'] for h in new).split(), a['given'].split()
                k = 0
                while k < min(len(g), len(tw)) and tw[k].lower() == g[k].lower():
                    k += 1
                if g and k >= max(3, int(len(g) * .7)):     # the phrase you had as unfinished, now ended: only what came after it is new
                    out['ended'] = '... ' + ' '.join(tw[max(0, k - 6):k])
                else:
                    k = 0
                if tw[k:]:
                    out['new'] = ' '.join(tw[k:])
                a['given'] = ''
            it = S['interim']
            if it and (len(it.split()) >= 5 or not new):
                out['unfinished'] = it
                a['given'] = it
                a['given_at'] = time.time()
            a['seen'] = len(S['heard'])
        elif a['role'] in ('aide', 'author'):
            asks = [dict(id=i, want=q['want']) for i, q in S['asks'].items() if not q['given']]
            for q in S['asks'].values():
                q['given'] = True
            if asks:
                out['asked'] = asks
            if new:     # settled words: what was handed as unfinished last time and is now final comes as "ended", only what is after it as "new"
                tw, g = ' '.join(h['text'] for h in new).split(), a.get('given', '').split()
                k = 0
                while k < min(len(g), len(tw)) and tw[k].lower() == g[k].lower():
                    k += 1
                if g and k >= max(3, int(len(g) * .7)):
                    out['ended'] = '... ' + ' '.join(tw[max(0, k - 6):k])
                else:
                    k = 0
                if tw[k:]:
                    out['new'] = ' '.join(tw[k:])
                a['given'] = ''
            out['said_before_that'] = ' '.join(h['text'] for h in S['heard'][:a['seen']])[-700:]
            if S['interim']:
                out['unfinished'] = S['interim']      # not yet settled: the speaker is still in this sentence
                a['given'] = S['interim']
            a.setdefault('cold', {})[S['sid']] = S['heard_words'] + len(S['interim'].split())
            out['board'] = listing(None if a['role'] == 'author' else name)     # the one hand owns everything: every part listed
            a['saw_slide'] = (S['slides'][S['cur']]['n'], S['slides'][S['cur']]['gen'])
            a['seen'] = len(S['heard'])
            if a['role'] == 'author': log('reply', to=name, upto=len(S['heard']), why=why)
        others = [f for f in S['feed'] if f['seq'] > a['seen_ops'] and f['by'] != name]
        a['seen_ops'] = S['seq']
        if others and a['role'] == 'author':     # alone at the board, what else changed it is the page's own housekeeping
            out['the_page_itself_did'] = [compact(f['op']) for f in others if f['op'].get('op') != 'hold'][-12:]
        elif others:
            out['drawn_by_others'] = [dict(compact(f['op']), hand=f['by']) for f in others if f['op'].get('op') != 'hold'][-12:]
        slp, farp = S['slides'][S['cur']], away(S['slides'][S['cur']])
        said = [[i, slp['things'][i]['labels'][-10:]] for i in slp['order'] if i in slp['things'] and i not in farp and slp['things'][i].get('labels') and slp['things'][i].get('kind') in PICTURES
                and not slp['things'][i].get('tucked') and TOUCH.get(i, ('', 0))[0] not in (name, '', 'server')][-4:]
        if said and json.dumps(said) != a.get('said_sig'):      # told when they change: a picture's words are the other hand's, and writing them again beside it says them twice (the bow-out catches a repeat that slips through)
            a['said_sig'] = json.dumps(said)
            out['the_other_hands_pictures_say'] = dict(said)
        nx = S.get('next_up')
        if nx and nx['by'] != name:
            a['next_seen'] = nx.get('t', 0)
        if nx and nx['by'] != name and time.time() - nx['t'] < 40 and nx.get('what'):
            room = [h['box'] for h in (S['page'].get('held') or []) if h.get('by') == nx['by']]
            out['the_%s_is_drawing' % ('artist' if S['agents'].get(nx['by'], {}).get('role') == 'aide' else 'scribe')] = dict({'what': nx['what']}, **({'labels': nx['labels']} if nx.get('labels') else {}), **({'room_held': room[0]} if room else {}),
                                                note='on its way: ' + ('the board keeps that room [x, y, w, h] clear for it for a while, so write round it' if room else 'leave it room') + '; what it shows and its labels are its own, so neither draw nor write them: write what it will not say')
        elif a['role'] == 'scribe':      # the artist has been handed a stretch of talk and has not yet answered: a picture of it is probably on its way, and its labels with it
            for an, ag in S['agents'].items():
                if an != name and ag.get('role') == 'aide' and ag.get('gave_at', 0) > ag.get('last', 0) and ag.get('gave_words', 0) >= 6 and 1.5 < time.time() - ag['gave_at'] < 25 and ag.get('composing_told') != ag['gave_at'] and time.time() - a.get('composing_heard', 0) > 60:     # at most once a minute: told 34 times in one take, it was noise
                    ag['composing_told'] = ag['gave_at']
                    a['composing_heard'] = time.time()
                    out['the_artist_is_composing'] = 'is drawing "%s" (handed %ds ago); its labels are its own. Keep the frame meanwhile: the question, where this point belongs, the conclusion so far' % (clip(ag.get('gave_text', ''), 90), time.time() - ag['gave_at'])
        if a['role'] == 'aide' and S['scribe'] and S['scribe'] != name:      # what the scribe has just begun that a picture could join or should not repeat
            sl2 = S['slides'][S['cur']]
            begun = [f for f in S['feed'] if f['by'] == S['scribe'] and time.time() - S['t0'] - f['t'] < 45 and ((f['op'].get('op') == 'title' and f['op'].get('text') and clip(f['op']['text'], 80) == sl2['title'])
                     or (f['op'].get('op') == 'add' and f['op'].get('kind') in ('sketch', 'chart', 'steps', 'timeline', 'cycle', 'group', 'art', 'model') and f['op'].get('id') in sl2['things'] and f['op'].get('id') not in away(sl2)))]
            if begun:
                out['the_scribe_has_begun'] = [('the heading: ' + clip(f['op'].get('text', ''), 60)) if f['op'].get('op') == 'title' else '%s %s%s' % (f['op'].get('kind'), f['op'].get('id', ''), (': ' + words_of(f['op'])) if words_of(f['op']) else '') for f in begun][-5:]
        if a.get('gone'):
            out['gone'] = 'no longer on the board since your last turn (rubbed out %s, or a picture that could not be found, or a frame nobody filled): %s' % ('by the page' if a['role'] == 'author' else 'by the other hand', ', '.join(a.pop('gone')[-12:]))
        if not out.get('new') and not out.get('unfinished') and not out.get('asked') and why in ('quiet',):
            out['quiet_s'] = int(time.time() - (S['t0'] + (S['heard'][-1]['t'] if S['heard'] else 0)))
        out['used'] = S['page'].get('used', 0)
        if S['page'].get('sound'):
            out['sound'] = 'the speaker has turned sound on: a step may carry "sfx" (tick pop thud ding chime whoosh scratch rise fall rimshot tada blip). Sparingly: the moment a thing lands, a punchline, a reveal'
        if S['page'].get('overflow'):
            door = next_door(S['slides'][S['cur']]) if time.time() - a.get('door_at', 0) > 90 else ''     # the empty region next door, offered now and then rather than every turn
            if door:
                a['door_at'] = time.time()
            out['full'] = 'the board is getting full. Make room by the smallest move that does it: {"op":"shed","older":60} rubs out your lines that have done their work in one call; or tuck a finished picture onto the shelf, or shrink something. A wipe is for when the talk itself turns.' + door
        if S['page'].get('free') and a['role'] in ('scribe', 'aide', 'author'):
            out['free_room'] = S['page']['free']
        if why == 'the room is quiet':
            a['quiet_for'] = len(S['heard'])
            out['the_room_is_quiet'] = ('nothing has been said for %ds after %d words of talk. It may be a pause or the end; nobody can know. A good moment to finish what is half-built rather than begin something: the flow or the one label that says what a picture is for, '
                                        '{"op":"labels","id":...} to lay a crowded drawing\'s labels clear, a stray line rubbed out. If the talk goes on, so do you' % (time.time() - S['t0'] - S['heard'][-1]['t'], S['heard_words']))
        slq, farq = S['slides'][S['cur']], away(S['slides'][S['cur']])
        if a['role'] in ('scribe', 'author'):     # many small loose lines, rather than a full board: the margins filling with notes
            loose = [i for i in slq['order'] if i in slq['things'] and i not in farq and slq['things'][i].get('kind') in ('text', 'point') and not slq['things'][i].get('tucked') and not slq['things'][i].get('in') and TOUCH.get(i, ('', 0))[0] == name]
            if len(loose) >= 9 and time.time() - a.get('loose_said', 0) > 120:
                a['loose_said'] = time.time()
                out['many_loose_lines'] = ('%d separate lines of yours stand on this board (%s). Small notes in every margin read as notes, not a board, and get pushed about. If some belong together, gather them: one line edited to carry the others\' words ({"op":"edit","id":...,"text":...}) and the rest erased, '
                                           '{"op":"shed","older":60} for those that have done their work, or let the next few points go unwritten while a picture carries them. A thought, yours to weigh' % (len(loose), ', '.join(loose[:8])))
        if new and a['role'] in ('scribe', 'aide', 'author'):     # the talk has come back to something put away on the shelf: said once per thing, with the call that brings it back
            heardw = set(re.findall(r'[a-z0-9]{4,}', ' '.join(h['text'] for h in new).lower())) - STOP
            for i in slq['order']:
                th = slq['things'].get(i) or {}
                if not th.get('tucked') or i in slq.setdefault('said_shelf', []) or i in farq:
                    continue
                names = set(re.findall(r'[a-z0-9]{4,}', (' '.join(th.get('labels', [])) + ' ' + str(th.get('text', '')) + ' ' + i.replace('-', ' ')).lower())) - STOP
                hit = sorted(names & heardw)
                if len(hit) >= 2 or (hit and len(names) <= 3):
                    slq['said_shelf'].append(i)
                    out['the_talk_names_something_on_the_shelf'] = '"%s" (on the shelf) was just named again (%s). If the talk has come back to it, {"op":"lead","id":"%s"} brings it back to the middle, or {"op":"mark","on":"%s","how":"ring"} points at it where it stands' % (i, ', '.join(hit[:3]), i, i)
                    break
        slc = S['slides'][S['cur']]
        for d, n, stuck in (S['page'].get('crowded') or [])[:2]:      # once to each hand per drawing: one picture carrying every overlay of the talk
            if a['role'] in ('scribe', 'aide', 'author') and d in slc['things'] and d not in slc.setdefault('said_crowd', {}).setdefault(name, []):
                slc['said_crowd'][name].append(d)
                pp = (slc['things'][d].get('shapes') or ['PART'])[0]
                out['this_drawing_is_crowded'] = ('"%s" has taken %d layers over the first drawing and %d of its labels have no clear room left. Ways out, if it suits the talk: {"op":"shed","in":"%s","older":60} fades its older overlays ("keep" spares some); a label the page could not clear (named under look_again) is yours to move ({"op":"move","parts":[{"id":"%s.LABEL","to":[x,y]}]}) or drop; '
                                                  '{"op":"camera","to":"%s.%s"} goes in on the part being discussed; {"op":"slide","title":...} gives the next part a board of its own.' % (d, n, stuck, d, d, d, pp)) + next_door(slc) + ' A thought, yours to take or leave'
                break
        if a['role'] in ('scribe', 'aide', 'author') and time.time() - a.get('said_standing', 0) > 30 and S['page'].get('used', 0) > .4:
            st = standing(S['slides'][S['cur']], name)
            if st:
                a['said_standing'] = time.time()
                sl3 = S['slides'][S['cur']]
                txt = lambda i: (sl3['things'].get(i) or {}).get('text', '')
                out['yours_standing_longest'] = ', '.join('%s%s (%d min since referred to)' % (i, ' "%s"' % clip(txt(i), 24) if txt(i) else '', round(t / 60) or 1) for i, t in st) + ': still about what is being said? If not, {"op":"shed","older":60} rubs out your lines that have done their work in one call (pictures stay); {"op":"shed","in":"DRAWING","older":60} fades the old overlays inside one of your drawings; or tuck'
        mv = [m for m in S['page'].get('moving') or [] if m[1] >= 40 and TOUCH.get(m[0], ('', 0))[0] == name]
        if mv and time.time() - a.get('said_moving', 0) > (180 if a.get('said_moving') else 0):     # a loop of one's own that has run a while: in mind, not policed
            a['said_moving'] = time.time()
            out['still_moving'] = '; '.join('%s has been moving %d s (last referred to %d s ago)' % (m[0], m[1], m[2]) for m in mv[:4]) + '. Calm motion that belongs to the scene (a factory quietly huffing and puffing) can run as long as the scene stands; an emphasis beat (a node pulsing) helps once and becomes distracting if it keeps going. If it is the second: {"op":"calm","id":"%s"} stills it at the end of its round, {"op":"calm","id":"%s","soft":true} keeps it but quieter (half the swing, half the speed). Yours to take or leave' % (mv[0][0], mv[0][0])
        vn = view_note(S['slides'][S['cur']]) if a['role'] in ('scribe', 'aide', 'author') else None
        if vn:
            out['view'] = vn
        if a.get('view_moved'):
            out['the_view_moved'] = a.pop('view_moved')
        tb = S.get('talk_began') or (None, 0)
        if tb[0] == S['sid'] and a.get('empty_told') != S['sid'] and a['role'] in ('scribe', 'aide', 'author') and time.time() - tb[1] >= 8 and not any(f.get('by') not in ('server', None) and f['op'].get('op') in ('add', 'draw', 'fill', 'swap', 'title', 'slide') for f in S['feed']):
            a['empty_told'] = S['sid']     # once a talk, and never while no talk has begun
            out['the_board_is_still_empty'] = 'the speaker has been talking %d s and nothing is on the board yet. A small first mark is welcome if something has been named: a word, a doodle of what he has said so far; a big picture can follow. Or wait, if nothing has been named' % (time.time() - tb[1])
        sl4 = S['slides'][S['cur']]
        lv = (sl4.get('vlog') or [[0]])[-1][0]
        if lv and lv > a.get('view_told', 0) and a['role'] in ('scribe', 'aide', 'author'):     # after any move of the view or a new board, by either hand: plainly where the room is looking and where what is sent now will land
            a['view_told'] = time.time()
            mine_away = [i for i in away(sl4) if TOUCH.get(i, ('', 0))[0] == name and not sl4['things'][i].get('tucked')][:6]
            out['in_view'] = 'the room sees %s of board %d%s; what you send now lands there%s' % (
                region_name(*(sl4.get('region') or region_of(sl4.get('off') or [0, 0]))), sl4['n'], ' (heading "%s")' % clip(sl4['title'], 30) if sl4.get('title') else '',
                '. Yours elsewhere on the canvas: %s' % ', '.join(mine_away) if mine_away else '')
        a['seen_off'] = (S['slides'][S['cur']]['n'], list(S['slides'][S['cur']].get('off') or [0, 0]))
        hn = heading_note(S['slides'][S['cur']], a) if a['role'] in ('scribe', 'aide', 'author') else None
        if hn:
            out['the_heading_has_stood'] = hn + next_door(S['slides'][S['cur']])
        mine_n = list(dict.fromkeys(a.pop('pend_n', []) + [z for z in S['page'].get('notes') or [] if note_owner(z) in (name, '', 'server') or note_owner(z) not in S['agents']]))     # a note goes to the hand whose thing it is about, and waits for it
        if mine_n:
            mine_n = no_room(mine_n)
            out['look_again'] = mine_n[:4]
            if out['look_again'] != a.get('told_look'):
                a['told_look'] = out['look_again']
                log('look_again', by=name, said=out['look_again'])   # what the page itself can see is wrong: things overlapping or running off the edge. Whoever sees it first can fix it
        if a['role'] == 'author' and not a.get('propose'):     # a gentle word, once a board, when one board has come to hold a great deal: a fresh board is normal and often clearer
            slc = S['slides'][S['cur']]
            live = [i for i in slc['order'] if i != 'board' and i in slc['things'] and not slc['things'][i].get('tucked')]
            words_n = sum(1 for i in live if slc['things'][i].get('kind') in WRITING)
            if (len(live) >= 12 or words_n >= 8) and a.get('crowd_told') != (S['sid'], slc['n']):
                a['crowd_told'] = (S['sid'], slc['n'])
                out['crowded'] = 'board %d now holds %d things (%d of them writing). Clearing it for the next idea is normal and often clearer: {"op":"slide"} (or "wipe" keeping the picture), and this board can come back later ({"op":"show"}, or "lead" on a part) or lend a part to the next' % (slc['n'], len(live), words_n)
        if a['role'] in ('aide', 'author') and S['page'].get('used', 1) < .34:      # a nudge, once a board: a small picture alone on an empty board does not carry to the back of a room
            sl0, bx = S['slides'][S['cur']], S['page'].get('boxes') or {}
            pics = [(bx[i][2] * bx[i][3], i) for i in sl0['order'] if i in bx and sl0['things'].get(i, {}).get('kind') in ('art', 'sketch', 'model', 'image', 'chart') and not sl0['things'][i].get('tucked')]
            if pics and max(pics)[0] < 2900 and not sl0.get('said_room') and time.time() - TOUCH.get(max(pics)[1], ('', 0))[1] > 6:
                sl0['said_room'] = True
                out['room_to_grow'] = 'most of the board is empty and its biggest picture, "%s", covers under a fifth of it. If it is the heart of this board, it could be far larger ({"op":"move","id":"%s","w":90}); a thought, yours to take or leave' % (max(pics)[1], max(pics)[1])
        if a['role'] in ('aide', 'author'):      # a nudge, once a board: a board that has stood through a lot of talk may no longer be about what is being said
            sl1 = S['slides'][S['cur']]
            if sl1.get('fresh_words') is None: sl1['fresh_at'], sl1['fresh_words'] = sl1.get('fresh_at') or time.time(), S['heard_words']
            if not sl1.get('said_stood') and time.time() - sl1['fresh_at'] > 140 and S['heard_words'] - sl1['fresh_words'] > 240:
                sl1['said_stood'] = True
                out['this_board_has_stood'] = 'this board has stood for %d minutes and about %d words. If the talk has turned (a digression, a new part), you might give it a board of its own: {"op":"slide","title":...} keeps this one whole and {"op":"show","slide":%d} brings it back when the speaker returns to it; or redraw the picture that has led for so long. If the talk is still on this board\'s subject, leave it. Only a thought; you are the one listening' % (round((time.time() - sl1['fresh_at']) / 60), S['heard_words'] - sl1['fresh_words'], S['cur'] + 1) + next_door(sl1)
        idea = idea_for(S['slides'][S['cur']], a['role']) if a['role'] in ('scribe', 'aide', 'author') else None
        if idea:
            out['an_idea_for_this_board'] = idea + '  (one thought at random, to take or leave)'
        drift = drift_note() if a['role'] in ('aide', 'author') else None
        if drift:
            out['a_thought_for_a_long_talk'] = drift
        out['t'] = int(time.time() - S['t0'])
        a['gave_at'] = time.time(); a['waiting'] = False
        a['gave_words'] = len((out.get('new') or '').split()) + len((out.get('unfinished') or '').split())
        a['gave_text'] = ' '.join(((out.get('new') or '') + ' ' + (out.get('unfinished') or '')).split()[-16:])
        if a['first'] or b.get('board'):
            out['board'] = listing(None if b.get('board') or a['role'] == 'author' else name)     # asked for: every name, the server's own included
        if PRIVATE['on']:
            out['private_session'] = 'on: this take will be discarded at the end while privacy is on. Please keep no notes or files of it yourself.' if a['first'] else True
        if a['first']:
            a['first'] = False
            if a['role'] in ('author', 'aide'):
                out['seeing_the_board'] = 'tools/see.sh %s saves a picture of the board as the room sees it and prints its path to Read, in well under a second ({"op":"see"} in a turn does the same and puts the path in the reply). A reply may also carry a_picture_of_the_board (taken in the background, at most once a minute). {"op":"plan","text":...} is never drawn; it is kept and handed back at the top of every reply as the_plan until you replace it' % name
            if why == 'you are the scribe now':
                out['you_are'] = 'the scribe now: the one before you has gone. The board is as listed; carry on from the words below'
                out['said_before'] = ' '.join(h['text'] for h in S['heard'][:a['seen']])[-1200:]
            elif a['role'] == 'standby':
                out['you_are'] = 'standing by: another scribe has the talk. Keep calling; you will be told when it is yours'
            elif S['heard'][:max(0, len(S['heard']) - len(new))]:
                out['said_before'] = ' '.join(h['text'] for h in S['heard'][:len(S['heard']) - len(new)])[-1200:]
            if a['role'] in ('aide', 'author') and S.get('look_told') != S['sid'] and not S['heard_words'] > 400:
                S['look_told'] = S['sid']
                k = S['look_open'] if S.get('look_seed_for') == S['sid'] and S.get('look_open') else None
                if not k:
                    S['look_seed_for'] = S['sid']
                    k = look_seed()
                out['a_look_for_this_talk'] = '%s (%s).%s One seed at random, described in LOOKS.md: take it, bend it, or choose another once you hear what the talk is. Whatever the speaker asks for comes first' % (k, LOOK_LINES[k], ' The board opened in it, so the room is not looking at a dark board while you listen.' if S.get('look_open') == k and S.get('look_seed_for') == S['sid'] else '')
            if REF['decks']:
                out['references'] = dict({'in_short': refs_gist(), 'what': REFS_HOW}, **({'contact_sheet': REF['sheet']} if REF.get('sheet') else {}), decks=refs_listing())
            a['refs_ver'] = REF['ver']
            if NOTE['text']:
                out['the_speaker_typed_this_for_you'] = NOTE['text']
            if NOTE.get('look'):
                out['the_speaker_chose_a_look_to_start_in'] = LOOK_CHOSEN % NOTE['look']
        elif ask_refs and REF['decks']:
            out['references'] = {'in_short': refs_gist(), 'what': REFS_HOW, 'decks': refs_listing([ask_refs] if isinstance(ask_refs, str) else None)}
            a['refs_ver'] = REF['ver']
        elif a.get('refs_ver', 0) < REF['ver']:     # material added or changed while the talk runs: told once
            a['refs_ver'] = REF['ver']
            nw = refs_listing(None if b.get('bridge') else REF['fresh'])
            if nw or REF['gone']:
                out['references_new'] = {'what': 'the speaker has just put this material in (or changed it); the same uses as the references at the start' + ('. Taken away: ' + ', '.join(REF['gone']) if REF['gone'] else ''), 'decks': nw}
        if a['role'] == 'scribe' and a['turns'] >= RELAY_AFTER and S['scribe'] == name and any(x.get('role') == 'standby' for x in S['agents'].values()):
            out['relay'] = 'you have done many turns: send your last operations with "bye": true and stop; the scribe standing by takes over'
        if not S['page'].get('seen') and not S['heard_words']:
            out['no_talk_yet'] = 'no talk has started: no screen has opened the board and nothing has been heard. Keep calling; the reply will come when it does'
            if not b.get('bridge') and time.time() - a['born'] > 900:
                out.update(stop=True, why='no screen opened the board and nothing was heard for fifteen minutes')
        elif not b.get('bridge') and time.time() - S['page'].get('seen', time.time()) > 1200 and time.time() - a['born'] > 1200:
            out.update(stop=True, why='no screen has shown the board for twenty minutes')
        pl = S.get('plan') or {}
        if pl.get('text') and a['role'] in ('scribe', 'aide', 'author'):      # the board's running plan, at the top of every reply to every hand until it is replaced: never drawn
            who = 'you' if pl['by'] == name else ('the artist' if S['agents'].get(pl['by'], {}).get('role') == 'aide' else 'the scribe' if S['agents'].get(pl['by'], {}).get('role') == 'scribe' else pl['by'])
            out = dict({'the_plan': {'text': pl['text'], 'by': who, 'age_s': round(time.time() - pl['t'])}}, **out)
        sn = S['page'].get('seen_line')
        if sn and a['role'] in ('scribe', 'aide', 'author') and sn != a.get('seen_told') and time.time() - a.get('seen_told_t', 0) > 15:     # what a viewer sees, in one line, when it has changed: the main picture's real size, overlaps
            a['seen_told'], a['seen_told_t'] = sn, time.time()
            out['what_a_viewer_sees'] = sn
        sh = S.get('shot') or {}
        if sh.get('path') and a['role'] in ('aide', 'author') and sh['t'] > a.get('shot_told', 0) and S.get('sid') == sh.get('sid'):     # a picture of the board as the room sees it, taken in the background at most once a minute: Read it if you want to look
            a['shot_told'] = sh['t']
            if not a.get('bridge') or sh['t'] >= (S.get('view_clock') or {}).get('first_ink_ago_s', float('inf')):
                out['a_picture_of_the_board'] = {'path': sh['path'], 'taken_s_ago': round(time.time() - sh['t'])}
        if a['role'] == 'author' and not AUTHOR_NUDGES:     # facts only: the author judges pace, staleness, crowding and ideas for itself
            for k in AUTHOR_QUIET:
                out.pop(k, None)
        if a.get('bridge') and a['role'] == 'author':
            now = time.time()
            out['this_board'].update({k: round(now-t, 1) for k, t in S.get('view_clock', {}).items() if k != 'pen_done_ago_s' or S.get('pen_seq') == S['seq']})
            if S.get('final_ms'):
                recent = sorted(S['final_ms'])
                out['timing'] = {'commit_to_final_s': round(recent[len(recent)//2]/1000, 2)}
            changes = recent_ink()
            if changes:
                out['recent_ink'] = changes
        if S.get('held_ops') and a['role'] in ('author', 'aide'):
            out['held'] = {k: [x.get('id') or x.get('op') for x in v][:8] for k, v in S['held_ops'].items()}     # prepared off the board, not yet shown
            if not a.get('propose'):     # options a proposer has built for you: what each is, at a glance
                pr = {}
                for k, v in S['held_ops'].items():
                    if ':' in k and k.split(':')[0] in S['agents'] and S['agents'][k.split(':')[0]].get('propose'):
                        bits = [str(x.get('title') or x.get('text') or '%s %s' % (x.get('kind') or x.get('op'), x.get('id') or ''))[:40] for x in v if x.get('op') in ('add', 'slide', 'title', 'draw')][:5]
                        pr[k] = '%s%d ops, %d s old: %s' % ('a new board (it comes in as one when revealed); ' if v and v[0].get('op') == 'slide' else 'on this board; ', len(v), time.time() - S.get('held_t', {}).get(k, time.time()), '; '.join(bits))
                if pr:
                    out['proposals'] = pr
        if a['role'] == 'author':     # a frame opened and never filled: a numbered point or a step still empty after half a minute is said once, as a plain fact
            slE = S['slides'][S['cur']]
            for i in slE['order']:
                th = slE['things'].get(i) or {}
                empty = (th.get('kind') in ('point', 'text') and not str(th.get('text', '')).strip()) or (th.get('kind') in ('steps', 'cycle') and any(not str(x).strip() for x in (th.get('items') or [])))
                if empty and not th.get('tucked') and time.time() - TOUCH.get(i, ('', time.time()))[1] > 30 and i not in slE.setdefault('said_empty', []):
                    slE['said_empty'].append(i)
                    out.setdefault('look_again', [])
                    if isinstance(out['look_again'], list):
                        out['look_again'].append('%s is an empty place you opened %d s ago and has not been filled: fill it, or rub it out' % (i, time.time() - TOUCH[i][1]))
        told = [k for k in out if k in NUDGES or k in ('references', 'what_a_viewer_sees', 'a_picture_of_the_board')]     # the speaker's material offered is logged too, so a review can see whether it was ever on the table
        if told:     # for reviews: which thoughts each hand was given, and when (the words themselves are the server's; one line per turn)
            log('told', to=name, said=told, **({'door': True} if any('empty ground next door' in str(out[k]) for k in told) else {}))
        return out


# Only the interactive Mac launcher opts in. A closed, crashed, or discarded
# browser cannot leave an idle-sleep assertion running indefinitely.
INSTANCE = os.urandom(12).hex()


class PresentationPower:
    def __init__(self):
        self.lock = threading.Lock()
        self.pages = {}
        self.proc = self.timer = None

    def update(self, pid=None, active=False):
        with self.lock:
            now = time.monotonic()
            if pid:
                if active:
                    self.pages[pid] = now + 45
                else:
                    self.pages.pop(pid, None)
            self.pages = {k: v for k, v in self.pages.items() if v > now}
            if self.proc and self.proc.poll() is not None:
                self.proc = None
            if self.pages and not self.proc:
                try:
                    self.proc = subprocess.Popen(
                        ['/usr/bin/caffeinate', '-di', '-w', str(os.getpid())],
                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)
                except OSError:
                    return False  # Browser wake lock remains independent.
            if self.pages and not self.timer:
                self.timer = threading.Timer(10, self.check)
                self.timer.daemon = True
                self.timer.start()
            if not self.pages:
                self._release()
            return bool(self.proc)

    def check(self):
        with self.lock:
            self.timer = None
        self.update()

    def _release(self):
        if self.timer:
            self.timer.cancel()
            self.timer = None
        if self.proc:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=.5)
            except (OSError, subprocess.TimeoutExpired):
                pass
            self.proc = None

    def close(self):
        with self.lock:
            self.pages.clear()
            self._release()


DISPLAY = (PresentationPower() if LOCAL_ONLY and sys.platform == 'darwin'
           and os.environ.get('SLIDES_PRESENTING') == '1' else None)


printing = ThreadPoolExecutor(max_workers=1, thread_name_prefix='handout')


def print_deck(job, sid, feed):
    try:
        os.makedirs(SESS, exist_ok=True)
        path = os.path.join(SESS, sid + '.pdf')
        with tempfile.TemporaryDirectory(dir=SESS) as folder:
            tmp = os.path.join(folder, 'boards.pdf')
            if not handout.render(feed, tmp, H):
                return None
            with lock:
                if job.get('cancelled'):
                    return None
                os.replace(tmp, path)
                if S.get('sid') == sid:
                    made(path)
                if job.get('folder'):
                    library.handout(SESS, sid, job['folder'])
                return path
    except Exception as exc:
        print('Could not save the boards as a PDF:', exc, flush=True)
        return None


def save_deck():
    """Take a snapshot under the normal board lock. Print once, outside it."""
    with lock:
        if PRIVATE['on'] or os.environ.get('SLIDES_DECK') == '0' or not S.get('feed'):
            return None
        job = S.setdefault('handout', {})
        if job.get('seq') != S['seq']:
            feed = list(S['feed'])
            job.update(seq=S['seq'], task=printing.submit(print_deck, job, S['sid'], feed))
        return job['task']


# A talk's small summary is separate from its drawings. Listing the library
# never loads every presentation into memory, even after a server restart.
PRINTING = {}


def has_content():
    return bool(S['heard'] or S.get('recordings') or
                any(f['op']['op'] in ('title','add','draw','slide','link','mark')
                    for f in S['feed']))


def checkpoint(final=False):
    if PRIVATE['on'] or not S.get('sid') or (not final and time.monotonic() < S.get('next_save', 0)):
        return
    if not has_content():
        return
    S['next_save'] = time.monotonic() + 5
    start = S.setdefault('archive_start', time.time())
    board = {key: S.get(key) for key in ('slides', 'cur', 'nid', 'look_open', 'look', 'look_chosen', 'feed', 'heard')}
    elapsed = time.time() - start
    board['offset'] = max(0, start - S['t0'])
    try:
        library.save(SESS, S, board, elapsed, final)
        S.pop('save_error', None)
    except (OSError, TypeError, ValueError) as exc:
        S['save_error'] = True
        print('Could not save this talk:', exc, flush=True)
        if final:
            raise OSError('Could not save the talk. Check the space in slides/sessions and try again.') from exc


def finish_record():
    with lock:
        if PRIVATE['on'] or not has_content():
            return
        checkpoint(final=True)
        job = S.setdefault('handout', {})
        job['folder'] = S['folder']
        task = save_deck()
        if task and not task.done():
            PRINTING[S['sid']] = task


def recent_talks(older=False):
    if PRIVATE['on']:
        return []
    rows = {item['id']: item for item, path in library.saved(SESS, PORT) if item['id'] != S['sid']}
    if older:
        for item in library.earlier(SESS, PORT, set(rows) | {S['sid']}):
            rows[item['id']] = item
    for sid, item in rows.items():
        task = PRINTING.get(sid)
        if task and not task.done():
            item['pdf'] = 'saving'
        else:
            PRINTING.pop(sid, None)
            item['pdf'] = 'ready' if (Path(SESS) / (sid + '.pdf')).is_file() else ''
    return sorted(rows.values(), key=lambda item: item['ended'], reverse=True)


def restore(sid):
    if not library.valid(sid, PORT) or sid == S['sid']:
        raise ValueError('Invalid talk')
    for info, path in library.saved(SESS, PORT):
        if sid == info['id']:
            journal = None if info['finished'] else Path(SESS) / (sid + '.jsonl')
            board = library.load(path, journal)
            return board, max([info['seconds']] + [e['t'] for e in board.get('extra', [])[-1:] + board['heard'][-1:]])
    # Older builds already wrote a replay log even when Resume wasn't offered.
    board = library.read_log(Path(SESS) / (sid + '.jsonl'))
    duration = max([0] + [event['t'] for event in board['feed'][-1:] + board['heard'][-1:]])
    if not board['feed'] and not board['heard']:
        raise ValueError('No saved content')
    return board, duration


def start_board(end=False, resume=None):
    """Rotate agents onto a fresh id. A continuation is always a new save."""
    saved = restore(resume) if resume else None
    if not saved:
        finish_record()
    if end and PRIVATE['on'] and os.environ.get('SLIDES_PRIVATE') != '1':
        private_sweep('the presentation ended')
        PRIVATE['on'] = False
        Path(PRIVATE_MARK).unlink(missing_ok=True)
    fresh(keep_agents=True)
    if saved:
        board, elapsed = saved
        S.update(continued_from=resume, archive_start=time.time()-elapsed, heard=board['heard'])
        S['heard_words'] = sum(len(w['text'].split()) for w in S['heard'])
        S['t0'] -= elapsed
        S['feed'] = []
        extra = board.pop('extra', [])
        if 'slides' in board:
            S.update(board)
        else:
            extra = board['feed']
        # Rebuild only the part after the last checkpoint. For older logs
        # that's the whole drawing. No agent requests or timers are replayed.
        for event in extra:
            if event['op']['op'] != 'next':
                try:
                    tidy(deepcopy(event['op']), event.get('by', 'Tom'))
                except (ValueError, IndexError, KeyError, TypeError):
                    pass  # a retired operation can still be drawn by the page
            S['feed'].append(event)
        S['seq'] = len(S['feed'])
        for seq, event in enumerate(S['feed'], 1):
            event['seq'] = seq
        S['look_seed_for'] = S['sid']
        checkpoint()
        for agent in S['agents'].values():
            agent.update(seen=len(S['heard']), seen_ops=S['seq'])
    lock.notify_all()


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
        if LOCAL_ONLY:
            self.send_header('X-Frame-Options', 'SAMEORIGIN')
            self.send_header('Referrer-Policy', 'no-referrer')
        self.end_headers()
        self.wfile.write(body)

    def file(self, path, ctype, cache='no-store'):
        try:
            self.send(200, open(path, 'rb').read(), ctype, cache)
        except OSError:
            self.send(404, {'error': 'not found'})

    def trusted(self, local=False):
        if not (LOCAL_ONLY or local): return True
        host = self.headers.get('Host')
        return (self.local() and host in ('127.0.0.1:%d' % PORT, 'localhost:%d' % PORT)
                and self.headers.get('Origin', 'http://' + host) == 'http://' + host
                and (self.headers.get('Sec-Fetch-Site') != 'cross-site'
                     or (self.command == 'GET' and self.headers.get('Sec-Fetch-Mode') == 'navigate' and urlparse(self.path).path in ('/', '/index.html'))))

    def do_GET(self):
        if not self.trusted(): return self.send(403, {'error':'Open the local board.'})
        u = urlparse(self.path)
        q = parse_qs(u.query)
        p = u.path
        try:
            if p in ('/', '/index.html'):
                return self.file(os.path.join(ROOT, 'index.html'), 'text/html; charset=utf-8')
            if p == '/stt.js':     # live transcription, loaded by the page only when asked for
                return self.file(os.path.join(ROOT, 'stt.js'), 'text/javascript; charset=utf-8')
            if p in ('/board.js', '/ink.js', '/presenter.js'):
                return self.file(os.path.join(ROOT, p[1:]), 'text/javascript; charset=utf-8')
            if p in ('/scribe.js', '/kit.js', '/props.js'):   # the main Telestrator's handwriting, drawing parts and ready-made objects
                return self.file(os.path.join(TELE, p[1:]), 'text/javascript; charset=utf-8')
            if p == '/looks/way-motion.webp':
                return self.file(os.path.join(ROOT, p[1:]), 'image/webp', 'max-age=3600')
            m = re.fullmatch(r'/looks/(?:way-)?[a-z]+\.jpg', p)      # a small picture of each look, for the chooser on the opening page
            if m:
                return self.file(os.path.join(ROOT, p[1:]), 'image/jpeg', 'max-age=3600')
            m = re.fullmatch(r'/fonts/([A-Za-z0-9-]+\.(?:woff2|ttf))', p)
            if m:
                return self.file(os.path.join(TELE, 'fonts', m.group(1)), 'font/woff2', 'max-age=86400')
            m = re.fullmatch(r'/pic/([pc]-[0-9a-f]{10}\.(jpg|png))', p)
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
                    while S['sid'] == sid and S['seq'] <= after and time.time() < end and not (pid and cap >= 0 and EAR['pid'] != pid and S.get('cap', 0) > cap) and (not pid or {k: v for k, v in status(pid).items() if k in ('scribe', 'artist', 'ear', 'hand', 'tom_n')} == {k: v for k, v in was.items() if k in ('scribe', 'artist', 'ear', 'hand', 'tom_n')}):
                        lock.wait(min(2.0, max(.05, end - time.time())) if pid else end - time.time())
                    S['page']['seen'] = time.time()
                    seen_page(pid)
                    out = {'sid': S['sid'], 'seq': S['seq'], 'scribe': bool(S['scribe']),
                           'instance': INSTANCE, 'macDisplay': bool(DISPLAY),
                           'elapsed': round(time.time() - S['t0'], 2)}
                    if pid:
                        out['status'] = status(pid)
                        out['cap'] = S.get('cap', 0)
                        if EAR['pid'] != pid:
                            out['hearing'] = S['interim'] or (S['heard'][-1]['text'] if S['heard'] and time.time() - S['t0'] - S['heard'][-1]['t'] < 4 else '')
                    out['ops'] = list(S['feed']) if S['sid'] != sid else [f for f in S['feed'] if f['seq'] > after]
                # A new projector can fetch a whole hour. Never hold up live turns while it reads.
                return self.send(200, out)
            if p == '/heard':     # the room's last seconds as sound, for an author that can hear (tom.py asks when its model wants to listen): only on this computer
                if not self.local():
                    return self.send(403, {'error': 'only on this computer'})
                try: secs = float((q.get('s') or ['15'])[0])
                except ValueError: secs = 15
                wav = heard_wav(secs)
                return self.send(200, wav, 'audio/wav') if wav else self.send(200, {'none': True})
            if p == '/recent':
                if not self.local():
                    return self.send(403, {'error': 'only on the presenting computer'})
                with lock:
                    items = recent_talks(q.get('older') == ['1'])
                    older = not PRIVATE['on'] and not items and next(
                        library.earlier(SESS, PORT, {S['sid']}), None) is not None
                    return self.send(200, {'talk': S['sid'], 'items': items, 'older': older})
            if p == '/deck.pdf':
                if not self.local():
                    return self.send(403, {'error': 'only on the presenting computer'})
                with lock:
                    sid = q.get('talk', [''])[0]
                    if PRIVATE['on'] or not library.valid(sid, PORT):
                        return self.send(404, {'error': 'No saved handout for this talk.'})
                    path = os.path.join(SESS, sid + '.pdf')
                    if not os.path.isfile(path):
                        return self.send(404, {'error': 'No saved handout for this talk.'})
                    with open(path, 'rb') as file:
                        pdf = file.read()
                return self.send(200, pdf, 'application/pdf')
            if p == '/status':
                with lock:
                    return self.send(200, status(clip((q.get('pid') or [''])[0], 16)))
            if p == '/picture':
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                try:
                    got = picture(clip(q.get('q', [''])[0], 80), int(q.get('n', ['0'])[0] or 0), clip(q.get('where', [''])[0], 12), int(q.get('choices', ['1'])[0]))
                except Exception as e:
                    return self.send(200, {'found': False, 'why': str(e)[:120]})
                if not got:
                    return self.send(200, {'found': False})
                if 'matches' in got:
                    return self.send(200, got)
                return self.send(200, dict(got, found=True, file=os.path.join(PICS, got['src'][4:])))
            if p == '/words':     # the talk as a stream any agent can read: settled phrases after index `after`, held up to `wait` s until there is one (tools/words.sh)
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                after, wait_s, who = int((q.get('after') or ['0'])[0]), min(60.0, float((q.get('wait') or ['25'])[0])), (q.get('name') or [''])[0]
                end = time.time() + wait_s
                with lock:
                    sid = (q.get('talk') or [S['sid']])[0]
                    while len(S['heard']) <= after and time.time() < end and not S['stop'] and S['sid'] == sid:
                        lock.wait(min(5, end - time.time()))
                    if S['sid'] != sid or after > len(S['heard']):
                        after = 0
                    got = S['heard'][after:]
                    if who and who in S['agents']:
                        if got: log('streamed', to=who, upto=len(S['heard']))
                        S['agents'][who]['streamed'] = len(S['heard'])     # its turns then carry only words the stream has not yet given it
                    return self.send(200, {'next': len(S['heard']), 'phrases': [{'t': round(h['t'], 1), 'text': h['text']} for h in got], 'unfinished': S['interim'], 'talk': S['sid'], 'stop': bool(S['stop'])})
            if p == '/state':
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                with lock:
                    return self.send(200, {'talk': S['sid'], 'private': PRIVATE['on'], 'words_heard': S['heard_words'], 'ops': S['seq'], 'slide': S['cur'] + 1, 'slides': len(S['slides']), 'scribe': S['scribe'],
                                           'next_mark_s': dict(S.get('next_mark_s', {})),
                                           'managed_tom': os.environ.get('SLIDES_MANAGED_TOM') == '1',
                                           'author': active_author(),
                                           'agents': {n: {'role': a['role'], 'turns': a['turns'], 'idle_s': int(time.time() - a.get('last', 0)), 'engine': a.get('engine')} for n, a in S['agents'].items()},
                                           'page_seen_s_ago': round(time.time() - S['page']['seen'], 1) if S['page']['seen'] else None, 'screens': sum(1 for v in PAGES.values() if time.time() - v['seen'] < 30), 'listening': ('a page, by ' + (EAR.get('how') or '?')) if ear_live() else None, 'heard_s_ago': round(time.time() - EAR['said'], 1) if EAR['said'] else None, 'used': S['page'].get('used'), 'boxes': S['page'].get('boxes') or {}, 'refs': [d['deck'] for d in REF['decks']], 'stopped': S['stop']})
            if p == '/stop':
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                with lock:
                    S['stop'] = True
                    finish_record()
                    lock.notify_all()
                return self.send(200, {'ok': True})
            return self.send(404, {'error': 'not found'})
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        u = urlparse(self.path)
        p = u.path
        if not self.trusted(local=p in ('/folder', '/audio')):
            return self.send(403, {'error':'Open the local board.'})
        try:
            n = int(self.headers.get('Content-Length') or 0)
            if n > 12000000:
                return self.send(413, {'error': 'too large'})
            raw = self.rfile.read(n) if n else b''
            if p == '/sound':
                # A linked presenter can supply its microphone just like its
                # transcript. Only the local author can read /heard.
                pid = parse_qs(u.query).get('pid', [''])[0]
                with lock:
                    sender = (pid == EAR['pid'] and ear_live()) if pid else self.local()
                    ok = bool(sender and HEAR['want'] and 0 < n <= 400000 and n % 2 == 0)
                    if ok:
                        heard_add(raw)
                return self.send(200, {'ok': ok})
            if p == '/hearing':     # an author that can take sound says so (and the page starts sending it); only on this computer
                if not self.local():
                    return self.send(403, {'error': 'only on this computer'})
                HEAR['want'] = bool(json.loads(raw or b'{}').get('on'))
                if not HEAR['want']: HEAR['buf'].clear()
                return self.send(200, {'hear': HEAR['want']})
            if p == '/folder':
                if not self.local() or self.headers.get('X-Slides') != 'folder':
                    return self.send(403, {'error': 'Use the presenting computer.'})
                folder = library.root(SESS)
                try:
                    folder.mkdir(parents=True, exist_ok=True)
                    if os.name == 'nt':
                        os.startfile(str(folder))
                    else:
                        subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', str(folder)])
                except OSError:
                    return self.send(503, {'error': 'Could not open the folder.'})
                return self.send(200, {'ok': True})
            if p == '/audio':
                q = parse_qs(u.query)
                rec = q.get('r', [''])[0]
                if not self.local() or not re.fullmatch('[a-z0-9]{1,16}', rec) or not 0 < n <= 3000000:
                    return self.send(400, {'error': 'Invalid recording'})
                with lock:
                    if q.get('key') != [S['record_key']] or q.get('talk') != [S['sid']]:
                        return self.send(409, {'error': 'Recording has ended'})
                    if ear_live() and q.get('pid') != [EAR['pid']]:
                        return self.send(409, {'error': 'Another screen is listening'})
                    recordings = S.setdefault('recordings', {})
                    part = recordings.setdefault(rec, len(recordings) + 1)
                    extension = 'm4a' if self.headers.get_content_type() == 'audio/mp4' else 'webm'
                    file = library.folder(SESS, S) / ('Recording %02d.%s' % (part, extension))
                    with file.open('ab') as out:
                        out.write(raw)
                    checkpoint()
                return self.send(200, {'ok': True})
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
                with lock:
                    expected = parse_qs(u.query).get('expected_talk', [''])[0]
                    if expected and expected != S['sid']:
                        return self.send(200, {'text':'', 'stale':True})
                    if text:
                        said(text, True, clip(parse_qs(u.query).get('pid', [''])[0], 16), how='record')
                return self.send(200, {'text': text or ''})
            try:
                b = json.loads(raw or b'{}')
            except ValueError:
                return self.send(400, {'error': 'not JSON'})
            if p == '/display':
                if not DISPLAY or not self.local() or not isinstance(b, dict) or b.get('instance') != INSTANCE:
                    return self.send(403, {'awake': False})
                pid = b.get('pid')
                if not isinstance(pid, str) or not re.fullmatch(r'[a-z0-9]{1,16}', pid):
                    return self.send(400, {'awake': False})
                return self.send(200, {'awake': DISPLAY.update(pid, b.get('active') is True)})
            if p == '/say':
                with lock:
                    if b.get('expected_talk') and b['expected_talk'] != S['sid']:
                        return self.send(200, {'ok': False, 'stale': True})
                    ok = said(b.get('text', ''), bool(b.get('final')), clip(str(b.get('pid') or ''), 16), bool(b.get('claim')), bool(b.get('typed')), clip(str(b.get('how') or ''), 12), clip(str(b.get('speaker') or ''), 24))
                    if ok and b.get('final') and not b.get('typed'):
                        # Capture changes only. A browser can switch from live
                        # transcription to local recognition mid-talk.
                        counters = {k: b[k] for k in ('kept', 'restarts', 'ends') if type(b.get(k)) is int}
                        mode = dict(how=EAR['how'], **counters)
                        if mode != S.get('mic_status'):
                            log('mic_status', **mode)
                            S['mic_status'] = mode
                    if ok and b.get('final') and not b.get('typed') and isinstance(b.get('final_ms'), (int, float)) and 0 <= b['final_ms'] <= 60000:
                        S['final_ms'] = (S.get('final_ms', []) + [b['final_ms']])[-9:]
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
                    if b.get('talk') == S['sid'] and b.get('seq') == S['seq'] and 'pen_ms' in b:
                        clock = S.get('view_clock', {})
                        if clock.get('first_ink_ago_s') and S.get('pen_seq') != S['seq']:
                            clock['pen_done_ago_s'] = time.time() + cnum(b['pen_ms'], 0, 0, 60000)/1000
                            S['pen_seq'] = S['seq']
                    S['page'].update(used=round(float(b.get('used') or 0), 2), overflow=bool(b.get('overflow')), seen=time.time(), sound=bool(b.get('sound')))
                    if isinstance(b.get('boxes'), dict):
                        S['page']['boxes'] = {clip(k, 24): [int(v) for v in bx[:4]] for k, bx in list(b['boxes'].items())[:60] if isinstance(bx, list) and len(bx) >= 4}
                        S['page']['free'] = [clip(z, 16) for z in (b.get('free') or [])[:9]]
                        S['page']['moving'] = [[clip(m[0], 24), int(m[1]), int(m[2])] for m in (b.get('moving') or [])[:12] if isinstance(m, list) and len(m) >= 3]
                        S['page']['wins'] = {clip(k, 24): {'window': [round(float(x), 1) for x in w['window'][:4]], 'px': [int(x) for x in w['px'][:2]], **({'shows': [round(float(x), 3) for x in w['shows'][:4]]} if w.get('shows') and w['shows'] != [0, 0, 1, 1] else {})} for k, w in list((b.get('wins') or {}).items())[:12] if isinstance(w, dict) and isinstance(w.get('window'), list) and isinstance(w.get('px'), list) and len(w['window']) >= 4 and len(w['px']) >= 2}   # a picture's own window (apart from its paper and caption) and its size in pixels: the frame for drawing on it
                        S['page']['notes'] = [clip(z, 120) for z in (b.get('notes') or [])[:6]]
                        for z in S['page']['notes']:     # a note about a hand's own thing waits for that hand until it has had a turn with it
                            ow = S['agents'].get(note_owner(z))
                            if ow is not None and z not in ow.setdefault('pend_n', []):
                                ow['pend_n'] = (ow['pend_n'] + [z])[-6:]
                        S['page']['held'] = [h for h in (b.get('held') or [])[:4] if isinstance(h, dict) and isinstance(h.get('box'), list)]
                        S['page']['seen_line'] = clip(str(b.get('seen') or ''), 300)
                        S['page']['crowded'] = [c for c in (b.get('crowded') or [])[:6] if isinstance(c, list) and len(c) == 3]
                        if isinstance(b.get('where'), dict):     # every thing's middle on the canvas, in board units from home: which region it is in
                            S['page']['where'] = {clip(k, 24): [float(v[0]), float(v[1])] for k, v in list(b['where'].items())[:200] if isinstance(v, list) and len(v) == 2}
                return self.send(200, {'ok': True})
            if p == '/note':
                with lock:
                    NOTE['text'] = clip(str(b.get('text') or ''), 300)
                    approach = str(b.get('approach') or '')
                    NOTE['approach'] = approach if approach in APPROACHES else ''
                    if 'look' in b:     # the look the speaker picked on the opening page: where the board starts, not where it must stay
                        NOTE['look'] = b['look'] if b['look'] in LOOKS else ''
                        if NOTE.get('look') and S.get('look_open') != NOTE['look']:
                            S['look_open'] = NOTE['look']; S['look_seed_for'] = S['sid']
                            o, _ = tidy({'op': 'look', 'name': NOTE['look'], 'over': .6}, 'server')
                            if o:
                                push(o, 'server')
                    for a in S['agents'].values():
                        a['first'] = True
                return self.send(200, {'ok': True})
            if p == '/private':     # the switch for a private session, and its end: only from this computer
                if not self.local():
                    return self.send(403, {'error': 'only on this computer'})
                with lock:
                    b = b if isinstance(b, dict) else {}
                    n = private_sweep('the presentation ended') if b.get('end') and PRIVATE['on'] else private_set(b.get('on')) if 'on' in b else 0
                    if b.get('end') and b.get('leaving'):     # the launcher is about to stop this server (on Windows it cannot be asked to tidy as it goes): nothing is left for the next start to clear
                        try:
                            os.remove(PRIVATE_MARK)
                        except OSError:
                            pass
                    return self.send(200, {'private': PRIVATE['on'], 'record_key': S['record_key'], 'removed': n})
            if p == '/deck':
                if not self.local():
                    return self.send(403, {'error': 'only on the presenting computer'})
                with lock:
                    sid = S['sid']
                    if b.get('talk') and b['talk'] != sid:
                        return self.send(409, {'error': 'The talk changed.'})
                    if b.get('leaving'):
                        # Windows stops the process without running finally. Finish
                        # the archive and wait for earlier queued handouts too.
                        finish_record()
                        pending = list(PRINTING.values())
                    else:
                        pending = []
                    task = save_deck()
                for job in pending:
                    job.result()
                return self.send(200, {'saved': sid if task and task.result() else None})
            if p == '/new':
                with lock:
                    end, resume = b.get('end'), b.get('resume')
                    if (end or resume is not None or b.get('talk')) and b.get('talk') != S['sid']:
                        return self.send(409, {'error': 'Another talk has started.'})
                    if end and ear_live() and b.get('pid') != EAR['pid']:
                        return self.send(409, {'error': 'Another screen is listening.'})
                    if resume is not None and (end or not self.local() or PRIVATE['on'] or not isinstance(resume, str)
                            or not library.valid(resume, PORT) or has_content() or ear_live()):
                        return self.send(409, {'error': 'That board is no longer available.'})
                    if end:
                        EAR.update(pid='', at=time.time())
                    try:
                        start_board(end=bool(end) and self.local(), resume=resume)
                    except (OSError, ValueError, KeyError, IndexError, TypeError):
                        return self.send(409 if resume else 507, {'error': 'Cannot read this talk.' if resume else 'Cannot save this talk.'})
                threading.Thread(target=scan_refs, daemon=True).start()
                return self.send(200, {'sid': S['sid']})
            if p == '/turn':
                if not self.local():
                    return self.send(403, {'error': 'only on the Mac'})
                later_ops(b)
                iw = icons_in(b)
                r = turn(b)
                if iw: r.setdefault('warnings', []).extend(iw)
                if PRIVATE['on']: r.setdefault('private_session', True)     # on every reply, so a hand that keeps its own timeline (tom.py) stops at once
                if b.get('see') or any(isinstance(o, dict) and o.get('op') == 'see' for o in (b.get('ops') or [])[:40]):
                    r['a_picture_of_the_board'] = see_now()
                return self.send(200, r)
            return self.send(404, {'error': 'not found'})
        except (BrokenPipeError, ConnectionResetError):
            pass


def heard_add(raw):
    """A piece of the room's sound from the listening page: 16-bit mono at HEAR['rate']. Only the last 90 s are kept."""
    now = time.time()
    HEAR['buf'].append((now, raw))
    while HEAR['buf'] and now - HEAR['buf'][0][0] > 90:
        HEAR['buf'].pop(0)


def heard_wav(secs):
    """The last `secs` seconds of the room as one WAV file's bytes, or b'' when there is none (or it is older than a few seconds)."""
    import io, wave
    if not HEAR['buf'] or time.time() - HEAR['buf'][-1][0] > 8:
        return b''
    pcm = b''.join(raw for _, raw in HEAR['buf'])[-int(max(1, min(60, secs)) * HEAR['rate']) * 2:]
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(HEAR['rate']); w.writeframes(pcm)
    return out.getvalue()


def stay_awake():
    """While a talk is live (words heard in the last ten minutes) the computer is kept from idling to sleep: nobody touches the keyboard
    while they lecture, and a sleeping computer takes the author with it. A nudge every half minute, so it lapses by itself when the talk ends."""
    while True:
        time.sleep(30)
        try:
            if not EAR['said'] or time.time() - EAR['said'] > 600:
                continue
            if sys.platform == 'darwin':
                subprocess.Popen(['caffeinate', '-dims', '-t', '45'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif os.name == 'nt':
                import ctypes
                ctypes.windll.kernel32.SetThreadExecutionState(0x00000001 | 0x00000002)     # system and display needed, once: resets the idle timers
        except Exception:
            pass


if __name__ == '__main__':
    private_leftovers()
    fresh()
    # A large PDF can take longer to convert than the launcher's startup
    # timeout. The watcher announces the deck as soon as it is ready.
    threading.Thread(target=watch_refs, daemon=True).start()
    threading.Thread(target=shoot_board, daemon=True).start()
    threading.Thread(target=bundled_warm, daemon=True).start()
    if os.environ.get('SLIDES_AWAKE') != '0':
        threading.Thread(target=stay_awake, daemon=True).start()      # the icon sets, read before the first word needs one
    if os.environ.get('SLIDES_EYE') != '0':     # the eye opens with the server, so the first picture a hand asks for is as quick as the rest
        threading.Thread(target=lambda: (time.sleep(1.5), eye_shot('warm-%d' % PORT)), daemon=True).start()
    ThreadingHTTPServer.request_queue_size = 128
    class Server(ThreadingHTTPServer):
        def server_bind(self):     # the stock one looks this computer's own name up, which on some networks takes half a minute; nothing here uses the name
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = self.server_address[:2]
    srv = Server(('127.0.0.1', PORT), H)
    srv.daemon_threads = True
    print('live slides on http://127.0.0.1:%d' % PORT, flush=True)
    def leave(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, leave)     # stop.sh and a closed launcher end the server this way: the tidy-up below still runs
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        srv.server_close()  # free the presentation port before the last PDF finishes
        try:
            finish_record()
        except OSError as error:
            print(error, flush=True)
        printing.shutdown(wait=True)
        if PRIVATE['on']:
            private_sweep('the server stopped')
            try:
                os.remove(PRIVATE_MARK)
            except OSError:
                pass
        if DISPLAY:
            DISPLAY.close()
