// PORT=8823 node tools/depth.cjs -> the depth-sensing path in the emulated headset, with a made-up depth map standing in for the glasses' sensor.
// The room it pretends: a wall 4 m ahead, and a box 2 m ahead filling the left third of the view. Both ways of receiving depth are tried
// (numbers, and a texture in each of the three formats, flat and layered).
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path'), http = require('http');
const IW = process.env.IWER || path.join(path.dirname(require.resolve('iwer')), '..', 'build', 'iwer.min.js'), dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => res(JSON.parse(s || '{}'))); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.addInitScript(fs.readFileSync(IW, 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);');
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(1200);
  const J = (f, a) => p.evaluate(f, a), W = ms => p.waitForTimeout(ms); let fails = 0;
  const ok = (name, v, extra) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + name + (extra !== undefined ? '  ' + JSON.stringify(extra) : '')); };
  await J(() => { document.getElementById('optGlance').checked = false; }); await p.click('#goSkip'); await W(2500);
  ok('the session grants depth', await J(() => !!T.S.depth), await J(() => T.S.depth && ({ usage: T.S.depth.usage, fmt: T.S.depth.fmt })));
  ok('with no depth from the device there is no cloud, and nothing breaks', await J(() => !T.S.cloud && !T.S.depth.off));
  const wallAt = async () => J(() => { const c = T.camNow(), P = { cloud: T.S.cloud, M: c.M, Pinv: c.Pm.clone().invert() }; return { mid: T.sensedAt(P, .5, .5), left: T.sensedAt(P, .05, .5) /* well inside the box: at .12 the reading sat on its edge and flipped with the head's sway */, n: T.S.cloud && T.S.cloud.n, read_ms: T.S.depth && T.S.depth.ms && +T.S.depth.ms.toFixed(1) }; });
  // 1. numbers: the frame hands back a depth map that can be asked for metres
  await J(() => { T.S.depth = { usage: 'cpu-optimized', fmt: 'luminance-alpha' }; T.S.jobs = T.S.jobs || []; T.S.jobs.push(() => { Object.getPrototypeOf(T.S.frame).getDepthInformation = function () { return { width: 160, height: 90, getDepthInMeters: (x, y) => x < .33 ? 2 : 4 }; }; }); });
  await W(900); let r = await wallAt(); ok('numbers: a cloud of points is kept', r.n > 2000, r);
  // z-depth 4 m straight ahead is 4 m along the line of sight; the box on the left is about 2 m (a little more along a slanted line)
  ok('numbers: the wall straight ahead measures 4 m and the box on the left about 2 m', Math.abs(r.mid - 4) < .15 && r.left > 1.9 && r.left < 2.6, r);
  // an answer aimed at the middle with a rough guess of 3 m is drawn at the measured 4 m
  const watcher = req('GET', '/next?wait=20'); await W(300); await J(() => XD.controllers.right.updateButtonValue('trigger', 1)); await W(120); await J(() => XD.controllers.right.updateButtonValue('trigger', 0)); const look = await watcher;
  ok('the watcher is told the measured distance', Math.abs((look.depth_m || 0) - 4) < .6, { depth_m: look.depth_m, pointing: look.pointing });
  const head0 = await J(() => T.S.headPos.toArray());
  await req('POST', '/draw?raw=1&look=' + look.look, JSON.stringify({ depth: 3.4, say: 'Test.', items: [{ type: 'circle', at: [.5, .5], r: .08 }, { type: 'stroke', pts: [[.4, .6], [.5, .62], [.6, .6]] }, { type: 'label', at: [.7, .3], text: 'Wall', to: [.5, .5] }] })); await W(3000);
  const c = await J(() => { const g = T.S.groups.find(G => !G.found); if (!g) return null; const b = new THREE.Box3().setFromObject(g.items[0].obj), v = new THREE.Vector3(); b.getCenter(v); return v.toArray(); });
  ok('a guess of 3.4 m is corrected: the circle sits on the wall 4 m ahead (a measurement more than a fifth beyond the guess would be taken for glass)', c && Math.abs(c[2] - (head0[2] - 3.94)) < .25, c && c.map(x => +x.toFixed(2)));
  // glass and thin things: the sensor reads the wall behind them, so a measurement much farther than the watcher's own figure is not believed
  await req('POST', '/draw?raw=1&look=' + look.look, JSON.stringify({ depth: 1.5, say: 'Test.', items: [{ type: 'circle', at: [.5, .5], r: .05 }] })); await W(2500);
  const thin = await J(() => { const g = T.S.groups[T.S.groups.length - 1]; if (!g) return null; const b = new THREE.Box3().setFromObject(g.items[0].obj), v = new THREE.Vector3(); b.getCenter(v); return v.toArray(); });
  ok('a watcher who says 1.5 m where the sensor says 4 m is believed (a glass, with the wall seen through it)', thin && Math.abs(thin[2] - (head0[2] - 1.5)) < .2, thin && thin.map(x => +x.toFixed(2)));
  // things asked to sit behind or in front of the real thing: at the box's edge "behind" lands on the wall, a number is metres behind, "front" is metres nearer
  const eu = await J(() => { const c = T.camNow(), P = { cloud: T.S.cloud, M: c.M, Pinv: c.Pm.clone().invert() }; for (let u = .1; u < .35; u += .01) { const n = T.sensedAt(P, u, .5), f = T.sensedFar(P, u, .5); if (n && f && n < 3 && f > 3.5) return +u.toFixed(2); } return null; });   // a spot on the box with the wall showing just beside it
  await req('POST', '/draw?raw=1&look=' + look.look, JSON.stringify({ subject: [eu, .5], depth: 2.3, items: [{ type: 'circle', at: [eu, .5], r: .03 }, { type: 'circle', at: [eu, .5], r: .03, behind: true }, { type: 'circle', at: [eu, .5], r: .03, behind: .5 }, { type: 'circle', at: [eu, .5], r: .03, front: .5 }] })); await W(2500);
  const ds = await J(() => { const g = T.S.groups[T.S.groups.length - 1], h = T.S.headPos; return g.items.map(q => { const b = new THREE.Box3().setFromObject(q.obj), v = new THREE.Vector3(); b.getCenter(v); return +v.distanceTo(h).toFixed(2); }); });
  ok('behind lands on the wall behind the box; numbers move it by metres either way', eu && ds.length === 4 && ds[0] < 3 && ds[1] > ds[0] * 1.5 && Math.abs(ds[2] - ds[0] - .5) < .12 && Math.abs(ds[0] - ds[3] - .5) < .12, { at: eu, metres: ds });
  // the quick way of reading: the map's own numbers, taken in one go and checked once against the slow way
  await J(() => { const Wd = 160, Hd = 90, data = new Uint16Array(Wd * Hd); for (let j = 0; j < Hd; j++) for (let i = 0; i < Wd; i++) data[j * Wd + i] = i / Wd < .33 ? 2000 : 4000; T.S.cloud = null; T.S.depth = { usage: 'cpu-optimized', fmt: 'luminance-alpha' };
    T.S.jobs.push(() => { Object.getPrototypeOf(T.S.frame).getDepthInformation = function () { return { width: Wd, height: Hd, data: data.buffer, rawValueToMeters: .001, normDepthBufferFromNormView: { matrix: new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]) }, getDepthInMeters: (x, y) => x < .33 ? 2 : 4 }; }; }); });
  await W(1200); r = await wallAt(); ok('quick reading: agrees with the slow one and gives the same room', await J(() => T.S.depth.fast === true) && r.n > 2000 && Math.abs(r.mid - 4) < .15 && r.left > 1.9 && r.left < 2.6, r);
  // 2. a texture: each format, flat and layered, read back through the small drawing pass
  for (const [fmt, arr] of [['unsigned-short', false], ['unsigned-short', true], ['float32', false], ['float32', true], ['luminance-alpha', false]]) {
    await J(([fmt, arr]) => { const gl = T.renderer.getContext(), Wd = 64, Hd = 40, tgt = arr ? gl.TEXTURE_2D_ARRAY : gl.TEXTURE_2D, prev = gl.getParameter(arr ? gl.TEXTURE_BINDING_2D_ARRAY : gl.TEXTURE_BINDING_2D), tex = gl.createTexture(); gl.bindTexture(tgt, tex);
      const mm = (i, j) => (i / Wd < .33 ? 2000 : 4000); let data, inf, f, ty;
      // rows of the depth buffer run top to bottom, as on a device (normDepthBufferFromNormView is the identity here)
      if (fmt === 'unsigned-short') { data = new Uint16Array(Wd * Hd); for (let j = 0; j < Hd; j++) for (let i = 0; i < Wd; i++) data[j * Wd + i] = mm(i, j); inf = gl.R16UI; f = gl.RED_INTEGER; ty = gl.UNSIGNED_SHORT; }
      else if (fmt === 'float32') { data = new Float32Array(Wd * Hd); for (let j = 0; j < Hd; j++) for (let i = 0; i < Wd; i++) data[j * Wd + i] = mm(i, j); inf = gl.R32F; f = gl.RED; ty = gl.FLOAT; }
      else { data = new Uint8Array(Wd * Hd * 2); for (let j = 0; j < Hd; j++) for (let i = 0; i < Wd; i++) { const v = mm(i, j); data[(j * Wd + i) * 2] = v & 255; data[(j * Wd + i) * 2 + 1] = v >> 8; } inf = gl.LUMINANCE_ALPHA; f = gl.LUMINANCE_ALPHA; ty = gl.UNSIGNED_BYTE; }
      const al = gl.getParameter(gl.UNPACK_ALIGNMENT), fy = gl.getParameter(gl.UNPACK_FLIP_Y_WEBGL); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      if (arr) { gl.texStorage3D(tgt, 1, inf, Wd, Hd, 2); gl.texSubImage3D(tgt, 0, 0, 0, 0, Wd, Hd, 1, f, ty, data); } else gl.texImage2D(tgt, 0, inf, Wd, Hd, 0, f, ty, data);
      gl.texParameteri(tgt, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(tgt, gl.TEXTURE_MAG_FILTER, gl.NEAREST); gl.pixelStorei(gl.UNPACK_ALIGNMENT, al); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, fy); gl.bindTexture(tgt, prev);
      T.S.cloud = null; T.S.depth = { usage: 'gpu-optimized', fmt, bind: { getDepthInformation: () => ({ texture: tex, textureType: arr ? 'texture-array' : 'texture-2d', imageIndex: 0, width: Wd, height: Hd, rawValueToMeters: .001, normDepthBufferFromNormView: { matrix: new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]) } }) } }; }, [fmt, arr]);
    await W(900); r = await wallAt(); ok('texture, ' + fmt + (arr ? ', layered' : '') + ': wall 4 m, box about 2 m', r.n > 2000 && Math.abs(r.mid - 4) < .15 && r.left > 1.9 && r.left < 2.6 && await J(() => !T.S.depth.off && !T.S.depth.fails), r); }
  // the drawing pass must leave the renderer as it found it: the earlier answer is still on screen and frames still run
  const t0 = await J(() => T.S.now); await W(400); ok('frames still run and the drawing is still up after the texture reads', (await J(() => T.S.now)) - t0 > .3 && await J(() => T.S.groups.length >= 1));
  await p.screenshot({ path: path.join(dir, 'shots/depth-1.png') });
  // Resting must consume the request. Otherwise the same timestamp wakes
  // depth again on the very next frame, even with a complete measurement.
  await J(() => new Promise(resolve => T.S.jobs.push(() => {
    const S = T.S, session = S.frame.session;
    window.depthCalls = [];
    session.resumeDepthSensing = () => depthCalls.push('on');
    session.pauseDepthSensing = () => depthCalls.push('off');
    S.depth = {usage:'cpu-optimized', fmt:'float32', canRest:true, ok:true, resting:true};
    S.depthNeedAt = S.now;
    resolve();
  })));
  await W(1400);
  const woke = await J(() => ({calls:depthCalls, got:T.S.depth.gotSince, resting:T.S.depth.resting}));
  ok('one request gets one depth sample period and stays asleep', woke.calls.join() === 'on,off' && woke.got && woke.resting, woke);
  const cache = await J(() => {
    const S = T.S, cloud = S.cloud;
    S.cloud = {...cloud, t:S.now - 8, pos:S.headPos.clone(), dir:S.headDir.clone()};
    const near = T.cloudNear();
    S.cloud.pos.x += 1;
    const moved = T.cloudNear();
    S.cloud.pos.copy(S.headPos); S.cloud.dir.negate();
    const turned = T.cloudNear();
    S.cloud = cloud;
    return {near, moved, turned};
  });
  ok('only reuse a recent measurement from the same area and direction', cache.near && !cache.moved && !cache.turned, cache);
  await J(() => new Promise(resolve => T.S.jobs.push(() => {
    const session = T.S.frame.session;
    delete session.resumeDepthSensing;
    delete session.pauseDepthSensing;
    resolve();
  })));
  // 3. a read that throws is survived, and after six in a row depth is switched off for the session
  await J(() => { T.S.depth = { usage: 'cpu-optimized', fmt: 'float32' }; T.S.jobs.push(() => { Object.getPrototypeOf(T.S.frame).getDepthInformation = function () { throw new Error('made-up failure'); }; }); });
  await W(2600); ok('six failed reads switch depth off without breaking the session', await J(() => T.S.depth.off === true && T.S.cloud === null && T.S.started));
  console.log(errs.length ? 'PAGE ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
  if (fails || errs.length) process.exitCode = 1;
})();
