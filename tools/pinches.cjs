// node tools/pinches.cjs -> pinches made while an answer is on its way or playing: which are let go by, which add words, which start a new question
const { suite, open, ok, req, draw } = require('./harness.cjs');
suite(async () => {
  const { W, J, tap } = await open();
  const press = ms => tap(640, 300, ms), looks = () => J(() => T.S.stats.looks), wf = () => J(() => T.S.waitingFor);
  const mark = { say: 'Test line.', items: [{ type: 'callout', at: [.5, .28], r: .05 }] };
  let w = req('GET', '/next?who=P&wait=20'); await W(300); await press(100); const A = await w; await W(500); const n0 = await looks();
  ok('a quick pinch is a look, and it is now thinking', !!A.look && await wf() === A.look, { look: A.look });
  ok('it carries one idea he may take or leave', typeof A.an_idea === 'string' && A.an_idea.length > 0, A.an_idea);
  await press(1600); await W(600); ok('a held pinch with no words while it is thinking is let go by', await looks() === n0 && await wf() === A.look, { looks: await looks(), waiting: await wf() });
  await press(100); await W(400); ok('so is a quick tap while it is thinking', await looks() === n0 && await wf() === A.look);
  await J(() => { T.fakeSaid = 'why is it shaped like that'; }); await press(1600); await W(900); const d1 = await draw(A.look, Object.assign({ more: true }, mark));
  ok('words held in while it is thinking go to the same look, not a new one', await looks() === n0 && d1.he_added === 'why is it shaped like that', { he_added: d1.he_added, looks: await looks() });
  await draw(A.look, { keep: true, steps: [{ say: 'Second line.', items: [{ type: 'point', to: [.5, .3], text: 'here' }] }] }); await W(600);
  await J(() => { T.fakeSaid = null; T.S.voiceUntil = performance.now() + 9000; }); await press(1600); await W(600);
  ok('a held pinch with no words while the answer is being spoken is let go by, and the answer carries on', await looks() === n0 && await J(() => T.S.groups.length > 0), { looks: await looks(), drawings: await J(() => T.S.groups.length) });
  await J(() => { T.fakeSaid = 'and what about the other one'; }); w = req('GET', '/next?who=P&wait=20'); await W(300); await press(1600); const B = await w; await W(500);
  ok('a held pinch with words during the answer is a new question', !!B.look && B.look !== A.look && B.said === 'and what about the other one' && await looks() === n0 + 1, { look: B.look, said: B.said });
});
