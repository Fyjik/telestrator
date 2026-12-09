// node tools/pause.cjs -> the pause after an opening (run 26: one line, then twenty seconds of the waiting screen). Sends an opening with more behind it and
// then nothing: the page should say a short line in the same voice, keep the waiting music and its company away, and, when the rest arrives while that line is
// being said, let the line finish before the rest begins. Then the same with a quick second piece: no line at all. Uses no credits (the test voice is the Mac's).
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s)); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const errs = [];
  let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const open = async () => { const p = await ctx.newPage(); p.on('pageerror', e => errs.push(String(e.stack || e).slice(0, 400))); await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(1500); await p.click('#goWin'); await p.waitForTimeout(3200);   /* on a busy Mac a pinch two seconds after the start was sometimes too early to be a look */
    const w = req('GET', '/next?who=Z&wait=25'); await p.waitForTimeout(300); await p.mouse.move(640, 330); await p.mouse.down(); await p.waitForTimeout(90); await p.mouse.up(); const look = (await w).look; await p.waitForTimeout(500);   /* no watcher answers in no time at all: give the page the moment it needs to learn its own look's name, or the answer can reach it first */ return [p, look]; };
  const watch = p => p.evaluate(() => { window.LOG = []; const t0 = performance.now(); setInterval(() => { const S = T.S; LOG.push({ t: +((performance.now() - t0) / 1000).toFixed(2), talking: performance.now() < (S.voiceUntil || 0), said: !!(S.mw && S.mw.said), groups: S.groups.length, guests: T.COMPANY.guests.length, music: !!(window.T.BED && T.BED.on) }); }, 100); });
  const OPEN = { more: true, subject: [0.5, 0.4], say: 'Right, this is a football.', items: [{ type: 'circle', at: [0.5, 0.4], r: 0.06 }] }, REST = { keep: true, subject: [0.5, 0.4], steps: [{ say: 'And here is the rest of it.', items: [{ type: 'model', at: 'near', parts: [{ kind: 'football', size: 0.2 }] }] }] };

  { const [p, look] = await open(); await watch(p); await req('POST', '/draw?look=' + look, JSON.stringify(Object.assign({}, OPEN, { meanwhile: 'hang on, drawing the whole flight' })));
    /* wait for the watcher's own pause line to begin, then send the rest half a second into it */
    let began = -1; for (let i = 0; i < 120 && began < 0; i++) { await p.waitForTimeout(100); began = await p.evaluate(() => { const e = LOG.find(x => x.said); return e ? e.t : -1; }); }
    await p.waitForTimeout(500); const sentAt = await p.evaluate(() => LOG[LOG.length - 1].t); await req('POST', '/draw?look=' + look, JSON.stringify(REST)); await p.waitForTimeout(7000);
    const r = await p.evaluate(sentAt => { const first = LOG.find(x => x.talking), endOpen = LOG.find(x => first && x.t > first.t && !x.talking), mw = LOG.find(x => x.said), endMw = LOG.find(x => mw && x.t > mw.t + .3 && !x.talking), rest = LOG.find(x => x.t > sentAt && x.groups > LOG.find(y => y.t >= sentAt).groups), gap = LOG.filter(x => endOpen && mw && x.t >= endOpen.t && x.t <= (endMw ? endMw.t : mw.t + 3));
      return { opening_ended: endOpen && endOpen.t, line_began: mw && mw.t, line_ended: endMw && endMw.t, rest_sent: sentAt, rest_began: rest && rest.t, guests_in_gap: Math.max(0, ...gap.map(x => x.guests)), text: T.S.mw && T.S.mw.text }; }, sentAt);
    ok('a pause after the opening: a short line is said in its place', r.line_began > 0 && r.line_began - r.opening_ended > 1.2 && r.line_began - r.opening_ended < 3.5, r);
    ok('the waiting company stays away through it', r.guests_in_gap === 0, r.guests_in_gap);
    ok('the rest arrived mid-line and waited for the line to finish', r.rest_began && r.line_ended && r.rest_sent < r.line_ended && r.rest_began >= r.line_ended, r); await p.close(); }

  { const [p, look] = await open(); await watch(p); await req('POST', '/draw?look=' + look, JSON.stringify(OPEN)); await p.waitForTimeout(1200); await req('POST', '/draw?look=' + look, JSON.stringify(REST)); await p.waitForTimeout(9000);
    const r = await p.evaluate(() => ({ said: LOG.some(x => x.said), groups: T.S.groups.length })); ok('a quick second piece: no filler line is said', !r.said && r.groups >= 2, r); await p.close(); }

  { const [p, look] = await open(); await watch(p); await req('POST', '/draw?look=' + look, JSON.stringify(Object.assign({}, OPEN, { meanwhile: 'hang on, drawing the whole flight' }))); await p.waitForTimeout(9000);
    const r = await p.evaluate(() => ({ said: LOG.some(x => x.said), text: T.S.mw && T.S.mw.text })); ok('the watcher can write the line itself', r.said && /whole flight/.test(r.text || ''), r);
    await req('POST', '/draw?look=' + look, JSON.stringify(REST)); await p.waitForTimeout(1500); await p.close(); }
  { const [p, look] = await open(); await watch(p); await req('POST', '/draw?look=' + look, JSON.stringify(OPEN)); await p.waitForTimeout(8000);
    const r = await p.evaluate(() => ({ said: LOG.some(x => x.said) })); ok('an opening without a line of its own: nothing stock is said (run 30)', !r.said, r); await req('POST', '/draw?look=' + look, JSON.stringify(REST)); await p.waitForTimeout(1500); await p.close(); }
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); if (errs.length) fails++; console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
