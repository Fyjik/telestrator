#!/usr/bin/env python3
# tools/timing.py [LOOK ...] -> when each piece of an answer went out, in seconds after its look arrived, read from events.log:
# first words, each later piece, the last. With no look named, the last eight asked looks. For comparing rehearsals (TELE_DIR=stage for the staging log).
# A Slides session (slides/sessions/ID.jsonl) is read too: for each author, from each settled phrase to its next mark, middle and slow, and the longest still gap.
import json, os, sys
for path in [a for a in sys.argv[1:] if a.endswith('.jsonl')]:
    log = [json.loads(l) for l in open(path)]
    phrases = [r['t'] for r in log if r['k'] == 'say']
    engine = {r['by']: r['model'] for r in log if r['k'] == 'engine'}
    marks = {}
    for r in log:
        if r['k'] == 'op' and r['op'].get('op') not in ('look', 'erase', 'wipe', 'slide', 'shed', 'unmark') and r['by'] != 'server':
            marks.setdefault(r['by'], []).append(r['t'])
    for who, at in marks.items():
        wait = sorted(next(m for m in at if m >= p) - p for p in phrases if p <= at[-1]) or [0]
        print('%s  %s %s  phrase to next mark %.1f s (one in ten over %.1f), longest still %.0f s, %d marks, %d boards' % (os.path.basename(path), who, engine.get(who, ''), wait[len(wait) // 2],
              wait[len(wait) * 9 // 10], max([b - a for a, b in zip(at, at[1:])] or [0]), len(at), sum(r['k'] == 'op' and r['op'].get('op') == 'slide' for r in log)))
if sys.argv[1:] and all(a.endswith('.jsonl') for a in sys.argv[1:]): sys.exit()
R = os.environ.get('TELE_DIR') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(l) for l in open(os.path.join(R, 'events.log')) if l.strip().startswith('{')]
draws = {}
for r in rows:
    if r.get('kind') == 'draw' and r.get('look') and r.get('took_s') is not None:
        draws.setdefault(r['look'], []).append(r)
want = sys.argv[1:] or [k for k, v in draws.items() if any(x.get('say') for x in v) and max(x['took_s'] for x in v) > 3][-8:]
for lk in want:
    v = draws.get(lk) or []
    said = [x for x in v if x.get('say')]
    print('%s  first words %s s, last piece %s s, %d pieces, %d things drawn' % (lk, said[0]['took_s'] if said else '-', v[-1]['took_s'] if v else '-', len(v), sum(x.get('items') or 0 for x in v)))
    for x in v:
        print('   +%5.1f  %d things  %s' % (x['took_s'], x.get('items') or 0, (x.get('say') or '(no words)')[:110]))
