// node tools/room.cjs -> checks that things placed in the room in metres really land there: paths to "me", the "ceiling" and the "floor", items standing on the floor ahead,
// "off" in metres from a real thing, a drawing laid on the floor at real size, a model that travels. Also saves views of the result from outside (shots/room-*.png).
const { suite, open, ok, draw } = require('./harness.cjs');
suite(async () => {
  const { p, W, lookAt, shot } = await open('&beds=0');
  const A = await lookAt(); ok('a look went out', !!A.look, A.look);
  const court = "<svg viewBox='0 0 200 440'><rect x='4' y='4' width='192' height='432' stroke-width='4'/><line x1='4' y1='150' x2='196' y2='150'/><line x1='4' y1='290' x2='196' y2='290'/><g data-z='30'><line x1='0' y1='220' x2='200' y2='220' stroke='accent' stroke-width='5'/></g></svg>";
  const ans = { subject: [0.5, 0.3], depth: 2.5, hold: 60, steps: [{ items: [
    { type: 'flow', name: 'up', at: [0.5, 0.3], local: [[0, 0, 0], [0, 'ceiling', 1.2], 'me'], beads: true },
    { type: 'mover', name: 'down', at: [0.5, 0.3], local: [[0, 0, 0], [0.3, 'floor', 0.8]], dur: 2 },
    { type: 'sketch', name: 'court', at: 'floor', metres: 1.5, ahead: 2.6, svg: court },
    { type: 'figure', name: 'fig', at: 'floor', ahead: 2.6, off: [-0.5, 0, 0.8], h: 0.5 },
    { type: 'script', name: 'word', at: [0.5, 0.3], off: [0, 0.5, 0], text: 'above it' },
    { type: 'model', name: 'ball', light: true, at: 'floor', ahead: 2.6, off: [0, 0.3, 0], parts: [{ kind: 'sphere', size: 0.06 }], travel: [[0.6, 0.5, 0.8], [0, 0.1, 1.4]], dur: 1.5 },
    { type: 'label', name: 'ceil', at: 'ceiling', ahead: 1.5, text: 'ceiling' },
    { type: 'stroke', name: 'throw', at: 'me', local: [[0.3, 0, 0], [0.3, 0.8, -2], [0.3, 'floor', -4]] },
    { type: 'model', name: 'stack', light: true, at: 'floor', ahead: 1.6, off: [1, 0, 0], build: 1.5, parts: [{ kind: 'box', size: [0.3, 0.2, 0.2], pos: [0, 0.1, 0] }, { kind: 'box', size: [0.3, 0.2, 0.2], pos: [0, 0.3, 0] }, { kind: 'box', size: [0.3, 0.2, 0.2], pos: [0, 0.5, 0] }] } ] }] };
  const r = await draw(A.look, ans); const rw = r.warnings || []; ok('the checker has no complaint about room words', !rw.length, rw); await W(4500);
  const G = await p.evaluate(() => { const P = [...T.S.pending.values()].pop(), H = T.roomY(P), V = T.THREE.Vector3, box = o => { const bx = new T.THREE.Box3().setFromObject(o); return { min: bx.min.toArray(), max: bx.max.toArray(), c: bx.getCenter(new V()).toArray() }; }, by = {};
    for (const g of T.S.groups) for (const it of (g.items || [])) if (it.name && it.obj) by[it.name] = box(it.obj); const thing = T.pt(P, [0.5, 0.3 * 16 / 9], 2.5).w.toArray(); return { H, by, names: Object.keys(by), thing, me: T.mePoint(P).toArray(), groups: T.S.groups.length }; });
  const B = G.by, near = (a, b, e) => Math.abs(a - b) <= e;
  ok('all nine things were drawn', G.names.length === 9, G.names);
  if (B.up) { ok('the path to the ceiling reaches the ceiling', near(B.up.max[1], G.H.ceil, 0.12), { top: +B.up.max[1].toFixed(2), ceiling: +G.H.ceil.toFixed(2) }); ok('and comes back to him', B.up.max[2] > G.me[2] - 0.25, { nearest_z: +B.up.max[2].toFixed(2), me_z: +G.me[2].toFixed(2) }); }
  if (B.down) ok('the path to the floor reaches the floor', near(B.down.min[1], G.H.floor, 0.12), { low: +B.down.min[1].toFixed(2), floor: +G.H.floor.toFixed(2) });
  if (B.court) { ok('the floor drawing lies on the floor', near(B.court.min[1], G.H.floor, 0.08), { low: +B.court.min[1].toFixed(2) }); ok('at the size asked: 1.5 m wide, 3.3 m deep', near(B.court.max[0] - B.court.min[0], 1.5, 0.15) && near(B.court.max[2] - B.court.min[2], 3.3, 0.3), { w: +(B.court.max[0] - B.court.min[0]).toFixed(2), d: +(B.court.max[2] - B.court.min[2]).toFixed(2) }); ok('its middle 2.6 m ahead of him', near(B.court.c[2], -2.6, 0.2), +B.court.c[2].toFixed(2)); ok('and its net stands up off the floor', B.court.max[1] - B.court.min[1] > 0.12, +(B.court.max[1] - B.court.min[1]).toFixed(2)); }
  if (B.fig) ok('the figure stands on the floor, on the court, left of its middle and nearer him', near(B.fig.min[1], G.H.floor, 0.1) && B.fig.c[0] < -0.25 && B.fig.c[0] > -0.8 && near(B.fig.c[2], -1.8, 0.3), { feet: +B.fig.min[1].toFixed(2), x: +B.fig.c[0].toFixed(2), z: +B.fig.c[2].toFixed(2) });
  if (B.word) ok('"off" puts the word half a metre above the thing', near(B.word.c[1] - G.thing[1], 0.5, 0.12) && near(B.word.c[0], G.thing[0], 0.25), { above: +(B.word.c[1] - G.thing[1]).toFixed(2) });
  if (B.ceil) ok('a label on the ceiling is at the ceiling', near(B.ceil.c[1], G.H.ceil, 0.15), +B.ceil.c[1].toFixed(2));
  if (B.ball) { const zs = [B.ball.c[2]]; for (let i = 0; i < 16; i++) { await W(600);   /* items in one step take their turns, so the ball may start late */ zs.push(await p.evaluate(() => { for (const g of T.S.groups) for (const it of (g.items || [])) if (it.name === 'ball') return it.obj.position.z; })); } ok('the model travels through the room', Math.max(...zs) - Math.min(...zs) > 0.5, zs.map(z => +z.toFixed(2))); }
  const B2 = await p.evaluate(() => { const by = {}; for (const g of T.S.groups) for (const it of (g.items || [])) if ((it.name === 'throw' || it.name === 'stack') && it.obj) { const bx = new T.THREE.Box3().setFromObject(it.obj); by[it.name] = { min: bx.min.toArray(), max: bx.max.toArray() }; } return by; });
  if (B2.throw) ok('a path can start at him: it leaves from beside him and lands on the floor four metres on', B2.throw.max[2] > G.me[2] - 0.5 && B2.throw.min[2] < G.me[2] - 3.4 && near(B2.throw.min[1], G.H.floor, 0.15), { from_z: +B2.throw.max[2].toFixed(2), to_z: +B2.throw.min[2].toFixed(2), low: +B2.throw.min[1].toFixed(2) });
  if (B2.stack) ok('a model built part by part stands on the floor at its full height once done', near(B2.stack.min[1], G.H.floor, 0.1) && near(B2.stack.max[1] - B2.stack.min[1], 0.6, 0.12), { base: +B2.stack.min[1].toFixed(2), tall: +(B2.stack.max[1] - B2.stack.min[1]).toFixed(2) });
  await shot('room-his-view');
  await p.evaluate(() => { document.querySelector('video').style.visibility = 'hidden'; document.body.style.background = '#06070a'; const P = [...T.S.pending.values()].pop(), H = T.roomY(P), gr = new T.THREE.GridHelper(8, 16, 0x335577, 0x1b2a3a); gr.position.set(0, H.floor, -2); T.scene.add(gr); const cg = new T.THREE.GridHelper(8, 8, 0x443322, 0x2a2018); cg.position.set(0, H.ceil, -2); T.scene.add(cg); const hd = new T.THREE.Mesh(new T.THREE.SphereGeometry(.09, 12, 10), new T.THREE.MeshBasicMaterial({ color: 0xffcc66 })); T.scene.add(hd); });
  for (const [n, v] of [['side', [4.2, 0.6, -1.6, 0, -0.3, -1.6]], ['above', [0.01, 5.5, -1.6, 0, -1, -1.6]], ['behind', [1.6, 1.0, 2.6, 0, -0.4, -2]]]) await shot('room-' + n, v);
});
