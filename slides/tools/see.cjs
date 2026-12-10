// node tools/see.cjs [name] -> a picture of the board as the room sees it right now (every stroke finished), saved as shots/see-NAME.jpg; prints the path.
// For the hands at the board: draw, then look, then fix what came out wrong. It opens its own quiet copy of the page; nothing on the real one changes.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), fs = require('fs');
(async () => {
  const name = (process.argv[2] || 'now').replace(/[^\w-]/g, ''), out = path.join(__dirname, '..', 'shots'); fs.mkdirSync(out, { recursive: true });
  let PORT = +process.env.SLIDES_PORT || 0;   /* unless told, the board this hand is at: whichever slides server has a hand of this name (8830 is the live one; rehearsals run beside it) */
  for (let q = 8830; !PORT && q <= 8839; q++) { try { const st = await (await fetch('http://127.0.0.1:' + q + '/state', { signal: AbortSignal.timeout(800) })).json(); if (st.agents && name in st.agents) PORT = q; } catch (e) {} }
  PORT = PORT || 8830;
  /* the eye (tools/eye.cjs, kept open by the server) answers in a fraction of a second; a fresh browser is the slow way, used when the eye is not up */
  if (process.env.SEE_EYE !== '0') { try { const r = await (await fetch('http://127.0.0.1:' + (PORT + 100) + '/shot?name=' + name + (process.env.SEE_WORDS === '0' ? '&words=0' : ''), { signal: AbortSignal.timeout(6000) })).json(); if (r.path && fs.existsSync(r.path)) { console.log(r.path); return; } } catch (e) {} }
  const b = await chromium.launch(); try { const p = await (await b.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 })).newPage();
    await p.goto('http://127.0.0.1:' + PORT + '/?mic=0&go=1&see=1&cap=0' + (process.env.LOOK ? '&look=' + process.env.LOOK : '')); await p.waitForFunction(() => window.LIVE && LIVE.L.sid, null, { timeout: 8000 }).catch(() => {}); await p.waitForTimeout(900);
    /* things stand where they stand on the real page (which reports its positions to the server), not where a fresh replay would happen to settle them */
    try { const st = await (await fetch('http://127.0.0.1:' + PORT + '/state')).json(); if (st.boxes) { await p.evaluate(bx => BOARD.place(bx), st.boxes); await p.waitForTimeout(250); } } catch (e) {}
    const f = path.join(out, 'see-' + name + '.jpg'); await p.screenshot({ path: f, type: 'jpeg', quality: 82 });
    /* For the hand only, never shown in the room: under the picture, a panel in the board's own look with the last minute or so of talk as running text, up to three lines,
       older words faint, the newest settled phrase in full ink, and the half-heard sentence after it with a caret where the talk had got to when the picture was taken.
       The same design as the page's own line of heard words when someone turns that on. SEE_WORDS=0 leaves it off. */
    if (process.env.SEE_WORDS !== '0') { try {
      const w = await (await fetch('http://127.0.0.1:' + PORT + '/words?after=0&wait=0', { signal: AbortSignal.timeout(1500) })).json();
      const ph = (w.phrases || []).slice(-12), un = (w.unfinished || '').trim(), rows = []; let n = un ? un.split(/\s+/).length : 0;
      for (let k = ph.length - 1; k >= 0 && n < 62; k--) { const ws = ph[k].text.split(/\s+/).filter(Boolean); rows.unshift(ws.slice(-(62 - n)).join(' ')); n += ws.length; }
      if (rows.length || un) {
        const look = await p.evaluate(() => { const c = getComputedStyle(document.body), v = k => c.getPropertyValue(k).trim(); return { bg2: v('--bg2'), ink: v('--ink'), soft: v('--soft'), faint: v('--faint'), hand: v('--hand') }; }).catch(() => ({}));
        const ink = look.ink || '#eee', soft = look.soft || '#aaa', faint = look.faint || '#888';
        await p.setViewportSize({ width: 1280, height: 128 });
        await p.setContent('<base href="http://127.0.0.1:' + PORT + '/"><style>@font-face{font-family:"Coming Soon";src:url(fonts/coming-soon-400.woff2)}@font-face{font-family:"Handlee";src:url(fonts/handlee-400.woff2)}@font-face{font-family:"Architects Daughter";src:url(fonts/architects-daughter-400.woff2)}'
          + 'body{margin:0;height:128px;box-sizing:border-box;display:flex;align-items:stretch;gap:24px;padding:12px 28px 12px 26px;background:' + (look.bg2 || '#2a2a2a') + ';border-top:2px dashed ' + faint + ';font-family:' + (look.hand || "'Coming Soon', cursive") + '}'
          + '#k{flex:none;width:112px;align-self:center;color:' + soft + ';font-size:18px;line-height:1.2}#k small{display:block;margin-top:4px;font-size:12.5px;color:' + faint + '}'
          + '#w{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:flex-end;overflow:hidden}#t{font-size:19.5px;line-height:1.36}'
          + '#t .o0{color:' + faint + ';opacity:.7}#t .o1{color:' + faint + '}#t .o2{color:' + soft + '}#t .n{color:' + ink + '}#t .u{color:' + soft + ';font-style:italic}#t .c{color:' + ink + ';font-weight:bold;margin-left:2px}</style>'
          + '<div id="k">heard lately<small>only you see this · newest at the end</small></div><div id="w"><div id="t"></div></div>');
        await p.evaluate(([rows, un]) => { const t = document.getElementById('t'), L = rows.length; rows.forEach((r, i) => { const s = document.createElement('span'); s.className = i === L - 1 ? 'n' : 'o' + Math.max(0, 2 - (L - 2 - i)); s.textContent = r + ' '; t.appendChild(s); });
          if (un) { const s = document.createElement('span'); s.className = 'u'; s.textContent = un; t.appendChild(s); } const c = document.createElement('span'); c.className = 'c'; c.textContent = '▏'; t.appendChild(c); }, [rows, un]);
        await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(150);
        const strip = f.replace(/\.jpg$/, '-words.jpg'), both = f.replace(/\.jpg$/, '-both.jpg'); await p.screenshot({ path: strip, type: 'jpeg', quality: 85 });
        require('child_process').execFileSync(fs.existsSync('/opt/homebrew/bin/ffmpeg') ? '/opt/homebrew/bin/ffmpeg' : 'ffmpeg', ['-loglevel', 'error', '-y', '-i', f, '-i', strip, '-filter_complex', 'vstack=2', both]); fs.renameSync(both, f); fs.unlinkSync(strip); }
    } catch (e) {} }
    console.log(f); } finally { await b.close(); }
})();
