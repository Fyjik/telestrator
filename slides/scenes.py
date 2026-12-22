"""Ready-made scenes a board can ask for in a line and then treat as any drawing: real maps and crowds.

Each becomes an ordinary `art` (SVG the pen draws, with named parts), so marks, cues, links, later layers and
motion all work on it. A later `draw` on the same id may speak the scene's own language again (a route on a map,
a new arrangement of a crowd) and is turned into ordinary layers and moves here.
"""

import difflib
import gzip
import json
import math
import os
import random
import re
import unicodedata

ROOT = os.path.dirname(os.path.abspath(__file__))
ATLAS = None

REGIONS = {     # lon0, lat0, lon1, lat1
    'world': (-168, -56, 180, 80), 'europe': (-12, 35, 42, 66), 'western europe': (-11, 35, 20, 60), 'eastern europe': (10, 39, 50, 62),
    'north america': (-130, 12, -58, 58), 'central america': (-108, 6, -76, 28), 'south america': (-83, -56, -33, 13), 'latin america': (-118, -56, -33, 33),
    'africa': (-19, -36, 52, 38), 'asia': (25, -10, 148, 56), 'east asia': (95, 17, 147, 50), 'south asia': (60, 5, 98, 38), 'southeast asia': (92, -11, 142, 28),
    'middle east': (24, 12, 64, 43), 'oceania': (110, -48, 180, 0), 'atlantic': (-100, -8, 22, 62), 'north atlantic': (-88, 18, 8, 62),
    'mediterranean': (-10, 29, 38, 47), 'caribbean': (-92, 7, -58, 28), 'usa': (-125, 24, -66, 50), 'thirteen colonies': (-86, 29, -66, 47),
    'us mexico border': (-121, 21, -92, 38), 'pacific rim': (95, -45, 180, 62), 'indian ocean': (25, -38, 122, 30), 'british isles': (-11, 49.5, 2.5, 59.5),
}
ALIAS = {
    'usa': 'United States of America', 'us': 'United States of America', 'united states': 'United States of America', 'america': 'United States of America',
    'uk': 'United Kingdom', 'britain': 'United Kingdom', 'great britain': 'United Kingdom', 'england': 'United Kingdom', 'holland': 'Netherlands',
    'russia': 'Russia', 'ussr': 'Russia', 'soviet union': 'Russia', 'czech republic': 'Czechia', 'ivory coast': "Côte d'Ivoire", 'drc': 'Dem. Rep. Congo',
    'democratic republic of the congo': 'Dem. Rep. Congo', 'south korea': 'South Korea', 'north korea': 'North Korea', 'burma': 'Myanmar', 'persia': 'Iran',
    'bosnia': 'Bosnia and Herz.', 'dominican republic': 'Dominican Rep.', 'uae': 'United Arab Emirates', 'turkey': 'Turkey', 'ottoman empire': 'Turkey',
}
LAND_ROOM = 30000
COLOURS = ['sky', 'coral', 'mint', 'gold', 'violet', 'amber', 'teal', 'pink']


def plain(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(s).casefold()) if not unicodedata.combining(c))


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', plain(s)).strip('-')[:24] or 'x'


def city_key(s):
    return ' '.join(re.findall(r'\w+', plain(s).replace('.', '').replace("'", '').replace('’', '')))


def esc(s):
    return str(s).replace('&', 'and').replace('<', '').replace('>', '').replace("'", '’')[:60]


def atlas():
    global ATLAS
    if ATLAS is None:
        with gzip.open(os.path.join(ROOT, 'maps', 'atlas.json.gz'), 'rt', encoding='utf-8') as f:
            data = json.load(f)
        data['names'] = {}
        for layer in ('hi', 'states'):
            for n in data[layer]:
                data['names'].setdefault(n.lower(), (layer, n))
        with gzip.open(os.path.join(ROOT, 'maps', 'cities.json.gz'), 'rt', encoding='utf-8') as f:
            cities = json.load(f)
        # Preserve the historical atlas's choices (Plymouth, Canton, Waterloo, ...).
        cities.update({city_key(k): v for k, v in data['cities'].items()})
        cities['new york city'] = cities['new york']
        cities['washington'] = cities['washington dc']
        # Let a history lesson use the period name on the pin and in routes.
        for old, current, country in [('saigon', 'ho chi minh city', 'vietnam'),
                                      ('peking', 'beijing', 'china'),
                                      ('leningrad', 'st petersburg', 'russia'),
                                      ('stalingrad', 'volgograd', 'russia')]:
            cities[old] = cities[old + ' ' + country] = cities[current + ' ' + country]
        data['cities_l'] = cities
        ATLAS = data
    return ATLAS


def place(name, american=False):
    """A country, a state or a city by the word a speaker would use: (layer, canonical name) or ('city', [lon, lat]) or None. On an American map Georgia is the state."""
    A = atlas(); k = str(name).strip().lower(); state = re.sub(r',?\s*(?:usa|u\.s\.a?\.?|us|state)$', '', k).title()
    if state in A['states'] and (state.lower() != k or american): return ('states', state)
    if k in ALIAS: return ('hi', ALIAS[k])
    if k in A['names']: return A['names'][k]
    point = A['cities_l'].get(city_key(k))
    if point: return ('city', point)
    for n, v in A['names'].items():
        if n.startswith(k) and len(k) > 3: return v
    return None


def rings(layer, name):
    out = []
    for raw in atlas()[layer].get(name, []):
        ring = [(raw[i] / 100.0, raw[i + 1] / 100.0) for i in range(0, len(raw), 2)]
        # Unroll an outline across the date line, then cut it into two pieces.
        # Even a European crop needs the western end of the same long ring.
        if name != 'Antarctica' and any(abs(p[0] - ring[i - 1][0]) > 180 for i, p in enumerate(ring)):
            east = [(x + 360 if x < 0 else x, y) for x, y in ring]
            for side in (east, [(x - 360, y) for x, y in east]):
                piece = clip(side, (-180, -90, 180, 90))
                if len(set(piece)) >= 3:
                    out.append(piece)
        else:
            out.append(ring)
    return out


def homeland(layer, name):
    """A country's outline as a map of it is expected to look: its main body and what lies near, without small far-off territories (France without Guiana)."""
    rs = rings(layer, name)
    if len(rs) < 2: return rs
    def box(r): xs = [p[0] for p in r]; ys = [p[1] for p in r]; return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(ys) - min(ys)
    m = max(map(box, rs), key=lambda b: b[2] * b[3])
    def nearby(b):
        dx = abs(b[0] - m[0])
        return (b[2] * b[3] > m[2] * m[3] * .12 or
                (min(dx, 360 - dx) < m[2] / 2 + 16 and abs(b[1] - m[1]) < m[3] / 2 + 12))
    return [r for r in rs if nearby(box(r))]


def centre(layer, name):
    r = max(rings(layer, name), key=len, default=None)
    if not r: return None
    xs = [p[0] for p in r]; ys = [p[1] for p in r]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


def lonlat(x):
    """Where a named place or a [lon, lat] pair is."""
    if isinstance(x, (list, tuple)) and len(x) == 2:
        try: return (float(x[0]), float(x[1]))
        except (TypeError, ValueError): return None
    p = place(x)
    if not p: return None
    return tuple(p[1]) if p[0] == 'city' else centre(*p)


def clip(ring, box):
    """Sutherland-Hodgman against the frame, in degrees."""
    x0, y0, x1, y1 = box
    for inside, cut in ((lambda p: p[0] >= x0, lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0]))),
                        (lambda p: p[0] <= x1, lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0]))),
                        (lambda p: p[1] >= y0, lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0)),
                        (lambda p: p[1] <= y1, lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1))):
        out = []
        for i, p in enumerate(ring):
            q = ring[i - 1]
            if inside(p):
                if not inside(q): out.append(cut(q, p))
                out.append(p)
            elif inside(q):
                out.append(cut(q, p))
        ring = out
        if len(ring) < 3: return []
    return ring


def thin(pts, tol):
    out = [pts[0]]
    for p in pts[1:-1]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= tol: out.append(p)
    out.append(pts[-1])
    return out


class Frame:
    def __init__(self, box, W=400.0, width=96):
        x0, y0, x1, y1 = box
        self.box = box; self.W = W
        self.american = x1 < -50 and y0 > 10
        self.points = {}
        self.regions = {}
        self.areas = []
        self.k = max(.5, min(1, math.cos(math.radians((y0 + y1) / 2)))) if x1 - x0 < 200 else .78
        self.s = W / ((x1 - x0) * self.k)
        self.H = round((y1 - y0) * self.s, 1)
        # Start small or tall maps at reading size, even during the pen stroke.
        width = width if isinstance(width, (int, float)) and width > 0 else 96
        self.width = width
        self.letter = round(min(22, max(13, 2.8 * W / width, 2.8 * self.H / 76)), 1)

    def snapshot(self):
        """Keep the editable map on the board as plain data, like a crowd."""
        return dict(box=self.box, W=self.W, width=self.width, points=self.points, regions=self.regions, areas=self.areas)

    @classmethod
    def from_snapshot(cls, data):
        frame = cls(data['box'], data['W'], data['width'])
        # A rejected layer must not change the live board's pins or region IDs.
        frame.points = dict(data['points'])
        frame.regions = dict(data['regions'])
        frame.areas = list(data.get('areas', ()))
        return frame

    def xy(self, lon, lat):
        return (round((lon - self.box[0]) * self.k * self.s, 1), round((self.box[3] - lat) * self.s, 1))

    def path(self, layer, name, tol=.9, near=False, line=False):
        """An outline within the frame. As a `line` it stops where the picture stops; a region to be filled runs on along the edge."""
        d = []
        for r in (homeland if near else rings)(layer, name):
            c = clip(r, self.box)
            if len(c) < 3: continue
            pts = thin([self.xy(*p) for p in c], tol)
            if len(pts) < 3: continue
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            if (max(xs) - min(xs)) * (max(ys) - min(ys)) < 5: continue      # a speck at this scale
            if pts[0] == pts[-1]: pts.pop()
            gaps = sorted(math.dist(a, b) for a, b in zip(pts, pts[1:]))
            curved = layer != 'states' and len(pts) > 5 and gaps[len(gaps) // 2] > 5      # so close in that the map's own corners would show
            edge = lambda a, b: any(abs(a[k] - v) < .15 and abs(b[k] - v) < .15 for k, v in ((0, 0), (0, self.W), (1, 0), (1, self.H)))
            cuts = [k for k in range(len(pts)) if edge(pts[k - 1], pts[k])] if line else []
            if not cuts:
                d.append(stroke(pts, curved, True))
                continue
            for a, b in zip(cuts, cuts[1:] + [cuts[0] + len(pts)]):
                run = [pts[k % len(pts)] for k in range(a, b)]
                if len(run) > 1: d.append(stroke(run, curved, False))
        return ' '.join(d)


def stroke(pts, curved, closed):
    """Points as one line of a path: straight between them, or bending through the middle of each step as a hand would take it."""
    say = lambda p: '%g %g' % (round(p[0], 1), round(p[1], 1))
    if not curved or len(pts) < 3: return 'M' + ' '.join(map(say, pts)) + ('Z' if closed else '')
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if closed: return 'M' + say(mid(pts[-1], pts[0])) + ''.join('Q%s %s' % (say(p), say(mid(p, q))) for p, q in zip(pts, pts[1:] + pts[:1])) + 'Z'
    return 'M' + say(pts[0]) + ''.join('Q%s %s' % (say(p), say(mid(p, q))) for p, q in zip(pts[1:-1], pts[2:-1] + [pts[-1]])) + 'L' + say(pts[-1])


def areas_of(op):
    return [a for a in (op.get('areas') or []) if isinstance(a, dict)][:12]


def frame_for(op):
    of = op.get('of') or op.get('region') or op.get('show')
    names = list(op['color']) if isinstance(op.get('color'), dict) else []
    box = None
    if isinstance(of, str) and of.strip().lower() in REGIONS: box = REGIONS[of.strip().lower()]
    elif isinstance(of, (list, tuple)) and len(of) == 4 and all(isinstance(v, (int, float)) for v in of): box = tuple(of)
    else:
        want = ([of] if isinstance(of, str) else list(of or [])) + (names if not of else [])
        pts, pins = [], set(); american = op.get('states') or any((place(n) or ' ')[0] == 'states' for n in want if isinstance(n, str))
        for c in (op.get('cities') or [])[:24]:
            at = city_point(c)
            if at:
                pts.append(at)
                pins.add(city_key(c.get('name') if isinstance(c, dict) else c))
        for r in (op.get('routes') or [])[:16]:
            ends = [r.get('from'), r.get('to')] if isinstance(r, dict) else r[:2]
            want.extend(n for n in ends if not isinstance(n, str) or city_key(n) not in pins)
        for n in want:
            p = place(n, american) if isinstance(n, str) else None
            if p and p[0] != 'city':
                r = max(rings(*p), key=len, default=[])
                if p[1] == 'United States of America': r = [q for q in r if -126 < q[0] < -66 and 24 < q[1] < 50] or r
                pts += r
            else:
                q = lonlat(n) if n else None
                if q: pts.append(q)
        for a in areas_of(op):
            pts += [p for p in (lonlat(q) for q in (a.get('points') or a.get('pts') or []) if isinstance(q, (list, tuple))) if p]
        if pts:
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            wide, tall = max(xs) - min(xs), max(ys) - min(ys)
            mx = max(2.5, wide * .14); my = max(2, tall * .14)
            if not want and not areas_of(op): mx, my = max(mx, (11 - wide) / 2), max(my, (8 - tall) / 2)      # a few towns: far enough back to see what country it is
            box = (max(-180, min(xs) - mx), max(-58, min(ys) - my), min(180, max(xs) + mx), min(82, max(ys) + my))
    if not box: box = REGIONS['world']
    x0, y0, x1, y1 = box
    if (x1 - x0) * .8 < (y1 - y0) * .9:      # too tall for a board: widen
        cx = (x0 + x1) / 2; half = (y1 - y0) * .62; x0, x1 = cx - half, cx + half
    F = Frame((x0, y0, x1, y1), width=op.get('w', 96))
    wide = F.width / 76 * (y1 - y0) / F.k           # degrees across that fill the width asked for at a board's height
    if x1 - x0 < wide:
        cx = (x0 + x1) / 2
        F = Frame((max(-180, cx - wide / 2), y0, min(180, cx + wide / 2), y1), width=F.width)
    return F


def route_svg(F, r, i):
    if isinstance(r, (list, tuple)): r = dict(zip(('from', 'to', 'label', 'color'), r))
    def endpoint(name):
        if isinstance(name, str) and city_key(name) in F.points:
            return F.points[city_key(name)]
        return lonlat(name)
    a, b = endpoint(r.get('from')), endpoint(r.get('to'))
    if not a or not b: return '', 'no place called "%s"' % esc(r.get('to') if a else r.get('from'))
    (ax, ay), (bx, by) = F.xy(*a), F.xy(*b)
    col = esc(r.get('color') or 'coral'); bend = r.get('bend', .18 if bx >= ax else -.18)
    rid = slug(r.get('id') or 'to-' + str(r.get('to')))
    mx, my = (ax + bx) / 2 - (by - ay) * bend, (ay + by) / 2 + (bx - ax) * bend
    out = "<g id='%s' data-route='1'><part name='arrow' from='%g,%g' to='%g,%g' bend='%g' color='%s'%s/>" % (rid, ax, ay, bx, by, bend, col, " label='%s'" % esc(r['label']) if r.get('label') else '')
    if r.get('flow'):
        out += "<part name='beads' along='M%g %g Q%g %g %g %g' n='%d' dur='%g' color='%s'/>" % (ax, ay, mx, my, bx, by, int(r.get('n', 4)), float(r.get('dur', 2.6)), col)
    return out + '</g>', None


def city_point(c):
    if isinstance(c, dict):
        c = c.get('at') or c.get('name')
    if not isinstance(c, str):
        return lonlat(c) if isinstance(c, (tuple, list)) else None
    # 'New York' in cities means the city, even though color names the state.
    key = city_key(c)
    point = atlas()['cities_l'].get(key) or (key.endswith(' city') and atlas()['cities_l'].get(key[:-5]))     # Quebec City is Quebec
    return tuple(point) if point else None


def city_svg(F, c):
    name = c.get('name') if isinstance(c, dict) else c
    at = city_point(c)
    if not at:
        if city_key(name) in atlas()['cities_l']:
            return '', 'several places called "%s": add a state or country, or give [lon, lat]' % esc(name)
        near = difflib.get_close_matches(city_key(name), atlas()['cities_l'], 1, .72)
        return '', 'no place called "%s"%s, or give [lon, lat]' % (esc(name), ': perhaps "%s"' % near[0].title() if near else '')
    # A place a hair past the edge stands on it.
    mx, my = (F.box[2] - F.box[0]) * .03, (F.box[3] - F.box[1]) * .03
    if F.box[0] - mx <= at[0] <= F.box[2] + mx and F.box[1] - my <= at[1] <= F.box[3] + my:
        at = (min(max(at[0], F.box[0]), F.box[2]), min(max(at[1], F.box[1]), F.box[3]))
    if not (F.box[0] <= at[0] <= F.box[2] and F.box[1] <= at[1] <= F.box[3]):
        return '', '"%s" is outside this map' % esc(name)
    F.points[city_key(name)] = at
    # On local maps, keep the qualifier in the address, off the lettering.
    label = c.get('label') if isinstance(c, dict) else None
    if not label:
        label = str(name).split(',', 1)[0] if F.box[2] - F.box[0] < 5 else name
    x, y = F.xy(*at); col = esc(c.get('color', 'ink')) if isinstance(c, dict) else 'ink'
    # A pin and a territory can coexist and can be pointed at separately.
    part = slug(name)
    if str(name).lower() in atlas()['names'] or str(name).lower() in ALIAS:
        part = part[:19] + '-city'
    # Near a border the label can fit on either side. Match a qualified
    # name to the actual pin, allowing for the original atlas's rounding.
    home = ''
    for region, aid in F.regions.items():
        match = city_point('%s %s' % (name, region))
        if match and math.dist(match, at) < .2:
            home = aid
            break
    return "<g id='%s'><circle data-city='%s' cx='%g' cy='%g' r='3.3' stroke-width='1.3' fill='gouache:%s' fill-opacity='1' stroke='bg'/><text x='%g' y='%g' font-size='%g' text-anchor='start'>%s</text></g>" % (
        part, home, x, y, col, x + 7, y + 4, F.letter, esc(label)), None


def area_path(F, a):
    """The outline of a region given in degrees, as a path on this map and its corners."""
    pts = [p for p in (lonlat(q) for q in (a.get('points') or a.get('pts') or [])[:80] if isinstance(q, (list, tuple))) if p]
    pts = clip(pts, F.box) if len(pts) > 2 else []
    if len(pts) < 3: return '', []
    xy = [F.xy(*p) for p in pts]
    if math.dist(xy[0], xy[-1]) < .1: xy.pop()
    mid = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(xy, xy[1:] + xy[:1])]     # an even curve through the middle of each side
    d = 'M%g %g' % mid[-1] + ''.join(' Q%g %g %g %g' % (*p, *m) for p, m in zip(xy, mid)) + 'Z'
    return d, xy


def area_svg(F, a, i):
    """A region the author outlines in degrees, laid true on the land: a claim, an empire, a storm, the range of a bird."""
    name = a.get('name') or a.get('id') or 'area'
    d, xy = area_path(F, a)
    if not d: return '', 'the area "%s" needs three or more [lon, lat] points on this map' % esc(name)
    F.areas.append(slug(name))
    colour = esc(a.get('color') or COLOURS[i % len(COLOURS)])
    out = "<g id='%s'><path data-region='1' d='%s' stroke='%s' fill='wash:%s' stroke-width='2'/>" % (slug(name), d, colour, colour)
    if a.get('label', True):
        x, y = sum(p[0] for p in xy) / len(xy), sum(p[1] for p in xy) / len(xy)
        out += "<text x='%g' y='%g' text-anchor='middle' font-size='%g'>%s</text>" % (x, y, F.letter, esc(name if a.get('label', True) is True else a['label']))
    return out + '</g>', None


def country_svg(F, word, colour, label, layer_states=False):
    p = place(word, F.american)
    if not p or p[0] == 'city': return '', 'no country or state called "%s"' % esc(word)
    tol = .9; d = F.path(*p, tol, True)
    while len(d) > 5600 and tol < 8: tol *= 1.4; d = F.path(*p, tol, True)
    if not d: return '', '"%s" is outside this map' % esc(word)
    F.regions[p[1]] = slug(word)
    out = "<g id='%s'><path data-region='1' d='%s' fill='wash:%s' stroke-width='2.4'/>" % (slug(word), d, esc(colour))
    if label:
        c = centre(*p)
        if p[1] == 'United States of America': c = (-98, 39)
        if p[1] == 'Canada': c = (-102, 57)
        if p[1] == 'Russia': c = (60, 58)
        x, y = F.xy(min(max(c[0], F.box[0] + 3), F.box[2] - 3), min(max(c[1], F.box[1] + 2), F.box[3] - 2))
        text = str(word if isinstance(label, bool) else label)
        out += "<text x='%g' y='%g' text-anchor='middle' font-size='%g'>%s</text>" % (x, y, F.letter + 2, esc(word if isinstance(label, bool) else label))      # the page finds its place: it knows the lettering and what else is named
    return out + '</g>', None


def map_art(op):
    """A map op made into an art: the land in a light line at once, the countries named in `color` drawn and washed by the pen, then cities and routes."""
    F = frame_for(op); warn = []
    span = F.box[2] - F.box[0]
    states = op.get('states') or (isinstance(op.get('of'), str) and op['of'].strip().lower() in ('usa', 'thirteen colonies'))
    layer = 'lo' if span > 75 else 'hi'
    colour = op.get('color') if isinstance(op.get('color'), dict) else {}
    featured = {p[1] for p in (place(w, F.american) for w in colour) if p and p[0] != 'city'}
    def land_at(tol):
        out = []
        for n in atlas()[layer]:
            if n in featured or n == 'Antarctica' or (states and n == 'United States of America'): continue
            out += [d for d in F.path(layer, n, tol, line=True).split(' M') if d]
        if states:
            for n in atlas()['states']:
                if n not in featured: out += [d for d in F.path('states', n, tol, line=True).split(' M') if d]
        return [d if d[0] == 'M' else 'M' + d for d in out]
    tol = 1.4 if span > 75 else 1.0
    land = land_at(tol)
    while sum(map(len, land)) > LAND_ROOM and tol < 6:       # the page reads a drawing of up to 60,000 characters: the backdrop takes about half
        tol *= 1.35; land = land_at(tol)
    chunks, cur = [], ''
    for d in land:                                            # and an attribute of up to 6,000
        if len(cur) + len(d) > 5400 and cur: chunks.append(cur); cur = ''
        if len(d) <= 5400: cur += (' ' if cur else '') + d
    if cur: chunks.append(cur)
    svg = ["<svg viewBox='0 0 %g %g'>" % (F.W, F.H), "<g id='land' data-quick='1' stroke='grey' stroke-width='1.2' stroke-opacity='.6' fill='none'>%s</g>" % ''.join("<path d='%s'/>" % c for c in chunks)]
    labels = op.get('labels', True)
    for i, (w, c) in enumerate(list(colour.items())[:24]):
        lab = labels if isinstance(labels, bool) else (w in labels)
        s, e = country_svg(F, w, c if isinstance(c, str) and c else COLOURS[i % len(COLOURS)], lab)
        svg.append(s); e and warn.append(e)
    for i, a in enumerate(areas_of(op)):
        s, e = area_svg(F, a, i); svg.append(s); e and warn.append(e)
    for c in (op.get('cities') or [])[:24]:
        s, e = city_svg(F, c); svg.append(s); e and warn.append(e)
    for i, r in enumerate((op.get('routes') or [])[:16]):
        s, e = route_svg(F, r, i); svg.append(s); e and warn.append(e)
    svg.append('</svg>')
    art = {k: v for k, v in op.items() if k not in ('of', 'region', 'show', 'color', 'areas', 'cities', 'routes', 'labels', 'states')}
    art.update(kind='art', svg=''.join(svg))
    art.setdefault('w', 96)
    return art, '; '.join(warn) or None, F


def map_draw(op, F):
    """A later layer on a map, in the map's own words: more countries coloured, cities, routes."""
    warn = []; svg = ["<svg viewBox='0 0 %g %g'>" % (F.W, F.H)]
    colour = op.get('color') if isinstance(op.get('color'), dict) else {}
    for i, (w, c) in enumerate(list(colour.items())[:24]):
        s, e = country_svg(F, w, c or COLOURS[i % len(COLOURS)], op.get('labels', True)); svg.append(s); e and warn.append(e)
    moves = []
    for i, a in enumerate(areas_of(op)):
        part = slug(a.get('name') or a.get('id') or 'area')
        if part in F.areas:             # already on the map: it bends into its new outline
            d, _ = area_path(F, a)
            if d: moves.append({'id': part, 'morph': d, 'dur': op.get('dur', 3)})
            else: warn.append('the area "%s" needs three or more [lon, lat] points on this map' % esc(part))
            continue
        s, e = area_svg(F, a, i); svg.append(s); e and warn.append(e)
    for c in (op.get('cities') or [])[:24]:
        s, e = city_svg(F, c); svg.append(s); e and warn.append(e)
    for i, r in enumerate((op.get('routes') or [])[:16]):
        s, e = route_svg(F, r, i); svg.append(s); e and warn.append(e)
    out = {k: v for k, v in op.items() if k not in ('color', 'areas', 'cities', 'routes', 'labels')}
    if moves: out['animate'] = moves + [m for m in (op.get('animate') or []) if isinstance(m, dict)]
    if len(svg) > 1 or not moves: out['svg'] = ''.join(svg) + '</svg>'
    return out, '; '.join(warn) or None


# ---- crowds: many small marks that stand for people, money, votes, molecules, and can rearrange themselves ----

CW = 300.0


def quantile(p):
    """The normal quantile, near enough for a picture."""
    p = min(max(p, 1e-4), 1 - 1e-4); t = math.sqrt(-2 * math.log(min(p, 1 - p)))
    z = t - (2.515517 + .802853 * t + .010328 * t * t) / (1 + 1.432788 * t + .189269 * t * t + .001308 * t ** 3)
    return -z if p < .5 else z


def arrange(spec, how, opts):
    """Where each mark stands for an arrangement: a list of (x, y) in a 300-wide frame, group by group, and the frame's height."""
    groups = spec['groups']; N = sum(g['n'] for g in groups); r = spec['r']; step = r * 2.45
    rnd = random.Random(spec['seed']); pos = []; H = 150.0
    if how == 'grid':
        cols = max(1, min(N, int(opts.get('cols') or math.ceil(math.sqrt(N * 2.4))))); x0 = (CW - (cols - 1) * step) / 2
        rows = math.ceil(N / cols); H = max(60, rows * step + 30)
        pos = [(x0 + (i % cols) * step, 18 + (i // cols) * step) for i in range(N)]
    elif how in ('split', 'bars'):
        G = len(groups); colw = CW / G; H = 150.0; per = max(2, min(int(colw * .7 / step), 8 if how == 'bars' else 99)); tall = 0; i = 0
        for gi, g in enumerate(groups):
            cols = per if how == 'bars' else max(1, min(per, math.ceil(math.sqrt(g['n'] * 1.3)))); x0 = colw * gi + (colw - (cols - 1) * step) / 2
            for j in range(g['n']):
                pos.append((x0 + (j % cols) * step, -(j // cols) * step)); tall = max(tall, (j // cols + 1) * step)
        if opts.get('_room') and tall + 44 > opts['_room']:
            k = (opts['_room'] - 44) / tall; pos = [(x, y * k) for x, y in pos]; tall *= k
        H = max(70, tall + 44); pos = [(x, H - 30 + y) for x, y in pos]
    elif how == 'bell':
        bins = {}; H = 150.0; tall = 0
        for gi, g in enumerate(groups):
            c = float(g.get('center', opts.get('center', .5))); s = float(g.get('spread', opts.get('spread', .16)))
            for j in range(g['n']):
                x = c + s * quantile((j + .5) / g['n'])
                x = .06 * math.exp((x - .06) / .06) if x < .06 else 1 - .06 * math.exp((.94 - x) / .06) if x > .94 else x      # a tail past the edge thins out against it
                b = round(x * (CW - 20) / step)
                bins.setdefault(b, []).append(len(pos)); pos.append(None)
        room = opts.get('_room')                                   # rearranging inside a frame already drawn: a tall stack closes up to fit it
        most = max(len(v) for v in bins.values()) if bins else 1
        rise = step * .96 if not room else min(step * .96, (room - 34) / most)
        for b, idx in bins.items():
            for k, i in enumerate(idx):
                pos[i] = (10 + b * step, -(k * rise)); tall = max(tall, (k + 1) * rise)
        H = max(80, tall * (1 if room else 1.5) + 40); pos = [(x, H - 26 + y) for x, y in pos]      # headroom at first: a narrower spread stands taller
    elif how == 'line':
        H = 60.0; gap = min(step, (CW - 24) / max(1, N - 1)); pos = [(12 + i * gap, 34) for i in range(N)]
    elif how == 'ring':
        H = 160.0; pos = [(CW / 2 + 68 * math.cos(2 * math.pi * i / N - math.pi / 2) * 1.5, 80 + 62 * math.sin(2 * math.pi * i / N - math.pi / 2)) for i in range(N)]
    elif how == 'pile':
        H = 150.0; row = 0; i = 0; base = max(3, math.ceil((math.sqrt(8 * N + 1) - 1) / 2))
        while i < N:
            n = base - row
            for j in range(max(1, n)):
                if i >= N: break
                pos.append((CW / 2 + (j - (n - 1) / 2) * step, 132 - row * step * .9)); i += 1
            row += 1
        H = max(90, row * step + 36); pos = [(x, y + H - 150) for x, y in pos]
    else:       # scatter: a loose crowd with no pattern, nobody on top of anybody
        H = max(90, min(190, N * step * step / CW * 2.3)); pts = []
        for _ in range(N):
            for _try in range(40):
                p = (rnd.uniform(12, CW - 12), rnd.uniform(14, H - 14))
                if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > (step * .95) ** 2 for q in pts): break
            pts.append(p)
        pos = pts
    return [(round(x, 1), round(y, 1)) for x, y in pos], round(H, 1)


def mark_svg(kind, x, y, r, colour, i):
    c = esc(colour)
    if kind == 'person':
        body = "<circle cx='%g' cy='%g' r='%g' fill='gouache:%s' fill-opacity='1' stroke='none'/><path d='M%g %g v%g q%g %g %g 0 v%gz' fill='gouache:%s' fill-opacity='1' stroke='none'/>" % (
            x, y - r * .7, r * .4, c, x - r * .55, y + r, -r * .8, r * .55, -r * .9, r * 1.1, r * .8, c)
    elif kind == 'coin':
        body = "<circle cx='%g' cy='%g' r='%g' fill='gouache:%s' fill-opacity='1' stroke='%s' stroke-width='1'/><path d='M%g %gv%g' stroke='bg' stroke-width='1.2'/>" % (x, y, r, c, c, x, y - r * .5, r)
    elif kind == 'square':
        body = "<rect x='%g' y='%g' width='%g' height='%g' rx='1' fill='gouache:%s' fill-opacity='1' stroke='none'/>" % (x - r, y - r, r * 2, r * 2, c)
    else:
        body = "<circle cx='%g' cy='%g' r='%g' fill='gouache:%s' fill-opacity='1' stroke='none'/>" % (x, y, r, c)
    return "<g id='m%d'>%s</g>" % (i, body)


def crowd_spec(op):
    n = op.get('n'); groups = []
    for i, g in enumerate(op.get('groups') or []):
        if isinstance(g, dict) and g.get('n'):
            groups.append(dict(g, n=max(1, int(g['n'])), color=g.get('color') or COLOURS[i % len(COLOURS)]))
    if not groups: groups = [dict(n=max(1, int(n or 40)), color=op.get('color') or 'sky')]
    total = sum(g['n'] for g in groups)
    if total > 240:        # each mark then stands for more than one
        k = 240.0 / total
        for g in groups: g['n'] = max(1, round(g['n'] * k))
        total = sum(g['n'] for g in groups)
    r = float(op.get('r') or (5.2 if total <= 40 else 4.2 if total <= 90 else 3.3 if total <= 160 else 2.7))
    return dict(groups=groups, r=r, mark=str(op.get('mark') or 'dot'), seed=slug(op.get('id') or 'crowd'))


def crowd_labels(spec, how, H):
    """The words under an arrangement, as one named group so a new arrangement's words take the old one's place."""
    return "<g id='labels'>%s</g>" % crowd_words(spec, how, H)


def lines_for(words, room):
    """A name broken at its spaces to fit a width in letters, in three lines at most."""
    out = ['']
    for w in words.split():
        if out[-1] and len(out[-1]) + 1 + len(w) > room and len(out) < 3: out.append(w)
        else: out[-1] = (out[-1] + ' ' + w).strip()
    return out


def crowd_words(spec, how, H):
    out = []; groups = spec['groups']; G = len(groups)
    if how in ('split', 'bars'):
        wide = CW / G * .94 / .54; names = [str(g.get('label') or '') for g in groups]      # a long name takes a second line and smaller writing, never its neighbour's room
        said = [[n] for n in names] if max(map(len, names)) * 13 <= wide else [lines_for(n, wide / 10) for n in names]
        size = min(13 if all(len(ls) == 1 for ls in said) else 10, wide / max(1, max(len(l) for ls in said for l in ls))); up = 8 if size > 10 else 4 + (max(map(len, said)) - 1) * size * .92
        for gi, (g, ls) in enumerate(zip(groups, said)):
            for k, l in enumerate(ls):
                if l: out.append("<text id='l%d%s' x='%g' y='%.1f' text-anchor='middle' font-size='%.1f' fill='%s'>%s</text>" % (gi, 'b' * k, CW / G * (gi + .5), H - up + k * size * .92, size, esc(g['color']), esc(l)))
    return ''.join(out)


def crowd_art(op):
    """A crowd op made into an art: every mark a named part (m0, m1, ...), so the crowd can be rearranged, tinted or pointed at afterwards."""
    spec = crowd_spec(op); how = str(op.get('arrange') or 'scatter')
    pos, H = arrange(spec, how, op)
    svg = ["<svg viewBox='0 0 %g %g'><g data-quick='1'>" % (CW, H)]; i = 0
    for g in spec['groups']:
        for _ in range(g['n']):
            svg.append(mark_svg(spec['mark'], pos[i][0], pos[i][1], spec['r'], g['color'], i)); i += 1
    svg.append('</g>')
    if how == 'bell' or op.get('axis'):
        svg.append("<path d='M8 %g H%g' stroke='pencil' stroke-width='1.2'/>" % (H - 18, CW - 8))
        if isinstance(op.get('axis'), (list, tuple)) and len(op['axis']) == 2:
            svg.append("<text x='10' y='%g' font-size='11'>%s</text><text x='%g' y='%g' text-anchor='end' font-size='11'>%s</text>" % (H - 5, esc(op['axis'][0]), CW - 10, H - 5, esc(op['axis'][1])))
    svg.append(crowd_labels(spec, how, H)); svg.append('</svg>')
    art = {k: v for k, v in op.items() if k not in ('n', 'groups', 'arrange', 'mark', 'r', 'center', 'spread', 'cols', 'axis', 'color')}
    art.update(kind='art', svg=''.join(svg)); art.setdefault('w', 72)
    return art, None, dict(spec=spec, pos=pos, H=H, how=how)


def crowd_draw(op, c):
    """A crowd told to rearrange, or some of it tinted: ordinary moves and paint. Returns a list of ops."""
    spec = c['spec']; out = []; cid = str(op['id'])
    for j, g in enumerate(op.get('groups') or []):          # a group's own centre or spread changes by its label or its place in the list; a group not there yet joins the crowd
        if not isinstance(g, dict): continue
        hit = [old for i, old in enumerate(spec['groups']) if (g.get('label') is not None and g.get('label') == old.get('label')) or g.get('i') == i]
        if not hit and j < len(spec['groups']) and spec['groups'][j].get('label') is None:
            # a crowd begun as one unnamed mass, now named: the group in the same place in the list takes the name (and the colour), where it stands
            old = spec['groups'][j]; hit = [old]; i0 = sum(x['n'] for x in spec['groups'][:j])
            if g.get('label') is not None: old['label'] = g['label']
            if g.get('color') and g['color'] != old.get('color'):
                old['color'] = g['color']
                out.append({'op': 'draw', 'id': cid, 'svg': "<svg viewBox='0 0 %g %g'><paint on='%s' fill='gouache:%s'/></svg>" % (CW, c['H'], ' '.join('m%d' % k for k in range(i0, i0 + old['n'])), esc(g['color']))})
        for old in hit:
            old.update({k: g[k] for k in ('center', 'spread') if k in g})
        if not hit and g.get('n'):
            n = max(1, min(int(g['n']), 240 - len(c['pos'])))
            if n < 1: continue
            col = g.get('color') or COLOURS[len(spec['groups']) % len(COLOURS)]; i0 = len(c['pos'])
            spec['groups'].append(dict(g, n=n, color=col))
            x0 = CW * (.5 if g.get('center') is None else min(max(float(g['center']), .05), .95))
            start = [(round(x0 + ((k % 7) - 3) * spec['r'], 1), round(c['H'] * .12 + (k // 7 % 3) * spec['r'], 1)) for k in range(n)]      # they arrive above the place they are bound for
            out.append({'op': 'draw', 'id': cid, 'svg': "<svg viewBox='0 0 %g %g'><g data-quick='1'>%s</g></svg>" % (CW, c['H'], ''.join(mark_svg(spec['mark'], start[k][0], start[k][1], spec['r'], col, i0 + k) for k in range(n)))})
            c['pos'] += start
    tint = op.get('tint')
    if isinstance(tint, dict) and tint.get('color'):
        n = max(1, min(len(c['pos']), int(tint.get('n') or 1))); where = str(tint.get('where') or 'right')
        key = {'left': lambda i: c['pos'][i][0], 'right': lambda i: -c['pos'][i][0], 'top': lambda i: c['pos'][i][1], 'bottom': lambda i: -c['pos'][i][1]}.get(where)
        idx = sorted(range(len(c['pos'])), key=key)[:n] if key else random.Random(spec['seed'] + where).sample(range(len(c['pos'])), n)
        out.append({'op': 'draw', 'id': cid, 'svg': "<svg viewBox='0 0 %g %g'><paint on='%s' fill='gouache:%s'/></svg>" % (CW, c['H'], ' '.join('m%d' % i for i in idx), esc(tint['color']))})
    how = op.get('arrange')
    if how or op.get('groups') or 'center' in op or 'spread' in op:
        how = str(how or c['how']); new, H = arrange(spec, how, dict(op, _room=c['H']))
        dy = c['H'] - H if how in ('bell', 'split', 'bars', 'pile') else 0       # the frame keeps its height: stand on the same floor
        new = [(x, y + dy) for x, y in new]
        order = sorted(range(len(new)), key=lambda i: c['pos'][i][0]); parts = []
        dur = float(op.get('dur') or 1.1); gap = min(.03, 1.2 / max(1, len(new)))
        for k, i in enumerate(order):
            bx, by = round(new[i][0] - c['pos'][i][0], 1), round(new[i][1] - c['pos'][i][1], 1)
            if abs(bx) + abs(by) > .4: parts.append({'id': '%s.m%d' % (cid, i), 'by': [bx, by], 'dur': dur, 'delay': round(k * gap, 2), 'arc': 0})
        for j in range(0, len(parts), 30):
            out.append({'op': 'move', 'parts': parts[j:j + 30]})
        if how != c['how']:
            out.append({'op': 'draw', 'id': cid, 'svg': "<svg viewBox='0 0 %g %g'>%s</svg>" % (CW, c['H'], crowd_labels(spec, how, c['H']))})
        c['pos'] = new; c['how'] = how
    return out, None
