// node tools/notes.cjs -> the waiting notes in a window: written out, blown away, replaced; and a second pinch that waits its turn. Pictures in shots/note-*.png
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(1000); await p.click('#goWin'); await p.waitForTimeout(2000);
  const W = ms => p.waitForTimeout(ms), J = (f, a) => p.evaluate(f, a), shot = n => p.screenshot({ path: path.join(out, "note-" + n + ".png") }); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const tap = async (x, y, ms) => { await p.mouse.move(x, y); await p.mouse.down(); await W(ms || 90); await p.mouse.up(); };
  const notes = () => J(() => T.NOTE.live.map(n => ({ text: n.text, puffing: !!n.puffAt, done: !!n.doneAt })));
  // a first pinch: a watcher takes it and thinks for a while
  let w = req('GET', '/next?who=Z&wait=20'); await W(300); await tap(640, 300); const A = await w; ok('the first pinch is a look', !!A.look, A.look);
  await W(1300); let n = await notes(); ok('a note is being written while it thinks', n.length === 1 && !n[0].puffing, n); await shot('1writing');
  await W(2300); await shot('2written'); await W(900); await shot('2puff'); await W(7000); n = await notes(); ok('the first note is blown away and another is written somewhere else', n.length >= 1 && n.some(q => !q.puffing) && await J(() => T.NOTE.n >= 2), n); await shot('3second');
  // a tap at the same thing while it thinks: let go by, lightly acknowledged
  const looks0 = await J(() => T.S.stats.looks); await tap(640, 300); await W(500); ok('a second tap at the same thing sends nothing', await J(() => T.S.stats.looks) === looks0, await J(() => T.S.note && T.S.note.text)); await shot('4stillonit');
  // the answer arrives: the note goes
  await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, more: true, steps: [{ say: 'First line of the answer, which takes a moment to say.', items: [{ type: 'circle', at: [.5, .42], r: .08 }] }, { say: 'And a second line.', items: [{ type: 'underline', at: [.5, .55], w: .1 }] }] })); await W(1500);
  n = await notes(); ok('when the answer starts the thinking note is blown away', n.every(q => q.puffing || /next|second|still/.test(q.text)), n); ok('the answer is playing', await J(() => T.S.filmBusy > 0 && T.S.groups.length > 0));
  // meanwhile he pinches at something else: it waits its turn
  w = req('GET', '/next?who=Y&wait=20'); await W(200);
  await tap(900, 380); const B = await w; ok('a pinch elsewhere during the answer reaches a watcher, marked as waiting behind it', !!B.look && !!B.behind, { look: B.look, behind: B.behind });
  ok('the first answer carries on', await J(() => T.S.filmBusy > 0 && T.S.groups.length > 0)); await shot('5next');
  const rB = await req('POST', '/draw?raw=1&look=' + B.look, JSON.stringify({ depth: 2, say: 'The second answer.', items: [{ type: 'corners', at: [.7, .5], r: .06 }] })); ok('its watcher is not told it was superseded', !rB.superseded, rB);
  await W(600); ok('the second answer is held back while the first plays', await J(() => T.S.queued.size === 1 && !T.S.groups.some(G => G.look === T.S.nextUp)), await J(() => T.S.queued.size));
  // the first lesson is waiting for its second part: a note says more is coming once it has gone quiet
  const rA = await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, keep: true, steps: [{ say: 'The last line of the first answer.', items: [{ type: 'underline', at: [.5, .6], w: .1 }] }] })); ok('the first watcher may still send the rest', !rA.superseded, rA);
  let turn = false; for (let i = 0; i < 60 && !turn; i++) { await W(500); turn = await J(() => T.S.curLook !== null && T.S.queued.size === 0 && T.S.nextUp === null); }
  ok('when the first has finished, the second has its turn', turn && await J(look => T.S.curLook === look, B.look), await J(() => T.S.curLook)); await W(1200); await shot('6turn');
  // a watcher that judges the second pinch a stray one
  w = req('GET', '/next?who=Z&wait=20'); await W(4500); await tap(640, 300); const C = await w; await req('POST', '/draw?raw=1&look=' + C.look, JSON.stringify({ depth: 2, more: true, steps: [{ say: 'A long first line for the third look, long enough to pinch during.', items: [{ type: 'circle', at: [.5, .42], r: .08 }] }] })); await W(700);
  w = req('GET', '/next?who=Y&wait=20'); await W(200); await tap(300, 380); const Dk = await w; await req('POST', '/draw?raw=1&look=' + Dk.look, JSON.stringify({ skip: true })); await W(500);
  ok('a second pinch the watcher lets go by leaves nothing waiting', await J(() => T.S.queued.size === 0 && T.S.nextUp === null));
  // and one it judges an interruption
  w = req('GET', '/next?who=Y&wait=20'); await W(200); await tap(1000, 200); const E2 = await w; ok('another pinch during the answer waits', !!E2.behind, E2.behind); const rE = await req('POST', '/draw?raw=1&look=' + E2.look, JSON.stringify({ depth: 2, now: true, say: 'Cutting in.', items: [{ type: 'corners', at: [.3, .5], r: .06 }] })); await W(700);
  ok('"now" takes over at once', await J(look => T.S.curLook === look && T.S.groups.some(G => G.look === look), E2.look), await J(() => T.S.curLook));
  const rC = await req('POST', '/draw?raw=1&look=' + C.look, JSON.stringify({ depth: 2, keep: true, say: 'Too late.' })); ok('and the interrupted watcher is told he has moved on', rC.superseded === true, rC);
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
