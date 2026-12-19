// node tools/unasked.cjs -> unasked remarks, stopping with two quick pinches, his own pinch taking over, and a watcher looking again. Window mode.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&glance=1&every=4'); await p.waitForTimeout(1000);
  const W = ms => p.waitForTimeout(ms), J = (f, a) => p.evaluate(f, a); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const tap = async (x, y, ms) => { await p.mouse.move(x, y); await p.mouse.down(); await W(ms || 80); await p.mouse.up(); };
  ok('unasked remarks are on by default', await J(() => document.getElementById('optGlance').checked)); ok('the big button starts with the tutorial, the quiet one skips it', await J(() => /tutorial/.test(document.getElementById('goAR').getAttribute('aria-label')) && /Skip/.test(document.getElementById('goSkip').textContent)));
  let w = req('GET', '/next?who=Z&wait=30'); await W(300); await p.click('#goWin'); await W(1500);
  const G = await w; ok('with nothing going on, a settled view is shown to Claude unasked', G.why === 'glance' && !!G.look, { why: G.why, look: G.look });
  await req('POST', '/draw?raw=1&look=' + G.look, JSON.stringify({ depth: 2, say: 'That bar is for sighting stars, a long remark that takes a little while to say aloud.', items: [{ type: 'circle', at: [.4, .45], r: .1 }] })); await W(900);
  ok('its remark is drawn, and marked as unasked', await J(id => T.S.unasked === id && T.S.groups.length === 1, G.look), await J(() => [T.S.unasked, T.S.groups.length]));
  // his own pinch takes over from it at once
  w = req('GET', '/next?who=Z&wait=20'); await W(200); await tap(900, 300); const A = await w; ok('a pinch during an unasked remark is his own question, not one that waits behind', A.why === 'ask' && !A.behind, { why: A.why, behind: A.behind }); await W(300);
  ok('and the remark gives way', await J(() => T.S.unasked === false && T.S.groups.every(g => g.retired))); await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, more: true, steps: [{ say: 'An answer long enough to be stopped while it is still being given to him.', items: [{ type: 'corners', at: [.7, .42], r: .08 }] }] })); await W(1900); /* past the opening's grace */
  // two quick pinches stop it
  ok('the answer is playing', await J(() => T.engagedNow() && T.S.groups.some(g => !g.retired))); await tap(640, 360, 60); await W(120); await tap(640, 360, 60); await W(500);
  ok('two quick pinches stop everything, and say so', await J(() => !T.engagedNow() && T.S.groups.every(g => g.retired) && /stopped/.test((T.S.note && T.S.note.text) || '')), await J(() => [T.engagedNow(), T.S.groups.length, T.S.note && T.S.note.text])); await W(900); await p.screenshot({ path: path.join(process.env.TELE_DIR || dir, 'shots', 'stopped.png') }); ok('the first few times it also explains what did it', await J(() => T.NOTE.live.some(n => /two quick pinches/.test(n.text))), await J(() => T.NOTE.live.map(n => n.text)));
  const rA = await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, keep: true, say: 'More.' })); ok('and the watcher is told he has moved on', rA.superseded === true, rA);
  // a nervous double pinch with nothing going on is still one question
  await W(4000); const n0 = await J(() => T.S.stats.looks); w = req('GET', '/next?who=Z&wait=20'); await W(200); await tap(500, 300, 60); await W(120); await tap(500, 300, 60); const B2 = await w; await W(400);
  ok('a double pinch with nothing going on is one question, not a stop', B2.why === 'ask' && await J(() => !!T.S.waitingFor), { why: B2.why, waiting: await J(() => T.S.waitingFor) });
  // the watcher looks again of its own accord
  const pk = await req('GET', '/peek?who=Z&wait=6'); ok('a watcher can ask to see what he is looking at now', !!pk.look && /P\d+\.jpg$/.test(pk.picture || '') && pk.look !== B2.look, { look: pk.look, picture: (pk.picture || '').split('/').pop(), none: pk.none, why: pk.why });
  ok('that does not disturb the question in hand', await J(look => T.S.waitingFor === look, B2.look), await J(() => T.S.waitingFor));
  if (pk.look) { await req('POST', '/draw?raw=1&look=' + pk.look, JSON.stringify({ depth: 2, say: 'Drawn on the second view.', items: [{ type: 'circle', at: [.5, .5], r: .07 }] })); await W(900); ok('and it can draw on that new view', await J(look => T.S.groups.some(g => g.look === look), pk.look)); }
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
