"""Where the Codex command-line tool is on this computer. Shared by go.py (Python 3.9, nothing installed) and fast_agent.py."""

import os
import shutil
import sys


def find_codex():
    """The path of the signed-in Codex app's or tool's executable, or None. CODEX=path names one outright."""
    places = [os.environ.get('CODEX'), shutil.which('codex')]
    if sys.platform == 'darwin':
        for base in ('/Applications', os.path.expanduser('~/Applications')):
            for app in ('Codex.app', 'ChatGPT.app'):
                root = os.path.join(base, app, 'Contents', 'Resources', 'codex-cli')
                places.extend(os.path.join(root, tail) for tail in ('bin/codex', 'CodexCLI.app/Contents/MacOS/codex'))
    if sys.platform.startswith('win'):     # the Codex app's own copy, where its installer usually puts it (a guess: `CODEX=path` settles it if these miss)
        for base in (os.environ.get('LOCALAPPDATA'), os.environ.get('PROGRAMFILES')):
            for app in ('Programs\\Codex', 'Codex', 'Programs\\ChatGPT', 'OpenAI\\Codex'):
                if base:
                    places.append(os.path.join(base, app, 'resources', 'codex-cli', 'bin', 'codex.exe'))
    return next((c for c in places if c and os.path.isfile(c)), None)
