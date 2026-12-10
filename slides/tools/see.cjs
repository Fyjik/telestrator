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
    /* For the hand only, never shown in the room: under the picture, a strip in the board's own look with the last things heard, oldest faint and the newest in full ink,
       so one look gives the board and the talk together. Settled phrases only (the half-heard line is the reply's `unfinished`). SEE_WORDS=0 leaves it off. */
    if (process.env.SEE_WORDS !== '0') { try {
      const w = await (await fetch('http://127.0.0.1:' + PORT + '/words?after=0&wait=0', { signal: AbortSignal.timeout(1500) })).json();
      const ph = (w.phrases || []).slice(-6), last = ph.length ? ph[ph.length - 1].t : 0, keep = []; let n = 0;
      for (let k = ph.length - 1; k >= 0 && n < 55; k--) { const ws = ph[k].text.split(/\s+/).filter(Boolean); keep.unshift({ text: ws.slice(-(55 - n)).join(' '), ago: Math.round(last - ph[k].t) }); n += ws.length; }
      if (keep.length) {
        const look = await p.evaluate(() => { const c = getComputedStyle(document.body), v = k => c.getPropertyValue(k).trim(); return { bg: v('--bg'), bg2: v('--bg2'), ink: v('--ink'), soft: v('--soft'), faint: v('--faint'), hand: v('--hand') || "'Coming Soon', cursive" }; }).catch(() => ({}));
        await p.setViewportSize({ width: 1280, height: 96 });
        await p.setContent('<base href="http://127.0.0.1:' + PORT + '/"><style>@font-face{font-family:"Coming Soon";src:url(fonts/coming-soon-400.woff2)}@font-face{font-family:"Handlee";src:url(fonts/handlee-400.woff2)}@font-face{font-family:"Architects Daughter";src:url(fonts/architects-daughter-400.woff2)}'
          + 'body{margin:0;height:96px;box-sizing:border-box;display:flex;align-items:center;gap:22px;padding:0 26px;background:' + (look.bg2 || '#2a2a2a') + ';border-top:2px dashed ' + (look.faint || '#777') + ';font-family:' + (look.hand || 'cursive') + '}'
          + '#k{flex:none;width:118px;color:' + (look.soft || '#aaa') + ';font-size:19px;line-height:1.15}#k small{display:block;font-size:13px;color:' + (look.faint || '#888') + '}'
          + '#w{flex:1;min-width:0;max-height:84px;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;font-size:20px;line-height:1.3}#w div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;direction:rtl;text-align:left}#w div span{direction:ltr;unicode-bidi:bidi-override}'
          + '#w .o{color:' + (look.faint || '#888') + '}#w .n{color:' + (look.ink || '#eee') + ';font-size:22px}#w i{font-style:normal;font-size:13px;color:' + (look.faint || '#888') + ';margin-left:10px}</style><div id="k">heard last<small>only you see this</small></div><div id="w"></div>');
        await p.evaluate(rows => { const w = document.getElementById('w'); rows.forEach((r, i) => { const d = document.createElement('div'); d.className = i === rows.length - 1 ? 'n' : 'o'; const s = document.createElement('span'); s.textContent = r.text; d.appendChild(s); if (r.ago > 0) { const t = document.createElement('i'); t.textContent = r.ago + ' s earlier'; s.appendChild(t); } w.appendChild(d); }); }, keep.slice(-3));
        await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(150);
        const strip = f.replace(/\.jpg$/, '-words.jpg'), both = f.replace(/\.jpg$/, '-both.jpg'); await p.screenshot({ path: strip, type: 'jpeg', quality: 85 });
        require('child_process').execFileSync(fs.existsSync('/opt/homebrew/bin/ffmpeg') ? '/opt/homebrew/bin/ffmpeg' : 'ffmpeg', ['-loglevel', 'error', '-y', '-i', f, '-i', strip, '-filter_complex', 'vstack=2', both]); fs.renameSync(both, f); fs.unlinkSync(strip); }
    } catch (e) {} }
    console.log(f); } finally { await b.close(); }
})();
