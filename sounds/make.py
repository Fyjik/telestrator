# sounds/make.py - the telestrator's own music, composed here note by note and played through a soundfont.
# Run with a Python that has numpy, scipy and soundfile, beside the film kit it borrows its synth and room from:
#   ../middle-aged-earth/.venv/bin/python sounds/make.py
# Writes sounds/*.mp3: boot, tutorial (a quiet loop), thirty-nine atmospheres (a-NAME: sparse, quiet loops that play by default while it wakes and thinks), thirteen musical loops
# (w-NAME: fuller, for when music is asked for), fifty-seven short motifs a watcher can call by name (m-NAME), and one-note samples of thirty-two instruments (i-NAME-MIDI.mp3)
# from which the page plays any tune a watcher writes. Arguments choose what to render: boot tutorial motifs samples beds atmos, or single pieces by name (m-warm w-loom a-bowl s-tuba).
import os, sys, math, subprocess, numpy as np, scipy.signal as sg, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.join(HERE, '..', '..', 'andre-china', 'audio', 'lib'); sys.path.insert(0, KIT)
import sfsynth, room, master as mastering
SR = 48000
font = sfsynth.SF(os.path.join(HERE, '..', '..', 'middle-aged-earth', 'audio', 'sf', 'generaluser', 'GeneralUser-GS.sf2'))
FF = '/opt/homebrew/bin/ffmpeg'
PROG = {'piano': 0, 'harpsichord': 6, 'celesta': 8, 'glock': 9, 'musicbox': 10, 'vibes': 11, 'marimba': 12, 'xylo': 13, 'guitar': 24, 'cello': 42, 'pizz': 45, 'harp': 46, 'strings': 48, 'clarinet': 71, 'flute': 73, 'pad': 89, 'kalimba': 108, 'steel': 25, 'newage': 88, 'space': 91, 'bowed': 92, 'halo': 94, 'crystal': 98, 'atmos': 99, 'echoes': 102,
        'epiano': 4, 'bells': 14, 'dulcimer': 15, 'accordion': 21, 'harmonica': 22, 'bass': 32, 'timpani': 47, 'choir': 52, 'voice': 53, 'tuba': 58, 'trumpet': 59, 'horn': 60, 'oboe': 68, 'bassoon': 70, 'panflute': 75, 'bottle': 76, 'shaku': 77, 'whistle': 78, 'ocarina': 79, 'sweep': 95, 'bright': 100, 'sitar': 104, 'banjo': 105, 'koto': 107, 'steeldrum': 114, 'woodblock': 115, 'taiko': 116}
LONG = {'strings', 'pad', 'cello', 'flute', 'clarinet', 'newage', 'space', 'bowed', 'halo', 'atmos', 'accordion', 'harmonica', 'choir', 'voice', 'tuba', 'trumpet', 'horn', 'oboe', 'bassoon', 'panflute', 'bottle', 'shaku', 'whistle', 'ocarina', 'sweep', 'bright'}
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def m(name):
    if isinstance(name, (int, float)): return name
    pc = NOTE[name[0]]; i = 1
    while name[i] in '#b': pc += 1 if name[i] == '#' else -1; i += 1
    return 12 * (int(name[i:]) + 1) + pc

class Mix:
    def __init__(self, dur, seed=7):
        self.N = int(dur * SR); self.dry = np.zeros((self.N, 2), np.float32); self.wet = np.zeros((self.N, 2), np.float32); self.tex = np.zeros((self.N, 2), np.float32); self.rng = np.random.default_rng(seed)
    def note(self, inst, t, dur, pitch, vel=64, db=0.0, pan=0.0, send=0.3, tail=None):
        long = inst in LONG; x = font.note(0, PROG[inst], m(pitch), max(dur, 0.04), int(vel), tail if tail is not None else (0.6 if long else 1.6)).mean(1)
        i0 = int((t + self.rng.normal(0, 0.004)) * SR)
        if i0 < 0 or i0 >= self.N: return
        n = min(len(x), self.N - i0); a = (pan + 1) * math.pi / 4; g = 10 ** (db / 20); st = np.stack([x[:n] * math.cos(a), x[:n] * math.sin(a)], 1) * g
        self.dry[i0:i0 + n] += st; self.wet[i0:i0 + n] += st * send
    def raw(self, x, t, db=0.0, pan=0.0, send=0.5):   # a sound made here rather than played from the soundfont (a bowl, a ping, a whale, a wave): peak 1 in, set beside the soundfont's notes; mono is panned, stereo kept
        i0 = int(t * SR)
        if i0 < 0 or i0 >= self.N: return
        n = min(len(x), self.N - i0); g = 0.03 * 10 ** (db / 20); a = (pan + 1) * math.pi / 4; st = (x[:n] if x.ndim == 2 else np.stack([x[:n] * math.cos(a), x[:n] * math.sin(a)], 1)).astype(np.float32) * g
        if n < len(x): k = min(n, SR); st[-k:] *= np.linspace(1, 0, k)[:, None]
        self.dry[i0:i0 + n] += st; self.wet[i0:i0 + n] += st * send
    def floor(self, x, rms_db):    # a continuous texture under an atmosphere (wind, rain, a stream), stereo and as long as the mix: set to an absolute level, and faded over five seconds at each end so that the fold in out_loop crossfades it into itself
        x = x[:self.N].astype(np.float32); n = int(5.0 * SR); x = x / (float(np.sqrt((x ** 2).mean())) or 1) * 10 ** (rms_db / 20); f = np.sin(np.linspace(0, math.pi / 2, n))[:, None].astype(np.float32); x[:n] *= f; x[-n:] *= f[::-1]; self.tex[:len(x)] += x
    def event(self, x, t, peak_db):   # a passing texture (a wave, crickets) at an absolute level
        i0 = int(t * SR); n = min(len(x), self.N - i0)
        if n > 0: self.tex[i0:i0 + n] += (x[:n] / (np.abs(x).max() or 1) * 10 ** (peak_db / 20)).astype(np.float32)
    def line(self, inst, t0, beat, toks, vel=64, **kw):
        t = t0
        for tok in toks.split():
            if tok == '|': continue
            nm, _, b = tok.partition(':'); b = float(b) if b else 1.0
            if nm != 'r':
                for one in nm.split('+'): self.note(inst, t, b * beat * 0.95, one, vel, **kw)
            t += b * beat
        return t
    def out(self, name, target=-20.0, fade=0.25, mono=False, rate='96k'):
        h = room.ir('hall'); w = np.stack([sg.fftconvolve(self.wet[:, 0], h[:, 0])[:self.N], sg.fftconvolve(self.wet[:, 1], h[:, 1])[:self.N]], 1); x = self.dry + w * 0.9
        n = int(fade * SR); x[-n:] *= np.linspace(1, 0, n)[:, None] ** 2
        x, _ = mastering.master(x, SR, target=target, ceiling_db=-2.0, comp=False, log=lambda *a, **k: None)
        wav = os.path.join(HERE, name + '.wav'); sf.write(wav, x, SR, subtype='PCM_16')
        subprocess.run([FF, '-loglevel', 'error', '-y', '-i', wav] + (['-ac', '1'] if mono else []) + ['-codec:a', 'libmp3lame', '-b:a', rate, os.path.join(HERE, name + '.mp3')], check=True); os.remove(wav); print('wrote', name)

# ---- the theme: four notes climbing, and their answer coming down to rest. Everything else is made from it.
def boot():      # the glasses wake: a breath of strings, the harp steps up, the celesta finishes the climb
    M = Mix(4.2); M.note('pad', 0.0, 3.2, 'D3', 38, db=-9, send=0.5); M.note('strings', 0.05, 3.0, 'A3', 34, db=-12, send=0.5)
    for i, p in enumerate(['D4', 'A4', 'D5']): M.note('harp', 0.15 + i * 0.2, 1.2, p, 62 + i * 4, db=-4, pan=-0.2, send=0.35)
    for i, p in enumerate(['F#5', 'A5', 'D6']): M.note('celesta', 0.82 + i * 0.22, 1.6, p, 66 + i * 5, db=-3, pan=0.2, send=0.45)
    M.note('glock', 1.5, 1.4, 'A6', 44, db=-12, pan=0.3, send=0.55); M.out('boot', target=-19.0, fade=0.8)

def tutorial():  # sixteen bars at eighty to the minute: a kalimba walking over four slow chords, the theme on the celesta every other phrase; it ends where it began, so it loops
    beat = 0.75; bar = 4 * beat; M = Mix(16 * bar + 0.02, seed=11)
    chords = [('D3', 'A3', 'F#4', ['D4', 'A4', 'F#4', 'A4', 'D5', 'A4', 'F#4', 'A4']), ('B2', 'F#3', 'D4', ['B3', 'F#4', 'D4', 'F#4', 'B4', 'F#4', 'D4', 'F#4']),
              ('G2', 'D3', 'B3', ['G3', 'D4', 'B3', 'D4', 'G4', 'D4', 'B3', 'D4']), ('A2', 'E3', 'C#4', ['A3', 'E4', 'C#4', 'E4', 'A4', 'E4', 'C#4', 'E4'])]
    for b in range(16):
        r, f, t3, pat = chords[(b // 2) % 4]; t = b * bar
        if b % 2 == 0:
            for p, v in ((r, 40), (f, 36), (t3, 34)): M.note('pad', t, 2 * bar * 0.98, p, v, db=-13, send=0.5)
            M.note('harp', t, 2.0, r, 52, db=-9, pan=-0.3, send=0.35)
        for k, p in enumerate(pat):
            if (b in (0, 1) and k % 2) or (k == 7 and b % 4 == 3): continue                      # it starts sparse and leaves a breath at the end of each phrase
            M.note('kalimba', t + k * beat / 2, 0.5, p, 46 + (8 if k % 4 == 0 else 0), db=-10, pan=0.15, send=0.3)
    for b, toks in ((2, 'A4 D5 F#5 A5:2 r:3'), (3, 'B5 A5 F#5 E5:2 r:3'), (6, 'D5 F#5 A5 B5:2 r:3'), (7, 'A5 F#5 E5 D5:3 r:2'), (10, 'A4 D5 F#5 A5:2 r:3'), (11, 'D6 B5 A5 F#5:2 r:3'), (14, 'D5 F#5 A5 B5:2 r:3'), (15, 'A5 F#5 E5:2 D5:3 r')):
        M.line('celesta', b * bar, beat / 2, toks, vel=54, db=-8, pan=0.3, send=0.45)
    M.out('tutorial', target=-24.0, fade=0.05, rate='112k')

MOTIFS = {}
def motif(name, dur):
    def deco(fn): MOTIFS[name] = (fn, dur); return fn
    return deco
@motif('wonder', 3.0)       # the theme run up quickly on the harp, finished high on the celesta
def _(M):
    for i, p in enumerate(['D4', 'F#4', 'A4', 'D5', 'F#5']): M.note('harp', i * 0.085, 1.4, p, 58 + i * 4, db=-4, pan=-0.2)
    M.note('celesta', 0.48, 1.6, 'A5', 70, db=-3, pan=0.25, send=0.45); M.note('celesta', 0.66, 1.8, 'D6', 74, db=-3, pan=0.25, send=0.45)
@motif('reveal', 2.4)       # here it is: two steps on the marimba and a bright top note
def _(M):
    M.note('marimba', 0.0, 0.5, 'G4', 70, db=-3); M.note('marimba', 0.16, 0.5, 'B4', 74, db=-3); M.note('marimba', 0.34, 1.0, 'D5', 82, db=-2); M.note('glock', 0.36, 1.4, 'D6', 60, db=-8, pan=0.3, send=0.5); M.note('pizz', 0.34, 0.5, 'G2', 70, db=-6)
@motif('past', 3.6)         # long ago: the theme turned minor on a harpsichord, a music box echoing its end
def _(M):
    M.line('harpsichord', 0.0, 0.26, 'D5 F5 A5 G5 F5:2 E5 D5:3', vel=62, db=-6, pan=-0.15); M.line('musicbox', 1.5, 0.26, 'A5 F5 D5:3', vel=52, db=-9, pan=0.3, send=0.5); M.note('cello', 0.0, 2.4, 'D3', 44, db=-12)
@motif('suspense', 3.4)     # something is about to turn: three low plucks and a held breath
def _(M):
    for i, p in enumerate(['D3', 'D3', 'Eb3']): M.note('pizz', i * 0.42, 0.4, p, 72 - i * 4, db=-3)
    M.note('strings', 1.2, 1.7, 'C#4', 36, db=-11, send=0.5); M.note('strings', 1.2, 1.7, 'G4', 32, db=-13, send=0.5)
@motif('playful', 2.4)      # a skip and a hop
def _(M):
    M.line('xylo', 0.0, 0.13, 'C5 E5 G5 r E5 G5 C6:3', vel=70, db=-5, pan=0.2); M.note('pizz', 0.0, 0.3, 'C3', 70, db=-5); M.note('pizz', 0.39, 0.3, 'G3', 66, db=-5); M.note('pizz', 0.78, 0.4, 'C4', 70, db=-5)
@motif('calm', 4.6)         # it settles: one piano note over a warm chord
def _(M):
    for p, v in (('D3', 40), ('A3', 36), ('F#4', 34)): M.note('pad', 0.0, 3.6, p, v, db=-10, send=0.5)
    M.note('piano', 0.25, 2.4, 'A4', 58, db=-5, send=0.4); M.note('piano', 1.5, 2.0, 'D5', 50, db=-7, send=0.45)
@motif('yes', 1.6)          # that's it: two bright notes
def _(M):
    M.note('kalimba', 0.0, 0.5, 'A5', 76, db=-3); M.note('kalimba', 0.13, 0.9, 'D6', 84, db=-2); M.note('celesta', 0.13, 1.0, 'D6', 50, db=-10, pan=0.3, send=0.5)
@motif('done', 3.6)         # the theme's answer, coming home
def _(M):
    M.line('celesta', 0.0, 0.2, 'B5 A5 F#5 E5 D5:4', vel=66, db=-4, pan=0.25, send=0.45)
    for i, p in enumerate(['D3', 'A3', 'D4', 'F#4']): M.note('harp', 0.8 + i * 0.07, 2.0, p, 58, db=-5, pan=-0.2)
    M.note('pad', 0.8, 2.4, 'D3', 36, db=-12, send=0.5)
@motif('sad', 3.6)          # a small falling sigh
def _(M):
    M.line('piano', 0.0, 0.42, 'A4 G4 F4:2 D4:3', vel=52, db=-5, send=0.45); M.note('cello', 0.0, 3.0, 'D3', 40, db=-11, send=0.45)
@motif('grand', 3.4)        # something large: low strings opening to a fifth, a bell on top
def _(M):
    for p, v, t in (('D2', 60, 0), ('A2', 56, 0.05), ('D3', 54, 0.1), ('A3', 50, 0.5), ('F#4', 46, 0.9)): M.note('strings', t, 2.6 - t, p, v, db=-7, send=0.5)
    M.note('glock', 0.95, 1.6, 'D6', 56, db=-9, pan=0.3, send=0.55)

# ---- twelve more motifs (5 Dec 2026), each with its own instrument, register and gait, all still in the theme's key
@motif('curious', 3.2)      # a question: a flute turns on three notes, then tilts up to one that does not resolve, a vibraphone left hanging under it
def _(M):
    M.line('flute', 0.0, 0.2, 'A4 B4 A4:1.5 r:0.5 E5:5', vel=54, db=-6, pan=0.15, send=0.45)
    M.note('vibes', 0.8, 1.8, 'G3', 44, db=-9, pan=-0.25, send=0.45, tail=1.6); M.note('vibes', 0.86, 1.8, 'D4', 42, db=-9, pan=-0.1, send=0.45, tail=1.6)
@motif('eureka', 2.4)       # the penny drops: a high ping falls a fifth, and a bright piano chord is rolled up under it
def _(M):
    M.note('glock', 0.0, 0.4, 'A6', 62, db=-7, pan=0.3, send=0.45); M.note('glock', 0.13, 0.9, 'D6', 68, db=-7, pan=0.3, send=0.45)
    for i, p in enumerate(['D4', 'A4', 'D5', 'F#5', 'A5']): M.note('piano', 0.3 + i * 0.035, 1.4, p, 66 + i * 4, db=-4, pan=-0.2 + 0.1 * i, send=0.35)
@motif('tiny', 2.6)         # very small things: a celesta on tiptoe at the top of its range, one pin-prick of a bell to finish
def _(M):
    for t, p, v in ((0.0, 'F#6', 50), (0.14, 'A6', 46), (0.28, 'F#6', 44), (0.5, 'B6', 50), (0.64, 'A6', 44), (0.92, 'D7', 48)): M.note('celesta', t, 0.5, p, v, db=-5, pan=0.2, send=0.4, tail=0.9)
    M.note('glock', 1.2, 0.8, 'A7', 36, db=-13, pan=0.35, send=0.55)
@motif('vast', 5.0)         # great size: a low note, then fifths stacked slowly upward with nothing between them and the very high one
def _(M):
    M.note('pad', 0.0, 4.3, 'D2', 44, db=-7, send=0.5); M.note('cello', 0.1, 4.0, 'D3', 46, db=-8, pan=-0.15, send=0.5); M.note('cello', 0.9, 3.3, 'A3', 42, db=-9, pan=0.1, send=0.5)
    M.note('strings', 1.7, 2.6, 'E4', 36, db=-11, send=0.55); M.note('strings', 2.4, 2.0, 'A5', 30, db=-14, pan=0.2, send=0.65); M.note('strings', 2.4, 2.0, 'E6', 26, db=-17, pan=-0.2, send=0.65)
@motif('machine', 3.0)      # clockwork: a marimba ticking strictly between two notes, a kalimba cog catching every fourth, a last clunk
def _(M):
    for k in range(12): M.note('marimba', k * 0.15, 0.2, 'D4' if k % 2 == 0 else ('E3' if k == 7 else 'A3'), 60 + (10 if k % 4 == 0 else 0), db=-4, pan=-0.2 if k % 2 == 0 else 0.2, send=0.25)
    for k, p in ((2, 'A5'), (6, 'A5'), (10, 'B5')): M.note('kalimba', k * 0.15, 0.2, p, 52, db=-9, pan=0.35, send=0.35)
    M.note('marimba', 1.8, 0.6, 'D3', 70, db=-4, send=0.3); M.note('pizz', 1.8, 0.4, 'D2', 66, db=-6, send=0.25)
@motif('flowing', 3.8)      # water or air moving: a harp rippling up and back and up again, further the second time
def _(M):
    wave = ['G3', 'D4', 'A4', 'B4', 'D5', 'F#5', 'D5', 'B4', 'A4', 'D4', 'G3', 'D4', 'A4', 'B4', 'D5', 'F#5', 'A5', 'B5']
    for i, p in enumerate(wave): M.note('harp', i * 0.105, 1.5 if i < 17 else 2.0, p, int(50 + 12 * math.sin(i / 17 * math.pi * 3) ** 2), db=-5, pan=-0.4 + 0.8 * i / 17, send=0.4)
    M.note('pad', 0.0, 2.8, 'G2', 34, db=-13, send=0.5); M.note('pad', 0.0, 2.8, 'D3', 30, db=-14, send=0.5)
@motif('warm', 4.2)         # hearth: a nylon guitar strums one major chord open and sings three notes over it, home again
def _(M):
    for i, p in enumerate(['D3', 'A3', 'D4', 'F#4']): M.note('guitar', i * 0.1, 2.0, p, 56 - i * 2, db=-4, pan=-0.15, send=0.3)
    for t, p, v in ((0.8, 'A4', 58), (1.22, 'B4', 54), (1.64, 'A4', 52), (2.2, 'F#4', 56)): M.note('guitar', t, 1.6, p, v, db=-4, pan=0.1, send=0.35)
    M.note('guitar', 2.2, 1.8, 'D3', 46, db=-8, pan=-0.15, send=0.3); M.note('guitar', 2.26, 1.8, 'A3', 42, db=-9, pan=-0.1, send=0.3); M.note('pad', 0.0, 3.4, 'D3', 30, db=-15, send=0.5)
@motif('cold', 4.4)         # ice: two bare fifths on the vibraphone, far apart, a single celesta note high over each
def _(M):
    for t, lo, hi, top, v in ((0.0, 'B4', 'F#5', 'F#6', 50), (1.7, 'E4', 'B4', 'B6', 44)):
        M.note('vibes', t, 2.2, lo, v, db=-5, pan=-0.3, send=0.6, tail=2.0); M.note('vibes', t + 0.03, 2.2, hi, v - 2, db=-5, pan=0.1, send=0.6, tail=2.0); M.note('celesta', t + 0.75, 1.2, top, v - 8, db=-8, pan=0.4, send=0.65)
@motif('growing', 4.6)      # rising: a cello climbs the scale step by step, strings join a sixth above, and it opens into a wide chord with a flute at the top
def _(M):
    ts = [0.0, 0.28, 0.56, 0.84, 1.13, 1.43, 1.75, 2.12]; lo = ['D3', 'E3', 'F#3', 'G3', 'A3', 'B3', 'C#4', 'D4']; hi = [None, None, 'D4', 'E4', 'F#4', 'G4', 'A4', None]
    for i, t in enumerate(ts[:7]):
        M.note('cello', t, ts[i + 1] - t, lo[i], 50 + i * 2, db=-2, pan=-0.15, send=0.4, tail=0.35)
        if hi[i]: M.note('strings', t, ts[i + 1] - t, hi[i], 38 + i * 2, db=-6, pan=0.15, send=0.45, tail=0.35)
    for inst, p, v, db in (('pad', 'D2', 42, -12), ('cello', 'D3', 46, -12), ('cello', 'D4', 52, -9), ('strings', 'A4', 44, -12), ('strings', 'F#5', 40, -13), ('flute', 'D6', 40, -15)): M.note(inst, ts[7], 1.8, p, v, db=db, send=0.5)
@motif('falling', 2.8)      # something drops: a kalimba tumbling down faster and faster, landing on a low pluck that bounces once
def _(M):
    for t, p in zip((0.0, 0.2, 0.37, 0.52, 0.65, 0.76, 0.86, 0.95, 1.03), ('D6', 'B5', 'A5', 'F#5', 'E5', 'D5', 'B4', 'A4', 'F#4')): M.note('kalimba', t, 0.4, p, 66 - int(t * 10), db=-4, pan=0.3 - t * 0.3, send=0.35)
    M.note('pizz', 1.13, 0.6, 'D2', 78, db=-2, send=0.3); M.note('marimba', 1.13, 0.5, 'D3', 56, db=-7, send=0.3); M.note('pizz', 1.42, 0.4, 'D2', 44, db=-8, send=0.3)
@motif('journey', 4.2)      # a route: a plucked bass walking left, right, left, right, a piano tune striding over it and still going when it stops
def _(M):
    for k, p in enumerate(['D3', 'A3', 'D3', 'A3', 'E3', 'B3', 'E3', 'A3', 'A2']): M.note('pizz', k * 0.32, 0.3, p, 62 if k % 2 == 0 else 52, db=-5, pan=-0.2 if k % 2 == 0 else 0.0, send=0.25)
    M.line('piano', 0.32, 0.32, 'A4:1.5 B4:0.5 D5 E5:1.5 D5:0.5 E5:4', vel=58, db=-5, pan=0.15, send=0.35)
@motif('mischief', 3.2)     # a sly surprise: a clarinet tiptoes down with a flick before each step, waits, then slips in a note from outside the key and winks
def _(M):
    for t, g, p in ((0.0, 'G#4', 'A4'), (0.3, None, 'F#4'), (0.6, 'D#4', 'E4'), (0.9, None, 'D4')):
        if g: M.note('clarinet', t - 0.06, 0.05, g, 52, db=-8, pan=0.1, send=0.3, tail=0.08)
        M.note('clarinet', t, 0.13, p, 62, db=-5, pan=0.1, send=0.3, tail=0.15)
    M.note('pizz', 0.0, 0.3, 'D3', 58, db=-7, pan=-0.2); M.note('pizz', 0.6, 0.3, 'A2', 54, db=-7, pan=-0.2)
    M.note('clarinet', 1.5, 0.34, 'Bb3', 56, db=-5, pan=0.1, send=0.35, tail=0.15); M.note('clarinet', 1.88, 0.5, 'A3', 52, db=-6, pan=0.1, send=0.35, tail=0.4)
    M.note('pizz', 2.3, 0.4, 'D3', 60, db=-6, pan=-0.2); M.note('xylo', 2.3, 0.4, 'D6', 46, db=-11, pan=0.35, send=0.45)

# ---- fourteen more (6 Dec 2026), for what the drawing tools now show: things poured, fizzing, sketched out, fluttering, drifting down, breaking as weather, in step, going round, bouncing, conjured, ticking by, meeting, racing, unsteady
@motif('trickle', 3.4)      # something poured: a marimba running down in quickening drops, pooling on two low harp notes
def _(M):
    t = 0.0
    for i, p in enumerate(['A5', 'F#5', 'E5', 'D5', 'B4', 'A4', 'F#4', 'E4', 'D4', 'B3', 'A3']): M.note('marimba', t, 0.3, p, 62 - i * 2, db=-5, pan=0.3 - 0.05 * i, send=0.35); t += 0.17 - i * 0.008
    M.note('harp', t + 0.05, 1.6, 'D3', 56, db=-5, pan=-0.2, send=0.45); M.note('harp', t + 0.22, 1.5, 'A3', 48, db=-7, pan=-0.1, send=0.45); M.note('vibes', t + 0.4, 1.2, 'F#4', 36, db=-11, pan=0.2, send=0.55, tail=1.2)
@motif('bubbly', 2.8)       # fizz: glockenspiel and celesta pops rising in no order, quicker toward the top, one last ping
def _(M):
    seq = [(0.0, 'D5'), (0.16, 'A5'), (0.27, 'F#5'), (0.42, 'B5'), (0.5, 'E6'), (0.62, 'A5'), (0.7, 'D6'), (0.8, 'F#6'), (0.88, 'B6'), (0.95, 'A6'), (1.03, 'D7')]
    for i, (t, p) in enumerate(seq): M.note('glock' if i % 3 == 1 else 'celesta', t, 0.25, p, 48 + (i * 7) % 16, db=-6, pan=-0.4 + 0.8 * ((i * 5) % 7) / 6, send=0.4, tail=0.6)
    M.note('glock', 1.35, 0.9, 'A7', 40, db=-11, pan=0.3, send=0.55)
@motif('sketch', 3.0)       # working it out on paper: a woodblock pencil tapping, plucked strokes going up the page, a clarinet flourish to finish
def _(M):
    for k in range(6): M.note('woodblock', k * 0.2, 0.08, 'A5' if k % 2 else 'D5', 46 + (8 if k % 3 == 0 else 0), db=-10, pan=0.3, send=0.2)
    M.line('pizz', 0.0, 0.2, 'D3 A3 D4 F#4 A4 B4', vel=62, db=-4, pan=-0.15, send=0.3)
    M.line('clarinet', 1.2, 0.1, 'A4 B4 D5 F#5 E5 D5:5', vel=56, db=-7, pan=0.1, send=0.4)
@motif('flutter', 2.8)      # wings: a flute trilling between two notes, lifting, and gone
def _(M):
    t = 0.0
    for k in range(10): M.note('flute', t, 0.07, 'A5' if k % 2 == 0 else 'B5', 50 + k, db=-6, pan=-0.2 + 0.05 * k, send=0.45, tail=0.1); t += 0.075
    M.line('flute', t, 0.11, 'D6 E6 F#6 A6:4', vel=54, db=-6, pan=0.3, send=0.55)
    M.note('harp', 0.0, 1.5, 'D4', 44, db=-9, pan=-0.3, send=0.45); M.note('harp', 0.75, 1.5, 'A4', 40, db=-10, pan=-0.2, send=0.45)
@motif('snowfall', 4.6)     # things drifting down: single celesta notes far apart, each lower, a soft pad under them
def _(M):
    for t, p, v in ((0.0, 'F#6', 46), (0.55, 'D6', 42), (0.95, 'E6', 40), (1.6, 'B5', 42), (2.1, 'A5', 38), (2.9, 'F#5', 40)): M.note('celesta', t, 1.2, p, v, db=-6, pan=0.35 - t * 0.2, send=0.6, tail=1.4)
    M.note('pad', 0.0, 3.8, 'B3', 30, db=-13, send=0.6); M.note('pad', 0.0, 3.8, 'F#4', 28, db=-14, send=0.6)
@motif('storm', 3.8)        # weather turning: a timpani roll swelling under dark strings, one crack, the rumble dying away
def _(M):
    for k in range(18): M.note('timpani', k * 0.075, 0.2, 'D2', 34 + k * 3, db=-8, send=0.4)
    for p in ('D3', 'F3', 'Bb3'): M.note('strings', 0.0, 1.5, p, 44, db=-8, send=0.5, tail=0.3)
    M.note('taiko', 1.4, 0.6, 'D3', 100, db=-2, send=0.5); M.note('timpani', 1.4, 1.2, 'D2', 96, db=-3, send=0.5); M.note('strings', 1.4, 1.9, 'D2', 50, db=-8, send=0.55); M.note('strings', 1.4, 1.9, 'A2', 46, db=-9, send=0.55)
@motif('march', 3.2)        # in step, in order: a tuba and a woodblock left-right-left-right, a muted trumpet calling over the top
def _(M):
    for k, p in enumerate(['D2', 'A2', 'D2', 'A2', 'D2', 'A2', 'D2']): M.note('tuba', k * 0.3, 0.2, p, 66 if k % 2 == 0 else 56, db=-5, pan=-0.2, send=0.25, tail=0.12); M.note('woodblock', k * 0.3 + 0.15, 0.06, 'A5', 44, db=-11, pan=0.3, send=0.2)
    M.line('trumpet', 0.3, 0.15, 'A4 A4 D5:2 A4 D5 F#5:4', vel=60, db=-7, pan=0.15, send=0.35)
@motif('carousel', 4.0)     # something going round: a music box turning one six-note figure, quick, then winding down to rest
def _(M):
    fig = ['D5', 'F#5', 'A5', 'D6', 'A5', 'F#5']; t = 0.0
    for k in range(16): M.note('musicbox', t, 0.5, fig[k % 6], 60 - k, db=-4, pan=0.3 * math.sin(k * 1.05), send=0.4); t += 0.11 * (1 + max(0, k - 8) * 0.17)
    M.note('musicbox', t + 0.1, 1.4, 'D5', 48, db=-5, send=0.5); M.note('accordion', 0.0, 2.2, 'D3', 34, db=-13, send=0.4); M.note('accordion', 0.0, 2.2, 'A3', 32, db=-14, send=0.4)
@motif('bounce', 2.6)       # a ball dropped: a xylophone note bouncing, each hop shorter and a little lower, to a stop
def _(M):
    t, gap = 0.0, 0.42
    for k, p in enumerate(['D5', 'D5', 'C#5', 'C#5', 'B4', 'B4', 'A4', 'A4', 'A4']):
        M.note('xylo', t, 0.2, p, 78 - k * 6, db=-4, pan=-0.3 + k * 0.07, send=0.3)
        if k < 4: M.note('pizz', t, 0.2, 'D3', 60 - k * 8, db=-8, send=0.25)
        t += gap; gap *= 0.68
@motif('magic', 3.4)        # conjured: a harp sweeping up a whole-tone scale, crystal notes hanging where it ends
def _(M):
    for i, p in enumerate(['D4', 'E4', 'F#4', 'G#4', 'A#4', 'C5', 'D5', 'E5', 'F#5', 'G#5', 'A#5', 'C6']): M.note('harp', i * 0.055, 1.2, p, 46 + i * 2, db=-6, pan=-0.4 + 0.07 * i, send=0.5)
    for t, p in ((0.72, 'D6'), (0.9, 'F#6'), (1.12, 'A6')): M.note('crystal', t, 1.6, p, 44, db=-10, pan=0.3, send=0.65)
    M.note('celesta', 1.3, 1.6, 'D7', 44, db=-9, pan=0.2, send=0.6)
@motif('time', 3.8)         # time going by: a woodblock clock, a vibraphone counting four hours over it, the last left ringing
def _(M):
    for k in range(8): M.note('woodblock', k * 0.36, 0.06, 'D6' if k % 2 == 0 else 'A5', 48, db=-9, pan=-0.3 if k % 2 == 0 else 0.3, send=0.25)
    for k, p in enumerate(['A4', 'D5', 'A4', 'F#5']): M.note('vibes', 0.18 + k * 0.72, 1.6, p, 50, db=-6, pan=0.1, send=0.5, tail=1.8)
@motif('together', 3.2)     # two things meet: a low line climbing and a high one coming down, landing on the same note and a warm chord
def _(M):
    M.line('cello', 0.0, 0.26, 'D3 F#3 A3 D4', vel=54, db=-5, pan=-0.4, send=0.4); M.line('flute', 0.0, 0.26, 'D6 A5 F#5 D5', vel=50, db=-7, pan=0.4, send=0.45)
    for p, pan in (('D3', -0.2), ('A3', -0.1), ('D4', 0.0), ('F#4', 0.1), ('A4', 0.2)): M.note('piano', 1.08, 1.6, p, 62, db=-5, pan=pan, send=0.4)
    M.note('glock', 1.1, 1.2, 'D6', 50, db=-10, pan=0.3, send=0.55)
@motif('rush', 2.4)         # speed: a xylophone tearing up the scale twice over a running bass, and a stop
def _(M):
    M.line('xylo', 0.0, 0.075, 'D5 E5 F#5 G5 A5 B5 C#6 D6 A5 B5 C#6 D6 E6 F#6 G6 A6:3', vel=68, db=-5, pan=0.2, send=0.3)
    for k in range(8): M.note('bass', k * 0.15, 0.12, 'D2' if k % 2 == 0 else 'A2', 70, db=-5, pan=-0.2, send=0.2)
    M.note('pizz', 1.28, 0.4, 'D3', 80, db=-3, send=0.3); M.note('marimba', 1.28, 0.4, 'D4', 70, db=-5, send=0.3)
@motif('wobble', 3.6)       # not steady: a bassoon rocking between two notes, slower each time, tipping over onto a low one
def _(M):
    t, gap = 0.0, 0.16
    for k in range(9): M.note('bassoon', t, gap * 0.9, 'E3' if k % 2 == 0 else 'F#3', 58, db=-4, send=0.3, tail=0.1); t += gap; gap *= 1.13
    M.note('bassoon', t, 0.6, 'A2', 64, db=-3, send=0.35); M.note('pizz', t, 0.4, 'A2', 66, db=-6, send=0.3); M.note('woodblock', t + 0.32, 0.06, 'D5', 40, db=-12, pan=0.3, send=0.3)

# ---- waiting beds: soft loops for the half minute while Claude wakes and the seconds while it thinks. All of them keep to the scale of D, so the theme,
# the motifs and a note plucked over them sit on any of them. Each is rendered a few seconds over its length and the overhang folded back onto its start, so it loops without a seam.
BEDS = {}
def bed(name, dur, seed=3):
    def deco(fn): BEDS[name] = (fn, dur, seed); return fn
    return deco
def loudest(y, win=0.4):   # the loudest 0.4 s of a piece, as an RMS
    p = (y ** 2).mean(1); k = int(win * SR); c = np.cumsum(np.concatenate([[0.0], p.astype(np.float64)])); return math.sqrt(max(float((c[k:] - c[:-k]).max()) / k, 1e-14))
def out_loop(M, name, dur, target=None, rate=None):
    atmos = name.startswith('a-'); rate = rate or ('64k' if atmos else '96k')
    h = room.ir('hall'); w = np.stack([sg.fftconvolve(M.wet[:, c], h[:, c])[:M.N] for c in (0, 1)], 1); x = M.dry + w * 0.9; n = int(dur * SR)
    def fold(z): y = z[:n].copy(); t = z[n:][:n]; y[:len(t)] += t; return y
    y = fold(x)
    if atmos:   # mostly silence, so an average says nothing: the loudest moment of every atmosphere is set to the same level (-27 dB), whatever plays it, and the texture under it keeps the level it was given
        ld = loudest(y); held = min(5.0, max(0.0, (9.0 - 20 * math.log10(ld / math.sqrt(float((y ** 2).mean()) + 1e-14))) * 0.6))   # a piece that holds its sound (a pad, a long bow) reads louder than one that plucks and waits, so it is set a few dB lower
        y = y * (10 ** ((-27 - held) / 20) / ld); pk = float(np.abs(y).max()); y = y * min(1.0, 10 ** (-12 / 20) / pk); y = np.clip(y + fold(M.tex), -0.7, 0.7)
    else: y, _ = mastering.master(y, SR, target=target if target is not None else -24.0, ceiling_db=-3.0, comp=False, log=lambda *a, **k: None)
    wav = os.path.join(HERE, name + '.wav'); sf.write(wav, y, SR, subtype='PCM_16'); subprocess.run([FF, '-loglevel', 'error', '-y', '-i', wav, '-codec:a', 'libmp3lame', '-b:a', rate, os.path.join(HERE, name + '.mp3')], check=True); os.remove(wav); print('wrote', name)
@bed('w-drift', 24.0)       # four slow chords on a pad, a harp climbing through each with notes left out for air, one small bell to a chord
def _(M):
    ch = [(['D3', 'A3', 'F#4'], ['D4', 'A4', 'E5', 'F#5', 'A5', 'E5', 'F#5', 'D5'], 'E6'), (['B2', 'F#3', 'D4'], ['B3', 'F#4', 'A4', 'D5', 'F#5', 'D5', 'A4', 'F#4'], 'D6'),
          (['G2', 'D3', 'B3'], ['G3', 'D4', 'F#4', 'B4', 'D5', 'F#5', 'B4', 'D5'], 'F#6'), (['A2', 'E3', 'D4'], ['A3', 'E4', 'A4', 'D5', 'E5', 'C#5', 'A4', 'E4'], 'A5')]
    for i, (pad, arp, bell) in enumerate(ch):
        t = 0.03 + i * 6.0
        for p, v in zip(pad, (40, 36, 34)): M.note('pad', t, 5.9, p, v, db=-9, send=0.5)
        for k, p in enumerate(arp):
            if M.rng.random() < 0.22 and k not in (0, 4): continue
            M.note('harp', t + k * 0.75, 1.6, p, 44 + (8 if k % 4 == 0 else 0) + int(M.rng.integers(0, 6)), db=-7, pan=-0.25 + 0.07 * k, send=0.4)
        M.note('glock', t + 3.4, 1.4, bell, 34, db=-15, pan=0.35, send=0.6)
@bed('w-clock', 16.0, 5)    # something being worked on: a marimba ticking over, a plucked bass on one and three, a kalimba putting in a word every other bar
def _(M):
    bars = [('D3', 'A2', ['D4', 'A4', 'F#4', 'A4']), ('D3', 'A2', ['D4', 'A4', 'F#4', 'A4']), ('G2', 'D3', ['D4', 'B4', 'G4', 'B4']), ('G2', 'D3', ['D4', 'B4', 'G4', 'B4']),
            ('B2', 'F#3', ['D4', 'B4', 'F#4', 'B4']), ('B2', 'F#3', ['D4', 'B4', 'F#4', 'B4']), ('A2', 'E3', ['C#4', 'A4', 'E4', 'A4']), ('A2', 'E3', ['E4', 'A4', 'C#4', 'A4'])]
    for b, (b1, b3, pat) in enumerate(bars):
        t = 0.03 + b * 2.0
        M.note('pizz', t, 0.5, b1, 52, db=-9, send=0.25); M.note('pizz', t + 1.0, 0.5, b3, 46, db=-10, send=0.25)
        for k in range(8): M.note('marimba', t + k * 0.25, 0.3, pat[k % 4], 38 + (9 if k % 4 == 0 else 0), db=-11, pan=0.2 * (1 if k % 2 else -1), send=0.3)
    for b, toks in ((1, 'r:2 A5 F#5 D5:2 r:2'), (3, 'r:2 B5 D6 B5:2 r:2'), (5, 'r:2 F#5 A5 B5:2 r:2'), (7, 'r:2 E5 C#5 A4:2 r:2')): M.line('kalimba', 0.03 + b * 2.0, 0.25, toks, vel=50, db=-8, pan=0.3, send=0.45)
@bed('w-lull', 18.0, 9)     # a music box in three: a small tune that turns round on itself, a harp keeping the waltz very lightly underneath
def _(M):
    tune = ['F#5:2 A5', 'D6:3', 'B5:2 A5', 'F#5:3', 'G5:2 B5', 'E6:3', 'D6:2 C#6', 'A5:3', 'F#5:2 A5', 'D6:2 B5', 'A5 G5 E5', 'D5:3']
    har = [('D3', 'A3', 'F#4'), ('D3', 'A3', 'F#4'), ('G2', 'B3', 'D4'), ('D3', 'A3', 'F#4'), ('G2', 'B3', 'D4'), ('A2', 'C#4', 'E4'), ('B2', 'B3', 'D4'), ('A2', 'A3', 'C#4'), ('D3', 'A3', 'F#4'), ('G2', 'B3', 'D4'), ('A2', 'A3', 'C#4'), ('D3', 'A3', 'F#4')]
    for b in range(12):
        t = 0.03 + b * 1.5; M.line('musicbox', t, 0.5, tune[b], vel=50, db=-6, pan=0.15, send=0.5); lo, mi, hi = har[b]
        M.note('harp', t, 1.4, lo, 46, db=-9, pan=-0.2, send=0.35); M.note('harp', t + 0.5, 0.8, mi, 34, db=-12, pan=-0.1, send=0.35); M.note('harp', t + 1.0, 0.8, hi, 32, db=-12, pan=0.0, send=0.35)
@bed('w-air', 20.0, 4)      # five rolled chords on the vibraphone, each left to ring, a flute laying one long note over the back half of every one
def _(M):
    ch = [(['D4', 'F#4', 'A4', 'C#5'], 'D3', 'A5'), (['E4', 'G4', 'B4', 'F#5'], 'E3', 'B5'), (['F#4', 'A4', 'C#5', 'E5'], 'F#3', 'C#6'), (['G4', 'B4', 'D5', 'F#5'], 'G2', 'D6'), (['A3', 'E4', 'F#4', 'C#5'], 'A2', 'E5')]
    for i, (roll, root, top) in enumerate(ch):
        t = 0.03 + i * 4.0; M.note('pad', t, 3.9, root, 38, db=-11, send=0.5)
        for k, p in enumerate(roll): M.note('vibes', t + k * 0.11, 3.2, p, 48 + k * 3, db=-6, pan=-0.3 + 0.2 * k, send=0.45, tail=2.4)
        M.note('flute', t + 1.9, 1.9, top, 40, db=-13, pan=0.25, send=0.6)
@bed('w-rain', 20.0, 21)    # two held chords and a piano letting single high notes fall where they will, each with a fainter echo
def _(M):
    for t, ps in ((0.03, ('D3', 'A3', 'E4')), (10.03, ('G2', 'D3', 'A3'))):
        for p, v in zip(ps, (40, 36, 34)): M.note('pad', t, 9.9, p, v, db=-9, send=0.5)
    scale = ['A4', 'B4', 'D5', 'E5', 'F#5', 'A5', 'B5', 'D6', 'E6', 'F#6']; t = 0.3
    while t < 19.6:
        p = scale[int(M.rng.integers(0, len(scale)))]; v = int(M.rng.integers(34, 54)); pan = float(M.rng.uniform(-0.5, 0.5))
        M.note('piano', t, 1.2, p, v, db=-7, pan=pan, send=0.5); M.note('piano', t + 0.36, 1.0, p, v - 12, db=-14, pan=-pan, send=0.6); t += float(M.rng.uniform(0.35, 1.25))
@bed('w-tide', 24.0, 2)     # nearly there: strings swelling through four chords, the theme climbing on the celesta and its answer coming down
def _(M):
    ch = [('D3', 'A3', 'F#4'), ('B2', 'F#3', 'D4'), ('G2', 'D3', 'B3'), ('A2', 'E3', 'C#4')]
    for i, ps in enumerate(ch):
        for p, v in zip(ps, (46, 42, 40)): M.note('strings', 0.03 + i * 6.0, 5.8, p, v, db=-10, send=0.5)
    for t, toks in ((0.9, 'A4 D5 F#5 A5:3'), (6.9, 'B5 A5 F#5 E5:3'), (12.9, 'D5 F#5 A5 B5:3'), (18.9, 'A5 F#5 E5 D5:4')): M.line('celesta', t, 0.42, toks, vel=50, db=-8, pan=0.25, send=0.5)
    for t, p in ((3.6, 'D4'), (9.6, 'B3'), (15.6, 'G3'), (21.6, 'A3')): M.note('harp', t, 1.8, p, 44, db=-9, pan=-0.3, send=0.4)
@bed('w-porch', 16.0, 8)    # a nylon guitar picking through four chords, unhurried, a pad barely there behind it
def _(M):
    bars = [('D3', ['A3', 'D4', 'F#4']), ('D3', ['A3', 'D4', 'F#4']), ('G2', ['B3', 'D4', 'G4']), ('G2', ['B3', 'D4', 'G4']), ('B2', ['F#3', 'B3', 'D4']), ('B2', ['F#3', 'B3', 'D4']), ('A2', ['G3', 'C#4', 'E4']), ('A2', ['E3', 'A3', 'C#4'])]
    for b, (bass, (lo, mi, hi)) in enumerate(bars):
        t = 0.03 + b * 2.0; M.note('guitar', t, 1.8, bass, 52, db=-6, pan=-0.15, send=0.3)
        if b % 2 == 0: M.note('pad', t, 3.9, bass, 30, db=-15, send=0.5)
        for k, p in ((2, mi), (3, hi), (4, lo), (5, mi), (6, hi), (7, mi)):
            if k == 7 and b % 2 == 1: continue
            M.note('guitar', t + k * 0.25, 1.0, p, 42 + (6 if k == 3 else 0), db=-7, pan=0.1, send=0.3)

# ---- six more beds (5 Dec 2026), each of another colour and another harmony than the seven above
@bed('w-garden', 20.0, 31)  # airy: the chords change over one unmoving low note, a kalimba puts in little three-note bird calls where it likes, a flute answers with one slow phrase to a chord
def _(M):
    ch = [('D3', 'A3', 'E4'), ('D3', 'G3', 'B3'), ('D3', 'A3', 'F#4'), ('D3', 'G3', 'E4')]; pent = ['D5', 'E5', 'F#5', 'A5', 'B5', 'D6', 'E6']
    for i, ps in enumerate(ch):
        t = 0.03 + i * 5.0
        for p, v in zip(ps, (38, 36, 34)): M.note('pad', t, 4.95, p, v, db=-9, send=0.5)
        for t1 in (t + 0.5 + float(M.rng.uniform(0, 0.5)), t + 2.9 + float(M.rng.uniform(0, 0.7))):
            k = int(M.rng.integers(1, 5)); d = (1, 2, -1) if M.rng.random() < 0.5 else (-1, 1, 1); gap = float(M.rng.uniform(0.16, 0.22)); pan = float(M.rng.uniform(-0.4, 0.4))
            for j in range(3): M.note('kalimba', t1 + j * gap, 0.5, pent[max(0, min(6, k + sum(d[:j])))], 44 + 5 * j, db=-9, pan=pan, send=0.45)
    for t, toks in ((1.5, 'F#5:3 A5:5'), (6.6, 'B5:3 G5:5'), (11.5, 'A5:2 F#5:2 E5:4'), (16.6, 'E5:3 D5:5')): M.line('flute', t, 0.4, toks, vel=40, db=-13, pan=-0.25, send=0.6)
@bed('w-harbour', 24.0, 13) # minor and low: a cello holds each bass note and a second cello swells in over it and leaves first; far off, a buoy's bell, always the same note, and a lower one after
def _(M):
    ch = [('B2', 'F#3', 'D4', 'B5'), ('G2', 'D3', 'B3', 'D6'), ('E2', 'B2', 'G3', 'B5'), ('F#2', 'C#3', 'A3', 'C#6')]
    for i, (lo, mid, hi, bell) in enumerate(ch):
        t = 0.03 + i * 6.0
        M.note('cello', t, 5.7, lo, 40, db=-8, pan=-0.2, send=0.5); M.note('cello', t + 1.3, 3.9, mid, 46, db=-8, pan=0.15, send=0.5); M.note('cello', t + 2.4, 2.6, hi, 38, db=-11, pan=0.05, send=0.55); M.note('pad', t, 5.9, lo, 34, db=-13, send=0.5)
        M.note('glock', t + 3.0, 1.4, 'F#6', 32, db=-15, pan=0.45, send=0.75); M.note('glock', t + 4.5, 1.4, bell, 26, db=-18, pan=0.35, send=0.8)
@bed('w-lantern', 18.0, 17) # a music box in slow four, three notes and a wait, each long note flickering once an octave up, a warm pad under every two bars
def _(M):
    tune = ['D5 A5 F#5:2', 'E5 A5 D6:2', 'D5 B5 G5:2', 'E5 B5 D6:2', 'E5 A5 G5:2', 'C#5 E5 D5:2']; pads = [('D3', 'A3', 'F#4'), ('G2', 'D3', 'B3'), ('A2', 'E3', 'G3')]
    for b in range(6):
        t = 0.03 + b * 3.0; M.line('musicbox', t, 0.75, tune[b], vel=48, db=-6, pan=-0.1, send=0.5); top = tune[b].split()[2][:-2]
        M.note('musicbox', t + 1.5 + 0.375, 0.8, m(top) + 12, 30, db=-13, pan=0.3, send=0.6)
        if b % 2 == 0:
            for p, v in zip(pads[b // 2], (42, 38, 36)): M.note('pad', t, 5.9, p, v, db=-9, send=0.5)
@bed('w-meadow', 20.0, 23)  # soft strings going down a step at a time, a guitar's harmonics ringing three to a chord high over them, one low string to start each
def _(M):
    ch = [(('G3', 'D4', 'B4'), 'G2', ('D5', 'B5', 'G5')), (('F#3', 'D4', 'A4'), 'F#2', ('A5', 'F#5', 'D6')), (('E3', 'D4', 'G4'), 'E2', ('G5', 'B5', 'E5')), (('A3', 'E4', 'C#5'), 'A2', ('E5', 'A5', 'C#6'))]
    for i, (ps, bass, harm) in enumerate(ch):
        t = 0.03 + i * 5.0
        for p, v in zip(ps, (40, 36, 34)): M.note('strings', t, 4.8, p, v, db=-12, send=0.5)
        M.note('guitar', t, 2.4, bass, 46, db=-8, pan=-0.2, send=0.35)
        for dt, p, v in zip((0.9, 2.15, 3.6), harm, (44, 40, 36)): M.note('guitar', t + dt, 1.6, p, v, db=-7, pan=0.25, send=0.55, tail=2.0)
@bed('w-orbit', 24.0, 19)   # a celesta going round and round six notes, evenly, one note changing as the low pad moves; the accent falls every fourth, so the wheel seems to turn; it crosses from ear to ear
def _(M):
    ch = [(('D2', 'A2', 'E3'), ['D5', 'A5', 'E5', 'B5', 'A5', 'E5'], 'A3'), (('B2', 'F#3', 'D4'), ['D5', 'A5', 'F#5', 'B5', 'A5', 'F#5'], 'F#3'),
          (('G2', 'D3', 'B3'), ['D5', 'G5', 'E5', 'B5', 'G5', 'E5'], 'G3'), (('A2', 'E3', 'B3'), ['C#5', 'A5', 'E5', 'B5', 'A5', 'E5'], 'E3')]
    for i, (pad, cyc, low) in enumerate(ch):
        t = 0.03 + i * 6.0
        for p, v in zip(pad, (44, 40, 34)): M.note('pad', t, 5.9, p, v, db=-8, send=0.5)
        for k in range(12): M.note('celesta', t + k * 0.5, 0.9, cyc[k % 6], 40 + (9 if k % 4 == 0 else 0), db=-8, pan=0.5 * math.sin(2 * math.pi * (i * 12 + k) / 24), send=0.5)
        M.note('vibes', t + 3.0, 2.4, low, 36, db=-13, pan=0.0, send=0.5, tail=2.0)
@bed('w-loom', 24.0, 27)    # two low marimbas, one in each ear, weaving: the left on the long beat, the right answering just before the next, the harmony climbing a step every two bars; a high one adds a single thread now and then
def _(M):
    ch = [(['D3', 'A3', 'F#3', 'A3'], ['E4', 'B3', 'E4', 'F#4'], 'A5', ('D3', 'A3')), (['E3', 'B3', 'G3', 'B3'], ['D4', 'B3', 'D4', 'G4'], 'B5', ('E3', 'B3')),
          (['F#3', 'C#4', 'A3', 'C#4'], ['E4', 'C#4', 'E4', 'A4'], 'C#6', ('F#3', 'C#4')), (['G3', 'D4', 'B3', 'D4'], ['F#4', 'D4', 'F#4', 'A4'], 'D6', ('G2', 'D3'))]
    for b in range(8):
        L, R, top, pad = ch[b // 2]; t = 0.03 + b * 3.0
        if b % 2 == 1: R = R[::-1]
        else:
            for p, v in zip(pad, (38, 34)): M.note('pad', t, 5.9, p, v, db=-12, send=0.5)
        for k in range(4):
            M.note('marimba', t + k * 0.75, 0.5, L[k], 44 + (8 if k == 0 else 0), db=-8, pan=-0.4, send=0.35)
            if not (b % 2 == 1 and k == 3): M.note('marimba', t + k * 0.75 + 0.5, 0.4, R[k], 38, db=-10, pan=0.4, send=0.35)
        if b % 2 == 1: M.note('marimba', t + 1.0, 0.6, top, 34, db=-13, pan=0.1, send=0.55)

# ---- atmospheres: what plays by default while it thinks. His words after run 24: "for the period where it's like thinking ... you might want it to be more subtle and atmospheric
# and sparse, because like what if the person's talking to someone ... It could be a guitar sometimes, it could be more atmospheric synths, cosmic stuff sometimes ... but still
# a little more sparse, and then more dense things for other moments where it's more earned." So each of these is mostly air: one sound every few seconds, left to ring in the
# hall, a different instrument in each, all in the scale of D so a note plucked over them still sits. The musical loops above (w-*) stay for when music is asked for.
def ring(M, inst, t, p, v, db=-6, pan=0.0, hold=3.5, echo=0.0):
    M.note(inst, t, hold, p, v, db=db, pan=pan, send=0.75, tail=4.0)
    if echo: M.note(inst, t + echo, hold * 0.7, p, max(12, v - 14), db=db - 8, pan=-pan * 0.8, send=0.9, tail=3.0)
@bed('a-nylon', 34.0, 31)     # a nylon guitar a long way off: one note, a long wait, two notes, a wait
def _(M):
    for t, p, v, pan in ((0.6, 'D3', 46, -0.2), (6.4, 'A3', 38, 0.1), (7.2, 'F#4', 36, 0.25), (14.0, 'B3', 40, -0.15), (20.2, 'E4', 36, 0.2), (21.1, 'A4', 32, 0.3), (27.4, 'G3', 40, -0.25), (30.6, 'D4', 30, 0.0)): ring(M, 'guitar', t, p, v, pan=pan)
@bed('a-cosmos', 40.0, 32)    # deep space: two very slow swells of a far choir a fifth apart, and a crystal note falling through it now and then
def _(M):
    for t, ps in ((0.2, ('D3', 'A3')), (20.2, ('B2', 'F#3'))):
        for p in ps: M.note('space', t, 16.0, p, 30, db=-13, send=0.8, tail=4.0)
    for t, p, pan in ((5.0, 'A5', 0.4), (12.5, 'E6', -0.35), (24.0, 'F#5', 0.3), (31.5, 'D6', -0.4), (35.0, 'A5', 0.1)): ring(M, 'crystal', t, p, 34, db=-12, pan=pan, hold=2.5, echo=0.9)
@bed('a-glass', 36.0, 33)     # glass: single high notes on the vibraphone and the glockenspiel, each with its own fainter echo, nothing underneath
def _(M):
    for i, (t, p) in enumerate(((0.8, 'F#5'), (6.0, 'A5'), (10.6, 'D5'), (17.0, 'B5'), (22.4, 'E5'), (26.5, 'A4'), (31.6, 'D6'))): ring(M, 'vibes' if i % 3 else 'glock', t, p, 36 if i % 3 else 28, db=-8 if i % 3 else -14, pan=(-0.4, 0.3, 0.0, 0.45, -0.25)[i % 5], hold=3.0, echo=0.75)
@bed('a-breath', 36.0, 34)    # the room breathing: a bowed pad swelling and going, low, three times, and one harp note in the last silence
def _(M):
    for t, ps in ((0.3, ('D2', 'A2', 'E3')), (12.3, ('G2', 'D3', 'A3')), (24.3, ('B1', 'F#2', 'D3'))):
        for k, p in enumerate(ps): M.note('bowed', t + k * 0.4, 8.0, p, 34 - k * 3, db=-10, pan=-0.3 + 0.3 * k, send=0.7, tail=3.5)
    ring(M, 'harp', 33.0, 'A4', 30, db=-12, pan=0.3)
@bed('a-embers', 32.0, 35)    # a kalimba by a fire: two notes, then nothing for a good while; a warm pad so quiet it is only a colour
def _(M):
    M.note('pad', 0.2, 30.0, 'D3', 22, db=-20, send=0.8, tail=2.0); M.note('pad', 0.2, 30.0, 'A3', 20, db=-21, send=0.8, tail=2.0)
    for t, a, b in ((1.0, 'A4', 'D5'), (8.6, 'F#4', 'A4'), (16.0, 'B4', 'E5'), (23.4, 'D5', 'F#5'), (28.6, 'A4', None)):
        ring(M, 'kalimba', t, a, 44, db=-8, pan=-0.2, hold=1.5)
        if b: ring(M, 'kalimba', t + 0.42, b, 38, db=-9, pan=0.25, hold=1.5)
@bed('a-deep', 38.0, 36)      # one cello note held very quietly, then another; a celesta drops a single note into each
def _(M):
    for t, p, bell in ((0.4, 'D2', 'F#5'), (13.0, 'A2', 'E5'), (25.5, 'G2', 'B5')):
        M.note('cello', t, 9.5, p, 34, db=-10, pan=-0.1, send=0.6, tail=2.5); ring(M, 'celesta', t + 5.2, bell, 32, db=-11, pan=0.35, hold=2.0, echo=0.8)
@bed('a-keys', 36.0, 37)      # a piano with the lid down: single notes, high and soft, far apart, the odd one answered an octave below
def _(M):
    for i, (t, p) in enumerate(((0.7, 'A5'), (6.2, 'F#5'), (11.4, 'D6'), (18.0, 'B5'), (23.6, 'E5'), (29.4, 'A5'))):
        ring(M, 'piano', t, p, 30, db=-9, pan=(-0.25, 0.2, 0.35, -0.1)[i % 4], hold=3.0)
        if i % 2: ring(M, 'piano', t + 1.3, m(p) - 12, 24, db=-12, pan=0.0, hold=3.0)
@bed('a-steel', 36.0, 38)     # a steel-string guitar's open notes over a new-age shimmer that comes and goes once
def _(M):
    for p in ('D4', 'A4'): M.note('newage', 9.0, 13.0, p, 24, db=-18, send=0.85, tail=4.0)
    for t, p, v, pan in ((0.5, 'D3', 42, -0.25), (5.6, 'A3', 36, 0.15), (11.8, 'F#4', 34, 0.3), (18.5, 'E4', 34, -0.2), (24.0, 'B3', 38, 0.2), (24.8, 'D4', 32, 0.3), (31.0, 'A3', 32, -0.1)): ring(M, 'steel', t, p, v, pan=pan, echo=1.1 if t > 10 else 0)

# ---- sounds made here, for the atmospheres and for a few motifs: weather, water, insects, a bowl, a ping, a whale, an old synthesiser
def bp(x, lo, hi): return sg.sosfilt(sg.butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), x, axis=0)
def lp(x, f): return sg.sosfilt(sg.butter(2, f, fs=SR, output='sos'), x, axis=0)
def noise(M, n=None): return M.rng.standard_normal((n or M.N, 2))
def lfo(M, period, lo=0.0, hi=1.0, n=None): t = np.arange(n or M.N) / SR; return (lo + (hi - lo) * (0.5 + 0.5 * np.sin(2 * math.pi * t / period + M.rng.uniform(0, 6.28))))[:, None]
def hz(p): return 440.0 * 2 ** ((m(p) - 69) / 12)
def wind(M, lo=220, hi=900):   # two bands of air, each coming and going in its own time
    w = noise(M); return (bp(w, lo, lo * 2.4) * lfo(M, 11.0) + bp(w, hi * 0.6, hi * 1.6) * lfo(M, 7.3) * 0.5) * lfo(M, 13.7, 0.3, 1.0) ** 2
def rain(M, rate=16):          # a soft hiss, and single drops over it
    bed = bp(noise(M), 1500, 6500) * 0.35; imp = (M.rng.random((M.N, 2)) < rate / SR) * M.rng.uniform(0.2, 1.0, (M.N, 2)); drops = bp(imp, 2200, 7000); return bed + drops * (5 * bed.std() / (np.abs(drops).max() or 1))
def brook(M, rate=14):         # running water: a low wash and a great many small bubbles, each a note that slides up as it bursts
    x = bp(noise(M), 300, 1400) * 0.2 * lfo(M, 5.1, 0.6, 1.0); r = M.rng
    for _ in range(int(rate * M.N / SR)):
        i0 = int(r.integers(0, M.N - 6000)); d = r.uniform(0.03, 0.09); n = int(d * SR); t = np.arange(n) / SR; f0 = r.uniform(450, 1900); b = np.sin(2 * math.pi * (f0 * t + f0 * 0.35 * t * t / (2 * d))) * np.exp(-t / (d * 0.4)) * np.minimum(1, t / 0.004) * r.uniform(0.2, 1.0) * 0.5; a = r.uniform(0.2, 1.37)
        x[i0:i0 + n, 0] += b * math.cos(a); x[i0:i0 + n, 1] += b * math.sin(a)
    return x
def surf(M, rise=3.5, fall=5.0):   # one wave: the body swelling in, then the hiss of it running back
    n = int((rise + fall) * SR); t = np.arange(n) / SR; w = M.rng.standard_normal((n, 2)); env = np.where(t < rise, (t / rise) ** 2, np.exp(-(t - rise) / (fall * 0.32)))[:, None]
    hiss = (np.clip((t - rise * 0.7) / 1.0, 0, 1) * np.exp(-np.clip(t - rise, 0, None) / (fall * 0.42)))[:, None]; x = bp(w, 120, 900) * env + bp(w, 1800, 6000) * hiss * 0.6; k = int(0.3 * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]; return x / (np.abs(x).max() or 1)
def chirps(M, dur, k=3):       # crickets, taking turns: each sings three quick pulses over and over for a while, then rests
    r = M.rng; N = int(dur * SR); x = np.zeros((N, 2)); pn = int(0.016 * SR); tt = np.arange(pn) / SR
    for c in range(k):
        f = r.uniform(3700, 4500); gap = r.uniform(0.55, 0.85); a = r.uniform(0.15, 1.42); t = r.uniform(0, min(3.0, dur / 3)); amp = r.uniform(0.5, 1.0); pulse = np.sin(2 * math.pi * f * tt) * np.hanning(pn) * amp
        while t < dur - 0.3:
            te = t + r.uniform(4, 9)
            while t < min(te, dur - 0.3):
                for j in range(3):
                    i0 = int((t + j * 0.05) * SR)
                    if i0 + pn < N: x[i0:i0 + pn, 0] += pulse * math.cos(a); x[i0:i0 + pn, 1] += pulse * math.sin(a)
                t += gap * r.uniform(0.95, 1.05)
            t += r.uniform(3, 7)
    return x / (np.abs(x).max() or 1)
def bowl(M, t, f, db=0.0, pan=0.0, dur=14.0):   # a singing bowl: a few partials that are not quite in tune with each other, each doubled a fraction of a hertz apart so that it beats slowly as it dies
    n = int(dur * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for ratio, amp, tau in ((1, 1.0, 5.5), (2.76, 0.4, 3.5), (5.2, 0.16, 2.0), (8.2, 0.06, 1.2)):
        d = M.rng.uniform(0.3, 0.9); x += amp * np.exp(-tt / tau) * (np.sin(2 * math.pi * f * ratio * tt) + np.sin(2 * math.pi * (f * ratio + d) * tt)) * 0.5
    x *= np.minimum(1, tt / 0.012) * np.clip((dur - tt) / 2.0, 0, 1); M.raw(x / np.abs(x).max(), t, db, pan, send=0.6)
def ping(M, t, f=880.0, db=0.0, pan=0.0, echoes=3, gap=1.2):   # a sonar ping and its echoes going away
    n = int(2.2 * SR); tt = np.arange(n) / SR; x = np.sin(2 * math.pi * f * tt) * np.exp(-tt / 0.45) * np.minimum(1, tt / 0.004)
    for k in range(echoes + 1): M.raw(x, t + k * gap, db - 9 * k, pan * (1 if k % 2 == 0 else -1), send=0.7 + 0.15 * k)
def whale(M, t, f1, f2, dur=3.2, db=0.0, pan=0.0):   # one slow sliding note with a little waver coming into it: a whale low down, an old film's question mark high up
    n = int(dur * SR); tt = np.arange(n) / SR; u = tt / dur; f = f1 + (f2 - f1) * (3 * u ** 2 - 2 * u ** 3) + f1 * 0.012 * np.sin(2 * math.pi * 5 * tt) * u; ph = 2 * math.pi * np.cumsum(f) / SR
    M.raw((np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) / 1.3 * np.sin(math.pi * u) ** 1.5, t, db, pan, send=0.9)
def synth(M, t, pitches, dur, db=0.0, pan=0.0, attack=3.0, release=4.0, bright=1.0):   # an analogue pad: three slightly mistuned saws to a note, the filter opening over the first half and closing over the second
    n = int((dur + release) * SR); tt = np.arange(n) / SR; x = np.zeros(n)
    for p in pitches:
        for det in (-0.006, 0.0, 0.007): x += sg.sawtooth(2 * math.pi * hz(p) * (1 + det) * tt + M.rng.uniform(0, 6.28))
    sweep = np.sin(math.pi * np.clip(tt / (dur + release), 0, 1)) ** 2; x = lp(x, 320) * (1 - 0.6 * sweep) + lp(x, 1300 * bright) * 0.6 * sweep; x *= np.minimum(1, tt / attack) * np.clip((dur + release - tt) / release, 0, 1); M.raw(x / (np.abs(x).max() or 1), t, db, pan, send=0.6)

# ---- more atmospheres. He asked for more than eight: "We really want this to be long-term usable ... whimsy and naturalness and creative diversity throughout the whole
# experience." So: other instruments heard from far off, each given one small idea; weather and water and a warm night, made above; a few with a wink in them (somebody
# whistling, a cuckoo, a tuba is saved for the motifs). All still mostly air, still in D.
@bed('a-musicbox', 38.0, 41)   # a music box running down: the theme's four notes, each later than the last; a long stillness; its answer, slower still
def _(M):
    t = 0.8
    for p, gap, v in (('D5', 0.55, 40), ('F#5', 0.8, 38), ('A5', 1.2, 36), ('D6', 0, 34)): ring(M, 'musicbox', t, p, v, db=-6, pan=0.2, hold=2.5); t += gap
    t = 15.0
    for p, gap, v in (('B5', 0.9, 34), ('A5', 1.3, 32), ('F#5', 1.9, 30), ('D5', 0, 28)): ring(M, 'musicbox', t, p, v, db=-7, pan=-0.2, hold=2.5); t += gap
    ring(M, 'musicbox', 29.5, 'A5', 26, db=-9, pan=0.3, hold=2.5, echo=1.4)
@bed('a-whistle', 40.0, 42)    # someone far off whistling to themselves: three notes, then nothing for a long while; later two, as if they had forgotten the rest
def _(M):
    for t, p, d in ((1.0, 'A5', 0.5), (1.6, 'B5', 0.45), (2.15, 'F#5', 1.3), (16.0, 'D5', 0.6), (16.75, 'E5', 1.5), (29.0, 'A5', 0.4), (29.5, 'F#5', 0.4), (30.0, 'D5', 1.6)): M.note('whistle', t, d, p, 30, db=-16, pan=0.35, send=1.3, tail=0.5)
@bed('a-hum', 40.0, 43)        # humming while it thinks: a voice turning over three notes, a breath, the same three ending somewhere else, and home
def _(M):
    for t, p, d in ((0.8, 'D4', 1.1), (2.0, 'E4', 0.9), (3.0, 'F#4', 2.4), (14.0, 'D4', 1.0), (15.1, 'E4', 0.9), (16.1, 'A3', 2.8), (27.0, 'F#4', 1.2), (28.3, 'E4', 1.0), (29.4, 'D4', 3.0)): M.note('voice', t, d, p, 34, db=-6, pan=-0.1, send=0.8, tail=0.7)
@bed('a-koto', 38.0, 44)       # a koto in the next room: a note and its neighbour, a wait; one long breath on a bamboo flute in the middle
def _(M):
    for t, p, v, pan in ((0.6, 'D4', 44, -0.2), (0.95, 'E4', 36, -0.15), (7.5, 'A4', 40, 0.2), (13.0, 'B3', 42, -0.1), (13.3, 'D4', 34, 0.0), (24.5, 'F#4', 38, 0.25), (24.9, 'A4', 32, 0.3), (31.5, 'E4', 36, -0.2), (34.0, 'D4', 30, 0.0)): ring(M, 'koto', t, p, v, db=-5, pan=pan, hold=3.0)
    M.note('shaku', 17.5, 3.6, 'A4', 28, db=-13, pan=0.3, send=1.2, tail=1.2)
@bed('a-bells', 44.0, 45)      # a bell across a valley, the wind bringing it and taking it away
def _(M):
    M.floor(wind(M, 200, 700), -44)
    for t, p, v in ((1.5, 'D4', 40), (11.0, 'A3', 34), (21.5, 'D4', 36), (33.0, 'F#3', 32)): M.note('bells', t, 4.0, p, v, db=-8, pan=0.2, send=1.4, tail=5.0)
@bed('a-bottle', 36.0, 46)     # someone blowing across the top of a bottle, and a smaller bottle answering
def _(M):
    for t, p, d, pan in ((0.8, 'D4', 2.0, -0.25), (9.0, 'A4', 1.4, 0.3), (17.0, 'D4', 2.0, -0.25), (19.4, 'F#4', 1.6, -0.2), (28.0, 'E4', 1.2, 0.3), (29.4, 'D4', 2.4, -0.25)): M.note('bottle', t, d, p, 32, db=-8, pan=pan, send=0.9, tail=1.0)
@bed('a-rhodes', 40.0, 47)     # an electric piano late at night: one soft chord spread slowly, a single note thinking it over, a second chord a long while after
def _(M):
    for t, ps in ((0.6, ('D3', 'A3', 'F#4', 'C#5')), (20.6, ('G2', 'D3', 'B3', 'F#4'))):
        for k, p in enumerate(ps): ring(M, 'epiano', t + k * 0.32, p, 38 - k * 2, db=-7, pan=-0.3 + 0.2 * k, hold=5.0)
    for t, p in ((9.0, 'E5'), (13.5, 'A4'), (29.0, 'A4'), (33.5, 'D5')): ring(M, 'epiano', t, p, 30, db=-9, pan=0.25, hold=3.0, echo=1.0)
@bed('a-upright', 36.0, 48)    # a double bass after everyone has gone home: two notes and a long rest; twice, a vibraphone says something back
def _(M):
    for t, p, v in ((0.7, 'D2', 50), (1.6, 'A2', 42), (10.0, 'B1', 48), (10.9, 'F#2', 40), (19.5, 'G2', 48), (20.4, 'A2', 42), (21.3, 'D2', 44), (30.0, 'E2', 40)): M.note('bass', t, 1.6, p, v, db=-12, pan=-0.15, send=0.5, tail=1.5)
    ring(M, 'vibes', 13.6, 'F#5', 30, db=-10, pan=0.35, hold=3.0); ring(M, 'vibes', 24.5, 'E5', 28, db=-11, pan=0.3, hold=3.0)
@bed('a-harp', 38.0, 49)       # a harp tried with one finger: three notes going up, left to ring; later three coming down; one more
def _(M):
    for t0, ps in ((0.6, ('D4', 'A4', 'F#5')), (12.5, ('G3', 'D4', 'B4')), (24.0, ('A5', 'E5', 'A4')), (32.5, ('D5',))):
        for k, p in enumerate(ps): ring(M, 'harp', t0 + k * 0.7, p, 40 - k * 3, db=-6, pan=-0.3 + 0.3 * k, hold=3.5)
@bed('a-dulcimer', 36.0, 50)   # a hammered dulcimer: single bright notes, each struck twice, the second barely
def _(M):
    for i, (t, p) in enumerate(((0.8, 'A4'), (7.0, 'D5'), (13.5, 'F#4'), (20.0, 'B4'), (26.5, 'E5'), (31.5, 'D5'))):
        pan = (-0.3, 0.25, 0.0)[i % 3]; ring(M, 'dulcimer', t, p, 40, db=-5, pan=pan, hold=3.0); ring(M, 'dulcimer', t + 0.16, p, 24, db=-9, pan=pan, hold=3.0)
@bed('a-wood', 34.0, 51)       # a low marimba with soft sticks: two notes a fifth apart like slow footsteps, and now and then a third that goes somewhere
def _(M):
    for t, a, b, c in ((0.6, 'D3', 'A3', None), (8.4, 'D3', 'A3', 'F#4'), (17.0, 'G2', 'D3', None), (25.0, 'B2', 'F#3', 'E4')):
        ring(M, 'marimba', t, a, 44, db=-6, pan=-0.2, hold=2.0); ring(M, 'marimba', t + 0.6, b, 38, db=-7, pan=0.15, hold=2.0)
        if c: ring(M, 'marimba', t + 1.5, c, 32, db=-8, pan=0.3, hold=2.0, echo=0.9)
@bed('a-accordion', 40.0, 52)  # an accordion through an open window down the street: one soft chord breathed out, twice, and a single high note after each
def _(M):
    for t, ps in ((1.0, ('D4', 'F#4', 'A4')), (20.0, ('B3', 'D4', 'G4'))):
        for p in ps: M.note('accordion', t, 5.0, p, 26, db=-12, pan=0.3, send=1.4, tail=1.5)
    M.note('accordion', 11.5, 2.2, 'E5', 24, db=-14, pan=0.35, send=1.5, tail=1.2); M.note('accordion', 31.0, 3.0, 'D5', 22, db=-14, pan=0.3, send=1.5, tail=1.5)
@bed('a-cuckoo', 42.0, 53)     # a wood somewhere: a cuckoo's two notes, far off; much later another answers from the other side, lower
def _(M):
    M.floor(wind(M, 300, 1100), -47)
    for t, hi, lo, pan, db in ((2.0, 'F#5', 'D5', 0.45, -14), (4.2, 'F#5', 'D5', 0.45, -15), (19.0, 'D5', 'B4', -0.5, -17), (30.0, 'F#5', 'D5', 0.45, -15), (32.3, 'D5', 'B4', -0.5, -18)):
        M.note('ocarina', t, 0.28, hi, 34, db=db, pan=pan, send=1.5, tail=0.4); M.note('ocarina', t + 0.42, 0.5, lo, 32, db=db, pan=pan, send=1.5, tail=0.5)
@bed('a-island', 38.0, 54)     # a steel pan down the beach: single notes with their echo, a little roll once
def _(M):
    for t, p, pan in ((0.8, 'A4', -0.2), (7.5, 'D5', 0.25), (14.0, 'F#4', 0.0), (27.0, 'E5', 0.3), (33.0, 'A4', -0.25)): ring(M, 'steeldrum', t, p, 38, db=-8, pan=pan, hold=2.5, echo=1.0)
    for k in range(5): M.note('steeldrum', 20.0 + k * 0.11, 0.3, 'B4', 26 + k * 3, db=-11, pan=0.1, send=0.9, tail=2.0)
@bed('a-rain', 40.0, 55)       # rain on the window, quietly; a vibraphone lets a note go every so often
def _(M):
    M.floor(rain(M), -41)
    for t, p, pan in ((3.0, 'D5', -0.3), (12.0, 'A4', 0.3), (21.5, 'F#5', 0.1), (31.0, 'E5', -0.2)): ring(M, 'vibes', t, p, 30, db=-9, pan=pan, hold=4.0)
@bed('a-shore', 42.0, 56)      # the sea coming in and going out, four waves; a buoy's bell, twice
def _(M):
    for t in (0.5, 10.5, 21.5, 31.0): M.event(surf(M), t, -24)
    M.note('bells', 7.0, 3.0, 'A4', 28, db=-12, pan=0.4, send=1.3, tail=4.0); M.note('bells', 28.0, 3.0, 'D4', 28, db=-12, pan=0.4, send=1.3, tail=4.0)
@bed('a-brook', 38.0, 57)      # a stream under a footbridge; a harp puts two notes into it now and then
def _(M):
    M.floor(brook(M), -42)
    for t, a, b in ((2.5, 'D5', 'A5'), (14.0, 'B4', 'F#5'), (26.0, 'E5', 'A5')): ring(M, 'harp', t, a, 34, db=-8, pan=-0.2, hold=3.0); ring(M, 'harp', t + 0.8, b, 30, db=-9, pan=0.3, hold=3.0)
@bed('a-night', 44.0, 58)      # a warm night: crickets, taking turns; a guitar's high note twice, and one low string
def _(M):
    M.event(chirps(M, 44.0, 3), 0.0, -31)
    ring(M, 'guitar', 6.0, 'D5', 30, db=-10, pan=0.2, hold=3.0); ring(M, 'guitar', 19.0, 'A4', 30, db=-10, pan=-0.2); ring(M, 'guitar', 31.0, 'D3', 38, db=-8, pan=0.0)
@bed('a-wind', 40.0, 59)       # wind over a ridge, and a pan flute a long way up it: one held note, later one a step lower, later two going home
def _(M):
    M.floor(wind(M, 240, 1000), -40)
    for t, p, d in ((5.0, 'A4', 4.0), (19.0, 'G4', 4.5), (31.0, 'E4', 1.0), (32.1, 'D4', 3.0)): M.note('panflute', t, d, p, 26, db=-14, pan=0.3, send=1.5, tail=1.5)
@bed('a-chimes', 40.0, 60)     # wind chimes on a porch: the air stirs them four times, a few notes each, never the same few
def _(M):
    M.floor(wind(M, 260, 900), -46); r = M.rng; scale = ['A5', 'B5', 'D6', 'E6', 'F#6', 'A6']
    for t0, k in ((1.5, 5), (14.0, 3), (26.5, 6), (34.0, 2)):
        t = t0
        for j in range(k): M.note('glock', t, 2.0, scale[int(r.integers(0, 6))], int(r.integers(22, 40)), db=-12, pan=float(r.uniform(-0.5, 0.5)), send=0.9, tail=3.0); t += float(r.uniform(0.12, 0.7))
@bed('a-bowl', 44.0, 61)       # a singing bowl struck three times and left alone each time until it has nearly gone
def _(M):
    for t, p, pan in ((0.5, 'D3', -0.1), (15.0, 'A3', 0.15), (29.0, 'F#3', 0.0)): bowl(M, t, hz(p), pan=pan)
@bed('a-synth', 44.0, 62)      # an old analogue synthesiser: one chord opening slowly and closing, then another, a single bright dot over each
def _(M):
    for t, ps, dot in ((0.5, ('D2', 'A2', 'F#3'), 'A5'), (21.0, ('B1', 'F#2', 'D3'), 'F#5')):
        synth(M, t, ps, 13.0, db=-8, pan=-0.4); synth(M, t, ps, 13.0, db=-8, pan=0.4); ring(M, 'crystal', t + 8.0, dot, 30, db=-12, pan=0.3, hold=2.0, echo=1.0)
@bed('a-sonar', 40.0, 63)      # a long way down: a soft ping and its echoes going away, a deep note under everything
def _(M):
    M.note('pad', 0.3, 34.0, 'D2', 22, db=-6, send=0.8, tail=3.0); ping(M, 2.0, 880.0, pan=-0.3); ping(M, 15.0, 659.3, db=-1, pan=0.3); ping(M, 28.0, 880.0, db=-1, pan=-0.2, echoes=4)
@bed('a-whale', 44.0, 64)      # the deep sea: a whale calls, slowly, upward, and again; a long time later it is answered from further off
def _(M):
    M.floor(lp(noise(M), 180), -46)
    whale(M, 2.0, 180, 270, 3.4, pan=-0.3); whale(M, 6.2, 262, 220, 2.4, db=-3, pan=-0.3); whale(M, 22.0, 147, 196, 3.8, db=-8, pan=0.4); whale(M, 33.0, 220, 294, 3.0, db=-5, pan=-0.2)
@bed('a-stars', 40.0, 65)      # stars coming out: tiny high notes in ones and twos and threes, in different corners, a great deal of dark between
def _(M):
    r = M.rng; scale = ['D6', 'E6', 'F#6', 'A6', 'B6', 'D7']
    for t0, k, pan in ((1.0, 2, -0.5), (8.0, 3, 0.4), (16.5, 1, 0.0), (22.0, 3, -0.3), (30.0, 2, 0.5), (35.0, 1, -0.1)):
        for j in range(k): M.note('celesta' if (j + k) % 2 else 'glock', t0 + j * float(r.uniform(0.25, 0.6)), 1.0, scale[int(r.integers(0, 6))], int(r.integers(20, 32)), db=-10, pan=pan + float(r.uniform(-0.15, 0.15)), send=1.1, tail=3.0)
@bed('a-tanpura', 36.0, 66)    # a tanpura's four strings, very slowly, once round and then once more: the fifth, the octave twice, the low one
def _(M):
    for t0 in (0.6, 18.6):
        for k, (p, v) in enumerate((('A3', 38), ('D4', 36), ('D4', 32), ('D3', 40))): M.note('sitar', t0 + k * 2.6, 3.0, p, v, db=-8, pan=-0.2 + 0.13 * k, send=0.9, tail=4.0)
@bed('a-banjo', 36.0, 67)      # a banjo on somebody's porch: three notes picked slowly, a pause while they think of the next three
def _(M):
    for t0, ps in ((0.7, ('D3', 'A3', 'F#4')), (11.0, ('D3', 'B3', 'G4')), (22.0, ('A3', 'E4', 'A4')), (30.5, ('D4',))):
        for k, p in enumerate(ps): ring(M, 'banjo', t0 + k * 0.5, p, 36 - k * 2, db=-10, pan=0.25, hold=2.0)
@bed('a-snow', 40.0, 68)       # snow: celesta notes coming down one at a time, each a little to one side of the last, and settling
def _(M):
    for i, (t, p) in enumerate(((0.8, 'D6'), (4.6, 'B5'), (9.0, 'A5'), (14.5, 'F#5'), (21.0, 'E6'), (25.0, 'D6'), (29.8, 'A5'), (35.0, 'D5'))): ring(M, 'celesta', t, p, 30 - (i % 4) * 2, db=-8, pan=(-0.4, -0.15, 0.1, 0.35, 0.4, 0.15, -0.1, -0.3)[i], hold=2.5)
@bed('a-valley', 44.0, 69)     # a horn across a valley: two notes up, and the hills give them back twice, fainter; later it calls again, and ends lower
def _(M):
    for t, a, b in ((1.5, 'D4', 'A4'), (22.0, 'A3', 'F#4')):
        for k in range(3): M.note('horn', t + k * 2.6, 0.8, a, 34, db=-14 - 9 * k, pan=(-0.3, 0.4, -0.5)[k], send=1.2 + 0.5 * k, tail=0.8); M.note('horn', t + 0.9 + k * 2.6, 1.4, b, 32, db=-14 - 9 * k, pan=(-0.3, 0.4, -0.5)[k], send=1.2 + 0.5 * k, tail=1.0)
    M.note('horn', 35.0, 3.0, 'D4', 30, db=-16, pan=-0.3, send=1.4, tail=1.5)
@bed('a-harmonica', 38.0, 70)  # a harmonica somewhere behind you: two notes leaning into each other, a long quiet, three more
def _(M):
    for t, p, d in ((1.0, 'A4', 1.2), (2.1, 'B4', 2.2), (15.0, 'F#4', 1.0), (16.0, 'E4', 0.9), (16.9, 'D4', 2.6), (28.5, 'A4', 0.8), (29.3, 'F#4', 2.8)): M.note('harmonica', t, d, p, 28, db=-12, pan=-0.3, send=1.3, tail=0.8)
@bed('a-dawn', 44.0, 71)       # first light, for the wait while it wakes: one synthesiser chord opening over a long time, the theme's four notes put into it one by one, a bird far off
def _(M):
    for pan in (-0.4, 0.4): synth(M, 0.5, ('D2', 'A2', 'F#3', 'A3'), 28.0, db=-13, pan=pan, attack=8.0, release=6.0)
    for t, p in ((6.0, 'D5'), (12.0, 'F#5'), (18.0, 'A5'), (24.0, 'D6')): ring(M, 'celesta', t, p, 30, db=-9, pan=0.2, hold=3.0, echo=1.2)
    for t in (33.0, 36.5): M.note('ocarina', t, 0.18, 'A6', 26, db=-20, pan=0.5, send=1.5, tail=0.3); M.note('ocarina', t + 0.25, 0.3, 'F#6', 24, db=-20, pan=0.5, send=1.5, tail=0.4)

# ---- more motifs, for the earned moments: "save the real musical ... that can have its own set of motifs. That could be different instruments at different times. It could be a
# guitar sometimes, it could be more atmospheric synths, cosmic stuff sometimes." New colours here: steel guitar, synthesiser, sonar and whale, koto, steel pan, banjo, brass with a sense of humour.
@motif('cosmic', 5.2)       # space: a far choir opens a fifth, three crystal notes fall through it, one soft ping goes off into the distance
def _(M):
    for p in ('D3', 'A3', 'E4'): M.note('space', 0.0, 3.6, p, 44, db=-8, send=0.7, tail=1.4)
    for i, p in enumerate(('A6', 'E6', 'D6')): M.note('crystal', 0.9 + i * 0.45, 1.2, p, 50, db=-8, pan=0.3 - 0.3 * i, send=0.6)
    ping(M, 2.6, 1174.7, db=-6, pan=0.2, echoes=2, gap=0.7)
@motif('bloom', 4.8)        # something opens: a synthesiser chord unfolding from dark to bright, a harp climbing through it, a bell at the top
def _(M):
    for pan in (-0.4, 0.4): synth(M, 0.0, ('D3', 'A3', 'F#4'), 2.4, db=-5, pan=pan, attack=1.4, release=2.2, bright=1.6)
    for i, p in enumerate(('D4', 'F#4', 'A4', 'D5', 'F#5', 'A5')): M.note('harp', 0.5 + i * 0.2, 1.4, p, 54 + i * 3, db=-6, pan=-0.3 + 0.12 * i)
    M.note('glock', 1.9, 1.6, 'D6', 56, db=-9, pan=0.3, send=0.5)
@motif('strum', 3.2)        # an open steel-string chord strummed once, bright, and two notes picked out of it
def _(M):
    for i, p in enumerate(('D3', 'A3', 'D4', 'F#4', 'A4', 'E5')): M.note('steel', i * 0.035, 2.4, p, 66 + i * 2, db=-5, pan=-0.15, send=0.35)
    M.note('steel', 1.0, 0.8, 'A4', 62, db=-4, pan=0.15); M.note('steel', 1.4, 1.6, 'D5', 66, db=-4, pan=0.15)
@motif('spark', 2.2)        # electricity: four bright blips leaping up faster and faster, a crackle of crystal at the top
def _(M):
    t = 0.0
    for i, p in enumerate(('D5', 'A5', 'D6', 'A6')): M.note('bright', t, 0.14, p, 76, db=-6, pan=-0.3 + 0.2 * i, send=0.3, tail=0.4); t += 0.2 - i * 0.04
    for i, p in enumerate(('E7', 'D7', 'A6')): M.note('crystal', t + 0.05 + i * 0.07, 0.6, p, 56, db=-9, pan=0.3, send=0.5)
@motif('tada', 2.6)         # a very small fanfare: a muted trumpet's ta-da, a pluck under it and a bell on top, pleased with itself
def _(M):
    M.note('trumpet', 0.0, 0.16, 'A4', 80, db=-2, pan=-0.1, tail=0.2); M.note('trumpet', 0.2, 1.1, 'D5', 88, db=-1, pan=-0.1, tail=0.5); M.note('pizz', 0.2, 0.6, 'D3', 78, db=-5); M.note('pizz', 0.2, 0.6, 'A3', 70, db=-7); M.note('glock', 0.24, 1.4, 'F#6', 60, db=-9, pan=0.3, send=0.5)
@motif('oops', 2.4)         # not quite: a tuba sits down a good deal lower than it meant to, and a woodblock looks the other way
def _(M):
    M.note('tuba', 0.0, 0.3, 'A2', 76, db=-6, tail=0.2); M.note('tuba', 0.36, 0.9, 'Eb2', 80, db=-5, tail=0.5); M.note('woodblock', 1.1, 0.1, 'A5', 60, db=-12, pan=0.3); M.note('woodblock', 1.28, 0.1, 'A5', 48, db=-14, pan=0.3)
@motif('hmm', 3.0)          # thinking it over: a bassoon turns two notes round and stops on a third, a pluck agreeing quietly
def _(M):
    M.note('bassoon', 0.0, 0.5, 'D3', 62, db=-6, pan=-0.1, tail=0.3); M.note('bassoon', 0.55, 0.5, 'F3', 60, db=-6, pan=-0.1, tail=0.3); M.note('bassoon', 1.1, 1.3, 'E3', 64, db=-6, pan=-0.1, tail=0.6); M.note('pizz', 1.9, 0.5, 'A2', 60, db=-8, pan=0.2)
@motif('faraway', 4.6)      # another country: a koto steps down five notes and a bamboo flute breathes one long note over the end
def _(M):
    for i, p in enumerate(('A4', 'F#4', 'E4', 'D4', 'B3')): M.note('koto', i * 0.32, 1.6, p, 66 - i * 2, db=-3, pan=-0.2, send=0.4)
    M.note('koto', 1.75, 2.0, 'D4', 60, db=-4, pan=-0.2, send=0.4); M.note('shaku', 1.5, 2.2, 'A4', 50, db=-10, pan=0.3, send=0.7, tail=0.9)
@motif('ocean', 5.4)        # the sea: one wave coming in under low strings, a harp running up the beach with it and back
def _(M):
    M.raw(surf(M, 1.8, 3.2), 0.0, db=-4, send=0.3)
    for p in ('D2', 'A2'): M.note('strings', 0.2, 3.0, p, 44, db=-10, send=0.5)
    for i, p in enumerate(('D4', 'A4', 'D5', 'F#5', 'A5', 'F#5', 'D5')): M.note('harp', 0.9 + i * 0.16, 1.2, p, 54 + (3 - abs(3 - i)) * 4, db=-6, pan=-0.3 + 0.1 * i)
@motif('alive', 3.6)        # a living thing: two soft heartbeats on a drum, warm strings breathing in over them, one harp note
def _(M):
    for t in (0.0, 1.0): M.note('taiko', t, 0.2, 'D2', 56, db=-10, tail=0.4); M.note('taiko', t + 0.24, 0.2, 'D2', 44, db=-12, tail=0.4)
    for p in ('D3', 'A3', 'F#4'): M.note('strings', 0.9, 2.0, p, 44, db=-9, send=0.5)
    M.note('harp', 1.9, 1.2, 'A5', 50, db=-8, pan=0.3)
@motif('shine', 3.4)        # light: a bright held chord, and a glockenspiel scattering upward through it like sun on water
def _(M):
    for p in ('D4', 'A4', 'F#5'): M.note('bright', 0.0, 2.0, p, 50, db=-10, send=0.5, tail=1.0)
    for i, p in enumerate(('A5', 'D6', 'F#6', 'A6', 'D7', 'F#7')): M.note('glock', 0.3 + i * 0.13, 1.2, p, 50 + i * 3, db=-9, pan=-0.4 + 0.16 * i, send=0.5)
@motif('swing', 3.8)        # a neat trick: a double bass walks four steps and a vibraphone lands a cool chord just after the last
def _(M):
    for i, p in enumerate(('D2', 'F#2', 'A2', 'B2')): M.note('bass', i * 0.4, 0.36, p, 78, db=-4, pan=-0.15, send=0.2, tail=0.3)
    M.note('bass', 1.6, 1.2, 'D3', 80, db=-4, pan=-0.15, send=0.2)
    for p in ('F#4', 'A4', 'C#5', 'E5'): M.note('vibes', 1.82, 1.6, p, 58, db=-7, pan=0.25, send=0.45)
@motif('folk', 3.4)         # home-made: a banjo roll over one chord and a harmonica leaning on a single note
def _(M):
    for i, p in enumerate(('D3', 'A3', 'D4', 'F#4', 'A3', 'D4', 'F#4', 'A4')): M.note('banjo', i * 0.14, 0.8, p, 62 + (i % 4) * 3, db=-8, pan=-0.25, send=0.3)
    M.note('harmonica', 0.9, 1.5, 'A4', 50, db=-9, pan=0.3, send=0.5, tail=0.6)
@motif('breezy', 3.0)       # nothing to it: somebody whistles five easy notes and is gone
def _(M):
    for t, p, d in ((0.0, 'A5', 0.22), (0.26, 'B5', 0.2), (0.5, 'D6', 0.3), (0.86, 'B5', 0.2), (1.1, 'A5', 0.9)): M.note('whistle', t, d, p, 56, db=-12, pan=0.2, send=0.6, tail=0.3)
    M.note('pizz', 0.0, 0.5, 'D3', 60, db=-8, pan=-0.2); M.note('pizz', 1.1, 0.5, 'D3', 56, db=-9, pan=-0.2)
@motif('lullaby', 4.6)      # small and asleep: a music box in three, six notes rocking, the last left to ring
def _(M):
    for i, p in enumerate(('F#5', 'A5', 'D6', 'B5', 'A5', 'F#5')): M.note('musicbox', i * 0.42, 1.2, p, 56 - (i % 3) * 5, db=-5, pan=0.15, send=0.5)
    M.note('musicbox', 2.6, 1.8, 'D5', 50, db=-5, pan=0.15, send=0.6); M.note('pad', 0.0, 3.2, 'D3', 30, db=-12, send=0.6)
@motif('night', 4.8)        # after dark: an electric piano's soft chord, crickets for a moment, one high note
def _(M):
    for k, p in enumerate(('B2', 'F#3', 'D4', 'A4', 'C#5')): M.note('epiano', k * 0.12, 3.0, p, 52 - k * 2, db=-6, pan=-0.3 + 0.15 * k, send=0.5)
    M.raw(chirps(M, 3.2, 2), 0.8, db=-16, send=0.3); M.note('epiano', 2.4, 1.6, 'F#5', 44, db=-8, pan=0.3, send=0.6)
@motif('heavy', 3.6)        # weight: a drum roll swelling into one great stroke, a tuba and low strings landing with it
def _(M):
    for i in range(10): M.note('timpani', i * 0.085, 0.2, 'D2', 30 + i * 5, db=-14, tail=0.3)
    M.note('timpani', 0.9, 1.5, 'D2', 100, db=-5); M.note('tuba', 0.9, 1.4, 'D2', 80, db=-6, tail=0.6)
    for p in ('D2', 'A2'): M.note('strings', 0.9, 1.8, p, 70, db=-8, send=0.5)
@motif('deep', 5.0)         # far underneath: a sonar ping and its echoes, a whale turning one slow note upward
def _(M):
    M.note('pad', 0.0, 4.0, 'D2', 40, db=-8, send=0.6); ping(M, 0.2, 880.0, pan=-0.2, echoes=2, gap=0.8); whale(M, 1.6, 196, 262, 2.6, pan=0.3)
@motif('sunny', 3.2)        # warm weather: a steel pan skipping up a major chord and rolling on the top note
def _(M):
    for i, p in enumerate(('D4', 'F#4', 'A4', 'D5')): M.note('steeldrum', i * 0.2, 0.6, p, 66 + i * 3, db=-6, pan=-0.2 + 0.12 * i, send=0.4)
    for k in range(6): M.note('steeldrum', 0.84 + k * 0.09, 0.5, 'F#5', 58 + k * 3, db=-8, pan=0.25, send=0.45)
    M.note('bass', 0.0, 0.5, 'D2', 70, db=-6); M.note('bass', 0.8, 0.8, 'A2', 66, db=-6)
@motif('street', 3.8)       # a city corner: an accordion's two bars of waltz, oom-pah-pah, the tune turning on top and landing
def _(M):
    for t0, low, ch in ((0.0, 'D2', ('F#3', 'A3', 'D4')), (1.08, 'A2', ('G3', 'A3', 'C#4'))):
        M.note('bass', t0, 0.3, low, 72, db=-5, tail=0.3)
        for t in (t0 + 0.36, t0 + 0.72):
            for p in ch: M.note('accordion', t, 0.2, p, 54, db=-11, pan=-0.2, tail=0.2)
    for t, p, d in ((0.0, 'A5', 0.34), (0.36, 'F#5', 0.34), (0.72, 'D5', 0.34), (1.08, 'E5', 0.34), (1.44, 'G5', 0.34), (1.8, 'C#5', 0.34), (2.16, 'D5', 1.2)): M.note('accordion', t, d, p, 60, db=-6, pan=0.2, send=0.4, tail=0.3)
    M.note('bass', 2.16, 0.8, 'D2', 72, db=-5)
@motif('eerie', 3.8)        # strange but true: a thin tone sliding up like the question mark in an old film, a celesta picking out a minor third under it
def _(M):
    whale(M, 0.0, 587.3, 880.0, 2.4, db=-6, pan=0.2)
    for t, p, d in ((0.6, 'D5', 1.0), (1.1, 'F5', 1.0), (1.6, 'D5', 1.6)): M.note('celesta', t, d, p, 54, db=-6, pan=-0.3, send=0.5)


# ---- atmospheres with more players in them (6 Dec, after run 25: "more atmospheric tracks, very different types of sounds ... some of them could have a little more instrumentation ... a little more musicality can be fine ... not every time"): small bands playing slowly, each a different kind of music
def chord(M, inst, t, dur, ps, vel=40, db=-10, pan=0.0, send=0.5, roll=0.0, tail=None):
    for k, p in enumerate(ps): M.note(inst, t + k * roll, dur, p, vel - k, db=db, pan=pan + 0.12 * (k - (len(ps) - 1) / 2), send=send, tail=tail)
@bed('a-waltz', 42.0, 61)     # a music box waltz: a plucked bass on one, a harp on two and three, the tune taking its time; the last bars are the band alone
def _(M):
    b = 0.62; bars = (('D2', ('F#3', 'A3')), ('D2', ('F#3', 'A3')), ('G2', ('G3', 'B3')), ('D2', ('F#3', 'A3')), ('B1', ('F#3', 'B3')), ('E2', ('G3', 'B3')), ('A1', ('G3', 'C#4')), ('D2', ('F#3', 'A3')))
    for i in range(20):
        low, dy = bars[i % 8]; t = 0.4 + i * 3 * b; q = 0 if i < 16 else (i - 15) * 4
        M.note('pizz', t, 0.5, low, 50 - q, db=-9, pan=-0.15, send=0.4)
        for k in (1, 2): chord(M, 'harp', t + k * b, 0.6, dy, 34 - q, db=-14, pan=0.2, roll=0.03)
    M.line('musicbox', 0.4, b, 'F#5:2 A5 | D6:3 | B5:2 G5 | A5:3 | F#5 E5 D5 | E5:2 G5 | A5:2 C#5 | D5:3 | A5:2 F#5 | D5:3 | G5 B5 D6 | A5:3 | B5 A5 F#5 | E5:2 G5 | F#5 E5 C#5 | D5:3', vel=46, db=-7, pan=0.1, send=0.6)
@bed('a-bossa', 40.0, 62)     # a quiet bossa: a nylon guitar's chords off the beat, a soft bass on one and three, a flute that comes in late and leaves early
def _(M):
    b = 0.5; CH = {'D': ('D2', 'A2', ('F#3', 'A3', 'C#4')), 'Em': ('E2', 'B2', ('G3', 'B3', 'D4')), 'A': ('A1', 'E2', ('G3', 'C#4', 'E4')), 'Bm': ('B1', 'F#2', ('A3', 'D4', 'F#4')), 'G': ('G2', 'D2', ('F#3', 'B3', 'D4')), 'F#m': ('F#2', 'C#2', ('E3', 'A3', 'C#4'))}
    for i, c in enumerate('D D Em A D Bm Em A G G F#m Bm Em A D D D D'.split()):
        lo, fi, ch = CH[c]; t = 0.3 + i * 4 * b; q = 0 if i < 16 else 8
        M.note('bass', t, 0.8, lo, 52 - q, db=-9, send=0.2, tail=0.4); M.note('bass', t + 2 * b, 0.7, fi, 46 - q, db=-10, send=0.2, tail=0.4)
        for off in (0.5, 1.5, 3.0): chord(M, 'guitar', t + off * b, 0.35, ch, 40 - q, db=-12, pan=-0.25, send=0.35, roll=0.012, tail=0.5)
    M.line('flute', 0.3, b, 'r:8 | B4:3 D5 | C#5:4 | A4:2 F#4:2 | r F#4 A4 D5 | B4:3 G4 | E4:4 | F#5:3 D5 | B4:4 | A4:3 C#5 | D5:4 | G4:2 B4:2 | A4:2 E4:2 | F#4:4', vel=44, db=-9, pan=0.25, send=0.6)
@bed('a-lofi', 42.0, 63)      # late and slow: an electric piano's four soft chords, a bass that leans into each, a vibraphone thinking aloud on top
def _(M):
    b = 0.78; prog = (('D2', ('F#3', 'A3', 'C#4', 'E4')), ('B1', ('A3', 'D4', 'F#4', 'C#5')), ('G2', ('F#3', 'B3', 'D4', 'A4')), ('A1', ('G3', 'B3', 'D4', 'E4')))
    for i in range(12):
        lo, ch = prog[i % 4]; t = 0.3 + i * 4 * b; q = 0 if i < 11 else 8
        chord(M, 'epiano', t, 3.6 * b, ch, 40 - q, db=-11, pan=-0.1, send=0.5, roll=0.05)
        M.note('bass', t, 1.6, lo, 54 - q, db=-8, send=0.2, tail=0.5); M.note('bass', t + 2.5 * b, 0.4, prog[(i + 1) % 4][0], 40 - q, db=-12, send=0.2, tail=0.3)
    M.line('vibes', 0.3, b, 'r:4 | r:2 A5 F#5 | E5:3 r | r D5 E5 F#5 | A5:4 | r:4 | B5:1.5 A5:1.5 F#5 | E5:2 D5:2 | r:4 | r:2 F#5 A5 | B5:3 A5 | F#5:4', vel=40, db=-9, pan=0.3, send=0.65)
@bed('a-pastoral', 44.0, 64)  # a field in the morning: a harp rolling slowly through four chords, strings under it, a clarinet with a tune and an oboe that answers
def _(M):
    b = 0.36; arps = (('D3', 'A3', 'D4', 'F#4', 'A4', 'F#4', 'D4', 'A3'), ('B2', 'F#3', 'B3', 'D4', 'F#4', 'D4', 'B3', 'F#3'), ('G2', 'D3', 'G3', 'B3', 'D4', 'B3', 'G3', 'D3'), ('A2', 'E3', 'A3', 'C#4', 'E4', 'C#4', 'A3', 'E3'))
    pads = (('D3', 'A3', 'F#4'), ('B2', 'F#3', 'D4'), ('G2', 'D3', 'B3'), ('A2', 'E3', 'C#4'))
    for i in range(14):
        t = 0.3 + i * 8 * b; q = 0 if i < 12 else 10
        for k, p in enumerate(arps[i % 4]): M.note('harp', t + k * b, 0.8, p, 40 - q - (k % 2) * 4, db=-11, pan=-0.3 + 0.07 * k, send=0.5)
        chord(M, 'strings', t, 8 * b, pads[i % 4], 30 - q, db=-17, send=0.7, tail=1.2)
    M.line('clarinet', 0.3 + 16 * b, 2 * b, 'F#4:2 A4 D5 | C#5:3 B4 | A4:2 B4 G4 | A4:4 | r:8 | D5:2 F#5 E5 | D5:3 B4 | G4:2 A4 B4 | A4:4', vel=46, db=-8, pan=0.2, send=0.55)
    M.line('oboe', 0.3 + 48 * b, 2 * b, 'r:2 E5 F#5 | D5:3 r | r:8 | r:8 | r:2 C#5 E5 | D5:4', vel=38, db=-12, pan=-0.3, send=0.6)
@bed('a-gamelan', 40.0, 65)   # bronze and wood: a marimba's pattern going round, a vibraphone half as fast against it, a glockenspiel on the turns, a gong under everything
def _(M):
    b = 0.3; pat = ('D4', 'E4', 'A4', 'G4', 'E4', 'A4', 'B4', 'G4'); slow = ('D5', 'B4', 'A4', 'B4', 'E5', 'D5', 'B4', 'A4')
    for i in range(120):
        t = 0.3 + i * b; q = max(0, i - 104)
        if i >= 8: M.note('marimba', t, 0.3, pat[i % 8], 42 - q - (0 if i % 4 == 0 else 6), db=-11, pan=-0.3, send=0.4)
        if i >= 24 and i % 2 == 0 and i < 112: M.note('vibes', t, 0.9, slow[(i // 2) % 8], 36, db=-13, pan=0.3, send=0.6)
        if i >= 40 and i % 16 == 12 and i < 104: M.note('glock', t, 0.6, ('D6', 'E6', 'A5', 'B5')[(i // 16) % 4], 30, db=-17, pan=0.1, send=0.7)
    for k in range(4): bowl(M, 0.3 + k * 32 * b, hz('D2'), db=-2 if k else 0, dur=9.0)
@bed('a-clockwork', 38.0, 66) # a clockmaker's bench: a woodblock ticking, a plucked bass stepping, a glockenspiel and a music box trading a small tune, a bassoon clearing its throat
def _(M):
    b = 0.5
    for i in range(72):
        t = 0.3 + i * b; q = max(0, i - 62) * 2
        M.note('woodblock', t, 0.08, 'A5' if i % 2 == 0 else 'E5', 26 - min(q, 14), db=-20, pan=0.35 if i % 2 else -0.35, send=0.3, tail=0.2)
        if i % 2 == 0 and i >= 4: M.note('pizz', t, 0.4, ('D3', 'A2', 'B2', 'F#2', 'G2', 'D3', 'A2', 'A2')[(i // 2) % 8], 46 - q, db=-10, pan=-0.1, send=0.4)
    M.line('glock', 0.3 + 8 * b, b, 'D6 r F#6 r | A6:2 r:2 | r:8 | B5 r D6 r | F#6:2 r:2 | r:8 | A5 D6 F#6 A6 | r:4 | r:8 | F#6 r D6 r | A5:2 r:2', vel=34, db=-13, pan=0.25, send=0.6)
    M.line('musicbox', 0.3 + 16 * b, b, 'A5 F#5 D5 r | r:4 | r:8 | G5 E5 D5 r | r:4 | r:8 | r:8 | F#5 E5 D5:2', vel=42, db=-9, pan=-0.25, send=0.55)
    for k, p in ((14, 'D2'), (38, 'A1'), (39, 'D2'), (60, 'D2')): M.note('bassoon', 0.3 + k * b, 0.45, p, 50, db=-12, pan=0.1, send=0.4, tail=0.3)
@bed('a-highland', 44.0, 67)  # an air from the hills: an accordion holding two notes like pipes, a tin whistle in no hurry, a harp marking the bars
def _(M):
    b = 0.72
    for t, d in ((0.3, 20.0), (21.5, 17.0)):
        for p, v in (('D3', 30), ('A3', 28)): M.note('accordion', t, d, p, v, db=-17, pan=-0.2, send=0.6, tail=1.5)
    for i in range(13): chord(M, 'harp', 0.3 + i * 4 * b, 1.6, (('D3', 'A3', 'F#4'), ('G2', 'D3', 'B3'), ('D3', 'A3', 'F#4'), ('A2', 'E3', 'C#4'))[i % 4], 36, db=-12, pan=0.25, roll=0.06)
    M.line('whistle', 0.3 + 4 * b, b, 'A5:1.5 B5:.5 A5 F#5 | D5:3 E5 | F#5:1.5 A5:.5 B5 A5 | F#5:2 E5:2 | r:4 | D6:1.5 B5:.5 A5 F#5 | E5:2 F#5 A5 | B5:1.5 A5:.5 F#5 E5 | D5:4 | r:4 | F#5 A5 D6:2 | A5:4', vel=44, db=-9, pan=0.1, send=0.65)
@bed('a-caravan', 44.0, 68)   # a long road east: a sitar's low string and its fifth for a drone, a bamboo flute in an old mode, a drum a long way behind
def _(M):
    for i in range(11):
        t = 0.4 + i * 3.8; M.note('sitar', t, 3.0, 'D3', 40 - (i > 8) * 8, db=-11, pan=-0.2, send=0.6, tail=2.5); M.note('sitar', t + 1.9, 2.5, 'A3' if i % 3 else 'D4', 32, db=-14, pan=0.15, send=0.65, tail=2.5)
        if 1 < i < 10:
            for k, v in ((0, 34), (0.45, 22), (1.9, 28)): M.note('taiko', t + k, 0.3, 'D2', v, db=-22, pan=0.4, send=0.8, tail=0.6)
    M.line('shaku', 4.2, 0.8, 'D5:3 Eb5 | F#5:2 G5 A5 | Bb5:1.5 A5:.5 G5 F#5 | G5:4 | r:6 | A5:2 Bb5 C6 | D6:3 C6 | Bb5 A5 G5 F#5 | Eb5:1.5 F#5:.5 Eb5:2 | D5:4', vel=44, db=-9, pan=0.2, send=0.7)
@bed('a-tide', 44.0, 69)      # slow machines: an old synthesiser breathing four chords, a glassy arpeggio climbing through each, a ping far out
def _(M):
    for i, ch in enumerate((('D3', 'A3', 'F#4', 'C#5'), ('B2', 'F#3', 'D4', 'A4'), ('G2', 'D3', 'B3', 'F#4'), ('A2', 'E3', 'C#4', 'G4'))):
        t = 0.3 + i * 10.0; synth(M, t, ch[:3], 9.0, db=-6, attack=3.0, release=4.0, bright=0.8)
        for k, p in enumerate(ch + (ch[1], ch[2])):
            if i > 0 or k > 1: M.note('echoes', t + 2.0 + k * 0.9, 1.4, m(p) + 12, 32, db=-14, pan=-0.35 + 0.14 * k, send=0.75, tail=2.0)
    ping(M, 16.0, 1174.7, db=-8, pan=0.4, echoes=3, gap=1.3); ping(M, 36.0, 880.0, db=-10, pan=-0.4, echoes=2, gap=1.5)
@bed('a-club', 40.0, 70)      # the last set of the night: a bass walking, an electric piano on two and four, a vibraphone playing as little as it can
def _(M):
    b = 0.66; walk = 'E2 G2 B2 D3 A2 C#3 E3 G2 D2 F#2 A2 B2 B2 A2 F#2 D#2'.split(); comp = (('G3', 'B3', 'D4'), ('G3', 'C#4', 'E4'), ('F#3', 'A3', 'C#4'), ('A3', 'D#4', 'F#4'))
    for i in range(56):
        t = 0.3 + i * b + (0.07 if i % 2 else 0); q = max(0, i - 50) * 3
        M.note('bass', t, 0.5, walk[i % 16], 54 - q, db=-8, send=0.2, tail=0.35)
        if i % 4 in (1, 3) and i >= 8: chord(M, 'epiano', t, 0.35, comp[(i // 4) % 4], 36 - q, db=-13, pan=-0.3, send=0.45, tail=0.5)
    M.line('vibes', 0.3 + 16 * b, b, 'r B5:2 A5 | G5:3 r | r:2 F#5 A5 | r:4 | D6:1.5 B5:1.5 G5 | E5:4 | r F#5 E5 D5 | r:4 | r:2 B5 D6 | C#6:3 r', vel=40, db=-9, pan=0.3, send=0.65)
@bed('a-phase', 40.0, 71)     # two marimbas with the same twelve notes, one a hair slower, sliding apart; a bowed pad holding still under them
def _(M):
    pat = ('E4', 'F#4', 'B4', 'C#5', 'D5', 'F#4', 'E4', 'C#5', 'B4', 'F#4', 'D5', 'C#5')
    for b, pan in ((0.24, -0.4), (0.2424, 0.4)):
        for i in range(int(35.0 / b)):
            fade = min(1.0, i / 16.0, (35.0 - i * b) / 4.0); M.note('marimba', 1.0 + i * b, 0.25, pat[i % 12], int(24 + 16 * fade), db=-13, pan=pan, send=0.4)
    for t, ps in ((0.3, ('E2', 'B2')), (18.0, ('D2', 'A2'))):
        for p in ps: M.note('bowed', t, 16.0, p, 28, db=-18, send=0.7, tail=3.0)
@bed('a-adagio', 46.0, 72)    # four strings: three plucking a slow figure, a cello singing over them, all of it leaning toward home
def _(M):
    b = 0.8; prog = (('D3', 'A3', 'F#4'), ('B2', 'F#3', 'D4'), ('G2', 'G3', 'B3'), ('A2', 'E3', 'C#4'), ('F#2', 'A3', 'C#4'), ('G2', 'B3', 'D4'), ('A2', 'G3', 'C#4'), ('D3', 'A3', 'F#4'))
    for i in range(13):
        t = 0.4 + i * 4 * b; ch = prog[i % 8]; q = 0 if i < 12 else 8
        for k, p in enumerate((ch[0], ch[1], ch[2], ch[1])): M.note('pizz', t + k * b, 0.5, p, 44 - q - (4 if k else 0), db=-11, pan=(-0.3, 0.0, 0.3, 0.0)[k], send=0.45)
        if i % 2 == 0: chord(M, 'strings', t, 7.6 * b, (ch[0], ch[2]), 26, db=-19, send=0.7, tail=1.5)
    M.line('cello', 0.4 + 8 * b, b, 'F#3:3 A3 | D4:4 | B3:2 A3 G3 | A3:4 | C#4:3 A3 | B3:2 D4:2 | C#4:2 E4 A3 | D4:6 r:2 | A3:3 F#3 | D3:4', vel=48, db=-8, pan=0.1, send=0.55)
@bed('a-toybox', 38.0, 73)    # toys marching very slowly: a celesta with the tune, a xylophone copying the ends of it, plucked strings keeping step, a bassoon bringing up the rear
def _(M):
    b = 0.56
    for i in range(60):
        t = 0.3 + i * b; q = max(0, i - 52) * 3; dom = (i // 8) % 4 == 3
        if i % 2 == 0: M.note('pizz', t, 0.35, (('A2', 'E2') if dom else ('D3', 'A2'))[(i // 2) % 2], 44 - q, db=-11, pan=-0.2, send=0.4)
        elif i >= 8: chord(M, 'pizz', t, 0.25, ('E4', 'G4') if dom else ('F#4', 'A4'), 32 - q, db=-15, pan=0.2, send=0.4)
    M.line('celesta', 0.3 + 8 * b, b, 'D5 D5 F#5 A5 | B5:2 A5:2 | G5 G5 B5 G5 | A5:4 | r:8 | D5 F#5 A5 D6 | B5:2 G5:2 | A5 G5 F#5 E5 | D5:4', vel=44, db=-8, pan=0.15, send=0.55)
    M.line('xylo', 0.3 + 14 * b, b, 'A5 F#5 | r:6 A5 A5 | r:22 | G5 E5 | r:6 D5:2', vel=36, db=-14, pan=-0.35, send=0.5)
    M.line('bassoon', 0.3 + 24 * b, b, 'D3:2 A2:2 | r:20 | A2 A2 D3:2', vel=46, db=-12, pan=0.3, send=0.4, tail=0.3)
@bed('a-campfire', 42.0, 74)  # a guitar picked by a fire: thumb on the low strings, fingers on the high ones, a harmonica with half a tune, a banjo answering once
def _(M):
    b = 0.34; shapes = (('D3', 'A3', 'D4', 'F#4'), ('D3', 'A3', 'D4', 'F#4'), ('G2', 'B3', 'D4', 'G4'), ('D3', 'A3', 'D4', 'F#4'), ('A2', 'A3', 'C#4', 'E4'), ('G2', 'B3', 'D4', 'G4'), ('D3', 'A3', 'D4', 'F#4'), ('D3', 'A3', 'D4', 'F#4'))
    for i in range(14):
        lo, a, c, d = shapes[i % 8]; t = 0.3 + i * 8 * b; q = 0 if i < 13 else 8
        for k, p in enumerate((lo, c, a, d, lo, c, a, d)): M.note('steel', t + k * b, 0.9, p, (44 if k % 4 == 0 else 34) - q, db=-11, pan=-0.2 + 0.1 * (k % 4), send=0.4, tail=1.2)
    M.line('harmonica', 0.3 + 16 * b, 2 * b, 'A4:1.5 B4:.5 D5:2 | B4:3 A4 | F#4:2 A4:2 | E4:4 | r:8 | D5:1.5 E5:.5 F#5:2 | E5:2 D5 B4 | A4:4', vel=40, db=-12, pan=0.3, send=0.6)
    M.line('banjo', 0.3 + 48 * b, b, 'r:4 D4 F#4 A4 D5 | F#5:2 D5:2 A4:4', vel=36, db=-14, pan=-0.4, send=0.5)
@bed('a-andes', 42.0, 75)     # high country: a pan flute in a minor five-note scale, a harp strummed under it, low strings like the valley floor
def _(M):
    b = 0.6
    for i in range(16):
        t = 0.3 + i * 4 * b; ch = (('B2', 'F#3', 'B3', 'D4'), ('D3', 'A3', 'D4', 'F#4'), ('E3', 'B3', 'E4', 'G4'), ('B2', 'F#3', 'B3', 'D4'))[i % 4]; q = 0 if i < 14 else 8
        chord(M, 'harp', t, 1.4, ch, 38 - q, db=-12, pan=-0.2, roll=0.07); chord(M, 'harp', t + 2.5 * b, 0.8, ch[2:], 30 - q, db=-15, pan=-0.1, roll=0.05)
        if i % 4 == 0 and i < 13: chord(M, 'strings', t, 15 * b, ('B2', 'F#3'), 26, db=-19, send=0.7, tail=1.5)
    M.line('panflute', 0.3 + 8 * b, b, 'B4:2 D5 E5 | F#5:3 E5 | D5:1.5 E5:.5 D5 B4 | A4:4 | r:4 | F#5:2 A5 B5 | A5:3 F#5 | E5:1.5 F#5:.5 E5 D5 | B4:4 | r:4 | D5 E5 F#5:2 | B4:4', vel=46, db=-8, pan=0.2, send=0.65)
@bed('a-evensong', 46.0, 76)  # a choir with no words a long way down the nave: four slow chords and home again, a bell twice
def _(M):
    for i, ch in enumerate((('D3', 'A3', 'D4', 'F#4'), ('G3', 'B3', 'D4', 'G4'), ('B2', 'F#3', 'B3', 'D4'), ('A2', 'E3', 'A3', 'C#4'), ('D3', 'A3', 'D4', 'F#4'))):
        for k, p in enumerate(ch): M.note('choir', 0.4 + i * 8.2, 7.6, p, 34 - k * 2, db=-12, pan=-0.3 + 0.2 * k, send=0.85, tail=2.5)
    for t, p in ((12.0, 'A4'), (33.0, 'D5')): ring(M, 'bells', t, p, 30, db=-14, pan=0.3, hold=3.0, echo=1.1)

INSTR = {'kalimba': (60, 96, 0), 'celesta': (60, 96, 0), 'glock': (72, 102, 0), 'musicbox': (60, 96, 0), 'marimba': (48, 84, 0), 'xylo': (60, 96, 0), 'harp': (36, 84, 0), 'pizz': (36, 72, 0), 'piano': (36, 90, 0), 'harpsichord': (48, 84, 0), 'guitar': (40, 76, 0), 'flute': (60, 90, 1), 'clarinet': (50, 80, 1), 'cello': (36, 66, 1), 'strings': (36, 84, 1),
         'vibes': (53, 89, 0), 'epiano': (36, 84, 0), 'bass': (28, 58, 0), 'steel': (40, 76, 0), 'banjo': (48, 78, 0), 'koto': (48, 84, 0), 'steeldrum': (52, 88, 0), 'bells': (48, 78, 0), 'timpani': (36, 54, 0),
         'whistle': (72, 96, 1), 'ocarina': (60, 90, 1), 'accordion': (48, 84, 1), 'trumpet': (55, 85, 1), 'tuba': (28, 58, 1), 'bassoon': (34, 64, 1), 'horn': (41, 71, 1), 'choir': (48, 78, 1)}
def samples(only=None):   # one note every six semitones for each instrument; the page bends the nearest one to the pitch it wants
    for inst, (lo, hi, long) in INSTR.items():
        if only and inst not in only: continue
        for p in range(lo, hi + 1, 6):
            x = font.note(0, PROG[inst], p, 2.6 if long else 0.5, 84, 0.5 if long else 1.9).mean(1); pk = np.abs(x).max() or 1; x = x / pk * 0.7; n = int(0.02 * SR); x[-n:] *= np.linspace(1, 0, n)
            wav = os.path.join(HERE, 'tmp.wav'); sf.write(wav, x, SR, subtype='PCM_16'); subprocess.run([FF, '-loglevel', 'error', '-y', '-i', wav, '-ac', '1', '-codec:a', 'libmp3lame', '-b:a', '56k', os.path.join(HERE, 'i-%s-%d.mp3' % (inst, p))], check=True); os.remove(wav)
        print('sampled', inst)

if __name__ == '__main__':
    what = sys.argv[1:] or ['boot', 'tutorial', 'motifs', 'samples', 'beds']
    if 'boot' in what: boot()
    if 'tutorial' in what: tutorial()
    for name, (fn, dur) in MOTIFS.items():      # 'motifs' renders them all; 'm-NAME' renders one
        if 'motifs' in what or 'm-' + name in what: M = Mix(dur); fn(M); M.out('m-' + name, target=-19.0, fade=0.5)
    if 'samples' in what: samples()
    if any(w.startswith('s-') for w in what): samples([w[2:] for w in what if w.startswith('s-')])      # 's-NAME' samples one instrument
    for name, (fn, dur, seed) in BEDS.items():  # 'beds' renders them all; 'w-NAME' renders one
        if 'beds' in what or name in what or ('atmos' in what and name.startswith('a-')): M = Mix(dur + 5.0, seed=seed); fn(M); out_loop(M, name, dur)
