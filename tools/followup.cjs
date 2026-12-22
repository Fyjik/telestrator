// node tools/followup.cjs -> talking on without a pinch: after an answer, something said aloud goes to the watcher who gave it; chatter is let go by; a spoken answer needs no drawing; the conversation closes after two quiet minutes.
const { suite, open, ok, req, draw } = require('./harness.cjs');
suite(async () => {
  const { W, J, lookAt, idle } = await open();
  const say = words => J(w => { const n = performance.now(); return T.heardNow(n - 2200, n, w); }, words);
  ok('before any pinch the conversation is closed', !await J(() => T.convOpen()));
  const A = await lookAt(640, 300); ok('a pinch is a look', !!A.look && A.why === 'ask', A.look);
  await req('POST', '/draw?raw=1&look=' + A.look, { depth: 2, say: 'A short answer.', items: [{ type: 'circle', at: [.5, .42], r: .08 }] }); await W(1200); ok('the answer has played', await idle()); ok('and the conversation is open', await J(() => T.convOpen()));
  // one word of chatter: nothing happens
  const n0 = (await req('GET', '/state')).looks; await say('yeah'); await W(400); ok('a stray word is let go by', (await req('GET', '/state')).looks === n0 && !await J(() => T.S.waitingFor));
  // a follow-up question, with two watchers waiting: it goes to the one who answered
  let wz = req('GET', '/next?who=Z&wait=25'); let wy = req('GET', '/next?who=Y&wait=4'); await W(400); await say('and why is it curved?');
  const B = await wz, Yg = await wy; ok('a question said aloud reaches the watcher who gave the last answer', B.why === 'heard' && B.said === 'and why is it curved?' && !!Yg.none, { why: B.why, said: B.said, other: Yg.none });
  ok('the page waits for it as for a pinch', await J(look => T.S.waitingFor === look, B.look));
  await req('POST', '/draw?raw=1&look=' + B.look, { skip: true }); await W(600); ok('if the watcher lets it go by, nothing happens', !await J(() => T.S.waitingFor) && await J(() => T.S.groups.length >= 1));
  // another, answered in voice alone, first line sent at once
  wz = req('GET', '/next?who=Z&wait=25'); await W(300); await say('tell me more about the spring'); const C = await wz; ok('a second follow-up arrives', C.why === 'heard', C.said);
  const r1 = await draw(C.look, { more: true, say: 'Sure.' }); ok('a quick spoken line goes straight out, with no complaint', !r1.error && !(r1.warnings || []).length, r1.warnings);
  await W(700); const r2 = await draw(C.look, { keep: true, say: 'It stores the push of your finger and gives it back all at once.' }); ok('the rest follows, with no drawing at all', !r2.error && !r2.superseded, r2.warnings);
  await W(1500); ok('the spoken answer plays', await J(() => performance.now() < (T.S.voiceUntil || 0) + 900 || T.S.filmBusy > 0 || T.S.lastAnswerAt > 0)); await idle();
  ok('answering keeps the conversation open', await J(() => performance.now() - T.S.convAt < 8000), await J(() => Math.round(performance.now() - T.S.convAt)));
  await J(() => { T.S.convAt = performance.now() - 121000; }); ok('after two quiet minutes it closes', !await J(() => T.convOpen()));
  // the sound path itself, with a stand-in piece of sound (the headless browser has no microphone; test pages are not transcribed, so the hearing comes back empty)
  await J(() => { T.S.convAt = performance.now(); }); const g = await J(async () => { const n = performance.now(); T.EAR.seg.push({ blob: new Blob([new Uint8Array(3000)], { type: 'audio/webm' }), t0: n - 2400, t1: n - 100 }); await T.heardNow(n - 2300, n); return { busy: !!T.S.busyHeard, sent: T.EAR.seg.filter(c => c.sent).length, waiting: T.S.waitingFor || null }; });
  ok('the sound of what was said is gathered and sent, and an empty hearing is let go by', !g.busy && g.sent >= 1 && !g.waiting, g);
});
