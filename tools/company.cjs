// node tools/company.cjs -> the company that turns up during a wait: pinches, lets nobody answer, and photographs what gathers round him (shots/company-N-VIEW.png), three waits in a row.
// Checks that things appear, that each wait brings a different handful, and that they go when the answer comes.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s)); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(String(e.stack || e)));
  let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); }, W = ms => p.waitForTimeout(ms);
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&beds=0'); await W(1500); await p.click('#goWin'); await W(2000); const seen = [];
  for (let n = 1; n <= 3; n++) { const w = req('GET', '/next?who=Z&wait=20'); await W(300); await p.mouse.move(640, 330); await p.mouse.down(); await W(90); await p.mouse.up(); const A = await w; await W(5200);
    const who = await p.evaluate(() => T.COMPANY.guests.map(g => [g.name, +g.k.toFixed(2)])); ok('wait ' + n + ': company has gathered', who.length >= 3 && who.every(q => q[1] > .5), who); seen.push(who.map(q => q[0]).sort().join(','));
    if (process.env.SHOTS !== '0') { const base = await p.evaluate(() => ({ p: T.camera.position.toArray(), q: T.camera.quaternion.toArray() }));
      for (const [nm, v] of [['his', null], ['left', [-0.3, 0, 0.3, -2, -0.3, -1.2]], ['right', [0.3, 0, 0.3, 2, -0.3, -1.2]], ['up', [0, 0, 0.6, 0, 1.6, -1.6]], ['above', [0, 3.6, 0.8, 0, 0, -1]]]) { await p.evaluate(v => { document.querySelector('video').style.visibility = v ? 'hidden' : ''; if (v) { T.camera.position.set(v[0], v[1], v[2]); T.camera.lookAt(v[3], v[4], v[5]); T.camera.updateMatrixWorld(true); } }, v); await W(200); await p.screenshot({ path: path.join(out, 'company-' + n + '-' + nm + '.png') }); }
      await p.evaluate(b => { document.querySelector('video').style.visibility = ''; T.camera.position.fromArray(b.p); T.camera.quaternion.fromArray(b.q); T.camera.updateMatrixWorld(true); }, base); }
    await req('POST', '/draw?look=' + A.look, JSON.stringify({ subject: [0.5, 0.3], say: 'There it is.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] })); await W(2600);
    const left = await p.evaluate(() => T.COMPANY.guests.length); ok('wait ' + n + ': they leave when the answer comes', left === 0, left); await W(1500); }
  ok('each wait brought a different handful', new Set(seen).size === 3, seen);
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); if (errs.length) fails++; console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
