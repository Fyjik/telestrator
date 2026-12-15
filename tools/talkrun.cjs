// node tools/talkrun.cjs SCRIPT.json OUTDIR -> a whole spoken exchange with the real page and whatever watcher is at its post, timed from one clock and filmed.
// The script is a list of turns: {"say": "words" | "wav": "file.wav", "when": "start+3" | "voice+1.5" | "ink+2" | "quiet+2" | "after+4"}
//   start+N  N seconds after the page starts          voice+N  N seconds into the next line of its voice (an interruption)
//   ink+N    N seconds after the next thing is drawn  quiet+N  N seconds after voice and drawing have both stopped     after+N  N seconds after the turn before
// His voice is played into the page's own microphone path (getUserMedia hands the page a stream fed from sound files), so the ear, the recorder and the upload are the real ones.
// Live sound is the default with a capable watcher. Use TELE_QUERY="&hf=1&beds=0&stream=0" to compare pause-only delivery.
// TELE_WALK=1 drives an emulated headset during the first spoken request.
// It simulates movement, not the view, which still comes from TELE_CAM.
// TELE_WORDS=1 also simulates browser recognition from the script, in time with its speech. By default only the audio goes in.
// Prints one line per moment and writes OUTDIR/timeline.json, frames at four a second, and OUTDIR/run.mp4 if ffmpeg is about.
const { chromium } = require('playwright'); const path = require('path'), fs = require('fs'), { execFileSync } = require('child_process');
const dir = (process.env.TELE_DIR || path.join(__dirname, '..')), PORT = +(process.env.PORT || 8822), cam = process.env.TELE_CAM || path.join(dir, 'test/cam.y4m');
const script = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), out = process.argv[3] || path.join(dir, 'shots', 'talkrun'); fs.mkdirSync(path.join(out, 'f'), { recursive: true });
const FF = process.env.FFMPEG || 'ffmpeg', Q = process.env.TELE_QUERY || '&hf=1&beds=0';
for (const [i, t] of script.entries()) if (!t.wav) { t.wav = path.join(out, 'say-' + i + '.wav'); execFileSync('say', ['-v', process.env.SAY_VOICE || 'Samantha', '-o', t.wav, '--data-format=LEI16@22050', ...(t.rate ? ['-r', String(t.rate)] : []), t.say]); }
const WORDS = process.env.TELE_WORDS === '1' || /stream=1/.test(process.env.TELE_QUERY || '');
(async () => { const b = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + cam, '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio', '--autoplay-policy=no-user-gesture-required'] });
  const T0 = Date.now(), at = () => +((Date.now() - T0) / 1000).toFixed(2), line = [], say = (what, x) => { const e = { t: at(), what, ...(x || {}) }; line.push(e); console.log(String(e.t.toFixed(2)).padStart(7) + '  ' + what + (x ? '  ' + JSON.stringify(x) : '')); };
  try { const p = await b.newPage({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }); p.on('pageerror', e => say('PAGE ERROR', { err: String(e).slice(0, 200) }));
    await p.addInitScript(() => { /* the page's microphone is a stream this test feeds */ const g = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); let ac, dest;
      navigator.mediaDevices.getUserMedia = async c => { const s = await g(c && c.video ? { video: c.video } : { video: true }); if (c && c.audio) { ac = ac || new AudioContext(); dest = dest || ac.createMediaStreamDestination(); const o = ac.createOscillator(), z = ac.createGain(); z.gain.value = .0004; o.connect(z).connect(dest); o.start(); /* a room is never digitally silent */ if (!(c && c.video)) return dest.stream; dest.stream.getAudioTracks().forEach(t => s.addTrack(t)); } return s; };
      window.__speak = async b64 => { const raw = Uint8Array.from(atob(b64), ch => ch.charCodeAt(0)), buf = await ac.decodeAudioData(raw.buffer), n = ac.createBufferSource(); n.buffer = buf; n.connect(dest); n.start(); return buf.duration; }; });
    p.on('request', r => { const u = new URL(r.url()); if (u.pathname === '/look' || u.pathname === '/look/said') { let d = {}; try { d = JSON.parse(r.postData() || '{}'); } catch (e) {} if (u.pathname === '/look' && ['hearing','view'].includes(d.why)) say('view', { why: d.why, while: d.while, motion:d.motion, speed:d.travel_mps, change:d.view_change }); else if (u.pathname === '/look/said') say(d.drop ? 'let go' : d.audio ? 'question audio sent' : d.so_far ? 'words so far' : 'final words sent', { look: d.look, over: d.asked_while_you_spoke, spoke_s: d.spoke_s }); } else if (u.pathname === '/talk') say('sent to be written down (/talk)'); });
    p.on('response', async r => { const u = new URL(r.url()); try { if (u.pathname === '/feed') { const j = await r.json(); for (const c of j.cmds || []) if (c.look && !c.type) say('a piece arrived', { look: c.look, seq: c.seq, say: (c.say || (c.steps || []).map(s => s.say).filter(Boolean).join(' / ') || '').slice(0, 90) || undefined, items: (c.items || []).length + (c.steps || []).reduce((n, s) => n + (s.items || []).length, 0) || undefined, more: c.more, wait: c.wait, skip: c.skip, clear: c.clear }); } else if (u.pathname === '/look/said') { const j = await r.json(); if (j.ignored) say('not for it'); } } catch (e) {} });
    const walk = process.env.TELE_WALK === '1';
    if (walk) {
      const pathToIwer = process.env.IWER || path.join(path.dirname(require.resolve('iwer')), '..', 'build', 'iwer.min.js');
      await p.addInitScript(fs.readFileSync(pathToIwer, 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);');
    }
    await p.goto('http://127.0.0.1:' + PORT + '/?test=1&mic=1&company=0' + Q + (WORDS && !/[?&]stream=/.test(Q) ? '&stream=1' : '')); await p.click(walk ? '#goSkip' : '#goWin');
    if (walk) await p.waitForFunction(()=>window.T && T.S.mode==='xr' && T.S.started);
    say('page started');
    const st = () => p.evaluate(() => { const S = T.S, now = performance.now(); return { voice: now < (S.voiceUntil || 0), vol: S.voiceEl ? S.voiceEl.volume : 1, ink: (S.groups || []).filter(G => G.born >= 0 && !G.retired && G.items.some(b => b.obj.visible && !b.gone)).length, wait: !!S.waitingFor, held: !!S.heldEl }; });
    let prev = { voice: false, ink: 0, vol: 1, held: false }, voiceAt = 0, inkAt = 0, quietAt = at(), frame = 0, stop = false, lastTurnAt = 0;
    const watch = (async () => { while (!stop) { let s; try { s = await st(); } catch (e) { break; } const t = at();
        if (s.voice && !prev.voice) { voiceAt = t; say('its voice begins'); } if (!s.voice && prev.voice) say('its voice ends'); if (s.held && !prev.held) say('its line is held'); if (!s.held && prev.held) say('its line is no longer held'); if (s.vol < .5 && prev.vol >= .5) say('its voice steps down'); if (s.vol >= .5 && prev.vol < .5) say('its voice comes back up');
        if (s.ink > prev.ink) { inkAt = t; say('something is drawn', { showing: s.ink }); } if (s.ink < prev.ink) say('something is cleared', { showing: s.ink }); if (s.voice || s.ink !== prev.ink || s.wait) quietAt = t; prev = s;
        if (t * 4 >= frame) { await p.screenshot({ path: path.join(out, 'f', String(frame++).padStart(5, '0') + '.jpg'), type: 'jpeg', quality: 70 }).catch(() => {}); } await p.waitForTimeout(60).catch(() => { stop = true; }); } })();
    let lastSpeechStart = 0;
    for (const [i, t] of script.entries()) { const m = /^(start|voice|ink|quiet|after)\+([\d.]+)$/.exec(t.when || 'quiet+2'), kind = m ? m[1] : 'quiet', n = m ? +m[2] : 2, armed = at(), cap = armed + (t.cap || 90);
      for (;;) { const now = at(); if (kind === 'start' && now >= n) break; if (kind === 'after' && now >= lastTurnAt + n) break; if (kind === 'voice' && voiceAt > armed && prev.voice && now >= voiceAt + n) break; if (kind === 'ink' && inkAt > lastSpeechStart && now >= inkAt + n) break; if (kind === 'quiet' && !prev.voice && !prev.wait && now >= quietAt + n && now >= armed + n) break; if (now > cap) { say('gave up waiting to speak', { turn: i, when: t.when }); break; } await p.waitForTimeout(50); }
      if (walk && !i) await p.evaluate(() => {
        const start=performance.now();
        const frame=()=>{
          const t=(performance.now()-start)/1000;
          const z=Math.min(4.2,Math.max(0,t-.6));
          const yaw=Math.PI/3 * Math.min(1,Math.max(0,(t-5)/1.4));
          XD.position.set(0,1.5+.012*Math.sin(10*z),-z);
          XD.quaternion.set(0,Math.sin(yaw/2),0,Math.cos(yaw/2));
          if(t<7) requestAnimationFrame(frame);
        };
        frame();
      });
      lastSpeechStart = at();
      const d = await p.evaluate(b64 => window.__speak(b64), fs.readFileSync(t.wav).toString('base64')); say('HE SPEAKS', { turn: i, words: t.say || path.basename(t.wav), secs: +d.toFixed(2), when: t.when }); lastTurnAt = at() + d; if (WORDS && t.say) { const w = t.say.split(/\s+/); w.forEach((_, k) => setTimeout(() => p.evaluate(a => T.hfWords(a[0], a[1]), [w.slice(0, k + 1).join(' '), false]).catch(() => {}), (d * (k + 1) / w.length + .45) * 1000)); setTimeout(() => p.evaluate(a => T.hfWords(a, true), t.say).catch(() => {}), (d + .9) * 1000); } await p.waitForTimeout(d * 1000); say('he stops'); }
    const tail = +(process.env.TAIL || 40), end = at() + tail; while (at() < end && (at() < lastTurnAt + 8 || prev.voice || prev.wait || at() < quietAt + 6)) await p.waitForTimeout(200);
    stop = true; await watch; say('end'); fs.writeFileSync(path.join(out, 'timeline.json'), JSON.stringify(line, null, 1));
    try { execFileSync(FF, ['-y', '-loglevel', 'error', '-framerate', '4', '-i', path.join(out, 'f', '%05d.jpg'), '-pix_fmt', 'yuv420p', '-vf', 'scale=1280:-2', path.join(out, 'run.mp4')]); console.log('film: ' + path.join(out, 'run.mp4')); } catch (e) { console.log('no film (ffmpeg): frames are in ' + path.join(out, 'f')); }
  } finally { await b.close(); } })().catch(e => { console.error(e); process.exitCode = 1; });
