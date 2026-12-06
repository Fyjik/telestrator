// node tools/near.cjs -> a thing held up close for him to look round (a turned bottle with liquid moving in it, an orbit with beads, an arrow), built from the model's
// free parts: `lathe`, `path` with `flow`, `arrow`. Checks they are drawn, sit at arm's length, have depth and move; saves his view and views from the side (shots/near-*.png).
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(String(e.stack || e)));
  let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); }, W = ms => p.waitForTimeout(ms);
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&beds=0'); await W(1500); await p.click('#goWin'); await W(2000);
  const w = req('GET', '/next?who=Z&wait=20'); await W(300); await p.mouse.move(640, 330); await p.mouse.down(); await W(90); await p.mouse.up(); const A = await w; ok('a look went out', !!A.look, A.look);
  const orbit = []; for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2; orbit.push([+(Math.cos(a) * 0.16).toFixed(3), +(0.13 + Math.sin(a) * 0.035).toFixed(3), +(Math.sin(a) * 0.16).toFixed(3)]); }
  const ans = { subject: [0.5, 0.3], hold: 60, steps: [{ items: [
    { type: 'model', name: 'bottle', light: true, at: 'near', parts: [
      { kind: 'lathe', name: 'glass', profile: [[0.045, 0], [0.05, 0.02], [0.05, 0.14], [0.03, 0.19], [0.016, 0.22], [0.016, 0.27]], color: 'white' },
      { kind: 'path', name: 'swirl', pts: [[0.03, 0.02, 0], [0, 0.05, 0.03], [-0.03, 0.08, 0], [0, 0.11, -0.03], [0.02, 0.14, 0]], flow: 0.12, color: 'blue' },
      { kind: 'path', name: 'orbit', pts: orbit, closed: true, flow: 0.3, color: 'orange' },
      { kind: 'arrow', name: 'push', from: [0.12, 0.3, 0], to: [0.02, 0.29, 0], color: 'pink' }] },
    { type: 'script', name: 'word', at: 'near', off: [0, 0.36, 0], text: 'lean in' }] }] };
  const r = await req('POST', '/draw?look=' + A.look, JSON.stringify(ans)); ok('the checker has no complaint about the new parts', !(r.warnings || []).length, r.warnings); await W(3500);
  const info = await p.evaluate(() => { let it = null; for (const g of T.S.groups) for (const q of (g.items || [])) if (q.name === 'bottle') it = q, bx = new T.THREE.Box3().setFromObject(it.obj), c = bx.getCenter(new T.THREE.Vector3()), flows = []; it.obj.traverse(o => { if (o.userData && o.userData.flow) flows.push(o.userData.flow.beads[0].position.toArray()); });
    let lines = 0; it.obj.traverse(o => { if (o.isMesh) lines++; }); return { dist: +c.distanceTo(T.S.headPos).toFixed(2), size: bx.getSize(new T.THREE.Vector3()).toArray().map(v => +v.toFixed(2)), flows, lines }; });
  ok('the thing stands at arm\'s length', info.dist > .35 && info.dist < .8, info.dist); ok('it has width, height and depth', info.size.every(v => v > .15), info.size); ok('its parts are drawn', info.lines > 30, info.lines);
  await W(700); const later = await p.evaluate(() => { let it = null; for (const g of T.S.groups) for (const q of (g.items || [])) if (q.name === 'bottle') it = q, flows = []; it.obj.traverse(o => { if (o.userData && o.userData.flow) flows.push(o.userData.flow.beads[0].position.toArray()); }); return flows; });
  ok('beads move along both curves', info.flows.length === 2 && later.every((q, i) => Math.hypot(q[0] - info.flows[i][0], q[1] - info.flows[i][1], q[2] - info.flows[i][2]) > .003), later.length);
  await p.screenshot({ path: path.join(out, 'near-his-view.png') });
  for (const [nm, v] of [['side', [1.1, 0.1, -0.5, 0, -0.1, -0.5]], ['left-above', [-0.7, 0.5, 0.1, 0, -0.1, -0.5]]]) { await p.evaluate(v => { document.querySelector('video').style.visibility = 'hidden'; T.camera.position.set(v[0], v[1], v[2]); T.camera.lookAt(v[3], v[4], v[5]); T.camera.updateMatrixWorld(true); }, v); await W(350); await p.screenshot({ path: path.join(out, 'near-' + nm + '.png') }); }
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
