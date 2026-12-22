// node tools/tales.cjs NAME [TELLING] -> films one of the waiting company's little stories (index.html, companyPlan): pinches, lets nobody answer for 19 s, and saves his view
// (tilted down a little, as he would look at the floor) every three seconds: shots/tale-NAME-TELLING-SECONDS.png. For judging by eye; not one of the suites in all.sh.
// With no NAME it runs them all, both tellings, and checks that each builds, moves and throws no error.
const { suite, open, ok, draw, errs } = require('./harness.cjs');
const TILT = +(process.env.TILT || 14), TIMES = (process.env.TIMES || '3,6,9,12,15,18').split(',').map(Number);
const ALL = ['rain', 'catfly', 'starfall', 'moonshot', 'balloon', 'nest', 'boatfish', 'lanternkid', 'dogball', 'sunrise'];
suite(async () => {
  const want = process.argv[2] ? [[process.argv[2], +(process.argv[3] || 0)]] : ALL.flatMap(n => [[n, 0], [n, 1]]), quick = !process.argv[2];
  for (const [name, tell] of want) { const { p, ctx, W, look, shot } = await open('&beds=0&story=' + name + '&telling=' + tell), id = await look(), t0 = Date.now() + 1600, shots = [];
    const base = await p.evaluate(() => ({ p: T.camera.position.toArray(), q: T.camera.quaternion.toArray() }));
    const pos = () => p.evaluate(() => { const G = T.COMPANY.guests.find(g => g.story); if (!G) return null; const o = []; G.g.traverse(n => { if (n.isMesh && o.length < 400) { const v = n.getWorldPosition(new T.THREE.Vector3()); o.push(+v.x.toFixed(3), +v.y.toFixed(3), +v.z.toFixed(3)); } }); return o; });
    let first = null, moved = false;
    for (const s of (quick ? [3, 7] : TIMES)) { await W(Math.max(0, t0 + s * 1000 - Date.now())); const now = await pos(); if (now && first && JSON.stringify(now) !== JSON.stringify(first)) moved = true; if (now && !first) first = now;
      if (!quick) { await p.evaluate(([b, tilt]) => { const q = new T.THREE.Quaternion().fromArray(b.q).multiply(new T.THREE.Quaternion().setFromEuler(new T.THREE.Euler(-tilt * Math.PI / 180, 0, 0))); T.camera.quaternion.copy(q); T.camera.updateMatrixWorld(true); }, [base, TILT]); await W(60); const f = 'tale-' + name + '-' + tell + '-' + s; await shot(f); shots.push(f); await p.evaluate(b => { T.camera.quaternion.fromArray(b.q); T.camera.updateMatrixWorld(true); }, base); } }
    const who = await p.evaluate(() => T.COMPANY.guests.map(g => g.name));
    ok(name + ' ' + tell + ': built and moving', !!first && moved && !errs.length, errs.length ? errs : who); if (shots.length) console.log('SHOTS ' + shots.join(' '));
    await draw(id, { subject: [0.5, 0.3], say: 'There.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] }); await W(600); await ctx.close(); }
});
