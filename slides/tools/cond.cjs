// real-conditions check: two screens and one ear, a phone, a projector; stand-in speech recognition
const { chromium, devices } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright');
const PORT = process.env.PORT || 8832, U = 'http://127.0.0.1:' + PORT + '/', OUT = process.env.OUT || 'shots';
const mock = () => { class SR { constructor() { SR.last = this; this.n = 0; } start() { this.n++; setTimeout(() => { this.onstart && this.onstart(); this.onaudiostart && this.onaudiostart(); if (!window.SILENT) this.onsoundstart && this.onsoundstart(); }, 30); } stop() { setTimeout(() => this.onend && this.onend(), 20); }
  hear(text, final) { this.onresult && this.onresult({ resultIndex: 0, results: [Object.assign([{ transcript: text }], { isFinal: !!final })] }); } fail(k) { this.onerror && this.onerror({ error: k }); } }
  window.SpeechRecognition = SR; window.webkitSpeechRecognition = SR; };
const ok = (c, m) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) process.exitCode = 1; };
(async () => {
  const b = await chromium.launch();
  const mk = async (vp, opts) => { const c = await b.newContext(Object.assign({ viewport: vp, deviceScaleFactor: 1 }, opts || {})); const p = await c.newPage(); p.on('pageerror', e => { console.log('PAGE ERROR', String(e).slice(0, 300)); process.exitCode = 1; }); await p.addInitScript(mock); return p; };
  const st = async p => p.evaluate(() => ({ on: LIVE.L.on, st: LIVE.L.st, who: document.getElementById('who').textContent, mic: document.getElementById('mic').className, note: document.getElementById('note').textContent, line: document.getElementById('line').textContent, show: document.getElementById('show').textContent, tr: LIVE.trouble() }));
  // 1. the laptop: opens, starts, becomes the ear
  const A = await mk({ width: 1440, height: 900 }); await A.goto(U); await A.waitForTimeout(700); await A.click('#go'); await A.waitForTimeout(1500);
  let a = await st(A); ok(a.on && a.st.ear === 'here', 'laptop listens and is the ear ' + JSON.stringify(a.st));
  await A.evaluate(() => { window.SpeechRecognition.last.hear('good morning everyone', false); window.SpeechRecognition.last.hear('good morning everyone today the heart', true); }); await A.waitForTimeout(400);
  // 2. the projector screen opens the same address: told another screen is listening, offers to show only
  const B = await mk({ width: 1920, height: 1080 }); await B.goto(U); await B.waitForTimeout(900);
  let bb = await st(B); ok(/another screen/.test(bb.line) && /listen here/.test(bb.show), 'second screen offers to only show: "' + bb.line + '" / "' + bb.show + '"');
  await B.click('#go'); await B.waitForTimeout(1500); bb = await st(B); ok(!bb.on && bb.st.ear === 'other' && /another screen|no scribe/.test(bb.who), 'second screen shows and does not listen: ' + bb.who + ' mic=' + bb.mic);
  await A.evaluate(() => window.SpeechRecognition.last.hear('is a pump with four chambers', false)); await B.waitForTimeout(1200);
  const capB = await B.evaluate(() => document.querySelector('#cap span').textContent); ok(/four chambers/.test(capB), 'words heard by the laptop are pencilled on the second screen: "' + capB + '"');
  // 3. he presses space on the projector screen: it takes the listening, the laptop lets go by itself
  await B.keyboard.press('Space'); await B.waitForTimeout(2600); a = await st(A); bb = await st(B);
  ok(bb.on && bb.st.ear === 'here' && !a.on && a.st.ear === 'other', 'space moves the listening: B on=' + bb.on + ' A on=' + a.on + ' A says "' + a.who + '"');
  await B.keyboard.press('s'); await B.waitForTimeout(900); await B.screenshot({ path: OUT + '/cond-status-1080.png' });
  const rows = await B.evaluate(() => [...document.querySelectorAll('#rows .r')].map(r => r.textContent).join(' | ')); console.log('     status: ' + rows);
  const S = await (await fetch(U + 'state')).json(); ok(S.screens === 2 && S.words_heard === 6, 'server: two screens, words taken once (' + S.words_heard + ' words, ' + S.screens + ' screens, listening: ' + S.listening + ')');
  // 4. both pause: nobody listening is said plainly
  await B.keyboard.press('Space'); await B.waitForTimeout(2600); bb = await st(B); ok(bb.tr && bb.tr[0] === 'nobody is listening', 'nobody listening is said: ' + JSON.stringify(bb.tr && bb.tr[0]));
  // 5. troubles in words: blocked microphone, silent microphone, speech service down
  await A.keyboard.press('Space'); await A.waitForTimeout(600); await A.evaluate(() => window.SpeechRecognition.last.fail('not-allowed')); await A.waitForTimeout(900); a = await st(A); ok(a.mic.includes('bad') && /blocked/.test(a.note), 'blocked microphone: "' + a.note.slice(0, 70) + '"');
  const C = await mk({ width: 1280, height: 720 }); await C.addInitScript(() => { window.SILENT = 1; }); await C.goto(U); await C.waitForTimeout(600); await C.keyboard.press('Enter'); await C.waitForTimeout(600); await C.click('#show').catch(() => {}); await C.waitForTimeout(400);
  let c = await st(C); if (!c.on) { await C.keyboard.press('Space'); } await C.waitForTimeout(10500); c = await st(C); ok(c.tr && c.tr[0] === 'microphone silent', 'a silent microphone is noticed after nine seconds: ' + JSON.stringify(c.tr && c.tr[0])); await C.screenshot({ path: OUT + '/cond-silent-720.png' });
  await C.evaluate(() => { const r = window.SpeechRecognition.last; for (let i = 0; i < 4; i++) r.fail('network'); }); await C.waitForTimeout(900); c = await st(C); ok(c.tr && c.tr[0] === 'speech service silent' && /press r/.test(c.tr[1]), 'speech service down: offers r on the Mac, never starts it unasked (how=' + await C.evaluate(() => LIVE.L.how) + ')');
  // 6. a phone held upright as the ear and the remote
  const P = await mk(null, devices['Pixel 7']); await P.goto(U); await P.waitForTimeout(800); await P.screenshot({ path: OUT + '/cond-phone-start.png' }); await P.tap('#go'); await P.waitForTimeout(600); const pon = await st(P); if (!pon.on) await P.tap('#bar a[data-a="listen"]'); await P.waitForTimeout(700);
  await P.evaluate(() => window.SpeechRecognition.last.hear('and this is the phone listening from my pocket', true)); await P.waitForTimeout(2500); const pp = await st(P); ok(pp.on && pp.st.ear === 'here', 'the phone is the ear: ' + JSON.stringify(pp.st)); await P.screenshot({ path: OUT + '/cond-phone.png' });
  const vis = await P.evaluate(() => ({ panel: getComputedStyle(document.getElementById('panel')).display, bar: getComputedStyle(document.getElementById('bar')).opacity, rows: document.querySelectorAll('#rows .r').length })); ok(vis.panel === 'block' && vis.bar === '1' && vis.rows === 8, 'phone shows status and controls without any key: ' + JSON.stringify(vis));
  // 7. a typed line from a screen that is not the ear is still taken
  const w0 = (await (await fetch(U + 'state')).json()).words_heard; await B.keyboard.press('t'); await B.keyboard.type('make it more formal please'); await B.keyboard.press('Enter'); await B.waitForTimeout(500); const w1 = (await (await fetch(U + 'state')).json()).words_heard; ok(w1 - w0 === 5, 'a typed line from a display is taken (' + (w1 - w0) + ' words)');
  await b.close();
})();
