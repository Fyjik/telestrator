// node tools/lineup.cjs -> the camera line-up tool in the emulated headset: outlines appear, a pinch drags them, the result is kept on the Mac and read back
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const fs = require('fs'), path = require('path');
const IW = '/Users/hemanthasirvatham/Claude/bloom/tools/node_modules/iwer/build/iwer.min.js', dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822);
(async () => {
  try { fs.unlinkSync(path.join(dir, 'cal.test.json')); } catch (e) {}
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); let p = await ctx.newPage(); const errs = [];
  const wire = pg => { pg.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); pg.on('pageerror', e => errs.push(String(e.stack || e))); }; wire(p);
  const boot = async pg => { await pg.addInitScript(fs.readFileSync(IW, 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);'); await pg.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await pg.waitForTimeout(1500); };
  await boot(p); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); }, J = (f, a) => p.evaluate(f, a), W = ms => p.waitForTimeout(ms);
  ok('the start screen says how things stand', /asleep|Connected|Waking|wakes up/.test(await J(() => document.getElementById('ready').textContent)), await J(() => document.getElementById('ready').textContent));
  await p.click('#goSkip'); await W(2500); ok('session started', await J(() => T.S.mode === 'xr' && T.S.started));
  ok('there is a sixth sign in the controls for lining up', await J(() => T.chips.length === 6 && T.chips[4].def.id === 'cal'));
  const c0 = await J(() => ({ yaw: T.CFG.yaw, pitch: T.CFG.pitch, px: T.CFG.px, py: T.CFG.py })); await J(() => T.control('cal')); await W(500);
  ok('pinching the sign does not freeze the view at once: it waits for a still look at something', await J(() => T.CAL.armed && !T.CAL.on));
  await J(() => { T.S.rays.set('up', { tip: T.S.headPos.clone(), o: T.S.headPos.clone(), d: T.S.headDir.clone(), t: T.S.now }); window.__up = setInterval(() => { T.S.rays.get('up').t = T.S.now; }, 20); }); await W(2600);
  ok('while a hand is up it keeps waiting', await J(() => T.CAL.armed && !T.CAL.on)); await J(() => { clearInterval(window.__up); T.S.rays.delete('up'); }); await W(1600);
  ok('outlines of what the camera sees are hung in the room', await J(() => T.CAL.on && !!T.CAL.quad && T.CAL.quad.material.map.image.width === 640), await J(() => ({ d: +T.CAL.d.toFixed(2), measured: T.CAL.measured }))); await p.waitForTimeout(2200); await p.screenshot({ path: path.join(dir, 'shots/lineup.png') });
  // a made-up hand: pinch, move it to the right and up by known angles, let go
  await J(() => { const S = T.S, f = S.headDir.clone(), r = new (f.constructor)(1, 0, 0).applyQuaternion(new (T.CAL.quad.quaternion.constructor)().setFromRotationMatrix(S.head)), tip = S.headPos.clone().addScaledVector(f, .45); window.__r = r; window.__tip0 = tip.clone(); S.rays.set('calhand', { tip, o: tip, d: f, t: S.now }); window.__iv = setInterval(() => { const q = S.rays.get('calhand'); q.t = S.now; }, 20); T.CAL.grab = { src: 'calhand' }; }); await W(200);
  await J(() => { const q = T.S.rays.get('calhand'); q.tip = window.__tip0.clone().addScaledVector(window.__r, .45 * Math.tan(.05)).add(new (q.tip.constructor)(0, .45 * Math.tan(.03), 0)); q.o = q.tip; }); await W(300);
  const c1 = await J(() => ({ yaw: T.CFG.yaw, pitch: T.CFG.pitch, px: T.CFG.px || 0 })); await J(() => { T.CAL.grab = null; clearInterval(window.__iv); });
  const k = 180 / Math.PI * .4; ok('dragging right turns the camera right, dragging up turns it up, at two fifths of the hand\'s travel', Math.abs((c0.yaw - c1.yaw) - .05 * k) < .15 && Math.abs((c1.pitch - c0.pitch) - .03 * k) < .15, { before: c0, after: c1, expect: { yaw: +(c0.yaw - .05 * k).toFixed(2), pitch: +(c0.pitch + .03 * k).toFixed(2) } });
  const d = await J(() => T.CAL.d); await J(() => T.control('cal')); await W(900); const c2 = await J(() => ({ yaw: T.CFG.yaw, pitch: T.CFG.pitch, px: T.CFG.px, py: T.CFG.py, far: T.CAL.far, near: T.CAL.near, on: T.CAL.on }));
  const kk = 180 / Math.PI, effFar = c2.yaw + c2.px / d * kk, effNear = c2.yaw + c2.px / .5 * kk, want = c1.yaw + c1.px / d * kk;   /* what he lined up is the angle that fits at that distance: the camera's turn plus what its place to one side of the head amounts to there (since run 25 the built-in close fit is read as a place, not a turn) */
  ok('after a far line-up the fit holds at that distance and still holds at half a metre', !c2.on && d >= 1.5 && Math.abs(effFar - want) < .05 && Math.abs(effNear - 1.4) < .05, { d: +d.toFixed(2), yaw: +c2.yaw.toFixed(2), px_cm: +(c2.px * 100).toFixed(2), at_far: +effFar.toFixed(2), at_half_metre: +effNear.toFixed(2) });
  let saved = null; try { saved = JSON.parse(fs.readFileSync(path.join(dir, 'cal.test.json'), 'utf8')); } catch (e) {} ok('it is kept on the Mac', !!(saved && saved.far && Math.abs(saved.far.yaw - want) < .05), saved);
  await p.close(); p = await ctx.newPage(); wire(p); await boot(p); await W(800); const c3 = await J(() => ({ yaw: T.CFG.yaw, pitch: T.CFG.pitch, px: T.CFG.px, py: T.CFG.py }));
  ok('and a fresh page starts with it', Math.abs(c3.yaw - c2.yaw) < .01 && Math.abs(c3.px - c2.px) < .0005 && Math.abs(c3.pitch - c2.pitch) < .01, c3);
  // the tick box on the start screen: line up first, then the tutorial if that was ticked too
  await p.click('#more'); await p.check('#optCal', { force: true }); await p.click('#goAR'); await W(2200); ok('ticking the box on the start screen begins with the line-up', await J(() => T.CAL.armed && !T.TUT.on)); await W(1800);
  ok('and the outlines come up by themselves', await J(() => T.CAL.on)); await J(() => T.control('cal')); await W(600); ok('the tutorial follows once the line-up is closed', await J(() => !T.CAL.on && T.TUT.on), await J(() => T.TUT.step));
  ok('the box is not left ticked', await J(() => !document.getElementById('optCal').checked));
  // the camera's delay, once measured, is kept with the line-up
  await J(() => { T.LAG.lag = .183; return fetch('cal?test=1', { method: 'POST', body: JSON.stringify({ near: T.CAL.near, far: T.CAL.far, lag: .183 }) }); }); await W(300); await J(() => fetch('cal?test=1', { method: 'POST', body: JSON.stringify({ near: T.CAL.near, far: T.CAL.far }) })); await W(300);
  let sv = null; try { sv = JSON.parse(fs.readFileSync(path.join(dir, 'cal.test.json'), 'utf8')); } catch (e) {} ok('a measured camera delay is kept on the Mac, and survives a later line-up', !!sv && sv.lag === .183, sv && sv.lag);
  await p.close(); p = await ctx.newPage(); wire(p); await boot(p); await W(800); ok('and a fresh page starts with that delay', await J(() => T.LAG.lag === .183), await J(() => T.LAG.lag));
  try { fs.unlinkSync(path.join(dir, 'cal.test.json')); } catch (e) {}
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
