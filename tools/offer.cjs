// --live also exercises a voice-first remark, a requested return and a new hand interaction.
// node tools/offer.cjs -> unasked looks bring an offer, not a voice: a question written by the thing; a pinch takes it up with a fresh picture; left alone it drifts away. Pictures in shots/offer-*.png
const { chromium } = require('playwright'); const path = require('path'), http = require('http');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), out = path.join(dir, 'shots'), PORT = +(process.env.PORT || 8822);
const req = (method, p, body) => new Promise((res, rej) => { const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: body ? { 'Content-Length': Buffer.byteLength(body) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { try { res(JSON.parse(s || '{}')); } catch (e) { res({}); } }); }); r.on('error', rej); if (body) r.write(body); r.end(); });
(async () => {
  const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + path.join(dir, 'test/cam.y4m'), '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); const p = await ctx.newPage(); const errs = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e.stack || e)));
  const live = process.argv.includes('--live');
  await p.goto('http://127.0.0.1:' + PORT + '/?nomic=1&test=1&glance=1&every=4' + (live ? '&hf=1' : '')); await p.waitForTimeout(1000);
  const W = ms => p.waitForTimeout(ms), J = (f, a) => p.evaluate(f, a), shot = n => p.screenshot({ path: path.join(out, 'offer-' + n + '.png') }); let fails = 0; const ok = (n, v, x) => { if (!v) fails++; console.log((v ? 'ok   ' : 'FAIL ') + n + (x !== undefined ? '  ' + JSON.stringify(x) : '')); };
  const tap = async (x, y, ms) => { await p.mouse.move(x, y); await p.mouse.down(); await W(ms || 80); await p.mouse.up(); };
  let w = req('GET', '/next?who=Z&wait=30'); await W(300); await p.click('#goWin'); await W(1500);
  const G = await w; ok('a settled view is shown to Claude unasked', G.why === 'glance' && !!G.look, { why: G.why });
  if (live) {
    const send = (look,piece) => req('POST','/draw?look='+look,JSON.stringify(piece));
    const next = () => req('GET','/next?who=Z&wait=9');
    await send(G.look,{say:'I wonder what makes those shadows move.',more:true});
    await p.waitForFunction(()=>T.S.voiceUntil>performance.now(),null,{timeout:6000});
    ok('a spontaneous spoken thought needs no drawing or waiting cue',
      await J(()=>!T.S.waitingFor && !T.S.groups.some(g=>g.items.length)));
    w = next();
    await send(G.look,{keep:true,items:[{name:'dot',type:'circle',at:[.4,.5],r:.04}],revisit:1});
    await p.waitForFunction(()=>T.S.groups.some(g=>g.items.some(i=>i.name==='dot')),null,{timeout:3500});
    ok('the gesture can join that same remark while it plays',await J(()=>T.S.voiceUntil>performance.now()));
    const again = await w;
    ok('the requested return sees the original drawing in place',again.revisit &&
      again.in_room?.some(i=>i.name==='dot' && i.up_s>=0),again.in_room);
    await send(again.look,{skip:true});
    w = next();
    await J(()=>{T.S.did=[{t:Date.now(),what:'moved the dot'}]});
    const play = await w;
    ok('the same room can become interesting again after play',play.why==='glance' &&
      play.hands_did?.includes('moved the dot') && !play.revisit);
    await send(play.look,{say:'There it goes.'});
    await p.waitForFunction(()=>T.S.voiceUntil>performance.now(),null,{timeout:6000});
    ok('a voice-only follow-up leaves the illustration up',await J(()=>T.S.groups.some(
      g=>g.hold>0 && !g.retired && g.items.some(i=>i.name==='dot'))));
    ok('no page errors', !errs.length, errs);
    await b.close(); process.exitCode = fails ? 1 : 0; return;
  }
  const r = await req('POST', '/draw?look=' + G.look, JSON.stringify({ offer: 'How does an Astrolabe work?', subject: [.45, .28], depth: 2, say: 'This must not be spoken.' })); await W(2600);
  ok('the offer is accepted by the server with nothing to say aloud', !r.error, r.warnings);
  const o = await J(() => T.S.offer && { text: T.S.offer.text, note: !!(T.S.offer.N && !T.S.offer.N.puffAt), mark: !!(T.S.offer.G && !T.S.offer.G.retired) });
  ok('his question is written in the room, with no mark the watcher did not ask for, and nothing is said', !!o && o.text === 'how does an astrolabe work?' && o.note && !o.mark && await J(() => !T.S.unasked && !(T.S.filmBusy > 0) && performance.now() > (T.S.voiceUntil || 0)), o); await shot('1offer');
  ok('the written words are in the room', await J(() => T.NOTE.live.some(n => n.text === 'how does an astrolabe work?')));
  // a pinch takes it up: a new look with a fresh picture, told which offer was accepted, sent to the watcher who offered
  w = req('GET', '/next?who=Z&wait=20'); const wy = req('GET', '/next?who=Y&wait=3'); await W(300); await tap(640, 300); const A = await w, Y = await wy;
  ok('a pinch while it is up is a yes: a fresh look carrying the offer, for the watcher who made it', A.why === 'ask' && A.accepted_offer === 'how does an astrolabe work?' && A.look !== G.look && !!Y.none && !A.behind, { why: A.why, accepted: A.accepted_offer, other: Y.none });
  ok('the offer leaves as it is taken up', await J(() => !T.S.offer)); await req('POST', '/draw?raw=1&look=' + A.look, JSON.stringify({ depth: 2, say: 'It is a model of the sky.', items: [{ type: 'circle', at: [.45, .45], r: .08 }] })); await W(4500);
  // the next glance is told what was offered lately; an offer left alone drifts away
  await J(() => { T.S.lastGlanceAt = -999; T.S.lastGlanceThumb = null; T.S.lastAnswerAt = -99; T.S.lastLookAt = -99; for (const g of T.S.groups) { g.hold = 0; g.end = 0; } }); w = req('GET', '/next?who=Z&wait=40'); const G2 = await w;
  ok('a later glance is told what was offered lately', G2.why === 'glance' && (G2.offered_lately || []).includes('how does an astrolabe work?'), { why: G2.why, offered: G2.offered_lately });
  await req('POST', '/draw?look=' + G2.look, JSON.stringify({ offer: 'who made it, and when?', subject: [.45, .28], depth: 2, hold: 5, items: [{ type: 'corners', at: [.45, .28], r: .06 }] })); await W(1500);
  ok('a second offer with its own mark is up', await J(() => !!T.S.offer && T.S.offer.text === 'who made it, and when?')); await shot('2offer'); await W(7500);
  ok('left alone, it drifts away', await J(() => !T.S.offer));
  ok('an offer on anything but an unasked look is dropped', (await (async () => { const wz = req('GET', '/next?who=Z&wait=20'); await W(300); await tap(700, 320); const B = await wz; const rr = await req('POST', '/draw?look=' + B.look, JSON.stringify({ offer: 'nope', say: 'A plain answer.' })); await W(700); return !rr.error && !await J(() => T.S.offer); })()));
  console.log(errs.length ? 'ERRORS\n' + errs.join('\n') : 'no page errors'); console.log(fails ? fails + ' FAILED' : 'all passed'); await b.close();
})();
