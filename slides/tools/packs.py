#!/usr/bin/env python3
"""tools/packs.py [WORD ...] : fills packs/icons.json, the icons each look reaches for, so that the common ones are on the Mac and come at once.
With no words it takes the list below (concepts a class often names). Uses the same choice as the server (icon_find): first suitable icon per set."""
import json, os, re, sys, threading, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = '''person people crowd teacher student child family doctor worker farmer scientist king soldier
house home city building factory school hospital bank shop store office church castle bridge road
money coin dollar wallet chart graph scale balance contract handshake law gavel vote flag map globe compass
car truck train ship plane rocket bicycle bus boat
sun moon star cloud rain snow lightning fire water wave mountain tree leaf flower seed plant forest
heart brain lung eye ear hand foot bone tooth blood dna virus bacteria cell pill syringe stethoscope
atom molecule magnet battery bulb gear clock hourglass calendar key lock door window book pencil pen
paper letter envelope phone computer microphone camera television radio speaker music
question idea lightbulb target trophy medal warning check cross arrow up down
food bread apple coffee cup fish bird dog cat horse cow
sword shield crown anchor telescope microscope flask test tube satellite planet earth
fence border wall gate passport suitcase tent'''.split()
SETS = sorted({'streamline-freehand', 'streamline-freehand-color', 'doodle-icons', 'game-icons', 'tabler', 'carbon', 'icon-park-outline', 'fluent-emoji-flat', 'streamline-plump-color', 'ph', 'healthicons'})
F = os.path.join(ROOT, 'packs', 'icons.json')
ICONS = json.load(open(F)) if os.path.exists(F) else {}
L = threading.Lock()
get = lambda u: json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'slides-board/1'}), timeout=12).read())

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

def one(st, q):
    if st + '|' + q in ICONS: return
    try:
        names = get('https://api.iconify.design/search?' + urllib.parse.urlencode({'query': q, 'limit': 24, 'prefix': st})).get('icons', [])
        for nm in icon_rank(q, names)[:3]:
            pre, ic = nm.split(':', 1)
            d = get('https://api.iconify.design/%s.json?icons=%s' % (pre, ic)); v = (d.get('icons') or {}).get(ic)
            if not v or '<defs' in v['body'] or 'url(#' in v['body'] or '<image' in v['body'] or len(v['body']) > 9000: continue
            body = v['body']
            style = 'colour' if re.search(r'(fill|stroke)="#', body) else ('line' if 'stroke' in body and 'fill="none"' in body or 'stroke-width' in body else 'solid')
            with L: ICONS[st + '|' + q] = [nm, body, v.get('width', d.get('width', 24)), v.get('height', d.get('height', 24)), style]
            return
        with L: ICONS[st + '|' + q] = 'none'
    except Exception:
        pass
words = sys.argv[1:] or WORDS
with ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda a: one(*a), [(st, w) for st in SETS for w in words]))
json.dump(ICONS, open(F, 'w'))
print(len(ICONS), 'entries;', sum(1 for v in ICONS.values() if v != 'none'), 'found')
