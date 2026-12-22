// node tools/coach.cjs -> what a watcher can do beyond answering: look closer (zoom.sh), write its own waiting note, and show a small moving picture of a gesture (tip). Pictures in shots/coach-*.png
const fs = require('fs');
const { suite, open, ok, req, draw } = require('./harness.cjs');
suite(async () => {
  const { W, J, lookAt, idle, shot } = await open();
  const vw = await J(() => document.querySelector('video').videoWidth);
  const A = await lookAt(640, 300); ok('a pinch is a look', !!A.look, A.look); await W(1200);
  // looking closer
  const z = await req('GET', '/zoom?look=' + A.look + '&u=0.5&v=0.28&w=0.3'); ok('a closer view comes back, round the spot asked for', !!z.picture && fs.existsSync(z.picture) && Math.abs((z.shows.u[0] + z.shows.u[1]) / 2 - .5) < .01 && Math.abs(z.shows.u[1] - z.shows.u[0] - .3) < .01, z.shows);
  ok('the look\'s own picture is at the camera\'s full size, and the closer view is cut from it', z.from_px === vw && z.enlarged > 2, { camera: vw, picture: z.from_px, enlarged: z.enlarged });
  const z2 = await req('GET', '/zoom?look=' + A.look + '&u=0.98&v=0.02&w=0.2'); ok('a spot at the edge stays inside the picture', !!z2.picture && z2.shows.u[1] <= 1.001 && z2.shows.v[0] >= 0, z2.shows);
  ok('an unknown look gets a plain no', (await req('GET', '/zoom?look=0000-0000&u=.5&v=.3')).none === true);
  // its own waiting note
  await draw(A.look, { note: 'Looking it UP...' }); await W(2600);
  const notes = await J(() => T.NOTE.live.map(n => n.text)); ok('a note in the watcher\'s words is written while he waits', notes.includes('looking it up…'), notes); ok('and the wait carries on', await J(look => T.S.waitingFor === look, A.look)); await shot('coach-1note');
  // the small pictures of a gesture
  await req('POST', '/draw?raw=1&look=' + A.look, { depth: 2, subject: [.4, .4], say: 'Here is the answer, and a word about the hand.', items: [{ type: 'circle', at: [.4, .4], r: .06 }, { type: 'tip', show: 'hand down' }] }); await W(1500);
  const seen = () => J(() => { let n = 0; for (const G of T.S.groups) for (const q of G.items) if (q.obj && q.obj.visible && q.faces && q.faces[0] === q.obj && q.live) n++; return n; });
  ok('a tip is drawn beside the answer', await seen() >= 1, await seen()); await shot('coach-2handdown'); await W(900); await shot('coach-2handdown-b');
  for (const k of ['pinch', 'speak', 'circle']) { await req('POST', '/draw?raw=1&look=' + A.look, { depth: 2, subject: [.4, .4], items: [{ type: 'tip', show: k, at: [.62, .5], size: 1.4 }] }); await W(2300); ok('the "' + k + '" tip plays', await seen() >= 1); await shot('coach-3' + k); }
  ok('a tip leaves by itself', await (async () => { await req('POST', '/draw?raw=1&look=' + A.look, { depth: 2, hold: 30, items: [{ type: 'tip', show: 'pinch', life: 2 }] }); await W(4200); return await seen() === 0; })());
  // nothing is marked by the page itself: how the thing is pointed out is the watcher's to choose
  { await idle(); const Bq = await lookAt(700, 320); await draw(Bq.look, { more: true, subject: [.5, .25], depth: 2, steps: [{ say: 'One short line.' }] }); await W(700);
    ok('an opening with words alone draws nothing: no light is put on the thing for it', await J(() => T.S.groups.every(G => G.retired || !G.items.length || G.born < T.S.now - 3))); await W(2600);
    await draw(Bq.look, { keep: true, subject: [.5, .25], depth: 2, steps: [{ say: 'And a ring.', items: [{ type: 'glow', at: [.5, .25], r: .05 }] }] }); await W(1800);
    ok('an old "glow" is drawn as a plain ring', await J(() => T.S.groups.some(G => !G.retired && G.items.some(q => q.lines && q.lines.length && !(q.faces && q.faces.length))))); await W(3000); }
  // how well his voice came through
  const sp = await J(() => { const now = performance.now(), pr = { held: 1600, t0: now - 1600, peak: 0 }, was = T.EAR.fake, r = []; T.EAR.fake = () => .5; r.push(T.speechOf(pr, now, true, false)); T.EAR.fake = () => .1; r.push(T.speechOf(pr, now, true, false)); T.EAR.fake = () => 0; r.push(T.speechOf(pr, now, true, false)); r.push(T.speechOf({ held: 300, t0: now - 300 }, now, true, false)); r.push(T.speechOf(pr, now, true, true)); T.EAR.fake = was; return r; });
  ok('a held pinch reports a clear, a faint and a missing voice; a quick tap or a drawn mark reports nothing', sp[0] == null && sp[1] === 'faint' && sp[2] === 'none' && sp[3] == null && sp[4] == null, sp);
});
