// node tools/barge.cjs -> a spoken question played into the page's real microphone path while the page's own voice is "playing": the ear hears him over it, the voice steps
// down and comes back, and the look says he spoke over the voice. The words are the Mac's own voice, made into a file (three seconds of quiet, then speech); the server's side is stood in for.
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const { suite, launch, ok, errs, origin } = require('./harness.cjs');
suite(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'barge-')), wav = path.join(tmp, 'question.wav'); execFileSync('say', ['-v', 'Samantha', '-o', wav, '--data-format=LEI16@48000', '[[slnc 3000]] What is that tall tower over there, and who built it?']);
  const run = async voice => { const b = await launch('--use-file-for-fake-audio-capture=' + wav + '%noloop');
    try { const p = await b.newPage({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }), posts = [], talk = []; let t0 = 0, seq = 0;
      p.on('pageerror', e => errs.push(String(e.stack || e)));
      await p.exposeFunction('micOpened', () => { t0 = Date.now(); });
      await p.addInitScript(() => { const g = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); navigator.mediaDevices.getUserMedia = async c => { const s = await g(c); if (c && c.audio && !window.__mic) { window.__mic = 1; window.micOpened(); } return s; }; });
      const at = () => +((Date.now() - t0) / 1000).toFixed(2);
      await p.route('**/look/said', async r => { const d = JSON.parse(r.request().postData() || '{}'); posts.push({ t: at(), said: { drop: d.drop, over: d.asked_while_you_spoke, spoke_s: d.spoke_s, quiet_s: d.quiet_s, audio: (d.audio || []).length } }); await r.fulfill({ contentType: 'application/json', body: JSON.stringify({ look: d.look, stt: 'native' }) }); });
      await p.route('**/look', async r => { let d = {}; try { d = JSON.parse(r.request().postData() || '{}'); } catch (e) {} if (d.why === 'hearing') { posts.push({ t: at(), hearing: { while: d.while } }); return r.fulfill({ contentType: 'application/json', body: JSON.stringify({ look: 'b-' + (++seq), watching: true }) }); } return r.continue(); });
      await p.route('**/talk', async r => { talk.push(at()); await r.fulfill({ contentType: 'application/json', body: '{}' }); });
      await p.goto(origin + '/?test=1&hf=1&mic=1&beds=0&company=0'); await p.click('#goWin'); await p.waitForTimeout(1200);
      if (voice) await p.evaluate(() => { const el = new Audio(); T.S.voiceEl = el; T.S.voiceUntil = performance.now() + 20000; });
      const vol = []; for (let i = 0; i < 40; i++) { await p.waitForTimeout(250); vol.push(await p.evaluate(() => T.S.voiceEl ? T.S.voiceEl.volume : null)); }
      const down = vol.findIndex(v => v !== null && v < .5), up = down < 0 ? -1 : vol.findIndex((v, i) => i > down && v > .9);
      return { posts, talk, stepped_down_at: down < 0 ? null : +(1.2 + (down + 1) * .25).toFixed(2), back_up_at: up < 0 ? null : +(1.2 + (up + 1) * .25).toFixed(2), direct: await p.evaluate(() => T.S.hearsDirect) };
    } finally { await b.close(); } };
  { const r = await run(true), h = r.posts.find(q => q.hearing), s = r.posts.find(q => q.said); console.log(JSON.stringify(r));
    ok('over the voice: he is heard, and the look says he spoke over it', !!h && h.hearing.while === 'speaking', h);
    ok('the voice steps down while he speaks', r.stepped_down_at !== null && r.stepped_down_at < 4.6, r.stepped_down_at);
    ok('his words complete the look, marked as said over the voice', !!s && s.said.over === true && s.said.audio > 0 && !s.said.drop, s);
    ok('the voice comes back up when he stops', r.back_up_at !== null, r.back_up_at);
    ok('once the agent hears directly nothing more goes to be written down', r.direct === true && !r.talk.some(t => s && t > s.t + .2), r.talk);
    }
  { const r = await run(false), h = r.posts.find(q => q.hearing), s = r.posts.find(q => q.said); console.log(JSON.stringify(r)); ok('no voice playing: an ordinary question, not marked', !!h && h.hearing.while !== 'speaking' && !!s && !s.said.over, { h, s }); }
  fs.rmSync(tmp, { recursive: true });
});
