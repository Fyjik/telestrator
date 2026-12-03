// node tools/lag.cjs -> the camera-delay measurement, on made-up data with a known answer: how far a picture slid, and which delay explains a head's turning
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const PORT = +(process.env.PORT || 8822);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage(); const errs = []; p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(1200); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const sh = await p.evaluate(() => { let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; const base = []; let v = 0; for (let i = 0; i < 400; i++) { v += rnd() - .5; base.push(v * 40); }
    const prof = off => { const o = new Float32Array(160); for (let i = 0; i < 160; i++) { const x = i + 100 - off, k = Math.floor(x), f = x - k; o[i] = base[k] * (1 - f) + base[k + 1] * f; } const d = new Float32Array(160); for (let i = 1; i < 159; i++) d[i] = o[i + 1] - o[i - 1]; return d; };
    return [3.4, -6.25, 0, 11].map(s => [s, T.lagShift(prof(0), prof(s), 14)]); });
  ok('how far a picture slid is read to a fraction of a pixel', sh.every(([want, got]) => got != null && Math.abs(got - want) < .3), sh.map(q => [q[0], +q[1].toFixed(2)]));
  const fit = await p.evaluate(() => { const TH = T.THREE; let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const yaw = t => .35 * Math.sin(t * 1.3) + .12 * Math.sin(t * 3.1 + 1) + .05 * Math.sin(t * 7.3), pit = t => .15 * Math.sin(t * 1.7 + .4) + .04 * Math.sin(t * 5.2), qAt = t => new TH.Quaternion().setFromEuler(new TH.Euler(pit(t), yaw(t), 0, 'YXZ'));
    const run = (lag, noise) => { const H = [], V = []; for (let t = 0; t < 24; t += 1 / 72) H.push({ t, q: qAt(t) });
      for (let t = 1; t < 23; t += 1 / 15 + (rnd() - .5) * .01) { const dt = 1 / 15, a = qAt(t - lag - dt).invert().multiply(qAt(t - lag)), k = 128; V.push({ t, dt, dx: k * 2 * a.y + (rnd() - .5) * noise, dy: k * 2 * a.x + (rnd() - .5) * noise }); }
      const f = T.lagFit(V, H); return { want: lag, lag: +f.lag.toFixed(3), r: +f.r.toFixed(3), k: Math.round(f.k), moving: f.moving, inside: f.inside, at_assumed: f.at_assumed }; };
    return [run(.17, .6), run(.06, .6), run(.31, 1.5)]; });
  ok('the delay is recovered from a turning head and a sliding picture', fit.every(f => Math.abs(f.lag - f.want) < .012 && f.r > .9 && f.inside && Math.abs(f.k - 128) < 15), fit);
  ok('and the fit at the true delay beats the fit at the old assumed tenth of a second', fit[0].r > fit[0].at_assumed + .02 && fit[2].r > fit[2].at_assumed + .1, fit.map(f => [f.r, f.at_assumed]));
  const pose = await p.evaluate(() => { const TH = T.THREE, S = T.S; S.mode = 'xr'; S.poses = []; for (let i = 0; i < 100; i++) S.poses.push({ t: 10 + i * .0139, M: new TH.Matrix4().makeRotationY(i * .01) }); S.now = 10 + 99 * .0139; T.LAG.lag = .2; T.LAG.shown = S.now - .01;
    const want = T.camWhen(), m = T.headAt(want), ang = Math.atan2(m.elements[8], m.elements[10]); S.mode = null; S.poses = null; T.LAG.lag = null; return { ago_ms: Math.round((S.now - want) * 1000), turn_then: +ang.toFixed(3), turn_now: .99 }; });
  ok('a picture is paired with the head as it was when the frame was taken (measured delay before it came on show)', pose.ago_ms === 210 && Math.abs(pose.turn_then - (.99 - .21 / .0139 * .01)) < .012, pose);
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
