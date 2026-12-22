// node tools/company.cjs [GUEST ...] -> the company that turns up during a wait. Three waits nobody answers: things gather round him and leave when the answer comes.
// Then each guest that answers a hand (butterfly wisp apple balloon pop chimes, or those named) with a stand-in fingertip where it is: it comes to the finger, is carried, pops
// or rings, and goes with the answer. Photographs: shots/company-N-VIEW.png and shots/hands-GUEST.png.
const { suite, open, ok, draw } = require('./harness.cjs');
suite(async () => {
  const { p, W, look, idle, shot } = await open('&beds=0'), named = process.argv.slice(2);
  const until = (f, a) => p.waitForFunction(f, a, { timeout: 12000 }).catch(() => {});
  const wait = async nm => { await idle(); const id = await look();
    await until(nm => nm ? T.COMPANY.guests.some(g => g.name === nm && g.k > .9) : T.COMPANY.guests.length >= 3 && T.COMPANY.guests.every(g => g.k > .9), nm); return async () => { await draw(id, { subject: [0.5, 0.3], say: 'There it is.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] }); await W(2600); }; };
  const hide = away => p.evaluate(a => { document.querySelector('video').style.visibility = a ? 'hidden' : ''; }, away);
  const base = await p.evaluate(() => ({ p: T.camera.position.toArray(), q: T.camera.quaternion.toArray() }));
  const back = () => p.evaluate(b => { T.camera.position.fromArray(b.p); T.camera.quaternion.fromArray(b.q); T.camera.updateMatrixWorld(true); }, base);
  for (let n = 1; n <= (named.length ? 0 : 3); n++) { const answer = await wait();
    const who = await p.evaluate(() => T.COMPANY.guests.map(g => [g.name, +g.k.toFixed(2)])); ok('wait ' + n + ': company has gathered', who.length >= 3 && who.every(q => q[1] > .5), who);
    if (process.env.SHOTS !== '0') { await shot('company-' + n + '-his'); await hide(true);
      for (const [nm, v] of [['left', [-0.3, 0, 0.3, -2, -0.3, -1.2]], ['right', [0.3, 0, 0.3, 2, -0.3, -1.2]], ['up', [0, 0, 0.6, 0, 1.6, -1.6]], ['above', [0, 3.6, 0.8, 0, 0, -1]]]) await shot('company-' + n + '-' + nm, v);
      await hide(false); await back(); }
    await answer(); const left = await p.evaluate(() => T.COMPANY.guests.length); ok('wait ' + n + ': they leave when the answer comes', left === 0, left); await W(1500); }
  await hide(true);
  for (const nm of named.length ? named : ['butterfly', 'wisp', 'apple', 'balloon', 'pop', 'chimes']) { await back(); await p.evaluate(nm => { Q.set('hands', nm); T.COMPANY.pokeCrumb = false; T.S.rays = new Map(); }, nm);   // the address can ask for one guest; here one page asks for each in turn
    const answer = await wait(nm);
    const there = await p.evaluate(nm => { const G = T.COMPANY.guests.find(g => g.name === nm); if (!G) return null; const c = new T.THREE.Box3().setFromObject(G.g).getCenter(new T.THREE.Vector3()); T.camera.lookAt(c); T.camera.updateMatrixWorld(true); return { c: c.toArray().map(v => +v.toFixed(3)), k: +G.k.toFixed(2), d: +c.distanceTo(T.camera.position).toFixed(2) }; }, nm);
    ok(nm + ': is there, within reach', !!there && there.k > .5 && there.d < .8, there); if (!there) continue;
    await W(250); await shot('hands-' + nm);
    if (nm === 'butterfly' || nm === 'wisp') { const r = await p.evaluate(async nm => { const G = T.COMPANY.guests.find(g => g.name === nm), V = T.THREE.Vector3, tip = G.g.position.clone().add(new V(.12, -.1, .05)); T.S.rays = new Map([['fake', { tip, thumb: tip.clone().add(new V(.08, 0, 0)) }]]); await new Promise(r => setTimeout(r, 3200)); const d1 = new T.THREE.Box3().setFromObject(G.g).getCenter(new V()).distanceTo(tip), sat = !!G.perched; T.S.rays = new Map(); await new Promise(r => setTimeout(r, 2600)); return { sat, d1: +d1.toFixed(3), home: !G.perched }; }, nm);
      ok(nm + ': comes to a finger held still and sits on it', r.sat && r.d1 < .09, r); ok(nm + ': goes home when the hand leaves', r.home, r); await p.evaluate(nm => { const G = T.COMPANY.guests.find(g => g.name === nm); const tip = G.g.position.clone(); tip.x += .1; tip.y -= .08; T.S.rays = new Map([['fake', { tip, thumb: tip.clone().setX(tip.x + .08) }]]); }, nm); await W(3000); await shot('hands-' + nm + '-perched'); }
    if (nm === 'apple' || nm === 'balloon') { const r = await p.evaluate(async nm => { const G = T.COMPANY.guests.find(g => g.name === nm), V = T.THREE.Vector3, h = T.HANDLES.find(h => h.alive()); if (!h) return { none: true }; const c0 = h.pos().clone(), tip = c0.clone(); T.S.rays = new Map([['fake', { tip, thumb: tip.clone() }]]); h.grab('fake', c0.clone()); await new Promise(r => setTimeout(r, 300)); tip.add(new V(.12, .1, 0)); T.S.rays.get('fake').thumb.copy(tip); await new Promise(r => setTimeout(r, 500)); const c1 = h.pos().clone(); h.release(); T.S.rays = new Map(); await new Promise(r => setTimeout(r, 900)); const c2 = h.pos().clone(); return { moved: +c1.distanceTo(c0).toFixed(3), stays: +c2.distanceTo(c1).toFixed(3), handles: T.HANDLES.length }; }, nm);
      ok(nm + ': can be taken between finger and thumb and carried', !r.none && r.moved > .1 && r.moved < .22, r); ok(nm + ': stays where he lets go', !r.none && r.stays < .05, r); }
    if (nm === 'pop') { const r = await p.evaluate(async () => { const G = T.COMPANY.guests.find(g => g.name === 'pop'), V = T.THREE.Vector3; let w = G.g.children.find(c => c.scale.x > .7) || G.g.children[0]; const tip = w.position.clone(); T.S.rays = new Map([['fake', { tip, thumb: tip.clone().add(new V(.08, 0, 0)) }]]); const s0 = w.scale.x; await new Promise(r => setTimeout(r, 500)); const s1 = w.scale.x; T.S.rays = new Map(); return { s0: +s0.toFixed(2), s1: +s1.toFixed(3), noted: !!T.COMPANY.pokeCrumb }; });
      ok('pop: a bubble bursts at a fingertip', r.s1 < .05 && r.noted, r); }
    if (nm === 'chimes') { const r = await p.evaluate(async () => { const G = T.COMPANY.guests.find(g => g.name === 'chimes'), V = T.THREE.Vector3, rod = G.g.children[2], tip = rod.getWorldPosition(new V()); tip.y -= .035; T.S.rays = new Map([['fake', { tip, thumb: tip.clone().add(new V(.08, 0, 0)) }]]); await new Promise(r => setTimeout(r, 250)); const a = Math.abs(rod.rotation.z); T.S.rays = new Map(); return { swing: +a.toFixed(2), noted: !!T.COMPANY.pokeCrumb }; });
      ok('chimes: a rod rings and swings when touched', r.noted && r.swing > .08, r); }
    await answer(); const left = await p.evaluate(() => [T.COMPANY.guests.length, T.HANDLES.filter(h => h.alive()).length]); ok(nm + ': gone with the answer, and its handle with it', left[0] === 0 && left[1] === 0, left); await W(1500); }
});
