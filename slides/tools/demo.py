#!/usr/bin/env python3
"""Turns the record of a talk into a demo the page can replay ("watch a demo"): the words as they were heard and every stroke as it was drawn, at the pace it happened.

    tools/demo.py SESSION NAME          sessions/SESSION.jsonl -> demos/NAME.json   (SESSION "last" for the newest)
A demo whose name starts with "private-" stays out of git: use that for anyone's real talk.
"""
import glob, json, os, sys
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sess, name = sys.argv[1], sys.argv[2]
path = sorted(glob.glob(os.path.join(here, 'sessions', '*.jsonl')))[-1] if sess == 'last' else os.path.join(here, 'sessions', sess + '.jsonl')
evs = [json.loads(l) for l in open(path) if l.strip()]
evs = [e for e in evs if e.get('k') in ('say', 'op')]
t0 = max(0, min(e['t'] for e in evs) - 1.0) if evs else 0
out = []
for e in evs:
    if e['k'] == 'say':
        out.append({'t': round(e['t'] - t0, 2), 'k': 'say', 'text': e['text']})
    else:
        out.append({'t': round(e['t'] - t0, 2), 'k': 'op', 'op': e['op']})
os.makedirs(os.path.join(here, 'demos'), exist_ok=True)
json.dump({'from': os.path.basename(path), 'events': out}, open(os.path.join(here, 'demos', name + '.json'), 'w'), ensure_ascii=False)
print('%d events, %.0f s -> demos/%s.json' % (len(out), out[-1]['t'] if out else 0, name))
