"""Print the board's own finished drawings after a talk. No work while speaking."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
import threading
from http.server import ThreadingHTTPServer

if __package__:
    from . import go
else:
    import go

MOST = 40


def pages(feed):
    """Keep the last useful state of each board, including later visits.
    A wipe gets a new page. A passing gesture or an empty board doesn't.
    """
    look = None
    boards = [[]]
    current = 0
    kept = {}
    for event in feed:
        op = event['op']
        kind = op.get('op')
        if kind == 'look':
            look = event
            continue
        if kind == 'slide':
            current = len(boards)
            boards.append([])
        if kind == 'show':
            n = op.get('slide', 0) - 1
            if 0 <= n < len(boards):
                current = n
            continue
        board = boards[current]
        if kind in ('wipe', 'clear'):
            boards[current] = board = board.copy()   # keep the previous page, replay any carried ink
        if kind in ('camera', 'focus') or kind == 'add' and op.get('life'):
            continue
        if kind == 'fade' and op.get('for'):
            continue
        if kind == 'mark' and not (op.get('stay') or op.get('how') in ('check', 'cross', 'strike')):
            continue
        board.append(event)
        if kind in ('add', 'fill', 'swap', 'draw') or op.get('title') or kind == 'title' and op.get('text'):
            kept[id(board)] = (current, look, board, len(board))
        elif id(board) in kept and kind not in ('ask', 'erase'):
            kept[id(board)] = (current, look, board, len(board))
    chosen = list(kept.values())
    if len(chosen) > MOST:
        chosen = [chosen[round(i * (len(chosen)-1)/(MOST-1))] for i in range(MOST)]
    return [{'number': n+1, 'events': ([look] if look else []) + board[:end]}
            for n, look, board, end in chosen]


def browser():
    app = go.find_chrome()
    if app and go.MAC:
        for root in (Path('/Applications'), Path.home() / 'Applications'):
            path = root / (app+'.app') / 'Contents/MacOS' / app
            if path.is_file():
                return str(path)
        return None
    return app


def render(feed, output, handler):
    sheets = pages(feed)
    chrome = browser()
    if not sheets or not chrome:
        return False
    # Each page has its own copy of the projector, so a change of look
    # can't recolour the earlier pages. Only static board assets are served.
    key = '/' + secrets.token_urlsafe()
    data = json.dumps(sheets).replace('<', r'\u003c')
    html = """<!doctype html><meta charset="utf-8"><style>
        @page {size:1280px 720px;margin:0} body{margin:0}
        iframe{display:block;border:0;width:1280px;height:720px;break-after:page}
        iframe:last-child{break-after:auto}
        </style><script>window.sheets=%s</script>""" % data
    html += ''.join('<iframe src="/?clean=1&see=1&sheet=%d"></iframe>' % i for i in range(len(sheets)))

    class Print(handler):
        def trusted(self):
            return self.headers.get('Host') == '127.0.0.1:%d' % self.server.server_port

        def do_GET(self):
            path = self.path.split('?')[0]
            if self.trusted() and path == key:
                return self.send(200, html, 'text/html; charset=utf-8')
            if path in ('/', '/scribe.js', '/kit.js', '/props.js', '/board.js', '/ink.js', '/presenter.js') or path.startswith(('/fonts/', '/pic/', '/ref/')):
                return super().do_GET()
            self.send_error(404)

        def do_POST(self):
            self.send_error(405)

    with tempfile.TemporaryDirectory() as profile, ThreadingHTTPServer(('127.0.0.1', 0), Print) as srv:
        threading.Thread(target=srv.serve_forever, args=(.05,), daemon=True).start()
        try:
            subprocess.run([chrome, '--headless', '--no-first-run', '--disable-extensions',
                            '--no-default-browser-check', '--user-data-dir=' + profile,
                            '--no-pdf-header-footer', '--virtual-time-budget=3000',
                            '--print-to-pdf=' + os.path.abspath(output),
                            'http://127.0.0.1:%d%s' % (srv.server_port, key)],
                           timeout=45, check=True, capture_output=True, start_new_session=os.name != 'nt')
            with open(output, 'rb') as pdf:
                return pdf.read(5) == b'%PDF-'
        finally:
            srv.shutdown()
