#!/usr/bin/env python3
# tools/after.py [--save NAME] [crumbs.log [events.log]] -> the report to read after a run on the glasses, before anything else.
# It lines up what the page said about itself (crumbs.log) with what the server did (events.log) and prints, for the last session:
# how the glasses ran (frame rate, depth, microphone), the tutorial, every look in order (who took it, when its first words came,
# when each later piece went out, any filler line, any pause), what his hands did and what the glasses reported of them, and a list
# headed WORTH A LOOK of the things that have gone wrong before: late first words, a pause between pieces, the same thing answered
# twice, a pinch that just missed something he could take, a hand lost while holding, voice failures, slow frames, page errors.
# --save NAME copies crumbs.log and the session's slice of events.log to archive/runs/NAME-*.log (crumbs.log is emptied by start.sh).
# TELE_DIR=stage reads the staging logs. Nothing here leaves the Mac; the report quotes his words, so treat it like the journal.
import json, os, re, sys, time, shutil, statistics

R = os.environ.get('TELE_DIR') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[1:]
save = None
if '--save' in args:
    i = args.index('--save'); save = args[i + 1]; del args[i:i + 2]
CF = args[0] if args else os.path.join(R, 'crumbs.log')
EF = args[1] if len(args) > 1 else os.path.join(R, 'events.log')

def crumbs():
    out = []
    for l in open(CF, errors='replace'):
        m = re.match(r'(\d\d):(\d\d):(\d\d) (\{.*?\})(?: \| .*)?$', l.strip())
        if not m:
            continue
        try:
            j = json.loads(m.group(4))
        except Exception:
            continue
        out.append((int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)), j))
    return out

C = crumbs()
E = [json.loads(l) for l in open(EF, errors='replace') if l.strip().startswith('{')] if os.path.exists(EF) else []
if not C and not E:
    sys.exit('no records at ' + CF)

# the session: the last start of the page in crumbs.log that went on to be used (into the glasses, the tutorial, or a look), onward to the
# next start. Crumbs carry a time of day; events carry the full time. (Run 29: three bare page loads in a desktop browser came after the
# session on the glasses, and the report took the last of them, two seconds long, for the run. --at HH:MM picks the session running then.)
at = None
if '--at' in args:
    i = args.index('--at'); at = args[i + 1]; del args[i:i + 2]
starts = [i for i, (_, j) in enumerate(C) if j.get('step') in ('page script running',)]
segs = [C[a:b] for a, b in zip(starts, starts[1:] + [len(C)])] if starts else [C]
used = lambda sg: any(str(j.get('step', '')).startswith(('xr start', 'tutorial: ', 'picture for his mark', 'sound sent with the look', 'said without a pinch', 'hands-free: asked without a pinch', 'hands-free: first audible reply')) for _, j in sg)
if at:
    hh, mm = map(int, at.split(':'))
    pick = [sg for sg in segs if sg and sg[0][0] <= hh * 3600 + mm * 60 + 59] or segs[:1]
    C = pick[-1]
else:
    real = [sg for sg in segs if used(sg)]
    if real and real[-1] is not segs[-1]:
        print('(skipping %d later page load%s that never went into use, the last at %02d:%02d:%02d)' % (len(segs) - segs.index(real[-1]) - 1, '' if len(segs) - segs.index(real[-1]) == 2 else 's', segs[-1][0][0] // 3600, segs[-1][0][0] // 60 % 60, segs[-1][0][0] % 60))
    C = real[-1] if real else segs[-1]
ref = os.path.getmtime(CF) if os.path.exists(CF) else time.time()
if len(args) > 1 and E:
    ref = E[-1]['t']
mid = time.mktime(time.localtime(ref)[:3] + (0, 0, 0, 0, 0, -1))
def wall(sod):
    t = mid + sod
    return t - 86400 if t > ref + 3600 else t
C = [(wall(s), j) for s, j in C]
for i in range(1, len(C)):            # a session that ran past midnight
    if C[i][0] < C[i - 1][0] - 43200:
        C[i] = (C[i][0] + 86400, C[i][1])
t0 = C[0][0] - 5 if C else (E[-1]['t'] - 3600)
t1 = (C[-1][0] if C else E[-1]['t']) + 90
Es = [e for e in E if t0 <= e['t'] <= t1]
hm = lambda t: time.strftime('%H:%M:%S', time.localtime(t))
steps = lambda name: [(t, j) for t, j in C if j.get('step', '').startswith(name)]
flags = []

print('SESSION  %s to %s  (%.0f min)  %s' % (hm(t0 + 5), hm(t1 - 90), (t1 - t0 - 95) / 60, 'on the glasses' if steps('xr start') else 'in a window'))

# ---- how the glasses ran
gaps = [j['gap_s'] for _, j in steps('hands-free: first audible reply') if isinstance(j.get('gap_s'), (float, int))]
if gaps:
    print('voice    %d spoken replies, median gap %.2f s from end of speech to playback, %d began during speech' %
          (len(gaps), statistics.median(gaps), sum(g < 0 for g in gaps)))
between = [j['gap_s'] for _, j in steps('hands-free: between lines') if isinstance(j.get('gap_s'), (float, int))]
if between:
    print('         %d gaps between lines of one answer, median %.2f s, longest %.2f s' %
          (len(between), statistics.median(between), max(between)))
fr = [j for _, j in steps('frames')]
if fr:
    fps = [j['fps'] for j in fr if j.get('fps')]
    print('frames   median %d a second, lowest %d, worst single frame %d ms; depth %s' % (statistics.median(fps), min(fps), max(j.get('worst_ms', 0) for j in fr), '/'.join(sorted({str(j.get('depth')) for j in fr}))))
    if min(fps) < 45:
        flags.append('frame rate fell to %d a second (slow frames were mostly while: %s)' % (min(fps), ', '.join(sorted({k for j in fr if j.get('fps', 99) < 45 for k in (j.get('frames_slow_by') or {})}))))
mic = [j.get('step') for _, j in C if j.get('step', '').startswith('microphone')]
if any('muted' in m or 'could not' in m or 'ended' in m for m in mic):
    flags.append('microphone trouble: ' + '; '.join(sorted(set(m for m in mic if 'opened' not in m and 'first ten' not in m and 'short pieces' not in m))))
for name in ('error', 'rejection', 'session refused', 'audio element failed', 'voice clip failed', 'a look could not be sent', 'connection lost', 'transcription failed', 'company failed', 'overlay failed', 'waiting note failed'):
    for t, j in steps(name):
        flags.append('%s  page: %s  %s' % (hm(t), j.get('step'), json.dumps({k: v for k, v in j.items() if k not in ('step', 't')})[:200]))
for e in Es:
    if e['kind'] in ('eleven-failed', 'eleven-skipped', 'meanwhile-failed'):
        flags.append('%s  voice: %s (%s)' % (hm(e['t']), e['kind'], str(e.get('why'))[:120]))

for t, j in steps('voice was left turned down'):
    flags.append('%s  the voice had been left at a tenth with no pinch held, and was turned back up (%s)' % (hm(t), j.get('at')))
for e in Es:
    if e['kind'] == 'draw-refused':
        flags.append('%s  a watcher answered a look that does not exist (%s): refused' % (hm(e['t']), e.get('look')))
    if e['kind'] == 'warnings':
        for x in e.get('w', []):
            if 'item type' in x:
                flags.append('%s  %s: %s' % (hm(e['t']), e.get('look'), x[:120]))
    if e['kind'] in ('talk', 'heard') and re.search(r"can'?t hear|cannot hear|volume|louder|is it (speaking|talking)|turn it up|too quiet|so quiet", e.get('text', ''), re.I):
        flags.append('%s  someone near the glasses spoke of not hearing it: "%s"' % (hm(e['t']), e.get('text', '')[:110]))
for t, j in steps('distance measured'):
    if (j.get('measured_m') or 0) > 20:
        flags.append('%s  a measured distance of %.0f m (past twenty metres the glasses guess)' % (hm(t), j['measured_m']))
tc = [(t, j['step']) for t, j in steps('tutorial: ') if j['step'] not in ('tutorial: he let go', 'tutorial: his ring')]
rep = sum(1 for (a, x), (b, y) in zip(tc, tc[1:]) if x == y and b - a < 2.5)
if rep >= 2:
    flags.append('the tutorial showed the same correction %d times within moments of itself (a pinch flickering, or quick taps)' % (rep + 1))
if len(steps('xr start ')) and sum(1 for _, j in C if j.get('step', '').startswith('xr start') and j['step'].count(' ') == 2) > 1:
    flags.append('start was taken more than once (the camera and microphone were opened twice)')

# ---- the tutorial
tut = steps('tutorial: ')
if tut:
    print('tutorial %s: %s' % (hm(tut[0][0]), '  '.join('%s +%ds' % (j['step'][10:], t - tut[0][0]) for t, j in tut)))

# ---- every look
looks = [e for e in Es if e['kind'] == 'look']
by = lambda kind, lk: [e for e in Es if e['kind'] == kind and e.get('look') == lk]
print('\nLOOKS    %d asked, %d heard without a pinch, %d unasked glances' % (sum(e['why'] == 'ask' for e in looks), sum(e['why'] == 'heard' for e in looks), sum(e['why'] == 'glance' for e in looks)))
# An update points to the first look in a phrase even if the wearer
# spoke long enough for several intermediate sound windows.
latest = {e.get('continues') or e['look']: e['look'] for e in looks}
# Older recordings have the replacement on the glasses side only.
replaced = {j['replaces'] for _, j in steps('hands-free: asked without a pinch') if j.get('replaces')}
prev = None
for L in looks:
    lk, why = L['look'], L['why']
    dr = by('draw', lk)
    said = [d for d in dr if d.get('say')]
    if why == 'glance' and not said:
        continue
    hd = by('handed', lk)
    who = (hd[0].get('who') if hd else None) or next((d.get('who') for d in dr if d.get('who')), None) or '?'
    line = '%s  %s  %-6s watcher %s' % (hm(L['t']), lk, why, who)
    if hd and hd[0].get('behind'):
        line += '  (came in behind %s)' % hd[0]['behind']
    print(line + ('  "%s"' % L['said'][:90] if L.get('said') else ''))
    if hd and hd[0].get('hands_did'):
        print('            his hands, before it: ' + '; '.join(hd[0]['hands_did']))
    if not dr and why == 'heard':
        if latest[L.get('continues') or lk] != lk:
            print('            continued in a later update')
            continue
        if 'so_far' not in L and lk in replaced:
            print('            replaced before a reply')
            continue
    if not dr:
        print('            NO ANSWER'); flags.append('%s  %s (%s) was never answered' % (hm(L['t']), lk, why)); continue
    last_t = None
    for d in dr:
        tag = 'skipped' if d.get('skip') else 'note: ' + d['note'] if d.get('note') and not d.get('say') else '%d things' % (d.get('items') or 0)
        print('     +%5.1f  %-10s %s' % (d.get('took_s') or 0, tag, (d.get('say') or '')[:120]))
    for e in by('meanwhile', lk):
        spoken = [j for t, j in steps('meanwhile: said') if abs(t - e['t']) < 40]
        print('            filler line ready ("%s")%s' % (e.get('text', '')[:50], ': SAID, %.1f s into the pause' % spoken[0].get('gap_s', 0) if spoken else ', not needed'))
    for w in by('warnings', lk):
        for x in w.get('w', []):
            print('            server note: ' + x[:150])
    if said and why == 'ask':
        fw = said[0]['took_s'] or 0
        if fw > 16:
            flags.append('%s  %s first words sent at %.0f s' % (hm(L['t']), lk, fw))
        # a pause: the next piece went out long after the words of the one before would have ended (about 0.4 s a word)
        for a, b in zip(dr, dr[1:]):
            if a.get('say') and not a.get('skip') and b.get('took_s') and a.get('took_s'):
                quiet = b['took_s'] - a['took_s'] - 1.2 - len(a['say'].split()) * 0.4
                if quiet > 5:
                    flags.append('%s  %s about %.0f s of quiet after "%s" before the next piece' % (hm(L['t']), lk, quiet, a['say'][:40]))
    if why == 'ask' and prev and L['t'] - prev[0]['t'] < 14 and said and prev[1]:
        flags.append('%s  %s and %s: two pinches %.0f s apart were both answered in full (the second may have been a reach for something, or impatience)' % (hm(L['t']), prev[0]['look'], lk, L['t'] - prev[0]['t']))
    if why == 'ask':
        prev = (L, bool(said))

# ---- questions said near the glasses while they were in use, and whether a look carried them
qs = [e for e in Es if e['kind'] == 'talk' and '?' in e.get('text', '')]
if qs:
    print('\nQUESTIONS IN THE TALK (written down as it was said; most are between people)')
    for e in qs:
        nxt = next((L for L in looks if 0 <= L['t'] - e['t'] < 30), None)
        am = any(x['kind'] == 'asked-meanwhile' and abs(x['t'] - e['t']) < 2 for x in Es)
        fate = ('asked after the answer, as ' + nxt['look']) if am and nxt else ('then %s (%s)' % (nxt['look'], 'skipped' if all(d.get('skip') for d in by('draw', nxt['look'])) else 'answered')) if nxt else 'no look followed'
        print('  %s  "%s"  -> %s' % (hm(e['t']), e['text'][:100], fate))
        if nxt and nxt['why'] == 'ask' and not am and all(d.get('skip') for d in by('draw', nxt['look'])):
            flags.append('%s  a question was said ("%s") and the look %.0f s later was skipped: was it meant to carry it?' % (hm(e['t']), e['text'][:70], nxt['t'] - e['t']))

# ---- his hands
hand_steps = ['thing: taken in the hand', 'handle: taken', 'handle: let go', 'thing: picked up', 'thing: thrown', 'thing: landed', 'thing: blown', 'thing: perched', 'thing: touched', 'part: pulled out', 'company: touched', 'pinch: near a thing but not on it', 'pinch let go by', 'a sweep of the hand was let go by', 'handle: taken again', 'thing: held in two hands', 'thing: stretched', 'thing: a second hand took it, to stretch', 'thing: flicked', 'thing: a model became something for his hands', 'company: sipped', 'a mark while thinking waits its turn', 'picture for his mark', 'floor: something stands where a floor drawing would go']
hs = [(t, j) for t, j in C if j.get('step') in hand_steps]
if hs:
    print('\nHANDS')
    for t, j in hs:
        print('  %s  %-34s %s' % (hm(t), j['step'], json.dumps({k: v for k, v in j.items() if k not in ('step', 't')})[:150]))
    for t, j in hs:
        if j['step'] == 'pinch: near a thing but not on it' and j.get('cm', 99) < 25:
            flags.append('%s  a pinch landed %s cm from a thing he could take (its reach was %s cm) and was read as a look' % (hm(t), j.get('cm'), j.get('reach_cm')))
        if j['step'] == 'picture for his mark' and any(j2.get('step') in ('handle: let go', 'thing: picked up', 'handle: taken') and 0 <= t - t2 < 6 for t2, j2 in hs):
            flags.append('%s  a mark was drawn within six seconds of his holding a thing: perhaps his hand at play, read as a mark (run 27: a teacup lifted to his mouth)' % hm(t))
        if j['step'] == 'handle: let go' and j.get('why') == 'hand lost':
            flags.append('%s  the glasses lost his hand while he held something' % hm(t))
seen = [h for j in fr for h in (j.get('hands') or [])]
if seen:
    print('  hands as the glasses reported them (%d snapshots): joints %s, wrist turn %s, open %.2f to %.2f, palm_up %s, palm_away %s' % (len(seen), all(h.get('joints') for h in seen), all(h.get('wrist_turn') for h in seen), min(h['open'] for h in seen), max(h['open'] for h in seen),
          '%.2f to %.2f' % (min(h['palm_up'] for h in seen if h.get('palm_up') is not None), max(h['palm_up'] for h in seen if h.get('palm_up') is not None)) if any(h.get('palm_up') is not None for h in seen) else 'never known', '%.2f to %.2f' % (min(h['palm_away'] for h in seen if h.get('palm_away') is not None), max(h['palm_away'] for h in seen if h.get('palm_away') is not None)) if any(h.get('palm_away') is not None for h in seen) else 'never known'))
    if not all(h.get('joints') for h in seen):
        flags.append('the glasses gave no finger joints for some hands: fist grabs, open-hand pushes and the hand readings cannot work without them')

# ---- waiting, and wishes
wm = steps('waiting music'); co = steps('company')
if wm or co:
    print('\nWAITING  music %d times (%s); company %d times' % (len(wm), ', '.join(sorted({j.get('name', '?') for _, j in wm}))[:120], len(co)))
wf = os.path.join(R, 'wishes.jsonl')
if os.path.exists(wf):
    ws = [json.loads(l) for l in open(wf) if l.strip()]
    ws = [w for w in ws if any(w.get('look') == L['look'] for L in looks)]
    if ws:
        print('\nWISHES from the watchers (build these):')
        for w in ws:
            print('  %s  %s' % (w.get('look'), w.get('wish')))

print('\nWORTH A LOOK' + ('' if flags else ': nothing flagged'))
for f in flags:
    print('  ' + f)
print('\nnext: tools/see.cjs LOOK films an answer over its own picture; tools/timing.py LOOK gives its pieces; the watchers\' closing reports say what looked odd to them.')

if save:
    d = os.path.join(R, 'archive', 'runs'); os.makedirs(d, exist_ok=True)
    shutil.copyfile(CF, os.path.join(d, save + '-crumbs.log'))
    with open(os.path.join(d, save + '-events.log'), 'w') as f:
        for e in Es:
            f.write(json.dumps(e) + '\n')
    print('saved to archive/runs/%s-crumbs.log and -events.log' % save)
