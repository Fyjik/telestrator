// node tools/wake.cjs -> the notes written while Claude is being woken, and when the connection goes; pictures in shots/wake-*.png
const { suite, open, ok, req } = require('./harness.cjs');
suite(async () => {
  const { W, J, shot } = await open('&wake=1&notes=1');
  const notes = () => J(() => T.NOTE.live.filter(n => !n.puffAt).map(n => n.text));
  for (let i = 0; i < 135 && await J(() => T.S.watching !== false); i++) await W(1000);   // a stand-in watcher from an earlier test counts as awake for two minutes
  ok('nobody is watching to begin with', await J(() => T.S.watching === false), await J(() => T.S.watching)); await J(() => { T.S.rangAt = performance.now(); });   // as if starting had rung the bell
  await W(2500); let n = await notes(); ok('it writes that a watcher is being woken', n.length === 1 && n[0].length > 0, n); await W(2600); await shot('wake-1');
  for (let i = 0; i < 3; i++) { await W(5200); await shot('wake-' + (i + 2)); } n = await notes(); ok('other lines follow, one at a time', n.length <= 2 && await J(() => T.NOTE.n >= 2), { n, count: await J(() => T.NOTE.n) });
  const w = req('GET', '/next?who=Z&wait=8'); let woke = false; for (let i = 0; i < 16 && !woke; i++) { await W(500); woke = await J(() => T.S.watching === true); }
  ok('when a watcher arrives the glasses know within a few seconds', woke); await W(900); const said = await J(() => T.S.note && T.S.note.text); ok('and say so in a new note', !!said && !n.includes(said), said); await shot('wake-ready'); await w;
  await W(3500); await J(() => { T.S.netBadAt = performance.now() - 6000; }); await W(4200); n = await notes(); ok('a lost connection is written too', n.some(q => q && q !== said), n); await W(2500); await shot('wake-net');
  await J(() => { T.S.netBadAt = 0; }); await W(700); const back = await J(() => T.S.note && T.S.note.text); ok('and its return', !!back && !n.includes(back), back);
  await W(2500); await J(() => { T.S.netBadAt = performance.now() - 43000; }); await W(1200); ok('after 42 seconds without a connection it goes back to the start', await J(() => !T.S.started));
});
