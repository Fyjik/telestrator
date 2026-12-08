#!/usr/bin/env python3
"""Plays a written talk into the slides server as if it were being spoken: words arrive a few at a time, as a browser's
speech recognition gives them, and each sentence is made final when it ends.  A rehearsal for the scribe and the board.

    tools/replay.py talks/NAME.txt [words a minute, 155] [--new] [--raw]      (--new starts a fresh talk first)
A blank line in the file is a pause of two seconds; a line that is only a number is a pause of that many seconds;
a line that starts NOTE: is the speaker's typed note to the board, not speech.
"""
import json, re, sys, time, urllib.request
PORT = __import__('os').environ.get('SLIDES_PORT', '8830')


def post(path, body):
    return json.loads(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%s/%s' % (PORT, path), data=json.dumps(body).encode()), timeout=10).read())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    wpm = float(args[1]) if len(args) > 1 else 155.0
    if '--new' in sys.argv:
        post('new', {})
        time.sleep(.5)
    per = 60.0 / wpm
    raw = '--raw' in sys.argv   # as a browser's recognition gives it: lower case, no punctuation
    clean = (lambda t: re.sub(r'\s+', ' ', re.sub(r"[^\w\s'%$-]", ' ', t)).strip().lower()) if raw else (lambda t: t)
    for para in open(args[0]).read().split('\n'):
        para = para.strip()
        if not para:
            time.sleep(2)
            continue
        if para.startswith('NOTE:'):            # what the speaker typed in the box before starting ("handwritten, like a tablet lesson")
            post('note', {'text': para[5:].strip()})
            time.sleep(1)
            continue
        if re.fullmatch(r'[\d.]+', para):
            time.sleep(float(para))
            continue
        for sent in re.findall(r'[^.!?]+[.!?]+["\')]*|[^.!?]+$', para):
            words = sent.split()
            if not words:
                continue
            said = []
            last = 0
            for w in words:
                said.append(w)
                time.sleep(per * (1 + .25 * (len(w) > 7)))
                if time.time() - last > .7 and len(said) < len(words):
                    post('say', {'text': clean(' '.join(said)), 'final': False})
                    last = time.time()
            post('say', {'text': clean(' '.join(said)), 'final': True})
            time.sleep(.35)
    print('talk played')


if __name__ == '__main__':
    main()
