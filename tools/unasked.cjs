// node tools/unasked.cjs -> unasked remarks, stopping with two quick pinches, his own pinch taking over, and a watcher looking again. Window mode.
const { suite, open, ok, req } = require('./harness.cjs');
suite(async () => {
  const { p, W, J, tap, lookAt, shot } = await open('&glance=1&every=4', { start: null });
  ok('unasked remarks are on by default', await J(() => document.getElementById('optGlance').checked)); ok('the start page has a way in with the tutorial and one past it', await J(() => !!document.getElementById('goAR') && !!document.getElementById('goSkip')));
  let w = req('GET', '/next?who=Z&wait=30'); await W(300); await p.click('#goWin'); await W(1500);
  const G = await w; ok('with nothing going on, a settled view is shown to Claude unasked', G.why === 'glance' && !!G.look, { why: G.why, look: G.look });
  await req('POST', '/draw?raw=1&look=' + G.look, { depth: 2, say: 'That bar is for sighting stars, a long remark that takes a little while to say aloud.', items: [{ type: 'circle', at: [.4, .45], r: .1 }] }); await W(900);
  ok('its remark is drawn, and marked as unasked', await J(id => T.S.unasked === id && T.S.groups.length === 1, G.look), await J(() => [T.S.unasked, T.S.groups.length]));
  // his own pinch takes over from it at once
  const A = await lookAt(900, 300); ok('a pinch during an unasked remark is his own question, not one that waits behind', A.why === 'ask' && !A.behind, { why: A.why, behind: A.behind }); await W(300);
  ok('and the remark gives way', await J(() => T.S.unasked === false && T.S.groups.every(g => g.retired))); await req('POST', '/draw?raw=1&look=' + A.look, { depth: 2, more: true, steps: [{ say: 'An answer long enough to be stopped while it is still being given to him.', items: [{ type: 'corners', at: [.7, .42], r: .08 }] }] }); await W(1900); /* past the opening's grace */
  // two quick pinches stop it
  ok('the answer is playing', await J(() => T.engagedNow() && T.S.groups.some(g => !g.retired))); await tap(640, 360, 60); await W(120); await tap(640, 360, 60); await W(500);
  ok('two quick pinches stop everything, and say so', await J(() => !T.engagedNow() && T.S.groups.every(g => g.retired) && /stopped/.test((T.S.note && T.S.note.text) || '')), await J(() => [T.engagedNow(), T.S.groups.length, T.S.note && T.S.note.text])); await W(900); await shot('stopped'); ok('the first few times it also explains what did it', await J(() => T.NOTE.live.some(n => /two quick pinches/.test(n.text))), await J(() => T.NOTE.live.map(n => n.text)));
  const rA = await req('POST', '/draw?raw=1&look=' + A.look, { depth: 2, keep: true, say: 'More.' }); ok('and the watcher is told he has moved on', rA.superseded === true, rA);
  // a nervous double pinch with nothing going on is still one question
  await W(4000); w = req('GET', '/next?who=Z&wait=20'); await W(200); await tap(500, 300, 60); await W(120); await tap(500, 300, 60); const B2 = await w; await W(400);
  ok('a double pinch with nothing going on is one question, not a stop', B2.why === 'ask' && await J(() => !!T.S.waitingFor), { why: B2.why, waiting: await J(() => T.S.waitingFor) });
  // the watcher looks again of its own accord
  const pk = await req('GET', '/peek?who=Z&wait=6'); ok('a watcher can ask to see what he is looking at now', !!pk.look && /P\d+\.jpg$/.test(pk.picture || '') && pk.look !== B2.look, { look: pk.look, picture: (pk.picture || '').split('/').pop(), none: pk.none, why: pk.why });
  ok('that does not disturb the question in hand', await J(look => T.S.waitingFor === look, B2.look), await J(() => T.S.waitingFor));
  if (pk.look) { await req('POST', '/draw?raw=1&look=' + pk.look, { depth: 2, say: 'Drawn on the second view.', items: [{ type: 'circle', at: [.5, .5], r: .07 }] }); await W(900); ok('and it can draw on that new view', await J(look => T.S.groups.some(g => g.look === look), pk.look)); }
});
