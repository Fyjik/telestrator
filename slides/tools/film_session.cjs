// node tools/film_session.cjs PORT SESSION.jsonl OUT.mp4 : films a talk that has already been given, from its record, as the room saw it: every stroke at the moment it came.
// The page runs SLOW times slower than life (4) and each frame is put back at its true moment, so the film is smooth on a busy computer and nothing about the live take has to wait for the camera.
// FROM=, TO=: the stretch to film, in the session's own seconds. AUDIO=file: the talk's sound, laid under it from AUDIO_AT= (its second at FROM; 0).
const { chromium } = require('./chromium.cjs'); const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const [PORT, SESSION, OUT] = process.argv.slice(2), K = +(process.env.SLOW || 4), FPS = 30, sleep = ms => new Promise(r => setTimeout(r, ms));
const evs = fs.readFileSync(SESSION, 'utf8').split('\n').filter(Boolean).map(l => JSON.parse(l)).filter(e => e.k === 'op'), FROM = +(process.env.FROM || 0), TO = +(process.env.TO || evs[evs.length - 1].t + 6);
const FF = fs.existsSync('/opt/homebrew/bin/ffmpeg') ? '/opt/homebrew/bin/ffmpeg' : 'ffmpeg';
(async () => {
  const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 })).newPage(), errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.addInitScript(K => { const now = performance.now.bind(performance), D = Date.now, d0 = D(), st = setTimeout, si = setInterval, raf = requestAnimationFrame.bind(window);   /* one slow clock for everything the page does by itself */
    performance.now = () => now() / K; Date.now = () => d0 + (D() - d0) / K; window.setTimeout = (f, ms, ...a) => st(f, (ms || 0) * K, ...a); window.setInterval = (f, ms, ...a) => si(f, (ms || 0) * K, ...a); window.requestAnimationFrame = f => raf(t => f(t / K)); window.WALL = D; }, K);
  const cdp = await p.context().newCDPSession(p); await cdp.send('Animation.enable'); await cdp.send('Animation.setPlaybackRate', { playbackRate: 1 / K });
  await p.goto('http://127.0.0.1:' + PORT + '/?mic=0&go=1&clean=1'); await sleep(1500 * Math.min(K, 3));
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'film-')), frames = []; let n = 0, held = null, t0 = 0; const at = ts => (ts - t0) / K, slot = ts => Math.floor(at(ts) * FPS);
  const save = f => { const fn = path.join(tmp, 'f' + String(n++).padStart(6, '0') + '.jpg'); fs.writeFileSync(fn, f.buf); frames.push({ fn, at: at(f.ts) }); };
  cdp.on('Page.screencastFrame', f => { cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); const fr = { ts: f.metadata.timestamp, buf: Buffer.from(f.data, 'base64') }; if (t0 && held && slot(fr.ts) !== slot(held.ts)) save(held); held = fr; });
  await p.evaluate(ops => { document.getElementById('firstInk').hidden = ops.length > 1; BOARD.reset(); BOARD.quickly(() => ops.forEach(o => BOARD.apply(o))); }, evs.filter(e => e.t < FROM).map(e => e.op));   /* what stood on the board when the stretch begins */
  await sleep(500 * K); await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 }); await sleep(300);
  t0 = await p.evaluate(evs => { const w0 = window.WALL(), t0 = performance.now(); const next = () => { const e = evs.shift(); if (!e) return; setTimeout(() => { if (!['look', 'wait'].includes(e.op.op)) document.getElementById('firstInk').hidden = true; BOARD.apply(e.op); next(); }, Math.max(0, e.at * 1000 - (performance.now() - t0))); }; next();   /* one after another: two of the same moment must not change places */ return w0 / 1000; }, evs.filter(e => e.t >= FROM && e.t <= TO).map(e => ({ at: e.t - FROM, op: e.op })));
  await sleep((TO - FROM) * K * 1000 + 300); await cdp.send('Page.stopScreencast').catch(() => {}); await sleep(200); await b.close(); if (held) save(held);
  const seq = path.join(tmp, 'seq'); fs.mkdirSync(seq); let j = 0; const N = Math.round((TO - FROM) * FPS); for (let k = 0; k < N; k++) { while (j + 1 < frames.length && frames[j + 1].at <= k / FPS) j++; fs.symlinkSync(frames[j].fn, path.join(seq, 's' + String(k).padStart(6, '0') + '.jpg')); }
  const sound = process.env.AUDIO ? ['-ss', process.env.AUDIO_AT || '0', '-i', process.env.AUDIO] : [];
  execFileSync(FF, ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(seq, 's%06d.jpg'), ...sound, '-t', String(TO - FROM), '-map', '0:v', ...(sound.length ? ['-map', '1:a', '-c:a', 'aac', '-b:a', '160k'] : []), '-vf', 'scale=1920:1080:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-color_range', 'tv', '-movflags', '+faststart', OUT]);
  let still = 0; for (let k = 1; k < frames.length; k++) still = Math.max(still, frames[k].at - frames[k - 1].at);
  console.log(`${OUT}: ${(TO - FROM).toFixed(0)} s, ${frames.length} pictures (${(frames.length / (TO - FROM)).toFixed(1)} a second); ${errs.length ? 'page errors: ' + errs.slice(0, 3).join(' | ') : 'no page errors'}`);
  fs.rmSync(tmp, { recursive: true, force: true });
})();
