// node tools/followup.cjs -> talking on without a pinch: after an answer, something said aloud goes to the watcher who gave it; chatter is let go by; a spoken answer needs no drawing; the conversation closes after two quiet minutes.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(1000); await p.click('#goWin'); await p.waitForTimeout(2000);
  const W = ms => p.waitForTimeout(ms), J = (f, a) => p.evaluate(f, a); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const tap = async (x, y, ms) => { await p.mouse.move(x, y); await p.mouse.down(); await W(ms || 90); await p.mouse.up(); };
  const idle = async () => { for (let i = 0; i < 80; i++) { if (!await J(() => T.S.waitingFor || T.S.filmBusy > 0 || performance.now() < (T.S.voiceUntil || 0) + 900)) return true; await W(250); } return false; };
  const say = words => J(w => { const n = performance.now(); return T.heardNow(n - 2200, n, w); }, words);
  ok('before any pinch the conversation is closed', !await J(() => T.convOpen()));
  let wz = req('GET', '/next?who=Z&wait=25'); await W(300); await tap(640, 300); const A = await wz; ok('a pinch is a look', !!A.look && A.why === 'ask', A.look);
  await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, say: 'A short answer.', items: [{ type: 'circle', at: [.5, .42], r: .08 }] })); await W(1200); ok('the answer has played', await idle()); ok('and the conversation is open', await J(() => T.convOpen()));
  // one word of chatter: nothing happens
  const n0 = (await req('GET', '/state')).looks; await say('yeah'); await W(400); ok('a stray word is let go by', (await req('GET', '/state')).looks === n0 && !await J(() => T.S.waitingFor));
  // a follow-up question, with two watchers waiting: it goes to the one who answered
  wz = req('GET', '/next?who=Z&wait=25'); let wy = req('GET', '/next?who=Y&wait=4'); await W(400); await say('and why is it curved?');
  const B = await wz, Yg = await wy; ok('a question said aloud reaches the watcher who gave the last answer', B.why === 'heard' && B.said === 'and why is it curved?' && !!Yg.none, { why: B.why, said: B.said, other: Yg.none });
  ok('the page waits for it as for a pinch', await J(look => T.S.waitingFor === look, B.look));
  await req('POST', '/draw?raw=1&look=' + B.look, JSON.stringify({ skip: true })); await W(600); ok('if the watcher lets it go by, nothing happens', !await J(() => T.S.waitingFor) && await J(() => T.S.groups.length >= 1));
  // another, answered in voice alone, first line sent at once
  wz = req('GET', '/next?who=Z&wait=25'); await W(300); await say('tell me more about the spring'); const C = await wz; ok('a second follow-up arrives', C.why === 'heard', C.said);
  const r1 = await req('POST', '/draw?look=' + C.look, JSON.stringify({ more: true, quick: true, say: 'Sure.' })); ok('a quick spoken line is not kept back', !JSON.stringify(r1).includes('kept back') && !r1.error, r1.warnings);
  await W(700); const r2 = await req('POST', '/draw?look=' + C.look, JSON.stringify({ keep: true, say: 'It stores the push of your finger and gives it back all at once.' })); ok('the rest follows, with no drawing at all', !r2.error && !r2.superseded, r2.warnings);
  await W(1500); ok('the spoken answer plays', await J(() => performance.now() < (T.S.voiceUntil || 0) + 900 || T.S.filmBusy > 0 || T.S.lastAnswerAt > 0)); await idle();
  ok('answering keeps the conversation open', await J(() => performance.now() - T.S.convAt < 8000), await J(() => Math.round(performance.now() - T.S.convAt)));
  await J(() => { T.S.convAt = performance.now() - 121000; }); ok('after two quiet minutes it closes', !await J(() => T.convOpen()));
  // the sound path itself, with a stand-in piece of sound (the headless browser has no microphone; test pages are not transcribed, so the hearing comes back empty)
  await J(() => { T.S.convAt = performance.now(); }); const g = await J(async () => { const n = performance.now(); T.EAR.seg.push({ blob: new Blob([new Uint8Array(3000)], { type: 'audio/webm' }), t0: n - 2400, t1: n - 100 }); await T.heardNow(n - 2300, n); return { busy: !!T.S.busyHeard, sent: T.EAR.seg.filter(c => c.sent).length, waiting: T.S.waitingFor || null }; });
  ok('the sound of what was said is gathered and sent, and an empty hearing is let go by', !g.busy && g.sent >= 1 && !g.waiting, g);
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
