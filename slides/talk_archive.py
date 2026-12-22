"""Local Slides library. The event logs stay where replay tools expect them."""
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time


def root(sessions):
    return Path(sessions) / 'Talks'


def stamp(seconds):
    minutes, sec = divmod(max(0, int(seconds)), 60)
    return '%d:%02d:%02d' % (minutes // 60, minutes % 60, sec) if minutes >= 60 else '%d:%02d' % (minutes, sec)


def write(path, text):
    """A crash can leave a temporary file, never half of the previous save."""
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                     prefix='.saving-', delete=False) as tmp:
        tmp.write(text)
    os.replace(tmp.name, path)


def folder(sessions, state):
    if 'folder' not in state:
        date = time.strftime('%Y-%m-%d %H.%M.%S', time.localtime(state['started']))
        path = root(sessions) / ('%s [%s]' % (date, state['sid']))
        path.mkdir(parents=True, exist_ok=True)
        state['folder'] = path
    return state['folder']


def title(feed, words):
    # Use Tom's actual heading. A words-only talk gets its first line.
    for event in feed:
        op = event['op']
        heading = op.get('title') or (op.get('text') if op.get('op') == 'title' else '')
        if isinstance(heading, str) and heading.strip():
            return ' '.join(heading.split())[:90]
    for event in feed:
        op = event['op']
        text = op.get('text') or op.get('label')
        if op.get('op') == 'add' and isinstance(text, str) and text.strip():
            return ' '.join(text.split()[:10])[:85]
    return next((' '.join(w['text'].split()[:10])[:85] for w in words if w['text'].strip()), 'Untitled talk')


def save(sessions, state, board, elapsed, final):
    path = folder(sessions, state)
    words, feed = board['heard'], board['feed']
    name = title(feed, words)
    pages = len(board['slides']) if 'slides' in board else 1 + sum(e['op']['op'] == 'slide' for e in feed)
    info = dict(id=state['sid'], ended=time.time(), seconds=round(elapsed, 1), slides=pages,
                title=name, finished=final, continued_from=state.get('continued_from'))
    heading = [name, time.strftime('%A, %B %d, %Y at %H:%M', time.localtime(state['started'])),
               '%s · %s' % (stamp(elapsed), '1 board' if pages == 1 else '%d boards' % pages)]
    if info['continued_from']:
        heading.append('Continued from [%s]. Earlier audio stays in that folder.' % info['continued_from'])
    transcript = ['[%s] %s' % (stamp(w['t'] - board['offset']), w['text']) for w in words]
    log = Path(sessions) / (state['sid'] + '.jsonl')
    board['log_offset'] = log.stat().st_size if log.exists() else 0
    write(path / 'Board.json', json.dumps(board, ensure_ascii=False, separators=(',', ':')))
    write(path / 'Transcript.txt', '\n'.join(heading + [''] + (transcript or ['No transcribed speech.'])) + '\n')
    write(path / 'Talk.json', json.dumps(info, ensure_ascii=False, indent=2))
    if final:
        safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', name).strip(' .')[:48] or 'Talk'
        named = path.with_name('%s — %s [%s]' % (path.name[:19], safe, state['sid']))
        if path != named:
            try:
                path.rename(named)
                state['folder'] = named
            except OSError:
                pass  # Windows may be playing a recording. Keep the dated folder.
        handout(sessions, state['sid'], state['folder'])


def handout(sessions, sid, path):
    """The talk's folder shows the PDF too: the same file under a second name, or a copy where the disk has no hard links."""
    pdf, shown = Path(sessions) / (sid + '.pdf'), path / 'Slides.pdf'
    if pdf.is_file():
        try:
            shown.unlink(missing_ok=True)
            try:
                os.link(pdf, shown)
            except OSError:
                shutil.copyfile(pdf, shown)
        except OSError as exc:
            print('The PDF is available at %s. Could not put it in the talk folder: %s' % (pdf, exc), flush=True)


def saved(sessions, port):
    """List small summaries only. Never serve client-supplied file paths."""
    for path in root(sessions).glob('*/Talk.json'):
        try:
            info = json.loads(path.read_text(encoding='utf-8'))
            if (not isinstance(info, dict) or not valid(info.get('id'), port)
                    or not path.parent.name.endswith('[%s]' % info['id'])
                    or not isinstance(info.get('ended'), (int, float))
                    or not (path.parent / 'Board.json').is_file()):
                continue
            yield info, path.parent
        except (OSError, ValueError):
            continue


def valid(sid, port):
    suffix = '' if port == 8830 else '-' + str(port)
    return isinstance(sid, str) and re.fullmatch(r'\d{4}-\d{6}' + suffix + r'(?:-\d{16,})?', sid)


def load(path, journal=None):
    data = json.loads((path / 'Board.json').read_text(encoding='utf-8'))
    # Only data that belongs to the board. No old agent, mic, pending work or paths.
    board = {k: data[k] for k in ('feed', 'heard') if isinstance(data.get(k), list)}
    for event in board['feed']:
        if not isinstance(event['op']['op'], str):
            raise ValueError('Invalid drawing')
    for word in board['heard']:
        if not isinstance(word['text'], str):
            raise ValueError('Invalid transcript')
    if data.get('slides') and 0 <= data['cur'] < len(data['slides']):
        board.update({k:data[k] for k in ('slides', 'cur', 'nid', 'look_open')})
        board.update({k:data[k] for k in ('look', 'look_chosen') if data.get(k)})
    if journal and journal.is_file():
        tail = read_log(journal, data['log_offset'])
        board['heard'].extend(tail['heard'])
        if tail['feed']:
            board['extra'] = tail['feed']
    # Ignore time spent sitting on the launch screen before Start.
    for group in ('feed', 'heard', 'extra'):
        for event in board.get(group, ()):
            event['t'] = max(0, event['t'] - data.get('offset', 0))
    return board


def read_log(path, offset=0):
    """Salvage old releases' public records, including a torn last line."""
    feed, words = [], []
    with path.open('rb') as source:
        source.seek(offset)
        for raw in source:
            try:
                line = json.loads(raw)
                at = float(line['t'])
                if line['k'] == 'say' and isinstance(line.get('text'), str):
                    words.append(dict(t=at, text=line['text']))
                elif line['k'] == 'op' and isinstance(line['op']['op'], str):
                    feed.append(dict(t=at, op=line['op'], by=line.get('by', 'Tom'), seq=len(feed)+1))
            except (KeyError, ValueError, TypeError):
                continue
    return dict(feed=feed, heard=words)


def earlier(sessions, port, known):
    for path in Path(sessions).glob('*.jsonl'):
        if path.stem in known or not valid(path.stem, port):
            continue
        try:
            board = read_log(path)
            feed, words = board['feed'], board['heard']
            if not words and not any(e['op']['op'] in ('title','add','draw','slide','link') for e in feed):
                continue
            yield dict(id=path.stem, ended=path.stat().st_mtime, title=title(feed, words),
                       slides=1 + sum(e['op']['op'] == 'slide' for e in feed), legacy=True,
                       seconds=max([0] + [e['t'] for e in words[-1:] + feed[-1:]]))
        except OSError:
            continue


def discard(path):
    # Only this take. A continuation never owns its original.
    for entry in path.iterdir():
        if (entry.name in ('Talk.json', 'Transcript.txt', 'Board.json', 'Slides.pdf')
                or entry.name.startswith('.saving-') or re.fullmatch(r'Recording (?:\d+\.(?:webm|m4a)|preview-[\w-]+\.mp3)', entry.name)):
            entry.unlink(missing_ok=True)
    try:
        path.rmdir()
    except OSError:
        pass  # leave unrelated files alone
