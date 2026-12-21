#!/usr/bin/env python3
# Telestrator server. The glasses page posts a picture ("look"); a watcher takes it with /next and answers with /draw;
# the page collects the drawing from /feed. /next, /draw and /state answer only on this Mac, never through the tunnel.
# python3 server.py [port]   (default 8822)
import difflib, colorsys, select, socket, socketserver
import base64, hashlib, json, os, random, re, shutil, subprocess, sys, threading, time, urllib.request
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
MAXB = 8 * 1024 * 1024
STATIC = re.compile(r'^/(index\.html|three\.min\.js|kit\.js|live-voice\.js|props\.js|scribe\.js|fonts/[A-Za-z0-9.-]+\.(woff2|ttf)|audio/[a-z0-9-]+\.(m4a|mp3)|sounds/[a-z0-9-]+\.mp3|pictures/p-[a-f0-9]{10}\.(jpg|png))?$')
VOICE = os.environ.get('TELE_VOICE', 'Daniel')
cv = threading.Condition()
looks = []          # queue of look ids not yet handed to a watcher
meta = {}           # id -> metadata
hearing = {}        # provisional snapshots. Nothing is queued until the sound arrives.


def new_look():
    while True:
        state['n'] += 1
        i = '%s-%04d' % (time.strftime('%m%d'), state['n'])
        if not os.path.exists(os.path.join(ROOT, 'looks', i + '.jpg')):
            return i

class Feed(list):
    """Commands for the glasses. Each has a seq (its name, which its voice refers to) and an ord, given as it joins the list: the page asks
    for what is newer than the last ord it saw. It used to ask by seq, and a seq is handed out before its command is ready, so a later
    command that got into the list first (a stock pause line, ready at once) hid the opening it belonged to."""
    n = 0

    def append(self, d):
        Feed.n += 1
        d['ord'] = Feed.n
        list.append(self, d)


feed = Feed()       # commands for the glasses, each with a seq
history = []        # the last few looks: what he asked and what was said back, so any watcher can pick up the thread
voice_bridge = None  # only armed by a local watcher launched with --live-voice


def live_call(look):
    return voice_bridge and voice_bridge.for_call(meta.get(look, {}).get('live_call'))


def with_dialogue(data, look):
    # Look IDs can outlive a call. Never splice a new voice into an older look.
    data.pop('live_call', None)
    call = live_call(look)
    if call:
        data['live_voice'] = call.context()
    return data


state = {'seq': 0, 'n': 0, 'watcher': 0.0, 'waiting': 0, 'stop_epoch': 0, 'page': 0.0}
live = []           # questions still wanted: the one being answered, and any he pinched for while it was (those wait their turn)
dead = set()        # questions he has moved on from: a watcher still on one is told so
RUN = time.strftime('%H%M%S')


def live_words():
    """Speech revisions are independent of the ability to hear raw audio."""
    return bool(state.get('streams') or (not state['waiting'] and awake() and state.get('streamer')))


def direct_listener():
    """The page and incoming questions use the same audio capability."""
    return bool(state.get('listeners') or (not state['waiting'] and awake() and state.get('listener')))


def sent_so_far(phrase, pause_seq=None):
    """Only accepted pieces, never the draft a mid-sentence update interrupted."""
    lines, drew, opening = [], False, None
    for cmd in feed:
        if cmd.get('phrase') != phrase:
            continue
        # The final sound may arrive while the watcher is still drawing.
        # Before the pause, a new line can replace the opening. After it,
        # keep the first opening in order, just as the page plays it.
        after_pause = pause_seq is not None and cmd['seq'] > pause_seq
        if not after_pause and cmd.get('at_pause') is False:
            opening = None
        steps = cmd.get('steps')
        for part in [cmd] + (steps if isinstance(steps, list) else []):
            if not isinstance(part, dict):
                continue
            drew |= bool(part.get('items') or part.get('act'))
            line = part.get('say') or part.get('live_line')
            if not isinstance(line, str) or not line.strip():
                continue
            if part is cmd and cmd.get('at_pause') is True:
                if not after_pause or not opening:
                    opening = len(lines), line[:240]
            else:
                if not after_pause:
                    opening = None
                lines.append(line[:240])
    if opening and pause_seq is not None:
        lines.insert(*opening)
    receipt = dict(lines=lines[-3:], drew=drew)
    if opening and pause_seq is None:
        receipt['at_pause'] = opening[1]
    return receipt


def awake():
    """Is a watcher there? One is waiting now, or was within the last two minutes (between looks a watcher is busy answering, not waiting)."""
    return state['waiting'] > 0 or time.time() - state['watcher'] < 120


def handed(k, who=''):
    """Where the k-th picture handed to this watcher is put. Known in advance, so the watcher can ask for its next one before it exists. Each watcher has its own sequence."""
    return os.path.join(ROOT, 'looks', 'w-%s-%s%d.jpg' % (RUN, re.sub(r'[^A-Za-z0-9]', '', who)[:8], k))


def log(kind, **k):
    with open(os.path.join(ROOT, 'events.log'), 'a') as f:
        f.write(json.dumps(dict(t=round(time.time(), 2), kind=kind, **k)) + '\n')


def untag(text):
    """Delivery directions like [warmly] are for the v4 voices; every other voice would read them aloud."""
    return re.sub(r'\s{2,}', ' ', re.sub(r'\[[^\]]{1,40}\]', '', text)).strip()


LINK = re.compile(r'\[([^\]\n]{1,120})\]\(https?://[^\s)]*\)')


def unlink(d):
    """A web link written as a citation is not something to read off a wall or hear aloud: what is shown keeps its name, what is said loses it."""
    if isinstance(d, list):
        return [unlink(x) for x in d]
    if not isinstance(d, dict):
        return d
    out = {}
    for k, v in d.items():
        if k == 'say' and isinstance(v, str) and '](http' in v:
            v = re.sub(r'\s+([.,;:!?])', r'\1', re.sub(r'\s{2,}', ' ', LINK.sub(r'\1', re.sub(r'\s*\((?:%s[\s,;]*)+\)' % LINK.pattern.replace('([^', '(?:[^', 1), '', v)))).strip()
        elif k == 'text' and isinstance(v, str) and '](http' in v:
            v = LINK.sub(r'\1', v).strip()
        elif isinstance(v, (dict, list)):
            v = unlink(v)
        out[k] = v
    return out


VOICES = {'adam': 's3TPKV1kjDlVtZbl4Ksh', 'ryan': 'tJHJUEHzOkMoPmJJ5jo2', 'don': '8IbUB2LiiCZ85IJAHNnZ', 'archer': 'L0Dsvb3SLTyegXwtm47J', 'luca': '4JVOFy4SLQs9my0OLhEw', 'bateman': 'XTdzBt8oIEvodkwhxeA0', 'toby': 'pYDLV125o4CgqP8i49Lg',
          'alexandra': 'kdmDKE6EkgrWrrykO9Qt', 'hope': 'uYXf8XasLslADfZ2MB4u', 'jessica': 'cgSgspJ2msm6clMCkdW9', 'alice': 'Xb7hH8MSUJpSbSDYk0k2', 'julian': '7p1Ofvcwsv7UBPoFNcpI', 'spuds': 'NOpBlnGInO9m6vDvFkFC',   # the voices offered on the start page: Adam, then the ones he liked next ("Ryan was probably second best"), women's voices, older ones
          'will': 'bIHbv24MWmeRgasZH58o', 'mark': 'UgBBYS2sOqTuMpoF3BR0', 'lowell': 'XxGp0QgHUscY6yYqUxAi', 'cedric': 'VvVVKaa2nHZpbZdtSRSX', 'hale': 'wWWn96OtTHu1sn8SRGEr'}   # no longer on the page, kept so that a choice saved earlier still speaks
DEFAULT_VOICE = 'adam'   # run 24: "choose like a younger male voice that's more natural ... more of like a friend"; of four auditions he chose this one: "Adam is the best of the ones you have played so far"


USAGE_LOCK = threading.Lock()
LIVE = {}            # a voice line still arriving from ElevenLabs: name -> {'buf', 'done'}. It is passed on to the glasses as it comes, so the first words play about a second sooner
lv = threading.Condition()


def eleven(text, name, live=False, voice=None):
    """ElevenLabs, if Hemanth has put an API key in elevenlabs.key (optional elevenlabs.json: {"voice": id, "model": id}). Returns the file path or None."""
    kf = os.path.join(ROOT, 'elevenlabs.key')
    if not os.path.exists(kf):
        return None
    try:
        key = open(kf).read().strip()
        cfg = {'voice': VOICES[DEFAULT_VOICE], 'model': 'eleven_v4_turbo', 'chars_per_day': 60000}
        cf = os.path.join(ROOT, 'elevenlabs.json')
        if os.path.exists(cf):
            cfg.update(json.load(open(cf)))
        if voice:                                       # a fixed line: always this voice
            cfg['voice'] = voice
        elif state.get('voice') in VOICES.values():    # the voice chosen on the start page
            cfg['voice'] = state['voice']
        uf = os.path.join(ROOT, 'audio', 'usage.json')            # a daily ceiling, so a long day cannot drain his credits
        day = time.strftime('%Y-%m-%d')
        with USAGE_LOCK:              # run 29: two lines made at once, one read the tally while the other was rewriting it ("Expecting value"), and that line came in the offline voice
            try:
                use = json.load(open(uf)) if os.path.exists(uf) else {}
            except (OSError, ValueError):
                use = {}
            if use.get(day, 0) + len(text) > cfg['chars_per_day']:
                log('eleven-skipped', why='daily ceiling reached')
                tell_voice('Voice budget for today is used up')
                return None
            use = {day: use.get(day, 0) + len(text)}
            with open(uf + '.tmp', 'w') as f:
                json.dump(use, f)
            os.replace(uf + '.tmp', uf)
        req = urllib.request.Request('https://api.elevenlabs.io/v1/text-to-speech/%s/stream?output_format=mp3_44100_64' % cfg['voice'],
                                     data=json.dumps({'text': (text if '_v4' in cfg['model'] or '_v3' in cfg['model'] else untag(text))[:1200], 'model_id': cfg['model']}).encode(),
                                     headers={'xi-api-key': key, 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
        r = urllib.request.urlopen(req, timeout=12)
        if not live:
            data = r.read()
            if len(data) < 500:
                raise ValueError('short reply')
            open(os.path.join(ROOT, 'audio', name + '.mp3'), 'wb').write(data)
            voice_state['fault'] = None
            return 'audio/' + name + '.mp3'
        first = r.read(1200)
        if len(first) < 400:
            raise ValueError('short reply')
        st = {'buf': bytearray(first), 'done': False}
        voice_state['fault'] = None
        with lv:
            LIVE[name] = st

        def pump():
            try:
                while True:
                    chunk = r.read1(4096) if hasattr(r, 'read1') else r.read(2048)
                    if not chunk:
                        break
                    with lv:
                        st['buf'] += chunk
                        lv.notify_all()
            except Exception as e:
                log('eleven-stream-failed', why=str(e)[:160])
            finally:
                try:
                    open(os.path.join(ROOT, 'audio', name + '.mp3'), 'wb').write(bytes(st['buf']))
                except OSError:
                    pass
                with lv:
                    st['done'] = True
                    lv.notify_all()
                threading.Timer(180, lambda: LIVE.pop(name, None)).start()
        threading.Thread(target=pump, daemon=True).start()
        return 'audio/' + name + '.mp3'
    except Exception as e:
        why = str(e)[:200]
        if isinstance(e, urllib.error.HTTPError):       # the reply says which limit: the key's own cap, the account's balance, a bad key
            try:
                det = json.loads(e.read() or b'{}').get('detail') or {}
                why = '%s: %s' % (det.get('code') or det.get('status') or e.code, str(det.get('message') or '')[:160])
            except Exception:
                pass
        voice_state['fault'] = why
        voice_state['fault_at'] = time.time()
        log('eleven-failed', why=why)
        return None


voice_state = {'told': 0.0, 'fault': None, 'fault_at': 0.0}


def voice_ok():
    voice_state['fault'] = None


def voice_probe():
    """Asked once when the live server starts: can the voice be made at all? One character, so one credit. The answer is in /state ("voice") and start.sh prints it."""
    kf = os.path.join(ROOT, 'elevenlabs.key')
    if not os.path.exists(kf):
        voice_state['fault'] = 'no key: the Mac voice is in use'
        return
    try:
        req = urllib.request.Request('https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_64' % VOICES[DEFAULT_VOICE], data=json.dumps({'text': 'a', 'model_id': 'eleven_v4_turbo'}).encode(),
                                     headers={'xi-api-key': open(kf).read().strip(), 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
        urllib.request.urlopen(req, timeout=10).read()
        voice_state['fault'] = None
        log('voice-check', ok=True)
    except Exception as e:
        why = str(e)[:160]
        if isinstance(e, urllib.error.HTTPError):
            try:
                det = json.loads(e.read() or b'{}').get('detail') or {}
                why = '%s: %s' % (det.get('code') or e.code, str(det.get('message') or '')[:160])
            except Exception:
                pass
        voice_state['fault'] = why
        voice_state['fault_at'] = time.time()
        log('voice-check', ok=False, why=why)


def page_line(text, test=False):
    """One of the page's own fixed lines (the tutorial's, the line-up's): made once and kept. They are always in the default voice, whichever voice is chosen for the answers ("if you change a voice, it'll keep Adam for the tutorial for now and then just use those"): the lines were written and tuned for that voice. If one cannot be made now, the same words in another voice are used before the Mac's."""
    vid = VOICES[DEFAULT_VOICE]
    nm = lambda v: 'sc' + hashlib.sha1((v + '|' + text).encode()).hexdigest()[:18]
    have = lambda n, ext: os.path.exists(os.path.join(ROOT, 'audio', n + ext))
    if test:
        return 'audio/' + nm('test') + '.m4a' if have(nm('test'), '.m4a') else speak(text, nm('test'), True)
    if have(nm(vid), '.mp3'):
        return 'audio/' + nm(vid) + '.mp3'
    got = eleven(text, nm(vid), voice=vid)
    if got:
        return got
    for v in [VOICES[DEFAULT_VOICE]] + list(VOICES.values()):          # the real voice is out: another real voice saying the same words beats the Mac
        if have(nm(v), '.mp3'):
            return 'audio/' + nm(v) + '.mp3'
    return local_voice(text, nm(vid) + 'x') or speak(text, nm(vid) + 'x', True)   # the offline voice, else the Mac's own; never kept under the real name


def prewarm():
    """At start: every fixed line in showcase.json is made in the default voice if it is not there yet, so that the first tutorial of the day waits for nothing."""
    try:
        d = json.load(open(os.path.join(ROOT, 'showcase.json')))
        texts = list((d.get('lines') or {}).values()) + [x['say'] for x in (d.get('steps') or []) if isinstance(x, dict) and x.get('say')]
        made = 0
        for text in texts:
            name = 'sc' + hashlib.sha1((VOICES[DEFAULT_VOICE] + '|' + text).encode()).hexdigest()[:18]
            if not os.path.exists(os.path.join(ROOT, 'audio', name + '.mp3')):
                if not eleven(text, name, voice=VOICES[DEFAULT_VOICE]):
                    break
                made += 1
        log('prewarm', made=made, lines=len(texts))
    except Exception as e:
        log('prewarm-failed', why=str(e)[:160])


def tell_voice(text):
    """One short notice on the glasses, at most every ten minutes, when the usual voice cannot be used."""
    if time.time() - voice_state['told'] < 600:
        return
    voice_state['told'] = time.time()
    with cv:
        state['seq'] += 1
        feed.append({'seq': state['seq'], 'type': 'notice', 'text': text})
        cv.notify_all()


LOCALV = {'p': None, 'lock': threading.Lock()}


def local_voice(text, name):
    """The fallback before the Mac's own `say`: a neural voice running on this Mac (Kokoro, tools/localvoice.py in voice/venv), for when ElevenLabs cannot be used. Returns the path to serve, or None when it is not set up or fails."""
    import select
    proj = os.path.dirname(os.path.realpath(os.path.join(ROOT, 'tools')))
    py, script = os.path.join(proj, 'voice', 'venv', 'bin', 'python'), os.path.join(proj, 'tools', 'localvoice.py')
    if not (os.path.exists(py) and os.path.exists(script) and os.path.exists(os.path.join(proj, 'voice', 'model', 'kokoro-v1.0.onnx'))):
        return None
    wav, out = os.path.join(ROOT, 'audio', name + '.wav'), os.path.join(ROOT, 'audio', name + '.m4a')
    with LOCALV['lock']:
        try:
            def line(secs):
                r, _, _ = select.select([LOCALV['p'].stdout], [], [], secs)
                if not r:
                    raise TimeoutError('no reply')
                got = LOCALV['p'].stdout.readline()
                if not got:
                    raise RuntimeError('worker ended')
                return json.loads(got)
            if LOCALV['p'] is None or LOCALV['p'].poll() is not None:
                LOCALV['p'] = subprocess.Popen([py, script, '--serve'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
                line(40)
            LOCALV['p'].stdin.write(json.dumps({'text': untag(text)[:1200], 'out': wav}) + '\n')
            LOCALV['p'].stdin.flush()
            r = line(25)
            if not r.get('ok'):
                raise RuntimeError(r.get('why') or 'failed')
            subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '64000', wav, out], timeout=15, check=True)
            os.remove(wav)
            return 'audio/' + name + '.m4a' if os.path.getsize(out) > 500 else None
        except Exception as e:
            log('local-voice-failed', why=str(e)[:200])
            try:
                if LOCALV['p']:
                    LOCALV['p'].kill()
            except Exception:
                pass
            LOCALV['p'] = None
            return None


def speak(text, name, test=False, live=False):
    """Render a line to audio/<name>.*: ElevenLabs when a key is there, else the Mac's own voice. Returns the path to serve, or None."""
    t0 = time.time()
    got = None if test else eleven(text, name, live)
    if not got and not test and os.path.exists(os.path.join(ROOT, 'elevenlabs.key')):
        got = eleven(text, name + 'r')          # one more try: most failures are a passing network fault
        if not got:
            tell_voice('Using the offline voice for now')
            got = local_voice(text, name)
    if not got:
        out = os.path.join(ROOT, 'audio', name + '.m4a')
        try:
            subprocess.run(['say', '-v', VOICE, '-r', '168', '-o', out, '--file-format=m4af', '--data-format=aac', untag(text)[:1200]], timeout=25, check=True)
            got = 'audio/' + name + '.m4a' if os.path.getsize(out) > 500 else None
        except Exception as e:
            log('say-failed', why=str(e)[:200])
    log('voice', file=got, took_s=round(time.time() - t0, 2))
    return got


whisper_lock = threading.Lock()


def stt_raw(data, mime):
    """A local Whisper model when selected, otherwise the existing voice service."""
    model = os.environ.get('TELE_WHISPER')
    if model:
        # Optional on Apple silicon. Decode only audio bytes, never a path
        # from the glasses. Keep one model warm across questions.
        from tools.moment import read_media
        import numpy as np
        import mlx_whisper
        audio = read_media(data, '-vn', '-t', '35', '-ar', '16000', '-ac', '1', '-f', 'f32le', 'pipe:1')
        with whisper_lock:
            result = mlx_whisper.transcribe(np.frombuffer(audio, np.float32).copy(),
                                            path_or_hf_repo=model, word_timestamps=True,
                                            condition_on_previous_text=False, verbose=None)
        return dict(text=result['text'], words=[
            dict(type='word', text=w['word'], start=w['start'], end=w['end'])
            for segment in result['segments'] for w in segment.get('words', [])
        ])
    kf = os.path.join(ROOT, 'elevenlabs.key')
    if not os.path.exists(kf):
        return None
    try:
        key = open(kf).read().strip()
        bd = '----tele%d%d' % (int(time.time() * 1000), threading.get_ident() % 100000)
        ext = 'mp4' if 'mp4' in mime else ('mp3' if 'mpeg' in mime else 'webm')
        parts = [b'--' + bd.encode() + b'\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v2\r\n',
                 b'--' + bd.encode() + b'\r\nContent-Disposition: form-data; name="language_code"\r\n\r\nen\r\n',
                 b'--' + bd.encode() + b'\r\nContent-Disposition: form-data; name="tag_audio_events"\r\n\r\nfalse\r\n',
                 b'--' + bd.encode() + ('\r\nContent-Disposition: form-data; name="file"; filename="q.%s"\r\nContent-Type: %s\r\n\r\n' % (ext, mime.split(';')[0])).encode() + data + b'\r\n',
                 b'--' + bd.encode() + b'--\r\n']
        req = urllib.request.Request('https://api.elevenlabs.io/v1/speech-to-text', data=b''.join(parts), headers={'xi-api-key': key, 'Content-Type': 'multipart/form-data; boundary=' + bd})
        return json.loads(urllib.request.urlopen(req, timeout=10).read())
    except Exception as e:
        log('stt-failed', why=str(e)[:200])
        return None


def hear_around(segs, patient):
    """Several short pieces of sound from round a pinch, each {data, t0, t1} with times in seconds from the start of the pinch.
    All are transcribed at once. Returns (said during the pinch, said before it, seconds between the two, ok)."""
    t0 = time.time()
    res = [None] * len(segs)
    done = [False] * len(segs)

    def work(i, sg):
        try:
            head, b64 = sg['data'].split(',', 1)
            res[i] = stt_raw(base64.b64decode(b64), head[5:].split(';base64')[0] or 'audio/webm')
        except Exception as e:
            log('stt-failed', why=str(e)[:200])
        done[i] = True
    ths = [threading.Thread(target=work, args=(i, sg), daemon=True) for i, sg in enumerate(segs)]
    for t in ths:
        t.start()
    for i, t in enumerate(ths):                      # the piece that holds the pinch is worth waiting for; talk from before it is not worth much delay
        holds_pinch = float(segs[i].get('t1') or 0) > -0.3
        limit = (9.0 if patient else 2.5) if holds_pinch else 1.8
        t.join(max(0.05, limit - (time.time() - t0)))
    words = []
    for sg, out in zip(segs, res):
        for w in (out or {}).get('words') or []:
            if w.get('type') == 'word' and w.get('text'):
                words.append((float(sg.get('t0') or 0) + float(w.get('start') or 0), float(sg.get('t0') or 0) + float(w.get('end') or 0), w['text'].strip()))
    words.sort()
    during = ' '.join(w[2] for w in words if w[1] > -0.35)
    before = [w for w in words if w[1] <= -0.35]
    gap = round(max(0.0, -before[-1][1]), 1) if before else None
    before = ' '.join(w[2] for w in before)
    if len(before) > 420:
        before = '... ' + before[-400:].split(' ', 1)[-1]
    ok = any(r is not None for r in res) or not all(done)
    log('heard', text=during[:200], before=before[:300], gap_s=gap, took_s=round(time.time() - t0, 2), pieces=len(segs), back=sum(1 for r in res if r is not None))
    return during, before, gap, ok


CUE = re.compile(r"^(?:(?:and|so|but|ok|okay|wait|hey|oh|well|right|hmm|um|then)[, ]+)*(?:what|what's|why|how|when|where|who|whose|which|can|could|would|will|is|are|was|were|do|does|did|should|tell|show|explain|draw|zoom|say|give|point|compare|again|more|go on|keep going|claude)\b", re.I)


def jpeg_size(path):
    """Width and height of a JPEG file, from its own header."""
    try:
        b = open(path, 'rb').read(200000)
        i = 2
        while i + 9 < len(b) and b[i] == 0xFF:
            mk, ln = b[i + 1], int.from_bytes(b[i + 2:i + 4], 'big')
            if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                return int.from_bytes(b[i + 7:i + 9], 'big'), int.from_bytes(b[i + 5:i + 7], 'big')
            i += 2 + ln
    except OSError:
        pass
    return None


def img_size(path):
    """Width and height of a JPEG or PNG file."""
    try:
        b = open(path, 'rb').read(32)
        if b[:8] == b'\x89PNG\r\n\x1a\n':
            return int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')
    except OSError:
        return None
    return jpeg_size(path)


PICS = os.path.join(ROOT, 'pictures')


def pictures(query, n=2):
    """Reference pictures of a thing, for a watcher to look at or to show: the lead picture of the Wikipedia articles that best match (free licences only, which is
    Wikipedia's own default for these), fetched small and kept in pictures/. Only the search words leave the Mac."""
    import urllib.parse
    UA = {'User-Agent': 'telestrator-reference/1.0'}
    def get(url, cap=4000000):
        if urlparse(url).scheme != 'https' or not re.search(r'(^|\.)(wikipedia|wikimedia)\.org$', urlparse(url).hostname or ''):
            raise ValueError('not a Wikimedia address')
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=6) as r:
            b = r.read(cap + 1)
        if len(b) > cap:
            raise ValueError('too large')
        return b
    api = 'https://en.wikipedia.org/w/api.php?format=json&action=query&'
    d = json.loads(get(api + urllib.parse.urlencode({'generator': 'search', 'gsrsearch': query, 'gsrlimit': 6, 'prop': 'pageimages|description', 'pithumbsize': 640, 'piprop': 'thumbnail|name'})))
    pages = sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda q: q.get('index', 99))
    pages = [q for q in pages if (q.get('thumbnail') or {}).get('source') and q.get('pageimage')][:max(1, min(3, n))]
    if not pages:
        return []
    credit = {}
    try:
        d2 = json.loads(get(api + urllib.parse.urlencode({'titles': '|'.join('File:' + q['pageimage'] for q in pages), 'prop': 'imageinfo', 'iiprop': 'extmetadata', 'iiextmetadatafilter': 'Artist|LicenseShortName'})))
        for q in (d2.get('query') or {}).get('pages', {}).values():
            em = ((q.get('imageinfo') or [{}])[0].get('extmetadata') or {})
            who = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', (em.get('Artist') or {}).get('value', ''))).strip()[:40]
            credit[q.get('title', '').replace('File:', '').replace(' ', '_')] = ', '.join(x for x in (who, (em.get('LicenseShortName') or {}).get('value', '')[:20]) if x)
    except Exception:
        pass
    os.makedirs(PICS, exist_ok=True)
    out = []
    def one(q):
        try:
            b = get(q['thumbnail']['source'])
            ext = 'jpg' if b[:2] == b'\xff\xd8' else 'png' if b[:8] == b'\x89PNG\r\n\x1a\n' else None
            if not ext:
                return None
            pid = 'p-' + hashlib.sha1(q['pageimage'].encode()).hexdigest()[:10]
            f = os.path.join(PICS, pid + '.' + ext)
            open(f, 'wb').write(b)
            wh = img_size(f) or (4, 3)
            info = {'pic': pid, 'file': f, 'title': q.get('title', ''), 'about': q.get('description', ''), 'credit': ('Wikipedia · ' + credit.get(q['pageimage'].replace(' ', '_'), '')).rstrip(' ·'), 'src': 'pictures/%s.%s' % (pid, ext), 'ratio': round(wh[1] / float(wh[0]), 3)}
            json.dump(info, open(os.path.join(PICS, pid + '.json'), 'w'))
            return info
        except Exception:
            return None
    ths = []
    res = [None] * len(pages)
    def run(i, q):
        res[i] = one(q)
    for i, q in enumerate(pages):
        t = threading.Thread(target=run, args=(i, q)); t.start(); ths.append(t)
    for t in ths:
        t.join(8)
    return [r for r in res if r]


def for_claude(text, recent):
    """A first, generous guess at whether something said aloud was meant for Claude; the watcher makes the real judgement and may still let it go by."""
    w = text.split()
    if not w:
        return False
    if '?' in text:
        return len(w) >= 2 or recent
    return len(w) >= 2 and (bool(CUE.match(text)) or 'claude' in text.lower() or (recent and len(w) >= 3))


tut_lock = threading.Lock()
offers = []          # the questions lately offered unasked: {t, text, look}
takers = {}          # look -> the watcher that took it, so that a spoken follow-up can go back to the one who knows the thread
SPOKEN = []      # (when, words) of the lines the voice has said lately: the microphone hears the speaker, and those are not his words


def _wl(t):
    return re.findall(r"[a-z0-9']+", (t or '').lower())


TOLD = os.path.join(ROOT, 'told.json')     # how the answers of the last days began, so that he is never given the same lesson twice


def told_list():
    try:
        return json.load(open(TOLD))
    except Exception:
        return []


def told_add(line, style=None, drew=None):
    try:
        t = told_list()
        t.append({'day': time.strftime('%d %b'), 'line': line[:110], 'style': style or 'tele', 'drew': (drew or [])[:6]})
        json.dump(t[-80:], open(TOLD, 'w'))
    except Exception:
        pass


JOURNAL = os.path.join(ROOT, 'journal.jsonl')   # everything asked and answered, kept for good: one line per reply. Never trimmed; searched on demand (tools/recall.sh)


def journal_add(look, why, he_said, lines, style, drew):
    try:
        with open(JOURNAL, 'a') as f:
            f.write(json.dumps({'t': round(time.time()), 'day': time.strftime('%d %b %Y'), 'look': look, 'why': why, 'he_said': he_said or '', 'lines': lines, 'style': style, 'drew': drew}) + '\n')
    except Exception:
        pass


def recall(q, n=8):
    """The journal entries that best match some words (or the latest ones, for no words), gathered per look."""
    words = [w for w in re.findall(r"[a-z']{3,}", (q or '').lower()) if w not in ('the', 'and', 'that', 'this', 'what', 'how', 'why', 'does', 'did', 'with', 'for', 'was', 'are', 'you', 'have', 'has', 'about', 'before', 'talked')]
    by = {}
    try:
        for l in open(JOURNAL):
            try:
                r = json.loads(l)
            except Exception:
                continue
            e = by.setdefault(r.get('look') or str(r.get('t')), {'t': r.get('t', 0), 'day': r.get('day'), 'he_asked': '', 'you_said': [], 'drew': []})
            if r.get('he_said') and not e['he_asked']:
                e['he_asked'] = r['he_said'][:200]
            e['you_said'] += r.get('lines') or []
            e['drew'] += [d for d in (r.get('drew') or []) if d not in e['drew']]
    except Exception:
        return []
    out = []
    for e in by.values():
        text = (e['he_asked'] + ' ' + ' '.join(e['you_said'])).lower()
        score = sum(text.count(w) for w in words) if words else 1
        if score:
            out.append((score, e['t'], e))
    out.sort(key=lambda x: (-x[0], -x[1]) if words else (-x[1],))
    return [{'day': e['day'], 'he_asked': e['he_asked'] or None, 'you_said': ' '.join(e['you_said'])[:420], 'drew': e['drew'][:8]} for _, _, e in out[:n]]


TALK = []            # what has been said near the glasses while they were in use, as it was written down: [{t0, t1, text}], the last forty minutes
HEARD = os.path.join(ROOT, 'heard.jsonl')     # the same, kept for good


def talk_between(a, b):
    with cv:
        return ' '.join(q['text'] for q in TALK if q['t1'] > a and q['t0'] < b).strip()


def asked_meanwhile(text, t1, fin):
    """A question said aloud after the watcher had sent the last of its answer (so no reply of its will carry it), while that answer was still being played: the page's ear is shut while it plays, so without this nobody hears it. The page sends it as words said without a pinch once the answer has finished, and the watcher judges."""
    return bool('?' in text and fin.get('look') and not looks and (not live or live[-1] == fin['look']) and t1 > fin.get('t', 0) - 1 and time.time() - fin.get('t', 0) < 75 and for_claude(text, True))


def talk_take(data, t0, t1):
    """One piece of sound from the glasses, sent because it held talk while they were in use: written down, kept, and passed to any watcher already at work."""
    try:
        day = time.strftime('%Y%m%d')
        with cv:
            u = state.setdefault('talk_use', {})
            if u.get('day') != day:
                u.clear()
                u.update(day=day, s=0.0, told=False)
            if u['s'] > 3600:                       # an hour of talk a day is plenty; beyond it only pinches are transcribed
                if not u['told']:
                    u['told'] = True
                    log('talk-ceiling', seconds=round(u['s']))
                return
            u['s'] += max(0.0, t1 - t0)
        head, b64 = data.split(',', 1)
        out = stt_raw(base64.b64decode(b64), head[5:].split(';base64')[0] or 'audio/webm')
        text = strip_echo(re.sub(r'\([^)]{0,30}\)', '', ((out or {}).get('text') or '')).strip())
        if not text:
            return
        with cv:
            TALK.append({'t0': t0, 't1': t1, 'text': text})
            TALK.sort(key=lambda q: q['t0'])
            while TALK and TALK[0]['t1'] < time.time() - 2400:
                TALK.pop(0)
            fin = state.get('finished') or {}
            for lk in live:                         # a watcher is already on a question asked before this was said: it hears it with its next reply
                if lk not in looks and lk in meta and meta[lk]['t'] < t1 - 1 and fin.get('look') != lk:
                    ad = state.setdefault('added', {})
                    ad[lk] = (ad.get(lk, '') + ' ' + text).strip()
            if asked_meanwhile(text, t1, fin):      # run 29: a friend beside him asked while an answer was playing; the page's ear is shut then, and nobody heard it
                state['seq'] += 1
                feed.append({'seq': state['seq'], 'type': 'asked', 'text': text[-300:]})
                cv.notify_all()
                log('asked-meanwhile', text=text[:200])
        with open(HEARD, 'a') as f:
            f.write(json.dumps({'t': round(t0), 'day': time.strftime('%d %b %Y'), 'text': text}) + '\n')
        log('talk', text=text[:200], secs=round(t1 - t0, 1))
    except Exception as e:
        log('talk-failed', why=str(e)[:200])


def opening_shape(line):
    """The way an answer set off: ('echo', example) when it said his thing back to him as a question, ('word', 'Oh') when it led with a small word."""
    s = (line or '').strip()
    if not s:
        return None
    first = re.split(r'(?<=[.?!\u2026])\s', s, 1)[0]
    if first.endswith('?') and len(first.split()) <= 12 and re.match(r"(?i)^((oh|ah|hm+|ooh),? )?(the|that|this|those|these|your)\b", first):
        return ('echo', first[:44])
    w = re.sub(r'[^a-z]', '', s.split()[0].lower())
    if w in ('oh', 'ooh', 'ah', 'hm', 'hmm', 'so', 'yeah', 'right', 'okay', 'ok', 'well', 'huh', 'oof'):
        return ('word', w.capitalize())
    return None


def openings_lately():
    """A thought for the watcher when the last few answers all set off the same way (run 27: "it's often starting too many of the messages the same way ... you don't need to say oh every time")."""
    try:
        sh = [opening_shape(q.get('line')) for q in told_list()[-2:]]
        if len(sh) == 2 and all(sh) and len(set(x[0] for x in sh)) == 1 and (sh[0][0] == 'echo' or len(set(x[1] for x in sh)) == 1):
            if sh[0][0] == 'echo':
                return 'the last two answers each began by saying his thing back to him as a question ("%s"). Fine now and then, and useful when it is truly unclear which thing he meant; this time come in another way: the answer itself, the surprising part first, a plain yes or no, a thought of your own' % sh[-1][1]
            return 'the last two answers each began with "%s". This time come in another way' % sh[-1][1]
    except Exception:
        pass
    return None


PEN_MARKS = ('circle', 'callout', 'point', 'trace', 'corners', 'underline', 'brace', 'hoop', 'area', 'ruler', 'stroke', 'loupe')
FORM_WORDS = {'near': 'built close, at arm\'s length', 'thing': 'drawn on the real thing itself', 'floor': 'laid out on the floor or a table', 'room': 'set out across the room', 'board': 'a flat drawing on a board'}
FORM_ELSE = {'near': 'across the room at its real size; on the real thing itself with hardly anything beside it; standing on the floor to walk round; overhead',
             'thing': 'something built beside it that he can pick up; the thing happening across the room; a drawing that grows',
             'floor': 'at arm\'s length to turn over in his hands; on the real thing itself; up in the air between him and it',
             'room': 'one small thing close to him; the pen on the real thing and a single sentence',
             'board': 'in the room itself: in the air, on the floor, on the thing'}


def places(d):
    """Where each drawn thing in a piece of an answer stands: near, floor, room, on the thing, or on a flat board."""
    out = []
    items = [it for it in (d.get('items') or []) if isinstance(it, dict)] if isinstance(d.get('items'), list) else []
    for st in (d.get('steps') if isinstance(d.get('steps'), list) else []):
        if isinstance(st, dict) and isinstance(st.get('items'), list):
            items += [it for it in st['items'] if isinstance(it, dict)]
    for it in items:
        at = it.get('at').lower() if isinstance(it.get('at'), str) else None
        if at in ('near', 'close', 'hand'):
            out.append('near')
        elif at in ('floor', 'ground', 'table', 'tabletop'):
            out.append('floor')
        elif at in ('ceiling', 'me', 'you') or any(k in it for k in ('local', 'off', 'travel')):
            out.append('room')
        elif it.get('type') in PEN_MARKS:
            out.append('thing')
        elif it.get('type') == 'sketch':
            out.append('board')
        elif it.get('type') == 'model':
            out.append('near' if at is None else 'room')
    return out


def forms_lately():
    """A thought for the watcher when the last three answers all stood in the same place (8 Dec: of the things drawn in sixty looks, 67 were at arm's length, 26 on the floor and 8 anywhere else in the room)."""
    try:
        doms = []
        for h in history[-3:]:
            w = h.get('where') or {}
            if not w:
                return None
            k = max(w, key=w.get)
            if w[k] < 0.6 * sum(w.values()):
                return None
            doms.append(k)
        if len(doms) == 3 and len(set(doms)) == 1:
            return 'the last three answers were each mostly %s. A good place when the subject asks for it; see whether this one wants another: %s. Yours to judge' % (FORM_WORDS[doms[0]], FORM_ELSE[doms[0]])
    except Exception:
        pass
    return None


def habits():
    """How the last twenty answers were drawn: which pens and which tools, most used first. So a watcher can see its own ruts."""
    t = [q for q in told_list()[-20:] if q.get('style')]
    if len(t) < 5:
        return None
    def top(vals, n):
        c = {}
        for v in vals:
            c[v] = c.get(v, 0) + 1
        return ', '.join('%s %d' % kv for kv in sorted(c.items(), key=lambda kv: -kv[1])[:n])
    return {'answers': len(t), 'pens': top([q['style'] for q in t], 6), 'tools': top([d for q in t for d in q.get('drew', [])], 8)}


def note_spoken(lines):
    for l in lines:
        SPOKEN.append((time.time(), _wl(re.sub(r'\[[^\]]{1,40}\]', ' ', l))))
    del SPOKEN[:-40]


def strip_echo(text, window=150):
    """Takes out any run of three or more words that the voice itself said in the last couple of minutes."""
    if not text:
        return text
    now, tri, bag = time.time(), set(), set()
    for t, ws in SPOKEN:
        if now - t < window:
            bag.update(ws)
            for i in range(len(ws) - 2):
                tri.add(tuple(ws[i:i + 3]))
    if not tri:
        return text
    toks = text.split()
    norm = [''.join(_wl(w)) for w in toks]
    idx = [i for i, w in enumerate(norm) if w]
    drop = set()
    for a in range(len(idx) - 2):
        if (norm[idx[a]], norm[idx[a + 1]], norm[idx[a + 2]]) in tri:
            drop.update(idx[a:a + 3])
    left = [i for i in idx if i not in drop]
    if drop and len(left) <= 2 and all(norm[i] in bag for i in left):      # a word or two left over from the same echo
        return ''
    return ' '.join(w for i, w in enumerate(toks) if i not in drop and norm[i]).strip() if drop else text


KINDS = ['how it works inside, built up and set moving',
         'how to read it: the clues in view and what each one tells',
         'what would go wrong without it, shown happening',
         'a test he can do right now with his hand or his eyes',
         'a comparison between two real things in view',
         'one quantity worked out in front of him',
         'a guess first, then the reveal',
         'its story in two or three moments, each tied to a part he can see',
         'follow the path: where the load, heat, water, light, sound, money or people go',
         'how it was made, in the order the maker did it',
         'one sharp observation, one mark, and stop',
         'the same thing at another scale: far smaller than he can see, or its place in something far bigger']
LEANS = ['more colour than usual: each part of the drawing in its own clear, different hue', 'the pen on the real thing, hardly anything beside it', 'motion in the room, on the thing where it really happens', 'one drawing that grows step by step',
         'hand-lettered words, well laid out, with one small drawing', 'something solid standing in the space that he can walk round', 'small figures and what passes between them',
         'a number made visible', 'what is behind or inside the real thing, drawn through it', 'the floor or a table as the drawing surface',
         'if trying it is the point, a close-up model with a handle he can pinch and move, the rest following it', 'the thing happening across the real room at its real size, from the real object to him',
         'overhead: the ceiling or the sky above him as the place it happens', 'one quiet mark on the real thing and one good sentence, and nothing else', 'something for his whole hand: to throw, to take apart, to knock together',
         'your own quick sketch of it beside a real photograph of it', 'true size, standing on his floor, to walk round', 'the invisible made visible where it really is: the heat, the sound, the draught, the signal, as coloured air or particles in the room',
         'the everyday objects your words name, standing there ready-made (a bulb, a lamp, a battery, a person) and doing what you say they do', 'soft coloured air, steam or smoke drifting its real way through the room', 'a mechanism whose parts really move, each with its own small sound']
STYLES = ['tele', 'chalk', 'neon', 'museum', 'blueprint', 'field']
MANNERS = {'workshop': 'blueprint pen, exact thin lines, the thing taken apart with its parts named and measured',
           'field notebook': 'field pen, marks on the living thing itself, small hand-lettered notes, a loupe, perhaps a photograph beside your sketch',
           'classroom': 'chalk pen, a loose hand, one relation worked out with something he can move',
           'planetarium': 'the whole room as the place: things overhead and across it at scale, trails, particles for stars, a long soft underscore',
           'storybook': 'crayon solids, little figures with moods who act it out, things springing from the real object, a tune',
           'museum': 'museum pen, one object set before him and turned slowly, a title in script, a motif at the reveal',
           'playground': 'things for his hands: to throw, pull apart, knock together; bright colours, a sound on every contact',
           'neon sign': 'neon pen, bold glowing strokes, two or three large words in script, rays and sparks',
           'weather': 'the room itself filled with what is usually invisible: coloured air, steam, currents, in a colour range that means something',
           'commentator': 'the home pen on the real thing: ring, trace, arrow, then a true-to-life replay of what happens, where it happens'}
LENGTHS = ['three beats', 'three or four beats', 'four beats, the last one something he can check for himself', 'four or five short beats, each adding one stroke to the same drawing', 'five or six beats: a small lesson that builds',
           'one line to open, then a drawing that plays out over three or four more']   # he found the shortest answers too short (3 Dec): nothing under three beats is suggested now
TOOLS = ['script', 'radiate', 'trace', 'corners', 'underline', 'brace', 'loupe', 'ruler', 'stamp', 'label', 'area', 'hoop', 'beam', 'measure', 'mover', 'flow', 'currents', 'wave', 'sweep', 'orbit', 'arc', 'drops',
         'chain', 'cycle', 'layers', 'bars', 'gauge', 'seesaw', 'share', 'versus', 'tree', 'timeline', 'graph', 'formula', 'note', 'figure', 'model', 'a model at "near" built with lathe or path parts', 'a path part with flow', 'a sketch with a moving part', 'a drawing placed behind the thing', 'data-z layers in a sketch', 'air', 'a ready-made object as a model part', 'a globe with a painted face', 'a sound on the moving item itself', 'a model shown for a moment with life']


def roll():
    """A nudge drawn at random for the next answer, steered away from the last few, so that answers do not all come out alike."""
    rec = state.setdefault('rolls', [])

    def pick(name, opts):
        used = [r.get(name) for r in rec[-3:]]
        return random.choice([o for o in opts if o not in used] or opts)
    used = set(t for h in history[-6:] for t in (h.get('drew') or []))
    fresh = [t for t in TOOLS if t not in used and not any(t in (r.get('tools_nobody_has_used_lately') or []) for r in rec[-2:])] or TOOLS
    rest = [t for t in TOOLS if t not in fresh]
    last = rec[-1].get('length') if rec else None
    # Until 7 Dec every look was handed four things drawn at random: a kind of answer, a medium, a length and a pen (a carrom board once came with "soft coloured air, steam or smoke").
    # His steer that night: "not over-programmatized, letting them think for itself", and of this: "it's fine to have a random prompt thing to a certain extent ... here's a random nudge
    # for some things that you might want to consider, but use whatever you think is appropriate in the end".
    # So: one idea at random, offered as an idea; three tools that have gone unused; and, one look in three, a pen other than the home one (the hand-sketched lines of light are home).
    r = {'take_it_or_leave_it': 'drawn at random, in case one of them suits the thing in front of you; what you make is yours to decide',
         'an_idea': pick('an_idea', KINDS + LEANS),
         'tools_nobody_has_used_lately': (random.sample(fresh, min(3, len(fresh))) + random.sample(rest, min(3, len(rest))))[:3]}
    q = random.random()
    if q < 0.2:
        r['a_pen_for_a_change'] = pick('a_pen_for_a_change', [q for q in STYLES if q != 'tele'])
    elif q < 0.45:   # a whole manner (KIT.md, "Manners"): a seed for how the answer might look and feel all through, not only its colour
        k = pick('a_manner_for_a_change', list(MANNERS))
        r['a_manner_for_a_change'] = k
        r['which_is'] = MANNERS[k]
    rec.append(r)
    del rec[:-6]
    return r


def ring(why):
    """Leaves a note that the glasses want a watcher and none is there. tools/doorbell.sh, run by a Claude session, waits for it."""
    if len(sys.argv) > 1 and sys.argv[1] != '8822':     # a test server on another port must never ring the real bell
        return
    try:
        f = os.path.join(ROOT, 'wake.flag')
        if not os.path.exists(f):
            open(f, 'w').write('%s %s\n' % (time.strftime('%H:%M:%S'), why))
            log('bell', why=why)
    except Exception:
        pass


def show_voices(lines, for_seq, test=False):
    """The tutorial's pre-made examples: their lines are made once for each voice and kept, so that a tutorial costs nothing after the first."""
    for i, text in lines:
        got = page_line(text, test)
        if got:
            with cv:
                state['seq'] += 1
                feed.append({'seq': state['seq'], 'type': 'audio', 'for': for_seq, 'step': i, 'audio': got})
                del feed[:-60]
                cv.notify_all()


def est_secs(text):
    """About how long a line takes to say: the page needs a figure while the sound is still arriving and its true length is not yet known."""
    return round(len(untag(text).split()) * 0.4 + 0.7, 1)


def speak_steps(lines, base, for_seq, test=False):
    """A lesson's lines, rendered in order; each goes out as soon as it is ready, always ahead of where the page has got to."""
    for i, text in lines:
        got = speak(text, '%s-%d' % (base, i), test, True)
        if got:
            with cv:
                state['seq'] += 1
                feed.append({'seq': state['seq'], 'type': 'audio', 'for': for_seq, 'step': i, 'audio': got, 'est': est_secs(text)})
                del feed[:-60]
                cv.notify_all()


FILLERS = ["Give me a sec... still drawing this one.", "Hang on, nearly got it drawn.", "One sec... just sketching this out.", "Bear with me, this takes a few more lines.", "Hold on... almost there.", "Just a moment, while I finish drawing it.", "Nearly there... couple more strokes.", "Let me just get this down for you.", "Sorry, one sec... this one's a bigger drawing.", "Okay... still putting this together.", "Hm, give me a moment to draw this properly.", "Almost done drawing... one second.", "Stay with me, it's coming.", "This one's taking me a second to sketch.", "Hang on a moment... I want to get this right.", "Just finishing the drawing... two seconds."]
FILL_LAST = []


def moved_since(look):
    """Run 30, his first walk with it: how far he has gone and turned since this look, as the page last said (every two seconds while an answer is coming).
    Given to a watcher with each piece that has more behind it, when it matters: so that the next piece can be made for where he is now."""
    m = state.get('motion') or {}
    # Speech revisions and the page's motion beacon share a phrase, but
    # each revision still has its own measured camera view.
    if m.get('look') != meta.get(look, {}).get('continues', look) or time.time() - m.get('t', 0) > 6:
        return None
    if abs(m.get('moved_m') or 0) < 1 and abs(m.get('turned_deg') or 0) < 40 and m.get('how') in (None, 'still'):
        return None
    return {k: m[k] for k in ('moved_m', 'turned_deg', 'how', 'speed_mps', 'scene_streaming', 'travel_mps') if m.get(k) is not None}


def fill_line(look, text, test=False):
    """Something to say if a pause opens after the first words while the rest of the answer is still being drawn (run 26: one line, then
    twenty seconds of the waiting screen; he asked for "a line where he's like, give me a sec while I finish drawing this"). The watcher
    may write its own with "meanwhile"; otherwise one of a few plain ones, each made once for a voice and kept. The page says it only if
    the pause really opens."""
    try:
        own = isinstance(text, str) and text.strip()
        if not own:
            pool = [f for f in FILLERS if f not in FILL_LAST] or FILLERS
            text = random.choice(pool)
            FILL_LAST.append(text)
            del FILL_LAST[:-10]      # sixteen lines, and none comes round again within ten: he asked for "different filler options so it's not the same one every time"
        text = text.strip()[:200]
        if test:
            name = 'mw' + hashlib.sha1(('test|' + text).encode()).hexdigest()[:18]
            got = 'audio/' + name + '.m4a' if os.path.exists(os.path.join(ROOT, 'audio', name + '.m4a')) else speak(text, name, True)
        else:
            vid = VOICES[DEFAULT_VOICE]
            try:
                cf = os.path.join(ROOT, 'elevenlabs.json')
                if os.path.exists(cf):
                    vid = json.load(open(cf)).get('voice') or vid
            except Exception:
                pass
            name = 'mw' + hashlib.sha1((vid + '|' + text).encode()).hexdigest()[:18]
            got = 'audio/' + name + '.mp3' if os.path.exists(os.path.join(ROOT, 'audio', name + '.mp3')) else eleven(text, name)      # no stand-in voice here: a pause is better than a stranger
        if got:
            with cv:
                state['seq'] += 1
                feed.append({'seq': state['seq'], 'type': 'meanwhile', 'for_look': look, 'audio': got, 'est': est_secs(text), 'text': text})
                del feed[:-60]
                cv.notify_all()
            log('meanwhile', look=look, own=bool(own), text=text[:80])
    except Exception as e:
        log('meanwhile-failed', why=str(e)[:160])


def speak_later(text, name, for_seq, test=False):
    """The drawing has already gone out; send the voice after it as soon as it is ready."""
    got = speak(text, name, test, True)
    if got:
        with cv:
            state['seq'] += 1
            feed.append({'seq': state['seq'], 'type': 'audio', 'for': for_seq, 'audio': got, 'est': est_secs(text)})
            del feed[:-60]
            cv.notify_all()


# ---------- checking an answer before it goes out, and drawings the watcher has saved for reuse
STAMP_KINDS = ('star', 'tick', 'cross', 'bang', 'question')
BASIC = {'plot', 'readout', 'script', 'glow', 'radiate', 'callout', 'point', 'trace', 'corners', 'underline', 'circle', 'ring', 'spot', 'x', 'arrow', 'stroke', 'label', 'text', 'card', 'measure', 'area', 'mover', 'model', 'hoop', 'bubble', 'beam', 'tip',
         'sketch', 'svg', 'flow', 'air', 'stream', 'smoke', 'breeze', 'rays', 'currents', 'drops', 'wave', 'count', 'timeline', 'graph', 'figure', 'brace', 'sweep', 'orbit', 'arc', 'ruler', 'loupe',
         'particles', 'hearts', 'notes', 'pour', 'spray', 'fountain', 'rain', 'snow', 'leaves', 'petals', 'steam', 'puffs', 'mist', 'flames', 'sparks', 'embers', 'bubbles', 'fizz', 'sand', 'dust', 'fireflies', 'twinkles', 'confetti', 'jet', 'picture'}
TOPKEYS = {'at_pause', 'pause', 'revisit', 'wait', 'sfx', 'say', 'style', 'depth', 'items', 'hold', 'keep', 'moving', 'look_style', 'steps', 'skip', 'more', 'subject', 'clear', 'look', 'now', 'erase', 'note', 'offer', 'grace', 'tune', 'motif', 'under', 'zoom', 'act', 'sfx_at', 'ceiling_m', 'guide', 'wish', 'point', 'finale', 'meanwhile', 'follow'}
HABITS = ['lean in', 'look closely', 'take a look', 'have a look', "here's the thing", 'check this out', 'watch this', 'see that', 'right there', 'the trick is', 'the clever bit', 'the neat part']   # turns of phrase that are fine once and a script the fourth time (run 25: "it doesn't need to tell you lean in every time")
CUR_LOOK = [None]
SAID = {}   # habit -> the looks whose answers have used it since the server started
SLOP = ['fascinating', 'essentially', 'basically', 'testament', 'interestingly', 'in a sense', 'the key is', 'beautifully', 'remarkabl', 'incredibl', 'it turns out', 'delve', 'tapestry', 'not just', 'more than just']


def kit_names():
    try:
        src = open(os.path.join(ROOT, 'kit.js')).read()
        return set(re.findall(r'^    (\w+)\(it\)', src, re.M)), set(re.findall(r'^    (\w+)\(a\)', src, re.M))
    except Exception:
        return set(), set()


PT_KEYS = ('at', 'to', 'from', 'pivot', 'tip', 'beside', 'subject', 'target', 'spring', 'into')


def _num(q):
    return isinstance(q, (int, float)) and not isinstance(q, bool)


def to_page(d, asp, zoom=None):
    """The watcher measures across and down the picture in one unit, fractions of its WIDTH (so v stops at about 0.56).
    The page wants v as a fraction of the height. A point placed on the closer view under the picture is mapped back to the scene."""
    def one(p):
        if isinstance(p, list) and len(p) >= 2 and _num(p[0]) and _num(p[1]):
            u, v = p[0], p[1]
            if zoom and v > 1 / asp + 0.004:
                x, y, w, h = zoom['rect']
                b = zoom['box']
                W = zoom['w']
                fx = min(1, max(0, (u * W - x) / w))
                fy = min(1, max(0, (v * W - y) / h))
                u, v = b[0] + fx * (b[2] - b[0]), b[1] + fy * (b[3] - b[1])
            else:
                v = v * asp
            return [round(u, 4), round(v, 4)] + p[2:]
        return p

    def pts(v):
        if isinstance(v, list) and v and any(isinstance(q, list) for q in v):   # a list of points (a room word such as "me" may sit among them)
            return [pts(q) for q in v]
        return one(v)

    def walk(o, action=False):
        if isinstance(o, list):
            return [walk(q, action) for q in o]
        if not isinstance(o, dict):
            return o
        t = o.get('type')
        out = {}
        for k, v in o.items():
            # An action's "to" and "centre" are in metres. Only its launch
            # and landing points are measured on the camera picture.
            if k == 'act':
                out[k] = walk(v, True)
            elif action and k not in ('spring', 'into'):
                out[k] = v
            elif k in PT_KEYS:
                out[k] = pts(v)
            elif k in ('pts', 'paths') and t != 'graph':
                out[k] = pts(v)
            elif k == 'ry' and _num(v):
                out[k] = round(v * asp, 4)
            elif k in ('items', 'steps'):
                out[k] = walk(v)
            else:
                out[k] = v
        return out
    return walk(d)


def for_watcher(m):
    """The look as the watcher is told it: positions in its own unit (fractions of the picture's width, both ways)."""
    size = m.get('size') or [1000, 563]
    asp = size[0] / float(size[1])
    def one(p):
        return [round(p[0], 3), round(p[1] / asp, 3)] + list(p[2:]) if isinstance(p, list) and len(p) >= 2 and _num(p[0]) and _num(p[1]) else p
    for focus in ('pointing', 'pointing_at', 'gaze'):
        if m.get(focus):
            m[focus] = one(m[focus])
    if isinstance(m.get('drawn'), dict):
        dr = dict(m['drawn'])
        for k in ('centre', 'from', 'to'):
            if k in dr:
                dr[k] = one(dr[k])
        if isinstance(dr.get('box'), list) and len(dr['box']) == 4:
            b = dr['box']
            dr['box'] = [round(b[0], 3), round(b[1] / asp, 3), round(b[2], 3), round(b[3] / asp, 3)]
        m['drawn'] = dr
    m['v_max'] = round(1 / asp, 3)
    if m.pop('zoom', None):
        m['closer_view'] = True
    return m


flat_told = set()
hue_told = set()
ROOM_WORDS = ('floor', 'ground', 'ceiling', 'me', 'you', 'near', 'close', 'hand', 'table', 'tabletop')


NAMED_HUES = {'red': 0, 'orange': 30, 'gold': 45, 'amber': 40, 'yellow': 60, 'lime': 90, 'green': 120, 'teal': 170, 'cyan': 185, 'aqua': 185, 'sky': 200, 'blue': 220, 'indigo': 250, 'violet': 270, 'purple': 280, 'magenta': 300, 'pink': 330, 'rose': 340, 'coral': 15, 'salmon': 10, 'turquoise': 175, 'crimson': 350, 'tomato': 9, 'skyblue': 200}


def hues_of(d):
    """The distinct hues an answer asks for, in twelfths of the colour wheel (greys and whites left out), and whether it names a range of colours. For one_colour()."""
    found, ranged = set(), [False]

    def colour(v):
        v = v.strip().lower()
        if v in NAMED_HUES:
            found.add(int(((NAMED_HUES[v] + 15) % 360) // 30))
            return
        m = re.fullmatch(r'#([0-9a-f]{6}|[0-9a-f]{3})', v)
        if not m:
            return
        h = m.group(1)
        if len(h) == 3:
            h = ''.join(c * 2 for c in h)
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
        if ss >= .22 and vv >= .3:
            found.add(int(((hh * 360 + 15) % 360) // 30))

    def walk(o, key=''):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, str):
            k = key.lower()
            if k in ('ramp', 'range') or (k in ('colors', 'color', 'shade') and o.lower() in ('heat', 'fire', 'water', 'rainbow', 'sunset', 'ice', 'leaf', 'sky', 'vivid')):
                ranged[0] = True
            elif 'color' in k or 'colour' in k or k in ('stroke', 'fill', 'tint', 'ink'):
                colour(o)
            elif k in ('svg', 'draw', 'd') or '<' in o:
                for c in re.findall(r'(?:stroke|fill|stop-color|color)\s*[=:]\s*["\']?\s*(#[0-9a-fA-F]{3,6}|[a-zA-Z]+)', o):
                    colour(c)
    walk(d)
    return found, ranged[0]


def one_colour(d):
    """True when an answer draws three or more things and they are all one hue (or all left in the pen's own colour). A friend who tried it on 7 Dec found it did not use different colours enough."""
    items = [it for it in (d.get('items') or []) if isinstance(it, dict)]
    for st in (d.get('steps') if isinstance(d.get('steps'), list) else []):
        if isinstance(st, dict):
            items += [it for it in (st.get('items') or []) if isinstance(it, dict)]
    drawn = [it for it in items if it.get('type') not in ('sfx', 'erase', 'motif', 'tune', 'dim', 'tip')]
    if len(drawn) < 3:
        return False
    found, ranged = hues_of(drawn)
    return not ranged and len(found) <= 1


def is_flat(d):
    """True when an answer draws four or more things and none of them uses the room's depth: no path in metres, no room word, no offset, no model, no floor drawing, no depth of its own."""
    items = [it for it in (d.get('items') or []) if isinstance(it, dict)]
    for st in (d.get('steps') if isinstance(d.get('steps'), list) else []):
        if isinstance(st, dict):
            items += [it for it in (st.get('items') or []) if isinstance(it, dict)]
    drawn = [it for it in items if it.get('type') not in ('sfx', 'erase', 'motif', 'tune', 'dim')]
    if len(drawn) < 4:
        return False

    def deep(v):
        if isinstance(v, str):
            return v.lower() in ROOM_WORDS
        if isinstance(v, list):
            if len(v) >= 3 and all(isinstance(q, (int, float)) for q in v[:3]) and len(v) == 3:
                return True
            return any(deep(q) for q in v if isinstance(q, (list, str)))
        return False
    for it in drawn:
        if it.get('type') == 'model' or any(k in it for k in ('local', 'off', 'travel', 'metres', 'behind', 'arc', 'depth', 'surface', 'ahead', 'stand', 'spring')):
            return False
        if isinstance(it.get('svg'), str) and 'data-z' in it['svg']:
            return False
        if any(deep(it.get(k)) for k in ('at', 'to', 'from', 'pts', 'points', 'path', 'pivot', 'tip', 'beside')):
            return False
    return True


def prepare(d, vmax=1.0):
    """Returns a list of plain-language warnings about likely mistakes in an answer."""
    tools, parts = kit_names()
    warn = []

    def W(m):
        if m not in warn and len(warn) < 7:
            warn.append(m)

    def point(v, name):
        if v is None or isinstance(v, (str, dict)):   # room words (the floor in front of him, the wearer himself), or the name of an earlier thing: a name is a place
            return
        if not (isinstance(v, list) and len(v) >= 2 and all(isinstance(q, (int, float)) for q in v[:2])):
            return W('%s should be [u, v]' % name)
        if not (-0.05 <= v[0] <= 1.05 and -0.05 <= v[1] <= vmax + 0.04):
            W('%s %s is outside the picture: u runs 0 to 1 and v runs 0 to %.2f (both are fractions of the WIDTH)' % (name, v[:2], vmax) if vmax < 0.99 else '%s %s is outside the picture' % (name, v[:2]))

    talky = not (d.get('items') or any(isinstance(x, dict) and x.get('items') for x in (d.get('steps') if isinstance(d.get('steps'), list) else [])))   # a reply in conversation: voice first, or voice alone

    def spoken(text, where):
        if not isinstance(text, str):
            return
        plain = re.sub(r'\[[^\]]{1,40}\]', '', text)
        n = len(plain.split())
        if n > (45 if talky else 24):
            W('%s is %d words; keep a spoken line under 18, one fact in each' % (where, n))
        if len(re.findall(r'\[[^\]]{1,40}\]', text)) > 1:
            W('%s has more than one delivery tag; use one at most' % where)
        if plain.count('...') + plain.count('\u2026') > 2:   # one or two set up what comes next (the brief asks for them); three in a line is a tic
            W('%s leans on ellipses; use full stops' % where)
        low = plain.lower()
        for w in SLOP:
            if w in low:
                W('%s uses "%s": say the plain thing instead' % (where, w))
                break
        for h in HABITS:
            if h in low:
                seen = SAID.setdefault(h, [])
                others = [x for x in seen if x != CUR_LOOK[0]]
                if others:
                    W('a thought, not a fault: "%s" was said in %s already; he notices a phrase that comes back. Another way round, or leave it out (he can see what is in front of him)' % (h, 'an answer just before this' if len(others) == 1 else '%d recent answers' % len(others)))
                if CUR_LOOK[0] and CUR_LOOK[0] not in seen:
                    seen.append(CUR_LOOK[0])
                    del seen[:-6]

    def items(lst, where):
        if not isinstance(lst, list):
            return lst
        if len(lst) > 7 and not any(isinstance(v, dict) and v.get('at') == 'around' for v in lst):
            W('%s has %d items; a step reads best with one to four' % (where, len(lst)))
        out = []
        for it in lst:
            if not isinstance(it, dict):
                W('%s has an entry that is not an item' % where)
                continue
            t = it.get('type')
            if t in STAMP_KINDS and t not in BASIC and t not in tools:       # run 29: {"type":"star"} was sent and nothing was drawn
                it = dict(it, type='stamp', kind=t)
                W('"%s" is not an item type; it was drawn as {"type":"stamp","kind":"%s"}' % (t, t))
                t = 'stamp'
            elif t not in BASIC and t not in tools:
                near = difflib.get_close_matches(str(t), sorted(BASIC | set(tools)), 2, 0.6) if isinstance(t, str) else []
                W('unknown item type "%s"; it was left out%s' % (t, ' (did you mean %s?)' % ' or '.join('"%s"' % x for x in near) if near else ''))
                continue
            for k in ('at', 'to', 'from', 'pivot', 'tip', 'beside'):
                if k == 'to' and isinstance(it.get('to'), str):      # radiate's "to" is a direction in words
                    continue
                if k == 'at' and t == 'count':
                    for q in (it.get('at') or []):
                        point(q, 'count at')
                else:
                    point(it.get(k), '%s %s' % (t, k))
            for q in (it.get('pts') or []) if isinstance(it.get('pts'), list) else []:
                if isinstance(q, list) and len(q) >= 2 and all(isinstance(z, (int, float)) for z in q[:2]) and t != 'graph':
                    point(q, '%s point' % t)
            if t == 'picture':
                pid = str(it.get('pic') or '')
                try:
                    info = json.load(open(os.path.join(PICS, pid + '.json'))) if re.fullmatch(r'p-[a-f0-9]{10}', pid) else None
                except (OSError, ValueError):
                    info = None
                if not info:
                    W('no picture "%s": fetch one with tools/picture.sh and use the "pic" it prints; this item is left out' % pid[:20])
                    continue
                it['src'], it['ratio'] = info['src'], info['ratio']
                if it.get('credit') is not False:
                    it['credit'] = info.get('credit') or 'Wikipedia'
            if t == 'model' and isinstance(it.get('parts'), list):
                for q in it['parts']:
                    if isinstance(q, dict) and isinstance(q.get('profile'), list) and any(not (isinstance(z, list) and len(z) >= 2 and all(isinstance(n, (int, float)) for n in z[:2])) for z in q['profile']):
                        W('a lathe profile has a point that is not [radius, height]; that point is dropped')
            if isinstance(it.get('r'), (int, float)) and it['r'] > 0.5:
                W('%s r is %.2f: r is a fraction of the picture width, usually under 0.2' % (t, it['r']))
            if t in ('label', 'callout', 'point') and isinstance(it.get('text'), str) and len(it['text'].split()) > 6:
                W('the %s text "%s..." is long; put a few words on screen and say the rest' % (t, it['text'][:24]))
            sv = it.get('svg')
            if isinstance(sv, str) and t in ('sketch', 'svg', 'loupe'):
                body = sv if t != 'loupe' else '<svg>' + sv + '</svg>'
                if 'xmlns' not in body:
                    body = body.replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg"', 1)
                try:
                    import xml.etree.ElementTree as ET
                    root = ET.fromstring(body)
                    els = [e for e in root.iter() if e.tag.split('}')[-1] not in ('svg', 'g')]
                    if len(els) > 20:
                        W('a sketch has %d elements; it will be crowded and slow to draw. Split it over steps' % len(els))
                    for e in els:
                        if e.tag.split('}')[-1] == 'part':
                            for k2 in ('at', 'from', 'to'):
                                if e.get(k2) is not None and not re.fullmatch(r'\s*-?[\d.]+\s*[, ]\s*-?[\d.]+\s*', e.get(k2)):
                                    W('part %s has %s="%s"; points are written "x,y"' % (e.get('name'), k2, e.get(k2)))
                        if e.tag.split('}')[-1] == 'part' and e.get('name') not in parts:
                            W('no part called "%s"; parts: %s' % (e.get('name'), ', '.join(sorted(parts))))
                except Exception as e:
                    W('a sketch is not well-formed SVG (%s); it will be read loosely and may come out wrong' % str(e)[:70])
            out.append(it)
        return out

    for k in d:
        if k not in TOPKEYS and k not in ('seq', 'voice_coming', 'caption'):
            W('unknown field "%s"' % k)
    spoken(d.get('say'), 'say')
    if 'items' in d:
        d['items'] = items(d.get('items'), 'the answer')
    if isinstance(d.get('steps'), list):
        for i, stp in enumerate(d['steps']):
            if isinstance(stp, dict):
                spoken(stp.get('say'), 'step %d' % (i + 1))
                if 'items' in stp:
                    stp['items'] = items(stp.get('items'), 'step %d' % (i + 1))
    if isinstance(d.get('subject'), list):
        point(d['subject'], 'subject')
    return warn


class LocalServer(ThreadingHTTPServer):
    def server_bind(self):
        # As in Slides, the numeric loopback address is all this server needs.
        # A reverse hostname lookup can otherwise delay startup by half a minute.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class H(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, fmt, *a):
        if not self.local():
            try:
                with open(os.path.join(ROOT, 'access.log'), 'a') as f:
                    f.write('%s %s\n' % (time.strftime('%H:%M:%S'), (fmt % a)[:200]))
            except Exception:
                pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def local(self):
        return not any(h in self.headers for h in ('Cf-Connecting-Ip', 'Cf-Ray', 'X-Forwarded-For'))

    def js(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == '/feed':            # glasses: wait for drawings newer than ?since
            since = int(q.get('since', 0))
            end = time.time() + 20
            with cv:
                state['page'] = time.time()
                was = q.get('w')                      # what the page believes about Claude being awake: answer at once when that stops being true
                while not [c for c in feed if c['ord'] > since] and time.time() < end and (was is None or (was == '1') == awake()):
                    cv.wait(min(5, max(.05, end - time.time())))
                out = [c for c in feed if c['ord'] > since]
                watching = awake()
                at = Feed.n
            return self.js({'cmds': out, 'watching': watching, 'seq': at, 'senses': bool(state.get('native')), 'direct': direct_listener(), 'live_words': live_words()})
        if u.path == '/next':            # watcher: wait for the next look
            if not self.local():
                return self.send_error(403)
            end = time.time() + min(590, float(q.get('wait', 50)))
            who = q.get('who', '')
            native = q.get('senses') == '1'
            listener = q.get('listen') == '1'
            streamer = q.get('stream') == '1'
            ks = state.setdefault('ks', {})
            try:
                os.remove(os.path.join(ROOT, 'wake.flag'))
            except OSError:
                pass
            with cv:
                epoch = state['stop_epoch']
                state['waiting'] += 1
                state['listeners'] = state.get('listeners', 0) + int(listener)
                state['listener'] = listener
                state['streams'] = state.get('streams', 0) + int(streamer)
                state['streamer'] = streamer
                state['native'] = state.get('native', 0) + int(native)
                state['watcher'] = time.time()
                ww = state.setdefault('ww', {})
                ww[who] = ww.get(who, 0) + 1
                cv.notify_all()
                try:
                    def mine():                              # is there a look for this watcher to take now? A spoken follow-up waits a moment for the watcher who gave the last answer
                        if not looks:
                            return False
                        c = next((i for i in looks if meta[i].get('why') != 'glance'), looks[-1])
                        # One watcher may be listening for a new question at
                        # the same time it asks for more of the current one.
                        if q.get('during') and meta[c].get('why') == 'glance':
                            # Keep the interrupt channel open for speech. The
                            # next idle poll gets the newest room observation.
                            return False
                        if q.get('during') and meta[c].get('continues') == q['during']:
                            if q.get('settled') != '1' or not meta[c].get('final'):
                                return False
                        if q.get('follow') and meta[c].get('continues') != q['follow']:
                            return False
                        if meta[c].get('stream') and state['streams'] and not streamer:
                            return False
                        # A text watcher can follow live words, but a native
                        # sound window belongs to the watcher that can hear it.
                        if (not (listener or native) and (state['listeners'] or state['native'])
                                and state.get('clips', {}).get(c, {}).get('direct')):
                            return False
                        if not meta[c].get('stream') and meta[c].get('live') and state['listeners'] and not listener:
                            return False
                        pf = meta[c].get('prefer')
                        bh = meta[c].get('behind') if isinstance(meta[c].get('behind'), dict) else None
                        if bh and bh.get('of') in meta and not meta[bh['of']].get('parts_spoken') and time.time() - meta[c].get('t', 0) < 16 and bh['of'] not in dead:
                            return False                     # the answer it came in behind has not said a word yet: wait for its opening (run 26: two watchers answered one football at once, each not knowing of the other)
                        return not pf or pf == who or time.time() - meta[c].get('t', 0) > 1.5 or ww.get(pf, 0) <= 0
                    # A view is evidence, never a request or an interruption.
                    # Only the owner pulling this phrase can consume it, once.
                    def fresh_view():
                        view = state.get('fresh_view')
                        return (view and q.get('follow') == view[0] and takers.get(view[1]) == who
                                and view[1] in live and time.time() - view[2]['t'] < 5)

                    while not mine() and not fresh_view() and epoch == state['stop_epoch'] and time.time() < end:
                        # If the other poll already took the pause (or a new
                        # question), release follow so its writer can take the cue.
                        if q.get('growing') == '1' and (q.get('follow') != state.get('phrase') or q['follow'] == state.get('ended')):
                            break
                        cv.wait(min(.5 if looks else 5, max(.05, end - time.time())))
                    if not mine() and fresh_view() and epoch == state['stop_epoch']:
                        _, _, m, jpg = state.pop('fresh_view')
                        view = m['look']
                        with open(m['picture'], 'wb') as photo:
                            photo.write(jpg)
                        meta[view] = m
                        data = dict({k: v for k, v in m.items() if k not in ('look', 't')},
                                    view=view, seconds_ago=round(time.time()-m['t'], 2))
                        return self.js(with_dialogue(data, q.get('follow')))
                    if epoch != state['stop_epoch']:
                        return self.js({'stop': True})
                    if not mine():
                        # The wearer may be still while the speaking partner carries on.
                        data = {'none': True, 'next_picture': handed(ks.get(who, 0) + 1, who)}
                        return self.js(with_dialogue(data, q.get('follow')))
                    # An agent can restart during a long poll. Leave the question queued
                    # if the old connection has closed, before changing any ownership.
                    try:
                        if select.select([self.connection], [], [], 0)[0] and not self.connection.recv(1, socket.MSG_PEEK):
                            return
                    except OSError:
                        return
                    # hand over the newest ask; drop glances that queued up behind it
                    asks = [i for i in looks if meta[i].get('why') != 'glance']
                    take = asks[0] if asks else looks[-1]
                    stale = [i for i in looks if i != take and meta[i].get('why') == 'glance']
                    for i in stale + [take]:
                        looks.remove(i)
                    m = dict(meta[take])
                    with_dialogue(m, take)
                    movement = moved_since(take) if m.get('live') else None
                    if movement:
                        m['he_has_moved'] = movement
                    # A growing phrase can replace a queued draft. Retire its
                    # previous camera anchor only when handing over the new one.
                    if m.get('continues'):
                        m['sent_so_far'] = sent_so_far(m['continues'], m.pop('_pause_seq', None))
                        cv.notify_all()
                        for old in list(live):
                            if old != take and meta[old].get('continues', old) == m['continues']:
                                live.remove(old)
                                dead.add(old)
                    media = state.get('clips', {}).pop(take, None)
                    if media and (native or listener):
                        m['media'] = media
                    elif media and media['direct'] and not m.get('test'):
                        # A conventional watcher joined after the pinch.
                        m['needs_hear'] = 'Pinch came with sound. Use hear.sh to check the question.'
                    ks[who] = ks.get(who, 0) + 1
                    state['last_taken'] = take
                    takers[take] = who
                    for k in list(takers)[:-40]:
                        takers.pop(k, None)
                    shutil.copyfile(m['picture'], handed(ks[who], who))
                    m['picture'] = handed(ks[who], who)
                    m['next_picture'] = handed(ks[who] + 1, who)
                    try:      # for the after-run report: which watcher was given which look, how long it had waited, and whether it came in behind another
                        log('handed', look=take, who=who, why=m.get('why'), waited_s=round(time.time() - meta[take]['t'], 1) if meta[take].get('t') else None, behind=(m.get('behind') or {}).get('of') if isinstance(m.get('behind'), dict) else bool(m.get('behind')) or None, hands_did=m.get('hands_did'))
                    except Exception:
                        pass
                    m['waiting_s'] = round(time.time() - m.pop('t', time.time()), 1)
                    m = for_watcher(m)
                    if isinstance(m.get('behind'), dict):       # he pinched again before, or while, another look was being answered: say what that answer is, so the same thing is not explained twice
                        bh = dict(m['behind'])
                        of = bh.pop('of', None)
                        h0 = next((h for h in history if h['look'] == of), None)
                        if h0 and h0.get('lines'):
                            bh['the_answer_under_way_began'] = ' '.join(h0['lines'])[:300]
                            bh['by'] = 'you' if takers.get(of) == who else 'the other watcher'
                        elif of:        # the earlier look has not been answered yet: say what it was, so a stray pinch or mark is not taken for a new subject
                            bh['the_earlier_look_is_still_being_answered'] = True
                            bh['he_had_asked'] = ((meta.get(of) or {}).get('said') or '')[:200] or 'a look with no words'
                            bh['by'] = 'you' if takers.get(of) == who else 'the other watcher'
                        m['behind'] = bh
                    for k in ('size', 'mode', 'since_last_s', 'during_answer', 'test', 'prefer', 'heard_from'):      # the server's own business, not the watcher's
                        m.pop(k, None)
                    prev = [h for h in history if h['look'] != take][-2:]
                    # Keep the same creative context across revisions to a
                    # sentence. Give a newly joined watcher the full briefing.
                    if m.get('continues') and takers.get(m['continues']) == who:
                        return self.js(m)
                    if m.get('why') != 'glance':
                        m['try'] = roll()
                        log('roll', look=take, **m['try'])
                    if not meta[take].get('test'):
                        t_look = meta[take].get('t', time.time())
                        hf = meta[take].get('heard_from')            # how far back the look's own sound reaches; talk before that was written down as it was said
                        earlier = talk_between(t_look - 150, t_look - 32 if hf is None else t_look - float(meta[take].get('held_s') or 0) - 1.5 - float(hf))
                        if earlier:
                            m['said_earlier'] = earlier[-700:]
                    if not meta[take].get('test'):            # memory, for asked and unasked looks alike
                        told = [q['line'] for q in told_list()[-18:] if q.get('line')]
                        if told:
                            m['told_before'] = told
                        hb = habits()
                        if hb:
                            m['habits'] = hb
                        ol8 = openings_lately() if m.get('why') != 'glance' else None
                        if ol8:
                            m['openings_lately'] = ol8
                        fl8 = forms_lately() if m.get('why') != 'glance' else None
                        if fl8:
                            m['forms_lately'] = fl8
                    # Recent offers belong to this conversation, including rehearsals.
                    if m.get('why') == 'glance':
                        ol = [q['text'] for q in offers if time.time() - q['t'] < 1800]
                        if ol:
                            m['offered_lately'] = ol
                    if prev:
                        m['earlier'] = [{'seconds_ago': int(time.time() - h['t']), 'he_said': h.get('said'), 'by': takers.get(h['look']), 'said': ' '.join(h['lines'])[:520], 'opened_with': h.get('opened'), 'drew': h.get('drew'), 'style': h.get('style') or 'tele'} for h in prev]
                    return self.js(m)
                finally:
                    state['streams'] -= int(streamer)
                    state['listeners'] -= int(listener)
                    state['native'] -= int(native)
                    state['waiting'] -= 1
                    ww[who] = ww.get(who, 1) - 1
                    state['watcher'] = time.time()
        if u.path == '/recall':          # watcher: what have we said before about ...? (searches the permanent journal)
            if not self.local():
                return self.send_error(403)
            return self.js({'found': recall(q.get('q', ''), min(20, int(q.get('n', 8))))})
        if u.path == '/moment':          # local watcher: ask for one window from the glasses
            if not self.local():
                return self.send_error(403)
            ahead = q.get('ahead') == '1'
            sound = q.get('sound', '1') == '1'
            words = sound or q.get('sound') == 'words'
            try:
                secs = min(4 if ahead else 20, max(.5, float(q.get('secs', 4))))
                ago = min(60, max(0, float(q.get('ago', 0))))
                frames = min(6, max(0, int(q.get('frames', 4))))
            except ValueError:
                return self.js({'error': 'Use seconds, offset and a frame count.'}, 400)
            look = q.get('look') or ''
            with cv:
                if look and (look not in meta or look in dead):
                    return self.js({'none': True, 'why': 'old or cancelled look'})
                if time.time() - state['page'] > 40:
                    return self.js({'none': True, 'why': 'the glasses are not open'})
                pending = state.setdefault('moments', {})
                if len(pending) >= 2:
                    return self.js({'none': True, 'why': 'already checking a moment'})
                mid = os.urandom(12).hex()
                pending[mid] = None
                epoch = state['stop_epoch']
                state['seq'] += 1
                feed.append(dict(seq=state['seq'], type='moment', id=mid, secs=secs, ago=ago, frames=frames,
                                 sound=sound, ahead=ahead, look=look))
                cv.notify_all()
                cv.wait_for(lambda: pending[mid] is not None or look in dead or state['stop_epoch'] != epoch,
                            timeout=8+(secs if ahead else 0))
                got = pending.pop(mid)
                # A reconnect must never start a finished recording again.
                feed[:] = [c for c in feed if c.get('id') != mid]
            if not got or look in dead or state['stop_epoch'] != epoch:
                return self.js({'none': True, 'why': 'no reply from glasses or cancelled'})
            if not sound:
                got.pop('audio', None)
            if not ahead:
                got.pop('movie', None)
            log('moment', look=look, ahead=ahead, secs=secs, ago=ago,
                frames=len(got.get('frames') or []), audio=bool(got.get('audio')), movie=bool(got.get('movie')))
            got['seconds'] = secs
            if words and not ahead and 'ended_ago' in got:
                end = time.time() - min(120, max(0, got['ended_ago']))
                got['words'] = talk_between(end-secs, end)[-900:] or None
            return self.js(got)
        if u.path == '/hear':            # watcher: what was said in the last while? (reaches the sound still on the glasses that was not already written down)
            if not self.local():
                return self.send_error(403)
            with cv:
                if not state['page'] or time.time() - state['page'] > 40:
                    return self.js({'none': True, 'why': 'the glasses are not open'})
                if time.time() - state.get('hear_at', 0) < 4:
                    return self.js({'none': True, 'why': 'asked a moment ago'})
                state['hear_at'] = time.time()
                state['hear_n'] = state.get('hear_n', 0) + 1
                hid = state['hear_n']
                state['seq'] += 1
                feed.append({'seq': state['seq'], 'type': 'hear', 'id': hid, 'secs': max(3, min(70, float(q.get('secs', 20))))})
                cv.notify_all()
                end = time.time() + 9
                heard = state.setdefault('heard', {})
                while hid not in heard and time.time() < end:
                    cv.wait(min(1, max(.05, end - time.time())))
                got = heard.pop(hid, None)
            if got is None:
                return self.js({'none': True, 'why': 'no sound came back'})
            segs = [sg for sg in got.get('audio', [])[:7] if isinstance(sg, dict) and isinstance(sg.get('data'), str) and sg['data'].startswith('data:')]
            if got.get('test') or not segs:
                return self.js({'said': '', 'pieces': len(segs), 'already_written_down': talk_between(time.time() - float(q.get('secs', 20)), time.time())[-900:] or None})
            try:
                during, before, gap, ok = hear_around(segs, True)
                text = strip_echo((before + ' ' + during).strip())
                log('hear', text=text[:300], pieces=len(segs))
                return self.js({'said': text, 'covers_s': round(-min(sg.get('t0', 0) for sg in segs)), 'ok': ok, 'already_written_down': talk_between(time.time() - float(q.get('secs', 20)), time.time())[-900:] or None})
            except Exception as e:
                return self.js({'none': True, 'why': 'could not be written down: ' + str(e)[:80]})
        if u.path == '/picture':         # watcher: a reference picture of a thing, to look at or to show
            if not self.local():
                return self.send_error(403)
            words = re.sub(r'[^A-Za-z0-9 \'-]', ' ', q.get('q', ''))[:80].strip()
            if not words:
                return self.js({'error': 'picture.sh "a thing in a few words" [how many, up to 3]'}, 400)
            try:
                found = pictures(words, int(q.get('n') or 2))
            except Exception as e:
                log('picture-failed', q=words, why=str(e)[:120])
                return self.js({'none': True, 'why': 'no picture could be fetched just now; carry on without one'})
            log('picture', q=words, got=[f['pic'] for f in found])
            if not found:
                return self.js({'none': True, 'why': 'nothing found for those words; try the plain name of the thing'})
            return self.js({'pictures': [{k: f[k] for k in ('pic', 'file', 'title', 'about', 'credit')} for f in found], 'use': 'Read a file to see it. To show one: {"type":"picture","pic":"%s","at":[u,v]} (also "near", room words, "w", "metres", "caption").' % found[0]['pic']})
        if u.path == '/zoom':            # watcher: the same picture again, closer, round one spot
            if not self.local():
                return self.send_error(403)
            look = q.get('look') or ''
            if look not in meta or not re.fullmatch(r'[0-9]{4}-[0-9]{4}', look):
                return self.js({'none': True, 'why': 'no such look'})
            try:
                u0, v0 = float(q.get('u', .5)), float(q.get('v', .28))
                wf = min(.6, max(.08, float(q.get('w') or .3)))
            except ValueError:
                return self.js({'error': 'zoom.sh LOOK_ID u v [width]: three numbers, in the picture\'s own unit'}, 400)
            size = meta[look].get('size') or [1000, 563]
            src = meta[look]['picture']
            W, _ = jpeg_size(src) or (size[0], size[1])      # asked looks arrive at the camera's own size; the scene is the top of the picture (a closer view of a mark may sit under it)
            Hh = int(round(W * size[1] / float(size[0])))
            cw = int(round(wf * W)) // 2 * 2
            ch = min(Hh, int(round(cw * .62))) // 2 * 2
            x = int(min(max(0, u0 * W - cw / 2), W - cw))
            y = int(min(max(0, v0 * W - ch / 2), Hh - ch))
            state['zoom_n'] = state.get('zoom_n', 0) + 1
            dest = os.path.join(ROOT, 'looks', 'w-%s-Z%d.jpg' % (RUN, state['zoom_n']))
            ff = shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
            try:
                if os.path.exists(ff):
                    subprocess.run([ff, '-loglevel', 'error', '-y', '-i', src, '-vf', 'crop=%d:%d:%d:%d,scale=1000:-2:flags=lanczos' % (cw, ch, x, y), '-q:v', '3', dest], check=True, timeout=10)
                else:
                    subprocess.run(['sips', '-c', str(ch), str(cw), '--cropOffset', str(y), str(x), src, '--out', dest], check=True, timeout=10, stdout=subprocess.DEVNULL)
                    subprocess.run(['sips', '--resampleWidth', '1000', dest], check=True, timeout=10, stdout=subprocess.DEVNULL)
            except Exception as e:
                log('zoom-failed', look=look, why=str(e)[:160])
                return self.js({'none': True, 'why': 'the closer view could not be made'})
            log('zoom', look=look, at=[u0, v0], w=wf, px=W)
            return self.js({'picture': dest, 'shows': {'u': [round(x / W, 3), round((x + cw) / W, 3)], 'v': [round(y / W, 3), round((y + ch) / W, 3)]}, 'enlarged': round(1000.0 / cw, 1), 'from_px': W, 'positions': 'still read them off the look\'s own picture, or work them out from `shows` (left to right is u, top to bottom is v)'})
        if u.path == '/peek':            # watcher: show me what he is looking at now
            if not self.local():
                return self.send_error(403)
            who = re.sub(r'[^A-Za-z0-9]', '', q.get('who', ''))[:8]
            with cv:
                if not state['page'] or time.time() - state['page'] > 40:
                    return self.js({'none': True, 'why': 'the glasses are not open'})
                if time.time() - state.get('peek_at', 0) < 2:
                    return self.js({'none': True, 'why': 'a picture was taken a moment ago; use that one'})
                state['peek_at'] = time.time()
                state['peek_n'] = state.get('peek_n', 0) + 1
                pid = state['peek_n']
                state['seq'] += 1
                feed.append({'seq': state['seq'], 'type': 'peek', 'id': pid, 'ago': max(0, min(60, float(q.get('ago', 0) or 0)))})
                cv.notify_all()
                end = time.time() + min(15, float(q.get('wait', 6)))
                peeks = state.setdefault('peeks', {})
                while pid not in peeks and time.time() < end:
                    cv.wait(min(1, max(.05, end - time.time())))
                look = peeks.pop(pid, None)
            if not look:
                return self.js({'none': True, 'why': 'no picture came back (the glasses may be off or paused)'})
            m = dict(meta[look])
            dest = os.path.join(ROOT, 'looks', 'w-%s-%sP%d.jpg' % (RUN, who, pid))
            shutil.copyfile(m['picture'], dest)
            m['picture'] = dest
            m.pop('t', None)
            log('peek', look=look, who=who)
            return self.js(for_watcher(with_dialogue(m, look)))
        if u.path == '/cal':             # glasses: the camera line-up he last made, kept between sessions
            try:
                return self.js(json.load(open(os.path.join(ROOT, 'cal.test.json' if q.get('test') else 'cal.json'))))
            except Exception:
                return self.js({})
        if u.path == '/hello':           # glasses, before starting: is the Mac there, and is anyone watching?
            with cv:
                aw = awake()
                return self.js({'ok': True, 'watching': aw, 'senses': bool(state.get('native')), 'direct': direct_listener(), 'live_words': live_words(), 'waiting': state['waiting'], 'waking': os.path.exists(os.path.join(ROOT, 'wake.flag'))})
        if u.path == '/state':
            if not self.local():
                return self.send_error(403)
            with cv:
                return self.js({'mode': state.get('mode', 'handsfree'), 'queued': list(looks), 'looks': len(meta), 'seq': state['seq'], 'watcher_waiting': state['waiting'],
                                'watchers_waiting': [who for who, n in state.get('ww', {}).items() if n], 'voice': voice_state.get('fault') or 'ok',
                                'page_seen_s_ago': round(time.time() - state['page'], 1) if state['page'] else None})
        if u.path == '/stop':
            if not self.local():
                return self.send_error(403)
            if voice_bridge:
                voice_bridge.close()
            with cv:
                hearing.clear()
                state.pop('phrase', None)
                state['listener'] = state['streamer'] = False
                state.pop('fresh_view', None)
                state['stop_epoch'] += 1   # release every current waiter, including one from a different app
                cv.notify_all()
            return self.js({'ok': True})
        ma = re.fullmatch(r'/audio/([a-z0-9-]+)\.mp3', u.path)
        st = LIVE.get(ma.group(1)) if ma else None
        if st is not None and not st['done']:          # a voice line still arriving: pass it on as it comes
            self.send_response(200)
            self.send_header('Content-Type', 'audio/mpeg')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Transfer-Encoding', 'chunked')
            self.end_headers()
            pos = 0
            try:
                while True:
                    with lv:
                        while pos >= len(st['buf']) and not st['done']:
                            lv.wait(1)
                        chunk = bytes(st['buf'][pos:])
                        done = st['done']
                    if chunk:
                        self.wfile.write(b'%x\r\n' % len(chunk) + chunk + b'\r\n')
                        self.wfile.flush()
                        pos += len(chunk)
                    elif done:
                        break
                self.wfile.write(b'0\r\n\r\n')
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            return
        if not STATIC.match(u.path):
            return self.send_error(404)
        self.path = '/index.html' if u.path == '/' else u.path
        super().do_GET()

    def do_POST(self):
        global voice_bridge
        n = int(self.headers.get('Content-Length') or 0)
        if n <= 0 or n > MAXB:
            return self.send_error(413)
        body = self.rfile.read(n)
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == '/live-voice':
            try:
                data = json.loads(body)
                if not isinstance(data, dict):
                    raise ValueError()
                if data.get('op') in ('arm', 'disarm'):
                    # Neither a tunnel client nor a cross-site form can enable a voice session.
                    if not self.local() or self.headers.get('Origin') or self.headers.get('X-XR-Watcher') != '1':
                        return self.send_error(403)
                    from tools.live_voice import Bridge
                    with cv:
                        if data['op'] == 'arm':
                            if voice_bridge:
                                voice_bridge.close()
                            voice_bridge = Bridge()
                            return self.js(dict(key=voice_bridge.key))
                        if voice_bridge and data.get('key') == voice_bridge.key:
                            voice_bridge.close()
                            voice_bridge = None
                        return self.js({})
                bridge = voice_bridge
                piece = None
                if data.get('op') == 'presented':
                    with cv:
                        piece = next((c for c in reversed(feed) if c.get('seq') == data.get('seq')), None)
                        # A revised phrase keeps the original ID even after its first
                        # camera frame has retired. Check the actual answer owner.
                        if piece and piece.get('live_owner') in dead:
                            piece = None
                return self.js(bridge.handle(data, piece) if bridge else {})
            except (TypeError, ValueError):
                return self.send_error(400)
        if u.path in ('/look', '/look/said'):
            # Upload the sharp view while the wearer speaks. Pair it with
            # the audio in one model input. A false start leaves no drawing.
            t_in = time.time()
            try:
                d = json.loads(body)
                with cv:
                    if u.path == '/look/said':
                        i = d['look']
                        first = hearing.get(i)
                        if not first or first[0].get('utter') != d.get('utter'):
                            return self.js({'ignored': True})
                        fields, jpg, start = hearing.pop(i)
                        if d.get('drop') or t_in - start > 30:
                            return self.js({'ignored': True})
                        d = dict(fields, **d)
                        d.update(why='heard', live=True)
                    else:
                        jpg = base64.b64decode(d.pop('jpeg').split(',')[-1])
                        if jpg[:2] != b'\xff\xd8':
                            return self.send_error(400)
                        i = new_look()
                        if d.get('why') == 'hearing':
                            if not d.get('utter'):
                                return self.send_error(400)
                            for old in list(hearing):
                                if len(hearing) >= 4 or t_in - hearing[old][2] > 30:
                                    hearing.pop(old)
                            hearing[i] = (d, jpg, t_in)
                            return self.js({'look': i, 'watching': awake()})
                    handsfree = d.get('why') == 'heard' and d.get('live') is True
                    # A pinch is an observation within a live conversation.
                    # It keeps its gesture coordinates and is never a speech revision.
                    pinch = d.get('why', 'ask') == 'ask'
                    live_input = handsfree or (pinch and d.get('live') is True)
                    streaming = handsfree and d.get('stream') is True
                    partial = streaming and d.get('so_far') is True
                    root = d.get('continues') if streaming else None
                    if root is not None and (not isinstance(root, str) or not root or root != state.get('phrase')):
                        return self.js({'ignored': True})
                    sequence = d.get('stream_seq') if streaming else None
                    if sequence is not None and (type(sequence) is not int or sequence <= 0):
                        return self.send_error(400)
                    if root and sequence and sequence <= state.get('stream_seq', 0):
                        return self.js({'ignored': True})
                    if d.get('why') not in ('peek', 'glance', 'view'):
                        state['mode'] = 'handsfree' if live_input else 'classic'
                    epoch = state['stop_epoch']
            except (ValueError, KeyError, TypeError, AttributeError):
                return self.send_error(400)
            heard = 'none'
            clip = d.pop('audio', None)
            frames = d.pop('lead_in', None)
            with cv:
                # A correction can arrive while the listener is still drawing.
                listening = direct_listener()
                native = bool(state.get('native'))
                # The original controls can use the same ears. Keep the
                # transcript for a mixed room where either watcher can answer.
                classic_sound = (not live_input and (pinch or d.get('why') == 'heard')
                                 and listening and state['listeners'] == state['waiting'])
                can_hear = ((live_input and listening) or classic_sound or
                            (pinch and native and state['native'] == state['waiting']))
                direct = (can_hear and not d.get('maybe') and
                          not d.get('offer') and not d.get('behind') and
                          isinstance(clip, list) and clip and not d.get('said'))
                send_media = (live_input and listening) or (pinch and native) or direct
            if direct:
                heard = 'native'
            elif isinstance(clip, list) and clip and not d.get('said'):      # short pieces of sound from round the pinch: what was said during it, and what was said just before
                try:
                    segs = [sg for sg in clip[:5] if isinstance(sg, dict) and isinstance(sg.get('data'), str) and sg['data'].startswith('data:')]
                    if d.get('test'):                 # test pages have no microphone worth transcribing
                        segs = []
                    held = float(d.get('held_s') or 0)
                    during, before, gap, ok = hear_around(segs, held >= 0.6) if segs else ('', '', None, True)
                    heard = 'ok' if ok else 'failed'
                    during, before = strip_echo(during), strip_echo(before)
                    if during and (handsfree or held >= 0.5 or d.get('drawn')):
                        d['said'] = during
                    elif during:                                           # a quick pinch: whatever was being said is talk round it, not words spoken into it
                        before, gap = (before + ' ' + during).strip(), 0.0
                    if before:
                        d['said_before'] = before
                        d['said_before_gap_s'] = gap
                except Exception as e:
                    heard = 'failed'
                    log('stt-failed', why=str(e)[:200])
            if d.get('why') == 'heard':                # no pinch: he said something within two minutes of a pinch or an answer. Is it for Claude?
                text = re.sub(r'\([^)]{0,30}\)', '', d.get('said') or '').strip()
                with cv:
                    last = history[-1] if history else None
                    recent = bool(last) and time.time() - last['t'] < 75
                    remember = text and not partial and not d.get('test') and not d.get('asked_while_you_spoke')
                    if remember:
                        TALK.append({'t0': time.time() - float(d.get('held_s') or 3), 't1': time.time(), 'text': text})
                if remember:
                    try:
                        with open(HEARD, 'a') as f:
                            f.write(json.dumps({'t': round(time.time()), 'day': time.strftime('%d %b %Y'), 'text': text}) + '\n')
                    except OSError:
                        pass
                if not (direct or (text if handsfree else for_claude(text, recent))):
                    log('ignored', why='talk in the room, not a question for Claude', said=text[:160])
                    return self.js({'ignored': True, 'stt': heard})
                d['said'] = text
                d.pop('held_s', None)
                d['prefer'] = takers.get(last['look']) if last else None
            if isinstance(d.get('offer'), str) and d.get('why') == 'ask':      # he pinched while an offered question was up: with no words that is a yes; with words it is his own question, asked beside it
                d['accepted_offer' if not (d.get('said') or '').strip() else 'offer_showing'] = d['offer'][:60]
                d['prefer'] = takers.get(d.get('offer_look'))
            if d.get('maybe') and not (d.get('said') or '').strip():      # he held a pinch while an answer was on its way or playing, and said nothing: not a new question
                log('ignored', why='held pinch during an answer, no words', before=(d.get('said_before') or '')[:120], held_s=d.get('held_s'))
                return self.js({'ignored': True, 'stt': heard})
            with cv:
                if epoch != state['stop_epoch'] or (handsfree and state.get('speech_at', 0) > t_in):
                    return self.js({'ignored': True})
                if root and root != state.get('phrase'):
                    return self.js({'ignored': True})
                if handsfree:
                    state['speech_at'] = t_in
                p = os.path.join(ROOT, 'looks', i + '.jpg')
                m = {'look': i, 'picture': p, 'why': d.get('why', 'ask'), 't': time.time()}
                if isinstance(d.get('hand'), dict) and d['hand'].get('tip_m'):
                    m['hand_m'] = d['hand']['tip_m']
                for k in ('said', 'pointing', 'size', 'zoom', 'mode', 'depth_m', 'depths', 'since_last_s', 'voice', 'held_s', 'heard_from', 'speech', 'drawn', 'your_drawing_is_showing', 'hand_in_the_way', 'hands_did', 'revisit', 'settled_s', 'since_speech_s', 'since_aside_s', 'beginner', 'prefer', 'accepted_offer', 'offer_showing', 'said_before', 'said_before_gap_s', 'motion', 'travel_mps', 'in_room', 'floor_in_view_from_m', 'view_change', 'test', 'during_answer', 'seconds_ago', 'asked_while_you_spoke', 'speed_mps', 'scene_streaming'):
                    if d.get(k) is not None:
                        m[k] = d[k]
                if voice_bridge and voice_bridge.for_call(d.get('live_call')):
                    m['live_call'] = d['live_call']
                if d.get('style_wish') in ('tele', 'chalk', 'neon', 'blueprint', 'museum', 'field'):
                    m['style_wish'] = d['style_wish']
                if not live_input and (pinch or m['why'] == 'heard'):
                    # Carry the wearer's choice with the question. The watcher
                    # can serve both modes without restarting or changing model.
                    m['classic'] = True
                if live_input:
                    m['live'] = True
                    if streaming:
                        m['stream'] = True
                        m['so_far'] = partial
                        m['final'] = not partial
                        state['stream_seq'] = sequence or 0
                        if sequence:
                            m['stream_seq'] = sequence
                        if root:
                            m['continues'] = root
                            if not partial:
                                m['_pause_seq'] = state['seq']
                            if isinstance(d.get('opening_started'), str):
                                m['opening_started'] = d['opening_started'][:300]
                            m['prefer'] = takers.get(live[-1]) if live else None
                    for key in ('gaze', 'pointing_at', 'spoke_s', 'quiet_s', 'previous_voice_gap_s', 'reply_on_hold', 'while', 'of', 'speech_level', 'facing'):
                        if key in d:
                            m[key] = d[key]
                if m['why'] == 'view':
                    # Keep one unrequested picture in memory. It cannot
                    # supersede speech or leak into a subsequent question.
                    source = d.get('source')
                    if not isinstance(source, str) or source not in live or not meta[source].get('live'):
                        return self.js({'ignored': True})
                    state['fresh_view'] = (meta[source].get('continues', source), source, m, jpg)
                    cv.notify_all()
                    return self.js({'look': i, 'watching': True})
                with open(p, 'wb') as photo:
                    photo.write(jpg)
                meta[i] = m
                if send_media:
                    # Keep bytes out of look metadata, journal and public feed.
                    clips = state.setdefault('clips', {})
                    clips[i] = dict(audio=clip[-3:] if isinstance(clip, list) else [],
                                    frames=frames[:3] if isinstance(frames, list) else [],
                                    direct=bool(direct))
                    for old in list(clips)[:-4]:
                        clips.pop(old, None)
                with open(os.path.join(ROOT, 'looks', i + '.json'), 'w') as details:
                    json.dump(dict(m, pose=d.get('pose'), hand=d.get('hand'), cam=d.get('cam')), details)
                behind = d.get('behind') if isinstance(d.get('behind'), str) and d.get('behind') in live else None
                if m['why'] == 'peek':               # a picture a watcher asked for: it goes to that watcher, not into the queue
                    state.setdefault('peeks', {})[d.get('peek')] = i
                    cv.notify_all()
                    return self.js({'look': i, 'watching': True, 'stt': heard})
                if m['why'] != 'glance':
                    state.pop('fresh_view', None)
                    # A dip in the voice is taken as the end, and the same
                    # sentence may still go on. A pause proper closes it.
                    state['phrase'] = (root or i) if partial or d.get('dip') is True else None
                    state['ended'] = None if partial else (root or i)
                if root:
                    # Revisions contain the full text. A newer one takes the
                    # place of any unread version without cancelling live ink.
                    for old in list(looks):
                        if old in live and meta[old].get('continues', old) == root:
                            looks.remove(old)
                            live.remove(old)
                            dead.add(old)
                    live.append(i)
                elif m['why'] != 'glance' and behind:      # he pinched again while an answer was on its way or playing: that answer carries on, and this one waits its turn
                    m['behind'] = {'seconds_after': d.get('behind_s'), 'head_turned_deg': d.get('behind_turn_deg'), 'of': behind}
                    rep = d.get('replaces')
                    if isinstance(rep, str) and rep in live and rep != behind:      # an earlier pinch that was still waiting its turn: the newer one takes its place
                        live.remove(rep)
                        dead.add(rep)
                        if rep in looks:
                            looks.remove(rep)
                    live.append(i)
                elif m['why'] != 'glance':        # a new question replaces any older one
                    for old in [j for j in looks if meta[j].get('why') != 'glance']:
                        looks.remove(old)
                    dead.update(live)
                    live[:] = [i]
                looks.append(i)
                cv.notify_all()
                watching = awake()
            if not watching and m['why'] != 'glance' and not d.get('test'):
                ring('a look with nobody watching')
            log('look', look=i, why=m['why'], said=m.get('said'), bytes=len(jpg), continues=m.get('continues'), so_far=m.get('so_far'))
            return self.js({'look': i, 'watching': watching, 'stt': heard, 'spent_ms': int((time.time() - t_in) * 1000)})
        if u.path == '/draw':            # watcher: the answer to a look
            if not self.local():
                return self.send_error(403)
            try:
                d = json.loads(body)
                assert isinstance(d, dict)
            except Exception as e:
                return self.js({'error': 'not valid JSON: ' + str(e)[:200]}, 400)
            d = unlink(d)
            look = q.get('look') or d.get('look') or ''
            if look in hearing:
                return self.js({'superseded': True})
            if re.fullmatch(r'\d{4}-\d{4}', look) and look not in meta and not os.path.exists(os.path.join(ROOT, 'looks', look + '.jpg')):      # run 29: a skip sent to 1209-0009 when the look was 1208-0009 was taken without a word
                with cv:
                    recent = [i for i in list(meta)[-4:]]
                log('draw-refused', look=look, why='no such look')
                return self.js({'error': 'there is no look %s; it was not sent. Looks lately: %s' % (look, ', '.join(recent) or 'none')}, 404)
            owner = q.get('answer_to') or look
            if owner != look and (meta.get(look, {}).get('why') not in ('peek', 'view') or not meta.get(owner, {}).get('live')):
                return self.js({'error': 'Expected a measured peek for a live question'}, 400)
            if owner in dead and meta.get(owner, {}).get('live'):
                return self.js({'superseded': True})
            # A second voice must never queue behind the first. Let the browser
            # acknowledge the piece after placement, including individual film steps.
            call = live_call(owner)
            context = d.pop('voice_context', None)
            # The agent may start with a complete, editable scene. Only the
            # person at this machine can add to this small library of JSON art.
            if 'scene' in d:
                name = d.pop('scene')
                if not isinstance(name, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,47}', name):
                    return self.js({'error': 'Expected a scene name'}, 400)
                try:
                    with open(os.path.join(ROOT, 'tools', 'examples', name + '.json')) as f:
                        scene = json.load(f)
                    scene.pop('say', None)  # the watcher supplies the words, if any
                    d = {**scene, **d}
                except (OSError, ValueError, AttributeError, TypeError):
                    return self.js({'error': 'Cannot load that scene'}, 400)
            d['look'] = look
            if 'wait' in d and d.keys() <= {'look', 'wait', 'guest', 'more', 'keep'}:
                # A cue on its own leaves all current drawings and audio alone.
                d['wait_only'] = True
                d.setdefault('more', True)
            if 'offer' in d:                                  # nobody asked: a question Claude could answer, written by the thing for him to take up with a pinch
                of = re.sub(r'\s+', ' ', re.sub(r"[^a-z ….,'?!-]", '', str(d.get('offer') or '').lower().replace('...', '…'))).strip()[:44]
                if of and (meta.get(look) or {}).get('why') == 'glance':
                    d['offer'] = of
                    for k in ('say', 'steps', 'more'):
                        d.pop(k, None)
                    with cv:
                        offers.append({'t': time.time(), 'text': of, 'look': look})
                        del offers[:-12]
                else:
                    d.pop('offer')
            if 'note' in d:                                   # a waiting note in the watcher's own words: only what the pen can write
                nt = re.sub(r'\s+', ' ', re.sub(r"[^a-z ….,'?!-]", '', str(d.get('note') or '').lower().replace('...', '…'))).strip()[:30]
                if nt:
                    d['note'] = nt
                    if not (d.get('say') or d.get('items') or d.get('steps') or d.get('skip')):
                        d['more'] = True
                else:
                    d.pop('note')
            # A targeted edit should leave its neighbours alone. An explicit
            # keep:false or a whole-scene clear still replaces the scene.
            if d.get('act') or d.get('zoom') or (d.get('erase') and d['erase'] not in ('all', True)):
                d.setdefault('keep', True)
            if owner in meta and meta[owner].get('why') in ('heard', 'glance') and 'keep' not in d and not d.get('erase') and not d.get('items') and not any(isinstance(x, dict) and (x.get('items') or x.get('erase')) for x in (d.get('steps') or [])):
                d['keep'] = True                              # a spoken reply in conversation leaves up whatever is being talked about
            if 'wish' in d:                                   # a watcher's note to whoever builds the kit: a tool or a ready-made thing it wanted and did not have. Kept in wishes.jsonl and read after the session; nothing reaches the glasses
                try:
                    w = re.sub(r'\s+', ' ', str(d.pop('wish') or '')).strip()[:300]
                    if w:
                        with open(os.path.join(ROOT, 'wishes.jsonl'), 'a') as f:
                            f.write(json.dumps({'t': time.strftime('%Y-%m-%d %H:%M'), 'look': look, 'wish': w}) + '\n')
                except Exception as e:
                    log('wish-failed', why=str(e)[:200])
            raw = bool(q.get('raw')) or look not in meta      # tests write straight in the page's own unit
            size = (meta.get(look) or {}).get('size') or [1000, 563]
            asp = size[0] / float(size[1])
            zoom = (meta.get(look) or {}).get('zoom')
            zoom = dict(zoom, w=size[0]) if isinstance(zoom, dict) else None
            vmax = 1.0 if raw else ((zoom['rect'][1] + zoom['rect'][3]) / float(size[0]) if zoom else 1 / asp)
            try:
                CUR_LOOK[0] = look
                warnings = prepare(d, vmax)
            except Exception as e:
                warnings = []
                log('prepare-failed', why=str(e)[:200])
            try:                                 # a nudge, never a refusal: an answer of several things that all sit on one flat plane, said once for each look
                if not raw and look not in flat_told and is_flat(d):
                    flat_told.add(look)
                    warnings = list(warnings or []) + ['a thought, not a fault: everything in this piece sits flat on one plane. If the idea has travel, a real size or a structure, the kit\'s first section ("In the room") puts it in the room in metres: "local" paths, "at":"floor"/"ceiling"/"me", "off":[x,y,z], a model that travels, or a small model held close at "near". Leave it flat if flat is the point']
            except Exception as e:
                log('flat-check-failed', why=str(e)[:200])
            try:                                 # the same kind of nudge for colour, once for each look
                if not raw and look not in hue_told and one_colour(d):
                    hue_told.add(look)
                    warnings = list(warnings or []) + ['a thought, not a fault: this piece is all one colour. He was told on 7 Dec that it "wasn\'t using different colors enough": give the parts of a drawing clearly different hues (the hot part orange, the cold part blue, the second thing pink, a label in another), unless one colour is the point']
            except Exception as e:
                log('hue-check-failed', why=str(e)[:200])
            if not raw:
                try:
                    asked = d
                    d = to_page(d, asp, zoom)
                    d['look'] = look
                except Exception as e:
                    d = asked
                    log('convert-failed', why=str(e)[:200])
            if call:
                d['live_call'] = call.call
                d['live_owner'] = owner
                if isinstance(context, str):
                    d['voice_context'] = context[:500]
                for part in [d] + (d.get('steps') if isinstance(d.get('steps'), list) else []):
                    if isinstance(part, dict) and 'say' in part:
                        part['live_line'] = part.pop('say')
            say = d.get('say')
            with cv:
                state['seq'] += 1
                seq = state['seq']
            spoke = ([say] if isinstance(say, str) and say.strip() else []) + [x['say'] for x in (d.get('steps') or []) if isinstance(x, dict) and isinstance(x.get('say'), str)]
            note_spoken(spoke)
            if look in meta and spoke and not meta[look].get('test'):
                its0 = (d.get('items') if isinstance(d.get('items'), list) else []) + [it for x in (d.get('steps') or []) if isinstance(x, dict) for it in (x.get('items') or [])]
                journal_add(look, meta[look].get('why'), ' '.join(filter(None, [meta[look].get('said'), meta[look].get('said_after')])), [re.sub(r'\[[^\]]{1,40}\]\s*', '', q2) for q2 in spoke], d.get('style') if isinstance(d.get('style'), str) else None, list(dict.fromkeys(it.get('type') for it in its0 if isinstance(it, dict) and isinstance(it.get('type'), str))))
            if look in meta and spoke:
                with cv:
                    h = next((q for q in history if q['look'] == look), None)
                    if not h:
                        first = (d.get('items') or [None])[0] if isinstance(d.get('items'), list) and d.get('items') else ((d.get('steps') or [{}])[0].get('items') or [None])[0] if isinstance(d.get('steps'), list) and d.get('steps') and isinstance(d['steps'][0], dict) else None
                        h = {'look': look, 't': time.time(), 'said': meta[look].get('said'), 'lines': [], 'opened': (first.get('mark') or first.get('type')) if isinstance(first, dict) else None, 'drew': []}
                        history.append(h)
                        del history[:-6]
                        if not meta[look].get('test'):
                            its = (d.get('items') if isinstance(d.get('items'), list) else []) + [it for x in (d.get('steps') or []) if isinstance(x, dict) for it in (x.get('items') or [])]
                            told_add(re.sub(r'\[[^\]]{1,40}\]\s*', '', spoke[0]), d.get('style') if isinstance(d.get('style'), str) else None, list(dict.fromkeys(it.get('type') for it in its if isinstance(it, dict) and isinstance(it.get('type'), str))))
                    h['lines'] += [re.sub(r'\[[^\]]{1,40}\]\s*', '', q) for q in spoke]
                    for w8 in places(d):
                        h.setdefault('where', {})[w8] = h.get('where', {}).get(w8, 0) + 1
                    if isinstance(d.get('style'), str):
                        h['style'] = d['style']
                    for grp in [d.get('items')] + [x.get('items') for x in (d.get('steps') or []) if isinstance(x, dict)]:
                        for it in (grp if isinstance(grp, list) else []):
                            if isinstance(it, dict) and isinstance(it.get('type'), str) and it['type'] not in h['drew']:
                                h['drew'].append(it['type'])
                    h['t'] = time.time()
            vok = meta.get(look, {}).get('voice') is not False
            steps = d.get('steps') if isinstance(d.get('steps'), list) else []
            lines = [(i, x['say']) for i, x in enumerate(steps[:10]) if isinstance(x, dict) and isinstance(x.get('say'), str) and x['say'].strip()]
            if look in meta and spoke:
                meta[look]['parts_spoken'] = meta[look].get('parts_spoken', 0) + 1
            mw = d.pop('meanwhile', None)
            later = []       # whatever follows this piece to the glasses (its voice, a line for a pause) is begun only once the piece itself is in the feed: the page reads the feed by number, and a stock pause line, ready at once, used to get in ahead of the opening it belonged to, which the page then never saw
            if d.get('more') is True and look in meta and spoke and vok and meta[look].get('parts_spoken') == 1 and isinstance(mw, str) and mw.strip() and meta[look].get('why') != 'glance':      # run 30: only the watcher's own line now; he: "rather than making it programmatic, the agent should just have guidance to ... have a bit of filler stuff, or ... talk a sentence"
                later.append(threading.Thread(target=fill_line, args=(look, mw, bool(meta[look].get('test'))), daemon=True))
            if lines and vok:
                later.append(threading.Thread(target=speak_steps, args=(lines, 'f%d-%d' % (int(time.time()), seq), seq, bool(meta.get(look, {}).get('test')) or look not in meta), daemon=True))
            elif lines:
                d['caption'] = True
            if isinstance(say, str) and say.strip() and vok:
                d['voice_coming'] = True
                later.append(threading.Thread(target=speak_later, args=(say, 'a%d-%d' % (int(time.time()), seq), seq, bool(meta.get(look, {}).get('test')) or look not in meta), daemon=True))
            elif isinstance(say, str) and say.strip():
                d['caption'] = True       # his sound is off: the page shows the line as words
            d['seq'] = seq
            took = round(time.time() - meta[look]['t'], 1) if look in meta else None
            with cv:
                if meta.get(owner, {}).get('stream') or owner != look:
                    # The page waits on a phrase. Coordinates still belong
                    # to the specific camera frame used for this drawing.
                    if owner in dead:
                        return self.js({'superseded': True})
                    d['phrase'] = meta[owner].get('continues', owner)
                    d['so_far'] = meta[owner].get('so_far', False)
                feed.append(d)
                del feed[:-60]
                cv.notify_all()
            for th in later:
                th.start()
            log('draw', look=look, seq=seq, took_s=took, items=len(d.get('items') or []) + sum(len(x.get('items') or []) for x in steps if isinstance(x, dict)), steps=len(steps), say=say or ' / '.join(t for _, t in lines)[:400], skip=bool(d.get('skip')), who=takers.get(look), more=bool(d.get('more')) or None, keep=bool(d.get('keep')) or None, now=bool(d.get('now')) or None, note=d.get('note') if isinstance(d.get('note'), str) else None)
            base = os.path.join(ROOT, 'looks', look or 'free-%d' % seq)
            with open(base + '.draw.json', 'w') as latest:
                json.dump(d, latest)
            try:
                with open(base + '.draws.jsonl', 'a') as replay:
                    replay.write(json.dumps(d) + '\n')
            except Exception:
                pass
            if warnings:
                log('warnings', look=look, w=warnings)
            if look in meta and not d.get('more') and not (isinstance(d.get('note'), str) and not d.get('say') and not d.get('items') and not d.get('steps')):
                with cv:
                    state['finished'] = {'look': look, 't': time.time()}
            if d.get('now') is True and look in live:       # the watcher judged that he broke in on the answer being given: this one takes over
                with cv:
                    # Interrupt the old answer, never the rest of the
                    # sentence that is correcting it (possibly in flight).
                    phrase = meta[look].get('continues', look)
                    for j in [j for j in live if meta[j].get('continues', j) != phrase]:
                        live.remove(j)
                        dead.add(j)
                        if j in looks:
                            looks.remove(j)
            if d.get('skip') and look in live and (meta.get(look) or {}).get('behind'):
                with cv:
                    live.remove(look)
            # How long the wearer will be hearing something from here, so whoever
            # is answering can pace itself: a fact, given with every piece.
            talk = state.setdefault('talk', {})
            who_for = (meta.get(owner) or {}).get('continues', owner)
            until = max(talk.get(who_for, 0), time.time() + .6) + sum(est_secs(line) for line in spoke) if spoke else talk.get(who_for, 0)
            state['talk'] = {who_for: until}
            over = owner in dead
            with cv:
                added = state.setdefault('added', {}).pop(look, None)
                clearer = state.setdefault('clearer', {}).pop(look, None)
                mv = moved_since(owner) if d.get('more') is True else None
            if mv:
                log('moved', look=look, **mv)
            return self.js(dict({'ok': True, 'answered_after_s': took, 'new_looks_waiting': len(looks)}, **({'live_voice': call.context()} if call else {}), **({'warnings': warnings} if warnings else {}), **({'superseded': True} if over else {}), **({'he_added': added} if added else {}), **({'clearer_picture': clearer} if clearer else {}), **({'he_has_moved': mv} if mv else {}), **({'silence_in_s': max(0, round(until - time.time(), 1))} if d.get('more') is True and until else {})))
        if u.path == '/tutvoice':        # glasses: one of the tutorial's own spoken lines (showcase.json, "lines"), made once for each voice and kept
            try:
                b = json.loads(body or b'{}')
                text = (json.load(open(os.path.join(ROOT, 'showcase.json'))).get('lines') or {}).get(str(b.get('id')))
                if not text:
                    return self.js({'audio': None})
                test = bool(b.get('test'))
                with tut_lock:
                    got = page_line(text, test)
                return self.js({'audio': got, 'est': est_secs(text)})
            except Exception as e:
                log('tutvoice-failed', why=str(e)[:160])
                return self.js({'audio': None})
        if u.path == '/showcase':        # glasses: the tutorial asks for its pre-made examples (showcase.json), which play as a real answer would
            try:
                if time.time() - state.get('showcase_at', 0) < 8:
                    return self.js({'ok': False})
                state['showcase_at'] = time.time()
                d = json.load(open(os.path.join(ROOT, 'showcase.json')))
                test = bool(json.loads(body or b'{}').get('test'))
                with cv:
                    state['seq'] += 1
                    d.update(seq=state['seq'], showcase=True)
                    feed.append(d)
                    del feed[:-60]
                    cv.notify_all()
                lines = [(i, x['say']) for i, x in enumerate(d.get('steps') or []) if isinstance(x, dict) and x.get('say')]
                threading.Thread(target=show_voices, args=(lines, d['seq'], test), daemon=True).start()
                log('showcase', seq=d['seq'])
                return self.js({'ok': True})
            except Exception as e:
                log('showcase-failed', why=str(e)[:160])
                return self.js({'ok': False})
        if u.path == '/repic':           # glasses: the same view again, a moment later, with his hand out of the way (same frame, so positions mean the same)
            try:
                d = json.loads(body)
                look = d.get('look')
                jpeg = d.get('jpeg') or ''
                out = {'ok': False}
                if look in meta and isinstance(jpeg, str) and jpeg.startswith('data:image/jpeg;base64,') and re.fullmatch(r'[0-9]{4}-[0-9]{4}', str(look)):
                    raw = base64.b64decode(jpeg.split(',', 1)[1])
                    with cv:
                        queued = look in looks
                        if queued:                                      # no watcher has opened it: the clearer picture simply takes its place
                            open(os.path.join(ROOT, 'looks', look + '.jpg'), 'wb').write(raw)
                            meta[look].pop('hand_in_the_way', None)
                            out = {'ok': True, 'swapped': True}
                        elif look in live:
                            fn = os.path.join(ROOT, 'looks', look + '.clear.jpg')
                            open(fn, 'wb').write(raw)
                            state.setdefault('clearer', {})[look] = fn
                            out = {'ok': True, 'offered': True}
                    log('repic', look=look, **{k: v for k, v in out.items() if k != 'ok'})
                return self.js(out)
            except Exception as e:
                log('repic-failed', why=str(e)[:200])
                return self.js({'ok': False})
        if u.path == '/after':           # glasses: what he said just after letting go, or while this look was still being thought about
            try:
                d = json.loads(body)
                look = d.get('look')
                clip = d.get('audio')
                text = (d.get('said') or '') if d.get('test') else ''
                segs = [sg for sg in (clip if isinstance(clip, list) else [])[:4] if isinstance(sg, dict) and isinstance(sg.get('data'), str) and sg['data'].startswith('data:')]
                if segs and not d.get('test'):
                    during, before, gap, ok = hear_around(segs, True)
                    text = (before + ' ' + during).strip()
                text = strip_echo(text)[:400]
                to = None
                if text and look in meta:
                    with cv:
                        if look in looks:                                   # no watcher has it yet: it goes with the look
                            meta[look]['said_after'] = (meta[look].get('said_after', '') + ' ' + text).strip()
                            to = 'the look'
                        elif look in live:               # a watcher is already on it: it hears with its next reply
                            ad = state.setdefault('added', {})
                            ad[look] = (ad.get(look, '') + ' ' + text).strip()
                            to = 'the next reply'
                log('after', look=look, text=text[:200], to=to)
                return self.js({'ok': True, 'heard': bool(text), 'to': to})
            except Exception as e:
                log('after-failed', why=str(e)[:200])
                return self.js({'ok': False})
        if u.path == '/cloud':           # glasses: the measured depth points of a look, as seen in its picture; kept to check where the camera really sits
            try:
                d = json.loads(body)
                look = re.sub(r'[^0-9A-Za-z-]', '', str(d.get('look') or ''))[:20]
                if look and look in meta:
                    json.dump({'pts': d.get('pts'), 'cam': d.get('cam'), 'note': d.get('note')}, open(os.path.join(ROOT, 'looks', look + '.cloud.json'), 'w'))
            except Exception:
                pass
            return self.js({'ok': True})
        if u.path == '/cal':             # glasses: he has lined the camera up; keep it
            try:
                d = json.loads(body)

                def one(x):
                    return {'yaw': max(-9.0, min(9.0, float(x['yaw']))), 'pitch': max(-9.0, min(9.0, float(x['pitch']))), 'd': max(0.2, min(30.0, float(x['d'])))} if isinstance(x, dict) else None
                out = {'near': one(d.get('near')), 'far': one(d.get('far')), 'saved': time.strftime('%Y-%m-%d %H:%M')}
                fn = os.path.join(ROOT, 'cal.test.json' if q.get('test') else 'cal.json')
                lag = d.get('lag')                 # the camera's measured delay, seconds; kept from the last time if this post has none
                if not isinstance(lag, (int, float)):
                    try:
                        lag = json.load(open(fn)).get('lag')
                    except Exception:
                        lag = None
                if isinstance(lag, (int, float)) and 0 < lag < 0.5:
                    out['lag'] = round(float(lag), 3)
                if out['near']:
                    json.dump(out, open(os.path.join(ROOT, 'cal.test.json' if q.get('test') else 'cal.json'), 'w'))
                    log('line-up', **out)
            except Exception as e:
                log('line-up-failed', why=str(e)[:200])
            return self.js({'ok': True})
        if u.path == '/wake':            # glasses: nobody is watching; ring the bell on the Mac (a Claude session listening for it starts watchers)
            with cv:
                aw = awake()
            if not aw:
                ring('the start button')
            return self.js({'ok': True, 'watching': aw})
        if u.path == '/motion':          # glasses: every two seconds while an answer is coming, how far he has gone and turned since that look, and how he is moving
            try:
                b = json.loads(body or b'{}')
                if isinstance(b.get('look'), str):
                    with cv:
                        state['motion'] = dict({k: b[k] for k in ('look', 'moved_m', 'turned_deg', 'how', 'speed_mps', 'scene_streaming', 'travel_mps') if b.get(k) is not None}, t=time.time())
            except Exception:
                pass
            return self.js({'ok': True})
        if u.path == '/talk':            # glasses: a piece of sound that held talk, while they are in use
            try:
                d = json.loads(body)
                a = d.get('audio')
                if isinstance(a, str) and a.startswith('data:') and not d.get('test'):
                    now = time.time()
                    threading.Thread(target=talk_take, args=(a, now - float(d.get('ago0') or 10), now - float(d.get('ago1') or 0)), daemon=True).start()
                return self.js({'ok': True})
            except Exception:
                return self.js({'ok': False})
        if u.path == '/moment':
            try:
                reply = json.loads(body)
                mid = reply.pop('id')
                with cv:
                    pending = state.get('moments', {})
                    if mid not in pending or pending[mid] is not None:
                        return self.js({'ok': False})
                    # Never accept paths or commands from the camera.
                    types = dict(audio=list, frames=list, ended_ago=(int, float), movie=str, why=str)
                    pending[mid] = {k: reply[k] for k, typ in types.items() if isinstance(reply.get(k), typ)}
                    cv.notify_all()
                return self.js({'ok': True})
            except (ValueError, TypeError, KeyError, AttributeError):
                return self.js({'ok': False})
        if u.path == '/heard':           # glasses: the sound a watcher asked for
            try:
                d = json.loads(body)
                with cv:
                    state.setdefault('heard', {})[d.get('id')] = d
                    cv.notify_all()
                return self.js({'ok': True})
            except Exception:
                return self.js({'ok': False})
        if u.path == '/voice':           # glasses: which of the offered voices to speak in
            try:
                v = VOICES.get(str(json.loads(body).get('voice') or ''))
                if v:
                    state['voice'] = v
                    log('voice-chosen', voice=v)
                return self.js({'ok': bool(v)})
            except Exception:
                return self.js({'ok': False})
        if u.path == '/cancel':          # glasses: he took the look back
            with cv:
                i = q.get('look')
                hearing.pop(i, None)
                cancelled = {i}
                if i and meta.get(i, {}).get('stream'):
                    root = meta[i].get('continues', i)
                    cancelled.update(k for k in live if meta[k].get('continues', k) == root)
                    if state.get('phrase') == root:
                        state.pop('phrase', None)
                for k in cancelled:
                    if k in looks:
                        looks.remove(k)
                    if k in live:
                        live.remove(k)
                        dead.add(k)
            return self.js({'ok': True})
        if u.path == '/crumb':           # the page says how far it got; the last line before a crash shows where it died
            with open(os.path.join(ROOT, 'crumbs.log'), 'a') as f:
                f.write('%s %s | %s\n' % (time.strftime('%H:%M:%S'), body[:600].decode('utf8', 'replace'), (self.headers.get('User-Agent') or '')[-60:]))
            return self.js({'ok': True})
        if u.path == '/report':          # the camera test page
            try:
                d = json.loads(body)
            except Exception:
                return self.send_error(400)
            with open(os.path.join(ROOT, 'report.log'), 'a') as f:
                f.write(json.dumps({'t': time.strftime('%Y-%m-%d %H:%M:%S'), 'ua': self.headers.get('User-Agent'), 'd': d}) + '\n')
            return self.js({'ok': True})
        self.send_error(404)


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8822
    for folder in ('looks', 'audio'):  # an unpacked copy has no recordings yet
        os.makedirs(os.path.join(ROOT, folder), exist_ok=True)
    for f in os.listdir(os.path.join(ROOT, 'looks')):      # pictures are copied for each watcher as it takes them; yesterday's copies are of no use to anyone
        if re.fullmatch(r'moment-[a-z0-9_]{8}', f):
            # Only expire the reader's own scratch files. Leave saved extras alone.
            tmp = os.path.join(ROOT, 'looks', f)
            try:
                if not os.path.islink(tmp) and time.time() - os.path.getmtime(tmp) > 3600:
                    for name in os.listdir(tmp):
                        if re.fullmatch(r'(recent-\d+|frame-\d+)\.jpg|camera\.(webm|mp4)|sound\.wav', name):
                            os.remove(os.path.join(tmp, name))
                    os.rmdir(tmp)
            except OSError:
                pass
        if f.startswith('w-') and time.time() - os.path.getmtime(os.path.join(ROOT, 'looks', f)) > 3600:
            try:
                os.remove(os.path.join(ROOT, 'looks', f))
            except OSError:
                pass
    if port == 8822:                                        # the live server only: is the voice there, and are the tutorial's lines made?
        threading.Thread(target=lambda: (voice_probe(), voice_state.get('fault') or prewarm()), daemon=True).start()
    srv = LocalServer(('127.0.0.1', port), H)
    srv.daemon_threads = True
    srv.serve_forever()
