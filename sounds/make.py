# sounds/make.py - the telestrator's own music, composed here note by note and played through a soundfont.
# Run with a Python that has numpy, scipy and soundfile, beside the film kit it borrows its synth and room from:
#   ../middle-aged-earth/.venv/bin/python sounds/make.py
# Writes sounds/*.mp3: boot, tutorial (a quiet loop), short motifs a watcher can call by name, and one-note samples of
# a dozen instruments (i-NAME-MIDI.mp3) from which the page plays any tune a watcher writes.
import os, sys, math, subprocess, numpy as np, scipy.signal as sg, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.join(HERE, '..', '..', 'andre-china', 'audio', 'lib'); sys.path.insert(0, KIT)
import sfsynth, room, master as mastering
SR = 48000
font = sfsynth.SF(os.path.join(HERE, '..', '..', 'middle-aged-earth', 'audio', 'sf', 'generaluser', 'GeneralUser-GS.sf2'))
FF = '/opt/homebrew/bin/ffmpeg'
PROG = {'piano': 0, 'harpsichord': 6, 'celesta': 8, 'glock': 9, 'musicbox': 10, 'vibes': 11, 'marimba': 12, 'xylo': 13, 'guitar': 24, 'cello': 42, 'pizz': 45, 'harp': 46, 'strings': 48, 'clarinet': 71, 'flute': 73, 'pad': 89, 'kalimba': 108}
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def m(name):
    if isinstance(name, (int, float)): return name
    pc = NOTE[name[0]]; i = 1
    while name[i] in '#b': pc += 1 if name[i] == '#' else -1; i += 1
    return 12 * (int(name[i:]) + 1) + pc

class Mix:
    def __init__(self, dur, seed=7):
        self.N = int(dur * SR); self.dry = np.zeros((self.N, 2), np.float32); self.wet = np.zeros((self.N, 2), np.float32); self.rng = np.random.default_rng(seed)
    def note(self, inst, t, dur, pitch, vel=64, db=0.0, pan=0.0, send=0.3, tail=None):
        long = inst in ('strings', 'pad', 'cello', 'flute', 'clarinet'); x = font.note(0, PROG[inst], m(pitch), max(dur, 0.04), int(vel), tail if tail is not None else (0.6 if long else 1.6)).mean(1)
        i0 = int((t + self.rng.normal(0, 0.004)) * SR)
        if i0 < 0 or i0 >= self.N: return
        n = min(len(x), self.N - i0); a = (pan + 1) * math.pi / 4; g = 10 ** (db / 20); st = np.stack([x[:n] * math.cos(a), x[:n] * math.sin(a)], 1) * g
        self.dry[i0:i0 + n] += st; self.wet[i0:i0 + n] += st * send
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

INSTR = {'kalimba': (60, 96, 0), 'celesta': (60, 96, 0), 'glock': (72, 102, 0), 'musicbox': (60, 96, 0), 'marimba': (48, 84, 0), 'xylo': (60, 96, 0), 'harp': (36, 84, 0), 'pizz': (36, 72, 0), 'piano': (36, 90, 0), 'harpsichord': (48, 84, 0), 'guitar': (40, 76, 0), 'flute': (60, 90, 1), 'clarinet': (50, 80, 1), 'cello': (36, 66, 1), 'strings': (36, 84, 1)}
def samples():   # one note every six semitones for each instrument; the page bends the nearest one to the pitch it wants
    for inst, (lo, hi, long) in INSTR.items():
        for p in range(lo, hi + 1, 6):
            x = font.note(0, PROG[inst], p, 2.6 if long else 0.5, 84, 0.5 if long else 1.9).mean(1); pk = np.abs(x).max() or 1; x = x / pk * 0.7; n = int(0.02 * SR); x[-n:] *= np.linspace(1, 0, n)
            wav = os.path.join(HERE, 'tmp.wav'); sf.write(wav, x, SR, subtype='PCM_16'); subprocess.run([FF, '-loglevel', 'error', '-y', '-i', wav, '-ac', '1', '-codec:a', 'libmp3lame', '-b:a', '56k', os.path.join(HERE, 'i-%s-%d.mp3' % (inst, p))], check=True); os.remove(wav)
        print('sampled', inst)

if __name__ == '__main__':
    what = sys.argv[1:] or ['boot', 'tutorial', 'motifs', 'samples']
    if 'boot' in what: boot()
    if 'tutorial' in what: tutorial()
    if 'motifs' in what:
        for name, (fn, dur) in MOTIFS.items(): M = Mix(dur); fn(M); M.out('m-' + name, target=-19.0, fade=0.5)
    if 'samples' in what: samples()
