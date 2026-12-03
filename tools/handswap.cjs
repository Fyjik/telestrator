// node tools/xr.cjs -> the glasses path in an emulated headset (IWER) with a file as the camera stream. An emulator is not the glasses:
// it has no camera of its own, so this exercises only the "ordinary camera stream" route, pinch, the answer and the drawing.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const fs = require('fs'), path = require('path');
const IW = '/Users/hemanthasirvatham/Claude/bloom/tools/node_modules/iwer/build/iwer.min.js', dir = process.env.TELE_DIR || '/Users/hemanthasirvatham/Claude/telestrator';
const http = require('http');
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: +(process.env.PORT || 8822), path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => res(JSON.parse(s || '{}'))); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('console', m => { if (m.type() === 'warning' && /nothing drawn|item skipped|kit tool|sketch:/.test(m.text())) console.log('  warn: ' + m.text().slice(0, 260)); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.addInitScript(fs.readFileSync(IW, 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);');
  await p.goto('http://127.0.0.1:' + (process.env.PORT || 8822) + '/?nomic=1&test=1'); await p.waitForTimeout(1200);
  const J = (f, a) => p.evaluate(f, a), W = ms => p.waitForTimeout(ms); let fails = 0;
  const ok = (name, v, extra) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + name + (extra !== undefined ? '  ' + JSON.stringify(extra) : '')); };
  ok('AR is offered', await J(() => !document.getElementById('goAR').disabled));
  await J(() => { document.getElementById('optGlance').checked = false; }); await p.click('#goSkip'); await W(2500);
  ok('session started', await J(() => T.S.mode === 'xr' && T.S.started), await J(() => ({ feats: T.S.feats, camErr: T.S.camErr || null })));
  const t0 = await J(() => T.S.now); await W(500); ok('frames run inside the session', (await J(() => T.S.now)) - t0 > .3);
  // a made-up tracked hand: first resting low out of view, then raised right beside what the pinch aims at
  await J(() => { XD.controllers.right.position.set(.2, .75, -.35); XD.controllers.left.position.set(-.2, .75, -.35); });   // the emulator's controller counts as a hand: rest it below the picture, as a hand in a lap is
  await J(() => { window.__hand = 'low'; setInterval(() => { const S = T.S, ctl = [...S.rays.values()].find(r => r.o && r.d && !r.fake); if (!ctl) return; const tgt = ctl.o.clone().addScaledVector(ctl.d, 3), dir = tgt.clone().sub(S.headPos).normalize();
      const tip = window.__hand === 'low' ? S.headPos.clone().addScaledVector(S.headDir, .4).add(S.headPos.clone().set(0, -.7, 0)) : S.headPos.clone().addScaledVector(dir, .45); const down = S.headPos.clone().set(0, -.18, 0);
      S.rays.set('fake', { fake: true, tip, thumb: tip.clone().add(S.headPos.clone().set(.01, 0, 0)), wrist: tip.clone().add(down), o: tip.clone(), d: dir, t: S.now, hand: 'right' }); }, 30); });
  await W(3000); const kept = await J(() => T.RING.a.filter(f => f && f.t).length); await J(() => { window.__hand = 'up'; }); await W(500);
  const watcher = req('GET', '/next?wait=20'); await W(200); await J(() => XD.controllers.right.updateButtonValue('trigger', 1)); await W(120); await J(() => XD.controllers.right.updateButtonValue('trigger', 0));
  const look = await watcher; await W(600); const log = fs.readFileSync(path.join(dir, 'crumbs.log'), 'utf8').trim().split('\n').slice(-12).filter(l => /his hand|before his hand|earlier picture/.test(l)).map(l => l.slice(9, 200));
  ok('with his hand raised beside the thing, a picture from before it came up is sent', log.some(l => /before his hand came up/.test(l)), { kept, log, look: look.look, hand_in_the_way: look.hand_in_the_way });
  // a long held pinch with the hand up the whole time: the ordinary recent pictures all have the hand in them, so the kept hand-free one is used
  await J(() => { T.S.waitingFor = null; window.__hand = 'low'; }); await W(2500); await J(() => { window.__hand = 'up'; }); await W(600);
  const w2 = req('GET', '/next?wait=20'); await W(200); await J(() => XD.controllers.right.updateButtonValue('trigger', 1)); await W(4300); await J(() => XD.controllers.right.updateButtonValue('trigger', 0));
  const look2 = await w2; await W(600); const log2 = fs.readFileSync(path.join(dir, 'crumbs.log'), 'utf8').trim().split('\n').slice(-8).filter(l => /his hand|before his hand|earlier picture/.test(l)).map(l => l.slice(9, 220)), m2 = (log2.join(' ').match(/"age_s":([\d.]+)/g) || []).map(x => +x.slice(8)).pop();
  ok('after a four second hold with the hand up (longer, with no words, is taken for a hand holding something), the kept hand-free picture is sent', m2 > 3.6, { log2, look: look2.look, hand_in_the_way: look2.hand_in_the_way });
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
