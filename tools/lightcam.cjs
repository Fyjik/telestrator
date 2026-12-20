// node tools/lightcam.cjs -> the glasses' own camera path with a stand-in camera picture (the emulator has none): a picture nobody asked for is shrunk on the
// graphics chip and read back without stopping the drawing, and must come out the same picture, the right way up, as the full read gives.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const IW = process.env.IWER || '/Users/hemanthasirvatham/Claude/bloom/tools/node_modules/iwer/build/iwer.min.js', dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = process.env.PORT || 8822;
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e)));
  await p.addInitScript(fs.readFileSync(IW, 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);');
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&hf=1&company=0&beds=0'); await p.waitForTimeout(1200);
  const J = (f, a) => p.evaluate(f, a), W = ms => p.waitForTimeout(ms); let fails = 0;
  const ok = (name, v, extra) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + name + (extra !== undefined ? '  ' + JSON.stringify(extra) : '')); };
  await J(() => { document.getElementById('optGlance').checked = false; }); await p.click('#goSkip'); await W(2500);
  ok('session started', await J(() => T.S.mode === 'xr' && T.S.started));
  // a stand-in camera: 1920 by 1080, red above, blue below, a white block top left
  await J(() => { const CW = 1920, CH = 1080;
    window.XRWebGLBinding = class { constructor(session, gl) { const t = this.tex = gl.createTexture(), px = new Uint8Array(CW * CH * 4);
        for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { const i = (y * CW + x) * 4, top = y >= CH / 2 /* GL rows run bottom to top */, white = top && y > CH * .8 && x < CW * .2; px[i] = white ? 255 : top ? 220 : 20; px[i + 1] = white ? 255 : 30; px[i + 2] = white ? 255 : top ? 20 : 220; px[i + 3] = 255; }
        gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, CW, CH, 0, gl.RGBA, gl.UNSIGNED_BYTE, px); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.bindTexture(gl.TEXTURE_2D, null); }
      getCameraImage() { return this.tex; } };
    const V = T.S.viewerPose.views[0].constructor; Object.defineProperty(V.prototype, 'camera', { configurable: true, get() { return { width: CW, height: CH }; } });
    T.S.wantBinding = true; });
  const sample = P => P && ({ src: P.src, w: P.w, h: P.h, gw: P.gw, gh: P.gh, top: Math.round(P.gray[Math.round(P.gh * .3) * P.gw + (P.gw >> 1)]), bottom: Math.round(P.gray[Math.round(P.gh * .8) * P.gw + (P.gw >> 1)]), corner: Math.round(P.gray[Math.round(P.gh * .05) * P.gw + Math.round(P.gw * .08)]), light_ms: P.light_ms });
  const full = await J(async s => { const P = await T.grabNext(); return eval('(' + s + ')')(P); }, sample.toString());
  ok('the full read gives the stand-in picture the right way up', full && full.src === 'glasses camera' && full.top > full.bottom + 20 && full.corner > 240, full);
  const frames0 = await J(() => T.S.now);
  const light = await J(async s => { const P = await T.grabNext(true); return eval('(' + s + ')')(P); }, sample.toString());
  ok('the light read gives the same picture', light && light.src === 'glasses camera' && light.light_ms != null && Math.abs(light.top - full.top) < 4 && Math.abs(light.bottom - full.bottom) < 4 && Math.abs(light.corner - full.corner) < 6 && light.w === full.w && light.h === full.h, light);
  ok('it did not fall back', await J(() => !T.LG.bad && T.LG.n === 1), await J(() => ({ bad: T.LG.bad, n: T.LG.n, key: T.LG.key })));
  // several in a row, and frames keep running through them
  const many = await J(async () => { const out = []; for (let i = 0; i < 6; i++) { const P = await T.grabNext(true); out.push(P ? P.light_ms : null); await new Promise(r => setTimeout(r, 120)); } return out; });
  ok('six more light reads all come back', many.every(m => m != null) && await J(() => !T.LG.bad), many);
  const again = await J(async s => { const P = await T.grabNext(); return eval('(' + s + ')')(P); }, sample.toString());
  ok('a full read still works after them', again && again.top === full.top && again.light_ms == null, again);
  ok('things are still drawn after it (the drawing state was put back)', (await J(() => T.S.now)) > frames0 && await J(() => { const c = T.renderer ? T.renderer.getContext() : null; return !c || c.getError() === 0; }));
  const enc = await J(async () => { const c = document.createElement('canvas'); c.width = 1000; c.height = 563; const x = c.getContext('2d'); x.fillStyle = '#c33'; x.fillRect(0, 0, 1000, 563); const t0 = performance.now(), u = await T.encodeOff(c, .82); return { ok: typeof u === 'string' && u.startsWith('data:image/jpeg;base64,') && u.length > 2000, ms: Math.round(performance.now() - t0), by: T.encState() }; });
  ok('an unasked picture is encoded off the drawing thread', enc.ok && enc.by === 'worker', enc);
  const fallback = await J(async () => {
    const proto = WebGL2RenderingContext.prototype, fence = proto.fenceSync;
    const bitmap = window.createImageBitmap;
    try {
      proto.fenceSync = undefined;
      const first = await T.grabNext(true);
      proto.fenceSync = fence;
      const later = await T.grabNext(true);
      window.createImageBitmap = () => Promise.reject(new Error('encoder unavailable'));
      const encoded = await T.encodeOff(document.createElement('canvas'), .82);
      return {full:[first,later].every(p => p && p.src === 'glasses camera' && p.light_ms == null),
        page: !encoded && T.encState() === 'page'};
    } finally {
      proto.fenceSync = fence;
      window.createImageBitmap = bitmap;
    }
  });
  ok('a failed fast capture keeps the picture and later captures use the full path', fallback.full, fallback);
  ok('if the encoder fails the page can encode the original canvas', fallback.page);
  ok('no page errors', !errs.length, errs.slice(0, 3));
  await b.close(); console.log(fails ? fails + ' FAILED' : 'ALL GOOD'); process.exit(fails ? 1 : 0);
})();
