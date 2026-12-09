#!/usr/bin/env python3
"""The one thought about an empty board: said once a talk to each hand when the speaker has talked about 8 s and nothing is up, never before talk, never twice, never once something is up.
   SLIDES_PORT=8832 python3 tools/emptytest.py"""
import json, os, sys, time, urllib.request

PORT = os.environ.get('SLIDES_PORT', '8832')


def post(path, body):
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%s%s' % (PORT, path), data=json.dumps(body).encode()), timeout=30).read())


def turn(name, role, ops=()):
    return post('/turn', {'name': name, 'role': role, 'ops': list(ops), 'wait': 0.3})


def say(text, final=True):
    return post('/say', {'text': text, 'final': final, 'pid': 'emptytest', 'claim': True})


ok, bad = [], []
def check(what, cond, extra=''):
    (ok if cond else bad).append(what)
    print(('ok   ' if cond else 'FAIL ') + what + ('' if cond else '   ' + str(extra)[:200]))


post('/ear', {'pid': 'emptytest'})
post('/new', {})
r = turn('EA', 'artist'); turn('ES', 'scribe')
check('nothing before any talk', 'the_board_is_still_empty' not in r)
say('so today i want to talk about', False)
time.sleep(4)
r = turn('EA', 'artist')
check('not before about 8 s of talk', 'the_board_is_still_empty' not in r, r.get('the_board_is_still_empty'))
say('so today i want to talk about tides and the moon')
time.sleep(4.5)
ra, rs = turn('EA', 'artist'), turn('ES', 'scribe')
check('said to the artist after about 8 s with nothing up', 'the_board_is_still_empty' in ra, list(ra))
check('said to the scribe too', 'the_board_is_still_empty' in rs, list(rs))
say('the moon pulls the water')
ra = turn('EA', 'artist')
check('not said twice', 'the_board_is_still_empty' not in ra)
post('/new', {})
turn('EA', 'artist'); turn('ES', 'scribe')
say('a second talk begins here', False)
time.sleep(1)
turn('ES', 'scribe', [{'op': 'add', 'kind': 'text', 'id': 't1', 'text': 'tides', 'at': 'top left'}])
time.sleep(8)
say('a second talk begins here and goes on')
ra = turn('EA', 'artist')
check('not said once something is up', 'the_board_is_still_empty' not in ra)
post('/ear', {'pid': 'emptytest', 'off': True})
print('%d ok, %d failed' % (len(ok), len(bad)))
sys.exit(1 if bad else 0)
