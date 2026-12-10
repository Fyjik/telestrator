// node tools/eye.cjs [BOARD_PORT] : a quiet copy of the board kept open, so a picture of it is a snapshot (a fraction of a second) rather than a browser started and the
// whole board replayed (about 2 s). It listens on 127.0.0.1 at BOARD_PORT+100: GET /shot?name=NAME saves shots/see-NAME.jpg (the board as the room sees it now, with the
// panel of recent talk under it unless &words=0) and answers {"path": ...}. The server starts it on first need and it ends with the server; tools/see.cjs uses it when
// it is there and falls back to a fresh browser when it is not. Its page is opened with see=1, so the server does not count it as a screen.
const { chromium } = require('/Users/hemanthasirvatham/Claude/middle-aged-earth/node_modules/playwright'); const path = require('path'), fs = require('fs'), http = require('http');
const PORT = +(process.argv[2] || process.env.SLIDES_PORT || 8830), OUT = path.join(__dirname, '..', 'shots'), BASE = 'http://127.0.0.1:' + PORT;
fs.mkdirSync(OUT, { recursive: true });
let board, panel, busy = Promise.resolve(), sid = null;
const panelHTML = '<base href="' + BASE + '/"><style>@font-face{font-family:"Coming Soon";src:url(fonts/coming-soon-400.woff2)}@font-face{font-family:"Handlee";src:url(fonts/handlee-400.woff2)}@font-face{font-family:"Architects Daughter";src:url(fonts/architects-daughter-400.woff2)}@font-face{font-family:"Gaegu";src:url(fonts/gaegu-700.woff2)}@font-face{font-family:"Lora";src:url(fonts/Lora-Variable.ttf)}'
  + 'body{margin:0;width:1280px}#b{display:block;width:1280px;height:720px}#p{height:128px;box-sizing:border-box;display:flex;align-items:stretch;gap:24px;padding:12px 28px 12px 26px;border-top:2px dashed var(--faint);background:var(--bg2);font-family:var(--hand)}'
  + '#k{flex:none;width:112px;align-self:center;color:var(--soft);font-size:18px;line-height:1.2}#k small{display:block;margin-top:4px;font-size:12.5px;color:var(--faint)}'
  + '#w{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:flex-end;overflow:hidden}#t{font-size:19.5px;line-height:1.36}'
  + '#t .o0{color:var(--faint);opacity:.7}#t .o1{color:var(--faint)}#t .o2{color:var(--soft)}#t .n{color:var(--ink)}#t .u{color:var(--soft);font-style:italic}#t .c{color:var(--ink);font-weight:bold;margin-left:2px}</style>'
  + '<img id="b"><div id="p"><div id="k">heard lately<small>only you see this · newest at the end</small></div><div id="w"><div id="t"></div></div></div>';

async function open() {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  board = await ctx.newPage(); panel = await (await b.newContext({ viewport: { width: 1280, height: 848 }, deviceScaleFactor: 1 })).newPage();
  await board.goto(BASE + '/?mic=0&go=1&see=1&cap=0'); await board.waitForFunction(() => window.LIVE && LIVE.L.sid, null, { timeout: 15000 }).catch(() => {});
  await panel.goto(BASE + '/state').catch(() => {});   /* the panel lives on the board's own origin, so its handwriting loads (fonts from another origin are refused) */
  await panel.setContent(panelHTML); await panel.evaluate(() => Promise.all(['Coming Soon', 'Handlee', 'Architects Daughter', 'Gaegu', 'Lora'].map(f => document.fonts.load('20px "' + f + '"').catch(() => {})))); sid = await board.evaluate(() => window.LIVE && LIVE.L.sid).catch(() => null);
}

async function shot(name, words) {
  const st = await (await fetch(BASE + '/state', { signal: AbortSignal.timeout(1500) })).json();
  const now = await board.evaluate(() => window.LIVE && LIVE.L.sid).catch(() => null);
  if (!now || (st.talk && now !== st.talk)) { await board.reload(); await board.waitForFunction(() => window.LIVE && LIVE.L.sid, null, { timeout: 8000 }).catch(() => {}); await board.waitForTimeout(700); }
  if (st.boxes) await board.evaluate(bx => BOARD.place(bx), st.boxes).catch(() => {});   /* things stand where they stand on the real page */
  const f = path.join(OUT, 'see-' + name + '.jpg'), png = await board.screenshot({ type: 'png' });
  if (!words) { fs.writeFileSync(f, await board.screenshot({ type: 'jpeg', quality: 82 })); return f; }
  let w = {}; try { w = await (await fetch(BASE + '/words?after=0&wait=0', { signal: AbortSignal.timeout(1500) })).json(); } catch (e) {}
  const ph = (w.phrases || []).slice(-12), un = (w.unfinished || '').trim(), rows = []; let n = un ? un.split(/\s+/).length : 0;
  for (let k = ph.length - 1; k >= 0 && n < 62; k--) { const ws = ph[k].text.split(/\s+/).filter(Boolean); rows.unshift(ws.slice(-(62 - n)).join(' ')); n += ws.length; }
  const look = await board.evaluate(() => { const c = getComputedStyle(document.body), v = k => c.getPropertyValue(k).trim(); return { bg2: v('--bg2'), ink: v('--ink'), soft: v('--soft'), faint: v('--faint'), hand: v('--hand') }; }).catch(() => ({}));
  await panel.evaluate(([src, rows, un, look]) => { const r = document.documentElement.style; r.setProperty('--bg2', look.bg2 || '#2a2a2a'); r.setProperty('--ink', look.ink || '#eee'); r.setProperty('--soft', look.soft || '#aaa'); r.setProperty('--faint', look.faint || '#888'); r.setProperty('--hand', look.hand || "'Coming Soon', cursive");
    document.getElementById('b').src = src; const t = document.getElementById('t'), L = rows.length; t.textContent = '';
    rows.forEach((x, i) => { const s = document.createElement('span'); s.className = i === L - 1 ? 'n' : 'o' + Math.max(0, 2 - (L - 2 - i)); s.textContent = x + ' '; t.appendChild(s); });
    if (un) { const s = document.createElement('span'); s.className = 'u'; s.textContent = un; t.appendChild(s); } const c = document.createElement('span'); c.className = 'c'; c.textContent = '▏'; t.appendChild(c);
    return new Promise(ok => { const i = document.getElementById('b'); if (i.complete) ok(); else i.onload = ok; }); }, ['data:image/png;base64,' + png.toString('base64'), rows, un, look]);
  await panel.evaluate(() => document.fonts.ready);
  fs.writeFileSync(f, await panel.screenshot({ type: 'jpeg', quality: 82, fullPage: false, clip: { x: 0, y: 0, width: 1280, height: (rows.length || un) ? 848 : 720 } }));
  return f;
}

open().then(() => {
  http.createServer((req, res) => {
    const u = new URL(req.url, 'http://x'), name = (u.searchParams.get('name') || 'now').replace(/[^\w-]/g, '') || 'now', words = u.searchParams.get('words') !== '0';
    if (u.pathname !== '/shot') { res.writeHead(404); return res.end('{}'); }
    const t0 = Date.now();
    busy = busy.then(() => shot(name, words)).then(f => { res.writeHead(200, { 'content-type': 'application/json' }); res.end(JSON.stringify({ path: f, ms: Date.now() - t0 })); },
      e => { res.writeHead(500, { 'content-type': 'application/json' }); res.end(JSON.stringify({ error: String(e).slice(0, 300) })); });
  }).listen(PORT + 100, '127.0.0.1', () => console.log('eye on ' + (PORT + 100) + ' for the board on ' + PORT));
}, e => { console.error('eye: ' + e); process.exit(1); });
/* ends when the server that started it goes: no board for a minute, or stdin closed */
process.stdin.on('end', () => process.exit(0)); process.stdin.resume();
let miss = 0; setInterval(async () => { try { await fetch(BASE + '/state', { signal: AbortSignal.timeout(2000) }); miss = 0; } catch (e) { if (++miss >= 6) process.exit(0); } }, 10000);
