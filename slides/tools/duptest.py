#!/usr/bin/env python3
"""The page's duplicate catcher: what it must catch and what it must leave alone. Runs the server's own code, no server needed.
   python3 tools/duptest.py"""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1] + ['8899']
sys.path.insert(0, HERE)
os.chdir(HERE)
import server as V

ok, bad = [], []
def check(what, cond, extra=''):
    (ok if cond else bad).append(what)
    print(('ok   ' if cond else 'FAIL ') + what + ('' if cond else '   ' + str(extra)[:200]))

def board():
    V.fresh()
    V.S['agents']['SC'] = {'role': 'scribe'}
    V.S['agents']['AR'] = {'role': 'aide'}
    return V.S['slides'][V.S['cur']]

def send(op, by):
    c, w = V.tidy(dict(op), by)
    if c:
        V.push(c, by)
    return c, w

def erased_by_server(ids):
    return [i for f in V.S['feed'] if f.get('by') == 'server' and f['op'].get('op') == 'erase' for i in f['op'].get('ids', []) if i in ids]

ART = "<svg viewBox='0 0 100 60'><g id='scale'><path d='M10 50 L90 50'/></g><text id='q' x='40' y='20'>%s</text></svg>"

# 1208-203047: empty numbered points, then a drawing labelled "?"
sl = board()
send({'op': 'add', 'kind': 'point', 'id': 'p1', 'text': '', 'n': 1, 'at': 'top left'}, 'SC')
send({'op': 'add', 'kind': 'point', 'id': 'p2', 'text': '', 'n': 2, 'at': 'under p1'}, 'SC')
send({'op': 'add', 'kind': 'art', 'id': 'a-scale', 'svg': ART % '?'}, 'AR')
check('empty numbered points survive a drawing labelled "?"', not erased_by_server(['p1', 'p2']) and 'p1' in sl['things'] and 'p2' in sl['things'], V.S['feed'][-3:])

sl = board()
send({'op': 'add', 'kind': 'point', 'id': 'p1', 'text': 'tax', 'n': 1}, 'SC')
send({'op': 'add', 'kind': 'art', 'id': 'a1', 'svg': ART % 'tax'}, 'AR')
check('a point is never erased by the catcher, even saying the label', not erased_by_server(['p1']))

sl = board()
send({'op': 'add', 'kind': 'text', 'id': 't1', 'text': 'Ok', 'at': 'top left'}, 'SC')
send({'op': 'add', 'kind': 'art', 'id': 'a1', 'svg': ART % 'ok!'}, 'AR')
check('one short common word is not a duplicate', not erased_by_server(['t1']))

sl = board()
send({'op': 'add', 'kind': 'text', 'id': 't1', 'text': '...', 'at': 'top left'}, 'SC')
send({'op': 'add', 'kind': 'art', 'id': 'a1', 'svg': ART % '!'}, 'AR')
check('punctuation is not a duplicate of punctuation', not erased_by_server(['t1']))

# what it must still catch
sl = board()
send({'op': 'add', 'kind': 'big', 'id': 'b', 'text': '$10 billion', 'at': 'top right'}, 'SC')
send({'op': 'add', 'kind': 'sketch', 'id': 'a-ceo', 'shapes': [{'s': 'bubble', 'p': [52, 8, 44], 't': '$10 billion!', 'id': 'bb'}]}, 'AR')
check('a big number said word for word by a drawing gives way to it', erased_by_server(['b']) == ['b'])
c, w = send({'op': 'add', 'kind': 'big', 'id': 'b2', 'text': '$10 billion', 'at': 'top right'}, 'SC')
check('and is not written again', c is None and 'not written' in str(w), w)

sl = board()
send({'op': 'add', 'kind': 'text', 'id': 'w', 'text': 'good for the world?', 'size': 'large'}, 'SC')
send({'op': 'add', 'kind': 'art', 'id': 'a-world', 'svg': ART % 'good for the world?'}, 'AR')
check('a large line said word for word by a label gives way', erased_by_server(['w']) == ['w'])
c, w = send({'op': 'erase', 'ids': ['a-world.q']}, 'AR')
check('the kept label is not rubbed out by its own hand a moment later', 'q' in str(V.S['slides'][V.S['cur']]['things']['a-world'].get('shapes')) and c is None, (c, w))

print('%d ok, %d failed' % (len(ok), len(bad)))
sys.exit(1 if bad else 0)
