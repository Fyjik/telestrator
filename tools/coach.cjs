// node tools/coach.cjs -> what a watcher can do beyond answering: look closer (zoom.sh), write its own waiting note, and show a small moving picture of a gesture (tip). Pictures in shots/coach-*.png
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http'), fs = require('fs');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(1000); await p.click('#goWin'); await p.waitForTimeout(2000);
  const W = ms => p.waitForTimeout(ms), J = (f, a) => p.evaluate(f, a), shot = n => p.screenshot({ path: path.join(out, 'coach-' + n + '.png') }); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const tap = async (x, y, ms) => { await p.mouse.move(x, y); await p.mouse.down(); await W(ms || 90); await p.mouse.up(); };
  const vw = await J(() => document.querySelector('video').videoWidth);
  let w = req('GET', '/next?who=Z&wait=20'); await W(300); await tap(640, 300); const A = await w; ok('a pinch is a look', !!A.look, A.look); await W(1200);
  // looking closer
  const z = await req('GET', '/zoom?look=' + A.look + '&u=0.5&v=0.28&w=0.3'); ok('a closer view comes back, round the spot asked for', !!z.picture && fs.existsSync(z.picture) && Math.abs((z.shows.u[0] + z.shows.u[1]) / 2 - .5) < .01 && Math.abs(z.shows.u[1] - z.shows.u[0] - .3) < .01, z.shows);
  ok('the look\'s own picture is at the camera\'s full size, and the closer view is cut from it', z.from_px === vw && z.enlarged > 2, { camera: vw, picture: z.from_px, enlarged: z.enlarged });
  const z2 = await req('GET', '/zoom?look=' + A.look + '&u=0.98&v=0.02&w=0.2'); ok('a spot at the edge stays inside the picture', !!z2.picture && z2.shows.u[1] <= 1.001 && z2.shows.v[0] >= 0, z2.shows);
  ok('an unknown look gets a plain no', (await req('GET', '/zoom?look=0000-0000&u=.5&v=.3')).none === true);
  // its own waiting note
  const rn = await req('POST', '/draw?look=' + A.look, JSON.stringify({ note: 'Looking it UP...' })); await W(2600);
  const notes = await J(() => T.NOTE.live.map(n => n.text)); ok('a note in the watcher\'s words is written while he waits', notes.includes('looking it up…'), notes); ok('and the wait carries on', await J(look => T.S.waitingFor === look, A.look)); await shot('1note');
  // the small pictures of a gesture
  await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, subject: [.4, .4], say: 'Here is the answer, and a word about the hand.', items: [{ type: 'circle', at: [.4, .4], r: .06 }, { type: 'tip', show: 'hand down' }] })); await W(1500);
  const tips = () => J(() => T.S.groups.flatMap(G => G.items).filter(q => q.it && q.it.type === 'tip' || (q.obj && q.obj.userData && q.obj.userData.tip)).length);
  const seen = () => J(() => { let n = 0; for (const G of T.S.groups) for (const q of G.items) if (q.obj && q.obj.visible && q.faces && q.faces[0] === q.obj && q.live) n++; return n; });
  ok('a tip is drawn beside the answer', await seen() >= 1, await seen()); await shot('2handdown'); await W(900); await shot('2handdown-b');
  for (const k of ['pinch', 'speak', 'circle']) { await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, subject: [.4, .4], items: [{ type: 'tip', show: k, at: [.62, .5], size: 1.4 }] })); await W(2300); ok('the "' + k + '" tip plays', await seen() >= 1); await shot('3' + k); }
  ok('a tip leaves by itself', await (async () => { await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, hold: 30, items: [{ type: 'tip', show: 'pinch', life: 2 }] })); await W(4200); return await seen() === 0; })());
  // the thing lights up the moment the first reply lands, before the voice
  { for (let i = 0; i < 60 && await J(() => T.S.waitingFor || T.S.filmBusy > 0 || performance.now() < (T.S.voiceUntil || 0) + 900); i++) await W(250); let wq = req('GET', '/next?who=Z&wait=20'); await W(300); await tap(700, 320); const Bq = await wq; await req('POST', '/draw?look=' + Bq.look, JSON.stringify({ more: true, subject: [.5, .25], depth: 2, steps: [{ say: 'One short line.', items: [{ type: 'corners', at: [.5, .25], r: .05 }] }] })); await W(700);
    ok('a soft light is on the thing while a thin opening has its moment of grace', await J(() => T.S.groups.some(G => G.found)) && !await J(() => T.S.filmBusy > 0)); await shot('1found'); await W(1600); ok('then the opening plays', await J(() => T.S.filmBusy > 0 || T.S.lastAnswerAt > 0));
    wq = req('GET', '/next?who=Z&wait=20'); await W(4000); await tap(500, 300); const Cq = await wq; await req('POST', '/draw?look=' + Cq.look, JSON.stringify({ light: false, subject: [.5, .25], depth: 2, steps: [{ say: 'No light for this one.', items: [{ type: 'corners', at: [.5, .25], r: .05 }] }] })); await W(500);
    ok('a watcher can decline the light', !await J(look => T.S.groups.some(G => G.found && G.look === look), Cq.look)); await W(3500); }
  // how well his voice came through
  const sp = await J(() => { const now = performance.now(), pr = { held: 1600, t0: now - 1600, peak: 0 }, was = T.EAR.fake, r = []; T.EAR.fake = () => .5; r.push(T.speechOf(pr, now, true, false)); T.EAR.fake = () => .1; r.push(T.speechOf(pr, now, true, false)); T.EAR.fake = () => 0; r.push(T.speechOf(pr, now, true, false)); r.push(T.speechOf({ held: 300, t0: now - 300 }, now, true, false)); r.push(T.speechOf(pr, now, true, true)); T.EAR.fake = was; return r; });
  ok('a held pinch reports a clear, a faint and a missing voice; a quick tap or a drawn mark reports nothing', sp[0] == null && sp[1] === 'faint' && sp[2] === 'none' && sp[3] == null && sp[4] == null, sp);
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
