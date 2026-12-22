// node tools/sound.cjs -> the waiting sound and the music. An atmosphere (a-*) plays by default while it thinks and stops when the answer comes, the start page's switch turns it
// off, ?beds=music brings the fuller loops back, a step can lay an underscore under itself that goes out with the film, and every sound the page can name (atmospheres, loops,
// motifs, one sample of every instrument's every step) exists as a file.
const { suite, open, ok, draw } = require('./harness.cjs');
suite(async () => {
  // 1. by default: an atmosphere while it thinks, gone when the answer comes, and again next time
  let { p, W, lookAt, idle } = await open(); ok('the switch is on the start page, and on', await p.evaluate(() => { const o = document.getElementById('optBed'); return !!o && o.checked; }));
  for (let n = 0; n < 3; n++) { const A = await lookAt(); await W(2600); const on = await p.evaluate(() => T.BED.on); ok('wait ' + (n + 1) + ': an atmosphere is playing', /^a-/.test(on || ''), on);
    await draw(A.look, { subject: [0.5, 0.3], say: 'There it is.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] }); await W(2600); ok('wait ' + (n + 1) + ': it stops when the answer comes', await p.evaluate(() => T.BED.on === null)); await idle(); }
  // 2. every sound the page can name is there
  const missing = await p.evaluate(async () => { const want = [...T.BED.air, ...T.BED.full, ...T.BED.music, ...T.SND.motifs.map(n => 'm-' + n), 'boot', 'tutorial']; for (const [k, I] of Object.entries(T.SND.inst)) for (let q = I[0]; q <= I[1]; q += 6) want.push('i-' + k + '-' + q); const bad = []; await Promise.all(want.map(n => fetch('sounds/' + n + '.mp3', { method: 'HEAD' }).then(r => { if (!r.ok) bad.push(n); }).catch(() => bad.push(n)))); return { n: want.length, bad }; });
  ok('every atmosphere, loop, motif and instrument sample exists (' + missing.n + ' files)', missing.bad.length === 0, missing.bad.slice(0, 8));
  ok('the wake set is part of the atmospheres', await p.evaluate(() => T.BED.wake.every(n => T.BED.air.includes(n))));
  // 3. an underscore under a step: there while the film runs, gone after it
  { const A = await lookAt(); await draw(A.look, { subject: [0.5, 0.3], steps: [{ say: 'Round it goes.', under: 'orbit', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }], pause: 1.5 }, { say: 'And round again.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.08 }], pause: 0.3 }] }); await W(2200);
    ok('the underscore plays under the step that asked for it', await p.evaluate(() => T.SND.underName === 'w-orbit' && !!T.SND.on.under), await p.evaluate(() => T.SND.underName)); ok('no atmosphere over it', await p.evaluate(() => T.BED.on === null)); await W(9000);
    ok('it goes out with the film', await p.evaluate(() => T.SND.underName === null && !T.SND.on.under)); }
  await p.context().close();
  // 4. switched off on the start page: silence while it thinks
  ({ p, W, lookAt } = await open('', { start: null })); await p.evaluate(() => { document.getElementById('optBed').checked = false; }); await p.click('#goWin'); await W(2000); { const A = await lookAt(); await W(2600); ok('switched off: nothing plays while it thinks', await p.evaluate(() => T.BED.on === null)); await draw(A.look, { subject: [0.5, 0.3], say: 'There.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] }); await W(1500); } await p.context().close();
  // 5. ?beds=music: the fuller loops
  ({ p, W, lookAt } = await open('&beds=music')); { const A = await lookAt(); await W(2600); const on = await p.evaluate(() => T.BED.on); ok('?beds=music plays a musical loop', /^w-/.test(on || ''), on); await draw(A.look, { subject: [0.5, 0.3], say: 'There.', items: [{ type: 'circle', at: [0.5, 0.3], r: 0.05 }] }); await W(1500); } await p.context().close();
});
