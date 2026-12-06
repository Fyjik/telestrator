"""The fallback voice: a neural voice that runs on the Mac itself (Kokoro), for when ElevenLabs cannot be used
(credits spent, key capped, no network). Far more natural than the Mac's own `say`, and costs nothing.

Run by the environment in voice/venv, never by the server's own Python:
    voice/venv/bin/python tools/localvoice.py --serve     one JSON request per line on stdin: {"text": ..., "out": "/abs/path.wav"}
                                                           one JSON reply per line on stdout: {"ok": true, "secs": 2.1} or {"ok": false, "why": ...}
    voice/venv/bin/python tools/localvoice.py "words" out.wav

Setup (once): python3 -m venv voice/venv && voice/venv/bin/pip install kokoro-onnx soundfile, and the two model files
(kokoro-v1.0.onnx, voices-v1.0.bin, from the kokoro-onnx project's releases) in voice/model/.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, 'voice', 'model')
VOICE = os.environ.get('TELE_LOCAL_VOICE', 'am_puck')      # a young, easy American voice


def load():
    from kokoro_onnx import Kokoro
    return Kokoro(os.path.join(MODEL, 'kokoro-v1.0.onnx'), os.path.join(MODEL, 'voices-v1.0.bin'))


def render(k, text, out):
    import soundfile as sf
    text = re.sub(r'\s{2,}', ' ', re.sub(r'\[[^\]]{1,40}\]', '', text)).strip()[:1200]      # delivery tags like [warmly] are not for this voice
    samples, rate = k.create(text, voice=VOICE, speed=1.0, lang='en-us')
    sf.write(out, samples, rate)
    return len(samples) / rate


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--serve':
        k = load()
        sys.stdout.write(json.dumps({'ready': True}) + '\n')
        sys.stdout.flush()
        for line in sys.stdin:
            try:
                q = json.loads(line)
                secs = render(k, str(q['text']), str(q['out']))
                r = {'ok': True, 'secs': round(secs, 2)}
            except Exception as e:
                r = {'ok': False, 'why': str(e)[:200]}
            sys.stdout.write(json.dumps(r) + '\n')
            sys.stdout.flush()
        return
    k = load()
    print(round(render(k, sys.argv[1], sys.argv[2]), 2))


if __name__ == '__main__':
    main()
