// node tools/see.cjs [name] -> a picture of the board as the room sees it right now (every stroke finished), saved as shots/see-NAME.jpg; prints the path.
// For the hands at the board: draw, then look, then fix what came out wrong. It opens its own quiet copy of the page; nothing on the real one changes.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), fs = require('fs');
(async () => {
  const name = (process.argv[2] || 'now').replace(/[^\w-]/g, ''), out = path.join(__dirname, '..', 'shots'); fs.mkdirSync(out, { recursive: true });
  let PORT = +process.env.SLIDES_PORT || 0;   /* unless told, the board this hand is at: whichever slides server has a hand of this name (8830 is the live one; rehearsals run beside it) */
  for (let q = 8830; !PORT && q <= 8839; q++) { try { const st = await (await fetch('http://127.0.0.1:' + q + '/state', { signal: AbortSignal.timeout(800) })).json(); if (st.agents && name in st.agents) PORT = q; } catch (e) {} }
  PORT = PORT || 8830;
  const b = await chromium.launch(); try { const p = await (await b.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 })).newPage();
    await p.goto('http://127.0.0.1:' + PORT + '/?mic=0&go=1&see=1&cap=0' + (process.env.LOOK ? '&look=' + process.env.LOOK : '')); await p.waitForFunction(() => window.LIVE && LIVE.L.sid, null, { timeout: 8000 }).catch(() => {}); await p.waitForTimeout(900);
    /* things stand where they stand on the real page (which reports its positions to the server), not where a fresh replay would happen to settle them */
    try { const st = await (await fetch('http://127.0.0.1:' + PORT + '/state')).json(); if (st.boxes) { await p.evaluate(bx => BOARD.place(bx), st.boxes); await p.waitForTimeout(250); } } catch (e) {}
    const f = path.join(out, 'see-' + name + '.jpg'); await p.screenshot({ path: f, type: 'jpeg', quality: 82 });
    /* for the hand only, never shown in the room: a strip under the picture with the last words heard, so one look gives the board and the talk together (SEE_WORDS=0 leaves it off) */
    if (process.env.SEE_WORDS !== '0') { try { const w = await (await fetch('http://127.0.0.1:' + PORT + '/words?after=0&wait=0', { signal: AbortSignal.timeout(1500) })).json(); const words = (w.phrases || []).map(x => x.text).join(' ').split(/\s+/).filter(Boolean).slice(-45).join(' ');
      if (words) { await p.setViewportSize({ width: 1280, height: 64 }); await p.setContent('<body style="margin:0;background:#2b2b2b;color:#ddd;font:19px/1.35 Helvetica,Arial,sans-serif;padding:8px 14px;height:64px;box-sizing:border-box;overflow:hidden"><b style="color:#9cf">heard last (only you see this):</b> <span></span></body>'); await p.evaluate(t => { document.querySelector('span').textContent = '\u2026' + t; }, words);
        const strip = f.replace(/\.jpg$/, '-words.jpg'); await p.screenshot({ path: strip, type: 'jpeg', quality: 82 }); const both = f.replace(/\.jpg$/, '-both.jpg');
        require('child_process').execFileSync(fs.existsSync('/opt/homebrew/bin/ffmpeg') ? '/opt/homebrew/bin/ffmpeg' : 'ffmpeg', ['-loglevel', 'error', '-y', '-i', f, '-i', strip, '-filter_complex', 'vstack=2', both]); fs.renameSync(both, f); fs.unlinkSync(strip); } } catch (e) {} }
    console.log(f); } finally { await b.close(); }
})();
