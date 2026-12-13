#!/usr/bin/env python3
"""Start Telestrator Slides on this computer with one command.

    python3 slides/go.py              start a board and open it in Chrome
    python3 slides/go.py check        say what is here and what is missing, in plain words
    python3 slides/go.py shortcut     put a "Telestrator" launcher on the Desktop
    python3 slides/go.py stop         end the board this command started

A board needs an author, the AI that listens and draws. Two kinds are known here:

    codex   the streaming author (slides/tom): one signed-in Codex conversation, started by this
            command with nothing else to do. Chosen when the Codex app or tool is signed in.
    agent   the assistant that ran this command takes the seat (Claude Code, or any agent with
            a shell). This command starts the board and prints what that assistant does next.

START.md at the top of the repository is the page for an assistant setting this up for someone.
Written for Python 3.9 and later, with nothing to install.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
PIDS = os.path.join(HERE, '.go.json')     # what this command started, so that stop ends only that
MAC = sys.platform == 'darwin'
WIN = sys.platform.startswith('win')


def find_chrome():
    """Chrome or Edge: the browsers whose own speech recognition the board can listen with at no cost."""
    if MAC:
        for app in ('Google Chrome', 'Microsoft Edge'):
            for root in ('/Applications', os.path.expanduser('~/Applications')):
                if os.path.isdir(os.path.join(root, app + '.app')):
                    return app
        return None
    if WIN:
        for base in (os.environ.get('PROGRAMFILES'), os.environ.get('PROGRAMFILES(X86)'), os.environ.get('LOCALAPPDATA')):
            for tail in (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe'):
                if base and os.path.isfile(os.path.join(base, tail)):
                    return os.path.join(base, tail)
        return None
    for name in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge'):
        if shutil.which(name):
            return shutil.which(name)
    return None


def find_codex():
    places = [os.environ.get('CODEX'), shutil.which('codex')]
    if MAC:
        for base in ('/Applications', os.path.expanduser('~/Applications')):
            for app in ('Codex.app', 'ChatGPT.app'):
                root = os.path.join(base, app, 'Contents', 'Resources', 'codex-cli')
                places.extend(os.path.join(root, tail) for tail in ('bin/codex', 'CodexCLI.app/Contents/MacOS/codex'))
    if WIN:     # the Codex app's own copy, where its installer usually puts it (a guess: `CODEX=path` settles it if these miss)
        for base in (os.environ.get('LOCALAPPDATA'), os.environ.get('PROGRAMFILES')):
            for app in ('Programs\\Codex', 'Codex', 'Programs\\ChatGPT', 'OpenAI\\Codex'):
                if base:
                    places.append(os.path.join(base, app, 'resources', 'codex-cli', 'bin', 'codex.exe'))
    for c in places:
        if c and os.path.isfile(c):
            return c
    return None


def check_version(cli):
    """Inspect the actual client chosen for a new board. Never require an upgrade."""
    try:
        result = subprocess.run([cli, '--version'], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=4)
        match = re.search(r'\b(\d+)\.(\d+)\.(\d+)\b', result.stdout) if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, UnicodeError):
        match = None
    print('Codex CLI for a new board: %s (%s)' % (match[0] if match else 'version unknown', cli))
    # A known working version for Astra, not a claim about today's latest release.
    if match and tuple(map(int, match.groups())) < (0, 177, 1):
        print('This predates the client tested with GPT-6.3 Astra (0.177.1). Check for an update. '
              'A separate command-line installation can take precedence over the desktop app.')


def codex_signed_in(cli):
    try:
        r = subprocess.run([cli, 'login', 'status'], capture_output=True, text=True, timeout=20)
        return r.returncode == 0 and 'not logged in' not in (r.stdout + r.stderr).lower()
    except (OSError, subprocess.SubprocessError):
        return False


def state(port, timeout=1.5):
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/state' % port, timeout=timeout) as r:
            return json.load(r)
    except Exception:
        return None


def survey():
    chrome, codex = find_chrome(), find_codex()
    return {'python': sys.version_info >= (3, 9), 'chrome': chrome, 'codex': codex, 'codex_in': bool(codex) and codex_signed_in(codex),
            'node': shutil.which('node')}


def say_engine(st):
    engine = st.get('agents', {}).get(st.get('author'), {}).get('engine')
    if engine:
        speed = {'default': 'Standard', 'priority': 'Fast', 'fast': 'Fast', 'ultrafast': 'Ultrafast'}.get(engine['tier'], engine['tier'])
        print('Tom connected through Codex with %s at %s speed.' % (engine['model'], speed))
        if engine.get('speed_fallback'):
            print('The faster speed was unavailable on this account.')
    elif st.get('author'):
        print('This author did not report a model or speed.')


def say_survey(s, port=None):
    print('Python %s: %s' % (sys.version.split()[0], 'fine' if s['python'] else 'too old. Telestrator needs Python 3.9 or later'))
    print('Browser: %s' % (('%s, which can listen with its own speech recognition' % os.path.basename(str(s['chrome'])).replace('.exe', '')) if s['chrome']
                           else 'no Chrome or Edge found. The board listens through one of them; install Google Chrome'))
    if s['codex'] and s['codex_in']:
        check_version(s['codex'])
    if port is None:
        try:
            with open(PIDS) as f:
                port = json.load(f).get('port')
        except (OSError, ValueError):
            pass
    port = port or 8830
    st = state(port)
    if st:
        who = st.get('author')
        print('A board is running on port %d: %s' % (port, ('its author, %s, is at the board' % who) if who else 'NO AUTHOR is at the board yet, so nothing will be drawn (start one: see START.md, step 3)'))
        say_engine(st)
        print('Words received this talk: %d. Press S in the presenter window to check the microphone and connection.' % st.get('words_heard', 0))
        for source, delay in st.get('next_mark_s', {}).items():
            print('Last %s request to Tom: %.1f s from recognized words to the next mark.' % (source, delay))
    elif s['codex_in']:
        print('Codex is signed in. A new board can start its own author. The board will report its model and speed once connected.')
    elif s['codex']:
        print('Could not confirm Codex sign-in. Check the app, or let the assistant running this be the author.')
    else:
        print('No Codex found. The assistant that runs this command supplies the author.')
    if not s['node']:
        print('Optional: Node is not installed. Everything works without it; with it the author can also look at a picture of its own board.')
    return s['python'] and bool(s['chrome'])


def open_board(url, chrome):
    if MAC and chrome:
        if subprocess.run(['open', '-a', chrome, url], stderr=subprocess.DEVNULL).returncode == 0:
            return
    elif chrome:
        try:
            subprocess.Popen([chrome, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except OSError:
            pass
    webbrowser.open(url)


def reads(names, most=50000):
    """How to read the briefs whole: a file longer than one read safely returns is read in two parts, cut at a heading near its middle."""
    out = []
    for n in names:
        p = os.path.join(HERE, n)
        try:
            lines = open(p, encoding='utf-8').read().split('\n')
        except OSError:
            lines = []
        if sum(len(x) + 1 for x in lines) <= most:
            out.append(p); continue
        heads = [i for i, x in enumerate(lines) if x.startswith('## ') and i > 5] or [len(lines) // 2]
        size, best = 0, heads[0]
        half = sum(len(x) + 1 for x in lines) / 2
        at = {}
        for i, x in enumerate(lines):
            at[i] = size; size += len(x) + 1
        best = min(heads, key=lambda i: abs(at[i] - half))
        out.append('%s in two reads because it is long (lines 1 to %d, then from line %d to its end)' % (p, best, best + 1))
    return '; '.join(out)


def author_prompt(port, name='K'):
    """What an assistant does to take the author's seat: the same words on every computer, with this one's paths."""
    env = '' if port == 8830 else 'SLIDES_PORT=%d ' % port
    here = HERE.replace('\\', '/')     # forward slashes: a backslash is an escape in the shell these commands run in
    f = lambda x: here + '/' + x
    sh = 'bash ' if WIN else ''     # on Windows the tools run in Git Bash, which is Claude Code's own shell there
    return ('Your NAME is %s. You are the author for a live talk: the only hand at the board, a companion thinking alongside the speaker. '
            'The board\'s name is Tom; AUTHOR.md says what to do when someone in the room speaks to it. First, in ONE message, read three files whole: '
            '%s (and, if you have a Monitor tool for streaming a command\'s output, load it). Then start `%s%s%s %s` as a background stream of the talk '
            'as AUTHOR.md says, if you can, and start the loop with an empty list: run `%s%s%s %s author` in the foreground (a long timeout: 300000 ms, or the longest your shell tool allows) with your operations as a JSON list on stdin, '
            'over and over. Paths such as tools/quick.sh in those files are inside %s. Keep commentary between turns to nothing. Someone is about to give a real talk. Stop when a reply has "stop": true, then give the report AUTHOR.md asks for.'
            % (name, reads(['AUTHOR.md', 'BOARD.md', 'LOOKS.md']), env, sh, f('tools/words.sh'), name, env, sh, f('tools/turn.sh'), name, here + (' (run them with bash too)' if WIN else '')))


def spawn(cmd, env, log):
    out = open(log, 'ab')
    kw = dict(stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, cwd=HERE)
    if WIN:
        kw['creationflags'] = getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0) | getattr(subprocess, 'DETACHED_PROCESS', 0)
    else:
        kw['start_new_session'] = True
    return subprocess.Popen(cmd, **kw)


def start(a):
    s = survey()
    if not s['python']:
        print('Python %s is too old: Telestrator needs 3.9 or later.' % sys.version.split()[0])
        return 2
    author = a.author
    if author == 'auto':
        author = 'codex' if s['codex_in'] else 'agent'
    if author == 'codex' and not s['codex_in']:
        print('The streaming author needs Codex signed in on this computer (%s).' % ('it is installed: open it and sign in' if s['codex'] else 'none was found'))
        return 2
    url = 'http://127.0.0.1:%d/' % a.port
    running = state(a.port)
    if running is not None:
        print('A board is already running at %s' % url)
        if running.get('managed_tom') and not running.get('author'):
            print('Tom is still connecting. Check the first launch window or run go.py check in a moment.')
            return 1
        say_engine(running)
        if not a.no_open:
            open_board(url, s['chrome'])
        # A previous launch may have opened a perfectly good board but no
        # author. Give the assistant a way to connect without losing the talk.
        if not running.get('author') and not running.get('scribe'):
            say_agent(a.port, url if a.no_open else None)
        return 0
    env = dict(os.environ)
    if a.private:
        env['SLIDES_PRIVATE'] = '1'
    if getattr(a, 'hear', 'ask') != 'ask':
        env['TOM_HEAR'] = 'always' if a.hear == 'always' else '0'
    if s['codex']:
        env['CODEX'] = s['codex']
    try:     # the author's tools run with the same Python that runs the board
        with open(os.path.join(HERE, '.python'), 'w') as fh:
            fh.write(sys.executable)
    except OSError:
        pass
    log = os.path.join(HERE, 'go.log')
    offset = os.path.getsize(log) if os.path.exists(log) else 0
    if author == 'codex':
        cmd = [sys.executable, '-Bu', os.path.join(HERE, 'tom', 'tom.py'), '--port', str(a.port)]
        cmd += (['--private'] if a.private else []) + (['--no-search'] if a.no_search else [])
        cmd += (['--opening-look', a.look] if a.look else []) + (['--model', a.model] if a.model else [])
        if a.stay:     # the Desktop launcher: stay in this window, so closing it ends everything
            if not s['chrome']:
                print('No Chrome or Edge found: the board listens through one of them. Install Google Chrome, then start again.')
            print('Starting Telestrator. Keep this window open while you present; close it (or press Control-C) to stop.\n', flush=True)
            return subprocess.call(cmd + ([] if a.no_open else ['--open']), cwd=HERE, env=env)
        proc = spawn(cmd, env, log)
        print('Getting the board ready. The first connection can take up to a minute.', flush=True)
        ready = wait_for(a.port, proc, 60, want_author=True)
    else:
        env['SLIDES_PORT'] = str(a.port)
        if a.look:
            env['SLIDES_OPENING_LOOK'] = a.look
        proc = spawn([sys.executable, os.path.join(HERE, 'server.py'), str(a.port)], env, log)
        ready = wait_for(a.port, proc, 45)
    if not ready:
        try:     # nothing half-started is left holding the port
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True) if WIN else os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except (OSError, ProcessLookupError):
            pass
        print('The board did not start.')
        try:
            with open(log, 'rb') as f:
                f.seek(offset)
                lines = f.read().decode(errors='replace').splitlines()
            if lines and lines[-1].startswith('Tom could not connect:'):
                print(lines[-1])
            else:
                print('Last lines of %s' % log)
                print('\n'.join(lines[-12:]))
        except OSError:
            pass
        return 1
    json.dump({'pid': proc.pid, 'port': a.port, 'author': author}, open(PIDS, 'w'))
    if not a.no_open:
        open_board(url, s['chrome'])
    if a.no_open:
        print('The board is running (no browser was opened): %s' % url)
    else:
        print('The board is open in %s: %s' % (os.path.basename(str(s['chrome'])).replace('.exe', '') if s['chrome'] else 'the browser', url))
    if not s['chrome']:
        print('No Chrome or Edge was found. The board listens through one of them: install Google Chrome and open the address there.')
    if a.private:
        print('Private session: nothing of this talk will be kept on this computer.')
    if author == 'codex':
        say_engine(ready)
        say_person(None if not a.no_open else url)
    else:
        say_agent(a.port, None if not a.no_open else url)
    print('To stop: python3 %s stop' % os.path.join(HERE, 'go.py'))
    return 0


def wait_for(port, proc, seconds, want_author=False):
    end = time.time() + seconds
    while time.time() < end:
        if proc.poll() is not None:
            return False
        st = state(port, 0.6)
        if st and (not want_author or st.get('author') == 'Tom'):
            return st
        time.sleep(0.4)
    return False


def say_person(url=None):
    print('\nFOR THE PERSON: ' + ('Open %s in Chrome.' % url if url else 'The board is open in the browser.') + ' Click "start" and allow the microphone, then just talk: the board draws as you speak. '
          '"open projector" gives a clean window to share or put on the big screen. Say "Tom, ..." to ask the board for something. '
          '"private session" on the first screen keeps no record of the talk.')


def say_agent(port, url=None):
    print('\nTHE BOARD HAS NO AUTHOR YET, and it draws nothing until it has one. Before you tell the person it is ready,'
          '\nyou, the assistant that ran this command, provide the author:')
    print('  - If you can start a background sub-agent, start one on your most capable model with the prompt below, and keep this conversation free.')
    print('  - Otherwise take the seat yourself: do what the prompt says.')
    print('  - `python3 %s check` shows whether the author has reached the board. Then tell the person what is under FOR THE PERSON.' % os.path.join(HERE, 'go.py'))
    print('\nAUTHOR PROMPT:\n' + author_prompt(port))
    say_person(url)


def stop(a):
    try:
        info = json.load(open(PIDS))
    except (OSError, ValueError):
        info = {}
    port = info.get('port', a.port)
    try:
        urllib.request.urlopen('http://127.0.0.1:%d/stop' % port, timeout=2).read()     # tells the author the talk is over
        urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d/private' % port, data=b'{"end": true, "leaving": true}'), timeout=5).read()     # a private session tidies up now, however the process ends
    except Exception:
        pass
    if WIN:  # taskkill has no graceful shutdown on which to finish the PDF
        try:
            urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d/deck' % port, data=b'{}'), timeout=50).read()
        except OSError:
            pass
    time.sleep(1)
    pid = info.get('pid')
    if pid:
        try:
            if WIN:
                subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True)
            else:
                os.killpg(os.getpgid(pid), signal.SIGTERM)     # the launcher and the server it started; a private session tidies up as it goes
        except (OSError, ProcessLookupError):
            pass
    try:
        os.remove(PIDS)
    except OSError:
        pass
    print('stopped' if pid else 'nothing started by this command was running')
    return 0


def shortcut(a):
    s = survey()
    if not s['codex_in']:
        print('A Desktop launcher needs an author that starts by itself, which today is Codex signed in on this computer. Without it, '
              'starting is one sentence to your assistant: "start Telestrator".')
        return 1
    desk = os.path.join(os.path.expanduser('~'), 'Desktop')
    if WIN:
        path = os.path.join(desk, 'Telestrator.bat')
        body = '@echo off\r\n"%s" "%s" --stay\r\n' % (sys.executable, os.path.join(HERE, 'go.py'))
    else:
        path = os.path.join(desk, 'Telestrator.command')
        body = '#!/bin/zsh -l\n# Starts Telestrator Slides. Made by slides/go.py shortcut; delete it whenever you like.\nexec "%s" "%s" --stay\n' % (sys.executable, os.path.join(HERE, 'go.py'))
    with open(path, 'w') as f:
        f.write(body)
    if not WIN:
        os.chmod(path, 0o755)
    print('Made %s. Double-click it to start a board; close its window to stop.' % path)
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', nargs='?', default='start', choices=['start', 'check', 'stop', 'shortcut', 'author-prompt'])
    p.add_argument('--author', default='auto', choices=['auto', 'codex', 'agent'])
    p.add_argument('--private', action='store_true', help='keep no record of the talk on this computer (the page has the same switch)')
    p.add_argument('--look', help='the surface to open on (chalk, paper, night ...); the author may change it')
    p.add_argument('--model', help='for the streaming author: a Codex model other than its default')
    p.add_argument('--no-search', action='store_true', help='for the streaming author: no public look-ups, for a confidential subject')
    p.add_argument('--hear', choices=['ask', 'always', 'off'], default='ask', help='with an author that takes sound (GPT-6.3 Astra): ask = it may ask to hear a moment (the default); always = every turn carries the sound as well as the words, for talks full of names and terms or a recogniser that struggles (about half a second slower a turn, and more of the plan\'s allowance); off = words only')
    p.add_argument('--port', type=int, help='board port (default 8830)')
    p.add_argument('--no-open', action='store_true', help='do not open the browser')
    p.add_argument('--stay', action='store_true', help='stay in this window until it is closed (the Desktop launcher)')
    a = p.parse_args()
    if a.what == 'check':
        return 0 if say_survey(survey(), a.port) else 1
    if a.port is None:
        a.port = 8830
    if a.what == 'stop':
        return stop(a)
    if a.what == 'shortcut':
        return shortcut(a)
    if a.what == 'author-prompt':
        print(author_prompt(a.port))
        return 0
    return start(a)


if __name__ == '__main__':
    sys.exit(main())
