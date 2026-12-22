#!/usr/bin/env python3
"""A smoke test of the whole launch path, as a newcomer's computer would run it. No dependencies, any system.

    python3 slides/tools/smoke.py [PORT]

It starts a board with go.py (the assistant-as-author route, no browser), says a line to it, takes an author's turn
through the same shell tools an author uses, reads the board back, checks that a private session leaves nothing
behind, and stops everything. It prints one line per check and
exits 1 if any failed. The streaming Codex author needs a signed-in account, so it is only imported here, not run.
GitHub runs this on Windows, macOS and Linux for every push (.github/workflows/smoke.yml).
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # slides/
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8851
GO = [sys.executable, os.path.join(HERE, 'go.py')]
BASE = 'http://127.0.0.1:%d' % PORT
os.environ['SLIDES_DECK'] = '0'     # no PDF of a pretend talk
FAILED = []


def check(name, ok, note=''):
    print('%s  %s%s' % ('ok  ' if ok else 'FAIL', name, ('  (%s)' % note) if note and not ok else ''), flush=True)
    if not ok:
        FAILED.append(name)
    return ok


def get(path, timeout=10):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return r.read()


def post(path, body):
    with urllib.request.urlopen(urllib.request.Request(BASE + path, data=json.dumps(body).encode()), timeout=30) as r:
        return json.loads(r.read())


def go(*args):
    r = subprocess.run(GO + list(args), capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


def tool(name, args, stdin='', env=None):
    """An author's shell tool, run the way the author prompt says to on this system."""
    bash = shutil.which('bash')
    if not bash:
        return None
    script = (HERE + '/tools/' + name).replace('\\', '/')
    r = subprocess.run([bash, script] + args, input=stdin, capture_output=True, text=True, timeout=60,
                       env=dict(os.environ, SLIDES_PORT=str(PORT), **(env or {})))
    return r.stdout.strip() or r.stderr.strip()


def sessions():
    return [f for f in glob.glob(os.path.join(HERE, 'sessions', '*.jsonl')) if f.endswith('-%d.jsonl' % PORT)]


def one_run(private):
    label, before = 'private: ' if private else '', set(sessions())
    code, out = go('--author', 'agent', '--port', str(PORT), '--no-open', *(['--private'] if private else []))
    if not check(label + 'go.py starts a board', code == 0 and 'AUTHOR PROMPT' in out, out[-600:]):
        return
    try:
        st = json.loads(get('/state'))
        check(label + 'the board answers and says whether it is private', st.get('private') is private, str(st)[:200])
        if not private:
            page = get('/').decode('utf-8', 'replace')
            check('the page and its scripts are served', 'board.js' in page and len(get('/board.js')) > 10000 and len(get('/ink.js')) > 1000)
            fonts = set(re.findall(r"fonts/[\w.-]+\.(?:woff2|ttf)", page))
            check('the board declares its bundled fonts', bool(fonts))
            for font in sorted(fonts):
                magic = b'wOF2' if font.endswith('.woff2') else b'\x00\x01\x00\x00'
                check(font + ' is served', get('/' + font).startswith(magic))
            check('the pictures of the looks are served', len(get('/looks/storybook.jpg')) > 5000)
            code, out = go('--port', str(PORT), '--no-open')
            check('reopening a board with no author explains how to connect', code == 0 and 'AUTHOR PROMPT' in out)
            check('an approach preview is served', len(get('/looks/way-pictures.jpg')) > 1000)
            post('/note', {'text': 'Grade 5', 'approach': 'pictures'})
        post('/say', {'text': 'Today I want to explain why the seasons happen.', 'final': True, 'pid': 'smoke'})
        ops = [{'op': 'add', 'kind': 'text', 'id': 't', 'text': 'Hello from the smoke test', 'at': 'top', 'size': 'large'},
               {'op': 'add', 'kind': 'map', 'id': 'm', 'of': 'France', 'at': 'left', 'w': 50},
               {'op': 'add', 'kind': 'crowd', 'id': 'c', 'n': 30, 'arrange': 'bell', 'at': 'right', 'w': 50},
               {'op': 'add', 'kind': 'icon', 'name': 'rocket', 'at': 'bottom'}]
        reply = tool('turn.sh', ['K', 'author'], json.dumps(ops))
        if reply is None:
            check(label + 'an author turn (no bash here, so posted directly)', 'error' not in post('/turn', {'name': 'K', 'role': 'author', 'ops': ops, 'pull': 'now'}))
        else:
            try:
                r = json.loads(reply)
            except ValueError:
                r = {'error': reply[:300]}
            check(label + 'an author turn through tools/turn.sh', 'error' not in r and 'seasons' in json.dumps(r), json.dumps(r)[:400])
            if not private:
                check('the author gets both the note and the approach',
                      r.get('the_speaker_typed_this_for_you') == 'Grade 5' and 'Lead with pictures' in r.get('starting_approach', ''))
                q = tool('quick.sh', ['K', 'note', 'a passing note'])
                check('a passing note through tools/quick.sh', q is not None and 'error' not in q.lower(), (q or '')[:300])
        feed = json.loads(get('/feed?after=0&sid='))['ops']
        kinds = [o['op'].get('kind') or o['op'].get('op') for o in feed]
        check(label + 'the board holds what was drawn (writing, a map, a crowd, an icon)', len(feed) >= 4 and 'text' in kinds and kinds.count('art') >= 2, str(kinds))
        code, out = go('check')
        check(label + 'go.py check sees the author at the board', 'is at the board' in out, out[-300:])
        if not private:
            check('a record of the talk is kept', len(set(sessions()) - before) == 1)
        else:
            check('private: no record of the talk is written', set(sessions()) == before)
    finally:
        code, out = go('stop')
        time.sleep(1.5)
        try:
            get('/state', 2)
            alive = True
        except Exception:
            alive = False
        check(label + 'go.py stop ends it', 'stopped' in out and not alive, out[-200:])
    if not private:     # a newcomer's library should not open with a pretend talk
        for f in set(sessions()) - before:
            sid = os.path.basename(f)[:-len('.jsonl')]
            for folder in glob.glob(os.path.join(HERE, 'sessions', 'Talks', '*')):
                if folder.endswith('[%s]' % sid):
                    shutil.rmtree(folder)
            for kept in glob.glob(f[:-len('.jsonl')] + '.*'):     # the record, and the handout made from it
                os.remove(kept)
    if private:
        left = list(set(sessions()) - before) + glob.glob(os.path.join(HERE, 'sessions', '.private-%d' % PORT))
        check('private: nothing of the talk is left afterwards', not left, str(left))


def main():
    code, out = go('check')
    print(out.strip(), flush=True)
    check('go.py check runs', 'Python' in out)
    r = subprocess.run([sys.executable, '-c', 'import tom, fast_agent, tom_brief; print(fast_agent.MODEL)'], cwd=os.path.join(HERE, 'tom'), capture_output=True, text=True, timeout=60)
    check('the streaming author imports on this Python', r.returncode == 0, r.stderr[-400:])
    one_run(False)
    one_run(True)
    print('\n%s' % ('ALL GOOD' if not FAILED else 'FAILED: ' + '; '.join(FAILED)))
    return 1 if FAILED else 0


if __name__ == '__main__':
    sys.exit(main())
