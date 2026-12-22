"""Tom's own voice: a line said aloud in the room, when the author judges that the moment wants one.

Most of the time a board is seen and not heard, and nothing here ever decides to
speak. The author sends {"op":"say"}; this makes the line (ElevenLabs), waits
for a gap in the talk so that it never speaks over a person, has the listening
page play it, and keeps the board from hearing its own voice as the room's.
The sound stays in memory. A record of what was said goes in the talk's log.
"""
import difflib
import itertools
import json
import re
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

VOICES = {     # the same people the glasses speak with
    'adam': ('s3TPKV1kjDlVtZbl4Ksh', 'young, natural, like a friend; your own voice unless you want another'),
    'ryan': ('tJHJUEHzOkMoPmJJ5jo2', 'gentle, calm, American'),
    'don': ('8IbUB2LiiCZ85IJAHNnZ', 'casual, light, American'),
    'archer': ('L0Dsvb3SLTyegXwtm47J', 'calm, British'),
    'bateman': ('XTdzBt8oIEvodkwhxeA0', 'deep and smooth'),
    'lowell': ('XxGp0QgHUscY6yYqUxAi', 'an older man, warm'),
    'alice': ('Xb7hH8MSUJpSbSDYk0k2', 'clear, British, a woman'),
    'hope': ('uYXf8XasLslADfZ2MB4u', 'bright, friendly, a woman'),
    'jessica': ('cgSgspJ2msm6clMCkdW9', 'young, playful, a woman'),
}
OWN = 'adam'
MODEL = 'eleven_v4_turbo'
LINE, LINES, TALK = 400, 12, 8000     # characters in a line, lines in one say, characters in a talk
GAP, PATIENCE = .8, 8     # seconds of nobody speaking before it begins, and how long it will wait for them
ECHO = 6     # a phrase can settle this long after the line that caused it has ended


def _said(line):
    return re.sub(r'\[[^\]]*\]', ' ', line)


def _words(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def without(text, line, over=False):
    """What is left of `text` when `line`, heard back by the microphone and perhaps a little wrong, is taken out: only a stretch of three or more words of somebody else's.
    Words the two have in common are its echo only when they run on (four at least, five once the line is `over`) or make up most of what was heard: "most of it is in the roof" is an answer."""
    parts = text.split()
    heard = [''.join(_words(p)) for p in parts]
    spoken = [''.join(_words(w)) for w in _words(_said(line))]
    own, run_on = set(), 0
    for m in difflib.SequenceMatcher(None, heard, spoken, autojunk=False).get_matching_blocks():
        # One common word in the middle of a person's sentence is theirs.
        if m.size > 1 or m.size and (m.a == 0 or m.a - 1 in own or m.a - 2 in own):
            own.update(range(m.a, m.a + m.size))
            run_on = max(run_on, m.size)
    if run_on < (5 if over else 4) and len(own) < .6 * len(parts) or over and len(own) < 3:
        own = set() if over else set(itertools.takewhile(lambda i: i in own, range(len(parts))))     # while it speaks, a word or two at the very start is still its own
    if not own:
        return text
    left, run = [], []
    for i, p in enumerate(parts + ['']):
        if i < len(parts) and i not in own:
            run.append(p)
            continue
        left += run if len(run) > 2 else []
        run = []
    return ' '.join(left)


class Voice:
    """One board's voice. `lock` is the server's; `push` puts an operation on the page's feed and is called under it."""

    def __init__(self, lock, key, push, act, log, quiet, page, talk):
        self.lock, self.key, self.push, self.act, self.log = lock, key, push, act, log
        self.quiet, self.page, self.talk = quiet, page, talk
        self.sounds, self.turn, self.news = {}, threading.Lock(), []
        self.clear()

    def clear(self):
        """A new talk."""
        self.now, self.last, self.stop, self.spent = None, [], 0, 0
        self.sounds.clear()
        self.news.clear()

    def voices(self):
        """Who it can speak as, or nothing where there is no key."""
        return {k: v[1] for k, v in VOICES.items()} if self.key() else {}

    def say(self, op, by):
        """Take one {"op":"say"}. Returns what is wrong with it, or None. Called under the lock."""
        if not self.key():
            return 'there is no voice on this computer (it needs an ElevenLabs key): a reply in ink says it instead'
        raw = op.get('lines') if isinstance(op.get('lines'), list) else [op]
        lines = []
        for x in raw[:LINES]:
            x = {'text': x} if isinstance(x, str) else x if isinstance(x, dict) else {}
            text = ' '.join(str(x.get('text') or '').split())[:LINE]
            if not re.search(r'\w', _said(text)):
                continue
            who = str(x.get('voice') or op.get('voice') or OWN).lower()
            if who not in VOICES:
                return 'no voice called "%s" (%s)' % (who[:20], ', '.join(VOICES))
            do = x.get('do') if x is not op or 'do' in op else None
            do = [do] if isinstance(do, dict) else do if isinstance(do, list) else []
            lines.append({'text': text, 'voice': who, 'do': [o for o in do if isinstance(o, dict) and o.get('op') != 'say'][:12]})
        if not lines:
            return 'say needs "text", or "lines" with a text each'
        size = sum(len(x['text']) for x in lines)
        if self.spent + size > TALK:
            return 'your voice has said as much as it can in one talk (%d characters): a reply in ink still works' % TALK
        if not self.page():
            return 'no screen here can play sound just now: a reply in ink says it instead'
        self.spent += size
        threading.Thread(target=self._speak, args=(lines, by, op.get('now') is True, self.talk(), self.stop), daemon=True).start()
        return None

    def _make(self, line):
        req = urllib.request.Request(
            'https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_64' % VOICES[line['voice']][0],
            data=json.dumps({'text': line['text'], 'model_id': MODEL}).encode(),
            headers={'xi-api-key': self.key(), 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
        with urllib.request.urlopen(req, timeout=12) as r:
            data = r.read(4000000)
        if len(data) < 500:
            raise ValueError('no sound came back')
        return data

    def _speak(self, lines, by, now, talk, stop):
        """Lines are made side by side and handed to the page one after another, each as the last one ends."""
        stale = lambda: talk != self.talk() or stop != self.stop
        with ThreadPoolExecutor(4) as pool, self.turn:
            made = [pool.submit(self._make, x) for x in lines]
            for i, line in enumerate(lines):
                try:
                    data = made[i].result()
                except Exception as e:
                    with self.lock:
                        self.log('voice_failed', by=by, why=str(e)[:120])
                        self.news.append({'not_said': line['text'][:120], 'why': 'the voice could not be made'})
                    return
                end = time.monotonic() + PATIENCE
                while i == 0 and not now and not stale() and self.quiet() < GAP:
                    if time.monotonic() > end:
                        with self.lock:
                            self.news.append({'not_said': line['text'][:120], 'why': 'people were talking and left no gap'})
                        return
                    time.sleep(.1)
                key = '%s-%d' % (format(int(time.time() * 1000), 'x'), i)
                with self.lock:
                    if stale():
                        return
                    self.sounds[key] = data
                    for old in list(self.sounds)[:-16]:
                        del self.sounds[old]
                    self.now = dict(line, key=key, by=by, state='sent', at=time.time())
                    self.push({'op': 'say', 'id': key, 'src': 'voice/' + key, 'page': self.page()}, by)
                if not self._finished(key, stale):
                    return

    def _finished(self, key, stale):
        """Wait for the page: to begin within a few seconds, and then to end."""
        begun = time.monotonic()
        while time.monotonic() - begun < 60:
            line = self.now
            if stale() or not line or line['key'] != key:
                return False
            if line['state'] == 'ended':
                return True
            if line['state'] == 'failed' or line['state'] == 'sent' and time.monotonic() - begun > 6:
                with self.lock:
                    self.now = None
                    self.news.append({'not_said': line['text'][:120], 'why': 'the screen could not play it'})
                return False
            time.sleep(.05)
        return False

    def spoke(self, key, state):
        """The page: a line has begun, ended or failed. Called under the lock."""
        line = self.now
        if not line or line['key'] != key or state not in ('began', 'ended', 'failed'):
            return False
        if state == 'began' and line['state'] == 'sent':
            line.update(state='began', at=time.time())
            self.log('spoken', by=line['by'], text=line['text'], voice=line['voice'], key=key)
            self.news.append({'said': line['text'][:120], **({'as': line['voice']} if line['voice'] != OWN else {})})
            if line['do']:
                self.act(line['do'], line['by'])
        elif state != 'began':
            line['state'] = state
        if state == 'ended':
            self.last = [x for x in self.last if time.time() - x[1] < ECHO][-6:] + [(line['text'], time.time())]
        return True

    def hush(self, why=''):
        """Stop speaking, now. Called under the lock."""
        line, self.now = self.now, None
        self.stop += 1
        if line and line['state'] in ('sent', 'began'):
            self.last.append((line['text'], time.time()))
            self.push({'op': 'hush'}, 'server')
            if why:
                self.news.append({'cut_short': line['text'][:120], 'why': why})

    def others(self, text):
        """Take its own voice out of what the microphone heard. If somebody is talking over it, it stops. Called under the lock."""
        self.last = [x for x in self.last if time.time() - x[1] < ECHO]
        playing = self.now if self.now and self.now['state'] == 'began' else None
        for line in [playing['text']] if playing else []:
            text = without(text, line)
        for line, _ in self.last:
            text = without(text, line, over=True)
        if playing and len(text.split()) >= 3:
            self.hush('somebody began to speak')
        return text

    def told(self):
        """What became of its lines since the author last heard. Called under the lock."""
        news, self.news = self.news[-6:], []
        return news
