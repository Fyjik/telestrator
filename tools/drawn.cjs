// node tools/drawn.cjs -> what is written is what is drawn: a thing held up close is in view when they look down, a bevelled body has the depth and outline
// it was given, a pulse between named things is sized by how far off they are, a drawing sent again takes the old one's place, a name rubs out all of its thing,
// and a thing held up close stands at arm's length, has depth, and moves. Photographs: shots/drawn.png, shots/drawn-near.png.
const { suite, open, ok, req, draw } = require('./harness.cjs');
suite(async () => {
  const { p, W, lookAt, shot } = await open('&beds=0&company=0', { hide: true });
  await p.evaluate(() => { T.camera.rotation.set(-35 * Math.PI / 180, 0, 0); T.camera.updateMatrixWorld(true); T.S.head.copy(T.camera.matrixWorld); }); await W(400);   // looking down at the floor
  const A = await lookAt(), id = A.look;
  ok('a look says which angles are in view', A.view_deg && A.view_deg.pitch[0] < -45 && A.view_deg.pitch[1] < 0 && A.view_deg.yaw[0] < 0 && A.view_deg.yaw[1] > 0, A.view_deg);
  const up = nm => p.evaluate(nm => { const v = new T.THREE.Vector3(), out = []; for (const G of T.S.groups) if (!G.retired) for (const b of G.items) if ((b.name === nm || b.labelFor === nm) && !b.gone && b.obj && b.obj.visible) { const bx = new T.THREE.Box3().setFromObject(b.obj), c = bx.getCenter(new T.THREE.Vector3()).project(T.camera), s = bx.getSize(v); out.push({ type: b.it && b.it.type, y: +c.y.toFixed(2), x: +c.x.toFixed(2), size: s.toArray().map(q => +q.toFixed(3)) }); } return out; }, nm);
  const r = await draw(id, { hold: 60, items: [{ type: 'model', name: 'egg', at: 'near', parts: [{ kind: 'egg', solid: true, finish: 'porcelain', size: [.05, .07], pos: [0, .08, 0] }] }] }); ok('no complaint', !(r.warnings || []).length, r.warnings); await W(1500);
  let q = await up('egg'); ok('a thing held up close is in view with the head tilted down', q.length === 1 && Math.abs(q[0].y) < .6 && Math.abs(q[0].x) < .5, q);
  await draw(id, { hold: 60, items: [{ type: 'model', name: 'body', at: 'near', hand: 0, parts: [{ kind: 'relief', name: 'b', solid: true, finish: 'clean', smooth: false, pts: [[-.1, 0], [.1, 0], [.1, .06], [-.1, .06]], depth: .08, bevel: .015 }] }] }); await W(1500);
  const made = await p.evaluate(() => { let mesh = null, lines = 0; for (const G of T.S.groups) for (const b of G.items) if (b.name === 'body') b.obj.traverse(n => { if (n.geometry && n.geometry.type === 'ExtrudeGeometry' && !mesh) mesh = n; if (n.material && n.material.userData.cray === 'line') lines++; }); mesh.geometry.computeBoundingBox(); return { size: mesh.geometry.boundingBox.getSize(new T.THREE.Vector3()).toArray().map(v => +v.toFixed(3)), lines }; });
  ok('a bevelled body is as deep and as wide as it was written', Math.abs(made.size[0] - .2) < .003 && Math.abs(made.size[1] - .06) < .003 && Math.abs(made.size[2] - .08) < .001, made.size); ok('its corners are drawn as well as its outline', made.lines >= 2, made.lines);
  await draw(id, { hold: 60, items: [{ type: 'model', name: 'egg', at: 'near', parts: [{ kind: 'box', solid: true, size: [.06, .06, .06], pos: [0, .06, 0] }] }] }); await W(2200);
  q = await up('egg'); ok('a drawing sent again takes the place of the first', q.length === 1, q);
  await draw(id, { hold: 60, items: [{ type: 'model', name: 'far', at: [.5, .3, 3], parts: [{ kind: 'sphere', size: .05 }] }, { type: 'mover', name: 'light', from: 'egg', to: 'far', dur: 3 }] }); await W(700);
  const ball = await p.evaluate(() => { for (const G of T.S.groups) for (const b of G.items) if (b.it && b.it.type === 'mover') { let m = null; b.obj.traverse(n => { if (n.geometry && n.geometry.type === 'SphereGeometry' && !m) m = n; }); const v = m.getWorldPosition(new T.THREE.Vector3()); return m.geometry.parameters.radius * m.scale.x / v.distanceTo(T.camera.position); } });
  ok('a pulse between named things looks the same size near and far', ball > .004 && ball < .012, ball);
  await draw(id, { hold: 60, items: [{ type: 'callout', name: 'tag', to: 'far', text: 'far away' }] }); await W(1200); const there = (await up('tag')).length;
  await draw(id, { erase: 'tag' }); await W(1400); ok('its name rubs out a pointer and its words together', there > 0 && !(await up('tag')).length, there);
  const mark = () => p.evaluate(() => { for (const G of T.S.groups) if (!G.retired) for (const b of G.items) if (b.it && b.it.type === 'radiate' && !b.gone && b.obj.visible) return b.obj.parent.localToWorld(new T.THREE.Vector3()).toArray(); return null; });
  await draw(id, { hold: 60, items: [{ type: 'model', name: 'pot', at: 'near', parts: [{ kind: 'box', name: 'lid', size: [.05, .05, .05], pos: [0, .05, 0] }] }] }); await W(900);
  await draw(id, { hold: 60, keep: true, items: [{ type: 'radiate', at: 'pot.lid' }] }); await W(900); const m0 = await mark();
  await draw(id, { hold: 60, keep: true, act: { name: 'pot', to: [0, .12, 0], dur: .5 } }); await W(2600); const m1 = await mark();
  ok('a mark on a part goes along when its thing moves', m0 && m1 && Math.abs(m1[1] - m0[1] - .12) < .02, { m0, m1 });
  await draw(id, { hold: 60, keep: true, erase: 'pot' }); await W(1500); ok('and leaves with it', !(await mark()));
  const tone = await p.evaluate(() => { const c = []; for (const G of T.S.groups) for (const b of G.items) if (b.it && b.it.type === 'flow') b.obj.traverse(n => { if (n.geometry && n.geometry.type === 'SphereGeometry') c.push(n.material.color.getHexString()); }); return c; }), before = tone.length;
  await draw(id, { hold: 60, keep: true, items: [{ type: 'flow', pts: [[.2, .3], [.8, .3]], colors: ['#ff0000', '#0000ff'] }] }); await W(1500);
  const tones = await p.evaluate(() => { const c = []; for (const G of T.S.groups) for (const b of G.items) if (b.it && b.it.type === 'flow') b.obj.traverse(n => { if (n.geometry && n.geometry.type === 'SphereGeometry') c.push([n.material.color.r, n.material.color.b]); }); return c; });
  ok('a stream changes colour along its way as asked', !before && tones.some(c => c[0] > c[1]) && tones.some(c => c[1] > c[0]), tones.length);
  const fit = A.near_fits_cm; ok('a look says how much room there is up close', fit && fit.side > 15 && fit.up > fit.down && fit.down > 0, fit);
  await draw(id, { erase: 'all' }); await W(1500);
  await draw(id, { hold: 60, items: [{ type: 'model', name: 'van', at: [.5, .28, 'floor'], turn: [0, 50, 0], parts: [{ kind: 'box', name: 'side', solid: true, size: [.5, .3, .3], pos: [0, .15, 0] }, { kind: 'box', name: 'door', size: [.1, .1, .02], pos: [.2, .1, .15] }], labels: { 'van.door': 'the door' } }, { type: 'drops', name: 'drip', from: 'van.door', to: 'van', n: 1 }] }); await W(2500);
  const van = await p.evaluate(() => { const box = nm => { for (const G of T.S.groups) if (!G.retired) for (const b of G.items) if (b.name === nm && !b.gone) return b; }, v = box('van'), foot = v.obj.getWorldPosition(new T.THREE.Vector3()), at = foot.clone().project(T.camera), d = new T.THREE.Box3().setFromObject(box('drip').obj).getCenter(new T.THREE.Vector3());
    let rim = 0; v.obj.traverse(n => { if (n.material?.uniforms?.rim?.value > 0) rim++; }); return { u: at.x / 2 + .5, v: .5 - at.y / 2, below: T.camera.position.y - foot.y, drip: d.distanceTo(foot), rim }; });
  ok('a spot on the floor is found from its place in the picture', Math.abs(van.u - .5) < .06 && Math.abs(van.v - .28 / .5625) < .06 && van.below > 1 && van.below < 1.8, van);
  ok('a drip falls from the part it was given', van.drip < .45, van.drip); ok('a sketched solid is a line round a tint, not a filled patch', van.rim > 0, van.rim);
  const seen = req('GET', '/peek?who=Z'); const vanNow = ((await seen).in_room || []).find(q => q.name === 'van'); ok('a look says how much of the picture a thing fills', vanNow && vanNow.covers && vanNow.covers[2] - vanNow.covers[0] > .05 && vanNow.covers[2] - vanNow.covers[0] < .8 && vanNow.covers[1] < .28 && vanNow.covers[3] > .26, vanNow);
  await shot('drawn');
  { /* held up close to look round: a turned bottle with liquid moving in it, an orbit with beads, an arrow */
    await draw(id, { erase: 'all' }); await W(1500);
    const orbit = []; for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2; orbit.push([+(Math.cos(a) * 0.16).toFixed(3), +(0.13 + Math.sin(a) * 0.035).toFixed(3), +(Math.sin(a) * 0.16).toFixed(3)]); }
    const ans = { subject: [0.5, 0.3], hold: 60, steps: [{ items: [
      { type: 'model', name: 'bottle', light: true, at: 'near', parts: [
        { kind: 'lathe', name: 'glass', profile: [[0.045, 0], [0.05, 0.02], [0.05, 0.14], [0.03, 0.19], [0.016, 0.22], [0.016, 0.27]], color: 'white' },
        { kind: 'path', name: 'swirl', pts: [[0.03, 0.02, 0], [0, 0.05, 0.03], [-0.03, 0.08, 0], [0, 0.11, -0.03], [0.02, 0.14, 0]], flow: 0.12, color: 'blue' },
        { kind: 'path', name: 'orbit', pts: orbit, closed: true, flow: 0.3, color: 'orange' },
        { kind: 'arrow', name: 'push', from: [0.12, 0.3, 0], to: [0.02, 0.29, 0], color: 'pink' }] },
      { type: 'script', name: 'word', at: 'near', off: [0, 0.36, 0], text: 'a bottle' }] }] };
    const r2 = await draw(id, ans); ok('no complaint about turned, flowing and pointing parts', !(r2.warnings || []).length, r2.warnings); await W(3500);
    const info = await p.evaluate(() => { let it = null; for (const g of T.S.groups) for (const q of (g.items || [])) if (q.name === 'bottle') it = q, bx = new T.THREE.Box3().setFromObject(it.obj), c = bx.getCenter(new T.THREE.Vector3()), flows = []; it.obj.traverse(o => { if (o.userData && o.userData.flow) flows.push(o.userData.flow.beads[0].position.toArray()); });
      let lines = 0; it.obj.traverse(o => { if (o.isMesh) lines++; }); return { dist: +c.distanceTo(T.S.headPos).toFixed(2), size: bx.getSize(new T.THREE.Vector3()).toArray().map(v => +v.toFixed(2)), flows, lines }; });
    ok('the thing stands at arm\'s length', info.dist > .35 && info.dist < .8, info.dist); ok('it has width, height and depth', info.size.every(v => v > .15), info.size); ok('its parts are drawn', info.lines > 30, info.lines);
    await W(700); const later = await p.evaluate(() => { let it = null; for (const g of T.S.groups) for (const q of (g.items || [])) if (q.name === 'bottle') it = q, flows = []; it.obj.traverse(o => { if (o.userData && o.userData.flow) flows.push(o.userData.flow.beads[0].position.toArray()); }); return flows; });
    ok('beads move along both curves', info.flows.length === 2 && later.every((q, i) => Math.hypot(q[0] - info.flows[i][0], q[1] - info.flows[i][1], q[2] - info.flows[i][2]) > .003), later.length);
    await shot('drawn-near'); }
});
