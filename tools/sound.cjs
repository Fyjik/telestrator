// node tools/sound.cjs -> the waiting sound and the music. Checks that an atmosphere (a-*) plays by default while it thinks and stops when the answer comes, that the start page's
// switch turns it off, that ?beds=music brings the fuller loops back, that a step can lay an underscore under itself and it goes out with the film, and that every sound the page
// can name (atmospheres, loops, motifs, one sample of every instrument's every step) exists as a file.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s)); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  let fails = 0; const errs = []; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const open = async (query, before) => { const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); p.on('pageerror', e => errs.push(String(e.stack || e))); await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1' + query); await p.waitForTimeout(1500); if (before) await p.evaluate(before); await p.click('#goWin'); await p.waitForTimeout(2000); return p; };
  const pinch = async p => { const w = req('GET', '/next?who=Z&wait=20'); await p.waitForTimeout(300); await p.mouse.move(640, 330); await p.mouse.down(); await p.waitForTimeout(90); await p.mouse.up(); return await w; };
  // 1. by default: an atmosphere while it thinks, gone when the answer comes, a different one next time
  let p = await open(''); ok('the switch is on the start page, and on', await p.evaluate(() => { const o = document.getElementById('optBed'); return !!o && o.checked; }));
  const names = [];
  for (let n = 0; n < 3; n++) { const A = await pinch(p); await p.waitForTimeout(2600); const on = await p.evaluate(() => T.BED.on); names.push(on); ok('wait ' + (n + 1) + ': an atmosphere is playing', /^a-/.test(on || ''), on);
    await req('POST', '/draw?look=' + A.look, JSON.stringify({ subject: [0.5, 0.3], say: 'There it is.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] })); await p.waitForTimeout(2600); ok('wait ' + (n + 1) + ': it stops when the answer comes', await p.evaluate(() => T.BED.on === null)); await p.waitForTimeout(1200); }
  ok('each wait had a different one', new Set(names).size === 3, names);
  // 2. every sound the page can name is there
  const missing = await p.evaluate(async () => { const want = [...T.BED.air, ...T.BED.full, ...T.BED.music, ...T.SND.motifs.map(n => 'm-' + n), 'boot', 'tutorial']; for (const [k, I] of Object.entries(T.SND.inst)) for (let q = I[0]; q <= I[1]; q += 6) want.push('i-' + k + '-' + q); const bad = []; await Promise.all(want.map(n => fetch('sounds/' + n + '.mp3', { method: 'HEAD' }).then(r => { if (!r.ok) bad.push(n); }).catch(() => bad.push(n)))); return { n: want.length, bad }; });
  ok('every atmosphere, loop, motif and instrument sample exists (' + missing.n + ' files)', missing.bad.length === 0, missing.bad.slice(0, 8));
  ok('the wake set is part of the atmospheres', await p.evaluate(() => T.BED.wake.every(n => T.BED.air.includes(n)) && T.BED.air.length >= 30));
  // 3. an underscore under a step: there while the film runs, gone after it
  { const A = await pinch(p); await req('POST', '/draw?look=' + A.look, JSON.stringify({ subject: [0.5, 0.3], steps: [{ say: 'Round it goes.', under: 'orbit', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }], pause: 1.5 }, { say: 'And round again.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.08 }], pause: 0.3 }] })); await p.waitForTimeout(2200);
    ok('the underscore plays under the step that asked for it', await p.evaluate(() => T.SND.underName === 'w-orbit' && !!T.SND.on.under), await p.evaluate(() => T.SND.underName)); ok('no atmosphere over it', await p.evaluate(() => T.BED.on === null)); await p.waitForTimeout(9000);
    ok('it goes out with the film', await p.evaluate(() => T.SND.underName === null && !T.SND.on.under)); }
  await p.context().close();
  // 4. switched off on the start page: silence while it thinks
  p = await open('', () => { document.getElementById('optBed').checked = false; }); { const A = await pinch(p); await p.waitForTimeout(2600); ok('switched off: nothing plays while it thinks', await p.evaluate(() => T.BED.on === null)); await req('POST', '/draw?look=' + A.look, JSON.stringify({ subject: [0.5, 0.3], say: 'There.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] })); await p.waitForTimeout(1500); } await p.context().close();
  // 5. ?beds=music: the fuller loops
  p = await open('&beds=music'); { const A = await pinch(p); await p.waitForTimeout(2600); const on = await p.evaluate(() => T.BED.on); ok('?beds=music plays a musical loop', /^w-/.test(on || ''), on); await req('POST', '/draw?look=' + A.look, JSON.stringify({ subject: [0.5, 0.3], say: 'There.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] })); await p.waitForTimeout(1500); } await p.context().close();
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); if (errs.length) fails++; console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
