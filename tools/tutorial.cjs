// node tools/tutorial.cjs -> walks the tutorial in a window, checks each step and correction, and saves pictures as shots/tut-*.png
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const fs = require('fs'), path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => res(JSON.parse(s || '{}'))); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(2800); await p.screenshot({ path: path.join(out, 'start-page.png') }); const w0 = req('GET', '/next?who=Z&wait=25'); await p.waitForTimeout(300); await p.evaluate(() => { document.getElementById('optTut').checked = true; }); await p.click('#goWin'); await p.waitForTimeout(1500);
  const W = ms => p.waitForTimeout(ms), step = () => p.evaluate(() => T.TUT.step), looks = () => p.evaluate(() => T.S.stats.looks), shot = n => p.screenshot({ path: path.join(out, 'tut-' + n + '.png') }); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const press = async ms => { await p.mouse.move(640, 300); await p.mouse.down(); await W(ms); await p.mouse.up(); };
  ok('ticking the box starts with the opening: what this is', await step() === 'intro1', await step()); await W(1500); await shot('0intro1');
  let st0 = ''; for (let i = 0; i < 60 && st0 !== 'demo'; i++) { await W(300); st0 = await step(); } let on = false; for (let i = 0; i < 20 && !on; i++) { await W(300); on = await p.evaluate(() => T.TUT.demoOn === true && T.S.groups.length > 0); }
  ok('then pre-made examples play, with no need of Claude: drawn in front of him as a real answer would be', st0 === 'demo' && on, { step: st0, drawings: await p.evaluate(() => T.S.groups.length) }); await W(3500); await shot('0demo1'); await W(3000); await shot('0demo2');
  const tDemo = Date.now(); for (let i = 0; i < 90 && st0 !== 'pinch'; i++) { await W(400); st0 = await step(); } ok('one example, and then it is his turn at once: the quick pinch', st0 === 'pinch', st0);
  ok('the opening and its example are over in well under half a minute', await p.evaluate(() => T.S.now) < 30, +(await p.evaluate(() => T.S.now)).toFixed(1));
  const at = async (q, per) => { const a = await p.evaluate(per => (T.S.now - T.TUT.since) % per, per); await W(((q - a + per * 2) % per) * 1000); }; await at(.2, 3); await shot('1pinch-rising'); await at(.5, 3); await shot('1pinch-open'); await at(.72, 3); await shot('1pinch-closed'); await at(1.3, 3); await shot('1pinch-leaving');   // the hand coming up, open, mid-tap, and going down
  const fake = (before, during) => p.evaluate(([b, d]) => { T.EAR.fake = (x, y) => Math.abs((y - x) - 2400) < 1 ? b : d; }, [before, during]); await fake(0, 0);
  const n0 = await looks(); await press(900); await W(1500); ok('a pinch held too long says "Quicker"', await step() === 'quicker', await step()); await shot('2quicker'); await W(1800); ok('the real hand model is in use', await p.evaluate(() => T.HAND3.state === 'ready'), await p.evaluate(() => T.HAND3.state)); ok('then it shows the move again', await step() === 'pinch', await step());
  for (let i = 0; i < 4; i++) { await press(900); await W(3200); } ok('four more slow pinches and it is still asking for a quick one: a wrong move never moves on', await step() === 'pinch', await step());
  await press(90); await W(450); ok('a quick pinch is cheered at once: "that is right", with no separate scene for lowering the hand', await step() === 'right1', await step()); await shot('3right'); await W(3600);
  ok('then it teaches holding to ask', await step() === 'hold', await step()); await at(2.0, 5.4); await shot('4hold');
  await press(90); await W(700); ok('a quick pinch here says "Keep holding"', await step() === 'keepholding', await step()); await W(2400);
  await p.mouse.move(640, 300); await p.mouse.down(); await W(1100); ok('holding shows it is listening', await step() === 'hearing', await step()); await shot('5listening'); await p.mouse.up(); await W(500);
  ok('letting go without a word says "Did not hear you"', await step() === 'unheard', await step()); await shot('6unheard'); await W(2500);
  await fake(0, .12); await press(1100); await W(500); ok('a few faint words say "A little louder"', await step() === 'louder', await step()); await shot('6louder'); await W(3000); ok('and then it asks again', await step() === 'hold', await step());
  await fake(1.2, 0); await press(1000); await W(500); ok('talking just before a held pinch counts too: "that is right"', await step() === 'right2', await step()); await shot('6right'); await W(2000);
  ok('then it teaches the loop', await step() === 'loop', await step()); await at(2.9, 5.6); await shot('7loop');
  await press(90); await W(700); ok('a plain pinch here says "Draw while pinched"', await step() === 'drawloop', await step()); await W(2400);
  const ring = async (cx, cy, rx, ry) => { await p.mouse.move(cx - rx, cy); await p.mouse.down(); await W(650); for (let i = 0; i <= 24; i++) { const a = i / 24 * Math.PI * 2; await p.mouse.move(cx + Math.cos(a + Math.PI) * rx, cy + Math.sin(a + Math.PI) * ry); await W(40); } await p.mouse.up(); await W(500); };
  const ap = await p.evaluate(() => { const v = T.TUT.target.g.position.clone().project(T.camera), r = T.S.winRect; return [r[0] + (v.x + 1) / 2 * r[2], r[1] + (1 - v.y) / 2 * r[3]]; }); ok('an apple hangs there to be circled', ap[0] > 100 && ap[0] < 1180 && ap[1] > 40 && ap[1] < 680, ap.map(Math.round));
  await ring(ap[0] + 330, ap[1] + 60, 90, 60); ok('a ring drawn somewhere else says "Round the apple"', await step() === 'round', await step()); await shot('7round'); await W(3300); ok('and it asks again', await step() === 'loop', await step());
  await ring(ap[0], ap[1], 110, 90);
  ok('a ring round the apple is cheered', await step() === 'right3', await step()); await shot('7right'); await W(2700); ok('and the closing line shows', await step() === 'done', await step()); await shot('8done');
  ok('nothing at all was sent during the tutorial', await looks() === n0, { before: n0, after: await looks() });
  await p.evaluate(() => { T.EAR.fake = null; }); const w = req('GET', '/next?who=Z&wait=20'); await W(300); await press(90); const lk = await w; await W(400);
  ok('the first pinch after it is a real look, marked as a beginner\'s', !!lk.look && lk.beginner === true && await p.evaluate(() => !T.TUT.on), { look: lk.look, beginner: lk.beginner });
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
