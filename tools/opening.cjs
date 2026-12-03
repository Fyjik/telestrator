// node tools/opening.cjs -> the start of the tutorial in an emulated headset (IWER): a tap with the hand left up waits for the hand to drop;
// and with Claude asleep the tutorial waits under the waking notes, then plays the opening and a real example. May wait two minutes for an earlier stand-in watcher to count as gone.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const fs = require('fs'), path = require('path'), http = require('http');
const IW = '/Users/hemanthasirvatham/Claude/bloom/tools/node_modules/iwer/build/iwer.min.js', dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822), out = path.join(dir, 'shots');
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => res(JSON.parse(s || '{}'))); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  let fails = 0, p; const errs = [], ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); }, W = ms => p.waitForTimeout(ms);
  const open = async q => { const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); p = await ctx.newPage(); p.on('pageerror', e => errs.push(String(e.stack || e)));
    await p.addInitScript(fs.readFileSync(IW, 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);'); await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&' + q); };
  await open('nowait=1');
  await W(1500); await p.click('#goAR'); await W(2500); const J = (f, a) => p.evaluate(f, a), step = () => J(() => T.TUT.step);
  const tap = async (ms = 80) => { await J(() => XD.controllers.right.updateButtonValue('trigger', 1)); await W(ms); await J(() => XD.controllers.right.updateButtonValue('trigger', 0)); };
  await J(() => { T.tutStep('pinch'); window.fakeHand = setInterval(() => { T.S.rays.set('fake', { tip: T.S.headPos.clone().addScaledVector(T.S.headDir, .4), t: T.S.now, o: T.S.headPos.clone(), d: T.S.headDir.clone() }); }, 30); }); await W(600);
  await tap(); await W(500); ok('a good tap with the hand still up is not yet passed', await step() === 'pinch', await step()); await W(900); ok('it then says "now hand down", without an error', await step() === 'handdown', await step());
  await p.screenshot({ path: path.join(out, 'open-handdown.png') }); await W(4000); ok('and it waits there: it does not go back and ask for the pinch again', await step() === 'handdown', await step());
  await tap(900); await W(600); ok('a stray pinch while waiting changes nothing', await step() === 'handdown', await step());
  await J(() => { clearInterval(window.fakeHand); T.S.rays.delete('fake'); }); await W(900); ok('the moment the hand drops it is cheered', await step() === 'right1', await step());
  await J(() => T.TUT.look && fetch('cancel?look=' + T.TUT.look, { method: 'POST', body: '{}' })); await W(300); await p.context().close(); await open('wake=1');   // the first page's own example look must not be left for the next page's watcher
  for (let i = 0; i < 70; i++) { await W(2000); if ((await req('GET', '/state')).watcher_waiting === 0 && await p.evaluate(() => T.S.watching === false)) break; }
  ok('nobody is watching to begin with', await p.evaluate(() => T.S.watching === false)); await p.click('#goAR'); await W(5000);
  const st = () => p.evaluate(() => ({ step: T.TUT.step, panel: !!T.TUT.g, mode: T.NOTE.mode, note: T.NOTE.cur ? T.NOTE.cur.text || true : null, looks: T.S.stats.looks }));
  let s = await st(); ok('the tutorial waits, with the waking notes and no panel', s.step === 'waking' && !s.panel && s.mode === 'wake' && s.looks === 0, s); await p.screenshot({ path: path.join(out, 'open-waking.png') });
  const w0 = req('GET', '/next?who=Y&wait=25'); let t0 = Date.now(), got = ''; for (let i = 0; i < 30 && got !== 'intro1'; i++) { await W(400); got = (await st()).step; }
  ok('when Claude is there the opening begins', got === 'intro1', { step: got, after_s: (Date.now() - t0) / 1000 }); const lk = await w0; ok('and the example look goes, marked as the introduction', !!lk.look && lk.intro === true, { look: lk.look, intro: lk.intro });
  await req('POST', '/draw?raw=1&look=' + lk.look, JSON.stringify({ depth: 2, steps: [{ say: 'An example line.', items: [{ type: 'circle', at: [.4, .4], r: .08 }] }] }));
  let demo = false; for (let i = 0; i < 40 && !demo; i++) { await W(400); demo = await p.evaluate(() => T.TUT.step === 'demo' && T.TUT.demoOn); } ok('the example plays in the glasses after the opening', demo, await st());
  let how = ''; for (let i = 0; i < 40 && how !== 'pinch'; i++) { await W(400); how = (await st()).step; } ok('then the practice begins', how === 'pinch', how);
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
