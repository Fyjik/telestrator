// node tools/wake.cjs -> the notes written while Claude is being woken, and when the connection goes; pictures in shots/wake-*.png
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource|ERR_/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&wake=1&notes=' + (process.env.NOTES || 1)); await p.waitForTimeout(1000); await p.click('#goWin'); await p.waitForTimeout(1500);
  const W = ms => p.waitForTimeout(ms), J = (f, a) => p.evaluate(f, a), shot = n => p.screenshot({ path: path.join(out, 'wake-' + n + '.png') }); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const notes = () => J(() => T.NOTE.live.filter(n => !n.puffAt).map(n => n.text));
  for (let i = 0; i < 135 && await J(() => T.S.watching !== false); i++) await W(1000);   // a stand-in watcher from an earlier test counts as awake for a minute and a half
  ok('nobody is watching to begin with', await J(() => T.S.watching === false), await J(() => T.S.watching)); await J(() => { T.S.rangAt = performance.now(); });   // as if starting had rung the bell
  await W(2500); let n = await notes(); ok('it writes that Claude is being woken', n.length === 1 && /waking up claude/.test(n[0]), n); await W(2600); await shot('1');
  for (let i = 0; i < 3; i++) { await W(5200); await shot('' + (i + 2)); } n = await notes(); ok('other lines follow, one at a time', n.length <= 2 && await J(() => T.NOTE.n >= 2), { n, count: await J(() => T.NOTE.n) });
  const w = req('GET', '/next?who=Z&wait=8'); let woke = false; for (let i = 0; i < 16 && !woke; i++) { await W(500); woke = await J(() => T.S.watching === true); }
  ok('when a watcher arrives the glasses know within a few seconds', woke); await W(900); ok('and say so', /ready when you are/.test((await J(() => T.S.note && T.S.note.text)) || ''), await J(() => T.S.note && T.S.note.text)); await shot('ready'); await w;
  await W(3500); await J(() => { T.S.netBadAt = performance.now() - 6000; T.poll0 = 1; }); await W(4200); n = await notes(); ok('a lost connection is written too', n.some(q => /lost the connection|trying again|checking the wires|hold on/.test(q)), n); await W(2500); await shot('net');
  await J(() => { T.S.netBadAt = 0; }); await W(700); ok('and its return', /back again/.test((await J(() => T.S.note && T.S.note.text)) || ''), await J(() => T.S.note && T.S.note.text));
  await W(2500); await J(() => { T.S.netBadAt = performance.now() - 43000; }); await W(1200); ok('after 42 seconds without a connection it goes back to the start', await J(() => !T.S.started));
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
