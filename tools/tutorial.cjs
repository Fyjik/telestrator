// node tools/tutorial.cjs -> walks the tutorial in a window, checks each step and correction, and saves pictures as shots/tut-*.png
const { suite, open, ok, req } = require('./harness.cjs');
suite(async () => {
  const { p, W, tap, shot } = await open('', { start: null });
  const press = ms => tap(640, 300, ms), step = () => p.evaluate(() => T.TUT.step), looks = () => p.evaluate(() => T.S.stats.looks);
  await W(1300); await shot('start-page'); req('GET', '/next?who=Z&wait=25');   /* somebody is watching */ await W(300); await p.evaluate(() => { document.getElementById('optTut').checked = true; }); await p.click('#goWin'); await W(1500);
  ok('ticking the box starts with the opening: what this is', await step() === 'intro1', await step()); await W(1500); await shot('tut-0intro1');
  let st0 = ''; for (let i = 0; i < 60 && st0 !== 'demo'; i++) { await W(300); st0 = await step(); } let on = false; for (let i = 0; i < 20 && !on; i++) { await W(300); on = await p.evaluate(() => T.TUT.demoOn === true && T.S.groups.length > 0); }
  ok('then pre-made examples play, with no need of Claude: drawn in front of him as a real answer would be', st0 === 'demo' && on, { step: st0, drawings: await p.evaluate(() => T.S.groups.length) }); await W(3500); await shot('tut-0demo1'); await p.evaluate(() => { window.__g0 = T.S.groups[T.S.groups.length - 1]; }); for (let i = 0; i < 60 && await p.evaluate(() => T.S.groups[T.S.groups.length - 1] === window.__g0); i++) await W(250); await W(4300); await shot('tut-0demo2');
  for (let i = 0; i < 90 && st0 !== 'pinch'; i++) { await W(400); st0 = await step(); } ok('two quick examples, and then it is his turn at once: the quick pinch', st0 === 'pinch', st0);
  const at = async (q, per) => { const a = await p.evaluate(per => (T.S.now - T.TUT.since) % per, per); await W(((q - a + per * 2) % per) * 1000); }; await at(.2, 3); await shot('tut-1pinch-rising'); await at(.5, 3); await shot('tut-1pinch-open'); await at(.72, 3); await shot('tut-1pinch-closed'); await at(1.3, 3); await shot('tut-1pinch-leaving');   // the hand coming up, open, mid-tap, and going down
  const fake = (before, during) => p.evaluate(([b, d]) => { T.EAR.fake = (x, y) => Math.abs((y - x) - 2400) < 1 ? b : d; }, [before, during]); await fake(0, 0);
  const n0 = await looks(); await press(900); await W(1500); ok('a pinch held too long says "Quicker"', await step() === 'quicker', await step()); await shot('tut-2quicker'); await W(1800); ok('the real hand model is in use', await p.evaluate(() => T.HAND3.state === 'ready'), await p.evaluate(() => T.HAND3.state)); ok('then it shows the move again', await step() === 'pinch', await step());
  for (let i = 0; i < 3; i++) { await press(900); await W(3200); } ok('three more slow pinches and it is still asking for a quick one: a wrong move never moves on', await step() === 'pinch', await step());
  await press(90); await W(450); ok('a quick pinch is cheered at once: "that is right", with no separate scene for lowering the hand', await step() === 'right1', await step()); await shot('tut-3right'); await W(3600);
  ok('then it teaches holding to ask', await step() === 'hold', await step()); await at(2.0, 5.4); await shot('tut-4hold');
  await press(90); await W(700); ok('a quick pinch here says "Keep holding"', await step() === 'keepholding', await step()); await W(2400);
  await p.mouse.move(640, 300); await p.mouse.down(); await W(1100); ok('holding shows it is listening', await step() === 'hearing', await step()); await shot('tut-5listening'); await p.mouse.up(); await W(500);
  ok('letting go without a word says "Did not hear you"', await step() === 'unheard', await step()); await shot('tut-6unheard'); await W(2500);
  await fake(0, .12); await press(1100); await W(500); ok('a few faint words say "A little louder"', await step() === 'louder', await step()); await shot('tut-6louder'); await W(3000); ok('and then it asks again', await step() === 'hold', await step());
  await fake(1.2, 0); await press(1000); await W(500); ok('talking just before a held pinch counts too: "that is right"', await step() === 'right2', await step()); await shot('tut-6right'); await W(2000);
  ok('then it teaches the loop', await step() === 'loop', await step()); await at(2.9, 5.6); await shot('tut-7loop');
  await press(90); await W(700); ok('a plain pinch here says "Draw while pinched"', await step() === 'drawloop', await step()); await W(2400);
  const ring = async (cx, cy, rx, ry, upto = 24) => { await p.mouse.move(cx - rx, cy); await p.mouse.down(); await W(650); for (let i = 0; i <= upto; i++) { const a = i / 24 * Math.PI * 2; await p.mouse.move(cx + Math.cos(a + Math.PI) * rx, cy + Math.sin(a + Math.PI) * ry); await W(40); } await p.mouse.up(); await W(500); };
  const ap = await p.evaluate(() => { const v = T.TUT.target.g.position.clone().project(T.camera), r = T.S.winRect; return [r[0] + (v.x + 1) / 2 * r[2], r[1] + (1 - v.y) / 2 * r[3]]; }); ok('an apple hangs there to be circled', ap[0] > 100 && ap[0] < 1180 && ap[1] > 40 && ap[1] < 680, ap.map(Math.round));
  await ring(ap[0], ap[1], 110, 90, 10); ok('half a ring says "all the way round"', await step() === 'round', await step()); await shot('tut-7round'); await W(3300); ok('and it asks again', await step() === 'loop', await step());
  /* a whole ring anywhere is the gesture done right: newcomers had rings refused for not being round an apple they had not seen */
  await ring(ap[0] + 330, ap[1] + 60, 90, 60);
  ok('a whole ring is cheered, wherever it is drawn', await step() === 'right3', await step()); await shot('tut-7right'); await W(2700); ok('and the closing line shows', await step() === 'done', await step()); await shot('tut-8done');
  ok('nothing at all was sent during the tutorial', await looks() === n0, { before: n0, after: await looks() });
  await p.evaluate(() => { T.EAR.fake = null; }); const w = req('GET', '/next?who=Z&wait=20'); await W(300); await press(90); const lk = await w; await W(400);
  ok('the first pinch after it is a real look, marked as a beginner\'s', !!lk.look && lk.beginner === true && await p.evaluate(() => !T.TUT.on), { look: lk.look, beginner: lk.beginner });
});
