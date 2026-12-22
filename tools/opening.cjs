// node tools/opening.cjs -> the start of the tutorial in an emulated headset (IWER): a tap with the hand left up waits for the hand to drop;
// and with Claude asleep the tutorial waits under the waking notes, then plays the opening and a real example. May wait two minutes for an earlier stand-in watcher to count as gone.
const { suite, open, ok, req } = require('./harness.cjs');
suite(async () => {
  let { p, W, J, pinch, shot } = await open('&nowait=1', { xr: true, start: '#goAR' }); const step = () => J(() => T.TUT.step); await W(500);
  await J(() => { T.tutStep('pinch'); window.fakeHand = setInterval(() => { T.S.rays.set('fake', { tip: T.S.headPos.clone().addScaledVector(T.S.headDir, .4), t: T.S.now, o: T.S.headPos.clone(), d: T.S.headDir.clone() }); }, 30); }); await W(600);
  await pinch(80); await W(500); ok('a good tap with the hand still up is not yet passed', await step() === 'pinch', await step()); await W(900); ok('it then says "now hand down", without an error', await step() === 'handdown', await step());
  await shot('open-handdown'); await W(4000); ok('and it waits there: it does not go back and ask for the pinch again', await step() === 'handdown', await step());
  await pinch(900); await W(600); ok('a stray pinch while waiting changes nothing', await step() === 'handdown', await step());
  await J(() => { clearInterval(window.fakeHand); T.S.rays.delete('fake'); }); await W(900); ok('the moment the hand drops it is cheered', await step() === 'right1', await step());
  await J(() => T.TUT.look && fetch('cancel?look=' + T.TUT.look, { method: 'POST', body: '{}' })); await W(300); await p.context().close(); ({ p, W, J, shot } = await open('&wake=1', { xr: true, start: null }));   // the first page's own example look must not be left for the next page's watcher
  for (let i = 0; i < 70; i++) { await W(2000); if ((await req('GET', '/state')).watcher_waiting === 0 && await p.evaluate(() => T.S.watching === false)) break; }
  ok('nobody is watching to begin with', await p.evaluate(() => T.S.watching === false)); await p.click('#goAR'); await W(5000);
  const st = () => p.evaluate(() => ({ step: T.TUT.step, panel: !!T.TUT.g, mode: T.NOTE.mode, note: T.NOTE.cur ? T.NOTE.cur.text || true : null, looks: T.S.stats.looks }));
  let s = await st(); ok('the tutorial begins at once, with Claude still asleep', (s.step === 'intro1' || s.step === 'demo') && s.looks === 0, s); await shot('open-asleep');
  let demo = false; for (let i = 0; i < 70 && !demo; i++) { await W(400); demo = await p.evaluate(() => T.TUT.step === 'demo' && T.TUT.demoOn); } ok('the pre-made examples play in the glasses after the opening', demo, await st());
  let how = ''; for (let i = 0; i < 140 && how !== 'pinch'; i++) { await W(400); how = (await st()).step; } ok('then the practice begins', how === 'pinch', how);
});
