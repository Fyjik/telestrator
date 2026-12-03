// node tools/second.cjs -> his hand is up in the picture and no earlier one is clear: once it drops, the same view is taken again and passed on (swapped in if nobody has opened the first, offered to the watcher if somebody has)
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const fs = require('fs'), path = require('path'), http = require('http');
const IW = '/Users/hemanthasirvatham/Claude/bloom/tools/node_modules/iwer/build/iwer.min.js', dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({ raw: s.slice(0, 200) }); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  await p.addInitScript(fs.readFileSync(IW, 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);');
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1'); await p.waitForTimeout(1200);
  const J = (f, a) => p.evaluate(f, a), W = ms => p.waitForTimeout(ms); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const crumbs = re => fs.readFileSync(path.join(dir, 'crumbs.log'), 'utf8').trim().split('\n').slice(-14).filter(l => re.test(l)).map(l => l.slice(9, 240));
  await J(() => { document.getElementById('optGlance').checked = false; }); await p.click('#goSkip'); await W(2200);
  await J(() => { XD.controllers.right.position.set(.2, .75, -.35); XD.controllers.left.position.set(-.2, .75, -.35); });
  // a made-up hand, up in the middle of the view from the start, so that no hand-free picture has been kept
  await J(() => { window.__hand = 'up'; setInterval(() => { const S = T.S; if (window.__hand === 'gone') { S.rays.delete('fake'); return; } const tip = S.headPos.clone().addScaledVector(S.headDir, .45), down = S.headPos.clone().set(0, -.18, 0);
      S.rays.set('fake', { fake: true, tip, thumb: tip.clone().add(S.headPos.clone().set(.01, 0, 0)), wrist: tip.clone().add(down), o: tip.clone(), d: S.headDir.clone(), t: S.now, hand: 'right' }); }, 30); });
  await W(1500); const pinch = async () => { await J(() => XD.controllers.right.updateButtonValue('trigger', 1)); await W(120); await J(() => XD.controllers.right.updateButtonValue('trigger', 0)); };
  // 1. nobody is watching: the look waits on the Mac, and the clearer picture takes its place
  await pinch(); await W(1600); const id1 = await J(() => T.S.lastLookId), f1 = path.join(dir, 'looks', id1 + '.jpg'), before = fs.statSync(f1).mtimeMs; const c1 = crumbs(/no earlier picture was clear|his hand was over/);
  ok('with his hand up and no clear picture to fall back on, the look goes at once and says so', c1.length > 0 && !!id1, { id1, c1: c1.slice(-1) });
  await J(() => { window.__hand = 'gone'; }); await W(2200); const s1 = crumbs(/second picture/), after = fs.statSync(f1).mtimeMs;
  ok('once his hand drops, the same view is taken again and swapped in before any watcher has opened it', s1.some(l => /"swapped":true/.test(l)) && after !== before, { s1: s1.slice(-1), before, after });
  ok('he is told, briefly', await J(() => /second look/.test((T.S.note && T.S.note.text) || '')), await J(() => T.S.note && T.S.note.text));
  const lk1 = await req('GET', '/next?who=Z&wait=5'); ok('the watcher is handed the clear one and is not told a hand is in the way', lk1.look === id1 && !lk1.hand_in_the_way, { look: lk1.look, hand_in_the_way: lk1.hand_in_the_way });
  await req('POST', '/draw?raw=1', JSON.stringify({ look: id1, skip: true })); await W(600);
  // 2. a watcher takes the look at once: the clearer picture is offered with its next reply
  await J(() => { T.S.waitingFor = null; window.__hand = 'up'; }); await W(900); const w = req('GET', '/next?who=Z&wait=20'); await W(200); await pinch(); const lk2 = await w; await W(1200);
  ok('a watcher who was waiting gets the first picture straight away, hand and all', !!lk2.look && lk2.look !== id1 && lk2.hand_in_the_way === true, { look: lk2.look, hand_in_the_way: lk2.hand_in_the_way });
  await J(() => { window.__hand = 'gone'; }); await W(2200); const s2 = crumbs(/second picture/);
  ok('the second picture is then offered, not swapped', s2.some(l => /"offered":true/.test(l) && l.includes(lk2.look)), s2.slice(-1));
  const d = await req('POST', '/draw?raw=1', JSON.stringify({ look: lk2.look, more: true, say: 'A first mark.', subject: [.5, .5], depth: 2, items: [{ type: 'circle', at: [.5, .5], r: .01 }] }));
  ok('and the watcher hears of it with its next reply', typeof d.clearer_picture === 'string' && fs.existsSync(d.clearer_picture), { clearer_picture: d.clearer_picture });
  await W(900); const ring = await J(() => { let r = null; T.world.traverse(o => { if (o.userData && o.userData.ringR) r = o.userData.ringR; }); return r; });
  await p.screenshot({ path: path.join(dir, 'shots/second.png') });
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
