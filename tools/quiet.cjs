// node tools/quiet.cjs -> what is heard and what is not: a mark drawn while an answer plays leaves the voice at full; a question said while an answer plays is asked
// once it is over; a pause in the middle of an answer brings no stock line, music or company. Also: an answer to a look that does not exist is refused, and "star" is a stamp.
const fs = require('fs'), path = require('path');
const { suite, open, ok, req, draw, dir, origin } = require('./harness.cjs');
suite(async () => {
  const { p, W, J, tap } = await open();
  const press = ms => tap(640, 300, ms);
  const ringHold = async () => { await p.mouse.move(640, 300); await p.mouse.down(); await W(900); for (let k = 0; k <= 26; k++) { const a = k / 24 * Math.PI * 2; await p.mouse.move(640 + Math.cos(a) * 110, 300 + Math.sin(a) * 80); await W(25); } await W(150); await p.mouse.up(); };
  const crumbs = re => fs.readFileSync(path.join(dir, 'crumbs.log'), 'utf8').trim().split('\n').slice(-40).filter(l => re.test(l)).map(l => l.slice(9, 200));

  // 1. the quiet voice
  let w = req('GET', '/next?who=Q&wait=20'); await W(300); await press(100); const A = await w; await W(400);
  await draw(A.look, { more: true, say: 'First line of the answer.', items: [{ type: 'circle', at: [.5, .4], r: .05 }] }); await W(900);
  await J(() => { T.S.voiceUntil = performance.now() + 9000; });   // the answer is being spoken
  w = req('GET', '/next?who=Q&wait=25'); await ringHold(); await W(300);
  const mid = await J(() => ({ ducked: T.S.ducked, inked: !!T.S.inkSet || T.S.stats.looks }));
  const B = await w; await W(1200);
  ok('a mark drawn by holding the pinch while an answer plays becomes a look', !!B.look && !!B.drawn, { look: B.look, drawn: B.drawn && B.drawn.kind });
  ok('and once he lets go the voice is back at full: nothing is left turned down', (await J(() => T.S.ducked)) === false, { during: mid, after: await J(() => T.S.ducked) });
  await draw(B.look, { say: 'The answer to the ring.', items: [{ type: 'circle', at: [.5, .5], r: .05 }] }); await W(2500);
  const vol = await J(() => T.S.voiceEl ? T.S.voiceEl.volume : null); ok('the next line of voice plays at full volume', vol === 1, { volume: vol });
  await J(() => { T.duck(true); T.S.press = null; T.S.listening = false; T.S.relAt = performance.now() - 5000; }); await W(600);
  ok('a voice left turned down with no pinch held is turned back up within moments, and the page says so', (await J(() => T.S.ducked)) === false && crumbs(/left turned down/).length > 0, crumbs(/left turned down/).slice(-1));

  // 2a. the look's own sound stops at the newest piece already written down, and says how far it reaches
  const g = await J(async () => { const now = performance.now(), E = T.EAR, keep = [E.seg.slice(), E.cur, E.fake]; E.cur = null; E.fake = () => 1; const blob = () => new Blob([new Uint8Array(900)], { type: 'audio/webm' });
    E.seg.length = 0; E.seg.push({ blob: blob(), t0: now - 28000, t1: now - 18000, sent: true }, { blob: blob(), t0: now - 18000, t1: now - 8000, talked: true }, { blob: blob(), t0: now - 8000, t1: now - 200 });
    const out = await T.earGather({ t0: now }, true); const r = { n: out ? out.length : 0, oldest: out ? Math.min(...out.map(q => q.t0)) : null, skipped: E.skipped }; E.seg.length = 0; keep[0].forEach(c => E.seg.push(c)); E.cur = keep[1]; E.fake = keep[2]; return r; });
  ok('sound sent with a pinch goes back only to the newest piece already written down (older talk comes from what the Mac wrote)', g.n === 1 && g.oldest > -9 && g.skipped === true, g);

  // 2b. the server: talk written down right up to the pinch reaches the watcher as said_earlier
  const jpg = fs.readFileSync(path.join(dir, 'looks', fs.readdirSync(path.join(dir, 'looks')).filter(f => /^\d{4}-\d{4}\.jpg$/.test(f)).sort().pop())).toString('base64');
  const look = o => req('POST', '/look', Object.assign({ jpeg: 'data:image/jpeg;base64,' + jpg, size: [1000, 563], mode: 'test stand-in' }, o));
  const q1 = 'Why does it think my name is Ava?';
  const h = await look({ why: 'heard', said: q1, held_s: 3 }); w = req('GET', '/next?who=Q&wait=5'); const H = await w; if (H.look) await draw(H.look, { skip: true });
  await W(1500); w = req('GET', '/next?who=Q&wait=8'); await look({ why: 'ask', said: 'that is pretty sick', held_s: 1, heard_from: 0 }); const C = await w;
  ok('a question said a moment before a pinch reaches its watcher, even when the pinch carried no sound of its own from then', (C.said_earlier || '').includes('Ava') || (C.said_before || '').includes('Ava'), { said: C.said, said_earlier: C.said_earlier, heard: h.look });
  if (C.look) await draw(C.look, { skip: true });

  // 2c. a question said while the answer played is asked once the answer is over, and not before
  await J(() => { T.S.waitingFor = null; T.S.voiceUntil = performance.now() + 2500; T.S.convAt = performance.now(); T.S.asked = { text: 'how old is that tree?', at: performance.now() }; });
  w = req('GET', '/next?who=Q&wait=12'); await W(1200); const early = await J(() => !!T.S.asked); const D = await w;
  ok('a question said while the answer plays waits for the answer to end', early === true, { waiting_still: early });
  ok('then it goes to the watcher as words said without a pinch, marked as said while the answer played', D.why === 'heard' && D.said === 'how old is that tree?' && D.asked_while_you_spoke === true, { why: D.why, said: D.said, flag: D.asked_while_you_spoke });
  if (D.look) await draw(D.look, { skip: true });
  await J(() => { T.S.voiceUntil = performance.now() + 2500; T.S.asked = { text: 'what about that one?', at: performance.now() }; T.S.lastPinchAt = performance.now() + 1; }); await W(3500);
  ok('a pinch in the meantime takes its place', (await J(() => T.S.asked)) === null);

  // 2d. a heard look does not bring up the waiting music and company before the watcher has judged it
  const n0 = crumbs(/waiting music|"step":"company"/).length; await J(() => { T.S.waitingFor = 'X-heard'; T.S.waitHeard = 'X-heard'; T.S.waitingAt = T.S.now; }); await W(2600); const n1 = crumbs(/waiting music|"step":"company"/).length;
  await W(3200); const n2 = crumbs(/waiting music|"step":"company"/).length; await J(() => { T.S.waitingFor = null; T.S.waitHeard = null; });
  ok('words said without a pinch do not start the waiting company for their first seconds, and do once a real wait goes on', n1 === n0 && n2 > n1, { first_seconds: n1 - n0, later: n2 - n1 });

  // 3. the server refuses an answer to a look that does not exist, and draws "star" as a stamp
  const bad = await fetch(origin + '/draw?look=1299-0009', { method: 'POST', body: '{"skip":true}' }), why = await bad.json();
  ok('an answer to a look that does not exist is refused, with the looks lately', bad.status === 404 && /no look 1299-0009/.test(why.error || ''), why);
  w = req('GET', '/next?who=Q&wait=10'); await W(300); await press(100); const E2 = await w; const st = await draw(E2.look, { say: 'A star.', items: [{ type: 'star', at: [.5, .5] }] });
  ok('"star" as an item type is drawn as a star stamp, and the watcher is told', (st.warnings || []).some(x => /drawn as \{"type":"stamp","kind":"star"\}/.test(x)), st.warnings);
  const bogus = await draw(E2.look, { keep: true, say: 'x', items: [{ type: 'labl', at: [.5, .5], text: 'hi' }] });
  ok('an unknown type names the nearest real one', (bogus.warnings || []).some(x => /did you mean "label"/.test(x)), bogus.warnings);

  // 4. a pause in the middle of an answer: an opening with more promised behind it, and then nothing
  await p.close();
  { const watch = p => p.evaluate(() => { window.LOG = []; const t0 = performance.now(); setInterval(() => { const S = T.S; LOG.push({ t: +((performance.now() - t0) / 1000).toFixed(2), talking: performance.now() < (S.voiceUntil || 0), groups: S.groups.length, guests: T.COMPANY.guests.length, music: !!(window.T.BED && T.BED.on) }); }, 100); });
    const OPEN = { more: true, subject: [0.5, 0.4], say: 'Right, this is a football.', items: [{ type: 'circle', at: [0.5, 0.4], r: 0.06 }] };
    const { p, W, look } = await open(); await W(1200);   /* on a busy Mac a pinch two seconds after the start can be too early to be a look */
      const id = await look(); await W(500);   /* a moment for the page to learn its own look's name, or the answer can reach it first */ await watch(p); await draw(id, OPEN); await W(8500);
    const r = await p.evaluate(() => { const first = LOG.find(x => x.talking), end = LOG.find(x => first && x.t > first.t && !x.talking), gap = LOG.filter(x => end && x.t > end.t + .3); return { ended: end && end.t, gap: gap.length, spoke: gap.some(x => x.talking), guests: Math.max(0, ...gap.map(x => x.guests)), music: gap.some(x => x.music) }; });
    ok('an opening is spoken', r.ended > 0 && r.gap > 10, r);
    ok('nothing stock is said in the gap', !r.spoke);
    ok('the waiting company and music stay away through it', r.guests === 0 && !r.music); }
});
