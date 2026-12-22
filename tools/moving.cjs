// node tools/moving.cjs -> an answer while he moves, in an emulated headset (IWER), with stand-in watchers.
// Checks: a look taken while still says nothing about motion; a later piece knows how far he has gone (draw.sh's he_has_moved); a thing put "near"
// after he has walked on three metres lands in front of where he is then, not behind him; the same after he has turned round; a look taken at
// riding speed says so and its near thing rides along with him.
const { suite, open, ok, req, draw } = require('./harness.cjs');
suite(async () => {
  const { p, W, J, pinch } = await open('&beds=0', { xr: true, start: null });
  await J(() => { document.getElementById('optGlance').checked = false; }); await p.click('#goSkip'); await W(2500);
  ok('session started', await J(() => T.S.mode === 'xr' && T.S.started));
  const ask = async who => { const w = req('GET', '/next?who=' + who + '&wait=25'); await W(300); await pinch(110); return w; };
  const walk = async (dx, dz, secs, steps) => { const p0 = await J(() => [XD.position.x, XD.position.y, XD.position.z]); for (let i = 1; i <= steps; i++) { await J(([p, i, n, dx, dz]) => XD.position.set(p[0] + dx * i / n, p[1], p[2] + dz * i / n), [p0, i, steps, dx, dz]); await W(secs * 1000 / steps); } };
  const nearOf = name => J(nm => { for (const G of T.S.groups) for (const q of (G.items || [])) if (q.name === nm && q.obj) { const bx = new THREE.Box3().setFromObject(q.obj), c = bx.getCenter(new THREE.Vector3()), to = c.clone().sub(T.S.headPos), flat = new THREE.Vector3(to.x, 0, to.z), f = new THREE.Vector3(T.S.headDir.x, 0, T.S.headDir.z).normalize(); return { dist: +flat.length().toFixed(2), ahead: +(flat.clone().normalize().dot(f)).toFixed(2) }; } return null; }, name);
  const model = (name, more) => ({ subject: [0.5, 0.5], depth: 3, keep: true, ...(more ? { more: true } : {}), steps: [{ say: 'Here it is.', items: [{ type: 'model', name, at: 'near', parts: [{ kind: 'box', size: [0.12, 0.12, 0.12], color: 'orange' }] }] }] });

  // 1. standing still, then walking on three metres while the answer is made
  await J(() => { XD.quaternion.set(0, 0, 0, 1); }); await W(1500);
  const A = await ask('M1'); ok('a look taken standing still says nothing about motion', !!A.look && !A.motion, { look: A.look, motion: A.motion });
  let r = await draw(A.look, { subject: [0.5, 0.5], depth: 3, more: true, say: 'First, the opening line.' });
  await walk(0, -3, 2.2, 22); await W(2400);
  r = await draw(A.look, model('ahead1', true));
  ok('the next piece is told how far he has gone', r.he_has_moved && r.he_has_moved.moved_m >= 2, r.he_has_moved);
  await W(2500); let n = await nearOf('ahead1');
  ok('a near thing sent after he walked on lands in front of him, at arm\'s length', n && n.ahead > .8 && n.dist > .25 && n.dist < 1.1, n);

  // 2. turned round before the next piece lands
  await J(() => { XD.quaternion.set(0, 1, 0, 0); }); await W(2500);
  r = await draw(A.look, model('ahead2', false));
  await W(2500); n = await nearOf('ahead2');
  ok('after he turned round, the next near thing is in front of him again', n && n.ahead > .8 && n.dist < 1.1, n);
  n = await nearOf('ahead1'); ok('the earlier one stays where it was put (now behind him)', n && n.ahead < 0, n);
  await J(() => { XD.quaternion.set(0, 0, 0, 1); }); await W(800);

  // 3. riding at about 12 m/s
  const p1 = await J(() => [XD.position.x, XD.position.y, XD.position.z]);
  let go = true; const ride = (async () => { let i = 0; while (go) { i++; await J(([p, i]) => XD.position.set(p[0], p[1], p[2] - i * .6), [p1, i]); await W(50); } })();
  await W(2500); const R = await ask('M2');
  ok('a look taken at riding speed says so', R.motion === 'riding' && R.speed_mps > 3, { motion: R.motion, speed_mps: R.speed_mps });
  await draw(R.look, model('rider', false)); await W(4000);
  n = await nearOf('rider'); ok('its near thing rides along with him', n && n.dist < 3, n);
  go = false; await ride; await W(500);

});
