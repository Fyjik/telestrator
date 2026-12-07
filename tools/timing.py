#!/usr/bin/env python3
# tools/timing.py [LOOK ...] -> when each piece of an answer went out, in seconds after its look arrived, read from events.log:
# first words, each later piece, the last. With no look named, the last eight asked looks. For comparing rehearsals (TELE_DIR=stage for the staging log).
import json, os, sys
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
