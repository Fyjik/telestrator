// node tools/record.cjs PORT OUT.mp4 : records the board on PORT as a viewer (not the ear) at 1920x1080, in real time, from t=0 of a talk until the talk is stopped.
// Frames come from Chrome's own screencast, each stamped with the wall-clock moment it was drawn, and are laid end to end at those moments (30 fps out, each picture the newest drawn by its moment), so the video keeps to the clock.
// T0FILE=path: the file where tools/timed.py writes the instant of t=0 (waited for; frames before it are dropped). CAPTION=1 (or a line of text) adds a small quiet line for the last second.
// MAXSECS (1200) bounds the recording; CLOCK=1 shows the wall clock in a corner (for checking sync); KEEP=1 keeps the frames. Prints the video's length against the clock's.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const PORT = +(process.argv[2] || 8830), OUT = path.resolve(process.argv[3] || 'board.mp4'), T0FILE = process.env.T0FILE || '', MAX = +(process.env.MAXSECS || 1200), FPS = 30;
const CAP = process.env.CAPTION ? (process.env.CAPTION === '1' ? 'drawn live by Telestrator Slides as these words were spoken' : process.env.CAPTION) : '';
const FF = fs.existsSync('/opt/homebrew/bin/ffmpeg') ? '/opt/homebrew/bin/ffmpeg' : 'ffmpeg', sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await chromium.launch(), p = await (await b.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 })).newPage();
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://127.0.0.1:' + PORT + '/?mic=0&go=1&clean=1' + (process.env.CAP ? '&cap=1' : '') + (process.env.LOOK ? '&look=' + process.env.LOOK : '')); await sleep(1500);
  if (process.env.CLOCK) await p.evaluate(() => { const d = document.createElement('div'); d.style.cssText = 'position:fixed;left:12px;top:8px;z-index:99999;font:bold 44px monospace;color:#ff0;background:#000a;padding:2px 8px'; document.body.appendChild(d); const f = () => { d.textContent = (Date.now() / 1000 % 1000).toFixed(2); requestAnimationFrame(f); }; f(); });
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'rec-')), frames = []; let t0 = 0, held = null, n = 0;
  const cdp = await p.context().newCDPSession(p);
  const save = f => { const fn = path.join(tmp, 'f' + String(n++).padStart(6, '0') + '.jpg'); fs.writeFileSync(fn, f.buf); frames.push({ fn, ts: f.ts }); }, slot = ts => Math.floor((ts - t0) * FPS);
  cdp.on('Page.screencastFrame', f => { cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {}); const fr = { ts: f.metadata.timestamp, buf: Buffer.from(f.data, 'base64') };
    /* only the newest frame in each thirtieth of a second can be shown, so only that one is kept; before t=0, only the newest of all */
    if (t0 && held && slot(fr.ts) !== slot(held.ts)) save(held); held = fr; });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
  const began = Date.now() / 1000; let stopped = false;
  while (!stopped && Date.now() / 1000 - began < MAX) { await sleep(500);
    if (!t0 && T0FILE && fs.existsSync(T0FILE)) { const v = parseFloat(fs.readFileSync(T0FILE, 'utf8')); if (v > 0) { t0 = v; console.log('recording from t=0 at ' + t0.toFixed(3)); } }
    if (!T0FILE && !t0) t0 = Date.now() / 1000;
    if (t0) try { stopped = !!(await (await fetch('http://127.0.0.1:' + PORT + '/state')).json()).stopped; } catch (e) {} }
  if (CAP) { await p.evaluate(c => { const d = document.createElement('div'); d.textContent = c; d.style.cssText = 'position:fixed;right:64px;bottom:20px;z-index:99999;font:22px "Coming Soon",cursive;color:currentColor;opacity:0;transition:opacity .3s;letter-spacing:.02em'; document.body.appendChild(d); requestAnimationFrame(() => { d.style.opacity = '.5'; }); }, CAP); await sleep(1300); }
  else await sleep(300);
  const end = Date.now() / 1000; await cdp.send('Page.stopScreencast').catch(() => {}); await sleep(300); await b.close();
  if (!t0) { console.log('NOTHING RECORDED (no t=0 seen)'); process.exit(1); }
  if (held) save(held);
  /* one picture for every thirtieth of a second from t=0 to the end: the newest frame drawn by then (so the video's clock is the wall clock) */
  const seq = path.join(tmp, 'seq'); fs.mkdirSync(seq); const K = Math.round((end - t0) * FPS); let j = 0;
  for (let k = 0; k < K; k++) { const tk = t0 + k / FPS; while (j + 1 < frames.length && frames[j + 1].ts <= tk) j++; fs.symlinkSync(frames[j].fn, path.join(seq, 's' + String(k).padStart(6, '0') + '.jpg')); }
  execFileSync(FF, ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(seq, 's%06d.jpg'), '-vf', 'scale=1920:1080:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-movflags', '+faststart', OUT]);
  const keep = frames.filter(f => f.ts >= t0), span = Math.max(1, end - t0);
  const dur = +execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', OUT]).toString(), want = end - t0;
  console.log(`video ${dur.toFixed(2)} s against ${want.toFixed(2)} s of clock (off by ${(dur - want).toFixed(2)} s); ${keep.length} distinct frames kept, ${(keep.length / span).toFixed(1)} a second on average; ${errs.length ? 'page errors: ' + errs.slice(0, 3).join(' | ') : 'no page errors'}`);
  console.log(OUT);
  if (!process.env.KEEP) fs.rmSync(tmp, { recursive: true, force: true }); else console.log('frames kept in ' + tmp);
})();
