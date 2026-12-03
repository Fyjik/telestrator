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
  ok('ticking the box starts with the opening: what this is', await step() === 'intro1', await step()); await W(1500); await shot('0intro1'); const lk0 = await w0;
  ok('meanwhile a real look at what he is facing goes to Claude, marked as the introduction', !!lk0.look && lk0.intro === true, { look: lk0.look, intro: lk0.intro });
  await req('POST', '/draw?raw=1&look=' + lk0.look, JSON.stringify({ depth: 2, steps: [{ say: 'An example line.', items: [{ type: 'circle', at: [.4, .4], r: .08 }, { type: 'script', at: [.4, .2], text: 'an astrolabe' }] }] }));
  await W(900); ok('the example is held back while the opening plays', await p.evaluate(() => T.S.groups.length === 0 && T.S.queued.size === 1)); await W(1600); ok('second scene of the opening', await step() === 'intro2', await step()); await W(3300); await shot('0intro2');
  let st0 = ''; for (let i = 0; i < 20 && st0 !== 'demo'; i++) { await W(300); st0 = await step(); } await W(2200); ok('then the real example plays: Claude draws on what he was facing', st0 === 'demo' && await p.evaluate(() => T.S.groups.length > 0 && T.TUT.demoOn === true), { step: st0, drawings: await p.evaluate(() => T.S.groups.length) }); await shot('0demo');
  for (let i = 0; i < 40 && st0 !== 'how'; i++) { await W(400); st0 = await step(); } ok('when it has finished: "your turn"', st0 === 'how', st0); await W(700); await shot('0how');
  for (let i = 0; i < 20 && st0 !== 'pinch'; i++) { await W(300); st0 = await step(); } ok('and the practice begins with the quick pinch', st0 === 'pinch', st0);
  const at = async (q, per) => { const a = await p.evaluate(per => (T.S.now - T.TUT.since) % per, per); await W(((q - a + per * 2) % per) * 1000); }; await at(.16, 2.4); await shot('1pinch-rising'); await at(.36, 2.4); await shot('1pinch-open'); await at(.55, 2.4); await shot('1pinch-closed'); await at(.98, 2.4); await shot('1pinch-leaving');   // the hand coming up, open, mid-tap, and going down
  const fake = (before, during) => p.evaluate(([b, d]) => { T.EAR.fake = (x, y) => Math.abs((y - x) - 2400) < 1 ? b : d; }, [before, during]); await fake(0, 0);
  const n0 = await looks(); await press(900); await W(1500); ok('a pinch held too long says "Quicker"', await step() === 'quicker', await step()); await shot('2quicker'); await W(1800); ok('the real hand model is in use', await p.evaluate(() => T.HAND3.state === 'ready'), await p.evaluate(() => T.HAND3.state)); ok('then it shows the move again', await step() === 'pinch', await step());
  for (let i = 0; i < 4; i++) { await press(900); await W(3200); } ok('four more slow pinches and it is still asking for a quick one: a wrong move never moves on', await step() === 'pinch', await step());
  await press(90); await W(450); ok('a quick pinch is cheered at once: "that is right", with no separate scene for lowering the hand', await step() === 'right1', await step()); await shot('3right'); await W(2100);
  ok('then it teaches holding to ask', await step() === 'hold', await step()); await at(2.0, 5.2); await shot('4hold');
  await press(90); await W(700); ok('a quick pinch here says "Keep holding"', await step() === 'keepholding', await step()); await W(2400);
  await p.mouse.move(640, 300); await p.mouse.down(); await W(1100); ok('holding shows it is listening', await step() === 'hearing', await step()); await shot('5listening'); await p.mouse.up(); await W(500);
  ok('letting go without a word says "Did not hear you"', await step() === 'unheard', await step()); await shot('6unheard'); await W(2500);
  await fake(1.2, 0); await press(1000); await W(500); ok('talking just before a held pinch counts too: "that is right"', await step() === 'right2', await step()); await shot('6right'); await W(2000);
  ok('then it teaches the loop', await step() === 'loop', await step()); await at(2.9, 5.6); await shot('7loop');
  await press(90); await W(700); ok('a plain pinch here says "Draw while pinched"', await step() === 'drawloop', await step()); await W(2400);
  await p.mouse.move(540, 250); await p.mouse.down(); await W(650); for (let i = 0; i <= 24; i++) { const a = i / 24 * Math.PI * 2; await p.mouse.move(640 + Math.cos(a + Math.PI) * 100, 250 + Math.sin(a + Math.PI) * 70); await W(40); } await p.mouse.up(); await W(500);
  ok('a drawn loop is cheered', await step() === 'right3', await step()); await W(1400); ok('and the closing line shows', await step() === 'done', await step()); await shot('8done');
  ok('nothing at all was sent during the tutorial', await looks() === n0, { before: n0, after: await looks() });
  await p.evaluate(() => { T.EAR.fake = null; }); const w = req('GET', '/next?who=Z&wait=20'); await W(300); await press(90); const lk = await w; await W(400);
  ok('the first pinch after it is a real look, marked as a beginner\'s', !!lk.look && lk.beginner === true && await p.evaluate(() => !T.TUT.on), { look: lk.look, beginner: lk.beginner });
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
