// node tools/pinches.cjs -> pinches made while an answer is on its way or playing: which are let go by, which add words, which start a new question
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => res(JSON.parse(s || '{}'))); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(1000); await p.click('#goWin'); await p.waitForTimeout(2000);
  const W = ms => p.waitForTimeout(ms), J = (f, a) => p.evaluate(f, a); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const press = async ms => { await p.mouse.move(640, 300); await p.mouse.down(); await W(ms); await p.mouse.up(); }, looks = () => J(() => T.S.stats.looks), wf = () => J(() => T.S.waitingFor);
  const draw = (look, body) => req('POST', '/draw?look=' + look, JSON.stringify(body)), mark = { say: 'Test line.', items: [{ type: 'callout', at: [.5, .28], r: .05 }] };
  let w = req('GET', '/next?who=P&wait=20'); await W(300); await press(100); const A = await w; await W(500); const n0 = await looks();
  ok('a quick pinch is a look, and it is now thinking', !!A.look && await wf() === A.look, { look: A.look, try: A.try });
  ok('each look carries a roll of suggestions for variety', !!(A.try && A.try.kind_of_answer && A.try.lean_on && A.try.style && Array.isArray(A.try.tools_nobody_has_used_lately) && A.try.tools_nobody_has_used_lately.length === 3), A.try);
  await press(1600); await W(600); ok('a held pinch with no words while it is thinking is let go by', await looks() === n0 && await wf() === A.look, { looks: await looks(), waiting: await wf() });
  await press(100); await W(400); ok('so is a quick tap while it is thinking', await looks() === n0 && await wf() === A.look);
  await J(() => { T.fakeSaid = 'why is it shaped like that'; }); await press(1600); await W(900); const d1 = await draw(A.look, Object.assign({ more: true }, mark));
  ok('words held in while it is thinking go to the same look, not a new one', await looks() === n0 && d1.he_added === 'why is it shaped like that', { he_added: d1.he_added, looks: await looks() });
  await draw(A.look, { keep: true, steps: [{ say: 'Second line.', items: [{ type: 'point', to: [.5, .3], text: 'here' }] }] }); await W(600);
  await J(() => { T.fakeSaid = null; T.S.voiceUntil = performance.now() + 9000; }); await press(1600); await W(600);
  ok('a held pinch with no words while the answer is being spoken is let go by, and the answer carries on', await looks() === n0 && await J(() => T.S.groups.length > 0), { looks: await looks(), drawings: await J(() => T.S.groups.length) });
  await J(() => { T.fakeSaid = 'and what about the other one'; }); w = req('GET', '/next?who=P&wait=20'); await W(300); await press(1600); const B = await w; await W(500);
  ok('a held pinch with words during the answer is a new question', !!B.look && B.look !== A.look && B.said === 'and what about the other one' && await looks() === n0 + 1, { look: B.look, said: B.said, during_answer: B.during_answer, recent_first_lines: B.recent_first_lines });
  ok('the next look is told how recent answers began', Array.isArray(B.recent_first_lines) && B.recent_first_lines.includes('Test line.'), B.recent_first_lines);
  const log = require('fs').readFileSync(path.join(dir, 'crumbs.log'), 'utf8').trim().split('\n').slice(-14).filter(l => /let go by|same look/.test(l)).map(l => l.slice(9, 150)); console.log('  notes:', JSON.stringify(log));
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
