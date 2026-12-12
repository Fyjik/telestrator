#!/usr/bin/env python3
"""Plays a recorded talk's words to the board in real time, as live speech recognition would deliver them: interim text growing
phrase by phrase, made final at each pause, every word at its true moment in the recording.

    tools/timed.py PORT NAME        plays voice/samples/NAME.words.json ([{"t": seconds, "w": word}, ...]); or give a .json path
Waits until both hands are at the board (/state; NEED=1 for a scribe alone; one author is enough by itself), starts a fresh talk, then plays. Prints and, with
T0FILE=path, writes the wall-clock instant (epoch seconds) of t=0, so a recording of the board can be lined up with the audio.
At the end it waits TAIL seconds (8) and stops the hands. PAUSE (0.7 s) is the silence that ends a phrase. DELAY (0.5 s) is added to
every word: a live recogniser does not deliver a word the instant it begins (DELAY=0 sends each at its first sound).
"""
import json, os, re, sys, time, urllib.request

PORT, WORDS = sys.argv[1], sys.argv[2]
if not WORDS.endswith('.json'):
    WORDS = os.path.join(os.environ.get('SAMPLES') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'voice', 'samples'), WORDS + '.words.json')
NEED, TAIL = int(os.environ.get('NEED', 2)), float(os.environ.get('TAIL', 8))
PAUSE, DELAY = float(os.environ.get('PAUSE', .7)), float(os.environ.get('DELAY', .5))
URL = 'http://127.0.0.1:%s/' % PORT


def get(path):
    return json.loads(urllib.request.urlopen(URL + path, timeout=10).read())


def post(path, body):
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(URL + path, data=json.dumps(body).encode()), timeout=10).read())
    except Exception as e:
        print('post failed:', e, file=sys.stderr)


def clean(w):      # as a browser's recogniser gives it: lower case, no punctuation round a word (1,000 and don't stay whole)
    return re.sub(r"^[^\w$]+|[^\w%]+$", '', w.lower())


def phrases(words):
    """[(final_at, [(t, word), ...]), ...]: a phrase ends at a pause, or at a short one once it is long, as a recogniser closes them"""
    out, cur = [], []
    for i, x in enumerate(words):
        w = clean(x['w'])
        if not w:
            continue
        cur.append((x['t'] + DELAY, w))
        nxt = words[i + 1]['t'] + DELAY if i + 1 < len(words) else None
        gap = (nxt - cur[-1][0]) if nxt is not None else 99
        if gap > PAUSE + .35 or (len(cur) > 28 and gap > .45):      # a word lasts about a third of a second: the gap is from its start
            out.append((min(cur[-1][0] + .6, nxt - .05 if nxt else 1e9), cur))
            cur = []
    if cur:
        out.append((cur[-1][0] + .6, cur))
    return out


def main():
    words = json.load(open(WORDS))
    plan = phrases(words)
    print('waiting for %d hand%s (or one author) at the board on port %s ...' % (NEED, 's' if NEED > 1 else '', PORT), flush=True)
    while True:
        try:
            s = get('state')
            if (s.get('scribe') and len(s.get('agents') or {}) >= NEED) or (s.get('author') and len(s.get('agents') or {}) >= int(os.environ.get('AUTHORS', '1'))):     # AUTHORS=3: a lead and two proposers     # an author is the one hand: nobody else is coming
                break
        except Exception:
            pass
        time.sleep(1)
    time.sleep(float(os.environ.get('SETTLE', '6' if os.environ.get('TOM') else '0')))   # a speaker does not begin the instant the author arrives; the streaming author opens the talk's conversation in that time
    post('new', {})
    t0 = time.time() + 2.0          # the page clears the board for the new talk before the first word
    if os.environ.get('T0FILE'):
        open(os.environ['T0FILE'], 'w').write('%.3f' % t0)
    print('hands here; t=0 at %.3f (%s)' % (t0, time.strftime('%H:%M:%S', time.localtime(t0))), flush=True)
    try:     # the recording's own sound, for a hand that chooses to listen: tools/audio.sh cuts what has been played so far
        au = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sessions', 'audio'); os.makedirs(au, exist_ok=True)
        src = re.sub(r'\.words\.json$', '.m4a', WORDS)
        if os.path.exists(src): json.dump({'src': os.path.abspath(src), 't0': t0, 'port': PORT}, open(os.path.join(au, 'sample-%s.json' % PORT), 'w'))
    except Exception:
        pass
    for final_at, ph in plan:
        said, last = [], 0
        for t, w in ph:
            time.sleep(max(0, t0 + t - time.time()))
            said.append(w)
            if time.time() - last > .65 and len(said) < len(ph):     # the page sends interim text at most every 0.65 s
                post('say', {'text': ' '.join(said), 'final': False})
                last = time.time()
        time.sleep(max(0, t0 + final_at - time.time()))
        post('say', {'text': ' '.join(said), 'final': True})
    end = t0 + plan[-1][0] + TAIL if plan else time.time()
    time.sleep(max(0, end - time.time()))
    get('stop')
    print('talk played: %d words in %d phrases, %.1f s; hands stopped' % (sum(len(p) for _, p in plan), len(plan), time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
