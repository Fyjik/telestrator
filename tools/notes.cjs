// node tools/notes.cjs -> the waiting notes in a window: written out, blown away, replaced; and a second pinch that waits its turn. Pictures in shots/note-*.png
const { suite, open, ok, req } = require('./harness.cjs');
suite(async () => {
  const { W, J, tap, lookAt, shot } = await open();
  const notes = () => J(() => T.NOTE.live.map(n => ({ text: n.text, puffing: !!n.puffAt, done: !!n.doneAt })));
  // a first pinch: a watcher takes it and thinks for a while
  const A = await lookAt(640, 300); ok('the first pinch is a look', !!A.look, A.look);
  await W(1300); let n = await notes(); ok('a note is being written while it thinks', n.length === 1 && !n[0].puffing, n); await shot('note-1writing');
  await W(2300); await shot('note-2written'); await W(900); await shot('note-2puff'); await W(7000); n = await notes(); ok('the first note is blown away and another is written somewhere else', n.length >= 1 && n.some(q => !q.puffing) && await J(() => T.NOTE.n >= 2), n); await shot('note-3second');
  // a tap at the same thing while it thinks: let go by, lightly acknowledged
  const looks0 = await J(() => T.S.stats.looks); await tap(640, 300); await W(500); ok('a second tap at the same thing sends nothing', await J(() => T.S.stats.looks) === looks0, await J(() => T.S.note && T.S.note.text)); await shot('note-4stillonit');
  // the answer arrives: the note goes
  await req('POST', '/draw?raw=1&look=' + A.look, { depth: 2, more: true, steps: [{ say: 'First line of the answer, which takes a moment to say.', items: [{ type: 'circle', at: [.5, .42], r: .08 }] }, { say: 'And a second line.', items: [{ type: 'underline', at: [.5, .55], w: .1 }] }] }); await W(2300);
  n = await notes(); ok('when the answer starts the thinking note is blown away', n.every(q => q.puffing || /next|second|still/.test(q.text)), n); ok('the answer is playing', await J(() => T.S.filmBusy > 0 && T.S.groups.length > 0));
  // meanwhile he pinches at something else: it waits its turn
  let w = req('GET', '/next?who=Y&wait=20'); await W(200);
  await tap(900, 380); const B = await w; ok('a pinch elsewhere during the answer reaches a watcher, marked as waiting behind it', !!B.look && !!B.behind, { look: B.look, behind: B.behind });
  ok('the first answer carries on', await J(() => T.S.filmBusy > 0 && T.S.groups.length > 0)); await shot('note-5next');
  const rB = await req('POST', '/draw?raw=1&look=' + B.look, { depth: 2, say: 'The second answer.', items: [{ type: 'corners', at: [.7, .5], r: .06 }] }); ok('its watcher is not told it was superseded', !rB.superseded, rB);
  await W(600); ok('the second answer is held back while the first plays', await J(() => T.S.queued.size === 1 && !T.S.groups.some(G => G.look === T.S.nextUp)), await J(() => T.S.queued.size));
  // the first lesson is waiting for its second part: a note says more is coming once it has gone quiet
  const rA = await req('POST', '/draw?raw=1&look=' + A.look, { depth: 2, keep: true, steps: [{ say: 'The last line of the first answer.', items: [{ type: 'underline', at: [.5, .6], w: .1 }] }] }); ok('the first watcher may still send the rest', !rA.superseded, rA);
  let turn = false; for (let i = 0; i < 60 && !turn; i++) { await W(500); turn = await J(() => T.S.curLook !== null && T.S.queued.size === 0 && T.S.nextUp === null); }
  ok('when the first has finished, the second has its turn', turn && await J(look => T.S.curLook === look, B.look), await J(() => T.S.curLook)); await W(1200); await shot('note-6turn');
  // a watcher that judges the second pinch a stray one
  const C = await lookAt(640, 300); await req('POST', '/draw?raw=1&look=' + C.look, { depth: 2, more: true, steps: [{ say: 'A long first line for the third look, long enough to pinch during.', items: [{ type: 'circle', at: [.5, .42], r: .08 }] }] }); await W(700);
  w = req('GET', '/next?who=Y&wait=20'); await W(200); await tap(300, 380); const Dk = await w; await req('POST', '/draw?raw=1&look=' + Dk.look, { skip: true }); await W(500);
  ok('a second pinch the watcher lets go by leaves nothing waiting', await J(() => T.S.queued.size === 0 && T.S.nextUp === null));
  // and one it judges an interruption
  w = req('GET', '/next?who=Y&wait=20'); await W(200); await tap(1000, 200); const E2 = await w; ok('another pinch during the answer waits', !!E2.behind, E2.behind); await req('POST', '/draw?raw=1&look=' + E2.look, { depth: 2, now: true, say: 'Cutting in.', items: [{ type: 'corners', at: [.3, .5], r: .06 }] }); await W(700);
  ok('"now" takes over at once', await J(look => T.S.curLook === look && T.S.groups.some(G => G.look === look), E2.look), await J(() => T.S.curLook));
  const rC = await req('POST', '/draw?raw=1&look=' + C.look, { depth: 2, keep: true, say: 'Too late.' }); ok('and the interrupted watcher is told he has moved on', rC.superseded === true, rC);
});
