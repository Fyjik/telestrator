// node tools/tales.cjs NAME [TELLING] -> films one of the waiting company's little stories (index.html, companyPlan): pinches, lets nobody answer for 19 s, and saves his view (tilted down a little, as he would look at the floor) every three seconds, then one view from above: shots/tale-NAME-TELLING.png.
// With no NAME it runs them all, both tellings, and checks that each builds, moves and throws no error.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http'), fs = require('fs');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822), TILT = +(process.env.TILT || 14), TIMES = (process.env.TIMES || '3,6,9,12,15,18').split(',').map(Number);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s)); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
const ALL = ['rain', 'catfly', 'starfall', 'moonshot', 'balloon', 'nest', 'boatfish', 'lanternkid', 'dogball', 'sunrise'];
(async () => {
  const want = process.argv[2] ? [[process.argv[2], +(process.argv[3] || 0)]] : ALL.flatMap(n => [[n, 0], [n, 1]]), quick = !process.argv[2]; fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  for (const [name, tell] of want) { const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }), p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push(String(e.stack || e).slice(0, 300))); const W = ms => p.waitForTimeout(ms);
    await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&beds=0&story=' + name + '&telling=' + tell); await W(1500); await p.click('#goWin'); await W(1800);
    const w = req('GET', '/next?who=Z&wait=20'); await W(300); await p.mouse.move(640, 330); await p.mouse.down(); await W(90); await p.mouse.up(); const A = await w, t0 = Date.now() + 1600, shots = [];
    const base = await p.evaluate(() => ({ p: T.camera.position.toArray(), q: T.camera.quaternion.toArray() }));
    const pos = () => p.evaluate(() => { const G = T.COMPANY.guests.find(g => g.story); if (!G) return null; const o = []; G.g.traverse(n => { if (n.isMesh && o.length < 400) { const v = n.getWorldPosition(new T.THREE.Vector3()); o.push(+v.x.toFixed(3), +v.y.toFixed(3), +v.z.toFixed(3)); } }); return o; });
    let first = null, moved = false;
    for (const s of (quick ? [3, 7] : TIMES)) { await W(Math.max(0, t0 + s * 1000 - Date.now())); const now = await pos(); if (now && first && JSON.stringify(now) !== JSON.stringify(first)) moved = true; if (now && !first) first = now;
      if (!quick) { await p.evaluate(([b, tilt]) => { const q = new T.THREE.Quaternion().fromArray(b.q).multiply(new T.THREE.Quaternion().setFromEuler(new T.THREE.Euler(-tilt * Math.PI / 180, 0, 0))); T.camera.quaternion.copy(q); T.camera.updateMatrixWorld(true); }, [base, TILT]); await W(60); const f = path.join(out, 'tale-' + name + '-' + tell + '-' + s + '.png'); await p.screenshot({ path: f }); shots.push(f); await p.evaluate(b => { T.camera.quaternion.fromArray(b.q); T.camera.updateMatrixWorld(true); }, base); } }
    const who = await p.evaluate(() => T.COMPANY.guests.map(g => g.name));
    ok(name + ' ' + tell + ': built and moving', !!first && moved && !errs.length, errs.length ? errs : who); if (shots.length) console.log('SHOTS ' + shots.join(' '));
    await req('POST', '/draw?look=' + A.look, JSON.stringify({ subject: [0.5, 0.3], say: 'There.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] })); await W(600); await ctx.close(); }
  console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
