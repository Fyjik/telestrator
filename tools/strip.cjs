// node tools/strip.cjs [seconds] -> plays the whole tutorial in a window as a newcomer who gets every gesture right first time, takes a picture each second
// and lays them out as contact sheets (shots/strip-N.png), printing when each step began. The way to judge the tutorial's pace and look without the glasses.
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const { open, errs, out } = require('./harness.cjs');
const SECS = +(process.argv[2] || 75), Q = process.env.Q || '', VIEWS = (process.env.VIEWS || '').split(',').filter(Boolean).map(Number); const FRAMES = (process.env.FRAMES || '').split(',').filter(Boolean).map(Number);
(async () => {
  const { p, ctx, W, tap } = await open(Q, { start: null }), b = ctx.browser();
  await W(1000); await p.evaluate(() => { document.getElementById('optTut').checked = true; });
  await p.click('#goWin'); await p.evaluate(() => { T.EAR.fake = () => 0; }); const t0 = Date.now(), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'strip-')); let last = '', n = 0, busy = false, over; const log = [];
  const press = ms => tap(640, 300, ms);
  const act = async st => { busy = true; try { await W(2600);   /* a newcomer watches the move once before trying */
      if (st === 'pinch') await press(90);
      if (st === 'hold') { await p.evaluate(() => { T.EAR.fake = (x, y) => Math.abs((y - x) - 2400) < 1 ? 0 : 1.2; }); await press(1500); await p.evaluate(() => { T.EAR.fake = () => 0; }); }
      if (st === 'loop') { const ap = await p.evaluate(() => { const v = T.TUT.target.g.position.clone().project(T.camera), r = T.S.winRect; return [r[0] + (v.x + 1) / 2 * r[2], r[1] + (1 - v.y) / 2 * r[3]]; }); await p.mouse.move(ap[0] - 110, ap[1]); await p.mouse.down(); await W(650); for (let i = 0; i <= 24; i++) { const a = i / 24 * Math.PI * 2; await p.mouse.move(ap[0] + Math.cos(a + Math.PI) * 110, ap[1] + Math.sin(a + Math.PI) * 90); await W(40); } await p.mouse.up(); }
    } catch (e) { log.push('act failed ' + e); } busy = false; };
  while (Date.now() - t0 < SECS * 1000) { const t = (Date.now() - t0) / 1000, s = await p.evaluate(() => ({ step: T.TUT.on ? T.TUT.step : 'over', now: T.S.now }));
    if (s.step !== last) { log.push(t.toFixed(1) + 's  ' + s.step); last = s.step; if (!busy && ['pinch', 'hold', 'loop'].includes(s.step)) act(s.step); }
    if (VIEWS.length && t >= VIEWS[0]) { const v0 = VIEWS.shift();   /* the same moment seen from the side and from above (yellow ball = his head, grid = a floor 1.4 m under it) */
      await p.evaluate(() => { const c = T.camera; window.__cam = [c.position.clone(), c.quaternion.clone()]; document.querySelector('video').style.visibility = 'hidden'; const gr = new T.THREE.GridHelper(8, 16, 0x335577, 0x1b2a3a); gr.position.set(c.position.x, c.position.y - 1.4, c.position.z - 2); const hd = new T.THREE.Mesh(new T.THREE.SphereGeometry(.09, 12, 10), new T.THREE.MeshBasicMaterial({ color: 0xffcc66 })); hd.position.copy(c.position); window.__extra = [gr, hd]; T.scene.add(gr); T.scene.add(hd); });
      for (const [nm, v] of [['side', [4.2, 0.6, -1.6, 0, -0.3, -1.6]], ['above', [0.01, 5.5, -1.6, 0, -1, -1.6]]]) { await p.evaluate(v => { T.camera.position.set(v[0], v[1], v[2]); T.camera.lookAt(v[3], v[4], v[5]); T.camera.updateMatrixWorld(true); }, v); await W(300); const f = path.join(out, 'strip-' + v0 + 's-' + nm + '.png'); await p.screenshot({ path: f }); console.log('outside', f); }
      await p.evaluate(() => { const c = T.camera; c.position.copy(window.__cam[0]); c.quaternion.copy(window.__cam[1]); c.updateMatrixWorld(true); for (const o of window.__extra) T.scene.remove(o); document.querySelector('video').style.visibility = ''; }); }
    if (t >= n) { await p.screenshot({ path: path.join(tmp, 'f' + String(n).padStart(3, '0') + '.png') }); if (FRAMES.includes(n)) fs.copyFileSync(path.join(tmp, 'f' + String(n).padStart(3, '0') + '.png'), path.join(out, 'strip-f' + n + '.png'));   /* FRAMES=17,22: those seconds kept full size as well */ n++; } await W(120); if (last === 'over' && t > 5 && over === undefined) over = t; if (over !== undefined && t > over + 3) break; }
  console.log(log.join('\n')); console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); await b.close();
  for (const f of fs.readdirSync(out)) if (/^strip-\d+\.png$/.test(f)) fs.unlinkSync(path.join(out, f));
  execFileSync(process.env.FFMPEG || 'ffmpeg', ['-loglevel', 'error', '-y', '-framerate', '1', '-i', path.join(tmp, 'f%03d.png'), '-vf', 'scale=480:-1,tile=4x4', path.join(out, 'strip-%d.png')]);
  console.log(fs.readdirSync(out).filter(f => /^strip-\d+\.png$/.test(f)).sort().map(f => path.join(out, f)).join('\n'));
})();
