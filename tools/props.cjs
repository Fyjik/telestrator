// node tools/props.cjs -> every ready-made thing in props.js drawn in a grid, the painted globes, and an "air" stream, photographed (shots/props-1.png, props-2.png, props-air.png).
// Checks each prop builds something and that nothing throws. For looking at, more than for passing.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http'), fs = require('fs');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s)); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(String(e.stack || e)));
  let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); }, W = ms => p.waitForTimeout(ms);
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&beds=0'); await W(1500); await p.click('#goWin'); await W(2000);
  const names = await p.evaluate(() => window.PROP_NAMES || []); ok('props.js is loaded', names.length > 20, names.length);
  const forms = await p.evaluate(() => {
    const ball = {kind:'football', size:.28}, style = styleFor({style:'tele'});
    const light = partLight(ball,style), solid = partMesh(ball,style);
    const nested = partMesh({kind:'group',parts:[ball,{...ball,solid:false}]},style);
    const hasSurface = o => { let found = false; o.traverse(n => { if(n.geometry?.type === 'LatheGeometry') found = true; }); return found; };
    return [light,solid,...nested.children].map(hasSurface);
  });
  ok('solid props inherit their surface through groups, with individual linework still available',
     JSON.stringify(forms) === '[false,true,true,false]', forms);
  const look = async () => { const w = req('GET', '/next?who=Z&wait=20'); await W(300); await p.mouse.move(640, 330); await p.mouse.down(); await W(90); await p.mouse.up(); return (await w).look; };
  const shot = async (nm, v) => { await p.evaluate(v => { document.querySelector('video').style.visibility = 'hidden'; if (v) { T.camera.position.set(v[0], v[1], v[2]); T.camera.lookAt(v[3], v[4], v[5]); T.camera.updateMatrixWorld(true); } }, v || null); await W(250); await p.screenshot({ path: path.join(out, nm + '.png') }); };
  for (let pg = 0; pg * 24 < names.length; pg++) { const id = await look(), part = names.slice(pg * 24, pg * 24 + 24), parts = part.map((n, i) => ({ kind: n, name: n, size: 0.1, pos: [(i % 6 - 2.5) * 0.2, (3 - Math.floor(i / 6)) * 0.19 - 0.3, 0] }));
    const labels = part.map((n, i) => ({ type: 'label', at: 'near', off: [(i % 6 - 2.5) * 0.2, (3 - Math.floor(i / 6)) * 0.19 - 0.345, -0.5], text: n, size: 0.5 }));
    const r = await req('POST', '/draw?look=' + id, JSON.stringify({ subject: [0.5, 0.3], hold: 60, items: [{ type: 'model', name: 'grid', light: true, at: 'near', off: [0, 0, -0.5], parts }] })); ok('page ' + (pg + 1) + ': no complaint from the checker', !(r.warnings || []).length, r.warnings); await W(1800);
    const built = await p.evaluate(() => { let it = null; for (const g of T.S.groups) for (const q of (g.items || [])) if (q.name === 'grid') it = q; const o = []; if (it) it.obj.children[0].children.forEach(c => { let n = 0; c.traverse(m => { if (m.isMesh) n++; }); o.push(n); }); return o; });
    ok('page ' + (pg + 1) + ': every prop drew something', built.length === part.length && built.every(n => n > 0), part.filter((n, i) => !built[i]));
    await shot('props-' + (pg + 1)); }
  { const id = await look(); const r = await req('POST', '/draw?look=' + id, JSON.stringify({ subject: [0.5, 0.3], hold: 60, items: [
      { type: 'model', name: 'globes', at: 'near', off: [0, 0.1, -0.2], light: true, parts: ['earth', 'moon', 'sun', 'mars', 'jupiter'].map((l, i) => ({ kind: 'sphere', solid: true, look: l, size: 0.06, pos: [(i - 2) * 0.16, 0.06, 0], name: l })), animate: [{ part: ['earth', 'moon', 'sun', 'mars', 'jupiter'], rot: [0, 360, 0], dur: 10, loop: true }] },
      { type: 'air', at: 'near', off: [0, -0.1, -0.2], local: [[-0.4, 0, 0], [-0.3, 0.25, 0.1], [0, 0.32, 0.2], [0.3, 0.2, 0.1], [0.4, -0.05, 0], [0, -0.12, -0.1]], closed: true, colors: ['orange', 'orange', 'blue', 'blue'], width: 0.1 }] }));
    ok('globes and air: no complaint from the checker', !(r.warnings || []).length, r.warnings); await W(4000);
    const n = await p.evaluate(() => { let lit = 0; for (const g of T.S.groups) g.g.traverse(m => { if (m.isPoints && m.visible) { const c = m.geometry.attributes.color.array; for (let i = 0; i < c.length; i += 3) if (c[i] + c[i + 1] + c[i + 2] > .05) lit++; } }); return lit; }); ok('the air stream is alight', n > 40, n); await shot('props-air'); }
  { /* the hand: a ring in lines of light is drawn a little off true and overlaps where it began, unless "hand" is 0; a painted globe carries an inked edge; a wish is kept and never reaches the glasses */
    const id = await look(), wf = path.join(dir, 'wishes.jsonl'), n0 = fs.existsSync(wf) ? fs.readFileSync(wf, 'utf8').split('\n').filter(Boolean).length : 0;
    const r = await req('POST', '/draw?look=' + id, JSON.stringify({ subject: [0.5, 0.3], hold: 60, wish: 'a test wish from tools/props.cjs', items: [
      { type: 'model', name: 'hands', light: true, at: 'near', off: [0, 0, -0.3], parts: [{ kind: 'ring', size: 0.08, pos: [-0.12, 0.1, 0], hand: 0, name: 'exact' }, { kind: 'ring', size: 0.08, pos: [0.12, 0.1, 0], hand: 1.5, name: 'loose' }, { kind: 'sphere', solid: true, look: 'earth', size: 0.04, pos: [0, 0.28, 0], name: 'globe' }] }] }));
    ok('hand and wish: no complaint from the checker', !(r.warnings || []).length, r.warnings); await W(1800);
    const m = await p.evaluate(() => { let it = null; for (const g of T.S.groups) for (const q of (g.items || [])) if (q.name === 'hands') it = q; if (!it) return null; const kids = it.obj.children[0].children, spread = o => { let core = null; o.traverse(c => { if (c.isMesh && c.userData.curve && (!core || c.userData.len < core.userData.len)) core = c; }); const pts = core.userData.curve.getSpacedPoints(60), rs = pts.map(q => Math.hypot(q.x, q.y)); return { dev: (Math.max(...rs) - Math.min(...rs)) / 0.08, turn: core.userData.len / (2 * Math.PI * 0.08) }; }; let edge = 0; kids[2].traverse(c => { if (c !== kids[2] && c.isMesh && c.userData.curve) edge++; }); return { exact: spread(kids[0]), loose: spread(kids[1]), edge }; });
    ok('"hand": 0 draws a true ring that closes exactly', m && m.exact.dev < .005 && Math.abs(m.exact.turn - 1) < .02, m && m.exact);
    ok('a loose hand wanders off the true ring and overlaps its own start', m && m.loose.dev > .02 && m.loose.turn > 1.03, m && m.loose);
    ok('a painted globe carries a hand-inked edge', m && m.edge === 1, m && m.edge);
    const n1 = fs.existsSync(wf) ? fs.readFileSync(wf, 'utf8').split('\n').filter(Boolean) : []; ok('the wish was written down for later', n1.length === n0 + 1 && /test wish/.test(n1[n1.length - 1]), n1.length - n0);
    if (n1.length === n0 + 1) fs.writeFileSync(wf, n1.slice(0, -1).join('\n') + (n1.length > 1 ? '\n' : ''));
    await shot('props-hand'); }
  { /* solid things: any part made solid is coloured in crayon with an inked edge; the ready-made figures stand, their limbs rock by themselves; a group turns as one; copies make a ring; a thing springs out of the real one, and a later step sets it walking */
    const id = await look(); const r = await req('POST', '/draw?look=' + id, JSON.stringify({ subject: [0.5, 0.3], depth: 1.5, hold: 60, steps: [{ items: [
      { type: 'model', name: 'toys', light: true, at: 'near', off: [0, 0, -0.3], spring: true, parts: [{ kind: 'bear', size: 0.12, pos: [-0.2, 0, 0], pose: 'walk', top: '#e2574c', name: 'ted' }, { kind: 'dino', size: 0.14, pos: [0.2, 0, 0], name: 'rex' }, { kind: 'lathe', solid: true, profile: [[0, 0], [0.03, 0.01], [0.035, 0.05], [0.01, 0.08]], pos: [0, 0, 0], color: '#6bb8ff', name: 'pot' },
        { kind: 'group', name: 'arm', about: [0, 0.1, 0], swing: [0, 0, 30], dur: 0.5, parts: [{ kind: 'capsule', solid: true, size: [0.006, 0.04], pos: [0, 0.13, 0], color: '#ffd84a', name: 'hand' }] }, { kind: 'cone', solid: true, size: [0.006, 0.02], pos: [0, 0.2, 0], color: '#ff6b6b', copies: { n: 5, ring: 0.03 }, name: 'pt' }, { kind: 'eyes', size: 0.012, pos: [0, 0.05, 0.036] }] },
      { type: 'sketch', name: 'card', at: 'near', off: [0.35, 0, -0.3], stand: true, metres: 0.14, sway: 3, svg: "<svg viewBox='0 0 160 200'><part name='character' kind='kid' at='80,196' h='180' pose='wave'/></svg>" }] }] }));
    ok('solids, figures and a cut-out: no complaint from the checker', !(r.warnings || []).length, r.warnings); await W(2500);
    const probe = () => p.evaluate(() => { let it = null, card = null; for (const g of T.S.groups) for (const q of (g.items || [])) { if (q.name === 'toys') it = q; if (q.name === 'card') card = q; } if (!it) return null; let solids = 0, hulls = 0, tex = 0, leg = null, hand = null, pts = 0; it.obj.traverse(m => { const cr = m.isMesh && m.material && m.material.userData && m.material.userData.cray; if (cr === 'fill') { solids++; if (m.material.uniforms.wash.value > 0) tex++; } if (cr === 'line') hulls++; if (m.userData && m.userData.swing) { if (!leg) leg = m; } });
      const wp = new T.THREE.Vector3(); it.obj.getWorldPosition(wp); let fills = 0, hatch = 0; if (card) card.obj.traverse(m => { if (m.isMesh && m.material && m.material.isMeshBasicMaterial && m.userData.op) fills++; if (m.isLineSegments) hatch++; }); return { solids, hulls, tex, legRot: leg ? [leg.rotation.x, leg.rotation.y, leg.rotation.z] : null, pos: [wp.x, wp.y, wp.z], fills, hatch, cardY: card ? card.obj.position.y : null }; });
    const a1 = await probe(); await W(260); const a2 = await probe();
    ok('solid parts are sketched in the round: a hand\'s line round a faint tint, unless a finish is named', a1 && a1.solids > 25 && a1.tex > 15 && a1.hulls > 15, a1 && [a1.solids, a1.tex, a1.hulls]);
    ok('limbs rock by themselves', a1 && a2 && a1.legRot && a1.legRot.some((v, i) => Math.abs(v - a2.legRot[i]) > .01), a1 && a2 && [a1.legRot, a2.legRot]);
    ok('a cut-out character is coloured in and hatched like crayon', a1 && a1.fills > 8 && a1.hatch > 8, a1 && [a1.fills, a1.hatch]);
    const r2 = await req('POST', '/draw?look=' + id, JSON.stringify({ keep: true, subject: [0.5, 0.3], depth: 1.5, hold: 60, steps: [{ act: { name: 'toys', to: [0.3, 0, 0.1], hop: 0.02, dur: 1.2, loop: false }, items: [{ type: 'label', at: 'near', off: [0, 0.3, -0.3], text: 'off they go' }] }] }));
    ok('act: no complaint from the checker', !(r2.warnings || []).length, r2.warnings); await W(2600); const a3 = await probe();
    ok('a later step set the earlier model walking', a2 && a3 && Math.hypot(a3.pos[0] - a2.pos[0], a3.pos[2] - a2.pos[2]) > .2, a2 && a3 && [a2.pos, a3.pos]);
    await shot('props-solid'); }
  { /* one figure, built once: a later step changes its pose where it stands, a part changes colour, and the thing leaps home into the real one and is gone */
    const id = await look(); const r = await req('POST', '/draw?look=' + id, JSON.stringify({ subject: [0.5, 0.3], depth: 1.5, hold: 60, steps: [{ items: [
      { type: 'model', name: 'actor', light: true, at: 'near', off: [-0.1, 0, -0.3], parts: [{ kind: 'bear', size: 0.14, pose: 'stand', top: '#e2574c' }] },
      { type: 'model', name: 'pot2', light: true, at: 'near', off: [0.2, 0, -0.3], parts: [{ kind: 'cylinder', solid: true, name: 'body', size: [0.03, 0.08], pos: [0, 0.04, 0], color: '#6fb6ff' }], animate: [{ part: 'body', color: '#ff5a3c', dur: 0.8, loop: false }] }] }] }));
    ok('pose, colour and into: no complaint from the checker', !(r.warnings || []).length, r.warnings); await W(400);
    const probe = () => p.evaluate(() => { let a = null, pot = null; for (const g of T.S.groups) for (const q of (g.items || [])) { if (q.name === 'actor') a = q; if (q.name === 'pot2') pot = q; } let col = null; if (pot) pot.obj.traverse(m => { const u = m.isMesh && m.material && m.material.userData && m.material.userData.cray === 'fill' && m.material.uniforms.col.value; if (u && !col) col = [u.r, u.g, u.b]; }); const wp = new T.THREE.Vector3(); if (a) a.obj.getWorldPosition(wp); return { pose: a && a.it && a.it.parts && a.it.parts[0].pose, uuid: a && a.obj.uuid, pos: [wp.x, wp.y, wp.z], gone: !!(a && a.gone), seen: !!(a && a.obj.visible && a.obj.parent), col }; });
    const c1 = await probe(); await W(1500); const c2 = await probe();
    ok('a part changes colour over its animate', c1 && c2 && c1.col && c2.col && c2.col[0] - c1.col[0] > .15 && c1.col[2] - c2.col[2] > .15, c1 && c2 && [c1.col, c2.col]);
    const r2 = await req('POST', '/draw?look=' + id, JSON.stringify({ keep: true, subject: [0.5, 0.3], depth: 1.5, hold: 60, steps: [{ act: { name: 'actor', pose: 'wave' } }] }));
    ok('act pose: no complaint from the checker', !(r2.warnings || []).length, r2.warnings); await W(1200); const c3 = await probe();
    ok('a later step changed the figure\'s pose where it stood', c3 && c3.pose === 'wave' && c3.uuid !== c2.uuid && Math.hypot(c3.pos[0] - c2.pos[0], c3.pos[1] - c2.pos[1], c3.pos[2] - c2.pos[2]) < .01, c3 && [c3.pose, c2.pos, c3.pos]);
    const r3 = await req('POST', '/draw?look=' + id, JSON.stringify({ keep: true, subject: [0.5, 0.3], depth: 1.5, hold: 60, steps: [{ act: { name: 'actor', into: true } }] }));
    ok('act into: no complaint from the checker', !(r3.warnings || []).length, r3.warnings); await W(2200); const c4 = await probe();
    ok('it leapt back into the real thing and is gone', c4 && (c4.gone || !c4.seen), c4); }
  { /* a handle: a part he can pinch and move, with another part and a flow following it; it shows itself off until taken, and a small close-up model is brought up to a readable size */
    const id = await look(); const r = await req('POST', '/draw?look=' + id, JSON.stringify({ subject: [0.5, 0.3], depth: 1.5, hold: 60, steps: [{ items: [
      { type: 'model', name: 'dimmer', light: true, at: 'near', parts: [{ kind: 'cylinder', name: 'knob', size: [0.008, 0.012], pos: [-0.03, 0.02, 0], color: 'accent' }, { kind: 'line', pts: [[-0.03, 0.02, 0], [0.03, 0.02, 0]], ghost: true }, { kind: 'bulb', name: 'lamp', size: 0.04, pos: [0, 0.035, 0] }, { kind: 'path', name: 'wire', pts: [[-0.04, 0, 0], [0, 0.005, 0], [0.04, 0, 0]], flow: 0.2, flowWith: 'handle' }],
        handle: { part: 'knob', move: [0.06, 0, 0] }, animate: [{ part: 'lamp', scale: [1.6, 1.6, 1.6], with: 'handle' }] }] }] }));
    ok('handle: no complaint from the checker', !(r.warnings || []).length, r.warnings); await W(1800);
    const hs = () => p.evaluate(() => { const h = T.HANDLES.filter(q => q.alive())[0]; if (!h) return null; let lamp = null, size = 0; for (const g of T.S.groups) for (const q of (g.items || [])) if (q.name === 'dimmer') { size = new T.THREE.Box3().setFromObject(q.obj).getSize(new T.THREE.Vector3()).length(); q.obj.traverse(n => { if (!lamp && n.userData && n.userData.sub && n.scale.x !== 1) lamp = n.scale.x; }); } return { k: +h.k.toFixed(3), size: +size.toFixed(3), ring: !!(h.ring && h.ring.visible) }; });
    const a = await hs(); await W(900); const b2 = await hs(); ok('the handle shows itself off until it is taken', a && b2 && a.k !== b2.k && b2.ring, [a, b2]); ok('a small close-up model was brought up to size', a && a.size > .15, a && a.size);
    const g = await p.evaluate(() => { const h = T.HANDLES.filter(q => q.alive())[0], p0 = h.pos(); h.grab(null, p0); const k0 = h.k; h.drag(p0.clone().addScaledVector(h.ch, .3)); const k1 = h.k; h.release(); return { k0: +k0.toFixed(3), k1: +k1.toFixed(3) }; }); await W(700); const c = await hs();
    ok('pinched and pulled, it goes where the hand goes', Math.abs((g.k1 - g.k0) - .3) < .02 || g.k1 === 1, g); ok('and stays where it was left, the hint gone', c && Math.abs(c.k - g.k1) < .001 && !c.ring, c); await shot('props-handle'); }
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); if (errs.length) fails++; console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close(); process.exitCode = fails ? 1 : 0;
})();
