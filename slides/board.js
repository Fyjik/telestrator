// The board: everything the audience sees. It knows how to draw, write, rub out and make room; it does not know what to say.
// Operations arrive one at a time (BOARD.apply(op)) from the author by way of the server, or from a recorded talk.
// Everything is drawn by one pen: things queue behind one another, lines wobble as a hand's do, and text is written out, not shown.
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const PAL = {
    cutout: { gold: '#ffcf63', coral: '#ff947c', sky: '#8ddafa', mint: '#91dfb2', pink: '#ffb3cc', violet: '#c9b3ff', amber: '#ffbf68', white: '#fff1d8', red: '#ff8480', blue: '#aabefe', green: '#b9df80', orange: '#ffa36d', teal: '#7adcd0', lime: '#d0e476', grey: '#c9b7cc' },
    transit: { gold: '#704908', coral: '#a22221', sky: '#084875', mint: '#085b46', pink: '#852053', violet: '#552881', amber: '#803600', white: '#17242a', red: '#93221c', blue: '#212f75', green: '#1c532e', orange: '#88370c', teal: '#005455', lime: '#465118', grey: '#4e4841' },
    reef: { gold: '#ffd285', coral: '#ffa884', sky: '#72daff', mint: '#6dffcb', pink: '#ffaddf', violet: '#c4aeff', amber: '#ffbc69', white: '#e5fffa', red: '#ffa0ad', blue: '#93bcff', green: '#91e8a1', orange: '#ffa875', teal: '#4ee1d6', lime: '#c1f389', grey: '#a0c6ce' },
    press: { gold: '#915019', coral: '#ab341e', sky: '#245777', mint: '#086453', pink: '#95204f', violet: '#693679', amber: '#875122', white: '#24201f', red: '#9b1d1e', blue: '#1f3f74', green: '#2d5a30', orange: '#a33f0c', teal: '#006164', lime: '#48531f', grey: '#574f4c' },
    cinema: { gold: '#f1c386', coral: '#ffa584', sky: '#aecdee', mint: '#95dbc1', pink: '#f0b4bf', violet: '#c0b9e1', amber: '#f8ae70', white: '#f2e9d7', red: '#f6988d', blue: '#96b8e4', green: '#98cd96', orange: '#edab7c', teal: '#9fd7d4', lime: '#c4d591', grey: '#bbb5ad' },
    fern: { gold: '#82500b', coral: '#a83622', sky: '#265579', mint: '#08634b', pink: '#932d4b', violet: '#653f7a', amber: '#86510d', white: '#193b30', red: '#99282b', blue: '#2c4873', green: '#225427', orange: '#9d420e', teal: '#095e62', lime: '#48591d', grey: '#435748' },
    pop: { gold: '#ffe954', coral: '#ffbaa3', sky: '#9decff', mint: '#74ffcc', pink: '#ffbbeb', violet: '#ded1ff', amber: '#ffe797', white: '#fffdf4', red: '#ffaeb4', blue: '#c3dfff', green: '#8bff9a', orange: '#ffba79', teal: '#73f7ed', lime: '#e0ff53', grey: '#c7cffd' },
    arcade: { gold: '#ffdc68', coral: '#ff967d', sky: '#6cd9ff', mint: '#64fbcf', pink: '#ff9ddd', violet: '#c3aeff', amber: '#ffc370', white: '#f5f1ff', red: '#ff928f', blue: '#92baff', green: '#a4eb84', orange: '#ffa767', teal: '#51e4ec', lime: '#d4f478', grey: '#b2adc9' },
    porcelain: { gold: '#9e501e', coral: '#aa4130', sky: '#176292', mint: '#17715d', pink: '#9d3a62', violet: '#604891', amber: '#885b11', white: '#173d72', red: '#992f3e', blue: '#174c99', green: '#357046', orange: '#a54815', teal: '#086b79', lime: '#586d21', grey: '#50677b' },
    night: { gold: '#ffd98a', coral: '#ff8a6b', sky: '#8ec9ff', mint: '#8be8b0', pink: '#ff9fd0', violet: '#c4a6ff', amber: '#ffb347', white: '#f4f1ea', red: '#ff6b6b', blue: '#6aa8ff', green: '#9be07f', orange: '#ff9a5a', teal: '#5fd9cf', lime: '#cdea6a', grey: '#9aa3ad' },
    chalk: { gold: '#ffe27a', coral: '#ff9d8a', sky: '#9fd4ff', mint: '#a8ecc0', pink: '#ffb3d9', violet: '#cdb8ff', amber: '#ffc46b', white: '#f5f2e8', red: '#ff8f85', blue: '#8fbfff', green: '#b5ea96', orange: '#ffb074', teal: '#93e6dc', lime: '#e0f089', grey: '#aebfb5' },
    blueprint: { gold: '#ffd978', coral: '#ff9d8f', sky: '#bfe3ff', mint: '#c8f3e6', pink: '#ffb3c8', violet: '#cfd0ff', amber: '#ffc661', white: '#f2f7ff', red: '#ff8a8a', blue: '#9cc7ff', green: '#c9efc4', orange: '#ffb37a', teal: '#a8ecf0', lime: '#e8f2b0', grey: '#8fb0dc' },
    paper: { gold: '#b07d0a', coral: '#d4553a', sky: '#2f7fc4', mint: '#1f9a62', pink: '#cf4f93', violet: '#7a55c7', amber: '#c9770a', white: '#1f2a44', red: '#c8372f', blue: '#2b4fb0', green: '#3d8f2f', orange: '#d5661c', teal: '#178f86', lime: '#7d9a12', grey: '#7b8087' },
    whiteboard: { gold: '#e08600', coral: '#e2502e', sky: '#1a86d8', mint: '#17a36b', pink: '#d6368a', violet: '#7a3fc4', amber: '#e08600', white: '#1c2126', red: '#d92b2b', blue: '#1f5fd0', green: '#1e9447', orange: '#ee7a12', teal: '#0c948c', lime: '#6f9c0f', grey: '#8a9299' },
    neon: { gold: '#fff36b', coral: '#ff6a4d', sky: '#39e6ff', mint: '#5dffa6', pink: '#ff4fd8', violet: '#b388ff', amber: '#ffb02e', white: '#fbf5ff', red: '#ff3b5c', blue: '#4d8dff', green: '#7dff5a', orange: '#ff8a3d', teal: '#2ff3df', lime: '#d4ff4a', grey: '#8f8aa8' },
    storybook: { gold: '#b0811f', coral: '#b9573f', sky: '#4d7fa3', mint: '#4f8f73', pink: '#ad5a7c', violet: '#6c5391', amber: '#b8751f', white: '#3f2d1c', red: '#a63a2e', blue: '#34507f', green: '#5d7a3a', orange: '#c0672b', teal: '#3d7f7b', lime: '#868f33', grey: '#8c7b66' },
    kraft: { gold: '#ffd84a', coral: '#ff8f78', sky: '#8fdcff', mint: '#8df0b2', pink: '#ffa3cf', violet: '#c9b3ff', amber: '#ffc23a', white: '#fffdf5', red: '#ff6f63', blue: '#79b8ff', green: '#a2e56a', orange: '#ffa04d', teal: '#62e6d6', lime: '#dff066', grey: '#e6d6bd' },
    tablet: { gold: '#ffe14d', coral: '#ff7a59', sky: '#4fc3ff', mint: '#4dffb0', pink: '#ff6fcf', violet: '#b08cff', amber: '#ffab2e', white: '#f7f7f2', red: '#ff5252', blue: '#5a9bff', green: '#7be04a', orange: '#ff9438', teal: '#2fe0d0', lime: '#d2f03c', grey: '#8d9298' },
    lecture: { gold: '#9a7412', coral: '#a8432f', sky: '#3b6c9c', mint: '#3a8068', pink: '#9a3f66', violet: '#59468c', amber: '#a66a12', white: '#23262b', red: '#8f2430', blue: '#2a4d7c', green: '#2f6b45', orange: '#b55a1e', teal: '#2a7473', lime: '#6f7d1f', grey: '#868a90' },
  };
  let CYCLE = ['sky', 'coral', 'mint', 'gold', 'pink', 'violet', 'teal', 'orange', 'lime'];   // colours handed out when the author names none: never two alike in a row
  document.fonts?.forEach(f => f.load().catch(() => {}));   /* so that lettering is measured in its own face from the first word */
  let theme = 'night', quick = false;
  /* a look is a whole manner: a surface, a hand (its lettering), a box of colours, a weight and steadiness of line, how it glows, how a heading is set.
     w: weight of line; glow; jit: how unsteady the hand; op: how opaque the stroke; core: a white-hot centre (a tube of light); cap: how a stroke ends;
     title: 'script' (the pen's joined-up hand) or 'type' (the look's own heading face); under: what is drawn under a heading; tcol: the heading's colour unless one is asked for;
     cycle: the colours handed out, in order, when none is named */
  const LK = {
    night: { w: 1, glow: 1, jit: 1, title: 'script', cycle: ['sky', 'coral', 'mint', 'gold', 'pink', 'violet', 'teal', 'orange', 'lime'] },
    chalk: { w: 1.3, glow: .3, jit: 1.15, op: .95, title: 'type', under: 'double', tcol: 'white', cycle: ['gold', 'sky', 'pink', 'mint', 'orange', 'white', 'violet'] },
    blueprint: { w: .74, glow: .4, jit: .28, cap: 'butt', title: 'type', tcol: 'white', cycle: ['sky', 'white', 'gold', 'teal', 'coral', 'blue'] },
    paper: { w: .82, glow: 0, jit: .9, title: 'script', under: 'single', tcol: 'white', cycle: ['blue', 'red', 'green', 'violet', 'orange', 'teal'] },
    whiteboard: { w: 1.5, glow: 0, jit: .8, op: .9, title: 'type', under: 'squiggle', tcol: 'white', ucol: 'red', cycle: ['blue', 'red', 'green', 'white', 'orange', 'violet'] },
    neon: { w: 1.15, glow: 2.1, jit: .45, core: .36, title: 'type', tcol: 'pink', cycle: ['sky', 'pink', 'gold', 'mint', 'violet', 'orange'] },
    storybook: { w: .95, glow: 0, jit: 1.25, title: 'type', under: 'flourish', tcol: 'white', ucol: 'red', cycle: ['red', 'blue', 'gold', 'green', 'violet', 'teal'] },
    kraft: { w: 1.7, glow: 0, jit: 1.5, op: .97, title: 'type', under: 'zigzag', tcol: 'white', ucol: 'gold', cycle: ['gold', 'sky', 'coral', 'mint', 'pink', 'white', 'orange'] },
    lecture: { w: .66, glow: 0, jit: .2, title: 'type', tcol: 'white', cycle: ['red', 'blue', 'gold', 'green', 'white', 'teal'] },
    tablet: { w: .8, glow: 0, jit: .75, title: 'type', under: 'single', tcol: 'white', hand: 'live', cycle: ['gold', 'sky', 'pink', 'mint', 'orange', 'violet', 'white', 'red'] },
    porcelain: { w: .91, glow: 0, jit: .56, op: .96, title: 'type', tcol: 'white', cycle: ['blue', 'gold', 'teal', 'white', 'coral', 'sky', 'violet'] },
    cutout: { w: 1.22, glow: 0, jit: .65, op: .99, title: 'type', tcol: 'gold', cycle: ['gold', 'teal', 'coral', 'white', 'violet', 'mint', 'pink'] },
    transit: { w: 1.05, glow: 0, jit: .05, cap: 'butt', title: 'type', tcol: 'white', cycle: ['white', 'red', 'teal', 'blue', 'pink', 'violet', 'green'] },
    reef: { w: 1.03, glow: .66, jit: .65, title: 'type', tcol: 'mint', cycle: ['mint', 'sky', 'coral', 'white', 'violet', 'gold', 'teal', 'pink'] },
    press: { w:.81, glow:0, jit:.24, cap:'butt', title:'type', tcol:'white', link:'straight', cycle:['white','red','blue','teal','gold','violet'] },
    cinema: { w:.86, glow:.12, jit:.38, title:'type', tcol:'gold', cycle:['white','gold','sky','coral','mint','grey'] },
    fern: { w:.95, glow:0, jit:.81, title:'type', tcol:'white', link:'trail', cycle:['green','orange','teal','gold','violet','blue'] },
    pop: { w:1.65, glow:0, jit:.12, cap:'butt', title:'type', tcol:'lime', link:'bold', cycle:['lime','pink','white','mint','orange','sky'] },
    arcade: { w:1.2, glow:0, jit:0, cap:'square', title:'type', tcol:'sky', link:'elbow', cycle:['sky','gold','pink','mint','white','violet'] },
  };   /* hand: 'live' is a look that writes and draws at a real hand's pace with the pen point showing (a teacher's drawing tablet, a whiteboard video); any look can be asked to, on the look op */
  const typed = s => LK[theme].title === 'type' || /[A-Z\u00c0-\u00de]/.test(s.title || '');   /* the pen's own alphabet is all small letters, so a heading with capitals is lettered instead */
  const LOOKS = Object.keys(LK), GLOW = {}; for (const k of LOOKS) GLOW[k] = LK[k].glow;
  const FONTS = { sans: "system-ui, sans-serif", print: "'Coming Soon', system-ui, sans-serif", round: "'Gaegu', system-ui, sans-serif", soft: "'Handlee', system-ui, sans-serif", draft: "'Architects Daughter', system-ui, sans-serif", script: "'Dancing Script', system-ui, sans-serif", type: "'Lora', Georgia, serif" };
  /* the look's own unevenness of hand (its wobble and grain) is written for a drawing about 300 units wide; a drawing in smaller or larger units gets a copy to its own measure, so chalk is as fine in both */
  const handF = vw => { const base = 'hand-' + theme, U = Math.pow(2, Math.round(Math.log2((vw || 300) / 300) * 2) / 2); if (U === 1) return base; const id = base + '-' + Math.round(U * 1000); if (document.getElementById(id)) return id; const f = document.getElementById(base); if (!f) return base;
    const c = f.cloneNode(true), by = (tag, at, k) => { for (const e of c.querySelectorAll(tag)) for (const a of at) if (e.hasAttribute(a)) e.setAttribute(a, e.getAttribute(a).trim().split(/[\s,]+/).map(v => +(v * k).toFixed(4)).join(' ')); }; c.id = id;
    by('feTurbulence', ['baseFrequency'], 1 / U); by('feDisplacementMap', ['scale'], U); by('feGaussianBlur', ['stdDeviation'], U); by('feOffset', ['dx', 'dy'], U); f.after(c); return id; };
  let NOW = PAL.night;   /* the box of colours in use: the look's own, or one leaning toward another look's (setTheme) */
  const col = name => (NOW[name] || NOW.white);
  // A highlighter's ink. On a light board the writing colours are dark enough to read, and laid on broad they turn to mud: a marker is the same hue, light.
  const marker = name => {
    if (DARK[theme]) return col(name);
    if (!name || name === 'gold' || name === 'amber') return '#ffdf4d';
    const c = /^#(..)(..)(..)$/.exec(col(name));
    if (!c) return col(name);
    const v = c.slice(1).map(x => parseInt(x, 16) / 255), hi = Math.max(...v), lo = Math.min(...v), k = Math.max(hi - lo, .25);   // a grey stays near grey
    return '#' + v.map(x => Math.round(255 * (.62 + .36 * (x - lo) / k)).toString(16).padStart(2, '0')).join('');
  };
  const DARK = { cinema: 1, pop: 1, arcade: 1, cutout: 1, reef: 1, night: 1, chalk: 1, blueprint: 1, neon: 1, kraft: 1, tablet: 1 };
  const TEMPO = (() => { try { const v = +new URLSearchParams(location.search).get('tempo'); return v > 0 ? v : 1.25; } catch (e) { return 1.25; } })();   /* 9 Dec: the whole pen a quarter slower (1.5 on the first pass, 1.25 after its test), so drawing has presence and the room can follow it being made (his ask); ?tempo=1 is the old speed */
  const pace = () => (B.paceOp || 1) * (B.hand ? 2.3 : 1) * TEMPO * (B.fast ? .45 : 1);   /* how slowly the pen goes: 1 is brisk; a live hand takes its time; one thing can ask for "pace": "slow" or "quick" */
  /* the pen point: a bright dot that rides the end of the line as it is drawn. Off unless a look asks for it ("point": true): his word was that the ink arriving as if someone were really writing is enough, and a pen on top "will probably just make it look kind of overcomplicated" */
  function nib(e, len, dur, delay) { if (quick || !B.point || !(len > 0) || dur < 120) return; const sw = parseFloat(e.getAttribute('stroke-width')) || 2, n = sv('circle', { r: (sw * .95).toFixed(3), class: 'nib' }); let t0 = 0;
    setTimeout(() => { if (!e.isConnected) return; e.parentNode.appendChild(n); const step = t => { t0 = t0 || t; const k = Math.min(1, (t - t0) / dur), q = 1 - Math.pow(1 - k, 2.3); let p; try { p = e.getPointAtLength(len * q); } catch (er) { n.remove(); return; } n.setAttribute('cx', p.x.toFixed(3)); n.setAttribute('cy', p.y.toFixed(3)); if (k < 1 && n.isConnected) requestAnimationFrame(step); else setTimeout(() => n.remove(), 80); }; requestAnimationFrame(step); }, Math.max(0, delay)); }
  function lean(a, b, t, hold) {   /* a colour part of the way toward another, as paint mixes. Between a dark look and a light one it goes less than a third of the way, so the writing never greys out against its ground: the board pales or deepens a little, and the crossing itself is left to the dissolve */
    if (!/^#[0-9a-f]{6}$/i.test(a) || !/^#[0-9a-f]{6}$/i.test(b)) return a; t = clamp(t, 0, 1) * (hold ? .3 : 1); return '#' + [1, 3, 5].map(i => { const x = parseInt(a.substr(i, 2), 16), y = parseInt(b.substr(i, 2), 16); return Math.round(x + (y - x) * t).toString(16).padStart(2, '0'); }).join(''); }
  const B = { slides: [], cur: -1, view: -1, penAt: 0, focus: null, onChange: null, nAuto: 0 };

  // ---------- small tools
  const el = (tag, cls, parent) => { const e = document.createElement(tag); if (cls) e.className = cls; if (parent) parent.appendChild(e); return e; };
  const sv = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); for (const k in (attrs || {})) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
  const num = (v, d) => (typeof v === 'number' && isFinite(v) ? v : d);
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const str = (v, n) => String(v === undefined || v === null ? '' : v).slice(0, n || 400);
  function rng(seed) { let h = 2166136261; const s = String(seed); for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } let x = h >>> 0; return () => { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; return x / 4294967296; }; }
  const f1 = v => (Math.round(v * 10) / 10).toString();

  // ---------- the hand: every straight line bows a little, every ring overshoots its start, every corner is crossed
  function wline(x1, y1, x2, y2, r, j) { j *= LK[theme].jit;
    const dx = x2 - x1, dy = y2 - y1, L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L, bow = (r() - .5) * j * 2.2, a = .3 + r() * .1, b = .62 + r() * .12;
    const sx = x1 + (r() - .5) * j * .6, sy = y1 + (r() - .5) * j * .6, ex = x2 + (r() - .5) * j * .6, ey = y2 + (r() - .5) * j * .6;
    return 'M' + f1(sx) + ' ' + f1(sy) + 'C' + f1(x1 + dx * a + nx * bow) + ' ' + f1(y1 + dy * a + ny * bow) + ' ' + f1(x1 + dx * b + nx * bow * (.4 + r() * .8)) + ' ' + f1(y1 + dy * b + ny * bow * (.4 + r() * .8)) + ' ' + f1(ex) + ' ' + f1(ey);
  }
  function smooth(pts, closed) {   // a curve through points (Catmull-Rom as beziers)
    if (pts.length < 2) return '';
    if (pts.length === 2) return 'M' + f1(pts[0][0]) + ' ' + f1(pts[0][1]) + 'L' + f1(pts[1][0]) + ' ' + f1(pts[1][1]);
    const P = i => closed ? pts[(i + pts.length) % pts.length] : pts[clamp(i, 0, pts.length - 1)];
    let d = 'M' + f1(pts[0][0]) + ' ' + f1(pts[0][1]);
    const n = closed ? pts.length : pts.length - 1;
    for (let i = 0; i < n; i++) { const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2); d += 'C' + f1(p1[0] + (p2[0] - p0[0]) / 6) + ' ' + f1(p1[1] + (p2[1] - p0[1]) / 6) + ' ' + f1(p2[0] - (p3[0] - p1[0]) / 6) + ' ' + f1(p2[1] - (p3[1] - p1[1]) / 6) + ' ' + f1(p2[0]) + ' ' + f1(p2[1]); }
    return d;
  }
  const jit = (pts, r, j) => { j *= LK[theme].jit; return pts.map(p => [p[0] + (r() - .5) * j, p[1] + (r() - .5) * j]); };
  function wellipse(cx, cy, rx, ry, r, j) {   // comes round a little wide and overlaps where it began
    j *= LK[theme].jit;
    const n = 13, a0 = -Math.PI * (.55 + r() * .3), turn = Math.PI * 2 * (1.06 + r() * .05), pts = [];
    for (let i = 0; i <= n; i++) { const a = a0 + turn * i / n, k = 1 + (r() - .5) * j / Math.max(rx, ry, 1) * 1.6 + (i / n) * .035; pts.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]); }
    return smooth(pts);
  }
  function wrect(x, y, w, h, r, j) { const o = j * 1.1; return [wline(x - o * r(), y, x + w + o * r(), y, r, j), wline(x + w, y - o * r(), x + w, y + h + o * r(), r, j), wline(x + w + o * r(), y + h, x - o * r(), y + h, r, j), wline(x, y + h + o * r(), x, y - o * r(), r, j)]; }
  function whead(x1, y1, x2, y2, r, size) {   // an arrow's head: two quick strokes back from the tip
    const a = Math.atan2(y2 - y1, x2 - x1), s = size, w = .46;
    return [wline(x2 - Math.cos(a - w) * s, y2 - Math.sin(a - w) * s, x2, y2, r, s * .08), wline(x2, y2, x2 - Math.cos(a + w) * s, y2 - Math.sin(a + w) * s, r, s * .08)];
  }

  // ---------- the pen: one queue, so that things are drawn one after another; when it falls behind the talk it hurries
  const now = () => performance.now();
  function penTake(ms) {   // reserves the pen for ms and returns the delay before this piece of drawing starts
    if (quick || B.fast) return 0;   /* a passing mark ("fast") goes down at once, beside whatever the pen is drawing */
    const t = now(); let lag = Math.max(0, B.penAt - t);
    if (lag > 1600) { lag = 1600; }   // never more than a second and a half behind what is being said
    B.penAt = t + lag + ms; return lag;
  }
  const hurry = () => (quick ? 0 : clamp(1 - (B.penAt - now() - 600 * TEMPO) / (2400 * TEMPO), .35, 1));   // 1 when the pen is free, down to a third when a lot is waiting

  // one stroke: a soft wide line under a bright narrow one, drawn in along its length
  function stroke(g, d, c, w, o) {
    o = o || {}; const out = [], L = LK[theme]; w *= L.w;
    const mk = (cls, sw, op, cc) => { const p = sv('path', { d, fill: 'none', stroke: cc || c, 'stroke-width': sw, 'stroke-linecap': L.cap || 'round', 'stroke-linejoin': 'round', class: cls, opacity: op }, g); if (o.dash) p.setAttribute('stroke-dasharray', o.dash); if (o.id) p.dataset.sid = o.id; out.push(p); return p; };
    if (GLOW[theme] && !o.noglow) { mk('gl', w * 4.6, .06 * GLOW[theme]); mk('gl', w * 2.3, .13 * GLOW[theme]); }
    const p = mk('ink', w, (o.opacity === undefined ? 1 : o.opacity) * (L.op || 1)); if (L.core && !o.noglow && !o.dash) mk('core', w * L.core, .85, '#ffffff');
    let len = 60; try { len = p.getTotalLength() || 60; } catch (e) {}
    const speed = (o.speed || 1) * (g.ownerSVGElement && g.ownerSVGElement.dataset.speed ? +g.ownerSVGElement.dataset.speed : 1);
    const pc = pace(), dur = quick ? 0 : clamp(len / speed, 90, 900) * hurry() * pc, delay = o.delay !== undefined ? o.delay : penTake(dur + 40); if (!o.dash && !o.noglow) nib(p, len, dur, delay);
    if (!quick && !o.dash) for (const q of out) { q.style.strokeDasharray = len + ' ' + len; q.style.strokeDashoffset = len; q.style.animation = 'drawin ' + dur + 'ms ' + delay + 'ms cubic-bezier(.4,.1,.3,1) forwards'; }
    else if (!quick) for (const q of out) { q.style.opacity = 0; q.style.animation = 'fadein ' + Math.max(160, dur) + 'ms ' + delay + 'ms forwards'; q.style.setProperty('--o', q.getAttribute('opacity')); }
    return { paths: out, dur, delay, len };
  }

  // ---------- writing: text appears letter by letter at a hand's pace, each word sitting a little off true
  function write(node, text, o) {
    o = o || {}; node.textContent = ''; text = str(text, 600); if (!text) return 0;
    if ((o.pen || (B.hand === 'pen' && !o.per)) && window.SCRIBE && pennable(text)) { /* really written by the pen, joined up, stroke by stroke: broken into lines of a few words as a hand would */ const lines = []; let ln = ''; for (const wd of text.trim().split(/[^\S\n]+|(\n)\s*/)) { if (wd === '\n') { if (ln) lines.push(ln); ln = ''; continue; } if (!wd) continue; if (ln && (ln + ' ' + wd).length > (o.wrap || (o.aside ? 40 : 28))) { lines.push(ln); ln = wd; } else ln = ln ? ln + ' ' + wd : wd; } if (ln) lines.push(ln); if (!text.includes('\n') && lines.length > 1 && lines[lines.length - 1].length < 7) { const pv = lines[lines.length - 2].split(' '); if (pv.length > 2) { lines[lines.length - 1] = pv.pop() + ' ' + lines[lines.length - 1]; lines[lines.length - 2] = pv.join(' '); } } const p0 = B.paceOp; B.paceOp = (p0 || 1) / (B.hand ? 2.3 : 1); node.classList.remove('nb'); for (const l of lines) { if (!/[\^_]/.test(l)) { const sg = sv('svg', { class: 'pen' }); node.appendChild(sg); script(sg, l, 'currentColor', { wt: .1 }); continue; } /* a power or a suffix: the small raised or lowered part is its own short piece of writing */ const row = el('div', 'penrow', node); for (const m of l.matchAll(/([\^_])(\([^)]*\)|[^\s^_]+)|[^\^_]+/g)) { const sg = sv('svg', { class: 'pen' + (m[1] === '^' ? ' sup' : m[1] === '_' ? ' sub' : '') }); row.appendChild(sg); script(sg, m[1] ? m[2].replace(/^\((.*)\)$/, '$1') : m[0], 'currentColor', { wt: .1 }); } } const ls = [...node.children].filter(q => q.matches('svg.pen')), W = Math.max(...ls.map(q => q.viewBox.baseVal.width)); for (const q of ls) { q.setAttribute('viewBox', '-0.3 -0.55 ' + f1(W) + ' 2.5'); q.style.aspectRatio = W + ' / 2.5'; } /* every line the same size of hand */ B.paceOp = p0; return text.length * 60; }
    if (/[\^_]/.test(text)) { /* typed x^2 and H_2O are set as a raised or lowered figure, whoever wrote them */ const UP = { 0: '\u2070', 1: '\u00b9', 2: '\u00b2', 3: '\u00b3', 4: '\u2074', 5: '\u2075', 6: '\u2076', 7: '\u2077', 8: '\u2078', 9: '\u2079', '+': '\u207a', '-': '\u207b', n: '\u207f' }, DN = '\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089'; text = text.replace(/\^\(?([-+]?[0-9n]{1,3})\)?/g, (m, q) => [...q].map(ch => UP[ch] || ch).join('')).replace(/([A-Za-z\)])_\(?([0-9]{1,3})\)?/g, (m, a, q) => a + [...q].map(ch => DN[+ch]).join('')); }
    const live = !!B.hand && !quick, r = rng(text + (o.seed || '')), per = (o.per || 22) * hurry() * pace(), total = text.length * per; node.classList.toggle('nb', live); if (live) node.style.setProperty('--per', Math.round(per) + 'ms'); const delay = quick ? 0 : (o.delay !== undefined ? o.delay : penTake(total + 60));
    let i = 0;
    for (const word of text.split(/(\s+)/)) {
      if (!word) continue;
      if (/^\s+$/.test(word)) { node.appendChild(document.createTextNode(' ')); if (/\n/.test(word) && i) el('br', '', node); i += 1; continue; }   /* a new line where one was written */
      const w = el('span', 'w', node); w.style.transform = 'rotate(' + ((r() - .5) * 2.2).toFixed(2) + 'deg) translateY(' + ((r() - .5) * .07).toFixed(3) + 'em)';
      for (const ch of word) { const c = el('span', 'ch', w); c.textContent = ch; if (!quick) { c.style.animationDelay = Math.round(delay + i * per) + 'ms'; } else c.style.animation = 'none', c.style.opacity = 1; i++; }
    }
    return total;
  }
  const penText = t => String(t).toLowerCase().replace(/[\u2212\u2013\u2014]/g, '-').replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/[^a-z0-9 ,.'!?&:;+=\/%()\u00b0\u2192\u00d7<>"\u2248\u2026-]/g, ' ').replace(/\s+/g, ' ').trim(), pennable = t => t.length <= 90 && /[a-z]/i.test(t) && !/[^a-z0-9 ,.'!?&:;+=\/%()\u00b0\u2192\u00d7<>"\u2248\u2026^_-]/.test(String(t).toLowerCase().replace(/[\u2212\u2013\u2014]/g, '-').replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, ' '));   /* what the pen's own alphabet can write: small letters (capitals are written small), figures, the common signs */
  // the joined-up script of the telestrator (scribe.js): really written by the pen, stroke by stroke. A heading, or any few words that ask for it ("pen": true), or all the plain writing of a look whose hand is "pen"
  function script(svg, text, c, o) {
    o = o || {}; while (svg.firstChild) svg.removeChild(svg.firstChild);
    text = penText(str(text, 80));
    if (!text || !window.SCRIBE) return;
    const wr = window.SCRIBE.write(text), H = 2.5, g = sv('g', {}, svg); svg.setAttribute('viewBox', '-0.3 -0.55 ' + f1(wr.w + .8) + ' ' + H); svg.style.aspectRatio = (wr.w + .8) + ' / ' + H; svg.dataset.speed = .012;
    for (const st of wr.strokes) {
      if (st.length === 1) { stroke(g, 'M' + st[0][0].toFixed(3) + ' ' + (1.9 - st[0][1]).toFixed(3) + 'l.01 .01', c, .13, {}); continue; }
      let d = ''; for (let i = 0; i < st.length; i++) d += (i ? 'L' : 'M') + st[i][0].toFixed(3) + ' ' + (1.9 - st[i][1]).toFixed(3);
      stroke(g, d, c, o.wt || .085, {});
    }
  }

  // ---------- a sketch: shapes in a box 100 wide (60 tall unless told), drawn in the order given
  function ensureSketch(th) { if (th.svg) return; const W = th.box[0], H = th.box[1]; th.svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, class: 'sk' }); th.svg.style.aspectRatio = W + ' / ' + H; th.svg.style.setProperty('--ar', (W / H).toFixed(3)); th.svg.dataset.speed = .16; th.body.insertBefore(th.svg, th.body.firstChild); th.g = sv('g', {}, th.svg); }
  function shape(th, sh, k) {
    if (!sh || typeof sh !== 'object') return;
    // Accept the short form {circle:[x,y,r],stroke:'gold'} on every host.
    if (!sh.s) {
      const s = ['line','arrow','circle','ellipse','poly','curve','rect','box','dot'].find(name => Array.isArray(sh[name]));
      if (s) sh = {...sh, s, p:sh[s], c:sh.c || sh.color || sh.stroke};
    }
    const g = sv('g', { class: 'shape' }, th.g), r = rng(th.id + ':' + k + ':' + (sh.s || '')), p = Array.isArray(sh.p) ? sh.p.map(v => num(v, 0)) : [], c = col(sh.c || sh.color || th.color || 'white'), w = [.35, .55, .8, 1.15][clamp(num(sh.w, 2), 0, 3)], j = .9, dash = sh.dash ? '1.6 1.5' : null;
    if (sh.id) { g.dataset.sid = str(sh.id, 24); const old = th.shapes[g.dataset.sid]; if (old && old !== g && old.isConnected) { const h0 = old._w || old; h0.classList.add('gone'); setTimeout(() => h0.remove(), quick ? 0 : 450); } th.shapes[g.dataset.sid] = g; }
    if (sh.s === 'line' || sh.s === 'arrow' || ((sh.s === 'curve' || sh.s === 'poly') && !sh.close && !sh.fill)) g.dataset.thin = 1;   /* a line is not in the way of anything; a closed shape or a word is */
    // An empty frame can receive text in a later stroke. Keep its intended
    // interior separate from the irregular bounding box of its hand-drawn edges.
    if ((sh.s === 'rect' || sh.s === 'box') && p.length >= 4 && !sh.label && !sh.t) g._interior = p;
    const FS = [2.6, 3.4, 4.4, 6], wrapT = (t, max) => { const out = []; let cur = ''; for (const wd of str(t, 300).split(/\s+/)) { if ((cur + ' ' + wd).trim().length > max && cur) { out.push(cur); cur = wd; } else cur = (cur + ' ' + wd).trim(); } if (cur) out.push(cur); return out.slice(0, 8); };
    const S = (d, o) => stroke(g, d, c, w, Object.assign({ dash }, o || {}));
    const fill = (d) => { if (!sh.fill) return; if (sh.fill === 'solid') { const fo = clamp(num(sh.fill_opacity, .18), .05, .9), f = sv('path', { d, fill: c, opacity: fo, stroke: 'none', class: 'fl' }, g); if (!quick) { f.style.opacity = 0; f.style.setProperty('--o', fo); f.style.animation = 'fadein 500ms ' + penTake(120) + 'ms forwards'; } return; }
      const id = 'cp' + (++B.nAuto), cp = sv('clipPath', { id }, g); sv('path', { d }, cp); const hg = sv('g', { 'clip-path': 'url(#' + id + ')' }, g), bb = g.getBBox ? g.getBBox() : { x: 0, y: 0, width: 100, height: 60 }, step = 2.4; for (let t = -bb.height; t < bb.width; t += step) stroke(hg, wline(bb.x + t, bb.y + bb.height, bb.x + t + bb.height, bb.y, r, .5), c, w * .5, { opacity: .5, noglow: true, speed: 3 }); };
    const txt = (x, y, t, size, anchor) => { let fs = FS[clamp(Math.round(num(size, 1)), 0, 3)]; t = str(t, 60); anchor = anchor || 'middle';
      // A caption just below a bar needs room for its ascenders. Keep it
      // centred under that bar, including when a long name is near the edge.
      if (th.id !== 'board' && anchor === 'middle' && (sh.s === 'text' || sh.s === 'label')) {
        for (const part of th.g.children) {
          const bar = part._bar;
          if (!bar || part.classList.contains('gone') || x < bar[0] || x > bar[0]+bar[2]) continue;
          const gap = y - bar[1] - bar[3];
          if (gap > 0 && gap < fs) {
            fs = Math.max(Math.min(fs, 3.4), gap * .9);
            y += clamp(th.box[1] - y - fs * .3, 0, fs * .25);
          }
        }
      }
      { const wd = t.length * fs * .5, W = th.box[0], H = th.box[1]; let a = anchor === 'start' ? x : anchor === 'end' ? x - wd : x - wd / 2; const a0 = a; a = clamp(a, .5, Math.max(.5, W - wd - .5)); x += a - a0; y = clamp(y, fs * .9, H - .4);
        // A replacement can reuse the space released by an erased label immediately.
        th.lb = (th.lb || []).filter(q => th.g.contains(q[4]) && !q[4].closest('.gone'));
        const hit = yy => th.lb.some(q => a < q[1] + .8 && a + wd > q[0] - .8 && yy - fs * .85 < q[3] && yy + fs * .2 > q[2]); if (hit(y)) for (const dy of [1.05, -1.05, 2.1, -2.1, 3.15]) { const yy = y + dy * fs; if (yy > fs * .9 && yy < H - .2 && !hit(yy)) { y = yy; break; } } th.lb.push([a, a + wd, y - fs * .85, y + fs * .2, g]); }
      const e = sv('text', { x: f1(x), y: f1(y), fill: c, 'font-size': fs, 'text-anchor': anchor, class: 'lbl', stroke: 'var(--bg)', 'stroke-width': f1(fs * .28), 'paint-order': 'stroke', 'stroke-linejoin': 'round', transform: 'rotate(' + ((r() - .5) * 3).toFixed(1) + ' ' + f1(x) + ' ' + f1(y) + ')' }, g); e.textContent = t; if (!quick) { e.style.opacity = 0; e.style.setProperty('--o', 1); e.style.animation = 'fadein 380ms ' + penTake(260) + 'ms forwards'; } return e; };
    /* things that keep moving once drawn: beads along a line (flow), a pulse (beat), a turn (spin), a sway */
    const flowOn = d => {
      if (!sh.flow || !d) return;
      const n = clamp(Math.round(num(sh.flow, 3)), 1, 8);
      const reps = sh.loop ? 'indefinite' : clamp(Math.round(num(sh.times, 3)), 1, 12);
      const tmp = sv('path', { d }, g);
      let len = 60;
      try { len = tmp.getTotalLength() || len; } catch (e) {}
      tmp.remove();
      const dur = +clamp(num(sh.dur, len / (9 * clamp(num(sh.speed, 1), .2, 5))), 1.2, 14).toFixed(2);
      // A later layer begins on this SVG's clock. Otherwise its motion may already
      // be over, leaving a stray bead at the upper left for the rest of the talk.
      const start = th.svg.getCurrentTime() + (quick ? 0 : Math.max(0, B.penAt - now()) / 1000 + .2);
      for (let i = 0; i < n; i++) {
        const dot = sv('circle', { r: f1(Math.max(.55, w * 1.15)), fill: sh.flowc ? col(sh.flowc) : c, class: 'bead', opacity: 0 }, g);
        const begin = (start + i * dur / n).toFixed(3) + 's';
        sv('animateMotion', { dur: dur + 's', repeatCount: reps, path: d, begin, calcMode: 'linear' }, dot);
        sv('set', { attributeName: 'opacity', to: .95, begin, dur: sh.loop ? 'indefinite' : (dur * reps).toFixed(3) + 's' }, dot);
      }
    };
    const alive = () => { if (Array.isArray(sh.go)) { /* it travels: [dx, dy] from where it was drawn, once, or there and back for ever with "loop" */ const sec = clamp(num(sh.dur, 3), .2, 120); g.style.setProperty('--gx', num(sh.go[0], 0) + 'px'); g.style.setProperty('--gy', num(sh.go[1], 0) + 'px'); g.style.animation = 'sk-go ' + sec + 's ease-in-out ' + (quick ? 0 : Math.max(0, B.penAt - now()) + 300) + 'ms ' + (sh.loop ? 'infinite alternate' : '1 forwards'); return; }
      const how = sh.beat ? 'beat' : sh.spin ? 'spin' : sh.sway ? 'sway' : sh.bob ? 'bob' : null; if (!how) return; const v = sh[how], sec = clamp(typeof v === 'number' ? v : { beat: .95, spin: 9, sway: 3.2, bob: 2.6 }[how], .25, 60); g.style.transformBox = 'fill-box'; g.style.transformOrigin = how === 'sway' ? '50% 100%' : 'center'; if (sh.loop) g.dataset.asked = '1'; g.style.animation = 'sk-' + how + ' ' + sec + 's ' + (how === 'spin' ? 'linear' : 'ease-in-out') + ' ' + (quick ? 0 : Math.max(0, B.penAt - now()) + 300) + 'ms ' + (sh.loop ? 'infinite' : clamp(Math.round(num(sh.times, how === 'spin' ? 1 : 3)), 1, 12)); };   /* a beat, a turn, a sway plays a few times and rests; "loop": true keeps it going while it is being talked about */
    const mid = (x1, y1, x2, y2) => { if (sh.label) { const L = Math.hypot(x2 - x1, y2 - y1) || 1; txt((x1 + x2) / 2 + (-(y2 - y1) / L) * -3.2, (y1 + y2) / 2 + ((x2 - x1) / L) * -3.2 + 1, sh.label, sh.size); } };
    switch (sh.s) {
      case 'line': if (p.length >= 4) { const d = wline(p[0], p[1], p[2], p[3], r, j); S(d); flowOn(d); mid(p[0], p[1], p[2], p[3]); } break;
      case 'arrow': if (p.length >= 4) { const d0 = wline(p[0], p[1], p[2], p[3], r, j); S(d0); flowOn(d0); for (const d of whead(p[0], p[1], p[2], p[3], r, clamp(Math.hypot(p[2] - p[0], p[3] - p[1]) * .22, 2, 4.2))) S(d, { dash: null }); if (sh.both) for (const d of whead(p[2], p[3], p[0], p[1], r, 3)) S(d, { dash: null }); mid(p[0], p[1], p[2], p[3]); } break;
      case 'curve': case 'poly': { const pts = []; for (let i = 0; i + 1 < p.length; i += 2) pts.push([p[i], p[i + 1]]); if (pts.length < 2) break; const closed = !!sh.close || !!sh.fill; let d;
        if (sh.s === 'curve') d = smooth(jit(pts, r, j * .5), closed) + (closed ? 'Z' : ''); else { const q = closed ? pts.concat([pts[0]]) : pts; d = ''; for (let i = 0; i + 1 < q.length; i++) d += wline(q[i][0], q[i][1], q[i + 1][0], q[i + 1][1], r, j * .8); }
        fill(sh.s === 'curve' ? d : 'M' + pts.map(q => f1(q[0]) + ' ' + f1(q[1])).join('L') + 'Z'); S(d); flowOn(d); if (sh.arrow && pts.length > 1) { const a = pts[pts.length - 2], b = pts[pts.length - 1]; for (const hd of whead(a[0], a[1], b[0], b[1], r, 3.2)) S(hd, { dash: null }); }
        if (sh.label) { /* beside the middle of the line, on the side away from the middle of the drawing */ const m = Math.floor(pts.length / 2), a = pts[Math.max(0, m - 1)], b = pts[Math.min(pts.length - 1, m + 1)], q = pts.length === 2 ? [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] : pts[m], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; let nx = -(b[1] - a[1]) / L, ny = (b[0] - a[0]) / L; if (closed) { const e = pts.reduce((u, v) => v[1] > u[1] ? v : u); txt(e[0], e[1] + 4.6, sh.label, sh.size); } else { if (nx * (q[0] - th.box[0] / 2) + ny * (q[1] - th.box[1] / 2) < 0) { nx = -nx; ny = -ny; } txt(q[0] + nx * 3.2, q[1] + ny * 3.2 + 1.1, sh.label, sh.size, nx > .35 ? 'start' : nx < -.35 ? 'end' : 'middle'); } } break; }
      case 'circle': case 'ellipse': if (p.length >= 3) { const rx = p[2], ry = p.length > 3 ? p[3] : p[2], d = wellipse(p[0], p[1], rx, ry, r, j); fill('M' + f1(p[0] - rx) + ' ' + f1(p[1]) + 'a' + f1(rx) + ' ' + f1(ry) + ' 0 1 0 ' + f1(rx * 2) + ' 0a' + f1(rx) + ' ' + f1(ry) + ' 0 1 0 ' + f1(-rx * 2) + ' 0Z'); S(d); if (sh.label || sh.t) txt(p[0], p[1] + 1.2, sh.label || sh.t, sh.size); } break;
      case 'rect': case 'box': if (p.length >= 4) { fill('M' + f1(p[0]) + ' ' + f1(p[1]) + 'h' + f1(p[2]) + 'v' + f1(p[3]) + 'h' + f1(-p[2]) + 'Z'); for (const d of wrect(p[0], p[1], p[2], p[3], r, j * .8)) S(d); if (sh.label || sh.t) txt(p[0] + p[2] / 2, p[1] + p[3] / 2 + 1.2, sh.label || sh.t, sh.size); } break;
      case 'dot': if (p.length >= 2) { const rr = num(p[2], 1.1); sv('circle', { cx: f1(p[0]), cy: f1(p[1]), r: f1(rr), fill: c, class: 'dotf' }, g).style.animation = quick ? 'none' : 'pop 300ms ' + penTake(120) + 'ms both'; if (sh.label || sh.t) txt(p[0] + rr + 1.4, p[1] + 1.2, sh.label || sh.t, sh.size, 'start'); } break;
      case 'text': case 'label': if (p.length >= 2) { const an = sh.anchor === 'start' || sh.anchor === 'end' ? sh.anchor : 'middle', sz = num(sh.size, 2); if (sh.wrap) wrapT(sh.t || sh.label || '', clamp(num(sh.wrap, 24), 6, 80)).forEach((ln, i) => txt(p[0], p[1] + i * FS[clamp(sz, 0, 3)] * 1.22, ln, sz, an)); else txt(p[0], p[1], sh.t || sh.label || '', sz, an); } break;
      case 'person': case 'figure': if (p.length >= 2) {   /* a stick figure standing at p = [x, y of the ground, height]. "pose", "face", "flip":true to face left, "t" a name under it */
        const h = clamp(num(p[2], 22), 6, 200), x = p[0], y = p[1], k = sh.flip ? -1 : 1, po = POSES[str(sh.pose, 12)] || POSES.stand, dr = po.drop || 0, P = q => [x + q[0] * h * k, y - q[1] * h], hip = [po.lean ? -po.lean : 0, (po.hip || .4)], sho = [(po.lean || 0), .73 - dr], hd = [(po.lean || 0) * 1.5, .87 - dr], R = h * .13, H = P(hd);
        S(wellipse(H[0], H[1], R, R, r, j * .4), { speed: 1.4 }); S(smooth([P(sho), P([(sho[0] + hip[0]) / 2 - .01, (sho[1] + hip[1]) / 2]), P(hip)]), { speed: 1.4 });
        const limb = (from, mid, to) => S(smooth([P(from), P(mid), P(to)]), { speed: 1.6 }), el2 = (a, b, out) => [(a[0] + b[0]) / 2 + out, (a[1] + b[1]) / 2 - .03];
        limb(sho, po.el || el2(sho, po.hl || [-.13, .42], -.05), po.hl || [-.13, .42]); limb(sho, po.er || el2(sho, po.hr || [.13, .42], .05), po.hr || [.13, .42]); limb(hip, po.kl || el2(hip, po.fl || [-.09, 0], -.01), po.fl || [-.09, 0]); limb(hip, po.kr || el2(hip, po.fr || [.09, 0], .01), po.fr || [.09, 0]);
        const face = str(sh.face || 'happy', 12); if (face !== 'none' && h >= 12) { const ex = R * .36, ey = H[1] - R * .12, fx = H[0] + R * .16 * k; for (const sg of [-1, 1]) sv('circle', { cx: f1(fx + sg * ex), cy: f1(ey), r: f1(Math.max(.28, R * .1)), fill: c, class: 'dotf' }, g).style.animation = quick ? 'none' : 'pop 200ms ' + penTake(40) + 'ms both';
          const my = H[1] + R * .42, mw = R * .42; if (face === 'surprised') S(wellipse(fx, my, R * .14, R * .17, r, .05), { speed: 2 }); else if (face === 'flat') S(wline(fx - mw, my, fx + mw, my, r, .1), { speed: 2 }); else S('M' + f1(fx - mw) + ' ' + f1(my) + 'Q' + f1(fx) + ' ' + f1(my + (face === 'sad' || face === 'angry' ? -1 : 1) * R * .42) + ' ' + f1(fx + mw) + ' ' + f1(my), { speed: 2 });
          if (face === 'angry') for (const sg of [-1, 1]) S(wline(fx + sg * ex * 1.6, ey - R * .42, fx + sg * ex * .4, ey - R * .2, r, .05), { speed: 2 }); }
        if (sh.t || sh.label) txt(x, y + 3.8, sh.t || sh.label, sh.size); } break;
      case 'bubble': case 'speech': case 'thought': if (p.length >= 2) {   /* words in a balloon at p = [x, y, width]; "tail":[x, y] is the mouth they come from; "thought":true for a cloud of thought */
        const sz = clamp(num(sh.size, 1), 0, 3), fs = FS[sz], ls = wrapT(sh.t || sh.label || '', Math.max(8, Math.round(num(p[2], 36) / (fs * .5)))), bw = Math.max(4, ...ls.map(l => l.length)) * fs * .5 + fs * 2, bh = ls.length * fs * 1.22 + fs * 1.3, cx = p[0] + bw / 2, cy = p[1] + bh / 2, rx = bw / 2 * 1.06, ry = bh / 2 * 1.12, th2 = sh.thought || sh.s === 'thought';
        sv('ellipse', { cx: f1(cx), cy: f1(cy), rx: f1(rx), ry: f1(ry), fill: 'var(--bg)', opacity: .86 }, g); S(wellipse(cx, cy, rx, ry, r, j * .5));
        if (Array.isArray(sh.tail) && sh.tail.length >= 2) { const tx = num(sh.tail[0], cx), ty = num(sh.tail[1], cy + ry + 8), an = Math.atan2(ty - cy, tx - cx), ex = cx + Math.cos(an) * rx, ey = cy + Math.sin(an) * ry; if (th2) for (let i = 1; i <= 3; i++) { const f = i / 3.6; S(wellipse(ex + (tx - ex) * f, ey + (ty - ey) * f, 1.5 - i * .32, 1.2 - i * .26, r, .1), { speed: 2 }); } else { const a1 = an - .22, a2 = an + .22; S('M' + f1(cx + Math.cos(a1) * rx) + ' ' + f1(cy + Math.sin(a1) * ry) + 'L' + f1(tx) + ' ' + f1(ty) + 'L' + f1(cx + Math.cos(a2) * rx) + ' ' + f1(cy + Math.sin(a2) * ry), { speed: 1.6 }); } }
        ls.forEach((ln, i) => txt(cx, p[1] + fs * 1.5 + i * fs * 1.22, ln, sz)); } break;
      case 'doodle': if (p.length >= 2 && window.SCRIBE) { const sz = num(p[2], 8) / 2; for (const st of window.SCRIBE.doodle(str(sh.name, 20))) { if (!st.length || st.nostroke) continue; let d = ''; for (let i = 0; i < st.length; i++) d += (i ? 'L' : 'M') + f1(p[0] + st[i][0] * sz) + ' ' + f1(p[1] - st[i][1] * sz); S(d, { speed: 1.6 }); } if (sh.label || sh.t) txt(p[0], p[1] + sz + 3.6, sh.label || sh.t, sh.size); } break;
      case 'plot': {   /* a function of x, drawn exactly: {"s":"plot","fn":"sin(x)/x","x":[-10,10],"p":[x,y,w,h]} ; y: [low, high] if the range should be fixed; axes: true */
        const f = mathFn(sh.fn), bx = num(p[0], 8), by = num(p[1], 6), bw = num(p[2], th.box[0] - 16), bh = num(p[3], th.box[1] - 14), xr = Array.isArray(sh.x) && sh.x.length === 2 ? sh.x.map(v => num(v, 0)) : [0, 10]; if (!f || xr[1] <= xr[0]) { g.remove(); break; }
        const N = 90, vs = []; for (let i = 0; i <= N; i++) { const xv = xr[0] + (xr[1] - xr[0]) * i / N; let yv = f(xv); if (!isFinite(yv)) yv = NaN; vs.push([xv, yv]); }
        const ok = vs.filter(q => !isNaN(q[1])).map(q => q[1]); if (!ok.length) { g.remove(); break; } let yr = Array.isArray(sh.y) && sh.y.length === 2 ? sh.y.map(v => num(v, 0)) : [Math.min(...ok), Math.max(...ok)]; if (yr[1] - yr[0] < 1e-9) yr = [yr[0] - 1, yr[1] + 1];
        const PX = v => bx + (v - xr[0]) / (xr[1] - xr[0]) * bw, PY = v => by + bh - (clamp(v, yr[0] - (yr[1] - yr[0]) * .05, yr[1] + (yr[1] - yr[0]) * .05) - yr[0]) / (yr[1] - yr[0]) * bh;
        if (sh.axes) { const ay = yr[0] <= 0 && yr[1] >= 0 ? PY(0) : by + bh, ax = xr[0] <= 0 && xr[1] >= 0 ? PX(0) : bx, gc = col('grey'); stroke(g, wline(bx - 1, ay, bx + bw + 2, ay, r, .5), gc, .35, {}); stroke(g, wline(ax, by + bh + 1, ax, by - 2, r, .5), gc, .35, {}); }
        let d = '', pen = false; for (const q of vs) { if (isNaN(q[1])) { pen = false; continue; } d += (pen ? 'L' : 'M') + f1(PX(q[0])) + ' ' + (Math.round(PY(q[1]) * 100) / 100); pen = true; } S(d, { speed: .5 }); flowOn(d);
        if (sh.fill) { const q = vs.filter(v => !isNaN(v[1])), yb = PY(clamp(0, yr[0], yr[1])); if (q.length > 1) fill('M' + f1(PX(q[0][0])) + ' ' + f1(yb) + q.map(v => 'L' + f1(PX(v[0])) + ' ' + f1(PY(v[1]))).join('') + 'L' + f1(PX(q[q.length - 1][0])) + ' ' + f1(yb) + 'Z'); }
        if (sh.label) txt(bx + bw, by - 1.2, sh.label, sh.size, 'end'); break; }
      case 'ecg': ecg(sh, p, th, r, S, txt, flowOn); break;
      default: g.remove();
    }
    if (sh.s === 'rect' || sh.s === 'box') g._bar = p;
    alive();
  }
  const POSES = { stand: {}, wave: { hr: [.25, .96], er: [.21, .68] }, point: { hr: [.38, .74], er: [.2, .7] }, cheer: { hl: [-.23, 1.02], hr: [.23, 1.02], el: [-.21, .74], er: [.21, .74] }, shrug: { hl: [-.31, .64], hr: [.31, .64], el: [-.18, .53], er: [.18, .53] }, think: { hr: [.05, .79], er: [.18, .56] }, walk: { hl: [-.15, .47], hr: [.16, .49], fl: [-.17, 0], fr: [.17, 0], kl: [-.05, .2], kr: [.13, .22] }, run: { hl: [-.2, .6], hr: [.24, .64], el: [-.17, .5], er: [.1, .52], fl: [-.28, .1], fr: [.21, 0], kl: [-.1, .24], kr: [.19, .27], lean: .06 }, sit: { hl: [.06, .3], hr: [.17, .32], fl: [.24, 0], fr: [.29, 0], kl: [.22, .27], kr: [.27, .27], hip: .27, drop: .13 }, carry: { hl: [.2, .58], hr: [.25, .6], el: [.02, .5], er: [.1, .5] }, slump: { hl: [-.08, .36], hr: [.08, .36], lean: .03, drop: .03 } };
  /* a heart trace, inside p = [x, y, w, h]: one strip; chosen leads stacked ("leads": ["II","III","aVF","V1"]); or the twelve-lead layout ("leads": "12", with "rhythm": "II" for a long strip beneath).
     Each lead's complexes point the way the heart's axis ("axis") and its conduction ("bbb": "left" | "right", "wide") make them; ectopic beats ("pvc": [3], "coupling", "pvc_axis"); a rhythm that changes part way ("then", after "change_after" or "pause_after") */
  const LIMB = { I: 0, II: 60, III: 120, aVR: -150, aVL: -30, aVF: 90 }, CHEST = { normal: [-.7, -.45, 0, .45, .75, .85], left: [-1, -1, -.85, .3, .95, 1], right: [-.2, -.1, .2, .5, .6, .6] }, AXES = { normal: 60, left: -45, right: 110, inferior: 90, superior: -90, extreme: -150 };
  const LEADS12 = [['I', 'aVR', 'V1', 'V4'], ['II', 'aVL', 'V2', 'V5'], ['III', 'aVF', 'V3', 'V6']];
  const leadName = v => { const t = str(v, 4).trim(); return /^av[rlf]$/i.test(t) ? 'aV' + t[2].toUpperCase() : /^v[1-6]$/i.test(t) ? 'V' + t[1] : t.toUpperCase(); };
  function ecg(sh, p, th, r, S, txt, flowOn) {
    const bx = num(p[0], 4), by = num(p[1], 10), bw = num(p[2], th.box[0] - 8), bh = num(p[3], 30), axOf = v => typeof v === 'number' ? v : AXES[str(v, 12).toLowerCase()];
    const axis = num(axOf(sh.axis), 60), pvcAxis = num(axOf(sh.pvc_axis), 90), twelve = sh.leads === '12' || sh.leads === 12 || sh.layout === '12';
    const lay = twelve ? LEADS12 : Array.isArray(sh.leads) ? sh.leads.slice(0, 12).map(l => [leadName(l)]) : [[sh.lead ? leadName(sh.lead) : '']], rhythm = twelve && sh.rhythm ? leadName(sh.rhythm) : '', rows = lay.length + (rhythm ? 1 : 0), rh = bh / rows;
    const pol = (lead, deg, kind) => { if (!lead) return 1; if (lead in LIMB) return Math.cos((deg - LIMB[lead]) * Math.PI / 180); const m = lead.match(/^V([1-6])$/); return m ? CHEST[kind || 'normal'][+m[1] - 1] : 1; };
    const bbbOf = v => /^l/i.test(str(v, 8)) ? 'left' : /^r/i.test(str(v, 8)) ? 'right' : '', then = sh.then && typeof sh.then === 'object' ? sh.then : null, pauseAt = num(sh.pause_after, 0), chAt = num(sh.change_after, 0);
    const pvcs = new Set((Array.isArray(sh.pvc) ? sh.pvc : Array.isArray(sh.pvc_at) ? sh.pvc_at : []).map(v => Math.round(num(v, 0)))), cpl = { short: .5, long: .8 }[sh.coupling] || clamp(num(sh.coupling, .65), .35, .95);
    const rateOf = v => { v = num(v, 1); return clamp(v > 5 ? v / 60 : v, .4, 3.4); };
    const strip = (x0, y0, w, h, lead, nb, many, off) => {
      const base = y0 + h * (many ? .55 : .62), A = h * (many ? .4 : .58), tw = clamp(num(sh.t, 1), -1.5, 2), pts = []; let x = x0;
      const mode = o => ({ noP: o.p_wave === false || o.p_wave === 'none' || !!o.fib || (o.p_wave === undefined && !!o.wide && !o.bbb && rateOf(o.rate) >= 1.6), pInv: o.p_wave === 'inverted', retro: !!o.retro, fib: !!o.fib, bbb: bbbOf(o.bbb), wide: !!o.wide || !!o.bbb, st: clamp(num(o.st, 0), -1, 1) * A * .32, rate: rateOf(o.rate), irregular: !!o.irregular });
      const m0 = mode(sh), m1 = then ? mode(Object.assign({}, sh, then)) : m0, beats = [];
      for (let i = 0; i < nb; i++) { const n = i + (off || 0), m = then && ((chAt && n >= chAt) || (pauseAt && n >= pauseAt)) ? m1 : m0, pv = pvcs.has(n + 1); beats.push({ m, pv, n, slot: pv ? cpl : (m.irregular ? .7 + r() * .6 : 1) / m.rate }); }
      const unit = w / (beats.reduce((a, b) => a + b.slot + (b.pv ? 1 - cpl : 0), 0) + (pauseAt ? 1.4 : 0) + (sh.flat ? 1.5 : 0));
      const L = (dx, y) => { x += dx; pts.push(['L', x, base - y]); }, Q = (cx, cy, ex) => { pts.push(['Q', cx, cy, ex, base]); x = ex; };
      const idle = (w2, fib) => { if (fib) { const k = Math.max(2, Math.round(w2 / 1.1)); for (let i = 0; i < k; i++) L(w2 / k, A * .06 * (r() - .5) * 2); L(0, 0); } else L(w2, 0); };
      const qrs = (u, pp, kind, st) => {   /* the complex itself: its shape in this lead, and which way it mostly points (for the T wave) */
        if (kind === 'right' && /^V[12]$/.test(lead)) { L(u * .12, A * .3); L(u * .14, -A * .32); L(u * .26, A * .9); L(u * .3, st); return 1; }
        if (kind === 'right' && /^(V[56]|I|aVL)$/.test(lead)) { L(u * .1, -A * .08); L(u * .2, A * .8); L(u * .16, -A * .34); L(u * .42, st); return 1; }
        if (kind === 'left' && pp > .5) { L(u * .3, A * .72 * pp); L(u * .14, A * .55 * pp); L(u * .22, A * pp); L(u * .32, st); return 1; }
        if (pp < -.88) { L(u * .22, -A * .9); L(u * .14, -A); L(u * .5, st); return -1; }
        const R = A * clamp(.12 + .44 * (pp + 1), .12, 1), Sd = A * (.26 + .37 * (1 - pp)); L(u * .22, pp > .3 ? -A * .1 : 0); L(u * .4, R); L(u * .42, -Sd); L(u * .28, st); return R - Sd; };
      pts.push(['M', x, base]);
      beats.forEach((b, i) => { const m = b.m, len = unit * b.slot, u = unit / 10, xb = x; if (pauseAt && b.n === pauseAt) idle(unit * 1.4, m.fib);
        const wide = b.pv || m.wide, qk = b.pv ? 1.6 : wide ? 1.5 : .75, lead0 = b.pv ? .3 : 1, pw = b.pv ? 0 : 1.5, rw = (wide ? .6 : .9) + (wide ? 2.2 : 1.8) + (m.retro && !b.pv ? .44 : 0);
        const qs = Math.min(1, len * .55 / (u * qk * 1.32)), sq = clamp((len * .97 - u * qk * 1.32 * qs) / (u * (lead0 + pw + rw)), .25, 1 / Math.sqrt(m.rate)), v = u * sq;   /* QRS keeps its width (up to a little over half the cycle); the rest shrinks as a fast heart's does */
        idle(v * lead0, m.fib && !b.pv); if (!b.pv) { if (m.noP) idle(v * 1.5, m.fib); else { Q(x + v * .55, base - A * .2 * (m.pInv ? -1 : 1), x + v * 1.1); L(v * .4, 0); } }
        const kind = b.pv ? '' : m.bbb, pp = b.pv ? pol(lead, pvcAxis) : pol(lead, axis, kind || 'normal'), st = b.pv ? 0 : m.st, net = qrs(u * qk * qs, pp, kind, st);
        if (m.retro && !b.pv) { L(v * .22, st + A * .16); L(v * .22, st); }
        L(v * (wide ? .6 : .9), st); const ts = wide ? -Math.sign(net || 1) * Math.max(.8, Math.abs(tw)) : (pp < -.35 ? -1 : 1) * tw, tl = v * (wide ? 2.2 : 1.8);
        Q(x + tl / 2, base - st - A * .34 * ts * 2 + (st ? A * .1 : 0), x + tl); const left = xb + len - x; if (left > 0) idle(left, m.fib && !b.pv); if (b.pv) idle(unit * (1 - cpl), false); });
      if (x < x0 + w) L(x0 + w - x, 0);
      const k = x > x0 + w ? w / (x - x0) : 1, X = v => f1(x0 + (v - x0) * k); let d = ''; for (const q of pts) d += q[0] === 'M' ? 'M' + X(q[1]) + ' ' + f1(q[2]) : q[0] === 'L' ? 'L' + X(q[1]) + ' ' + f1(q[2]) : 'Q' + X(q[1]) + ' ' + f1(q[2]) + ' ' + X(q[3]) + ' ' + f1(q[4]);
      S(d, { speed: .45 }); if (!many) flowOn(d); if (lead) txt(x0 + 1.4, y0 + 3.4, lead, 1, 'start'); };
    const bpl = clamp(num(sh.beats_per_lead, Math.round(2 * Math.sqrt(rateOf(sh.rate)))), 1, 6), nb1 = clamp(Math.round(num(sh.beats, 3 * rateOf(sh.rate))), 1, 14);   /* a faster heart shows more beats in the same box */
    lay.forEach((row, i) => row.forEach((lead, j) => strip(bx + j * bw / row.length, by + i * rh, bw / row.length, rh, lead, twelve ? bpl : nb1, rows > 1 || !!lead, twelve ? j * bpl : 0)));
    if (rhythm) strip(bx, by + lay.length * rh, bw, rh, rhythm, clamp(Math.round(num(sh.beats, 4 * bpl)), 1, 20), true);
    if (sh.label) txt(bx + bw / 2, by + bh + 4, sh.label, sh.size); }
  /* a formula for a plot, checked before it is run: numbers, x, the usual signs and the names of Math */
  function mathFn(src) { src = str(src, 160).replace(/\^/g, '**').replace(/\bpi\b/gi, 'PI').replace(/(^|[(,=+\-*/%<>?:])\s*-\s*(?=[\w(.])/g, '$1(-1)*');   /* a leading minus as a mathematician writes it: -(x-1)^2 is -((x-1)^2), which JavaScript would refuse */ if (!src || /[^0-9a-zA-Z_+\-*/%().,<>=?:! \t]/.test(src)) return null; const names = src.match(/[a-zA-Z_][a-zA-Z_0-9]*/g) || []; for (const n of names) if (n !== 'x' && !(n in Math)) return null; try { const f = new Function('x', 'with (Math) { return (' + src + '); }'); f(1); return f; } catch (e) { return null; } }

  // ---------- charts: numbers drawn by the same hand. bar | hbar | line | dots
  const nice = v => { if (v <= 0) return 1; const e = Math.pow(10, Math.floor(Math.log10(v))), m = v / e; for (const k of [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m <= k) return k * e; return 10 * e; };
  const fmt = (v, unit, span) => { const a = Math.abs(v); let s = span && span < 20 && a >= 10 ? v.toFixed(span < 2 ? 2 : 1) : a >= 1e9 ? (v / 1e9).toFixed(a >= 1e10 ? 0 : 1) + 'B' : a >= 1e6 ? (v / 1e6).toFixed(a >= 1e7 ? 0 : 1) + 'M' : a >= 1e4 ? Math.round(v / 1e3) + 'k' : a >= 100 ? Math.round(v).toLocaleString() : (Math.round(v * 10) / 10).toString(); s = s.replace(/\.0(?=[BMk]|$)/, ''); unit = str(unit, 8); return unit === '$' || unit === '£' || unit === '€' ? unit + s : s + unit; };
  function chart(th) {
    const d = th.data, W = 100, H = 58; if (th.svg) th.svg.remove(); th.svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, class: 'sk ch' }); th.svg.style.aspectRatio = W + ' / ' + H; th.svg.style.setProperty('--ar', (W / H).toFixed(3)); th.svg.dataset.speed = .2; th.body.insertBefore(th.svg, th.body.firstChild);
    const g = sv('g', {}, th.svg), r = rng(th.id + 'chart'), ink = col('grey'), type = ['bar', 'hbar', 'line', 'dots'].includes(d.type) ? d.type : 'bar';
    const T = (x, y, t, size, c, anchor, delay) => { const e = sv('text', { x: f1(x), y: f1(y), fill: c || col('white'), 'font-size': size, 'text-anchor': anchor || 'middle', class: 'lbl' }, g); e.textContent = str(t, 40); if (!quick) { e.style.opacity = 0; e.style.setProperty('--o', 1); e.style.animation = 'fadein 380ms ' + (delay !== undefined ? delay : penTake(140)) + 'ms forwards'; } return e; };
    let series = Array.isArray(d.series) && d.series.length ? d.series.filter(s => s && Array.isArray(s.values)) : [{ name: '', values: Array.isArray(d.values) ? d.values : [], color: d.color }];
    series = series.slice(0, 5).map((s, i) => ({ name: str(s.name, 24), values: s.values.slice(0, 40).map(v => num(v, 0)), color: s.color || (series.length > 1 || !th.color ? CYCLE[(th.ci + i) % CYCLE.length] : th.color) }));
    const labels = (Array.isArray(d.labels) ? d.labels : []).map(v => str(v, 18)), n = Math.max(1, ...series.map(s => s.values.length)), all = series.flatMap(s => s.values), top = num(d.ymax, nice(Math.max(1e-9, ...all) * 1.08)), low = num(d.ymin, Math.min(0, ...all));
    const x0 = 9, x1 = 96, y0 = 46, y1 = 7, Y = v => y0 - (v - low) / (top - low || 1) * (y0 - y1);
    if (type === 'hbar') {
      const s = series[0], rowH = Math.min(9, (H - 8) / n), lx = 30; stroke(g, wline(lx, 3, lx, 4 + rowH * n, r, .6), ink, .4, {});
      s.values.forEach((v, i) => { const y = 4 + i * rowH, w = Math.max(.5, (v - low) / (top - low || 1) * (W - lx - 14)), c = col(d.highlight === i ? 'gold' : (Array.isArray(d.colors) && d.colors[i]) || s.color); T(lx - 2, y + rowH * .62, labels[i] || '', 3.1, col('white'), 'end');
        const bg = sv('g', {}, g); for (const q of wrect(lx, y + rowH * .18, w, rowH * .62, r, .5)) stroke(bg, q, c, .5, {}); const id = 'cp' + (++B.nAuto), cp = sv('clipPath', { id }, bg); sv('rect', { x: lx, y: y + rowH * .18, width: w, height: rowH * .62 }, cp); const hg = sv('g', { 'clip-path': 'url(#' + id + ')' }, bg); for (let t = -rowH; t < w; t += 2) stroke(hg, wline(lx + t, y + rowH * .8, lx + t + rowH * .62, y + rowH * .18, r, .4), c, .32, { opacity: .55, noglow: true, speed: 4 });
        T(lx + w + 1.6, y + rowH * .62, fmt(v, d.unit, top - low), 3.3, c, 'start'); });
    } else {
      stroke(g, wline(x0, y1 - 2, x0, y0 + .5, r, .6), ink, .4, {}); stroke(g, wline(x0 - .5, Y(low < 0 ? 0 : low), x1, Y(low < 0 ? 0 : low), r, .6), ink, .4, {});
      T(x0 - 1.4, y1 + .6, fmt(top, d.unit, top - low), 2.6, ink, 'end'); if (low < 0) T(x0 - 1.4, y0 + .6, fmt(low, d.unit, top - low), 2.6, ink, 'end');
      const X = i => type === 'bar' ? x0 + (i + .5) * (x1 - x0) / n : x0 + 3 + (n > 1 ? i / (n - 1) : .5) * (x1 - x0 - (series.some(s => s.name) ? clamp(4 + Math.max(...series.map(s => s.name.length)) * 1.45, 12, 26) : 5));
      const every = Math.ceil(n / (type === 'bar' ? 9 : 6)); labels.forEach((t, i) => { if (i % every === 0 || (i === n - 1 && (n - 1) % every >= every / 2)) T(X(i), y0 + 4.4, t, n > 6 ? 3.1 : 3.3, col('white'), 'middle', quick ? 0 : 200 + i * 40); });
      if (type === 'bar') {
        const gw = (x1 - x0) / n, bw = Math.min(11, gw * .68 / series.length);
        series.forEach((s, si) => s.values.forEach((v, i) => { const x = X(i) - bw * series.length / 2 + si * bw, yv = Y(v), yb = Y(Math.max(low, 0)), c = col(d.highlight === i ? 'gold' : (Array.isArray(d.colors) && d.colors[i]) || s.color), top2 = Math.min(yv, yb), hh = Math.max(.6, Math.abs(yb - yv));
          const bg = sv('g', {}, g); for (const q of wrect(x + bw * .08, top2, bw * .84, hh, r, .5)) stroke(bg, q, c, .5, {}); const id = 'cp' + (++B.nAuto), cp = sv('clipPath', { id }, bg); sv('rect', { x: x + bw * .08, y: top2, width: bw * .84, height: hh }, cp); const hg = sv('g', { 'clip-path': 'url(#' + id + ')' }, bg); for (let t = -hh; t < bw; t += 2) stroke(hg, wline(x + t, top2 + hh, x + t + hh, top2, r, .4), c, .32, { opacity: .55, noglow: true, speed: 4 });
          if (n * series.length <= 14) T(x + bw / 2, top2 - 1.4, fmt(v, d.unit, top - low), series.length > 1 ? 2.6 : 3.2, c); }));
      } else if (type === 'line') {
        const ends = series.map((s, si) => ({ si, y: s.values.length ? Y(s.values[s.values.length - 1]) : 0, h: s.name ? 7.6 : 3.8 })).sort((p, q) => p.y - q.y); for (let k = 1; k < ends.length; k++) ends[k].y = Math.max(ends[k].y, ends[k - 1].y + ends[k - 1].h); const over = ends.length ? Math.max(0, ends[ends.length - 1].y + 2.4 - y0) : 0; ends.forEach(q => q.y -= over); for (let k = 1; k < ends.length; k++) ends[k].y = Math.max(ends[k].y, ends[k - 1].y + ends[k - 1].h); const endY = {}; ends.forEach(q => endY[q.si] = q.y);
        series.forEach((s, si) => { const c = col(s.color), pts = s.values.map((v, i) => [X(i), Y(v)]); if (pts.length > 1) stroke(g, smooth(jit(pts, r, .35)), c, .7, { speed: .6 }); const e = pts[pts.length - 1]; if (e) { sv('circle', { cx: f1(e[0]), cy: f1(e[1]), r: 1, fill: c, class: 'dotf' }, g).style.animation = quick ? 'none' : 'pop 300ms ' + penTake(100) + 'ms both'; const ly = endY[si] + (s.name ? -1.2 : .9); if (Math.abs(ly - e[1]) > 2.2) stroke(g, 'M' + f1(e[0] + .9) + ' ' + f1(e[1]) + ' L' + f1(e[0] + 1.9) + ' ' + f1(ly - .9), c, .25, { opacity: .6, noglow: true }); T(e[0] + 2.2, ly, fmt(s.values[s.values.length - 1], d.unit, top - low), 3.3, c, 'start'); if (s.name) T(e[0] + 2.2, ly + 3.7, s.name, 2.8, c, 'start'); }
          if (pts.length && pts.length <= 12 && !s.name) { const b = pts[0]; T(b[0], b[1] - 2, fmt(s.values[0], d.unit, top - low), 2.7, c); } });
      } else {
        const pts = (Array.isArray(d.points) ? d.points : []).slice(0, 80).filter(q => Array.isArray(q)), xs = pts.map(q => num(q[0], 0)), ys = pts.map(q => num(q[1], 0)), xa = Math.min(...xs), xb = Math.max(...xs), yb = nice(Math.max(...ys) * 1.05), c = col(series[0].color);
        pts.forEach((q, i) => { const cx = x0 + 4 + (num(q[0], 0) - xa) / ((xb - xa) || 1) * (x1 - x0 - 8), cy = y0 - num(q[1], 0) / (yb || 1) * (y0 - y1); sv('circle', { cx: f1(cx), cy: f1(cy), r: 1, fill: c, class: 'dotf' }, g).style.animation = quick ? 'none' : 'pop 260ms ' + (penTake(30)) + 'ms both'; if (q[2]) T(cx + 1.6, cy - 1.2, q[2], 2.5, c, 'start'); });
        if (d.xlabel) T((x0 + x1) / 2, y0 + 4.4, d.xlabel, 3, ink); }
      if (d.ylabel) { const e = T(3, (y0 + y1) / 2, d.ylabel, 2.8, ink); e.setAttribute('transform', 'rotate(-90 3 ' + f1((y0 + y1) / 2) + ')'); }
    }
  }

  // ---------- things on a slide
  function slideNew(o) {
    const old = B.slides[B.cur], s = { n: B.slides.length + 1, things: {}, marks: [], links: [], colorAt: (B.slides.length * 2) % CYCLE.length };
    s.el = el('section', 'slide in'); s.head = el('header', '', s.el); s.ttl = sv('svg', { class: 'ttl' }, s.head); s.ttx = el('div', 'ttx txt', s.head); s.tun = sv('svg', { class: 'tun' }, s.head); s.head.dataset.n = B.slides.length + 1; s.kick = el('div', 'kick txt', s.head); s.flow = el('div', 'flow', s.el); s.canvas = el('div', 'canvas', s.flow); s.foot = el('footer', '', s.el); s.hl = sv('svg', { class: 'over hl' }, s.el); s.over = sv('svg', { class: 'over' }, s.el);   /* the marker's own layer, blended into the board as a whole (see .over.hl), under the other marks */ s.num = el('div', 'pageno', s.el); s.num.textContent = s.n; s.head.dataset.n = s.n;
    { const how = o && ['zoom', 'out', 'up', 'down', 'fade'].includes(o.how) ? o.how : ''; if (how) s.el.dataset.how = how; else delete s.el.dataset.how; if (old && old.el) { if (how) old.el.dataset.how = how; else delete old.el.dataset.how; } }   /* how one board gives way to the next: pushed through, pulled back from, lifted, or dissolved */
    document.getElementById('slides').appendChild(s.el); B.slides.push(s); showSlide(B.slides.length - 1, true); B.penAt = Math.max(B.penAt, now() + (quick ? 0 : 350));
    if (o && o.title) titleSet(s, o.title, o.color); if (o && o.kicker) write(s.kick, o.kicker, {});
    requestAnimationFrame(() => s.el.classList.remove('in')); return s;
  }
  function showSlide(i, live) { i = clamp(i, 0, B.slides.length - 1); if (live && i !== B.cur) endDetail(B.slides[B.cur]); B.slides.forEach((s, k) => { s.el.classList.toggle('cur', k === i); s.el.classList.toggle('past', k < i); s.el.classList.toggle('next', k > i); }); B.view = i; if (live) { B.cur = i; if (B.slides[i]) wakeSlide(B.slides[i]); } }
  const curS = () => B.slides[B.cur] || slideNew({});
  /* a heading, set the way the look sets one: the pen's joined-up script, or the look's own heading face, with what that look draws beneath it */
  function titleSet(s, text, c) {
    s.title = str(text, 80); if (c) s.tcx = c; const L = LK[theme]; s.tc = s.tcx || L.tcol || s.tc0 || (s.tc0 = CYCLE[s.colorAt % CYCLE.length]); s.head.classList.toggle('has', !!s.title);
    while (s.tun.firstChild) s.tun.removeChild(s.tun.firstChild); s.tun.style.width = '0';
    if (typed(s)) { script(s.ttl, '', ''); s.ttl.style.display = 'none'; s.ttx.style.display = 'block'; s.ttx.style.color = col(s.tc); write(s.ttx, s.title, { per: 28 });
      if (theme === 'kraft' && !s.tcx) [...s.ttx.querySelectorAll('.w')].forEach((w, i) => { w.style.color = col(L.cycle[i % L.cycle.length]); });
      if (theme === 'storybook') { const c0 = s.ttx.querySelector('.ch'); if (c0) { c0.classList.add('cap0'); c0.style.color = col('red'); } } }
    else { s.ttx.textContent = ''; s.ttx.style.display = 'none'; s.ttl.style.display = ''; script(s.ttl, s.title, col(s.tc)); }
    if (s.title && L.under) { const how = L.under, uc = col(L.ucol || s.tc), gen = (s.tgen = (s.tgen || 0) + 1); requestAnimationFrame(() => { if (gen !== s.tgen) return; const src = typed(s) ? s.ttx : s.ttl, fs = parseFloat(getComputedStyle(s.head).fontSize) || 16; let wpx = 0; if (typed(s)) { const ws = src.querySelectorAll('.w'); if (ws.length) wpx = ws[ws.length - 1].getBoundingClientRect().right - ws[0].getBoundingClientRect().left; } else wpx = src.getBoundingClientRect().width; if (!wpx) return;
      const W = wpx / fs * 10, r = rng('u' + s.title), g = sv('g', {}, s.tun); s.tun.setAttribute('viewBox', '-2 0 ' + f1(W + 8) + ' 9'); s.tun.style.width = f1((W + 8) / 10) + 'em'; s.tun.dataset.speed = .35; B.penAt = Math.max(B.penAt, now() + (quick ? 0 : s.title.length * 28 * .6));
      if (how === 'single') stroke(g, wline(0, 3, W + 2, 2.6, r, 1), uc, .5, {});
      else if (how === 'double') { stroke(g, wline(0, 2.4, W + 1, 2, r, 1.2), uc, .55, {}); stroke(g, wline(1.5, 5, W + 3, 4.7, r, 1.2), uc, .55, {}); }
      else if (how === 'squiggle' || how === 'zigzag') { const pts = [], step = how === 'zigzag' ? 5 : 4.2; for (let x = 0, i = 0; x <= W + 2; x += step, i++) pts.push([x, 3.4 + (i % 2 ? -1.5 : 1.5)]); let d = ''; if (how === 'zigzag') pts.forEach((q, i) => { d += (i ? 'L' : 'M') + f1(q[0]) + ' ' + f1(q[1]); }); else d = smooth(pts); stroke(g, d, uc, how === 'zigzag' ? .8 : .7, {}); }
      else if (how === 'flourish') stroke(g, smooth([[W * .08, 4], [W * .3, 2.6], [W * .55, 4.6], [W * .8, 2.8], [W + 2, 3.4], [W + 4.6, 1.6], [W + 3.2, .6], [W + 1.8, 2.4], [W + 4, 5.4]]), uc, .42, {});
    }); }
  }
  /* borrowed manners: any thing may be lettered in another face ("font"), sit on a slip of paper ("card": sticky | index | torn | tape, and small paper goods: tag | ticket | label | badge | stamp; veil: no card, only a soft wash of the board under the words, so a line over a drawing stays legible), or lean ("tilt" in degrees) */
  function dress(th, o) { if (o.font && FONTS[o.font]) { th.el.style.setProperty('--hand', FONTS[o.font]); th.el.style.setProperty('--loud', FONTS[o.font]); th.el.dataset.font = o.font; }
    if (o.card !== undefined) {
      th.el.classList.toggle('bottom-reply', o.card === 'veil' && o.at === 'bottom');
      const paper = ['tab', 'pennant', 'plaque', 'sticky', 'index', 'torn', 'tape', 'tag', 'ticket', 'label', 'badge'];
      for (const k of [...paper, 'veil', 'stamp']) th.el.classList.toggle('card-' + k, o.card === k);
      th.el.classList.toggle('card', paper.includes(o.card));
      // A stamp is ink on the board. Use its changing palette, even if the speaker switches looks.
      if (o.card === 'stamp') th.el.style.setProperty('--c', col(o.card_color || o.color || 'red'));
      else if (o.card_color || o.color) th.el.style.setProperty('--cardc', PAL.kraft[o.card_color || o.color] || '#ffe27a');
    }
    if (typeof o.tilt === 'number') th.el.style.setProperty('--tilt', clamp(o.tilt, -20, 20) + 'deg'); }
  const nextColor = s => CYCLE[(++s.colorAt) % CYCLE.length];

  function bullet(th, o) {   // the mark at the head of a point: a dot, a dash, a number in a ring, a tick, or a small doodle
    const b = th.bul; b.textContent = ''; const svg = sv('svg', { viewBox: '-1.2 -1.2 2.4 2.4', class: 'bsvg' }, b); svg.dataset.speed = .012; const g = sv('g', {}, svg), c = col(th.color), r = rng(th.id + 'b'), icon = str(o.icon !== undefined ? o.icon : (o.n !== undefined ? o.n : ''), 16);
    if (/^\d{1,2}$/.test(icon)) { stroke(g, wellipse(0, 0, .95, .95, r, .08), c, .13, {}); const t = sv('text', { x: 0, y: .42, 'text-anchor': 'middle', 'font-size': 1.25, fill: c, class: 'lbl' }, g); t.textContent = icon; }
    else if (icon === 'check' || icon === 'yes') stroke(g, 'M-.8 .05 L-.25 .7 L.9 -.75', c, .2, {});
    else if (icon === 'cross' || icon === 'no') { stroke(g, wline(-.7, -.7, .7, .7, r, .1), c, .2, {}); stroke(g, wline(.7, -.7, -.7, .7, r, .1), c, .2, {}); }
    else if (icon === '-' || icon === 'dash') stroke(g, wline(-.7, 0, .7, 0, r, .1), c, .2, {});
    else if (icon === 'arrow' || icon === '>') { stroke(g, wline(-.9, 0, .8, 0, r, .1), c, .18, {}); for (const d of whead(-.9, 0, .8, 0, r, .6)) stroke(g, d, c, .18, {}); }
    else if (icon && window.SCRIBE && icon !== 'dot') { svg.setAttribute('viewBox', '-1.25 -1.25 2.5 2.5'); for (const st of window.SCRIBE.doodle(icon)) { if (!st.length || st.nostroke) continue; let d = ''; for (let i = 0; i < st.length; i++) d += (i ? 'L' : 'M') + st[i][0].toFixed(3) + ' ' + (-st[i][1]).toFixed(3); stroke(g, d, c, .11, {}); } b.classList.add('doodle'); }
    else { const p = sv('path', { d: wellipse(0, 0, .34, .34, r, .1), fill: c, stroke: c, 'stroke-width': .12 }, g); if (!quick) { p.style.animation = 'pop 260ms ' + penTake(90) + 'ms both'; } }
  }
  function place(s, th, o) {   // the two things that do not sit on the canvas: a source goes along the foot, and a thing in a group stands among its others
    if (th.kind === 'cite') { s.foot.appendChild(th.el); return; }
    const g = s.things[o.in], host = g && g.kind === 'group' ? g.body : th.el.parentNode, beside = s.things[o.before] || s.things[o.after];
    if (beside && beside !== th && beside.el.parentNode === host) host.insertBefore(th.el, beside === s.things[o.before] ? beside.el : beside.el.nextSibling); else if (th.el.parentNode !== host) host.appendChild(th.el);
  }
  function add(o) {
    const s = curS(), id = str(o.id, 24) || ('a' + (++B.nAuto)); if (s.things[id] && s.things[id].going) erase(id, s); if (s.things[id]) return edit(Object.assign({}, o, { op: 'edit' }));
    if (o.kind === 'sketch' && o.svg && !o.shapes) o = Object.assign({}, o, { kind: 'art' });
    const th = { id, kind: o.kind, shapes: {}, nsh: 0 }; const parentTh = o.in && s.things[o.in]; th.color = o.color || (parentTh && parentTh.color) || (o.kind === 'group' || o.kind === 'big' || o.kind === 'chart' ? nextColor(s) : null); th.ci = s.colorAt;
    th.el = el('div', 'thing ' + o.kind); th.el.dataset.id = id; if (th.color) th.el.style.setProperty('--c', col(th.color)); dress(th, o);
    switch (o.kind) {
      case 'group': th.head = el('div', 'gh txt', th.el); th.body = el('div', 'gb', th.el); th.color = th.color || nextColor(s); th.el.style.setProperty('--c', col(th.color)); break;
      case 'point': th.bul = el('span', 'bul', th.el); th.pt = el('div', 'pt', th.el); th.txt = el('div', 'txt main', th.pt); th.sub = el('div', 'txt sub', th.pt); th.color = th.color || CYCLE[s.colorAt % CYCLE.length]; th.el.style.setProperty('--c', col(th.color)); break;
      case 'text': case 'formula': th.txt = el('div', 'txt main', th.el); if (o.size === 'small' || o.size === 'large') th.el.classList.add(o.size); if (o.kind === 'formula') { th.color = th.color || nextColor(s); th.el.style.setProperty('--c', col(th.color)); } break;
      case 'big': th.txt = el('div', 'txt main', th.el); th.sub = el('div', 'txt sub', th.el); break;
      case 'quote': th.q = el('span', 'qm', th.el); th.q.textContent = '“'; th.txt = el('div', 'txt main', th.el); th.sub = el('div', 'txt sub', th.el); break;
      case 'art': case 'model': th.body = el('figure', '', th.el); th.cap = el('figcaption', 'txt', th.body); break;
      case 'sketch': th.body = el('figure', '', th.el); th.cap = el('figcaption', 'txt', th.body); th.box = Array.isArray(o.box) && o.box.length === 2 ? [clamp(num(o.box[0], 100), 20, 400), clamp(num(o.box[1], 60), 10, 400)] : [100, 60]; if (o.size === 'small' || o.size === 'large') th.el.classList.add(o.size); break;
      case 'chart': th.body = el('figure', '', th.el); th.cap = el('figcaption', 'txt', th.body); th.src = el('div', 'txt source', th.body); th.data = {}; if (o.size === 'small' || o.size === 'large') th.el.classList.add(o.size); break;
      case 'steps': case 'timeline': case 'cycle': th.body = el('div', 'chain' + (o.kind === 'cycle' ? ' ring' : ''), th.el); th.items = []; break;
      case 'list': th.head = el('div', 'txt lhead', th.el); th.grid = el('div', 'rows', th.el); th.nums = []; break;
      case 'image': th.body = el('figure', 'finding', th.el); th.frame = el('div', 'frame', th.body); th.cap = el('figcaption', 'txt', th.body); th.credit = el('div', 'credit', th.body); pencil(th.frame); break;
      case 'cite': th.txt = el('div', 'txt main', th.el); break;
      default: return;
    }
    s.things[id] = th; const pic = o.kind === 'art' && o.on && s.things[str(o.on, 24)], onPic = !!(pic && pic.kind === 'image' && pic.free); if (onPic) { th.onPic = pic.id; th.over = true; th.el.classList.add('ovl'); th.el._th = th; picLay(pic).appendChild(th.el); } const fr = !onPic && o.kind !== 'cite' && !(o.in && s.things[o.in] && s.things[o.in].kind === 'group'); if (fr) { th.free = true; s.canvas.appendChild(th.el); setSize(th, o.kind === 'list' && !num(o.w, 0) && (o.rows || []).length > 9 ? { w: 152 } : o); } else if (!onPic) place(s, th, o); fill(s, th, o, true); if (fr && (o.kind === 'big' || o.kind === 'formula') && num(o.w, 0) && typeof o.size !== 'number' && !SIZES[o.size]) setSize(th, { w: o.w });   /* the width a big number is given is measured again once its words are in: measured empty, it was never made to fit and wrote across its neighbour */ if (fr) settle(s, th, o); th.born = Date.now(); if (fr && o.kind === 'big') [300, 900, 2600, 6000].forEach(ms => setTimeout(() => clearOf(s, th), ms)); if (onPic) ovMap(th);
    if (o.op === 'add' && num(o.life, 0) > 0) { th.brief = true; expireNote(s, th, o); }
    if (!quick) { th.el.classList.add('arrive'); setTimeout(() => th.el.classList.remove('arrive'), 600); }
    changed();
  }
  function pencil(host) { const p = sv('svg', { viewBox: '0 0 40 24', class: 'pencil' }, host), r = rng('p' + (++B.nAuto)); for (const d of wrect(2, 2, 36, 20, r, .6)) sv('path', { d, fill: 'none', stroke: col('grey'), 'stroke-width': .5, 'stroke-dasharray': '1.5 1.8', 'stroke-linecap': 'round' }, p); const sc = sv('path', { d: 'M12 13 q2 -5 4 0 t4 0 t4 0 t4 0', fill: 'none', stroke: col('grey'), 'stroke-width': .7, 'stroke-linecap': 'round', class: 'scrib' }, p); return p; }
  function fill(s, th, o, first) {   // sets or changes what a thing says and shows; the same for a new thing and an edited one
    const has = k => o[k] !== undefined && o[k] !== null;
    if (has('color') && !first) { th.color = o.color; th.el.style.setProperty('--c', col(o.color)); }
    switch (th.kind) {
      case 'group': if (has('title') || has('text')) { th.title = str(has('title') ? o.title : o.text, 80); write(th.head, th.title, {}); if (!th.rule && th.title) { th.rule = true; markAdd(s, { on: th.id, how: 'underline', part: 'head', auto: true, color: th.color }); } } break;
      case 'point': if (first || has('icon') || has('n') || (has('color') && !first)) bullet(th, has('icon') || has('n') ? o : { icon: th.icon }); if (has('icon') || has('n')) th.icon = has('icon') ? o.icon : o.n;
        if (has('text')) rewrite(s, th, th.txt, o.text, o); if (has('sub')) write(th.sub, o.sub, { per: 16 }); th.el.classList.toggle('stub', !th.txt.textContent.trim()); break;
      case 'text': case 'cite': case 'formula': if (has('pen')) th.pen = !!o.pen; if (has('text')) rewrite(s, th, th.txt, o.text, th.pen ? Object.assign({}, o, { pen: true }) : o); break;
      case 'big': if (has('text') && has('from') && !quick) { quick = true; try { rewrite(s, th, th.txt, o.text, Object.assign({ per: 55 }, o)); } finally { quick = false; } countUp(th.txt, str(o.text, 80), num(o.from, 0), clamp(num(o.dur, 1.6), .3, 12)); } else if (has('text')) rewrite(s, th, th.txt, o.text, Object.assign({ per: 55 }, o)); if (has('caption') || has('sub')) write(th.sub, has('caption') ? o.caption : o.sub, {}); break;
      case 'quote': if (has('text')) rewrite(s, th, th.txt, o.text, o); if (has('by')) write(th.sub, '— ' + str(o.by, 80), {}); break;
      case 'art': if (has('svg')) artDraw(th, o); if (has('caption')) write(th.cap, o.caption, { per: 16 }); break;
      case 'model': if (Array.isArray(o.parts)) modelBuild(th, o); if (has('caption')) write(th.cap, o.caption, { per: 16 }); break;
      case 'sketch': if (has('caption')) write(th.cap, o.caption, { per: 16 }); if (Array.isArray(o.shapes)) { ensureSketch(th); for (const sh of o.shapes.slice(0, 60)) shape(th, sh, th.nsh++); } break;
      case 'chart': { let redraw = first; for (const k of ['type', 'labels', 'values', 'series', 'points', 'unit', 'ymax', 'ymin', 'highlight', 'colors', 'xlabel', 'ylabel']) if (has(k)) { th.data[k] = o[k]; redraw = true; } if (has('color')) th.data.color = o.color; if (redraw) chart(th); if (has('title') || has('caption')) write(th.cap, has('title') ? o.title : o.caption, { per: 16 }); if (has('source')) write(th.src, str(o.source, 120), { per: 10 }); break; }
      case 'steps': case 'timeline': case 'cycle': if (Array.isArray(o.items)) chain(s, th, o.items.slice(0, 8), o); if (th.kind === 'cycle' && has('center')) { let c = th.body.querySelector('.hub'); if (!c) c = el('div', 'txt hub', th.body); write(c, str(o.center, 40), {}); } break;
      case 'list': if (has('title')) write(th.head, str(o.title, 80), {}); for (const k of ['cols', 'numbers', 'size', 'bars']) if (has(k)) th['l_' + k] = o[k]; if (Array.isArray(o.rows)) rowsSet(s, th, o.rows, o.named || [], first); else rowsFit(s, th); break;
      case 'image': if (has('drift')) th.drift = o.drift; if (has('drift_s')) th.driftS = o.drift_s; if (has('ratio') && th.free) th.frame.style.aspectRatio = clamp(num(o.ratio, 1.4), .4, 3); if (has('src') && /^(pic|ref)\//.test(o.src)) { const img = new Image(); img.onload = () => { th.body.classList.remove('finding'); for (const c of Array.from(th.frame.childNodes)) if (c !== th.lay) c.remove(); const cr = Array.isArray(o.crop) && o.crop.length === 4 ? o.crop.map(v => clamp(num(v, 0), 0, 1)) : null; if (cr && cr[2] > .01 && cr[3] > .01) { /* a region of a page lifted out: the picture is set inside a window onto it */ const cut = el('div', 'cut', th.frame); cut.style.cssText = 'position:relative;overflow:hidden;width:100%;height:100%'; img.style.cssText = 'position:absolute;max-width:none;object-fit:fill;width:' + (100 / cr[2]).toFixed(3) + '%;height:' + (100 / cr[3]).toFixed(3) + '%;left:' + (-100 * cr[0] / cr[2]).toFixed(3) + '%;top:' + (-100 * cr[1] / cr[3]).toFixed(3) + '%'; cut.appendChild(img); } else if (th.free) { const cut = el('div', 'cut whole', th.frame); cut.style.cssText = 'position:relative;overflow:hidden;width:100%;height:100%'; cut.appendChild(img); } else th.frame.appendChild(img); if (th.free) picWin(th, img, cr, has('ratio')); if (th.drift && !quick) { const dr = Array.isArray(th.drift) ? th.drift : [], box = th.win || img.parentElement, kf = [{ transform: 'scale(1)' }, { transform: 'scale(' + clamp(num(dr[2], 1.1), 1, 1.6) + ') translate(' + clamp(num(dr[0], -1.5), -12, 12) + '%, ' + clamp(num(dr[1], -1), -12, 12) + '%)' }]; box.style.overflow = 'hidden'; for (const e of [img, th.lay]) { if (!e) continue; try { e.animate(kf, { duration: clamp(num(th.driftS, 14), 3, 60) * 1000, fill: 'forwards', easing: 'ease-out', composite: 'add' }); } catch (er) {} } }   /* a slow push-in, as a film holds on a still: it settles and stays */ th.body.classList.toggle('framed', !!o.framed); th.el.style.setProperty('--tilt', ((rng(th.id)() - .5) * 3.4).toFixed(2) + 'deg'); changed(); }; img.alt = ''; img.src = o.src; } if (has('byline') || has('credit') || has('src')) th.credit.textContent = str(has('byline') ? o.byline : o.credit, 80); if (has('caption')) write(th.cap, o.caption, { per: 16 }); break;
    }
  }
  function rewrite(s, th, node, text, o) {   // new words for a thing that already has some: the old are rubbed out, or (keep_old) struck through and left beside the new
    const old = node.textContent; if (!old.trim()) return write(node, text, o);
    if (o.keep_old) { let was = th.pt ? th.pt.querySelector('.was') : th.el.querySelector('.was'); if (!was) { was = el('span', 'txt was'); node.parentNode.insertBefore(was, node); } was.textContent = old; was.classList.remove('struck'); void was.offsetWidth; was.classList.add('struck'); return write(node, text, o); }
    if (quick) return write(node, text, o);
    node.classList.add('rub'); const d = penTake(260); setTimeout(() => { node.classList.remove('rub'); write(node, text, Object.assign({ delay: 0 }, o)); changed(); }, d + 240);
  }
  function chain(s, th, items, o) {   // steps in a row with arrows between, or dated moments along a line
    for (const m of s.links.filter(l => l.auto === th.id)) m.g.remove(); s.links = s.links.filter(l => l.auto !== th.id); for (const m of s.marks.filter(l => l.auto === th.id)) m.g.remove(); s.marks = s.marks.filter(l => l.auto !== th.id);
    th.body.textContent = ''; th.items = []; const tl = th.kind === 'timeline'; th.body.dataset.n = items.length;
    items.forEach((it, i) => { const e = el('div', 'link-item' + (tl ? ' tli' : ''), th.body), c = (o.colors && o.colors[i]) || th.color || 'white'; e.style.setProperty('--c', col(c)); e.dataset.id = th.id + '.' + i;
      if (tl) { const when = el('div', 'txt when', e), dot = el('span', 'tdot', e), what = el('div', 'txt what', e); write(when, Array.isArray(it) ? it[0] : (it && it.when) || '', {}); write(what, Array.isArray(it) ? it[1] : (it && it.text) || str(it), { per: 16 }); }
      else { const t = el('div', 'txt', e), text = Array.isArray(it) ? it.join(' ') : (it && it.text) || str(it); write(t, text, {}); e.classList.toggle('stub', !text.trim()); markAdd(s, { el: e, how: 'box', auto: th.id, color: c }); }
      th.items.push(e); });
    const yrs = tl ? th.items.map(e => +(e.querySelector('.when').textContent.match(/\b\d{3,4}\b/) || [])[0]) : [], n = yrs.length;
    if (n > 2 && yrs.every((y, i) => y > (i ? yrs[i - 1] : 0))) {   /* years stand where they fall in time, never closer than two thirds of an even step so that their words have room */
      let g = yrs.slice(1).map((y, i) => (y - yrs[i]) / (yrs[n - 1] - yrs[0]) * (n - 1)), low = .67;
      for (let k = 0; k < n; k++) { const wide = g.filter(v => v > low), spare = n - 1 - low * (n - 1 - wide.length), sum = wide.reduce((a, b) => a + b, 0); if (!wide.length) break; g = g.map(v => v > low ? v * spare / sum : low); }
      let at = 0; th.items.forEach((e, i) => { if (i) at += g[i - 1]; e.style.position = 'relative'; e.style.left = f1((at - i) * 100 / n) + '%'; }); }
    if (tl) markAdd(s, { els: th.items.map(e => e.querySelector('.tdot')), how: 'thread', auto: th.id, color: 'grey' });
    else for (let i = 0; i + 1 < th.items.length; i++) linkAdd(s, { a: th.items[i], b: th.items[i + 1], auto: th.id, color: 'grey' });
    if (th.kind === 'cycle') { const n = th.items.length; th.items.forEach((e, i) => { const a = -Math.PI / 2 + i / n * Math.PI * 2; e.style.left = (50 + Math.cos(a) * 37).toFixed(1) + '%'; e.style.top = (50 + Math.sin(a) * 38).toFixed(1) + '%'; }); for (const l of s.links.filter(q => q.auto === th.id)) l.bend = .18; if (n > 1) linkAdd(s, { a: th.items[n - 1], b: th.items[0], auto: th.id, color: 'grey', bend: .18 }); return; }
    if (o.loop && !tl && th.items.length > 2) linkAdd(s, { a: th.items[th.items.length - 1], b: th.items[0], auto: th.id, color: 'grey', bend: 1 });
  }
  /* An ordered list. The numbers belong to the places and the rows to their names, so a new order is seen to happen: each row that has moved
     glides from where it was; the ones it was about pass in front, and say for a few seconds how far they came. */
  const ROWSAYS = ['text', 'by', 'maybe', 'value', 'note'];
  function rowsSet(s, th, rows, named, first) {
    const was = {}, box = e => { const r = e.getBoundingClientRect(); return [r.left, r.top]; }, old = th.order || [], ids = rows.map(r => r.id), still = quick || first;
    if (!still) { for (const id of old) if (th.shapes[id]) was[id] = box(th.shapes[id]); th.nums.forEach((e, i) => { was['#' + i] = box(e); }); }
    for (const id of old) if (!ids.includes(id) && th.shapes[id]) { th.shapes[id].remove(); delete th.shapes[id]; }
    if (!first && old.some(id => !ids.includes(id))) { markSweep(s); const lost = l => [l.from, l.to].some(r => typeof r === 'string' && r.startsWith(th.id + '.') && !ids.includes(r.slice(th.id.length + 1))); for (const l of s.links.filter(lost)) { l.g.classList.add('gone'); const g = l.g; setTimeout(() => g.remove(), 400); } s.links = s.links.filter(l => !lost(l)); }   /* what was drawn on a row that has gone goes with it */
    for (const r of rows) {
      let e = th.shapes[r.id];
      if (!e) { e = th.shapes[r.id] = el('div', 'row', th.grid); e.dataset.sid = r.id; e.says = {}; for (const k of ROWSAYS) e[k + 'El'] = el('span', 'txt r' + k, e); e.bar = el('span', 'rbar', e); e.chip = el('span', 'rchip', e); if (!still) e.classList.add('rnew'); }
      for (const k of ROWSAYS) { const v = str(r[k], 160); if (v === (e.says[k] || '')) continue; if (e.says[k] && v && !quick) rewrite(s, th, e[k + 'El'], v, { per: 16 }); else write(e[k + 'El'], v, { per: 16 }); e.says[k] = v; }
      e.classList.toggle('done', !!r.done); e.classList.toggle('lone', !r.by && !r.value); e.at = parseFloat(String(r.value || '').replace(/[^\d.-]/g, '')) || 0; if (r.color) e.style.setProperty('--rc', col(r.color)); else e.style.removeProperty('--rc');
    }
    { const most = Math.max(/%/.test(rows.map(r => r.value).join()) ? 100 : 0, ...rows.map(r => th.shapes[r.id].at)) || 1; for (const r of rows) { const e = th.shapes[r.id]; e.bar.style.display = th.l_bars ? '' : 'none'; if (th.l_bars) { void e.offsetWidth; e.bar.style.width = f1(clamp(e.at / most, 0, 1) * 100) + '%'; } } }
    th.order = ids; rowsFit(s, th); changed(); if (still) return;
    const wide = th.grid.getBoundingClientRect().width, scale = wide / (th.grid.offsetWidth || 1) || 1, glide = (e, from, dur, bulge) => { const b = box(e), dx = (from[0] - b[0]) / scale, dy = (from[1] - b[1]) / scale, at = (f, x) => 'translate(' + f1(dx * f + x) + 'px,' + f1(dy * f) + 'px)'; if (Math.abs(dx) + Math.abs(dy) < 1) return; e.animate([{ transform: at(1, 0) }, { transform: at(.5, bulge), offset: .5 }, { transform: at(0, 0) }], { duration: dur, easing: 'cubic-bezier(.45, .05, .25, 1)' }).onfinish = () => { e.style.zIndex = ''; changed(); }; };
    ids.forEach((id, i) => { const e = th.shapes[id], from = old.indexOf(id), up = from - i, about = named.includes(id); if (from < 0) return; if (about) e.style.zIndex = 3; glide(e, was[id], about ? 1250 : 900, about ? Math.sign(up) * wide / scale * .025 : 0);
      if (up && about) { e.chip.textContent = (up > 0 ? '\u2191' : '\u2193') + Math.abs(up); e.chip.style.color = col(up > 0 ? 'mint' : 'grey'); e.classList.add('moved'); clearTimeout(e.chipT); e.chipT = setTimeout(() => e.classList.remove('moved'), 7000); } });
    th.nums.forEach((e, i) => { if (was['#' + i]) glide(e, was['#' + i], 900, 0); });
  }
  function rowsFit(s, th) {   /* where each row stands, and the largest writing that keeps the whole list on the board */
    const n = (th.order || []).length; if (!n || !th.el.isConnected) return; const cols = clamp(Math.round(num(th.l_cols, n > 9 && (th.wU || 0) > 84 ? 2 : 1)), 1, 3), per = Math.ceil(n / cols), g = th.grid, plain = th.l_numbers === false;
    g.style.gridTemplateColumns = 'repeat(' + cols + ', auto minmax(0, 1fr))'; while (th.nums.length < n) th.nums.push(el('span', 'txt rnum', g)); while (th.nums.length > n) th.nums.pop().remove();
    th.nums.forEach((e, i) => { e.style.gridColumn = 2 * Math.floor(i / per) + 1; e.style.gridRow = i % per + 1; e.style.paddingLeft = i >= per ? '1.2em' : ''; e.textContent = plain ? '\u2022' : String(i + 1); });
    th.order.forEach((id, i) => { const e = th.shapes[id]; e.style.gridColumn = 2 * Math.floor(i / per) + 2; e.style.gridRow = i % per + 1; }); g.classList.toggle('valued', th.order.some(id => th.shapes[id].says.value));
    const em = parseFloat(getComputedStyle(th.el).fontSize) || 1, u = s.canvas.clientWidth / BW, k = SIZES[th.l_size] || num(th.l_size, 1), room = BH - Math.max(th.y || 0, s.title ? 15 : 4) - 4 - (th.head.textContent ? 7 : 0);
    for (let U = clamp((n < 6 ? 5.6 : 4.4) * k * clamp((th.wU || 74) / cols / 84, 1, 1.6), 2.2, 9); U >= 2.1; U *= .94) { g.style.fontSize = (U * u / em).toFixed(3) + 'em'; if (g.offsetHeight / u <= room) break; }
  }
  function find(s, id) {   /* a thing, or a named part of one as "DRAWING.PART". A part belongs to its drawing, so two drawings' "yr" never meet: a bare name is a stroke on the board itself, or a part that only one drawing has */
    if (!id) return null; id = String(id); const th = s.things[id]; if (th) return th; const dot = id.indexOf('.');
    if (dot > 0) { const t = s.things[id.slice(0, dot)], pn = id.slice(dot + 1); if (!t || !t.shapes) return null; if (t.shapes[pn]) return { shape: t.shapes[pn], of: t, pn }; const like = Object.keys(t.shapes).filter(k => k.startsWith(pn + '-')); return like.length === 1 ? { shape: t.shapes[like[0]], of: t, pn: like[0] } : null; }   /* "us.cheyenne" is Cheyenne, Wyoming when the map has no other */
    const b = s.things.board; if (b && b.shapes[id]) return { shape: b.shapes[id], of: b, pn: id };
    const hit = Object.values(s.things).filter(t => t.shapes && t.shapes[id]); return hit.length === 1 ? { shape: hit[0].shapes[id], of: hit[0], pn: id } : null; }
  function edit(o) { const s = curS(), th = s.things[o.id]; if (!th) return; dress(th, o); fill(s, th, o, false); if (o.in !== undefined || o.before || o.after) place(s, th, o); changed(); }
  function swap(s, th, o) {   // a placeholder becomes the real thing, in the same place
    const mark = document.createComment(''); th.el.parentNode.insertBefore(mark, th.el); th.el.remove(); delete s.things[th.id]; add(Object.assign({}, o, { op: 'add', id: th.id })); const n = s.things[th.id]; if (n && mark.parentNode) mark.parentNode.insertBefore(n.el, mark); mark.remove(); changed();
  }
  // A temporary note belongs to this object, even if the audience turns
  // the page or the author reuses its name before the fade finishes.
  function expireNote(slide, th, op) {
    const id = th.id, leave = ['fade', 'peel', 'slide', 'rub', 'sink'].includes(op.leave) ? op.leave : op.card ? 'peel' : 'fade';
    const owner = () => B.slides[slide.n - 1] === slide && (slide.things[id] === th ? slide : B.slides.find(s => s.things[id] === th));
    setTimeout(() => {
      const s = owner();
      if (!s) return;
      if (leave === 'rub') { erase(id, s); return; }
      th.el.classList.add('leave-' + leave);
      setTimeout(() => {
        const current = owner();
        if (!current) return;
        const was = quick;
        quick = true;
        try { erase(id, current); } finally { quick = was; }
      }, leave === 'sink' ? 1650 : 950);
    }, clamp(num(op.life, 6), 1, 120) * 1000);
  }
  function erase(id, s = curS()) {
    const f = find(s, id); if (!f) { const l = s.links.find(q => q.id === id); if (l) { l.g.classList.add('gone'); setTimeout(() => l.g.remove(), 400); s.links = s.links.filter(q => q !== l); } return; }
    if (f.shape) { const sh = f.shape, was = m => (m.on && find(s, m.on) && find(s, m.on).shape === sh) || (m.from && [m.from, m.to].some(q => { const g = find(s, q); return g && g.shape === sh; })); for (const m of s.marks.filter(was).concat(s.links.filter(was))) { m.g.classList.add('gone'); const g = m.g; setTimeout(() => g.remove(), 400); } s.marks = s.marks.filter(m => !was(m)); s.links = s.links.filter(m => !was(m));
      const host = sh._w || sh; host.classList.add('gone'); setTimeout(() => host.remove(), quick ? 0 : 450); delete f.of.shapes[f.pn]; return; }
    const th = f, e = th.el; if (th.free && th.x !== undefined && id !== 'board') { inkGo(s, [th.x, th.y].concat(sizeU(s, th))); if (th.tucked) setTimeout(() => shelve(s), 0); } delete s.things[id]; for (const k in s.things) if (e.contains(s.things[k].el)) delete s.things[k];
    const gone = m => (m.on && !find(s, m.on) && !m.el) || (m.el && e.contains(m.el)) || (m.a && (e.contains(m.a) || e.contains(m.b))) || (m.from && (!find(s, m.from) || !find(s, m.to)));
    for (const m of s.marks.filter(gone).concat(s.links.filter(gone))) { m.g.classList.add('gone'); setTimeout(() => m.g.remove(), 400); } s.marks = s.marks.filter(m => !gone(m)); s.links = s.links.filter(m => !gone(m));
    if (s.lastT === th) s.lastT = null;
    if (quick) { e.remove(); if (th.free) regrow(s); changed(); return; }
    if (th.free) { e.classList.add('rubout'); setTimeout(() => { e.remove(); regrow(s); changed(); }, 560); changed(); return; }
    e.classList.add('gone'); setTimeout(() => { e.style.height = e.offsetHeight + 'px'; e.style.width = e.classList.contains('group') ? e.offsetWidth + 'px' : ''; void e.offsetHeight; e.classList.add('fold'); setTimeout(() => { e.remove(); changed(); }, 330); }, 320);
  }

  // ---------- the free board. A thing sits where it is put (the board is 160 wide by 90 tall), can be moved, shrunk into a corner, rubbed out or swapped,
  // and the page keeps things off one another and tells the author what it can see is wrong.
  const BW = 160, BH = 90, BLOCKS = ['sketch', 'art', 'model', 'chart', 'image', 'cycle', 'steps', 'timeline', 'list', 'group'], FREEW = { list: 74, text: 64, point: 56, big: 70, formula: 80, quote: 62, sketch: 64, art: 64, model: 50, chart: 62, image: 40, cycle: 62, steps: 120, timeline: 130, group: 48 }, SIZES = { tiny: .74, small: .84, normal: 1, large: 1.4, huge: 2 }, ZONES = ['top left', 'top', 'top right', 'left', 'centre', 'right', 'bottom left', 'bottom', 'bottom right'];
  const pct = (v, of) => (v / of * 100).toFixed(2) + '%';
  const sizeU = (s, th) => th.zU && th.zT > now() ? th.zU : [th.el.offsetWidth / (s.canvas.clientWidth || 1) * BW, th.el.offsetHeight / (s.canvas.clientHeight || 1) * BH];
  function rectU(s, id) {   /* where a thing, or a named part of a drawing, is on the board, in board units */
    const th = s.things[id]; if (th && th.free) { const z = sizeU(s, th); return [th.x, th.y, z[0], z[1]]; }
    const f = find(s, id), e = f && (f.shape || f.el); if (!e) return null; const c = s.canvas.getBoundingClientRect(), r = e.getBoundingClientRect(); if (!c.width || !(r.width || r.height)) return null;   /* a straight vertical or level stroke has no width or no height, and is still a place */ return [(r.left - c.left) / c.width * BW, (r.top - c.top) / c.height * BH, r.width / c.width * BW, r.height / c.height * BH]; }
  const here = (s, th, any) => { if (!th || !th.free || th.x === undefined || th.id === 'board') return true; const z = sizeU(s, th); return any ? th.x < BW && th.y < BH && th.x + z[0] > 0 && th.y + z[1] > 0 : th.x + z[0] / 2 >= 0 && th.x + z[0] / 2 <= BW && th.y + z[1] / 2 >= 0 && th.y + z[1] / 2 <= BH; };   /* in the frame the room sees: its middle (or, with any, a part of it) */
  const gbox = g => { const q = g.getBBox(), d = g._d || [0, 0]; return { x: q.x + d[0], y: q.y + d[1], width: q.width, height: q.height, d }; };   /* a stroke on the board, where it now stands after the view has moved */
  function obstacles(s, but, ink, label) { const out = []; for (const k in s.things) { const t = s.things[k]; if (t === but || !t.free || t.over || t.going || !here(s, t, true) || (but && t.lab && t.lab.of === but.id)) continue; const z = sizeU(s, t); out.push([t.x, t.y, z[0], z[1], k]); }
    if (s.title) { const c = s.canvas.getBoundingClientRect(), r = (typed(s) ? s.head : s.ttl).getBoundingClientRect(); if (c.width && r.width) out.push([(r.left - c.left) / c.width * BW, (r.top - c.top) / c.height * BH, r.width / c.width * BW, r.height / c.height * BH + 1, 'the title']); }
    const b = ink && s.things.board; if (b && b.g) for (const g of b.g.children) { if (g.dataset.thin || g.classList.contains('gone')) continue;
      if (label && g._interior) {
        const [x, y, w, h] = g._interior, [dx, dy] = g._d || [0, 0];
        const left = label[0] - x - dx, top = label[1] - y - dy;
        const right = left + label[2], bottom = top + label[3];
        // Only a label crossing the outline collides. The wobble of an adjacent
        // outline must not push a label out of its own frame.
        if (w > 0 && h > 0 && (right <= 0 || left >= w || bottom <= 0 || top >= h ||
            (left >= 0 && top >= 0 && right <= w && bottom <= h))) continue;
      }
      let q; try { q = gbox(g); } catch (e) { continue; } if (q.x > BW || q.y > BH || q.x + q.width < 0 || q.y + q.height < 0) continue; if (q.width > 2 && q.height > 2 && q.width * q.height < BW * BH * .4) out.push([q.x, q.y, q.width, q.height, g.dataset.sid || 'a stroke']); } return out; }
  function spot(s, th, o, w, h) {   /* the place for a thing of this size: where it was asked for ("top right", "right of a1", [x, y]), or where the hand would naturally go next; then the nearest place clear of everything else */
    let at = o.at, near = o.near, side = o.side, want = null, ink = true;
    if (typeof at === 'string') { const m = at.trim().match(/^(right of|left of|under|below|beneath|above|over|beside|next to|near)\s+(\S+)$/i); if (m) { near = m[2]; side = { 'right of': 'right', 'left of': 'left', under: 'below', below: 'below', beneath: 'below', above: 'above', over: 'above' }[m[1].toLowerCase()] || 'right'; at = null; } }
    if (o.at !== undefined && th.lab && !(near && String(near).includes('.'))) delete th.lab;   /* sent somewhere else on purpose: no longer kept beside a part */
    if (near && !o.over && !BLOCKS.includes(th.kind) && String(near).includes('.')) { const ps = partSpot(s, th, str(near, 40), side, w, h); if (ps) { th.ask = { at, near, side }; return ps; } }
    if (near) { const b = rectU(s, str(near, 40)) || (String(near).includes('.') ? rectU(s, str(near, 40).split('.')[0]) : null); if (b) {   /* a part not drawn yet (sent in the same turn, still under the pen): beside its drawing */ side = side || 'right'; want = side === 'left' ? [b[0] - w - 3, h <= b[3] ? b[1] + (b[3] - h) / 2 : b[1]] : side === 'below' ? [w <= b[2] ? b[0] + (b[2] - w) / 2 : b[0], b[1] + b[3] + 1.6] : side === 'above' ? [w <= b[2] ? b[0] + (b[2] - w) / 2 : b[0], b[1] - h - 1.6] : [b[0] + b[2] + 3, h <= b[3] ? b[1] + (b[3] - h) / 2 : b[1]]; ink = false; } }
    if (!want && Array.isArray(at) && at.length >= 2) { want = [num(at[0], 2), num(at[1], 2)]; ink = false; }
    if (!want && typeof at === 'string' && at.trim()) { const a = at.toLowerCase(); want = [/left/.test(a) ? 3 : /right/.test(a) ? BW - w - 3 : (BW - w) / 2, /top/.test(a) ? (s.title && /left/.test(a) ? 11 : 3) : /bottom/.test(a) ? BH - h - 3 : (BH - h) / 2]; }
    if (!want && th.x !== undefined) want = [th.x, th.y];
    if (o.ink) ink = true;
    if (o.at !== undefined || o.near) th.ask = { at, near, side };   /* where the hand asked for it, kept: whatever later moves it (the board keeping things clear) keeps it on the side asked for, so two pictures sent as a pair never trade places */
    const ak = th.ask || {}, akb = ak.near ? rectU(s, str(ak.near, 24)) : null, aks = typeof ak.at === 'string' ? ak.at.toLowerCase() : '', ok = (x, y) => (!akb || (ak.side === 'left' ? x + w <= akb[0] + akb[2] * .5 : ak.side === 'below' ? y >= akb[1] + akb[3] * .5 : ak.side === 'above' ? y + h <= akb[1] + akb[3] * .5 : x >= akb[0] + akb[2] * .5)) && (!aks || ((!/left/.test(aks) || x + w / 2 <= BW * .42) && (!/right/.test(aks) || x + w / 2 >= BW * .58) && (!/top/.test(aks) || y + h / 2 <= BH * .45) && (!/bottom/.test(aks) || y + h / 2 >= BH * .55)));
    const obs = obstacles(s, th, ink).filter(q => !(BLOCKS.includes(th.kind) && o.at !== undefined && !near && s.things[q[4]] && !BLOCKS.includes(s.things[q[4]].kind))), over = (x, y) =>   /* a picture put at a place takes it: writing there steps aside (the board's keep-clear moves the smaller), rather than the picture sliding onto the next picture */ { let ov = 0; for (const q of obs) { const ix = Math.min(x + w + 1.6, q[0] + q[2]) - Math.max(x - 1.6, q[0]), iy = Math.min(y + h + .9, q[1] + q[3]) - Math.max(y - .9, q[1]); if (ix > 0 && iy > 0 && ix * iy > .06 * Math.min(w * h, q[2] * q[3])) ov += ix * iy; } return ov; }, cl = (x, y) => [clamp(x, 1, Math.max(1, BW - w - 1)), clamp(y, 1, Math.max(1, BH - h - 1))];
    if (!want) {   /* nowhere asked for: words go under the last words, pictures to the open side, and otherwise down the board a column at a time as a teacher fills one */
      const last = s.lastT && s.things[s.lastT.id] === s.lastT && !s.lastT.tucked ? rectU(s, s.lastT.id) : null;
      if (!BLOCKS.includes(th.kind) && last && last[1] + last[3] + 1.2 + h <= BH - 1 && !over(last[0], last[1] + last[3] + 1.2)) return [last[0], last[1] + last[3] + 1.2];
      if (BLOCKS.includes(th.kind)) want = [obs.length ? BW - w - 4 : (BW - w) / 2, (BH - h) / 2];
      else { for (let x = 3; x <= BW - w - 1; x += 5) for (let y = s.title ? 11 : 3; y <= BH - h - 1; y += 2.5) if (!over(x, y)) return [x, y]; want = [3, 3]; } }
    if (o.aside && !near && !Array.isArray(at)) {   /* an aside (Tom's written reply, the drop of ink that says he heard): a passing line that takes no part in the layout. It goes along the foot of the board, or to the clearest place near it, over whatever is there, and nothing is moved for it; so there is always somewhere to answer, however full the board */
      th.over = true; th.passing = true; th.aside = true; th.el.style.zIndex = 6; th.el.classList.add('aside');
      [w, h] = sizeU(s, th);   // the padded background can wrap a reply onto another line
      const top = s.title ? 10 : 2, oth = Object.values(s.things).filter(q => q !== th && q.aside && q.x !== undefined && q.el && q.el.isConnected && !q.el.classList.contains('gone')).map(q => { const z = sizeU(s, q); return [q.x, q.y, z[0], z[1]]; }),
        cost = p => 3 * over(p[0], p[1]) + oth.reduce((n, q) => { const ix = Math.min(p[0] + w, q[0] + q[2]) - Math.max(p[0], q[0]), iy = Math.min(p[1] + h, q[1] + q[3]) - Math.max(p[1], q[1]); return n + (ix > 0 && iy > 0 ? ix * iy * 4 : 0); }, 0),
        home = o.at && o.at !== 'bottom' ? cl(want[0], want[1]) : [(BW - w) / 2, BH - h - 1.5]; let best = home, low = Infinity;
      for (let y = home[1]; y >= top; y -= 3) for (const x of [home[0], 3, ...Array.from({ length: 16 }, (_, i) => 3 + i * (BW - w - 6) / 15)]) { const p = cl(x, y), c = cost(p) + .22 * w * h * Math.hypot(p[0] - home[0], p[1] - home[1]) / BH; if (c < low) { low = c; best = p; } }
      return best; }   /* the foot, unless somewhere clearer is not far off: the room learns where to look */
    if (o.over) return cl(want[0], want[1]);
    let best = cl(want[0], want[1]), bo = over(best[0], best[1]); const tol = .001, ttl = obs.find(q => q[4] === 'the title'), onTitle = p => ttl && p[0] < ttl[0] + ttl[2] && p[0] + w > ttl[0] && p[1] < ttl[1] + ttl[3] && p[1] + h > ttl[1];
    if (bo > tol && Array.isArray(at) && !near && openWater(s, obs, best, w, h)) { o.over = true; th.el.style.zIndex = 6; return best; }   /* as if it had been sent with "over" */
    if (o.life && near && !BLOCKS.includes(th.kind) && bo > tol) {   /* a passing note, label or icon belongs beside what it is about: on a full board it would be pushed to a far corner, so it sits beside its thing over whatever is there, for its few seconds, on the side that fits */
      const b = rectU(s, str(near, 40)) || (String(near).includes('.') ? rectU(s, str(near, 40).split('.')[0]) : null);
      if (b) { const c = { right: [b[0] + b[2] + 1.5, b[1] + Math.max(0, (b[3] - h) / 2)], left: [b[0] - w - 1.5, b[1] + Math.max(0, (b[3] - h) / 2)], below: [b[0] + (b[2] - w) / 2, b[1] + b[3] + 1.2], above: [b[0] + (b[2] - w) / 2, b[1] - h - 1.2] }, fits = p => p[0] >= 1 && p[1] >= (s.title ? 9 : 1) && p[0] + w <= BW - 1 && p[1] + h <= BH - 1;
        const order = [side || 'right', 'right', 'left', 'below', 'above'], pick = order.map(k => c[k]).filter(fits).sort((p, q) => over(p[0], p[1]) - over(q[0], q[1]))[0] || order.map(k => c[k]).find(fits);
        if (pick) { th.over = true; th.passing = true; th.el.style.zIndex = 6; return pick; } } }   /* a sliver of overlap (judged in over) is not worth leaving the place that was asked for */
    if ((o.down || Array.isArray(at)) && bo > tol && !BLOCKS.includes(th.kind)) for (let dy = .6; dy <= 12; dy += .6) { const p = cl(want[0], want[1] + dy); if (p[1] < want[1] + dy - .01) break; if (over(p[0], p[1]) <= tol) { best = p; bo = 0; break; } }   /* writing sent to an exact place that is taken (the row above wrapped onto a second line), or moved clear by the board itself, goes straight down first, keeping its left edge: a list stays a list, rather than its rows stepping sideways one by one */
    for (let pass = 0; pass < 2 && bo > tol; pass++) for (let rad = 2.5; rad <= (o.rad || 120) && bo > tol; rad += 2.5) for (let a = 0; a < 16; a++) { const an = a / 16 * Math.PI * 2, p = cl(want[0] + Math.cos(an) * rad * 1.5, want[1] + Math.sin(an) * rad); if (!pass && !ok(p[0], p[1])) continue; if (pass && BLOCKS.includes(th.kind)) break;   /* words with no clear room on the side asked may go elsewhere; a picture stays on its side and the board makes room round it */ const ov = over(p[0], p[1]); if (ov < bo - .01 && (ov <= tol || rad <= 20 && !onTitle(p))) { bo = ov; best = p; if (ov <= tol) break; } }   /* a clear place may be some way off; one that is only less crowded is worth a short step, not a journey, and never the heading */
    const ld0 = !BLOCKS.includes(th.kind) && th.id && th.id !== 'board' ? leadOf(s) : null, nm = near ? str(near, 40) : '';
    if (ld0 && ld0 !== th && ld0.x !== undefined && !o.rad && !nm.includes('.') && (nm.split('.')[0] === ld0.id || (!(nm && rectU(s, nm.split('.')[0])) && Math.hypot(best[0] - want[0], best[1] - want[1]) > Math.max(14, w * .5)))) {   /* (words naming a part of another picture stay by that picture: a label for the second view once went to the lead's column, under the heading, far from its part) */   /* words that name the lead picture, or that were pushed far by it, go to the free column beside it */
      const L = [ld0.x, ld0.y].concat(sizeU(s, ld0)), gl = L[0] - 2, gr = BW - (L[0] + L[2]) - 2, left = gl >= gr, gap = Math.max(gl, gr), tg = nm ? rectU(s, nm) : null, ty = tg ? tg[1] + tg[3] / 2 - h / 2 : want[1];
      let ww = w, hh = h; if (gap >= 22 && w > gap - 2 && th.kind === 'text') { th.wU = gap - 3; th.el.style.maxWidth = pct(th.wU, BW); const z2 = sizeU(s, th); ww = z2[0]; hh = z2[1]; th.bandSet = true; }
      if (gap >= ww + 2) { const bx = left ? Math.max(1.5, L[0] - ww - 2.5) : L[0] + L[2] + 2.5, w0 = w, h0 = h; w = ww; h = hh; let got = null; for (let k = 0; k < 40 && !got; k++) { const y = ty + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 2.2; if (y < 1 || y > BH - hh - 1) continue; const oo = over(bx, y); if (oo <= .001) got = [bx, y]; }
        if (!got) { w = w0; h = h0; } if (got) { best = got; bo = 0; if (nm && tg && (nm.includes('.') || nm === ld0.id) && Math.hypot(best[0] + ww / 2 - (tg[0] + tg[2] / 2), best[1] + hh / 2 - (tg[1] + tg[3] / 2)) > Math.max(ww, 16)) th.leadTo = nm; } } }
    if (bo < over(...cl(want[0], want[1])) && th.id && (o.op === 'add' || o.op === 'move') && (o.at !== undefined || near) && Math.hypot(best[0] - want[0], best[1] - want[1]) > (o.op === 'move' ? 4 : Math.max(6, w * .25))) {   /* tell the hand why, so it can plan (a move that fell short is always told: it can look like nothing happened) */
      const ld = leadOf(s), q = obs.map(q => [Math.min(want[0] + w, q[0] + q[2]) - Math.max(want[0], q[0]), Math.min(want[1] + h, q[1] + q[3]) - Math.max(want[1], q[1]), q[4]]).filter(q => q[0] > 0 && q[1] > 0).sort((p, r) => r[0] * r[1] - p[0] * p[1])[0];
      if (q) (s.kcSaid = s.kcSaid || []).push(th.id + ' went to [' + Math.round(best[0]) + ', ' + Math.round(best[1]) + '] rather than where it was asked: ' + (q[2] === 'the title' ? 'it would have lain across the heading' : ld && q[2] === ld.id ? 'it would have lain across the lead picture, ' + q[2] : q[2] + ' was there')); else (s.kcSaid = s.kcSaid || []).push(th.id + ' went to [' + Math.round(best[0]) + ', ' + Math.round(best[1]) + '] rather than where it was asked: there was not room for it there'); }
    return best; }
  const leadOf = s => { if (s.leadT && s.things[s.leadT.id] === s.leadT && !s.leadT.tucked && !s.leadT.going && here(s, s.leadT)) return s.leadT; let best = null, ba = BW * BH * .22; for (const k in s.things) { const t = s.things[k]; if (k === 'board' || !t.free || t.tucked || t.going || !BLOCKS.includes(t.kind) || t.el.classList.contains('gone') || !here(s, t)) continue; const z = sizeU(s, t), a = z[0] * z[1]; if (a > ba) { ba = a; best = t; } } return best; };
  function keepClear(s) {   /* the board's one firm rule of mechanics: nothing lies across anything else unless it was meant to ("over": true). Whatever is found overlapping all the same (a thing that grew after it was placed, a picture that loaded late) is settled here, one at a time: the smaller, or the newer, steps aside to the nearest clear place, and shrinks a little if there is none. A thing that runs off the edge is brought back in */
    const t = now(), ids = Object.keys(s.things).filter(k => k !== 'board' && s.things[k].free && !s.things[k].over && !s.things[k].going && !s.things[k].el.classList.contains('gone') && here(s, s.things[k], true)), box = {}; for (const k of ids) { const th = s.things[k]; if (th.zT > t) return; const z = sizeU(s, th); if (!z[0] || !z[1]) return; box[k] = [th.x, th.y, z[0], z[1]]; }
    const ld = leadOf(s), can = th => th !== ld && !(th.kcN >= 3 && t - th.kcT < 20000) && !(th.handT && t - th.handT < 8000),   /* what a hand has just moved stays where it was put; the other gives way */ go = (th, why) => { B.kcMoved = true; th.kcN = (t - (th.kcT || 0) > 20000 ? 0 : th.kcN || 0) + 1; th.kcT = t; const sm = th.kcN > 1 || why === 'edge'; resize(s, th, Object.assign({ ink: true }, BLOCKS.includes(th.kind) ? {} : { down: true }, BLOCKS.includes(th.kind) || t - (th.bornAt || 0) < 6000 ? {} : { rad: 15 }, sm ? (BLOCKS.includes(th.kind) ? { w: Math.max(14, (th.wU || 40) * .84) } : { size: Math.max(.78, (th.tk || 1) * .86) }) : {})); };   /* writing the board moves by itself goes only a short way (a line's height or two), unless it went up only seconds ago, when finding it a clear place is still part of putting it up; if there is no room that near it is set a little smaller where it is */
    for (const k of ids) { const b = box[k], th = s.things[k]; if ((b[0] + b[2] > BW + .6 || b[1] + b[3] > BH + .6 || b[0] < -.6 || b[1] < -.6) && BLOCKS.includes(th.kind) && th.wU && !(th.kcN >= 3 && t - th.kcT < 20000) && (th.vk | 0) === (s.vk | 0)) { const f = Math.min(1, (BW - 2) / b[2], (BH - 2) / b[3]), w = th.wU * f, x = clamp(b[0], 1, Math.max(1, BW - b[2] * f - 1)), y = clamp(b[1], 1, Math.max(1, BH - b[3] * f - 1)); B.kcMoved = true; th.kcN = (t - (th.kcT || 0) > 20000 ? 0 : th.kcN || 0) + 1; th.kcT = t; const ov = th.over; resize(s, th, Object.assign({ at: [x, y], over: true }, f < 1 ? { w } : {})); th.over = ov; (s.kcSaid = s.kcSaid || []).push(th.id + ' ran past the edge of the frame; the page ' + (f < 1 ? 'made it smaller to fit, now ' + Math.round(w) + ' wide' : 'brought it back inside') + ''); return; }   /* a picture, the lead one too, is always wholly inside the frame it was sent to: the page brings it in, and shrinks it only if it must */
      if ((b[0] + b[2] > BW + .6 || b[1] + b[3] > BH + .6 || b[0] < -.6 || b[1] < -.6) && can(th) && (th.vk | 0) === (s.vk | 0)) { const why = b[2] > BW - 2 || b[3] > BH - 2 ? 'edge' : 'in'; go(th, why); if (why === 'edge' || th.kcN > 1) (s.kcSaid = s.kcSaid || []).push(th.id + ' ran past the edge of the board and the board made it smaller to fit, now ' + Math.round(th.wU || sizeU(s, th)[0]) + ' wide: a smaller w, or room made for it, keeps it as you meant'); return; } }
    for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) { const a = box[ids[i]], b = box[ids[j]], ix = Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]), iy = Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]); if (!(ix > .8 && iy > .8 && ix * iy > .1 * Math.min(a[2] * a[3], b[2] * b[3])) && !(ix > .3 && iy > .3 && inkMeet(seenInk(s.things[ids[i]]), seenInk(s.things[ids[j]])))) continue;   /* boxes that only touch are let be, unless what is drawn in them really crosses */
      const A = s.things[ids[i]], Bt = s.things[ids[j]]; if ((A.lab && A.lab.of === Bt.id) || (Bt.lab && Bt.lab.of === A.id)) continue; const stage = a[2] * a[3] > .72 * BW * BH ? A : b[2] * b[3] > .72 * BW * BH ? Bt : null; if (stage && !A.tucked && !Bt.tucked) { const on = stage === A ? Bt : A; on.over = true; changed(); (s.kcSaid = s.kcSaid || []).push(on.id + ' stands on ' + stage.id + ', which fills the board; move it if it covers something that matters'); return; }   /* a scene as large as the board is its stage: what is put up with it stands on it, and the scene is not shrunk to make room */ let mv = a[2] * a[3] < b[2] * b[3] * .87 ? A : Bt; if (A.tucked !== Bt.tucked) mv = A.tucked ? A : Bt; else if (!!A.brief !== !!Bt.brief) { mv = A.brief ? A : Bt; if (!can(mv)) continue; /* what is passing gives way to what stays, or lies over it for its few seconds */ } else if (!can(mv)) mv = mv === A ? Bt : A; if (!can(mv) || (mv.tucked && A.tucked && Bt.tucked)) {   /* a thing put away gives way to one standing, never the other way round */ for (const q of [A, Bt]) if (q.kind === 'art' && q.svg && q.svg.isConnected && !(t - (q.olT || 0) < 4000)) { q.olT = t; offLines(q.svg, !!q.crowded); } continue; }   /* neither may move (the lead picture, a thing on the shelf): the words of a drawing still step off the other */
      go(mv); (s.kcSaid = s.kcSaid || []).push(mv.id + ' was lying across ' + (mv === A ? Bt : A).id + ' and has been moved clear by the board, now at [' + Math.round(mv.x) + ', ' + Math.round(mv.y) + '] ' + Math.round((mv.wU || sizeU(s, mv)[0])) + ' wide; if it belongs on top of it, say "over": true'); return; } }
  function smallIn(s, notes) {   /* words in a drawing get the same readable floor as words on the board: when the pen has finished, labels the back row cannot read are set larger (up to a little over twice), and any still too small are said for a while, once per drawing */
    const H = s.canvas.getBoundingClientRect().height || 1, t = now(), idle = !(B.penAt > t); const ht = e => e.getBoundingClientRect().height / 1.25 / H;
    for (const k in s.things) { const th = s.things[k]; if (th.kind !== 'art' || !th.svg || th.tucked || (th.zT && th.zT > t) || !here(s, th, true) || (th.drawT && t - th.drawT < 1500)) continue;   /* nor while it is growing or shrinking into place: measured mid-glide, its labels would be set for a size it is only passing through */   /* a drawing on the shelf is a locator, not a page to read: its labels are left at the hand's own size, so nothing about it changes while it is away */
      let up = 0; const lo = [];
      for (const e of th.svg.querySelectorAll('text')) { if (e.closest('.gone, .base') || !e.textContent.trim() || e.closest('.moving')) continue; const px = ht(e); if (!(px > .001)) continue; const cur = parseFloat(e.getAttribute('font-size')); if (!(cur > 0)) continue; if (!e._fs0) e._fs0 = cur; const base = e._fs0 * (e._shr ? .85 : 1), want = Math.min(e._cap || Infinity, e._full = clamp(cur * .027 / px, base, base * 2.4));   /* the floor follows the drawing's size: raised while it is small, back to the hand's own size when it grows */
        if (Math.abs(want - cur) > cur * .06) { e.setAttribute('font-size', f1(want)); if (want > cur) { up++; lo.push(e); } } }
      if (up) { settleLabels(th); notes.push(k + ': ' + up + ' of its labels were below the size the back row can read and were set larger, as writing is ("' + lo[0].textContent.trim().slice(0, 18) + '")'); }
      if (!idle || th.tucked || (th.smallAt && t - th.smallAt > 20000)) continue; const sm = th.smallAt ? th.smallN : [...th.svg.querySelectorAll('text')].filter(e => !e.closest('.gone, .base') && e.textContent.trim() && ht(e) < .024);
      if (!sm || !sm.length) continue; if (!th.smallAt) { th.smallAt = t; th.smallN = sm; } notes.push(k + ': ' + sm.length + ' of its labels are too small to read from the back of the room ("' + sm[0].textContent.trim().slice(0, 18) + '"): a larger font-size, or the drawing larger'); } }
  function crossedWords(s) {   /* for the films: words in a drawing with a line of any layer (or a mark, or an arrow) running through the middle of their letters */
    const out = [], P = [], add = (e, m) => { if (!e._sp) { e._sp = []; try { const L = e.getTotalLength(), k = clamp(Math.round(L / 4), 2, 60); for (let i = 0; i <= k; i++) { const p = e.getPointAtLength(L * i / k); e._sp.push(p.x, p.y); } } catch (er) {} } const ow = e.closest('[data-aid]'), aid = ow ? ow.dataset.aid : ''; for (let i = 0; i < e._sp.length; i += 2) { const q = mapPt(m, e._sp[i], e._sp[i + 1]); q.aid = aid; P.push(q); } };
    const strokes = root => { for (const e of root.querySelectorAll('path, line, polyline, polygon, rect, circle, ellipse')) { if (e.closest('.gone, defs, clipPath, mask, .spot, .base') || e.classList.contains('leader') || e.classList.contains('bead')) continue; const st = e.getAttribute('stroke'); if (!st || st === 'none') continue; let m; try { m = e.getScreenCTM(); } catch (er) { m = null; } if (m) add(e, m); } };
    for (const mk of (s.marks || []).concat(s.links || [])) if (mk.g && mk.g.isConnected && !mk.g.classList.contains('gone')) strokes(mk.g);
    for (const k in s.things) { const th = s.things[k]; if (k === 'board' || !th.svg || th.tucked || th.el.classList.contains('gone') || !here(s, th, true)) continue; const n0 = P.length; strokes(th.svg);
      for (const t of th.svg.querySelectorAll('text')) { if (t.closest('.gone, .base') || !t.textContent.trim()) continue; const q = quadOf(null, t, true); if (!q) continue; const L = (a, b, f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], top0 = L(q[0], q[3], .22), top1 = L(q[1], q[2], .22), bot0 = L(q[0], q[3], .78), bot1 = L(q[1], q[2], .78), bx = [L(top0, top1, .04), L(top0, top1, .96), L(bot1, bot0, .04), L(bot1, bot0, .96)];
        let c = 0; for (const p of P) if (inQ(bx, p[0], p[1]) && ++c >= 3) break; if (c >= 3) out.push('line through "' + t.textContent.trim().slice(0, 18) + '" in ' + k);
        const own = t.closest('[data-aid]'), aid = own && own.dataset.aid, cx = (q[0][0] + q[2][0]) / 2, cy = (q[0][1] + q[2][1]) / 2, h = Math.hypot(q[3][0] - q[0][0], q[3][1] - q[0][1]); if (!aid) continue; let dO = Infinity, dN = Infinity, nb = ''; for (let i = n0; i < P.length; i++) { const p = P[i]; if (!p.aid) continue; const d = Math.hypot(p[0] - cx, p[1] - cy); if (p.aid === aid) dO = Math.min(dO, d); else if (d < dN) { dN = d; nb = p.aid; } }
        if (dO < Infinity && dO > h * 1.6 && dN < dO * .6) out.push('label "' + t.textContent.trim().slice(0, 18) + '" nearer ' + k + '.' + nb + ' than its own ' + aid); }
      P.length = n0; }
    return out; }
  function partSpot(s, th, near, side, w, h) {   /* a label for a part of a picture goes in the picture's own empty space beside that part, judged by the drawn ink (strokes, words, solid fills) and not by boxes, on a short leader if it is not touching; where there is no room inside, just outside on the nearest side. Never a column far from its part */
    const b0 = String(near).split('.')[0], p0 = s.things[b0], pic = p0 && p0.onPic && s.things[p0.onPic] ? s.things[p0.onPic] : p0, base = pic ? pic.id : b0; if (!pic || !pic.free || pic.tucked || !['art', 'sketch', 'image', 'chart'].includes(pic.kind) || BLOCKS.includes(th.kind) || !String(near).includes('.')) return null;
    const P = rectU(s, near), c = s.canvas.getBoundingClientRect(); if (!P || !c.width || !(P[2] > 0 || P[3] > 0)) { th.lab = { of: base, near: String(near), side, box: null, layers: -1 }; return null; }   /* the part is still under the pen (sent in the same turn): the label waits beside the drawing and is set by its part as soon as the part is there */ const ink = seenInk(pic), sx = c.width / BW; if (p0 !== pic) { const i2 = seenInk(p0); ink.P.push(...i2.P); ink.Q.push(...i2.Q); }   /* strokes drawn over a photograph count with it */ const sy = c.height / BH;
    const obs = obstacles(s, th, true).filter(q => q[4] !== base), pc = [P[0] + P[2] / 2, P[1] + P[3] / 2], m = .6;
    const clear = (x, y, w, h) => { if (x < 1 || y < 1 || x + w > BW - 1 || y + h > BH - 1) return false; const Q = rQuad({ left: c.left + (x - m) * sx, top: c.top + (y - m * .6) * sy, right: c.left + (x + w + m) * sx, bottom: c.top + (y + h + m * .6) * sy });
      for (const p of ink.P) if (inQ(Q, p[0], p[1])) return false; for (const q of ink.Q) if (qInter(Q, q) > 2) return false;
      for (const o of obs) { const ix = Math.min(x + w, o[0] + o[2]) - Math.max(x, o[0]), iy = Math.min(y + h, o[1] + o[3]) - Math.max(y, o[1]); if (ix > .3 && iy > .3) return false; } return true; };
    const pref = { right: 0, below: Math.PI / 2, left: Math.PI, above: -Math.PI / 2 }[side || 'right'];
    const search = (w, h, wrap) => { let best = null; for (const d of [.5, 1.2, 2, 3, 4.5, 6, 8, 10.5, 13.5, 17, 21, 26, 32, 40]) { if (best && d > best[2] + 2) break; for (let a = 0; a < 24; a++) { const an = a / 24 * Math.PI * 2, ux = Math.cos(an), uy = Math.sin(an), k = Math.max(Math.abs(ux) / ((P[2] + w) / 2 + d), Math.abs(uy) / ((P[3] + h) / 2 + d)), cx = pc[0] + ux / k, cy = pc[1] + uy / k, x = cx - w / 2, y = cy - h / 2;
      if (!clear(x, y, w, h)) continue; const off = Math.abs(Math.atan2(Math.sin(an - pref), Math.cos(an - pref))), sc = d + off * .9 + (wrap ? 1.5 : 0); if (!best || sc < best[3]) best = [x, y, d, sc, wrap]; } } return best; };
    let best = search(w, h, 0); if ((!best || best[2] > 3) && th.kind === 'text' && w > 18 && th.el) {   /* a long label folded onto two lines often fits beside its part where one line does not */
      const mw = th.el.style.maxWidth, wu = th.wU, w2 = Math.max(14, w * .56); th.wU = w2; th.el.style.maxWidth = pct(w2, BW); const z2 = sizeU(s, th), b2 = z2[0] < w * .9 ? search(z2[0], z2[1], w2) : null; if (b2 && (!best || b2[3] < best[3])) { best = b2; th.bandSet = true; } else { th.wU = wu; th.el.style.maxWidth = mw; } }
    if (!best) return null; th.lab = { of: base, near: String(near), side, box: rectU(s, base), layers: pic.layers | 0 }; th.leadTo = best[2] > 1.4 ? String(near) : null; return [best[0], best[1]]; }
  function offView(s) {   /* a thing that belongs to another region (its middle is outside the frame) is not shown at all once the frame has landed, so a sliver of its edge never hangs at the top or side of this one */
    for (const k in s.things) { const t = s.things[k]; if (!t.free || k === 'board' || t.x === undefined || !t.el) continue; const z = sizeU(s, t), cx = t.x + z[0] / 2, cy = t.y + z[1] / 2; t.el.classList.toggle('offview', cx < 0 || cx > BW || cy < 0 || cy > BH); } }
  function labFollow(s) {   /* a label that belongs to a part goes where its picture goes: it is put away with it, comes back with it, and is set again beside its part when the picture moves, grows or gains a layer that crosses it */
    const t = now(); for (const k in s.things) { const th = s.things[k]; if (!th.lab) continue; const pic = s.things[th.lab.of]; if (!pic || !pic.el || pic.el.classList.contains('gone') || th.el.classList.contains('gone')) { delete th.lab; continue; }
      if (pic.tucked) { if (!th.labAway) { th.labAway = true; th.overWas = th.over; th.over = true; th.el.style.visibility = 'hidden'; for (const l of s.links) if (l.auto === th.id && l.leader && l.g) l.g.style.visibility = 'hidden'; } continue; }
      if (pic.zT > t) continue; const b = rectU(s, th.lab.of), back = th.labAway; if (!b) continue; const moved = !th.lab.box || b.some((v, i) => Math.abs(v - th.lab.box[i]) > .8), grew = (pic.layers | 0) !== th.lab.layers;
      if (back) { th.labAway = false; th.over = th.overWas; th.el.style.visibility = ''; for (const l of s.links) if (l.auto === th.id && l.leader && l.g) l.g.style.visibility = ''; }
      if (!moved && !back && !grew) continue; th.lab.box = b; th.lab.layers = pic.layers | 0; if (grew && !moved && !back && !inkMeet(seenInk(th), seenInk(pic))) continue;
      const z = sizeU(s, th), p = partSpot(s, th, th.lab.near, th.lab.side, z[0], z[1]); if (!p) { if (th.lab && !th.lab.box && (th.lab.tries = (th.lab.tries || 0) + 1) < 30) setTimeout(changed, quick ? 0 : 700); continue; }   /* a part still under the pen: look again shortly */ th.lab.box = b; if (Math.abs(p[0] - th.x) < .3 && Math.abs(p[1] - th.y) < .3) continue; th.x = p[0]; th.y = p[1]; th.el.style.left = pct(th.x, BW); th.el.style.top = pct(th.y, BH); leadLine(s, th); } }
  function openWater(s, obs, at, w, h) {   /* words, an icon or a small picture sent to an exact place inside a picture, where nothing is drawn (the sea of a map, a sky): that is where they were meant to go */
    const b = [at[0] - .6, at[1] - .4, w + 1.2, h + .8], under = obs.filter(q => Math.min(b[0] + b[2], q[0] + q[2]) > Math.max(b[0], q[0]) && Math.min(b[1] + b[3], q[1] + q[3]) > Math.max(b[1], q[1])), c = s.canvas.getBoundingClientRect(), sx = c.width / BW, sy = c.height / BH;
    if (!under.length || !under.every(q => s.things[q[4]]?.kind === 'art' && w * h < .5 * q[2] * q[3])) return false;
    const Q = rQuad({ left: c.left + b[0] * sx, top: c.top + b[1] * sy, right: c.left + (b[0] + b[2]) * sx, bottom: c.top + (b[1] + b[3]) * sy });
    return under.every(q => { const ink = seenInk(s.things[q[4]], true); return (ink.P.length || ink.Q.length) && !ink.P.some(p => inQ(Q, p[0], p[1])) && !ink.Q.some(r => qInter(Q, r) > 2); }); }
  function seenInk(th, coming) {   /* what a viewer sees of a thing, on the screen: points along its strokes, the turned boxes of its words, and solid areas (a photograph, a filled shape that is not faint, a turning model); coming: with what the pen has yet to reach */
    const P = [], Q = [], memo = new Map(), seen = e => { if (!e || e === th.el.parentElement) return 1; if (memo.has(e)) return memo.get(e); const cs = getComputedStyle(e), o = cs.display === 'none' || cs.visibility === 'hidden' ? 0 : parseFloat(cs.opacity) * seen(e.parentElement); memo.set(e, o); return o; };
    let n = 0; for (const e of th.el.querySelectorAll('svg path, svg line, svg polyline, svg polygon, svg rect, svg circle, svg ellipse')) { if (++n > 400 || e.closest('.gone, defs, clipPath, mask, .spot')) continue; const st = e.getAttribute('stroke'), op = coming ? 1 : seen(e); if (op < .3) continue; let m; try { m = e.getScreenCTM(); } catch (er) { m = null; } if (!m) continue;
      const fo = e.getAttribute('fill'), fop = parseFloat(e.getAttribute('fill-opacity') || '1'); if (fo && fo !== 'none' && !/var\(--bg\)/.test(fo) && fop * op >= .45) { const q = quadOf(null, e, true); if (q) Q.push(q); }
      if (!st || st === 'none') continue; if (!e._sp) { e._sp = []; try { const L = e.getTotalLength(), k = clamp(Math.round(L / 4), 2, 60); for (let i = 0; i <= k; i++) { const p = e.getPointAtLength(L * i / k); e._sp.push(p.x, p.y); } } catch (er) {} } for (let i = 0; i < e._sp.length; i += 2) P.push(mapPt(m, e._sp[i], e._sp[i + 1])); }   /* sampled once, in the stroke's own units, then placed where it now is */
    for (const e of th.el.querySelectorAll('svg text')) { if (e.closest('.gone') || !e.textContent.trim() || !coming && seen(e) < .45) continue; const q = quadOf(null, e, true); if (q) Q.push(q); }
    for (const e of th.el.querySelectorAll('.txt')) { if (!e.textContent.trim() || seen(e) < .45) continue; const rg = document.createRange(); rg.selectNodeContents(e); for (const r of rg.getClientRects()) if (r.width > 2 && r.height > 2) Q.push(rQuad({ left: r.left, top: r.top + r.height * .15, right: r.right, bottom: r.bottom - r.height * .12 })); }
    for (const e of th.el.querySelectorAll('img, canvas, .frame')) { const r = e.getBoundingClientRect(); if (r.width > 4 && r.height > 4 && seen(e) >= .45 && !(e.classList.contains('frame') && th.kind !== 'image')) Q.push(rQuad(r)); }
    return { P, Q }; }
  function inkMeet(A, B) {   /* do two things' inks really cross: a word or a picture on the other's word, picture or strokes, or strokes through strokes */
    for (const a of A.Q) for (const b of B.Q) if (qInter(a, b) > Math.max(16, .06 * Math.min(Math.abs(pArea(a)), Math.abs(pArea(b))))) return true;
    let hits = 0; for (const [X, Y] of [[A, B], [B, A]]) for (const q of Y.Q) for (const p of X.P) if (inQ(q, p[0], p[1]) && ++hits >= 4) return true;
    const G = new Map(), c = 5, key = (x, y) => Math.floor(x / c) + ',' + Math.floor(y / c); for (const p of A.P) G.set(key(p[0], p[1]), 1); let cross = 0; for (const p of B.P) { const gx = Math.floor(p[0] / c), gy = Math.floor(p[1] / c); let near = false; for (let i = -1; i <= 1 && !near; i++) for (let j = -1; j <= 1; j++) if (G.has((gx + i) + ',' + (gy + j))) { near = true; break; } if (near && ++cross >= 6) return true; } return false; }
  function clashes(sl) {   /* for the films and tests: every pair of things whose ink lies across the other's unmeant (not merely their boxes touching), and every pair of written words that do, by their real turned boxes, wherever they are (in a drawing, on the board, in a thing) */
    const s = sl || B.slides[B.cur], out = []; if (!s) return out; const ids = Object.keys(s.things).filter(k => k !== 'board' && s.things[k].free && !s.things[k].el.classList.contains('gone') && here(s, s.things[k], true)), bx = {}, ink = {}; for (const k of ids) { const z = sizeU(s, s.things[k]); bx[k] = [s.things[k].x, s.things[k].y, z[0], z[1]]; }
    for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) { const a = bx[ids[i]], b = bx[ids[j]]; if (s.things[ids[i]].over || s.things[ids[j]].over) continue; const ix = Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]), iy = Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]); if (!(ix > .3 && iy > .3)) continue; const A = ink[ids[i]] = ink[ids[i]] || seenInk(s.things[ids[i]]), Bq = ink[ids[j]] = ink[ids[j]] || seenInk(s.things[ids[j]]); if (inkMeet(A, Bq)) out.push(ids[i] + ' x ' + ids[j]); }
    const sr = s.el.getBoundingClientRect(), ws = [], seen = e => { let o = 1; for (let q = e; q && q !== s.el; q = q.parentElement) { const cs = getComputedStyle(q); o *= parseFloat(cs.opacity); if (cs.display === 'none' || cs.visibility === 'hidden') return false; } return o > .45; };
    for (const e of s.el.querySelectorAll('svg text, .thing .txt, header .ttx, header .ttl')) { const r = e.getBoundingClientRect(); if (r.right < sr.left || r.left > sr.right || r.bottom < sr.top || r.top > sr.bottom || r.width < 6 || r.height < 6 || !(e.textContent || e.tagName === 'svg').toString().trim() || e.closest('.tucked') || !seen(e)) continue; const q = e.localName === 'text' ? quadOf(null, e, true) : rQuad({ left: r.left, top: r.top + r.height * .15, right: r.right, bottom: r.bottom - r.height * .12 }); if (q) ws.push([q, e]); }
    for (let i = 0; i < ws.length; i++) for (let j = i + 1; j < ws.length; j++) { const a = ws[i][0], b = ws[j][0]; if (ws[i][1].contains(ws[j][1]) || ws[j][1].contains(ws[i][1])) continue; const sh = qInter(a, b); if (sh > 9 && sh > .12 * Math.min(Math.abs(pArea(a)), Math.abs(pArea(b)))) out.push('words: "' + (ws[i][1].textContent || 'title').trim().slice(0, 18) + '" x "' + (ws[j][1].textContent || 'title').trim().slice(0, 18) + '"'); }
    return out; }
  /* a drawing's labels are measured and moved in the drawing's own units wherever they sit (inside a named part, a part that has been moved, a turned word), so the same tidying holds after any move */
  const inRoot = (svg, e) => { const r = svg.querySelector(':scope > g') || svg; try { return r.getCTM().inverse().multiply(e.getCTM()); } catch (er) { return null; } };
  const mapPt = (m, x, y) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f];
  function quadOf(svg, e, scr) {   /* a word's or a stroke's real box, turned as it is turned: four corners in the drawing's own units (or on the screen, with scr). Words are taken without the empty room above and below their letters */
    let b; try { b = e.getBBox(); } catch (er) { return null; } if (!b.width && !b.height) return null; let m; try { m = scr ? e.getScreenCTM() : inRoot(svg, e); } catch (er) { m = null; } if (!m) return null; const t = e.localName === 'text', x0 = b.x + (t ? b.width * .04 : 0), x1 = b.x + b.width * (t ? .96 : 1), y0 = b.y + (t ? b.height * .18 : 0), y1 = b.y + b.height * (t ? .86 : 1);
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(p => mapPt(m, p[0], p[1])); }
  const pArea = P => { let a = 0; for (let i = 0; i < P.length; i++) { const p = P[i], q = P[(i + 1) % P.length]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; }, qMove = (Q, dx, dy) => Q.map(p => [p[0] + dx, p[1] + dy]), rQuad = r => [[r.left, r.top], [r.right, r.top], [r.right, r.bottom], [r.left, r.bottom]];
  function qInter(P, Q) {   /* the area two convex outlines share (a turned word and another, a word and a picture) */
    if (!P || !Q) return 0; const sg = Math.sign(pArea(Q)) || 1; let out = P; for (let i = 0; i < Q.length && out.length; i++) { const a = Q[i], b = Q[(i + 1) % Q.length], side = p => sg * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])), inp = out; out = []; for (let j = 0; j < inp.length; j++) { const p = inp[j], q = inp[(j + 1) % inp.length], dp = side(p), dq = side(q); if (dp >= 0) out.push(p); if ((dp >= 0) !== (dq >= 0)) { const k = dp / (dp - dq); out.push([p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]); } } }
    return out.length > 2 ? Math.abs(pArea(out)) : 0; }
  const inQ = (Q, x, y) => { const sg = Math.sign(pArea(Q)) || 1; for (let i = 0; i < Q.length; i++) { const a = Q[i], b = Q[(i + 1) % Q.length]; if (sg * ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) < 0) return false; } return true; };
  function boxIn(svg, e) { let b; try { b = e.getBBox(); } catch (er) { return null; } const m = (b.width || b.height) && inRoot(svg, e); if (!m) return null; let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const [px, py] of [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]]) { const [x, y] = mapPt(m, px, py); x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); } return { x: x0, y: y0, width: x1 - x0, height: y1 - y0, m }; }
  function nudge(t, m, dx, dy) { const det = m.a * m.d - m.b * m.c; if (!det) return; t.setAttribute('x', f1(num(parseFloat(t.getAttribute('x')), 0) + (m.d * dx - m.c * dy) / det)); t.setAttribute('y', f1(num(parseFloat(t.getAttribute('y')), 0) + (m.a * dy - m.b * dx) / det)); }
  const labelsOf = svg => Array.from(svg.querySelectorAll('text')).filter(t => !t.closest('.gone'));   /* moving parts included: a pulsing label is still a label, and later words keep off it */
  function drawnBox(svg, linesOnly) {   /* what a drawing really covers, in its own units: everything drawn, but not what travels or swings by itself (beads on a path, a waving arm, a part set going), which would stretch the frame to every place it passes */
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const e of svg.querySelectorAll('path, line, polyline, polygon, rect, circle, ellipse' + (linesOnly ? '' : ', text'))) { if (e.closest('.moving, .gone, defs, clipPath')) continue; const b = boxIn(svg, e); if (!b) continue; x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y); x1 = Math.max(x1, b.x + b.width); y1 = Math.max(y1, b.y + b.height); }
    return x1 > x0 ? { x: x0, y: y0, width: x1 - x0, height: y1 - y0 } : null; }
  function artGrow(th, linesOnly) { if (th.onPic) return;   /* a drawing that has been drawn past its own frame (a later layer under the first, a label out to the side) has its frame widened to hold it, at the same scale, so that the board knows how much room the picture really takes and keeps other things off all of it */
    const vb = th.svg.viewBox.baseVal, bb = drawnBox(th.svg, linesOnly); if (!bb || !bb.width || !vb.width) return; const v0 = th.vb0 || (th.vb0 = { x: vb.x, y: vb.y, w: vb.width, h: vb.height }); th.svg._vb0 = v0;
    const x0 = Math.max(Math.min(vb.x, bb.x - 3), v0.x - v0.w), y0 = Math.max(Math.min(vb.y, bb.y - 3), v0.y - v0.h * 1.5), x1 = Math.min(Math.max(vb.x + vb.width, bb.x + bb.width + 3), v0.x + v0.w * 2), y1 = Math.min(Math.max(vb.y + vb.height, bb.y + bb.height + 3), v0.y + v0.h * 2.5), W = x1 - x0, H = y1 - y0;
    if (W < vb.width * 1.03 && H < vb.height * 1.03) return; if ((th.grown = (th.grown || 0) + 1) > 30) return;
    const ox = vb.x, oy = vb.y, ow = vb.width, u0 = th.wU ? th.wU / ow : 0;
    const k = W / vb.width; th.svg.setAttribute('viewBox', f1(x0) + ' ' + f1(y0) + ' ' + f1(W) + ' ' + f1(H)); th.svg.style.aspectRatio = W + ' / ' + H; th.svg.style.setProperty('--ar', (W / H).toFixed(3));
    if (th.wU) { let w = clamp(th.wU * k, 8, BW - 2); if (w * H / W > BH - 13) w = (BH - 13) * W / H; if (Math.abs(w - th.wU) > .3) { th.wU = w; th.el.style.width = pct(th.wU, BW); } } if (u0 && th.free && th.x !== undefined) { const hU = th.wU * H / W, cx = th.x - Math.max(0, ox - x0) * u0, cy = th.y - Math.max(0, oy - y0) * u0, nx = clamp(cx, 1, Math.max(1, BW - th.wU - 1)), ny = clamp(cy, 1, Math.max(1, BH - hU - 1)); if (Math.abs(nx - th.x) < .05 && Math.abs(ny - th.y) < .05) { changed(); return; } const still = Math.abs(nx - cx) < .05 && Math.abs(ny - cy) < .05; th.x = nx; th.y = ny; if (still) th.el.classList.add('still'); th.el.style.left = pct(th.x, BW); th.el.style.top = pct(th.y, BH); if (still) { void th.el.offsetWidth; th.el.classList.remove('still'); } }   /* the frame grows round what is drawn: the drawing itself stays where it was on the board, unless that would put any of it past the edge, when it glides back inside */
    changed(); }
  // Where the names on a map stand. Choose a side of each pin using the actual lettering, including cities
  // added in later layers. Near twins should read in their geographic order.
  function mapLabels(svg, ts, pts, pe) {
    const pins = [];
    for (const dot of svg.querySelectorAll('circle[data-city]')) {
      const text = dot.parentNode.querySelector('text');
      if (!ts.includes(text) || dot.closest('.gone')) continue;
      const d = boxIn(svg, dot), label = boxIn(svg, text);
      const home = dot.dataset.city && svg.querySelector('[data-aid="' + dot.dataset.city + '"]:not(.gone) path[data-region]');
      const m = home && inRoot(svg, home);
      const inv = m && (m.a*m.d - m.b*m.c) && m.inverse();
      if (d && label && !text._hand) pins.push({ text, x:d.x + d.width/2, y:d.y + d.height/2, label, home, inv });
    }
    const frame = svg._vb0 || svg.viewBox.baseVal;
    const W = frame.w || frame.width, H = frame.h || frame.height;
    // Reuse the points sampled for line avoidance. Routes can be added
    // after the lettering, so reconsider the side of a pin on each layer.
    const routes = [], ink = [];
    let last, route;
    for (let i = 0; i < pe.length; i++) {
      if (pe[i] !== last) { last = pe[i]; route = !!last.closest('[data-route]'); }
      if (route) routes.push([pts[i*2], pts[i*2+1]]); else if (last.localName !== 'circle') ink.push([pts[i*2], pts[i*2+1]]);
    }
    const crossed = (cx, cy, w, h) => Math.min(12, ink.filter(([a,b]) => Math.abs(a-cx) < w*.92 && Math.abs(b-cy) < h*.6).length * .8);   // lines under a word centred there
    const names = ts.filter(t => !t._hand && !pins.some(p => p.text === t)).map(t => ({ t, b:boxIn(svg, t) })).filter(q => q.b);
    const landOf = t => { for (let g = t.parentNode; g && g !== svg; g = g.parentNode) { const land = g.matches('[data-aid]') && g.querySelector('path[data-region]'); if (land) return land; } };
    const lands = names.map(q => { const e = landOf(q.t), r = e && boxIn(svg, e); return r && { q, r, e, inv: r.m.inverse() }; }).filter(Boolean).sort((a, b) => a.r.width / a.q.b.width - b.r.width / b.q.b.width);   // the least room first
    if (!pins.length && !lands.length) return;
    const over = (l, x, y) => x > l.r.x && x < l.r.x + l.r.width && y > l.r.y && y < l.r.y + l.r.height && l.e.isPointInFill(new DOMPoint(...mapPt(l.inv, x, y)));
    const gap = (l, x, y) => Math.hypot(Math.max(l.r.x - x, 0, x - l.r.x - l.r.width), Math.max(l.r.y - y, 0, y - l.r.y - l.r.height));
    // The name of a land or a claim stands on it, or just off it on open ground, and is lettered smaller before it runs over a neighbour that is named too.
    const settle = tags => { const taken = names.filter(q => !lands.some(l => l.q === q)).map(q => q.b).concat(tags);
      for (const land of lands) {
        const { q, r } = land, others = lands.filter(l => l !== land), cx = r.x + r.width/2, cy = r.y + r.height/2;
        const cur = parseFloat(q.t.getAttribute('font-size')) || 15, full = q.t._full || cur, spots = [];
        for (let i = 1; i < 8; i++) for (let j = 1; j < 8; j++) { const x = r.x + r.width*i/8, y = r.y + r.height*j/8; if (over(land, x, y)) spots.push([x, y, Math.hypot(x-cx, y-cy)]); }
        let best;
        for (let step = 0; step < 4; step++) {
          const size = full * .87**step, w = q.b.width * size/cur, h = q.b.height * size/cur;
          const hides = others.length && (r.width < w || r.height < h*1.2) ? 3 : 0;   // a word as big as its country covers it, so it had better stand beside it
          const tries = spots.map(([x,y,d]) => [x, y, hides + d/h]);
          for (const [x,y,c] of [[cx, r.y-h*.6, 0], [cx, r.y+r.height+h*.6, 0]].concat([0, -1, 1, -2, 2].flatMap(d => [[r.x-w/2-5, cy+d*h*.9, Math.abs(d)*2.5], [r.x+r.width+w/2+5, cy+d*h*.9, Math.abs(d)*2.5]]))) tries.push([x, y, c + (hides ? 1 : 5) + (others.some(l => gap(l, x, y) < gap(land, x, y)) ? 8 : 0)]);
          for (const [x,y,c] of tries) {
            let cost = c + step*1.5 + crossed(x, y, w/2, h/2)*.2 + (x-w/2 < 0 || x+w/2 > W || y-h/2 < 0 || y+h/2 > H ? 40 : 0)
              + pins.filter(p => Math.abs(p.x-x) < w/2+5 && Math.abs(p.y-y) < h/2+4).length * 30
              + taken.filter(o => o.x < x+w/2+2 && o.x+o.width > x-w/2-2 && o.y < y+h*.4 && o.y+o.height > y-h*.4).length * 40;
            for (const [k,much] of [[0,12],[-.22,7],[.22,7],[-.45,4],[.45,4]]) {   // a last letter over the border is little; the middle of the word is a wrong name
              if (best && cost >= best.cost) break;
              if (others.some(l => over(l, x + w*k, y))) cost += much;
            }
            if (!best || cost < best.cost) best = { cost, x, y, size };
          }
        }
        q.t._cap = best.size; q.t.setAttribute('font-size', f1(best.size));
        q.b = boxIn(svg, q.t); nudge(q.t, q.b.m, best.x - q.b.x - q.b.width/2, best.y - q.b.y - q.b.height/2); q.b = boxIn(svg, q.t);
        q.t._pin = true; q.t._home = q.t._set = [q.t.getAttribute('x'), q.t.getAttribute('y')];
        if (q.t._leader) q.t._leader.remove();
        q.t._leader = null;
        const b = q.b, foot = [clamp(cx, b.x, b.x + b.width), clamp(cy, b.y, b.y + b.height)];
        const near = spots.reduce((a, p) => Math.hypot(p[0]-foot[0], p[1]-foot[1]) < Math.hypot(a[0]-foot[0], a[1]-foot[1]) ? p : a, spots[0] || [cx, cy]);
        if (others.length && gap(land, ...foot) > b.height * .3) {   // a name that had to stand away from its land is tied to it by a thin line
          const inv = b.m.inverse(), from = mapPt(inv, ...foot), to = mapPt(inv, near[0], near[1]), l = document.createElementNS('http://www.w3.org/2000/svg', 'line');
          for (const [k,v] of Object.entries({ x1:from[0], y1:from[1], x2:to[0], y2:to[1] })) l.setAttribute(k, f1(v));
          l.setAttribute('style', 'stroke:currentColor;stroke-width:1;opacity:.6;fill:none'); l.dataset.leader = '1';
          q.t.parentNode.insertBefore(l, q.t); q.t._leader = l;
        }
        taken.push(q.b);
      } };
    settle([]);
    const used = names.map(q => landOf(q.t) ? { ...q.b, soft: true } : q.b);
    for (const p of pins) {
      const {x, y, label:b} = p, w = b.width/2, h = b.height/2;
      let best = Infinity, dx, dy;
      for (const [i,j] of [[1,0],[-1,0],[0,-1],[0,1],[1,-1],[1,1],[-1,-1],[-1,1]]) {
        const cx = x + i*(w+7), cy = y + j*(h+6);
        let cost = i && j ? 2 : 0;
        if (cx-w < 0 || cx+w > W || cy-h < 0 || cy+h > H) cost += 15;
        cost += crossed(cx, cy, w, h) * .2;
        if (routes.some(([a,b]) => Math.abs(a-cx) < w+3 && Math.abs(b-cy) < h+3)) cost += 20;
        if (p.inv) {   // keep the name on its own side of a border, if it fits
          for (const px of [cx-w*.7, cx, cx+w*.7]) {
            if (!p.home.isPointInFill(new DOMPoint(...mapPt(p.inv, px, cy)))) cost += px === cx ? 8 : 2;
          }
        }
        for (const q of used) if (q.x < cx+w+2 && q.x+q.width > cx-w-2 && q.y < cy+h+2 && q.y+q.height > cy-h-2) cost += q.soft ? 3 : 30;
        for (const q of pins) if (q !== p) {
          if (Math.abs(cx-q.x) < w+5 && Math.abs(cy-q.y) < h+5) cost += 30;
          const dist = Math.hypot(x-q.x, y-q.y);
          if (dist && dist < 2*h) cost -= 4*(i*(x-q.x)+j*(y-q.y))/(dist*Math.hypot(i,j));
        }
        if (cost < best) { best = cost; dx = cx-w; dy = cy-h; }
      }
      nudge(p.text, b.m, dx-b.x, dy-b.y);
      p.text._pin = true; p.text._home = p.text._set = [p.text.getAttribute('x'), p.text.getAttribute('y')];
      used.push({ x:dx, y:dy, width:b.width, height:b.height });
    }
    settle(used.slice(names.length));   // and once more, now that the pins' own names stand
  }
  function offLines(svg, wide, only) {   /* in a free drawing a label that lies across a line or another word may be nudged a little from where the hand put it: about its own height at most, or set a little smaller. If that does not clear it, it stays where the hand put it, and the hand is told in one line which label lies on what (it counts towards the drawing being crowded). The page never carries a label across a drawing */
    const ts = labelsOf(svg); let stuck = 0; if (!ts.length || ts.length > 40) return 0; const thEl = svg.closest('.thing'), tid = thEl ? thEl.dataset.id : 'the drawing';
    const pts = [], pe = [], ends = []; let n = 0;   /* ends: the straight short strokes that may be a label's own leader */
    for (const e of svg.querySelectorAll('path,line,polyline,polygon,rect,circle,ellipse')) { if (++n > 260 || e.closest('.gone, defs, clipPath') || e.classList.contains('bead') || e.classList.contains('leader') || e.getAttribute('stroke') === 'none') continue; if (!e._pts) { e._pts = []; try { const L = e.getTotalLength(), k = clamp(Math.round(L / 3), 2, 90); for (let i = 0; i <= k; i++) { const q = e.getPointAtLength(L * i / k); e._pts.push(q.x, q.y); } } catch (er) {} } const m = e._pts.length && inRoot(svg, e); if (!m) continue; const p0 = mapPt(m, e._pts[0], e._pts[1]), p1 = mapPt(m, e._pts[e._pts.length - 2], e._pts[e._pts.length - 1]); if (e.localName === 'line' || (e.localName === 'path' && !/[CQSAcqsa]/.test(e.getAttribute('d') || '') && ((e.getAttribute('d') || '').match(/[LlHhVv]/g) || []).length <= 2)) ends.push([e, p0, p1]); for (let i = 0; i < e._pts.length; i += 2) { pts.push(...mapPt(m, e._pts[i], e._pts[i + 1])); pe.push(e); } }
    mapLabels(svg, ts, pts, pe);
    const obs = []; try { const sl = B.slides[B.cur], me = sl.things[tid]; if (!me || !me.free || me.x !== undefined) { const rt = svg.querySelector(':scope > g') || svg, iv = rt.getScreenCTM().inverse(); for (const k in sl.things) { const o = sl.things[k]; if (k === 'board' || !o.free || o.over || o.tucked || !o.el || o.el.contains(svg) || o.el.classList.contains('gone') || o.el.getAnimations().some(q => /^(left|top|width|translate|transform)$/.test(q.transitionProperty || '') && q.playState !== 'finished')) continue; const r = (o.svg || o.frame || o.el).getBoundingClientRect(); if (r.width < 4 || r.height < 4) continue; obs.push([rQuad(r).map(p => mapPt(iv, p[0], p[1])), k]); } } } catch (er) {}   /* the other things on the board: a label keeps off them too, once the drawing has its place; one on its way elsewhere is not in the way */
    const holders = Array.from(svg.querySelectorAll('rect, circle, ellipse, polygon, path')).filter(e => e.localName !== 'path' || /z\s*$/i.test(e.getAttribute('d') || '')).filter(e => !e.closest('.moving, .gone, defs, clipPath')).map(e => [e, boxIn(svg, e)]).filter(q => q[1]);
    const heldBy = b => new Set(holders.filter(([, h]) => { const m = b.height * .2; return b.x >= h.x - m && b.y >= h.y - m && b.x + b.width <= h.x + h.width + m && b.y + b.height <= h.y + h.height + m && h.width * h.height < b.width * b.height * 12; }).map(q => q[0]));   /* a sign, a box, a ring drawn round its words: its outline is not a line the words lie across */
    const partOf = e => { const g = e && e.closest('[data-aid]'); return g ? g.dataset.aid : ''; };
    for (const t of ts) { if ((only && !only.has(t)) || t._over || t._pin && !t._hand) continue; if (t._leader) { t._leader.remove(); t._leader = null; }
      const ax = t.getAttribute('x'), ay = t.getAttribute('y'), fsa = t.getAttribute('font-size'); if (!t._home || !t._set || t._set[0] !== ax || t._set[1] !== ay) { t._home = [ax, ay]; t._said = ''; } else if (ax !== t._home[0] || ay !== t._home[1]) { if (t._home[0] !== null) t.setAttribute('x', t._home[0]); if (t._home[1] !== null) t.setAttribute('y', t._home[1]); }   /* judged from where the hand put it, every time, so that nudges never add up to a journey */
      const done = () => { t._set = [t.getAttribute('x'), t.getAttribute('y')]; }; let b = boxIn(svg, t), lb, inv; if (!b) { done(); continue; } try { lb = t.getBBox(); inv = b.m.inverse(); } catch (er) { done(); continue; }
      const cup = holders.filter(([e, h]) => { const cx = b.x + b.width / 2, cy = b.y + b.height / 2; return b.width > h.width * .9 && b.width < h.width * 1.4 && b.height < h.height * 1.1 && h.height < b.height * 5 && cx > h.x + h.width * .3 && cx < h.x + h.width * .7 && cy > h.y && cy < h.y + h.height; }).sort((p, q) => p[1].width - q[1].width)[0];   /* words a little too wide for the balloon or the sign they were written in are set to fit it, and stay in it */
      if (cup) { const fz = num(parseFloat(fsa || getComputedStyle(t).fontSize), 14); t._cap = fz * cup[1].width * .84 / b.width; t.setAttribute('font-size', f1(t._cap)); const b2 = boxIn(svg, t); if (b2) { nudge(t, b2.m, 0, (b.y + b.height * .5) - (b2.y + b2.height * .5)); b = boxIn(svg, t) || b2; try { lb = t.getBBox(); inv = b.m.inverse(); } catch (er) {} } }
      const lead = new Set(), nr = (p, r) => Math.hypot(Math.max(b.x - p[0], 0, p[0] - b.x - b.width), Math.max(b.y - p[1], 0, p[1] - b.y - b.height)) < r; for (const q of ends) if (nr(q[1], b.height * 1.1) !== nr(q[2], b.height * 1.1)) lead.add(q[0]);   /* a short straight line with one end at this label is its leader, not something it must keep off */
      const own = heldBy(b), sign = Array.from(own).filter(e => { const c = getComputedStyle(e); return /^rgb\(/.test(c.fill) && c.fillOpacity * c.opacity > .9; }).pop();   /* words on a painted sign: what the sign covers does not lie across them */
      const box = (holders.filter(q => own.has(q[0])).sort((p, q) => p[1].width * p[1].height - q[1].width * q[1].height)[0] || [])[0];
      if (sign) for (const e of new Set(pe)) if (e.compareDocumentPosition(sign) & 4) own.add(e);
      const tq0 = quadOf(svg, t), tq = tq0 && (cx => tq0.map(p => [cx + (p[0]-cx)*(1 + .6*b.height/b.width), p[1]]))((tq0[0][0]+tq0[1][0]+tq0[2][0]+tq0[3][0])/4), oth = ts.filter(o => o !== t && !o.closest('.gone')).map(o => [quadOf(svg, o), o]).filter(q => q[0]);
      const cost = (dx, dy, why) => { const x0 = b.x + dx + b.width * .04, x1 = b.x + dx + b.width * .96, y0 = b.y + dy + b.height * .18, y1 = b.y + dy + b.height * .86, lx0 = lb.x + lb.width * .04, lx1 = lb.x + lb.width * .96, ly0 = lb.y + lb.height * .18, ly1 = lb.y + lb.height * .86; let c = 0; const hit = {}; for (let i = 0; i < pts.length; i += 2) { if (pts[i] < x0 || pts[i] > x1 || pts[i + 1] < y0 || pts[i + 1] > y1 || lead.has(pe[i / 2]) || own.has(pe[i / 2])) continue; const q = mapPt(inv, pts[i] - dx, pts[i + 1] - dy); if (q[0] > lx0 && q[0] < lx1 && q[1] > ly0 && q[1] < ly1) { const w = Math.abs(q[1] - (lb.y + lb.height * .52)) < lb.height * .2 ? 2 : 1; c += w; if (why) { const a = partOf(pe[i / 2]) || 'a line'; hit[a] = (hit[a] || 0) + w; } } }   /* tested against the word's own box, turned as it is turned; a stroke through the middle of the letters counts double, one grazing their edge once */
        if (tq) { const mq = qMove(tq, dx, dy); for (const o of oth) if (qInter(mq, o[0]) > .05 * Math.min(Math.abs(pArea(mq)), Math.abs(pArea(o[0])))) { c += 16; if (why) hit['"' + o[1].textContent.trim().slice(0, 16) + '"'] = 99; } for (const o of obs) if (qInter(mq, o[0]) > 4) { c += 16; if (why) hit[o[1]] = 98; } }
        if (why) { const k = Object.keys(hit).sort((p, q) => hit[q] - hit[p])[0]; return k || ''; } return c; };
      const c0 = cost(0, 0); if (c0 < 3) { done(); continue; }   /* clear (the outline of its own sign or ring does not count) */
      const h = b.height; let best = [c0, 0, 0]; for (const fy of [0, -.45, .45, -.8, .8, -1.1, 1.1]) for (const fx of [0, -.35, .35, -.7, .7, -1.05, 1.05]) { if ((!fx && !fy) || Math.hypot(fx, fy) > 1.15) continue; const dx = fx * h, dy = fy * h; if (box && !heldBy({ x: b.x + dx, y: b.y + dy, width: b.width, height: b.height }).has(box)) continue; const c = cost(dx, dy) + Math.hypot(fx, fy) * .3; if (c < best[0]) best = [c, dx, dy]; }   /* at most about its own height, in any direction, and never off the sign or out of the box it was written in */
      if (best[0] < 3) { nudge(t, b.m, best[1], best[2]); done(); continue; }
      let mv = 0; if (c0 >= 16 && best[0] < 16) { nudge(t, b.m, best[1], best[2]); mv = 1; }   /* off another word, even if a line still crosses it: words on words is the worse fault */
      if (!mv && !t._shr) { const fz = num(parseFloat(fsa || getComputedStyle(t).fontSize), 14); t.setAttribute('font-size', f1(fz * .85)); const q2 = quadOf(svg, t); let bad = 0; if (q2) { for (let i = 0; i < pts.length && bad < 3; i += 2) if (!lead.has(pe[i / 2]) && !own.has(pe[i / 2]) && inQ(q2, pts[i], pts[i + 1])) bad++; if (oth.some(o => qInter(q2, o[0]) > .05 * Math.min(Math.abs(pArea(q2)), Math.abs(pArea(o[0])))) || obs.some(o => qInter(q2, o[0]) > 4)) bad = 9; } if (q2 && bad < 3) { t._shr = 1; done(); continue; } if (fsa) t.setAttribute('font-size', fsa); else t.removeAttribute('font-size'); }   /* or a size smaller where it stands */
      stuck++; done(); const on = cost(mv ? best[1] : 0, mv ? best[2] : 0, true), key = t._home.join(',') + '|' + on; if (t._said !== key) { t._said = key; (svg._stuck = svg._stuck || []).push('in ' + tid + ' "' + (t.textContent || '').trim().slice(0, 18) + '" lies on ' + (on || 'other lines') + ' and the page has left it where you put it: move it, drop it or start a fresh view'); } }
    return stuck; }
  function shedIn(s, op) {   /* the overlays of a drawing that have done their work fade out: the parts the server names, and the unnamed labels and strokes that later sends added and that have stood "older" seconds. The first drawing stays */
    const th = s.things[str(op.in, 24)]; if (!th || !th.g) return; const older = num(op.older, 60) * 1000, keep = new Set((Array.isArray(op.keep) ? op.keep : []).map(v => String(v).split('.').pop())), t = now(), go = e => { e.classList.add('gone'); if (e._leader) e._leader.remove(); for (const q of e.querySelectorAll ? e.querySelectorAll('text') : []) if (q._leader) q._leader.remove(); setTimeout(() => e.remove(), quick ? 0 : 600); };
    const sh = th.shapes || {}, drawn = g => !!(g && g.querySelector && g.querySelector('path,line,polyline,polygon,rect,circle,ellipse')), want = new Set((Array.isArray(op.parts) ? op.parts : []).map(p => str(p, 24)).filter(p => sh[p] && sh[p].isConnected)), kept = [];
    const ownOf = e => { const b = th.svg && boxIn(th.svg, e); if (!b) return null; let best = null, bd = Infinity; for (const k in sh) { const g = sh[k]; if (!g || !g.isConnected || g === e || g.contains(e) || e.contains(g) || !drawn(g)) continue; const q = boxIn(th.svg, g); if (!q) continue; const d = Math.hypot(Math.max(q.x - b.x - b.width, 0, b.x - q.x - q.width), Math.max(q.y - b.y - b.height, 0, b.y - q.y - q.height)); if (d < bd) { bd = d; best = k; } } return bd < b.height * 2.5 ? best : null; };   /* the part a label names: the nearest drawn part, within a couple of its heights */
    for (const k in sh) { const e = sh[k]; if (!e || !e.isConnected || drawn(e) || !(e.textContent || '').trim()) continue; const o = ownOf(e); if (o && want.has(k) !== want.has(o)) { want.delete(k); want.delete(o); kept.push(o + ' with its label ' + k); } }   /* a label and the thing it names go together: if one of them is to stay, both stay */
    if (kept.length) (s.kcSaid = s.kcSaid || []).push('shed in ' + th.id + ' kept ' + kept.slice(0, 3).join(', ') + ': name both to take them');
    for (const p of want) { const g = sh[p]; go(g._w || g); delete sh[p]; }
    for (const c of Array.from(th.g.children)) { if (!(c._ly > 0) || c.classList.contains('gone') || c.classList.contains('leader') || (c.dataset && c.dataset.aid) || t - (c._t || t) < older) continue; if (c.matches('.mv') && c.dataset.aid && keep.has(c.dataset.aid)) continue; go(c); }
    setTimeout(() => { markSweep(s); settleLabels(th); changed(); }, quick ? 0 : 650); }
  function markSweep(s) { const lost = m => { if (!m.on) return false; const f = find(s, m.on); return !f || (f.shape && (!f.shape.isConnected || f.shape.classList.contains('gone'))) || (m.el && (!m.el.isConnected || m.el.closest('.gone'))); }; for (const m of s.marks.filter(lost)) { m.g.classList.add('gone'); const g = m.g; setTimeout(() => g.remove(), 400); } s.marks = s.marks.filter(m => !lost(m)); }   /* a ring or highlight on a part goes when the part goes */
  function settleLabels(th) { if (th && th.kind === 'art' && th.svg && th.svg.isConnected) { th.stuck = offLines(th.svg); artGrow(th); } }   /* after parts have moved: the labels found again and kept off one another */
  function makeWay(s) {   /* a heading has been written or changed: whatever it would now run across steps aside, as a hand would shift a note to make room for a title */
    const t = obstacles(s, null, false).find(q => q[4] === 'the title'); if (!t) return;
    const ld = leadOf(s); for (const k in s.things) { const th = s.things[k]; if (!th.free || th.over || k === 'board') continue; const z = sizeU(s, th), ix = Math.min(th.x + z[0], t[0] + t[2]) - Math.max(th.x, t[0]), iy = Math.min(th.y + z[1], t[1] + t[3]) - Math.max(th.y, t[1]); if (ix > 0 && iy > 0 && ix * iy > .06 * Math.min(z[0] * z[1], t[2] * t[3])) { if (th === ld && th.y + z[1] + (t[1] + t[3] + 1 - th.y) > BH - 1) continue; resize(s, th, { at: [th.x, Math.max(th.y, t[1] + t[3] + 1)], ink: true }); } } }
  function standClear(s, sh) {   /* a figure, a doodle or a word drawn straight on the board lands clear of what is already written there: a hand would not draw a little man on top of a word. Lines, arrows and rings are left alone (they are meant to touch things); "over": true says it is meant */
    const p = Array.isArray(sh.p) ? sh.p.map(v => num(v, 0)) : [], k = sh.s; if (p.length < 2 || sh.over) return sh; let b, words = false;
    if (k === 'person' || k === 'figure') { const h = num(p[2], 16); b = [p[0] - h * .34, p[1] - h, h * .68, h + (sh.t ? 4.5 : 0)]; } else if (k === 'doodle') { const z = num(p[2], 8); b = [p[0] - z / 2, p[1] - z / 2, z, z]; }
    else if (k === 'text' || k === 'label') { const fs = [2.6, 3.4, 4.4, 6][clamp(Math.round(num(sh.size, 1)), 0, 3)], wd = str(sh.t, 60).length * fs * .5; b = [sh.anchor === 'start' ? p[0] : sh.anchor === 'end' ? p[0] - wd : p[0] - wd / 2, p[1] - fs * .85, wd, fs * 1.1]; words = true; } else return sh;
    const obs = obstacles(s, null, true, words ? b : null).filter(q => !words || !s.things[q[4]] || !BLOCKS.includes(s.things[q[4]].kind)); if (words) { const c = s.canvas.getBoundingClientRect(); if (c.width) for (const k in s.things) { const t = s.things[k]; if (k === 'board' || !t.free || !BLOCKS.includes(t.kind)) continue; for (const e of t.el.querySelectorAll('svg text, figcaption')) { const r = e.getBoundingClientRect(); if (r.width > 4 && r.height > 3 && (e.textContent || '').trim()) obs.push([(r.left - c.left) / c.width * BW, (r.top - c.top) / c.height * BH, r.width / c.width * BW, r.height / c.height * BH, 'words in ' + k]); } } }
    const over = (x, y) => { let ov = 0; for (const q of obs) { const ix = Math.min(x + b[2] + 1, q[0] + q[2]) - Math.max(x - 1, q[0]), iy = Math.min(y + b[3] + .6, q[1] + q[3]) - Math.max(y - .6, q[1]); if (ix > 0 && iy > 0 && ix * iy > .12 * Math.min(b[2] * b[3], q[2] * q[3])) ov += ix * iy; } return ov; }, cl = (x, y) => [clamp(x, 1, Math.max(1, BW - b[2] - 1)), clamp(y, 1, Math.max(1, BH - b[3] - 1))];
    let best = cl(b[0], b[1]), bo = over(best[0], best[1]); const tol = .001; if (bo <= tol && best[0] === b[0] && best[1] === b[1]) return sh;
    for (let rad = 2; rad <= 90 && bo > tol; rad += 2) for (let a = 0; a < 16; a++) { const an = a / 16 * Math.PI * 2, q = cl(b[0] + Math.cos(an) * rad * 1.4, b[1] + Math.sin(an) * rad), ov = over(q[0], q[1]); if (ov < bo - .01) { bo = ov; best = q; if (ov <= tol) break; } }
    const dx = best[0] - b[0], dy = best[1] - b[1]; if (!dx && !dy) return sh; const out = Object.assign({}, sh, { p: [p[0] + dx, p[1] + dy].concat(p.slice(2)) }); if (Array.isArray(sh.tail)) out.tail = [num(sh.tail[0], 0) + dx, num(sh.tail[1], 0) + dy]; return out; }
  function clearOf(s, th) {   /* a big number, once its words are in, is made smaller until it no longer lies on other writing (two big numbers side by side once overprinted into one unreadable figure) */
    if (!th.el || !th.el.isConnected || th.el.classList.contains('gone') || s !== curS()) return; const W = ['text', 'point', 'big', 'formula', 'quote'], R = e => { const r = document.createRange(); r.selectNodeContents(e); const a = r.getBoundingClientRect(), b = e.getBoundingClientRect(); return a.width ? { left: Math.min(a.left, b.left), right: Math.max(a.right, b.right), top: Math.min(a.top, b.top), bottom: Math.max(a.bottom, b.bottom), width: 1, height: 1 } : b; };   /* the writing's own extent: words wider than their box spill past it */
    const hit = () => { const a = R(th.el); return Object.values(s.things).some(q => q !== th && (q.born || 0) <= th.born && q.free && !q.going && q.el && q.el.isConnected && W.includes(q.kind) && !q.el.classList.contains('gone') && (() => { const b = R(q.el), ix = Math.min(a.right, b.right) - Math.max(a.left, b.left), iy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top); return ix > 2 && iy > .3 * Math.min(a.bottom - a.top, b.bottom - b.top); })()); };   /* only a big number, only against what was there before it, only where the writing truly crosses (a heading and the line under it touch, and are left alone) */
    for (let k = 0; k < 6 && (th.tk || 1) > .46 && hit(); k++) { th.tk = Math.max(.45, (th.tk || 1) * .85); th.el.style.setProperty('--tk', th.tk.toFixed(3)); }
  }
  function setSize(th, o) {   /* how wide a thing is and how large its writing. "size": small | large | huge, or a number; "w": its width in board units */
    const e = th.el, k = th.kind, base = FREEW[k] || 60, tk = typeof o.size === 'number' ? clamp(o.size, BLOCKS.includes(k) ? .5 : .8, 3.2) : SIZES[o.size]; if (tk) th.tk = tk; th.tk = th.tk || 1; const w = num(o.w, 0);
    if (BLOCKS.includes(k)) { if (w) th.wU = clamp(w, 8, BW - 2); else if (tk || !th.wU) th.wU = clamp(base * th.tk, 8, BW - 2); e.style.width = pct(th.wU, BW); e.style.maxWidth = ''; e.style.setProperty('--tk', clamp(th.wU / base, .4, 1.7).toFixed(3)); if (k === 'list' && th.order) rowsFit(curS(), th); }
    else { if (w) th.wU = clamp(w, 6, BW - 2);
      // A caption placed over artwork can use the space to its right.
      // Wrapping at the ordinary column width can cover the next line.
      const overlay = k === 'text' && o.over && Array.isArray(o.at);
      const room = overlay ? BW - num(o.at[0], 0) - 2 : base * Math.max(1, th.tk * .85);
      e.style.width = 'max-content'; e.style.maxWidth = pct(th.wU || clamp(room, 20, BW - 6), BW); e.style.setProperty('--tk', th.tk.toFixed(3)); if (w && !tk && (k === 'big' || k === 'formula') && e.isConnected && e.parentElement && e.parentElement.offsetWidth) { /* a width given to a big number or a formula is the room it may take: its writing is made to fit, not left huge and folded */ const mx = e.style.maxWidth; e.style.maxWidth = 'none'; const wu = e.offsetWidth / e.parentElement.offsetWidth * BW; e.style.maxWidth = mx; if (wu > 1 && (wu > w * 1.04 || wu < w * .7)) { th.tk = clamp(th.tk * w * .93 / wu, .66, 3.2); e.style.setProperty('--tk', th.tk.toFixed(3)); } } } }
  function across(s, th, p, z) {   /* the free things a box of this place and size would lie on */
    return Object.values(s.things).filter(q => q !== th && q.free && !q.over && !q.tucked && !q.going && q.x !== undefined && q.el && !q.el.classList.contains('gone') && here(s, q, true) && (() => { const L = sizeU(s, q), ix = Math.min(p[0] + z[0], q.x + L[0]) - Math.max(p[0], q.x), iy = Math.min(p[1] + z[1], q.y + L[1]) - Math.max(p[1], q.y); return ix > .8 && iy > .8; })()).map(q => q.id); }
  function regrow(s) {   /* writing that was made smaller to fit beside its neighbours takes its own size back when they have gone and the room is there: a number left alone on a board is not left small */
    for (const th of Object.values(s.things)) { if (!th.fit0 || th.x === undefined || th.tucked || !th.el || !th.el.isConnected) continue; const was = th.tk || 1, e = th.el; let got = 0; e.classList.add('still');
      for (let t = th.fit0; t > was + .01; t *= .82) { setSize(th, { size: t }); void e.offsetWidth; const z = sizeU(s, th); if (th.x + z[0] <= BW - 1 && th.y + z[1] <= BH - 1 && !across(s, th, [th.x, th.y], z).length) { got = t; break; } }
      setSize(th, { size: was }); void e.offsetWidth; e.classList.remove('still'); if (got) { setSize(th, { size: got }); if (got >= th.fit0 - .01) delete th.fit0; changed(); } } }
  function settle(s, th, o) {   /* a new thing takes its place */
    th.bornAt = now(); let z = sizeU(s, th), p = spot(s, th, o, z[0], z[1]); const ld = BLOCKS.includes(th.kind) && !o.over && !o.aside ? leadOf(s) : null, onLd = (p, z) => ld && ld !== th && ld.x !== undefined && (() => { const L = sizeU(s, ld), ix = Math.min(p[0] + z[0], ld.x + L[0]) - Math.max(p[0], ld.x), iy = Math.min(p[1] + z[1], ld.y + L[1]) - Math.max(p[1], ld.y); return ix > 1 && iy > 1 && ix * iy > .08 * Math.min(z[0] * z[1], L[0] * L[1]); })();
    for (let k = 0; k < 2 && onLd(p, z); k++) { setSize(th, { w: Math.max(14, (th.wU || FREEW[th.kind] || 50) * .72) }); z = sizeU(s, th); p = spot(s, th, o, z[0], z[1]); }   /* a whole new picture never lands on the one leading the board: it takes the free room, smaller if it must */
    if (!BLOCKS.includes(th.kind) && !o.over && !o.aside && (th.kind === 'big' || /large|huge/.test(String(o.size)) || num(o.size, 1) >= 1.3)) { const hits = (p, z) => across(s, th, p, z), tk0 = th.tk || 1;   /* large writing is placed as everything else is: in clear room, a little smaller if it must be, or the hand is told there is none */
      const fitK = th.kind === 'big' || o.fit ? 5 : 2, fitMin = th.kind === 'big' || o.fit ? .45 : .8; for (let k = 0; k < fitK && hits(p, z).length; k++) { setSize(th, { size: Math.max(fitMin, (th.tk || 1) * .82) });   /* a big number (or anything sent with "fit": true) shrinks further, to fit the room there is */ z = sizeU(s, th); p = spot(s, th, o, z[0], z[1]); } if ((th.tk || 1) < tk0 - .01) th.fit0 = tk0; const hh = hits(p, z); if (hh.length) (s.kcSaid = s.kcSaid || []).push(th.id + ' found no clear room of its size and lies across ' + hh.slice(0, 3).join(', ') + ': make room (tuck, shed, a fresh view) or write it smaller'); }
    if (onLd(p, z)) (s.kcSaid = s.kcSaid || []).push(th.id + ' has no clear room beside the lead picture ' + ld.id + ' and lies across it: {"op":"view","go":"right"} gives it fresh ground, or tuck ' + ld.id + ' if it is done with'); th.x = p[0]; th.y = p[1]; th.vk = s.vk | 0; leadLine(s, th); th.el.style.left = pct(th.x, BW); th.el.style.top = pct(th.y, BH); th.over = !!o.over || !!th.aside; settleLabels(th);
    if (!BLOCKS.includes(th.kind)) { s.lastT = th; th.el.style.rotate = ((rng(th.id + 'tilt')() - .5) * 1.7).toFixed(2) + 'deg'; } }
  function resize(s, th, o) {   /* a thing changes size or place, smoothly: measured at its new size first, so that it lands clear of everything else */
    const e = th.el, was = [e.style.width, e.style.maxWidth, e.style.getPropertyValue('--tk')], b0 = th.x !== undefined ? [th.x, th.y].concat(sizeU(s, th)) : null; e.classList.add('still'); th.zT = 0; setSize(th, o); const z = sizeU(s, th), to = [e.style.width, e.style.maxWidth, e.style.getPropertyValue('--tk')];
    const p = spot(s, th, o, z[0], z[1]); if (th.bandSet) { th.bandSet = false; to[1] = e.style.maxWidth; } leadLine(s, th); e.style.width = was[0]; e.style.maxWidth = was[1]; e.style.setProperty('--tk', was[2]); void e.offsetWidth; e.classList.remove('still');
    e.style.width = to[0]; e.style.maxWidth = to[1]; e.style.setProperty('--tk', to[2]); if (b0 && (Math.abs(p[0] - b0[0]) > 1.5 || Math.abs(p[1] - b0[1]) > 1.5 || Math.abs(z[0] - b0[2]) > 2)) inkGo(s, b0); th.x = p[0]; th.y = p[1]; th.vk = s.vk | 0; e.style.left = pct(th.x, BW); e.style.top = pct(th.y, BH); if (o.over !== undefined) th.over = !!o.over; th.zU = z; th.zT = quick ? 0 : now() + 900; changed(); setTimeout(changed, 950); }
  function leadLine(s, th) { const to = th.leadTo; th.leadTo = null; if (to && !s.links.some(l => l.auto === th.id && l.leader)) linkAdd(s, { from: th.id, to, auto: th.id, leader: true, color: th.color || 'white' }); }   /* a short thin line from words set in the column to the part of the lead picture they name */
  function inkGo(s, b) {   /* strokes drawn straight on the board belong to what they touch: an arrow into a picture, a ring round a word. When that thing moves away, shrinks or is rubbed out, they are rubbed out too, as a hand would do; a stale arrow pointing at nothing is worse than none. (An arrow that should follow two things about is a link.) */
    const ink = s.things.board; if (!ink || !ink.g) return; const inb = (x, y) => x >= b[0] - 1.5 && x <= b[0] + b[2] + 1.5 && y >= b[1] - 1.5 && y <= b[1] + b[3] + 1.5;
    for (const g of Array.from(ink.g.children)) { if (g.classList.contains('gone')) continue; let q; try { q = gbox(g); } catch (e) { continue; } if (q.width * q.height > BW * BH * .3) continue; const ix = Math.min(q.x + q.width, b[0] + b[2]) - Math.max(q.x, b[0]), iy = Math.min(q.y + q.height, b[1] + b[3]) - Math.max(q.y, b[1]); let hit = ix > 0 && iy > 0 && (ix * iy > .25 * Math.max(.01, q.width * q.height) || (ix * iy > .25 * b[2] * b[3] && q.width * q.height < 8 * b[2] * b[3])); if (!hit && g.querySelector('text') && !g.querySelector('path')) hit = (ix > 0 && iy > -3.5) || (iy > 0 && ix > -3.5);
      if (!hit) { const pth = g.querySelector('path, line, polyline'); try { if (pth && pth.getTotalLength) { const L = pth.getTotalLength(), p0 = pth.getPointAtLength(0), p1 = pth.getPointAtLength(L); hit = inb(p0.x + q.d[0], p0.y + q.d[1]) || inb(p1.x + q.d[0], p1.y + q.d[1]); } } catch (e) {} }
      if (hit) { g.classList.add('gone'); setTimeout(() => g.remove(), quick ? 0 : 450); if (g.dataset.sid) delete ink.shapes[g.dataset.sid]; } } }
  const edgeOf = to => { const a = String(to || '').toLowerCase(); return /left/.test(a) ? 'left' : /right/.test(a) ? 'right' : /^(top|above)$/.test(a) ? 'top' : /^(bottom|below)$/.test(a) ? 'bottom' : null; };
  function shelve(s) {   /* the shelf: things that are finished with stand small in one neat line along an edge, in the order they were put away, like thumbnails of where the talk has been. One line, evenly spaced, and not four corners: leftovers scattered round a board look like leftovers */
    for (const side of ['right', 'left', 'top', 'bottom']) { const m = Object.values(s.things).filter(t => t.tucked && t.shelf === side && t.free && here(s, t)).sort((x, y) => x.tkAt - y.tkAt); const tt = (side === 'left' || side === 'right') && s.title ? obstacles(s, null, false).find(q => q[4] === 'the title') : null; let run = side === 'top' || side === 'bottom' ? BW - 3 : tt && (side === 'left' ? tt[0] < 30 : tt[0] + tt[2] > BW - 30) ? tt[1] + tt[3] + 1.5 : side === 'left' && s.title ? 12 : 3;
      for (const th of m) { const z = th.zU && th.zT ? th.zU : sizeU(s, th), at = side === 'right' ? [BW - z[0] - 2.5, run] : side === 'left' ? [2.5, run] : side === 'top' ? [run - z[0], 3] : [run - z[0], BH - z[1] - 3]; run += side === 'right' || side === 'left' ? z[1] + 2.2 : -(z[0] + 3);
        const lies = (p, q) => { for (const k in s.things) { const o = s.things[k]; if (o === th || k === 'board' || !o.free || o.tucked || o.labAway || o.x === undefined || o.el.classList.contains('gone') || !here(s, o, true)) continue; const oz = sizeU(s, o), ix = Math.min(p[0] + q[0], o.x + oz[0]) - Math.max(p[0], o.x), iy = Math.min(p[1] + q[1], o.y + oz[1]) - Math.max(p[1], o.y); if (ix > .5 && iy > .5 && ix * iy > .04 * Math.min(q[0] * q[1], oz[0] * oz[1])) return k; } return ''; };   /* the shelf never covers anything standing in the frame */
        const hit = lies(at, z); if (hit && (th.shelfTry | 0) < 3) { const alt = ['bottom', 'right', 'top', 'left'].filter(q => q !== side && !(th.shelfTried || []).includes(q)); if (alt.length) { (th.shelfTried = th.shelfTried || [side]).push(alt[0]); th.shelfTry = (th.shelfTry | 0) + 1; th.shelf = alt[0]; return shelve(s); } }   /* the shelf asked for is blocked here: the next edge that has room, in one line, rather than small things piled wherever they fit */
        if (hit) { if (th.offShelf && th.x !== undefined && !lies([th.x, th.y], z)) continue; th.offShelf = true; resize(s, th, { at, ink: true }); th.over = false; const z2 = th.zU || z, still = lies([th.x, th.y], z2); (s.kcSaid = s.kcSaid || []).push(th.id + ' was put away, but its place on the shelf (' + side + ') would have covered ' + hit + (still ? '; there is no clear room on this board, so it lies on ' + still + ': drop it, or tuck less' : ': it stands small in the nearest clear room instead')); continue; }
        th.offShelf = false; if (th.x === undefined || Math.abs(th.x - at[0]) > .3 || Math.abs(th.y - at[1]) > .3) { resize(s, th, { at, over: true }); th.over = false; } } } }
  function restoreArt(th) { if (!th || th.kind !== 'art' || !th.svg || th.onPic) return;   /* a drawing as the hand drew it: labels at their own size and place, and the frame back to the drawing's own, so that what was done to it on the shelf or while small does not come back with it. Then the frame is measured again round what is really drawn */
    for (const e of th.svg.querySelectorAll('text')) { if (e._fs0) e.setAttribute('font-size', f1(e._fs0)); e._shr = 0; if (e._home && e._set && e._set[0] === e.getAttribute('x') && e._set[1] === e.getAttribute('y')) { if (e._home[0] !== null) e.setAttribute('x', e._home[0]); if (e._home[1] !== null) e.setAttribute('y', e._home[1]); e._set = [e.getAttribute('x'), e.getAttribute('y')]; } }
    const v0 = th.vb0; if (v0) { const vb = th.svg.viewBox.baseVal; if (Math.abs(vb.x - v0.x) > .5 || Math.abs(vb.y - v0.y) > .5 || Math.abs(vb.width - v0.w) > .5 || Math.abs(vb.height - v0.h) > .5) { th.svg.setAttribute('viewBox', f1(v0.x) + ' ' + f1(v0.y) + ' ' + f1(v0.w) + ' ' + f1(v0.h)); th.svg.style.aspectRatio = v0.w + ' / ' + v0.h; th.svg.style.setProperty('--ar', (v0.w / v0.h).toFixed(3)); } } th.grown = 0;
    if (th.svg.isConnected) { th.stuck = offLines(th.svg); artGrow(th); } }
  function untuck(s, th) { if (!th.tucked) return; th.tucked = false; th.backAt = now(); delete th.shelf; restoreArt(th); th.el.classList.remove('tucked'); setTimeout(() => shelve(s), 0); }
  function shortfall(s, th, asked) {   /* a picture asked to stand at a width and standing at much less is said plainly, with why: the hand can then make room, ask for less, or let it be */
    setTimeout(() => { if (!th.el || !th.el.isConnected || th.tucked || th.el.classList.contains('gone') || !(asked > 0)) return; const z = sizeU(s, th), got = z[0]; if (!(got < asked * .88)) return; const why = [], ar = z[1] / Math.max(1, z[0]);
      if (asked * ar > BH - 4) why.push('at ' + Math.round(asked) + ' wide it would be ' + Math.round(asked * ar) + ' tall and the board is 90 (its frame is ' + (th.svg && th.vb0 && th.svg.viewBox.baseVal.height > th.vb0.h * 1.05 ? 'taller than the drawing, with room for labels round it' : 'that tall') + ')');
      const b = [th.x, th.y, z[0], z[1]], nb = Object.values(s.things).filter(q => q !== th && q.free && !q.tucked && q.x !== undefined && q.el && !q.el.classList.contains('gone') && here(s, q, true) && !th.el.contains(q.el)).filter(q => { const r = sizeU(s, q); return q.x < b[0] + b[2] + 2.5 && q.x + r[0] > b[0] - 2.5 && q.y < b[1] + b[3] + 2.5 && q.y + r[1] > b[1] - 2.5; }).map(q => q.id);
      if (nb.length && !why.length) { const ns = nb.slice(0, 4); why.push(ns.join(', ') + (ns.length > 1 ? ' hold' : ' holds') + ' the room beside it: move, tuck or erase ' + (ns.length > 1 ? 'them' : 'it') + ' and send the lead again'); }
      (s.kcSaid = s.kcSaid || []).push(th.id + ': asked ' + Math.round(asked) + ' wide, is ' + Math.round(got) + ' wide' + (why.length ? ': ' + why.join('; ') : '')); changed(); }, quick ? 0 : 1600); }
  function tuck(s, ids, to, drop) {   /* finished with for now: shrunk and stood on the shelf, still there to point back to. "to" names the edge (right unless told: left, top, bottom); the shelf holds a few, and an old talk may name what falls off the far end ("drop") */
    const side = edgeOf(to) || s.shelfSide || 'right'; if (edgeOf(to)) s.shelfSide = side;
    for (const id of ids) { const th = s.things[id]; if (!th || !th.free || th.tucked) continue; restoreArt(th); th.was = { wU: th.wU, tk: th.tk }; th.tucked = true; th.shelf = side; th.shelfTry = 0; th.shelfTried = null; th.tkAt = (s.nTuck = (s.nTuck || 0) + 1); if (s.lastT === th) s.lastT = null; if (s.leadT === th) s.leadT = null; th.el.classList.add('tucked'); { const cut = l => String(l.from || '').split('.')[0] === id || String(l.to || '').split('.')[0] === id || (l.a && (th.el.contains(l.a) || th.el.contains(l.b))); const held = m => m.on === id || String(m.on || '').startsWith(id + '.'); for (const l of s.links.filter(cut).concat(s.marks.filter(held))) { l.g.classList.add('gone'); const g = l.g; setTimeout(() => g.remove(), 400); } s.links = s.links.filter(l => !cut(l)); s.marks = s.marks.filter(m => !held(m)); }
      const block = BLOCKS.includes(th.kind); resize(s, th, Object.assign({ at: [th.x, th.y], over: true }, block ? { w: clamp((th.wU || 40) * .46, 12, 22) } : { size: Math.max(.7, (th.tk || 1) * .6), w: 44 })); if (!block && th.zU && th.zU[0] > 26) resize(s, th, { at: [th.x, th.y], over: true, size: Math.max(.6, th.tk * 26 / th.zU[0]), w: 27 }); if (block && th.zU && th.zU[1] > 17) resize(s, th, { at: [th.x, th.y], over: true, w: Math.max(9, th.wU * 17 / th.zU[1]) }); th.over = false; }
    for (const id of (Array.isArray(drop) ? drop : [])) if (s.things[str(id, 24)]) erase(str(id, 24)); shelve(s); }
  function wipe(s, op) {   /* the cloth across the board: everything goes but what is named to keep, which stays where it is; the server names what goes onto the shelf instead ("tuck") */
    const keep = new Set((Array.isArray(op.keep) ? op.keep : []).map(v => str(v, 24))), stay = new Set((Array.isArray(op.stay) ? op.stay : []).map(v => str(v, 24))), kept = k => keep.has(k) || stay.has(k) || [...stay].some(q => s.things[q] && s.things[q].el.contains(s.things[k].el)) || [...keep].some(q => s.things[q] && s.things[q].el.contains(s.things[k].el));
    const ids = Object.keys(s.things).filter(k => k !== 'board' && !kept(k) && here(s, s.things[k])).sort((a, b) => (s.things[a].x || 0) - (s.things[b].x || 0)); ids.forEach((k, i) => { const th = s.things[k]; if (quick) erase(k); else { th.going = true; setTimeout(() => { if (s.things[k] === th) erase(k, s); }, i * 60); } });   /* what is on its way out no longer holds its place: what comes next in the same breath has the whole board */
    const ink = s.things.board; if (ink) { for (const g of Array.from(ink.g.children)) { let q = null; try { q = gbox(g); } catch (e) {} if (keep.has(g.dataset.sid || '') || (q && (q.x + q.width / 2 < 0 || q.x + q.width / 2 > BW || q.y + q.height / 2 < 0 || q.y + q.height / 2 > BH))) continue; if (g.dataset.sid) delete ink.shapes[g.dataset.sid]; g.classList.add('gone'); setTimeout(() => g.remove(), quick ? 0 : 500); } ink.lb = []; }
    const cut = new Set(ids.concat(['board'])), lost = l => [l.from, l.to].some(e => !e || cut.has(String(e).split('.')[0])); for (const l of s.links.filter(lost)) { l.g.classList.add('gone'); const g = l.g; setTimeout(() => g.remove(), 400); } s.links = s.links.filter(l => !lost(l)); s.el.classList.remove('focus');   /* an arrow goes with either end; one between things that stay (kept, or in another region of the canvas) stays */ s.lastT = null; s.leadT = null; titleSet(s, op.title || ''); camera(s, {}); const shelf = (Array.isArray(op.tuck) ? op.tuck : []).map(v => str(v, 24)); const t0 = now(); if (shelf.length) setTimeout(() => tuck(s, shelf.filter(k => s.things[k] && !(s.things[k].backAt > t0)), null), quick ? 0 : 350); B.penAt = Math.max(B.penAt, now() + (quick ? 0 : 500)); changed(); }
  function leadPair(s, op) {   /* two or three pictures meant to be seen together: laid out once, side by side, the same height, each as large as the board allows; nothing slides over anything and nothing grows back later */
    const ts = op.id.map(v => s.things[str(v, 24)]).filter(t => t && t.free && BLOCKS.includes(t.kind)).slice(0, 3); if (ts.length < 2) { if (ts.length) lead(s, Object.assign({}, op, { id: ts[0].id })); return; } ts.forEach(t => untuck(s, t));
    const top = s.title ? 12 : 4, bot = BH - 4, gap = 3, AW = BW - 4 - gap * (ts.length - 1), AH = bot - top, r = ts.map(t => { const z = t.zU || sizeU(s, t); return z[0] / Math.max(1, z[1]); }), H = Math.min(AH, AW / r.reduce((p, q) => p + q, 0)), ws = r.map(q => q * H), tot = ws.reduce((p, q) => p + q, 0) + gap * (ts.length - 1);
    const lift = Object.values(s.things).filter(t => !ts.includes(t) && !t.over); lift.forEach(t => { t.over = true; }); let x = (BW - tot) / 2; ts.forEach((t, i) => { resize(s, t, { at: [x, top + (AH - H) / 2], w: ws[i], over: true }); t.over = false; x += ws[i] + gap; }); lift.forEach(t => { t.over = false; }); s.leadT = ts[0];
    if (Math.min(...ws) < 30) (s.kcSaid = s.kcSaid || []).push(ts.map(t => t.id).join(' and ') + ' side by side are only ' + Math.round(Math.min(...ws)) + ' wide each, small for the back row: {"op":"slide"} for one of them, or tuck what is not needed now');
    changed(); }
  function lead(s, op) { if (Array.isArray(op.id)) return leadPair(s, op);   /* one thing takes the board: it grows and goes to the middle (or where "at" says), and whatever it would cover steps aside to the nearest clear place. The one-move way to change what the room is looking at */
    const id = str(op.id, 24), th = s.things[id]; if (!th || !th.free) return; const z0 = th.tucked && th.was ? th.was : th; untuck(s, th); const block = BLOCKS.includes(th.kind);
    const big = block ? { w: op.w ? clamp(num(op.w, 78), 20, 130) : clamp(Math.max((z0.wU || FREEW[th.kind] || 60) * 1.45, 78), 20, BW - 44) } : (typeof op.size === 'number' || SIZES[op.size] ? { size: op.size } : { size: clamp((z0.tk || 1) * 1.5, 1.7, 2.4) });
    resize(s, th, Object.assign({ at: op.at || (block ? 'right' : 'centre'), over: true }, big)); th.over = false; s.leadT = th;   /* to one side unless told: the other side is a column for the words about it */ const a = [th.x, th.y, th.zU[0], th.zU[1]];
    const rest = Object.keys(s.things).map(k => s.things[k]).filter(t => t !== th && t.free && !t.tucked && !t.over && t.id !== 'board' && !th.el.contains(t.el) && !(t.lab && t.lab.of === th.id) && here(s, t, true)).map(t => { const z = sizeU(s, t), ix = Math.min(a[0] + a[2] + 1.6, t.x + z[0]) - Math.max(a[0] - 1.6, t.x), iy = Math.min(a[1] + a[3] + .9, t.y + z[1]) - Math.max(a[1] - .9, t.y); return [t, ix > 0 && iy > 0 ? ix * iy : 0, z]; }).filter(q => q[1] > .06 * Math.min(a[2] * a[3], q[2][0] * q[2][1])).sort((p, q) => q[1] - p[1]);
    const hitsLd = t => { const z = t.zU || sizeU(s, t), ix = Math.min(a[0] + a[2], t.x + z[0]) - Math.max(a[0], t.x), iy = Math.min(a[1] + a[3], t.y + z[1]) - Math.max(a[1], t.y); return ix > .8 && iy > .8; };
    for (const q of rest) { const t = q[0]; resize(s, t, { at: [t.x, t.y], ink: true }); if (BLOCKS.includes(t.kind) && op.shrink !== false && hitsLd(t)) { resize(s, t, { at: [t.x, t.y], ink: true, w: Math.max(16, (t.wU || 40) * .8) }); if (hitsLd(t) || (t.wU || 99) < 30) (s.kcSaid = s.kcSaid || []).push(t.id + ' has no room beside ' + th.id + ' at a readable size: {"op":"lead","id":["' + th.id + '","' + t.id + '"]} lays the two out side by side once, each as large as fits; or {"op":"slide"} gives the new picture a fresh board; or tuck ' + t.id); } }   /* a picture in the way moves at its own size if there is room; it is made smaller only if there is not, and then the hand is told */ if (block) shortfall(s, th, big.w); changed(); }
  function labelOwn(th, e) { const sh = th.shapes || {}, drawn = g => !!(g && g.querySelector && g.querySelector('path,line,polyline,polygon,rect,circle,ellipse')), b = th.svg && boxIn(th.svg, e); if (!b) return null; let best = null, bd = Infinity; for (const k in sh) { const g = sh[k]; if (!g || !g.isConnected || g === e || g.contains(e) || e.contains(g) || !drawn(g)) continue; const q = boxIn(th.svg, g); if (!q) continue; const d = Math.hypot(Math.max(q.x - b.x - b.width, 0, b.x - q.x - q.width), Math.max(q.y - b.y - b.height, 0, b.y - q.y - q.height)); if (d < bd) { bd = d; best = k; } } return bd < b.height * 2.5 ? best : null; }   /* the part a label names: the nearest drawn part, within a couple of its heights */
  // A brief motion on existing ink. Add to the original transform, leave the
  // layout and labels alone, and never replay spent gestures on a late join.
  function motion(s, op) {
    // A lasting move is part of the picture, including for a late arrival.
    // Resolve relative names against the drawing before handing off to partMove.
    const parent = op.id || op.in, parts = [];
    if (Array.isArray(op.parts)) {
      for (const q of op.parts.slice(0, 30)) {
        const part = typeof q === 'string' ? { id:q } : q;
        if (!part || typeof part.id !== 'string' || !part.id) continue;
        const id = parent && parent !== 'board' && !part.id.includes('.') ? parent + '.' + part.id : part.id;
        parts.push({ ...part, id });
      }
    } else parts.push({ id:parent });
    // A trip has a destination. A returning excursion is an explicit gesture.
    if (op.motion === 'travel' && (op.stay || (!op.swing && op.stay !== false && !(op.times > 1)))) {
      const targets = parts.filter(part => {
        const f = find(s, part.id);
        if (!f) return false;
        if (f.shape) {
          for (const prev of f.shape.getAnimations()) if (prev.id === 'board-motion') prev.cancel();
          return true;
        }
        const by = part.by || op.by;
        if (f.free && f.x !== undefined && Array.isArray(by)) {
          f.handT = now();
          resize(s, f, { at: [f.x + num(by[0], 0), f.y + num(by[1], 0)] });
        }
        return false;
      });
      if (targets.length) partMove(s, { ...op, parts:targets });
      return;
    }
    if (quick) return;
    // A single gesture can ripple through named parts on one shared clock.
    const lag = (B.fast ? 0 : Math.max(0, B.penAt - now())) + seconds(op.delay);
    for (const [i, part] of parts.entries()) {
      gesture(s, { ...op, ...part }, lag + i * seconds(op.stagger) + seconds(part.delay));
    }
  }
  function seconds(value) { return 1000 * clamp(num(value, 0), 0, 60); }
  function gesture(s, op, delay) {
    const f = find(s, op.id || op.in), e = f && (f.shape || f.el);
    if (!e || !e.isConnected || !e.animate || f === s.things.board) return;
    // A marked spot is an invisible locator, not a moving piece of the picture.
    if (f.shape && (!e.getBBox || e.classList.contains('spot'))) return;
    const unit = f.shape ? 1 : (s.canvas || s.el).clientWidth / BW;
    if (op.motion === 'hop') {
      const height = f.shape ? e.getBBox().height : e.offsetHeight;
      const rise = clamp(num(op.lift, 0), 0, 500) * unit || height * .26;
      const keys = [0, 1, 0, .1, 0].map((h, i) => ({
        transform: 'translateY(' + (-h * rise) + 'px)',
        offset: [0, .38, .76, .88, 1][i], easing: i % 2 ? 'ease-in' : 'ease-out'
      }));
      return playGesture(e, op, keys, delay, .85);
    }
    const by = Array.isArray(op.by) ? op.by : [];
    const delta = i => clamp(num(by[i], 0), -500, 500) * unit;
    let frames;
    switch (op.motion) {
      case 'travel': frames = ['none', 'translate(' + delta(0) + 'px,' + delta(1) + 'px)', 'none']; break;
      case 'bob': frames = ['none', 'translateY(-8%)', 'none']; break;
      case 'pulse': frames = ['none', 'scale(1.09)', 'none']; break;
      case 'sway': frames = ['none', 'rotate(6deg)', 'rotate(-6deg)', 'none']; break;
      default: return;
    }
    // The object's position is fixed, even for shapes far from the SVG origin.
    if (f.shape) {
      const b = e.getBBox();
      if (op.motion === 'bob') frames[1] = 'translateY(' + (-b.height * .08) + 'px)';
      if ((op.motion === 'pulse' || op.motion === 'sway') && !e.style.transformOrigin) {
        const x = b.x + b.width / 2, y = b.y + b.height * (op.motion === 'sway' ? 1 : .5);
        frames = frames.map(t => t === 'none' ? t :
          'translate(' + x + 'px,' + y + 'px) ' + t + ' translate(' + -x + 'px,' + -y + 'px)');
      }
    }
    playGesture(e, op, frames.map(transform => ({ transform, easing: 'ease-in-out' })), delay, 1.8);
  }
  function playGesture(e, op, keys, delay, defaultDuration) {
    const duration = clamp(num(op.dur, defaultDuration), .3, 12) * 1000;
    const iterations = clamp(Math.round(num(op.times, 1)), 1, 8);
    for (const prev of e.getAnimations()) if (prev.id === 'board-motion') prev.cancel();
    e.animate(keys, { id: 'board-motion', duration, delay, iterations, composite: 'add' });
  }
  function partMove(s, op) {   /* named parts glide together: each to a point ("to", in its drawing's own units: the part's centre, or for a word the x and y it would be written with) or by an offset ("by"), turning ("turn", degrees) and growing ("scale") about its own centre or "about" a point. Moves add up; "to" is where it ends */
    const start = Math.max(0, B.penAt - now()) + seconds(op.delay);
    const list = Array.isArray(op.parts) ? op.parts.slice(0, 30) : [{ id: op.id }], moved = new Set(), movedT = new Set();
    let n = 0, finish = 0, longest = 0;
    for (const q0 of list) { const q = typeof q0 === 'string' ? { id: q0 } : q0; if (!q || typeof q !== 'object') continue; const f = find(s, str(q.id, 40)); if (!f || !(f.shape instanceof SVGElement)) continue; const sh = f.shape, p = Object.assign({}, op, q); moved.add(f.of); for (const t of (sh.localName === 'text' ? [sh] : sh.querySelectorAll('text'))) { t._over = !!p.over; t._hand = true; movedT.add(t); }
      if (!sh._w) { for (const e of [sh].concat(Array.from(sh.querySelectorAll('*')))) { const an = e.style.animation; if (!an || /infinite/.test(an) || (e.getAnimations && e.getAnimations().some(q => q.playState !== 'finished'))) continue; e.style.animation = 'none'; e.style.strokeDasharray = ''; e.style.strokeDashoffset = ''; if (e.style.opacity === '0') e.style.opacity = e.style.getPropertyValue('--o') || ''; }   /* a part already drawn is held as drawn, so lifting it into its mover does not draw it again */
        const par = sh.parentNode, riders = f.of && f.of.svg && sh.localName !== 'text' ? Array.from(f.of.svg.querySelectorAll('text')).filter(t => t.parentNode === par && !t.closest('.gone') && !t._over && labelOwn(f.of, t) === f.pn) : []; const w = sv('g', { class: 'pw' }); par.insertBefore(w, sh); w.appendChild(sh); for (const t of riders) { w.appendChild(t); t._rider = 1; } sh._riders = riders; sh._w = w; w._ly = sh._ly; w._t = sh._t; sh._mv = [0, 0, 0, 1]; }   /* the labels written for this part ride with it: they move and turn with it */ const w = sh._w, m = sh._mv; let bb = null; try { bb = sh.getBBox(); } catch (e) {}
      const dur = clamp(num(p.dur, 1), .1, 30);
      const lag = quick ? 0 : start + n * seconds(op.stagger) + seconds(q.delay);
      longest = Math.max(longest, dur);
      finish = Math.max(finish, lag + dur * 1000);
      // The permanent endpoint and any labels ride the normal mover. Only
      // the lift is transient. Replaying a page needs just the endpoint.
      if (w._lift) { w._lift.cancel(); w._lift = null; }
      const rise = clamp(num(p.arc, 0), -500, 500);
      if (!quick && rise && w.animate) {
        w._lift = w.animate([
          { translate: '0px 0px', easing: 'ease-out' },
          { translate: '0px ' + (-rise) + 'px', easing: 'ease-in' },
          { translate: '0px 0px' }
        ], { id: 'board-arc', duration: dur * 1000, delay: lag });
      }
      const word = sh.localName === 'text' ? sh : sh.childElementCount === 1 && sh.firstElementChild.localName === 'text' ? sh.firstElementChild : null;
      if (Array.isArray(p.to) && word && word.hasAttribute('x')) { m[0] = num(p.to[0], 0) - parseFloat(word.getAttribute('x')); m[1] = num(p.to[1], 0) - parseFloat(word.getAttribute('y')); }   /* a word goes to where it would be written with that x and y */ else if (Array.isArray(p.to) && bb) { m[0] = num(p.to[0], 0) - bb.x - bb.width / 2; m[1] = num(p.to[1], 0) - bb.y - bb.height / 2; } else if (Array.isArray(p.by)) { m[0] += num(p.by[0], 0); m[1] += num(p.by[1], 0); }
      if (word && bb && f.of.svg && f.of.free) { const v = f.of.svg.viewBox.baseVal, r = f.of.svg.getBoundingClientRect(), c = f.of.el.parentElement.getBoundingClientRect(), k = r.width / v.width; if (k) for (const [i, lo, hi, x, d] of [[0, (c.left - r.left) / k + v.x, (c.right - r.left) / k + v.x, bb.x, bb.width], [1, (c.top - r.top) / k + v.y, (c.bottom - r.top) / k + v.y, bb.y, bb.height]]) { const over = Math.max(0, x + m[i] + d + 1 - hi) || Math.min(0, x + m[i] - 1 - lo); if (Math.abs(over) < d / 2) m[i] -= over; } }   /* a word that would end a little over the edge of the page stops just inside it; one sent right off the page goes */
      if (p.turn !== undefined) m[2] += num(p.turn, 0); if (p.scale !== undefined) m[3] = clamp(m[3] * num(p.scale, 1), .1, 8);
      if (Array.isArray(p.about)) { w.style.transformBox = 'view-box'; w.style.transformOrigin = num(p.about[0], 0) + 'px ' + num(p.about[1], 0) + 'px'; } else { w.style.transformBox = 'fill-box'; w.style.transformOrigin = 'center'; }
      w.style.transition = quick ? 'none' : 'transform ' + dur + (rise ? 's linear ' : 's cubic-bezier(.45,.05,.3,1) ') + Math.round(lag) + 'ms'; w.style.transform = 'translate(' + f1(m[0]) + 'px, ' + f1(m[1]) + 'px) rotate(' + f1(m[2]) + 'deg) scale(' + m[3].toFixed(3) + ')'; for (const t of Array.from(sh.querySelectorAll('text')).concat(sh._riders || [])) { t.style.transformBox = 'fill-box'; t.style.transformOrigin = 'center'; t.style.transition = w.style.transition; const up = p.upright && m[2] ? 'rotate(' + f1(-m[2]) + 'deg) ' : ''; t.style.transform = (up + (m[3] === 1 ? '' : 'scale(' + (1 / m[3]).toFixed(3) + ')')).trim(); } for (const t of sh._riders || []) movedT.add(t); n++; }   /* the part grows; its own words stay the size they were */
    if (n) { setTimeout(() => { for (const th of moved) if (th.svg && th.svg.isConnected) offLines(th.svg, false, movedT); for (const th of moved) settleLabels(th); changed(); }, (quick ? 0 : finish) + 60); B.penAt = Math.max(B.penAt, now() + (quick ? 0 : Math.min(1500, longest * 600))); } }
  function partEdit(s, op) {   /* a named part reworded ("text") or recoloured ("color") where it stands */
    const f = find(s, str(op.id, 40)); if (!f || !f.shape) return; const sh = f.shape, ts = sh.tagName === 'text' ? [sh] : Array.from(sh.querySelectorAll('text'));
    if (op.text !== undefined && ts.length) { ts[0].textContent = str(op.text, 90); for (const t of ts.slice(1)) if (op.only !== false) t.textContent = ''; }
    if (op.color) { const c = col(op.color); for (const e of [sh].concat(Array.from(sh.querySelectorAll('*')))) { if (e.tagName === 'text') { e.setAttribute('fill', c); continue; } const st = e.getAttribute('stroke'); if (st && st !== 'none' && !/var\(--bg\)/.test(st)) e.setAttribute('stroke', c); const fl = e.getAttribute('fill'); if (fl && fl !== 'none' && !/var\(--bg\)/.test(fl)) e.setAttribute('fill', c); } } const th = f.of; if (op.text !== undefined && th && th.kind === 'art' && th.svg) { const v = th.svg.getAttribute('viewBox'), fs = ts.map(t => t.getAttribute('font-size')); offLines(th.svg, false, new Set(ts)); artGrow(th); const grew = th.svg.getAttribute('viewBox') !== v, shrank = ts.some((t, i) => t.getAttribute('font-size') !== fs[i]); if (grew || shrank) (s.kcSaid = s.kcSaid || []).push(th.id + '.' + f.pn + ' is longer now; the page kept it whole: ' + (grew ? 'the drawing\'s frame grew round it, nothing drawn moved' : 'it was set a little smaller')); } changed(); }   /* a lengthened word is kept whole: the frame grows round it, or it steps or shrinks a little */
  function swapAny(s, op) {   /* one thing gives way to another in the same place: a rough sketch to the real figure, a guess to the evidence. "old":"tuck" keeps the first, small, in a corner */
    const id = str(op.id, 24), th = s.things[id]; if (!th) return add(Object.assign({}, op, { op: 'add' })); if (!th.free) return swap(s, th, op);
    const at = [th.x, th.y], w = th.wU, same = BLOCKS.includes(th.kind) === BLOCKS.includes(op.kind);
    let carry = null; if (op.old !== 'tuck' && op.marks !== false) { const mine = m => m.on === id || String(m.on || '').startsWith(id + '.'); carry = { marks: s.marks.filter(mine), defs: Object.assign({}, th.spotDefs || {}), ovs: Object.values(s.things).filter(q => q.onPic === id) }; s.marks = s.marks.filter(m => !mine(m)); for (const q of carry.ovs) { delete s.things[q.id]; q.el.remove(); } }
    if (op.old === 'tuck') { delete s.things[id]; th.id = id + '_was'; th.el.dataset.id = th.id; s.things[th.id] = th; for (const m of s.marks) if (m.on === id) m.on = th.id; tuck(s, [th.id], null); } else erase(id);
    B.penAt = Math.max(B.penAt, now() + (quick ? 0 : 420)); add(Object.assign({ at, w: same && w ? w : undefined }, op, { op: 'add', id }));
    const nt = s.things[id]; if (carry && nt) { if (Object.keys(carry.defs).length) spotsSet(nt, carry.defs); for (const q of carry.ovs) if (nt.kind === 'image' && nt.free) { s.things[q.id] = q; picLay(nt).appendChild(q.el); ovMap(q); } for (const m of carry.marks) { m.sig = ''; if (m.tmpOf) m.tmpOf = nt; s.marks.push(m); } } }
  // A timed detail borrows the camera. A subsequent camera, wipe or view
  // takes ownership, so an old return cannot interrupt a new explanation.
  function cancelDetail(s) {
    clearTimeout(s.detailTimer);
    s.detailTimer = null;
  }
  function camera(s, op) {
    cancelDetail(s);
    const cv = s.canvas, target = op.to;
    // rectU already divides by the transformed canvas, including mid-glide.
    const b = Array.isArray(target) && target.length >= 4 ? target.map(v => num(v, 0)) :
      (target ? rectU(s, str(target, 50)) : null);
    if (!b || (!b[2] && !b[3])) { s.detailHome = null; cv.style.transform = ''; s.zoomed = false; return; }
    const fit = Math.min(BW / (b[2] + 14), BH / (b[3] + 10));
    const timed = num(op.for, 0) > 0;
    const k = clamp(num(op.zoom, timed ? Math.min(2, fit) : fit), 1, 4);
    const offset = (pos, size, span) => {
      const d = (0.5 - (pos + size / 2) * k / span) * 100;
      return (timed ? clamp(d, (1 - k) * 100, 0) : d).toFixed(2);
    };
    const x = offset(b[0], b[2], BW), y = offset(b[1], b[3], BH);
    const previous = s.detailHome ?? cv.style.transform;
    cv.style.transform = 'translate(' + x + '%, ' + y + '%) scale(' + k.toFixed(3) + ')';
    s.zoomed = true;
    if (!timed) { s.detailHome = null; return; }
    s.detailHome = previous;
    s.detailTimer = setTimeout(() => endDetail(s), clamp(op.for, 1, 60) * 1000);
  }
  function endDetail(s) {
    if (!s?.detailTimer) return;
    cancelDetail(s);
    s.canvas.style.transform = s.detailHome || '';
    s.zoomed = !!s.detailHome;
    s.detailHome = null;
  }
  function shiftTo(s, to) {   /* the canvas under the frame: every thing's place is kept relative to the frame the room sees, so moving the frame shifts everything the other way at once (the glide is the canvas's own transform) */
    const o = s.off || [0, 0], dx = to[0] - o[0], dy = to[1] - o[1]; if (!dx && !dy) return; const ts = Object.values(s.things);
    for (const t of ts) { t.el.classList.add('still'); if (t.free && t.x !== undefined && t.id !== 'board') { t.x -= dx; t.y -= dy; t.el.style.left = pct(t.x, BW); t.el.style.top = pct(t.y, BH); } }
    const ink = s.things.board; if (ink && ink.g) for (const g of ink.g.children) { const d = g._d || [0, 0]; if (g._t0 === undefined) g._t0 = g.getAttribute('transform') || ''; g._d = [d[0] - dx, d[1] - dy]; g.setAttribute('transform', 'translate(' + f1(g._d[0]) + ' ' + f1(g._d[1]) + ') ' + g._t0); }
    s.off = [to[0], to[1]]; s.vk = (s.vk | 0) + 1; void s.canvas.offsetWidth; for (const t of ts) t.el.classList.remove('still'); }
  function view(s, op) {   /* the board is a broad canvas of board-sized regions, and the room sees one frame of it: the frame glides to another place (the server works out where, "to" in board units from home), or pulls back to show every region in use ("all") */
    cancelDetail(s); s.detailHome = null; const cv = s.canvas, dur = quick ? 0 : clamp(num(op.dur, 1.4), .2, 6), V = s.vT || [0, 0, 1], o = s.off || [0, 0]; s.zoomed = false;
    const set = (v, glide) => { cv.style.transition = glide && dur ? 'transform ' + dur + 's cubic-bezier(.45, 0, .2, 1)' : 'none'; cv.style.transform = v[2] === 1 && !v[0] && !v[1] ? '' : 'translate(' + v[0].toFixed(2) + '%, ' + v[1].toFixed(2) + '%) scale(' + v[2].toFixed(3) + ')'; };
    if (op.go === 'all') { let x0 = 0, y0 = 0, x1 = BW, y1 = BH; for (const k in s.things) { const t = s.things[k]; if (!t.free || k === 'board' || t.x === undefined || t.el.classList.contains('gone')) continue; const z = sizeU(s, t); x0 = Math.min(x0, t.x); y0 = Math.min(y0, t.y); x1 = Math.max(x1, t.x + z[0]); y1 = Math.max(y1, t.y + z[1]); }
      const k = clamp(Math.min(BW / (x1 - x0 + 10), BH / (y1 - y0 + 7)), .18, 1), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2; s.vT = k < .999 ? [(BW / 2 - cx * k) / BW * 100, (BH / 2 - cy * k) / BH * 100, k] : null; set(s.vT || [0, 0, 1], true); s.el.classList.toggle('wide', !!s.vT); changed(); return; }
    const to = Array.isArray(op.to) ? [num(op.to[0], 0), num(op.to[1], 0)] : [0, 0], dx = to[0] - o[0], dy = to[1] - o[1]; s.vT = null; s.el.classList.remove('wide');
    if (dx || dy) { cv.classList.add('gliding'); clearTimeout(s.glT); s.glT = setTimeout(() => { cv.classList.remove('gliding'); offView(s); }, dur * 1000 + 80); } offView(s);   /* the frame shows one region: the neighbours' edges are cut off once the glide has landed */
    if (dx || dy) { shiftTo(s, to); set([V[0] + V[2] * dx / BW * 100, V[1] + V[2] * dy / BH * 100, V[2]], false); void cv.offsetWidth; }
    set([0, 0, 1], true);
    if (typeof op.title === 'string' && op.title !== (s.title || '')) { const hd = s.head, r = cv.getBoundingClientRect(); if (hd && dur && (dx || dy)) { hd.style.transition = 'transform ' + (dur * .7).toFixed(2) + 's ease-in, opacity ' + (dur * .7).toFixed(2) + 's'; hd.style.transform = 'translate(' + f1(-dx / BW * r.width) + 'px, ' + f1(-dy / BH * r.height) + 'px)'; hd.style.opacity = '0'; const tok = s.tTok = (s.tTok | 0) + 1; setTimeout(() => { if (s.tTok !== tok) return; hd.style.transition = 'none'; hd.style.transform = ''; hd.style.opacity = ''; titleSet(s, op.title); changed(); }, dur * 750); } else titleSet(s, op.title); }   /* each region keeps its own heading, which slides away with it */
    B.penAt = Math.max(B.penAt, now() + dur * 800); changed(); }
  function inkOf(s) {   /* strokes drawn straight on the board: one sheet the size of the board, under the same pen */
    let th = s.things.board; if (th) return th; th = { id: 'board', kind: 'sketch', shapes: {}, nsh: 0, box: [BW, BH], el: el('div', 'thing sketch ink', s.canvas) }; th.el.dataset.id = 'board'; th.body = el('figure', '', th.el); th.cap = el('figcaption', 'txt', th.body); s.things.board = th; ensureSketch(th); th.svg.dataset.speed = .26; return th; }
  function survey(s) {   /* what the board looks like from the back of the room: how full, where there is room, what collides or runs off. Sent to the server for the author */
    const obs = obstacles(s, null, true), cells = new Uint8Array(144); for (const o of obs) for (let cx = Math.max(0, Math.floor(o[0] / 10)); cx <= Math.min(15, Math.floor((o[0] + o[2] - .01) / 10)); cx++) for (let cy = Math.max(0, Math.floor(o[1] / 10)); cy <= Math.min(8, Math.floor((o[1] + o[3] - .01) / 10)); cy++) cells[cy * 16 + cx] = 1;
    let n = 0; for (const c of cells) n += c; const free = []; ZONES.forEach((zn, i) => { const zx = i % 3, zy = Math.floor(i / 3); let f = 0, t = 0; for (let cx = Math.round(zx * 16 / 3); cx < Math.round((zx + 1) * 16 / 3); cx++) for (let cy = zy * 3; cy < zy * 3 + 3; cy++) { t++; f += cells[cy * 16 + cx]; } if (f / t < .2) free.push(zn); });
    const boxes = {}, notes = [], where = {}, o = s.off || [0, 0], ids = Object.keys(s.things).filter(k => s.things[k].free && here(s, s.things[k])); for (const k in s.things) { const t = s.things[k]; if (!t.free || k === 'board' || t.x === undefined) continue; const z = sizeU(s, t); where[k] = [Math.round(t.x + z[0] / 2 + o[0]), Math.round(t.y + z[1] / 2 + o[1])]; } for (const k of ids) { const b = rectU(s, k); if (!b) continue; boxes[k] = b.map(Math.round); if (b[1] + b[3] > BH + 2 || b[0] + b[2] > BW + 2) notes.push(k + ' runs off the ' + (b[1] + b[3] > BH + 2 ? 'bottom' : 'right') + ' of the board: make it smaller (w, size) or move it'); }
    for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) { const a = boxes[ids[i]], b = boxes[ids[j]], ti = s.things[ids[i]], tj = s.things[ids[j]]; if (!a || !b || ti.over || tj.over || (ti.lab && ti.lab.of === tj.id) || (tj.lab && tj.lab.of === ti.id)) continue; const ix = Math.min(a[0] + a[2], b[0] + b[2]) - Math.max(a[0], b[0]), iy = Math.min(a[1] + a[3], b[1] + b[3]) - Math.max(a[1], b[1]); if (ix > 1 && iy > 1 && ix * iy > .2 * Math.min(a[2] * a[3], b[2] * b[3])) notes.push(ids[i] + ' and ' + ids[j] + ' overlap: move, shrink or tuck one of them'); }
    { /* words over words, and anything over the heading: the malformations a viewer notices first. Only said, never moved: the hand decides */
      const vis = e => { const q = e.getBoundingClientRect(); return q.width > 2 && q.height > 2 && !e.closest('.gone, .base, .tuck, .tucked') && getComputedStyle(e).visibility !== 'hidden' ? q : null; }, owner = e => { for (const k of ids) if (s.things[k].el && s.things[k].el.contains(e)) return k; return null; }, tx = [];
      for (const e of s.canvas.querySelectorAll('svg text')) { const q = vis(e), k = q && owner(e); if (k && e.textContent.trim()) tx.push({ q, k, w: e.textContent.trim().slice(0, 24) }); }
      for (const k of ids) { const t = s.things[k]; if (t.el && ['text', 'point', 'big', 'quote', 'cite', 'formula', 'steps', 'list'].includes(t.kind)) { const q = vis(t.el); if (q) tx.push({ q, k, w: str(t.text || k, 24), whole: true }); } }
      const ov = (a, b) => { const ix = Math.min(a.right, b.right) - Math.max(a.left, b.left), iy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top); return ix > 0 && iy > 0 ? ix * iy / Math.max(1, Math.min(a.width * a.height, b.width * b.height)) : 0; };
      let said = 0; for (let i = 0; i < tx.length && said < 3; i++) for (let j = i + 1; j < tx.length && said < 3; j++) { const A = tx[i], Z = tx[j]; // A numeral inside its own point (or another SVG child of a
        // text box) naturally intersects its parent. Compare sibling words
        // and independent labels, never a child with its container.
        if ((A.whole && Z.whole) || (A.k === Z.k && (A.whole || Z.whole))) continue; if (A.k !== Z.k && (s.things[A.k].over || s.things[Z.k].over)) continue; if (ov(A.q, Z.q) > .3) { said++; notes.push((A.k === Z.k ? 'in ' + A.k + ', the words "' + A.w + '" and "' + Z.w + '" lie on each other' : 'the words "' + A.w + '" (' + A.k + ') and "' + Z.w + '" (' + Z.k + ') lie on each other') + ': move one, or shorten it'); } }
      const hq = s.title && s.ttx && vis(s.ttx); if (hq) for (const k of ids) { const t = s.things[k]; if (!t.el || t.tucked) continue; const q = vis(t.el); if (q && ov(hq, q) > .08) { notes.push(k + ' lies over the heading "' + str(s.title, 30) + '": move it down or shrink it'); break; } } }
    const wins = {}, cvr = s.canvas.getBoundingClientRect(); for (const k of ids) { const t = s.things[k]; if (t.kind !== 'image' || !t.win || !t.nat || !cvr.width) continue; const q = t.win.getBoundingClientRect(); wins[k] = { window: [(q.left - cvr.left) / cvr.width * BW, (q.top - cvr.top) / cvr.height * BH, q.width / cvr.width * BW, q.height / cvr.height * BH].map(v => Math.round(v * 10) / 10), px: t.nat, shows: picVis(t).map(v => Math.round(v * 1000) / 1000) }; }   /* a picture's own window, apart from its paper, tape and caption, and how many pixels the page has: the frame for drawing on it */
    let seen = ''; { const ld = leadOf(s) || ids.map(k => s.things[k]).filter(t => BLOCKS.includes(t.kind) && !t.tucked && boxes[t.id]).sort((p, q) => boxes[q.id][2] * boxes[q.id][3] - boxes[p.id][2] * boxes[p.id][3])[0], H = s.canvas.getBoundingClientRect().height || 1, ov = notes.filter(x => / overlap: | lie on each other/.test(x)).length;   /* what a viewer sees, in one line: the main picture's real size on the screen, its labels, what overlaps */
      if (ld && boxes[ld.id]) { const b = boxes[ld.id], ts = ld.svg ? [...ld.svg.querySelectorAll('text')].filter(e => !e.closest('.gone, .base') && e.textContent.trim()) : [], hs = ts.map(e => e.getBoundingClientRect().height / 1.25 / H).filter(v => v > 0).sort((p, q) => p - q); seen = ld.id + ' (the main picture) stands ' + b[2] + ' of 160 wide and ' + b[3] + ' of 90 high' + (ts.length ? ', ' + ts.length + ' labels' + (hs.length ? ', the smallest ' + (hs[0] * 100).toFixed(1) + '% of the board high' + (hs[0] < .02 ? ' (too small for the back row)' : '') : '') + ((ld.stuck | 0) ? ', ' + ld.stuck + ' of them on lines' : '') : ''); }
      else seen = ids.length ? 'no main picture: ' + ids.filter(k => k !== 'board').length + ' things, ' + Math.round(n / 1.44) + '% of the board in use' : '';
      if (seen) seen += '; ' + (ov ? ov + ' overlap' + (ov > 1 ? 's' : '') + ' between things' : 'nothing overlaps'); }
    return { used: Math.round(n / 144 * 100) / 100, free, boxes, notes, where, off: o, wide: s.vT ? +s.vT[2].toFixed(2) : 1, wins, seen }; }

  // ---------- art: a drawing written freely as SVG (the main Telestrator's way), drawn by the pen stroke by stroke in the order it was written
  const ART_TAGS = ['g', 'path', 'line', 'polyline', 'polygon', 'rect', 'circle', 'ellipse', 'text'], ART_ATTR = ['d', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry', 'points', 'width', 'height', 'transform', 'stroke-width', 'stroke-dasharray', 'stroke-linecap', 'stroke-linejoin', 'fill-opacity', 'stroke-opacity', 'opacity', 'font-size', 'text-anchor', 'font-weight'], ART_DATA = ['data-t', 'data-swing', 'data-about', 'data-dur', 'data-along', 'data-phase', 'data-end', 'data-quick'];
  // A label may be dark ink on a pale prop inside a dark scene (and vice versa).
  // A board-coloured outline there used to weld the letters together.
  function labelEdge(e) {
    let hex = e.getAttribute('fill') || '';
    if (/^#[a-f0-9]{3,4}$/i.test(hex)) hex = hex.replace(/[^#]/g, c => c + c);
    let edge = 'var(--bg)';
    if (/^#[a-f0-9]{6,8}$/i.test(hex)) {
      const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
        .map(c => c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4);
      // Its own opposite only where the board's colour would not set it off.
      const lum = .2126*r + .7152*g + .0722*b, ground = DARK[theme] ? .02 : .85;
      if ((Math.max(lum, ground) + .05) / (Math.min(lum, ground) + .05) < 2) edge = lum < .18 ? '#fffdf5' : '#141520';
    }
    e.setAttribute('stroke', edge);
    e.setAttribute('stroke-width', (parseFloat(e.getAttribute('font-size')) * .12).toFixed(2));
  }
  const artCol = (v, th, d) => { v = str(v, 24).trim().toLowerCase(); if (!v) return d; if (v === 'none') return 'none'; if (v === 'ink' || v === 'currentcolor') return col(th.color || 'white'); if (v === 'accent') return col('gold'); if (v === 'second') return col('sky'); if (v === 'bg' || v === 'board') return 'var(--bg)'; if (/^#[0-9a-f]{3,8}$/.test(v)) return v; return NOW[v] || d; };
  function artParse(src) { src = str(src, 60000).trim(); if (!/<svg[\s>]/i.test(src)) src = "<svg viewBox='0 0 300 200'>" + src + '</svg>'; if (!/<svg[^>]*xmlns=/i.test(src)) src = src.replace(/<svg/i, "<svg xmlns='" + NS + "'"); let root = null; try { const doc = new DOMParser().parseFromString(src, 'image/svg+xml'); if (!doc.getElementsByTagName('parsererror').length) root = doc.documentElement; } catch (e) {} if (!root) { try { root = new DOMParser().parseFromString(src, 'text/html').querySelector('svg'); } catch (e) {} } return root; }
  const OWN_PARTS = {   /* parts the board itself offers inside an art, beside the Telestrator kit's */
    orient(a) {   /* a small key to where and which way: the thing in outline (heart, body, box, globe), the region tinted ("spot": fractions of it), an eye on the side we look from ("from": right, left, front, back, above, below), an arrow for up ("up": its word) and a line saying it */
      const at = String(a.at || '70,60').split(/[\s,]+/).map(Number), cx = isFinite(at[0]) ? at[0] : 70, cy = isFinite(at[1]) ? at[1] : 60, k = clamp(num(parseFloat(a.size), 120), 30, 600) / 120, X = v => f1(cx + v * k), Y = v => f1(cy + v * k), fr = ['right', 'left', 'front', 'back', 'above', 'below'].includes(a.from) ? a.from : 'right', up = str(a.up || 'up', 12).replace(/[<>&'"]/g, ''), say = str(a.say || 'seen from the ' + (fr === 'above' || fr === 'below' ? fr.replace('above', 'top').replace('below', 'underside') : fr), 30).replace(/[<>&'"]/g, '');
      const pth = (d) => d.replace(/(-?[\d.]+),(-?[\d.]+)/g, (m, x, y) => X(+x) + ',' + Y(+y));
      const shp = { heart: "<path d='" + pth('M0,26 C-30,6 -32,-22 -12,-25 C-4,-26 0,-19 0,-14 C0,-19 5,-26 13,-25 C33,-22 31,6 0,26 Z') + "'/>", body: "<circle cx='" + X(0) + "' cy='" + Y(-22) + "' r='" + f1(6 * k) + "'/><path d='" + pth('M-10,-12 L10,-12 L12,8 L6,8 L5,28 M-6,8 L-5,28 M-12,8 L-10,-12 M-6,8 L6,8') + "'/>", globe: "<circle cx='" + X(0) + "' cy='" + Y(0) + "' r='" + f1(25 * k) + "'/><ellipse cx='" + X(0) + "' cy='" + Y(0) + "' rx='" + f1(25 * k) + "' ry='" + f1(8 * k) + "'/><ellipse cx='" + X(0) + "' cy='" + Y(0) + "' rx='" + f1(9 * k) + "' ry='" + f1(25 * k) + "'/>", box: "<path d='" + pth('M-20,-12 L12,-12 L12,22 L-20,22 Z M-20,-12 L-10,-22 L22,-22 L12,-12 M22,-22 L22,12 L12,22') + "'/>" };
      const body = shp[a.shape] || shp.box, sp = String(a.spot || '').split(/[\s,]+/).map(Number), dot = sp.length >= 2 && isFinite(sp[0]) && isFinite(sp[1]) ? "<ellipse cx='" + X(-26 + sp[0] * 52) + "' cy='" + Y(-26 + sp[1] * 52) + "' rx='" + f1(7 * k) + "' ry='" + f1(5.5 * k) + "' stroke='" + (a.color || 'gold') + "' fill='" + (a.color || 'gold') + "' fill-opacity='0.6'/>" : '';
      const E = { right: [50, 0], left: [-50, 0], above: [0, -48], below: [0, 46], front: [38, 34], back: [-38, 34] }[fr], d = Math.hypot(E[0], E[1]), ux = -E[0] / d, uy = -E[1] / d, ang = Math.atan2(uy, ux) * 180 / Math.PI, ex = E[0], ey = E[1], tx = ex + ux * 15, ty = ey + uy * 15;
      const eye = "<g transform='rotate(" + f1(ang) + ' ' + X(ex) + ' ' + Y(ey) + ")'><path d='" + pth('M' + (ex - 7) + ',' + ey + ' Q' + ex + ',' + (ey - 6) + ' ' + (ex + 7) + ',' + ey + ' Q' + ex + ',' + (ey + 6) + ' ' + (ex - 7) + ',' + ey + ' Z') + "'/><circle cx='" + X(ex + 1.5) + "' cy='" + Y(ey) + "' r='" + f1(2.2 * k) + "' fill='ink' fill-opacity='1'/></g><path d='M" + X(ex + ux * 9) + ',' + Y(ey + uy * 9) + ' L' + X(tx) + ',' + Y(ty) + "' stroke-dasharray='" + f1(3 * k) + ' ' + f1(3 * k) + "'/>" + (fr === 'back' ? '' : '');
      const upA = "<path d='" + pth('M-50,14 L-50,-16 M-55,-10 L-50,-17 L-45,-10') + "'/><text x='" + X(-50) + "' y='" + Y(-22) + "' font-size='" + f1(11 * k) + "' text-anchor='middle' stroke='none'>" + up + '</text>';
      return "<g stroke='" + (a.ink || 'ink') + "' fill='none' stroke-width='" + f1(1.8 * k) + "'><rect x='" + X(-62) + "' y='" + Y(-40) + "' width='" + f1(124 * k) + "' height='" + f1(98 * k) + "' rx='" + f1(8 * k) + "' opacity='0.45' stroke-dasharray='" + f1(4 * k) + ' ' + f1(4 * k) + "'/>" + body + dot + eye + upA + "<text x='" + X(0) + "' y='" + Y(48) + "' font-size='" + f1(11 * k) + "' text-anchor='middle' stroke='none'>" + say + '</text></g>'; }
  };
  function artDraw(th, o) {
    const root = artParse(o.svg); if (!root) return; const vb = str(root.getAttribute('viewBox') || '0 0 300 200', 60).trim().split(/[\s,]+/).map(parseFloat), W = clamp(num(vb[2], 300), 20, 4000), H = clamp(num(vb[3], 200), 20, 4000);
    if (!th.svg) { th.svg = sv('svg', { viewBox: num(vb[0], 0) + ' ' + num(vb[1], 0) + ' ' + W + ' ' + H, class: 'sk art' }); th.svg.style.aspectRatio = W + ' / ' + H; th.svg.style.setProperty('--ar', (W / H).toFixed(3)); th.body.insertBefore(th.svg, th.body.firstChild); th.g = sv('g', { filter: 'url(#' + handF(W) + ')' }, th.svg); th.vw = W; }
    const U = th.vw / 300, t0 = quick ? 0 : Math.max(0, B.penAt - now()), ink = col(th.color || 'white'); let latest = t0;
    const walk = (node, into, cx) => { for (const c of Array.from(node.childNodes)) { if (c.nodeType !== 1) continue; const name = (c.localName || '').toLowerCase();
        if (name === 'part') { const fn = OWN_PARTS[str(c.getAttribute('name'), 20)] || (window.KIT && window.KIT.parts[str(c.getAttribute('name'), 20)]); if (!fn) continue; const a = {}; for (const at of Array.from(c.attributes)) a[at.name] = at.value; if (a.bend !== undefined) { let b = parseFloat(a.bend) || 0; if (Math.abs(b) > 1) { const p0 = String(a.from || '0,0').split(/[ ,]+/).map(Number), p1 = String(a.to || '60,0').split(/[ ,]+/).map(Number), L = Math.hypot((p1[0] - p0[0]) || 0, (p1[1] - p0[1]) || 0) || 60; b = b / L; } a.bend = String(clamp(b, -.6, .6)); }   /* a bend is a fraction of the arrow's length (0.2 a gentle bow); a bend given in the drawing's units (bend=-12) is read as that many units, so the bow stays near its ends */ if (a.name === 'character' && !a.line && !DARK[theme]) a.line = 'ink'; let out = ''; try { out = fn(a, U) || ''; } catch (e) {} const sub = artParse("<svg viewBox='0 0 1 1'><g>" + out + '</g></svg>'); if (sub && sub.firstElementChild) { for (const k of ['id', 'data-t', 'data-swing', 'data-about', 'data-dur', 'data-end']) if (c.hasAttribute(k)) sub.firstElementChild.setAttribute(k, c.getAttribute(k)); walk(sub, into, Object.assign({}, cx, { quick: cx.quick || /^(character|person|eye|sun|flame|drop|star|battery|bulb|gear|wheel)$/.test(a.name) })); } continue; }
        if (window.INK && INK.tag(name, c, into, cx, th, quick)) continue;
        if (!ART_TAGS.includes(name)) continue;
        let host = into; const aid = str(c.getAttribute('id') || '', 24).replace(/[^\w.-]/g, ''); if (aid || c.hasAttribute('data-swing') || c.hasAttribute('data-along')) { host = sv('g', { class: c.hasAttribute('data-swing') || c.hasAttribute('data-along') ? 'mv moving' : 'mv' }, into); if (aid) { host.dataset.aid = aid; const old = th.shapes[aid]; if (old && old !== host && old.isConnected) { const h0 = old._w || old; h0.classList.add('gone'); setTimeout(() => h0.remove(), quick ? 0 : 450); } th.shapes[aid] = host; } }
        const e = sv(name, {}, host); for (const k of ART_ATTR) { const v = c.getAttribute(k); if (v !== null && v.length < 6000 && !/url\(|script|[<>]|expression/i.test(v)) e.setAttribute(k, v); }
        if (name === 'g' && c.getAttribute('data-route') === '1') e.dataset.route = '1';
        if (name === 'circle' && c.hasAttribute('data-city')) e.dataset.city = str(c.getAttribute('data-city'), 24).replace(/[^a-z0-9-]/g, '');
        if (name === 'path' && c.getAttribute('data-region') === '1') e.dataset.region = '1';
        const dt = c.hasAttribute('data-t') ? clamp(num(parseFloat(c.getAttribute('data-t')), 0), 0, 120) * 1000 : undefined, inh = k => c.getAttribute(k) !== null ? c.getAttribute(k) : cx[k], c2 = { quick: cx.quick || c.hasAttribute('data-quick'), t: dt !== undefined ? dt : cx.t, stroke: inh('stroke'), fill: inh('fill'), 'fill-opacity': inh('fill-opacity'), 'stroke-width': inh('stroke-width'), 'font-size': inh('font-size') };   /* a group's stroke, fill, stroke-width and font-size, palette names included, reach what is inside it */
        if (c.hasAttribute('data-end')) { const end = clamp(num(parseFloat(c.getAttribute('data-end')), 6), .5, 600); if (!quick) setTimeout(() => { host.classList.add('gone'); setTimeout(() => (host === into ? e : host).remove(), 500); }, t0 + end * 1000); }
        if (name === 'g') { walk(c, e, c2);
          if (c.hasAttribute('data-swing')) { const deg = clamp(num(parseFloat(c.getAttribute('data-swing')), 10), -90, 90), ab = str(c.getAttribute('data-about') || '', 30).split(/[\s,]+/).map(parseFloat), dur = clamp(num(parseFloat(c.getAttribute('data-dur')), .9), .1, 20); let mb = null; try { mb = host.getBBox(); } catch (er) {} host.style.transformBox = 'view-box'; host.style.transformOrigin = num(ab[0], mb ? mb.x + mb.width / 2 : th.vw / 2) + 'px ' + num(ab[1], mb ? mb.y + mb.height / 2 : 100) + 'px'; const lp = c.getAttribute('data-loop') === 'true', way = (Math.cos(num(parseFloat(c.getAttribute('data-phase')), 0)) < 0) !== c.hasAttribute('data-stride') ? -1 : 1;   /* the other leg goes the other way */ if (c.hasAttribute('data-stride')) host.style.transform = 'rotate(' + (-deg * way) + 'deg)';   /* a walker comes to rest in mid-stride, legs apart */ try { const an = host.animate([{ transform: 'rotate(' + (-deg * way) + 'deg)' }, { transform: 'rotate(' + deg * way + 'deg)' }], { duration: dur * 1000, id: lp ? 'loop' : '', iterations: lp ? Infinity : 2 * clamp(Math.round(num(parseFloat(c.getAttribute('data-times')), 3)), 1, 12), direction: 'alternate', easing: 'ease-in-out' }); an.onfinish = () => host.classList.remove('moving'); } catch (er) {} }   /* a swing rocks a few times about the part's own middle and rests; data-loop="true" keeps it going while it is talked about */
          if (c.hasAttribute('data-along')) { const al = str(c.getAttribute('data-along'), 400), d = /[a-zA-Z]/.test(al) ? al : 'M' + al.trim().split(/\s+/).join(' L'), dur = clamp(num(parseFloat(c.getAttribute('data-dur')), 2.4), .3, 60), ph = clamp(num(parseFloat(c.getAttribute('data-phase')), 0), 0, 1); for (const q of e.querySelectorAll('circle')) { q.setAttribute('cx', 0); q.setAttribute('cy', 0); q.style.animation = 'none'; q.style.strokeDasharray = ''; q.style.strokeDashoffset = ''; } e.style.opacity = 0; e.style.setProperty('--o', 1); e.style.animation = 'fadein 400ms ' + Math.round(latest + 200) + 'ms forwards'; const lp = c.getAttribute('data-loop') === 'true', nt = clamp(Math.round(num(parseFloat(c.getAttribute('data-times')), 3)), 1, 12); let tn = 0; try { tn = th.svg.getCurrentTime() || 0; } catch (er) {} sv('animateMotion', { dur: dur.toFixed(2) + 's', repeatCount: lp ? 'indefinite' : String(nt), path: d, begin: (tn + (latest + 200) / 1000 - ph * dur).toFixed(2) + 's', calcMode: 'linear', fill: 'freeze' }, e); if (!lp && !quick) setTimeout(() => { if (!e.isConnected) return; e.style.animation = 'none'; e.style.opacity = 1; void e.getBoundingClientRect(); e.style.transition = 'opacity .6s'; e.style.opacity = 0; }, latest + 200 + (nt - ph) * dur * 1000); }   /* the beads start on the drawing's own clock (a later layer's beads used to start long finished and sat in its corner), travel their rounds and fade at the end */
          continue; }
        const start = (len, dur) => { const d = quick ? 0 : c2.t !== undefined ? t0 + c2.t : (c2.quick ? (cx.qd !== undefined ? cx.qd : (cx.qd = penTake(260))) : penTake(dur + 30)); latest = Math.max(latest, d + dur); return d; };
        if (name === 'text') { e.textContent = str(c.textContent, 90); e.setAttribute('class', 'lbl'); const fs = clamp(num(parseFloat(c.getAttribute('font-size') !== null ? c.getAttribute('font-size') : cx['font-size']), 15 * U), 1, 600); e.setAttribute('font-size', fs); e.setAttribute('fill', artCol(c.getAttribute('fill') !== null ? c.getAttribute('fill') : cx.fill && cx.fill !== 'none' ? cx.fill : cx.stroke === 'none' ? '' : cx.stroke, th, ink)); labelEdge(e); e.setAttribute('paint-order', 'stroke'); e.setAttribute('stroke-linejoin', 'round'); if (!quick) { const tx = e.textContent, per = 24 * pace(), dur = clamp(tx.length * per, 160, 2600), d = start(0, dur); e.textContent = ''; e.style.whiteSpace = 'pre'; let i = 0; for (const ch of tx) { const ts = sv('tspan', {}, e); ts.textContent = ch; ts.style.opacity = 0; ts.style.setProperty('--o', 1); ts.style.animation = 'fadein 90ms ' + Math.round(d + i * (dur / tx.length)) + 'ms forwards'; i++; } setTimeout(() => { if (e.isConnected && e.firstChild && e.firstChild.localName === 'tspan') { e.textContent = tx; e.style.whiteSpace = ''; } }, d + dur + 200); } continue; }   /* written letter by letter, then made one word again: each letter's dark edge was painted over the letter before it, and an O beside a D read as a C */
        const sc = artCol(inh('stroke'), th, ink), fc = artCol(inh('fill'), th, 'none'); e.setAttribute('stroke', sc); e.setAttribute('fill', fc); if (!c.hasAttribute('stroke-width')) { const gw = parseFloat(cx['stroke-width']); e.setAttribute('stroke-width', isFinite(gw) ? f1(clamp(gw, 0, 400)) : f1(3 * U)); } if (!c.hasAttribute('stroke-linecap')) { const gap = +(c.getAttribute('stroke-dasharray') || '').trim().split(/[\s,]+/)[1] || Infinity; e.setAttribute('stroke-linecap', num(parseFloat(e.getAttribute('stroke-width')), 0) < gap ? 'round' : 'butt'); }   /* round ends would close the gaps of a railway's sleepers */ e.setAttribute('stroke-linejoin', c.getAttribute('stroke-linejoin') || 'round'); if (fc !== 'none') e.setAttribute('fill-opacity', clamp(num(parseFloat(inh('fill-opacity')), .22), 0, 1));
        e._fo = parseFloat(inh('fill-opacity')); if (window.INK) INK.el(e, c, c2, host, th, quick);
        const hz = c.hasAttribute('data-hatch') ? c.getAttribute('data-hatch') : !window.INK && /\b(hatch|cross)\b/.test(c.getAttribute('shade') || '') ? ((c.getAttribute('shade') || '').match(/hatch\s+(-?\d+)/) || [0, '45'])[1] : null;   /* shade='hatch 45' is the way to ask; without the materials it falls back to plain hatching, and the older data-hatch still works */
        if (quick) { if (hz !== null) hatchIn(e, c, host, sc, 0, hz); continue; } let len = 60; try { len = e.getTotalLength() || 60; } catch (er) {} const dur = clamp(len / (.5 * U), 90, 900) * hurry() * pace(), d = start(len, dur); if (sc !== 'none' && !c.hasAttribute('stroke-dasharray')) nib(e, len, dur, d);
        if (hz !== null) hatchIn(e, c, host, sc, d + dur * .8, hz);
        if (c.hasAttribute('stroke-dasharray') || sc === 'none') { e.style.opacity = 0; e.style.setProperty('--o', c.getAttribute('opacity') || 1); e.style.animation = 'fadein ' + Math.max(200, dur) + 'ms ' + Math.round(d) + 'ms forwards'; }
        else { e.style.strokeDasharray = len + ' ' + len; e.style.strokeDashoffset = len; e.style.animation = 'drawin ' + Math.round(dur) + 'ms ' + Math.round(d) + 'ms cubic-bezier(.4,.1,.3,1) forwards' + (fc !== 'none' ? ', fillin 500ms ' + Math.round(d + dur * .7) + 'ms both' : ''); if (fc !== 'none') e.style.setProperty('--fo', e.getAttribute('fill-opacity')); } } };
    const before = new Set(th.g.children), ly = th.layers = Math.max(1, (th.layers | 0) + (o.grow ? 0 : 1)); walk(root, th.g, {}); for (const c of th.g.children) if (!before.has(c)) { c._t = now(); c._ly = ly - 1; }   /* each later send is an overlay, kept with its time so that it can be retired */
    if (th.svg.isConnected) { artGrow(th, true); th.stuck = offLines(th.svg); artGrow(th); }   /* labels nudged a little where they lie across lines or words; any that cannot be are said, and count towards the drawing being crowded */ artAnimate(th, o, latest); }
  function hatchIn(e, c, host, sc, at, hz) {   /* data-hatch='45' on a closed shape shades it with parallel strokes at that angle (data-gap: their spacing; data-hatch-color), laid in after its outline: form and shadow for the price of one attribute. Two at different angles cross-hatch */
    let bb; try { bb = e.getBBox(); } catch (er) { return; } if (!bb.width || !bb.height) return; const id = 'hc' + (++B.nAuto), cp = sv('clipPath', { id }, host), cl = e.cloneNode(false); cl.removeAttribute('style'); cp.appendChild(cl);
    const a = num(parseFloat(hz !== undefined ? hz : c.getAttribute('data-hatch')), 45) * Math.PI / 180, gap = clamp(num(parseFloat(c.getAttribute('data-gap')), 6), 2, 40), cx = bb.x + bb.width / 2, cy = bb.y + bb.height / 2, R = Math.hypot(bb.width, bb.height) / 2, dx = Math.cos(a), dy = Math.sin(a), g = sv('g', { 'clip-path': 'url(#' + id + ')', class: 'hatching', stroke: c.getAttribute('data-hatch-color') ? artCol(c.getAttribute('data-hatch-color'), {}, sc) : sc, 'stroke-width': f1(Math.max(.8, gap * .16)), 'stroke-linecap': 'round', opacity: .55 }, host);
    let k = 0; for (let o = -R; o <= R && k < 90; o += gap, k++) { const px = cx - dy * o, py = cy + dx * o, j = (Math.sin(k * 12.9898) * 43758.5453 % 1) * gap * .25; sv('line', { x1: f1(px - dx * R + j), y1: f1(py - dy * R), x2: f1(px + dx * R - j), y2: f1(py + dy * R) }, g); }
    if (at) { g.style.opacity = 0; g.style.setProperty('--o', .55); g.style.animation = 'fadein 700ms ' + Math.round(at) + 'ms forwards'; } }
  function countUp(elm, text, from, secs) {   /* a figure that runs up (or down) to its value: the number inside the words is counted from "from", and the words as written come back at the end */
    const m = /-?\d[\d,]*(\.\d+)?/.exec(text); if (!m) return; const to = parseFloat(m[0].replace(/,/g, '')), dec = m[1] ? m[1].length - 1 : 0, commas = m[0].includes(','), html = elm.innerHTML, tok = (elm._cnt = (elm._cnt | 0) + 1); let t0 = now();
    const fmt = v => { let t = Math.abs(v).toFixed(dec); if (commas) { const pq = t.split('.'); pq[0] = pq[0].replace(/\B(?=(\d{3})+(?!\d))/g, ','); t = pq.join('.'); } return (v < 0 ? '-' : '') + t; };
    const step = () => { if (elm._cnt !== tok || !elm.isConnected) return; const k = Math.min(1, (now() - t0) / (secs * 1000)); if (k >= 1) { elm.innerHTML = html; return; } elm.textContent = text.slice(0, m.index) + fmt(from + (to - from) * (1 - Math.pow(1 - k, 3))) + text.slice(m.index + m[0].length); requestAnimationFrame(step); }; setTimeout(() => { t0 = now(); step(); }, 60); }   /* it starts a moment later, so the board finds its room and size from the figure as written, not from the first, shorter count */
  // Keep every waypoint even when translation, rotation and scale use
  // different numbers of keys. Easing and duration still span the whole trip.
  function artFrames(a) {
    const move = Array.isArray(a.move) ? a.move : [];
    const points = Array.isArray(move[0]) ? move.filter(Array.isArray) : [move];
    if (points.length === 1) points.unshift([0, 0]);
    const track = (values, fallback) => {
      const keys = Array.isArray(values) ? values.map(v => num(v, fallback)) : [];
      while (keys.length < 2) keys.push(fallback);
      return keys;
    };
    const x = track(points.map(p => p[0]), 0), y = track(points.map(p => p[1]), 0);
    const sc = Array.isArray(a.scale) ? a.scale : [], angle = track(a.rotate, 0), scale = track(sc.map(v => Array.isArray(v) ? v[0] : v), 1), scaleY = track(sc.map(v => Array.isArray(v) ? v[1] : v), 1);   /* a scale of [wide, tall] pairs stretches or flattens: a curve spreading out, a column squeezed */
    const offsets = new Set([0, 1]);
    for (const keys of [x, angle, scale]) {
      for (let i = 1; i < keys.length - 1; i++) offsets.add(i / (keys.length - 1));
    }
    return Array.from(offsets).sort((a, b) => a - b).map(offset => {
      const at = keys => {
        const index = offset * (keys.length - 1);
        const lo = Math.floor(index), hi = Math.ceil(index);
        return keys[lo] + (keys[hi] - keys[lo]) * (index - lo);
      };
      return { offset, transform: 'translate(' + at(x) + 'px, ' + at(y) + 'px) rotate(' + at(angle) + 'deg) scale(' + at(scale) + ', ' + at(scaleY) + ')' };
    });
  }
  // Match distance along the two strokes. A drawing can turn a straight
  // line into a curve without counting points or matching SVG commands.
  function bendStroke(path, target) {
    const to = target === 'original' ? path.getAttribute('d') : target;
    if (!to || to.length > 6000 || !/^\s*[Mm][\s\d.,eELlHhVvCcSsQqTtAa+-]*[Zz]?\s*$/.test(to) ||
        !CSS.supports('d', 'path("' + to + '")')) return;
    const source = getComputedStyle(path).d;
    if (!source || source === 'none' || (source.match(/[Mm]/g) || []).length !== 1) return;
    const end = sv('path', { d:to });
    const count = 80;
    function sample(e) {
      const length = e.getTotalLength();
      if (!Number.isFinite(length) || length <= 0) return;
      return Array.from({length:count+1}, (_, i) => e.getPointAtLength(length*i/count));
    }
    const a = sample(path), b = sample(end);
    if (!a || !b) return;
    const dist = (u,v) => (u.x-v.x)**2 + (u.y-v.y)**2;
    // Closed outlines may start anywhere or wind in opposite directions.
    // Find the least travel, or a perfectly round sun can collapse to a dot.
    const closed = dist(a[0],a[count]) < .0001 && dist(b[0],b[count]) < .0001;
    if (closed) {
      let best = Infinity, first = 0, step = 1;
      for (const sign of [1,-1]) for (let start=0; start<count; start++) {
        let sum = 0;
        for (let i=0; i<count && sum<best; i++) sum += dist(a[i],b[(start+sign*i+count)%count]);
        if (sum < best) { best=sum; first=start; step=sign; }
      }
      a.pop();
      const aligned = a.map((_,i)=>b[(first+step*i+count)%count]);
      b.splice(0,b.length,...aligned);
    } else if (dist(a[0],b[count])+dist(a[count],b[0]) < dist(a[0],b[0])+dist(a[count],b[count])) {
      b.reverse();
    }
    return [a,b].map(points => ({
      d:'path("M' + points.map(p=>p.x.toFixed(3)+' '+p.y.toFixed(3)).join('L') + (closed?'Z':'') + '")'
    }));
  }
  // A finite change holds its last frame, including on a late projector.
  // Both transform tracks and hand-drawn poses use the same clock.
  function artAnimate(th, o, latest) {
    const part = id => th.shapes[str(id, 24).replace(/[^\w.-]/g, '')];
    for (const a of (Array.isArray(o.animate) ? o.animate : []).slice(0, 12)) {
      if (!a || typeof a !== 'object') continue;
      const loop = a.loop === true, swing = a.swing === true;
      const count = clamp(Math.round(num(a.times, 1)), 1, 8);
      const steps = clamp(Math.round(num(a.steps, 0)), 0, 60);
      const timing = {
        duration: clamp(num(a.dur, 1.4), .1, 60) * 1000,
        delay: quick ? 0 : latest + seconds(a.delay),
        iterations: loop ? Infinity : count * (swing ? 2 : 1),
        direction: swing ? 'alternate' : 'normal', fill:'both',
        easing: steps ? 'steps(' + steps + ', end)' : a.snap ? 'cubic-bezier(.7,-0.4,.3,1.5)' :
          a.linear || (loop && !swing) ? 'linear' : 'ease-in-out'
      };
      function play(e, keys, type) {
        const id = 'art-' + type;
        for (const old of e.getAnimations()) if (old.id === id) old.cancel();
        const an = e.animate(keys, { ...timing, id });
        e.classList.add('moving');
        if (loop) e.dataset.asked = '1';
        an.onfinish = () => {
          if (e.getAnimations().some(q => q.id.startsWith('art-') && q.playState === 'running')) return;
          e.classList.remove('moving');
          delete e.dataset.asked;
          if (th.svg && th.svg.isConnected) { settleLabels(th); changed(); }
        };
        if (quick && !loop) an.finish();
      }
      if (Array.isArray(a.poses)) {
        // Only the current pose is visible, even during a delayed start.
        // Visibility leaves each group's ink, opacity and transforms independent.
        const poses = a.poses.slice(0, 24).map(part);
        if (poses.length < 2 || poses.some(e => !e || !e.isConnected)) continue;
        timing.easing = 'linear';
        for (const e of new Set(poses)) {
          const keys = poses.concat(poses.at(-1)).map(p => ({
            visibility: p === e ? 'visible' : 'hidden', easing:'steps(1, end)'
          }));
          play(e, keys, 'pose');
        }
        continue;
      }
      const g = part(a.id);
      if (!g || !g.isConnected) continue;
      // Separate tracks let a moving picture change shape, reveal a layer
      // or breathe through its lettering without resetting the other tracks.
      const shape = g.firstElementChild;
      if (typeof a.morph === 'string') {
        const first = g.matches('path') ? g : g.querySelector('path');
        for (const e of first ? [first, ...g.querySelectorAll('path')].filter((e, i, all) => all.indexOf(e) === i && e.getAttribute('d') === first.getAttribute('d')) : []) {
          const keys = bendStroke(e, a.morph);
          if (keys) { e.style.strokeDasharray = 'none'; play(e, keys, 'morph'); }
        }
      }
      if (Array.isArray(a.iris) && a.iris.length >= 2 && a.iris.length <= 24 &&
          a.iris.every(p=>Array.isArray(p) && p.length===4 && p.every(Number.isFinite) && p[2]>=0 && p[3]>=0)) {
        play(g, a.iris.map(([x,y,w,h])=>({clipPath:'ellipse('+w+'px '+h+'px at '+x+'px '+y+'px)'})), 'iris');
      }
      if (shape?.localName === 'text' && Array.isArray(a.tracking) && a.tracking.length >= 2 &&
          a.tracking.length <= 24 && a.tracking.every(Number.isFinite)) {
        play(shape, a.tracking.map(n=>({letterSpacing:n+'px'})), 'tracking');
      }
      if (!Array.isArray(a.move) && !Array.isArray(a.rotate) && !Array.isArray(a.scale)) continue;
      let ab = a.about;
      if (!Array.isArray(ab)) {
        const b = g.getBBox();
        ab = b.width || b.height ? [b.x + b.width / 2, b.y + b.height / 2] : [th.vw / 2, 100];
      }
      const frames = artFrames(a);
      const els = Array.isArray(a.scale) && g.querySelector(':scope > :not(text)') ?
        Array.from(g.children).filter(c => c.localName !== 'text') : [g];
      for (const e of els) {
        e.style.transformBox = 'view-box';
        e.style.transformOrigin = num(ab[0], 150) + 'px ' + num(ab[1], 100) + 'px';
        play(e, frames, 'transform');
      }
    }
  }

  // ---------- a model: a thing with three dimensions, drawn in the same lines of light and turning slowly so that its depth can be seen (the main Telestrator's parts, on a board)
  const M3 = { id: () => [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0], mul: (a, b) => [a[0] * b[0] + a[1] * b[3] + a[2] * b[6], a[0] * b[1] + a[1] * b[4] + a[2] * b[7], a[0] * b[2] + a[1] * b[5] + a[2] * b[8], a[3] * b[0] + a[4] * b[3] + a[5] * b[6], a[3] * b[1] + a[4] * b[4] + a[5] * b[7], a[3] * b[2] + a[4] * b[5] + a[5] * b[8], a[6] * b[0] + a[7] * b[3] + a[8] * b[6], a[6] * b[1] + a[7] * b[4] + a[8] * b[7], a[6] * b[2] + a[7] * b[5] + a[8] * b[8], a[0] * b[9] + a[1] * b[10] + a[2] * b[11] + a[9], a[3] * b[9] + a[4] * b[10] + a[5] * b[11] + a[10], a[6] * b[9] + a[7] * b[10] + a[8] * b[11] + a[11]],
    rot: (rx, ry, rz) => { const cx = Math.cos(rx), sx = Math.sin(rx), cy = Math.cos(ry), sy = Math.sin(ry), cz = Math.cos(rz), sz = Math.sin(rz); return [cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz, cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz, -sy, sx * cy, cx * cy, 0, 0, 0]; }, at: (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[9], m[3] * p[0] + m[4] * p[1] + m[5] * p[2] + m[10], m[6] * p[0] + m[7] * p[1] + m[8] * p[2] + m[11]] };
  const RAD = Math.PI / 180, v3 = (q, d) => [num(q && q[0], d || 0), num(q && q[1], d || 0), num(q && q[2], d || 0)];
  function modelNode(p, th, depth) {   /* one part: its own lines in its own space, where it sits, how it turns, and the parts inside it */
    const k = str(p.kind || 'box', 20), s = p.size, a = i => Array.isArray(s) ? num(s[i], num(s[0], .1)) : num(s, .1), nd = { pos: v3(p.pos), rot: v3(p.rot).map(v => v * RAD), spin: num(p.spin, 0), axis: p.axis === 'x' ? 0 : p.axis === 'z' ? 2 : 1, swing: Array.isArray(p.swing) ? v3(p.swing).map(v => v * RAD) : null, dur: clamp(num(p.dur, 1.2), .1, 60), lines: [], kids: [], name: str(p.name || '', 24), label: str(p.label || '', 40), c: p.color || p.c || null }, add = (pts, closed, wk) => { if (pts.length > 1) nd.lines.push({ pts, closed: !!closed, w: wk || 1, dash: !!p.dash, flow: p.flow }); };
    const ring = (R, y, ax, n) => { const pts = []; n = n || 36; for (let i = 0; i < n; i++) { const an = i / n * Math.PI * 2, c = Math.cos(an) * R, d = Math.sin(an) * R; pts.push(ax === 'z' ? [c, d, y] : ax === 'x' ? [y, c, d] : [c, y, d]); } return pts; };
    if (depth < 4 && ((window.PROPS && window.PROPS[k]) || (k === 'group' && Array.isArray(p.parts)))) { let list = []; try { list = k === 'group' ? p.parts.slice(0, 40) : (window.PROPS[k](clamp(a(0) || .12, .001, 100), p) || []); } catch (e) {} for (const q of list) if (q && typeof q === 'object') nd.kids.push(modelNode(Object.assign({}, q, { color: q.color || p.color }), th, depth + 1)); return nd; }
    if (k === 'box' || k === 'cube') { const x = a(0) / 2, y = (Array.isArray(s) ? a(1) : a(0)) / 2, z = (Array.isArray(s) ? a(2) : a(0)) / 2; add([[-x, -y, -z], [x, -y, -z], [x, -y, z], [-x, -y, z]], true); add([[-x, y, -z], [x, y, -z], [x, y, z], [-x, y, z]], true); for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) add([[i * x, -y, j * z], [i * x, y, j * z]]); }
    else if (k === 'sphere' || k === 'ball' || k === 'globe') { const R = a(0); add(ring(R, 0, 'y'), true); add(ring(R, 0, 'z'), true); add(ring(R, 0, 'x'), true); if (k === 'globe') for (const f of [-.5, .5]) add(ring(R * Math.sqrt(1 - f * f), R * f, 'y'), true, .6); }
    else if (k === 'cylinder' || k === 'capsule' || k === 'tube') { const R = a(0), L = Array.isArray(s) ? a(1) : R * 2; add(ring(R, -L / 2), true); add(ring(R, L / 2), true); for (const [x, z] of [[R, 0], [-R, 0], [0, R], [0, -R]]) add([[x, -L / 2, z], [x, L / 2, z]]); }
    else if (k === 'cone') { const R = a(0), L = Array.isArray(s) ? a(1) : R * 2; add(ring(R, -L / 2), true); for (const [x, z] of [[R, 0], [-R, 0], [0, R], [0, -R]]) add([[x, -L / 2, z], [0, L / 2, 0]]); }
    else if (k === 'ring' || k === 'disc' || k === 'torus' || k === 'orbit') add(ring(a(0), 0, k === 'orbit' ? 'y' : 'z', 48), true);
    else if (k === 'polygon') add(ring(a(0), 0, 'z', clamp(Math.round(num(p.n, 6)), 3, 12)), true);
    else if (k === 'spring' || k === 'coil' || k === 'helix') { const R = a(0), L = Array.isArray(s) ? a(1) : R * 4, n = clamp(num(p.coils, 6), 1, 16), pts = []; for (let i = 0; i <= n * 14; i++) { const f = i / (n * 14), an = f * n * Math.PI * 2 + num(p.phase, 0) * RAD; pts.push([Math.cos(an) * R, (f - .5) * L, Math.sin(an) * R]); } add(pts); }
    else if (k === 'path' || k === 'line' || k === 'curve') { const raw = (Array.isArray(p.pts) ? p.pts : []).slice(0, 80).filter(Array.isArray).map(q => v3(q)); let pts = raw; if (k === 'curve' && raw.length > 2) { pts = []; const n = raw.length, P = i => raw[p.closed ? (i + n) % n : clamp(i, 0, n - 1)]; for (let i = 0; i < (p.closed ? n : n - 1); i++) for (let t = 0; t < 1; t += .125) { const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2); pts.push([0, 1, 2].map(d => .5 * (2 * p1[d] + (-p0[d] + p2[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t * t + (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * t * t * t))); } if (!p.closed) pts.push(raw[n - 1]); } add(pts, p.closed, num(p.thick, 0) > 0 ? 1.5 : 1); }
    else if (k === 'arrow' || k === 'vector') { const A = v3(p.from), Z = v3(p.to, .1), d = [Z[0] - A[0], Z[1] - A[1], Z[2] - A[2]], L = Math.hypot(d[0], d[1], d[2]) || 1, u = d.map(v => v / L), sdv = Math.abs(u[1]) > .9 ? [1, 0, 0] : [0, 1, 0], pr = [u[1] * sdv[2] - u[2] * sdv[1], u[2] * sdv[0] - u[0] * sdv[2], u[0] * sdv[1] - u[1] * sdv[0]], h = Math.min(L * .28, num(p.head, L * .2)); add([A, Z], false, 1.3); for (const sg of [1, -1]) add([Z, [0, 1, 2].map(i => Z[i] - u[i] * h + pr[i] * h * .45 * sg)], false, 1.3); if (nd.label) nd.lp = Z; }
    else if (k === 'lathe') { const pf = (Array.isArray(p.profile) ? p.profile : []).slice(0, 40).filter(Array.isArray).map(q => [Math.max(0, num(q[0], 0)), num(q[1], 0)]); if (pf.length > 1) { const ribs = clamp(Math.round(num(p.ribs, 6)), 0, 16), rings = clamp(Math.round(num(p.rings, Math.min(pf.length, 6))), 0, 12); for (let i = 0; i < ribs; i++) { const an = i / ribs * Math.PI * 2; add(pf.map(q => [Math.cos(an) * q[0], q[1], Math.sin(an) * q[0]]), false, .8); } for (let i = 0; i < rings; i++) { const q = pf[Math.round(i * (pf.length - 1) / Math.max(1, rings - 1))]; if (q[0] > 1e-6) add(ring(q[0], q[1]), true); } } }
    else if (k === 'plane' || k === 'grid') { const x = a(0) / 2, z = (Array.isArray(s) ? a(1) : a(0)) / 2, n = k === 'grid' ? clamp(Math.round(num(p.n, 4)), 1, 10) : 0; add([[-x, 0, -z], [x, 0, -z], [x, 0, z], [-x, 0, z]], true); for (let i = 1; i < n; i++) { const f = -1 + 2 * i / n; add([[f * x, 0, -z], [f * x, 0, z]], false, .5); add([[-x, 0, f * z], [x, 0, f * z]], false, .5); } }
    else if (k === 'dot' || k === 'point') { nd.dot = a(0) || .02; nd.lines.push({ pts: [[0, 0, 0]], dot: true }); }
    else if (k === 'label') { nd.label = str(p.text || p.label || '', 40); }
    const r = rng(th.id + ':' + k + ':' + nd.pos.join(',')), hand = clamp(num(p.hand, 1), 0, 3); let ext = 0; for (const l of nd.lines) for (const q of l.pts) ext = Math.max(ext, Math.hypot(q[0], q[1], q[2])); if (hand && ext) for (const l of nd.lines) { if (l.dot) continue; const j = ext * .012 * hand; l.pts = l.pts.map(q => [q[0] + (r() - .5) * j, q[1] + (r() - .5) * j, q[2] + (r() - .5) * j]); if (l.closed && l.pts.length > 8) { l.pts.push(l.pts[0].map((v, i) => v * 1.03 + (l.pts[1][i] - l.pts[0][i]) * .3), l.pts[1].map((v, i) => v * 1.02 + (l.pts[2][i] - l.pts[1][i]) * .5)); l.closed = false; } }   /* a ring comes round a little wide and overlaps where it began */
    return nd; }
  function modelBuild(th, o) {
    if (th.svg) th.svg.remove(); const wide = o.wide ? 1.6 : 1; th.svg = sv('svg', { viewBox: (-50 * wide) + ' -50 ' + (100 * wide) + ' 100', class: 'sk model' }); th.svg.style.aspectRatio = wide + ' / 1'; th.svg.style.setProperty('--ar', wide); th.body.insertBefore(th.svg, th.body.firstChild); th.g = sv('g', {}, th.svg);
    const root = { pos: [0, 0, 0], rot: [0, 0, 0], spin: 0, axis: 1, lines: [], kids: [], c: th.color }; for (const p of (o.parts || []).slice(0, 60)) if (p && typeof p === 'object') root.kids.push(modelNode(p, th, 0));
    const m = th.m = { root, turn: Array.isArray(o.turn) ? [num(o.turn[0], 18) * RAD, num(o.turn[1], 28) * RAD] : [18 * RAD, 28 * RAD], spin: o.spin === undefined ? 16 : num(o.spin, 0), rock: num(o.rock, 0) * RAD, t0: now() + (quick ? 0 : Math.max(0, B.penAt - now())), paths: [], labels: [], R: 1, cx: [0, 0, 0] };
    /* its size and middle, from how it stands at rest; then a path for every line, drawn in one after another */
    let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; const visit = (nd, M, c, fn) => { const L = M3.mul(M, Object.assign(M3.rot(nd.rot[0], nd.rot[1], nd.rot[2]), { 9: nd.pos[0], 10: nd.pos[1], 11: nd.pos[2] })); fn(nd, L, nd.c || c); for (const k of nd.kids) visit(k, L, nd.c || c, fn); };
    visit(root, M3.id(), th.color || 'white', (nd, L) => { for (const l of nd.lines) for (const q of l.pts) { const w = M3.at(L, q); for (let i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], w[i]); hi[i] = Math.max(hi[i], w[i]); } } });
    if (lo[0] > hi[0]) { lo = [-1, -1, -1]; hi = [1, 1, 1]; } m.cx = lo.map((v, i) => (v + hi[i]) / 2); m.R = Math.max(1e-6, Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2);
    { let ye = .2; visit(root, M3.id(), 'white', (nd, L) => { for (const l of nd.lines) for (const q of l.pts) { const w = M3.at(L, q); ye = Math.max(ye, (Math.abs(w[1] - m.cx[1]) + Math.hypot(w[0] - m.cx[0], w[2] - m.cx[2]) * Math.abs(Math.sin(m.turn[0]))) / m.R); } }); const hh = clamp(ye * 44 + 9, 22, 50); th.svg.setAttribute('viewBox', (-50 * wide) + ' ' + (-hh) + ' ' + (100 * wide) + ' ' + (2 * hh)); th.svg.style.aspectRatio = (100 * wide) + ' / ' + (2 * hh); }
    let n = 0; visit(root, M3.id(), th.color || 'white', (nd, L, c) => { const cc = artCol(c, th, col('white')); for (const l of nd.lines) { if (l.dot) { l.el = sv('circle', { r: 1.2, fill: cc, class: 'dotf' }, th.g); continue; } const e = sv('path', { fill: 'none', stroke: cc, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', pathLength: 1, class: 'ink' }, th.g); if (l.dash) e.setAttribute('stroke-dasharray', '.03 .03'); else if (!quick) { e.style.strokeDasharray = '1 1'; e.style.strokeDashoffset = 1; e.style.animation = 'drawin 420ms ' + Math.round(penTake(n++ < 40 ? 70 : 12) ) + 'ms ease-out forwards'; } l.el = e; if (l.flow) { l.beads = []; for (let i = 0; i < clamp(l.flow === true ? 3 : num(l.flow, 3), 1, 8); i++) l.beads.push(sv('circle', { r: 1, fill: cc, class: 'bead' }, th.g)); } }
      if (nd.label) { const t = sv('text', { class: 'lbl', 'font-size': 5, 'text-anchor': 'middle', fill: cc, stroke: 'var(--bg)', 'stroke-width': 1.2, 'paint-order': 'stroke' }, th.g); t.textContent = nd.label; if (!quick) { t.style.opacity = 0; t.style.setProperty('--o', 1); t.style.animation = 'fadein 400ms ' + Math.round(Math.max(0, B.penAt - now()) + 200) + 'ms forwards'; } nd.lel = t; } });
    modelFrame(th, now()); }
  function modelFrame(th, t) {
    const m = th.m; if (!m || !th.svg.isConnected) return; const T = Math.max(0, (t - m.t0) / 1000), ry = m.turn[1] + (m.spin ? T / m.spin * Math.PI * 2 : 0) + (m.rock ? Math.sin(T * .8) * m.rock : 0), V = M3.mul(M3.rot(m.turn[0], 0, 0), M3.rot(0, ry, 0)), D = 3.4, K = 40 * (D - .9);
    const proj = w => { const q = M3.at(V, [(w[0] - m.cx[0]) / m.R, (w[1] - m.cx[1]) / m.R, (w[2] - m.cx[2]) / m.R]), f = K / (D - q[2] * .9) / 1; return [q[0] * f, -q[1] * f, q[2]]; };
    const visit = (nd, M) => { let L = M3.mul(M, Object.assign(M3.rot(nd.rot[0], nd.rot[1], nd.rot[2]), { 9: nd.pos[0], 10: nd.pos[1], 11: nd.pos[2] }));
      if (nd.spin) { const an = T / nd.spin * Math.PI * 2; L = M3.mul(L, M3.rot(nd.axis === 0 ? an : 0, nd.axis === 1 ? an : 0, nd.axis === 2 ? an : 0)); } if (nd.swing) { const f = Math.sin(T / nd.dur * Math.PI * 2); L = M3.mul(L, M3.rot(nd.swing[0] * f, nd.swing[1] * f, nd.swing[2] * f)); }
      let sx = 0, sy = 0, sn = 0; for (const l of nd.lines) { if (!l.el) continue; let d = '', z = 0; const pp = []; for (let i = 0; i < l.pts.length; i++) { const q = proj(M3.at(L, l.pts[i])); pp.push(q); d += (i ? 'L' : 'M') + q[0].toFixed(1) + ' ' + q[1].toFixed(1); z += q[2]; sx += q[0]; sy += q[1]; sn++; } z /= l.pts.length || 1; const near = clamp(.5 + z * .5, 0, 1);
        if (l.dot) { l.el.setAttribute('cx', pp[0][0].toFixed(1)); l.el.setAttribute('cy', pp[0][1].toFixed(1)); l.el.setAttribute('r', (clamp((nd.dot || .02) / m.R * 40, .8, 6) * (.8 + near * .4)).toFixed(2)); l.el.setAttribute('opacity', (.5 + near * .5).toFixed(2)); continue; }
        l.el.setAttribute('d', d + (l.closed ? 'Z' : '')); l.el.setAttribute('stroke-width', ((.45 + near * .5) * (l.w || 1)).toFixed(2)); l.el.setAttribute('opacity', (.38 + near * .62).toFixed(2));
        if (l.beads) l.beads.forEach((b, i) => { const f = ((T / 3.2) + i / l.beads.length) % 1 * (pp.length - 1), k = Math.floor(f), u = f - k, A = pp[k], Z = pp[Math.min(pp.length - 1, k + 1)]; b.setAttribute('cx', (A[0] + (Z[0] - A[0]) * u).toFixed(1)); b.setAttribute('cy', (A[1] + (Z[1] - A[1]) * u).toFixed(1)); }); }
      if (nd.lel) { const q = nd.lp ? proj(M3.at(L, nd.lp)) : sn ? [sx / sn, sy / sn] : proj(M3.at(L, [0, 0, 0])), out = Math.hypot(q[0], q[1]) || 1, far = nd.lp || !sn ? 5 : 9; nd.lel.setAttribute('x', (q[0] + q[0] / out * far).toFixed(1)); nd.lel.setAttribute('y', (q[1] + q[1] / out * far + 1.6).toFixed(1)); }
      for (const k of nd.kids) visit(k, L); };
    visit(m.root, M3.id()); }

  // ---------- marks on things (a ring, an underline, a strike...) and arrows between things: drawn on a sheet over the slide and kept in place as the slide makes room
  function drawnRect(g) {   /* what a part's strokes cover on the screen, without its words (which the page may have slid aside): a ring goes round the thing, not round the thing and its label */
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; for (const e of g.querySelectorAll('path, line, polyline, polygon, rect, circle, ellipse')) { if (e.closest('.gone') || e.classList.contains('leader') || e.classList.contains('bead')) continue; const r = e.getBoundingClientRect(); if (!r.width && !r.height) continue; x0 = Math.min(x0, r.left); y0 = Math.min(y0, r.top); x1 = Math.max(x1, r.right); y1 = Math.max(y1, r.bottom); }
    return x1 > x0 ? { left: x0, top: y0, width: x1 - x0, height: y1 - y0 } : null; }
  function boxOf(s, m) { if (m.group) { let u = null; for (const id of m.group) { const b = boxOf(s, { on: id, how: m.how }); if (!b || !b.w) continue; u = u ? { x: Math.min(u.x, b.x), y: Math.min(u.y, b.y), w: Math.max(u.x + u.w, b.x + b.w) - Math.min(u.x, b.x), h: Math.max(u.y + u.h, b.y + b.h) - Math.min(u.y, b.y) } : Object.assign({}, b); } return u; }   /* one ring or box round several things or strokes together */
    const host = s.el.getBoundingClientRect(); let e = m.el; if (!e && m.on) { const th = s.things[m.on]; if (!th) { const f = find(s, m.on); if (f && f.shape) { const r = !m.words && drawnRect(f.shape); if (r) return { x: r.left - host.left, y: r.top - host.top, w: r.width, h: r.height }; e = f.shape; } else return null; } else e = m.part === 'head' ? th.head : (th.txt && th.txt.textContent.trim() && !m.whole && !((m.how === 'ring' || m.how === 'box') && th.sub && th.sub.textContent.trim()) ? th.txt : th.el); } if (!e) return null;
    let r; if (e.classList && e.classList.contains('txt') && e.firstChild) { const rg = document.createRange(); rg.selectNodeContents(e); r = rg.getBoundingClientRect(); if (!r.width) r = e.getBoundingClientRect(); } else r = e.getBoundingClientRect();
    return { x: r.left - host.left, y: r.top - host.top, w: r.width, h: r.height }; }
  // A country or a hand-drawn region can have an irregular outline, islands and
  // holes. Keep the marker's loose stroke, but only show it inside that ink.
  function regionsFor(s, m) {
    if (!m.on || m.el || m.words || (m.how !== 'highlight' && m.how !== 'scribble')) return null;
    const regions = [];
    for (const id of m.group || [m.on]) {
      const part = find(s, id)?.shape, paths = part?.querySelectorAll('path[data-region]');
      if (!paths?.length) return null;   // an ordinary mark, including a mixed group
      regions.push(...paths);
    }
    return regions;
  }
  function clipMarker(m, regions) {
    m.g.removeAttribute('clip-path');
    if (!regions) return;
    const id = m.clipId || (m.clipId = 'region' + (++B.nAuto)), clip = sv('clipPath', { id }, m.g);
    m.g.setAttribute('clip-path', 'url(#' + id + ')');   // owned by the mark, gone when it fades
    const screen = m.g.getScreenCTM();
    if (!screen || !(screen.a*screen.d - screen.b*screen.c)) { m.sig = null; return; }
    const toInk = screen.inverse();
    for (const path of regions) {
      const src = path.getScreenCTM();
      if (!src) { m.sig = null; continue; }
      const {a,b,c,d,e,f} = toInk.multiply(src);
      sv('path', { d: path.getAttribute('d'), transform: 'matrix(' + [a,b,c,d,e,f].join(' ') + ')' }, clip);
    }
  }
  function lineOf(s, m, host) {   // the points of a thing that is one open line, so that a marker runs along it and not over the whole box it crosses
    const g = find(s, m.on)?.shape; if (!g) return null;
    const all = [...(g.matches('path,line,polyline') ? [g] : g.querySelectorAll('path,line,polyline,polygon,rect,circle,ellipse,image'))].filter(e => !e._inkOf && !e.closest('defs,mask,clipPath,.ink-m')), e = all[0];
    if (all.length !== 1 || !e.getTotalLength || (e.getAttribute('fill') || 'none') !== 'none') return null;
    const n = e.getTotalLength(), M = e.getScreenCTM(); if (!n || !M) return null;
    const p = f => { const q = e.getPointAtLength(n * f); return [M.a * q.x + M.c * q.y + M.e - host.left, M.b * q.x + M.d * q.y + M.f - host.top]; }, a = p(0), z = p(1);
    return Math.hypot(a[0] - z[0], a[1] - z[1]) < n * Math.hypot(M.a, M.b) * .15 ? null : Array.from({ length: 13 }, (_, i) => p(i / 12)); }
  function markPath(m, b, u) {
    const r = rng('m' + m.seed), j = u * .06, x = b.x, y = b.y, w = b.w, h = b.h, padx = u * .35, pady = u * .12;
    switch (m.how) {
      case 'underline': return [wline(x - padx * .3, y + h + pady * .6, x + w + padx * .3, y + h + pady * .9, r, j * 1.6)];
      case 'double': return [wline(x, y + h + pady * .4, x + w, y + h + pady * .7, r, j * 1.4), wline(x + w * .04, y + h + pady * 2.2, x + w * .97, y + h + pady * 2.4, r, j * 1.4)];
      case 'strike': return [wline(x - padx * .4, y + h * .56, x + w + padx * .4, y + h * .5, r, j * 2)];
      case 'ring': return [wellipse(x + w / 2, y + h / 2, Math.max(w / 2 + padx * 1.3, u * .62), Math.max(h / 2 + pady * 3, u * .55), r, j * 3)];   /* never smaller than the back row can see */
      case 'box': return wrect(x - padx, y - pady * 2.4, w + padx * 2, h + pady * 4.8, r, j * 1.4);
      case 'bracket': return ['M' + f1(x - padx * .6) + ' ' + f1(y - pady) + 'C' + f1(x - padx * 1.9) + ' ' + f1(y) + ' ' + f1(x - padx * 1.9) + ' ' + f1(y + h) + ' ' + f1(x - padx * .6) + ' ' + f1(y + h + pady)];
      case 'star': { const R = u * .62, cx = x - R * 1.25, cy = y + h / 2, pts = []; for (let i = 0; i <= 5; i++) { const a = -Math.PI / 2 + i * Math.PI * 4 / 5; pts.push([cx + Math.cos(a) * R, cy + Math.sin(a) * R]); } return [pts.map((p, i) => (i ? 'L' : 'M') + f1(p[0]) + ' ' + f1(p[1])).join('')]; }
      case 'check': { const cx = x + w + padx * 1.2, cy = y + h / 2; return ['M' + f1(cx) + ' ' + f1(cy) + 'L' + f1(cx + u * .22) + ' ' + f1(cy + u * .26) + 'L' + f1(cx + u * .7) + ' ' + f1(cy - u * .36)]; }
      case 'cross': { const cx = x + w + padx * 1.6, cy = y + h / 2, q = u * .28; return [wline(cx - q, cy - q, cx + q, cy + q, r, j), wline(cx + q, cy - q, cx - q, cy + q, r, j)]; }
      case 'arrow': { const ax = x - padx * 4.4, ay = y + h * .5 - u * .5, bx = x - padx * .9, by = y + h * .55; return [smooth([[ax, ay], [(ax + bx) / 2, ay + u * .1], [bx, by]])].concat(whead((ax + bx) / 2, ay + u * .1, bx, by, r, u * .32)); }
      case 'highlight': case 'scribble': { if (m.line && m.how === 'highlight') { m.sweep = 1.25; return [smooth(m.line.map(p => [p[0] + (r() - .5) * u * .08, p[1] + (r() - .5) * u * .08]))]; }   /* a marker in a hand: sized to what it covers (a broad sweep over a big region, a narrow stroke on a word), at a loose slant, never the same twice */
        const area = w * h, big = h > u * 2.6 || area > u * u * 40, k = m.size || (big ? clamp(Math.sqrt(area) / (u * 5), 1.2, 2.6) : clamp(h / (u * 1.1), .8, 1.35)); m.kAuto = k; m.sweep = false;
        const row = u * .62 * k, cx = x + w / 2, cy = y + h / 2, ang = (r() - .5) * Math.min(big ? .5 : .2, u * 1.6 / w),   /* a slant, but its ends stay on the thing */ ca = Math.cos(ang), sa = Math.sin(ang), rot = p => [cx + (p[0] - cx) * ca - (p[1] - cy) * sa, cy + (p[0] - cx) * sa + (p[1] - cy) * ca];
        if (big || (m.how === 'scribble' && h > u * 1.6)) {   /* one continuous back-and-forth sweep, the way a hand scribbles over an area */
          const n = clamp(Math.round(h / (row * 1.05)), 2, 9), step = h / n, pts = []; m.sweep = step / u * .92;   /* the passes all but touch: with wide gaps between them it reads as a crossing-out */
          for (let i = 0; i < n; i++) { const yy = y + step * (i + .5) + (r() - .5) * step * .2, turn = Math.min(step * .5, w * .1), xa = x + turn - padx * r() * .5, xb = x + w - turn + padx * r() * .5; if (i % 2) pts.push([xb, yy], [xa + w * .04 * r(), yy + step * .12]); else pts.push([xa, yy], [xb - w * .04 * r(), yy + step * .12]); }
          return [smooth(pts.map(rot))]; }
        const n = clamp(Math.round(h / (row * .82)), m.how === 'highlight' && h < u * 1.6 ? 1 : 2, 8), out = [];
        for (let i = 0; i < n; i++) { const yy = y + (n === 1 ? h * .55 : h * (i + .5) / n), sl = (r() - .5) * u * .4, x0 = x - padx * (.1 + r() * .35) + r() * u * .25, x1 = x + w + padx * (.1 + r() * .35) - r() * u * .25, back = r() < .4, p0 = rot([x0, yy + sl / 2]), p1 = rot([x1, yy - sl / 2]);
          out.push(back ? wline(p1[0], p1[1], p0[0], p0[1], r, j * 2.2) : wline(p0[0], p0[1], p1[0], p1[1], r, j * 2.2)); }
        if (n === 1 && w > u * 1.2) { const sl = (r() - .5) * u * .3, p0 = rot([x + w + padx * .2, y + h * .5 + sl]), p1 = rot([x - padx * .25 + r() * u * .4, y + h * .62 - sl]); out.push(wline(p0[0], p0[1], p1[0], p1[1], r, j * 2.2)); }   /* a short highlight gets a second, rougher pass back */
        return out; }
      default: return [];
    }
  }
  function releaseSpot(m) {
    if (!m.tmpOf || !m.tmpNm) return;
    m.tmpOf.shapes?.[m.tmpNm]?.remove();
    if (m.tmpOf.shapes) delete m.tmpOf.shapes[m.tmpNm];
    if (m.tmpOf.spotDefs) delete m.tmpOf.spotDefs[m.tmpNm];
  }
  function markAdd(s, o) {
    const how = ['underline', 'double', 'strike', 'ring', 'box', 'bracket', 'star', 'check', 'cross', 'arrow', 'highlight', 'thread', 'laser', 'scribble', 'spotlight'].includes(o.how) ? o.how : 'ring';
    const m = { on: Array.isArray(o.on) ? o.on[0] : o.on, group: Array.isArray(o.on) ? o.on.slice(0, 12) : null, el: o.el, els: o.els, how, part: o.part, auto: o.auto, id: o.id, color: o.color || (how === 'strike' || how === 'laser' ? 'red' : how === 'highlight' || how === 'scribble' ? (DARK[theme] ? 'gold' : 'amber') : 'gold'), seed: (o.on || '') + how + (++B.nAuto), g: sv('g', { class: 'mark ' + how }, (how === 'highlight' || how === 'scribble') && s.hl ? s.hl : s.over), sig: '', fresh: true, by: B.by, words: !!o.words, tmpOf: o.tmpOf, tmpNm: o.tmpNm, born: now(), size: o.size === undefined ? 0 : clamp(num(o.size, 1), .5, 3), stay: !!(o.stay || o.auto || ['strike', 'check', 'cross'].includes(how)) };
    if (how === 'spotlight') {
      // Hand off a single light. Stacking two black masks darkens both targets.
      const prior = s.marks.find(q => q.how === 'spotlight');
      if (prior) {
        if (prior.aperture && !quick) {
          m.handoff = {from: prior.aperture, at: now()};
          m.g.style.animation = 'none';
        }
        releaseSpot(prior);
        prior.g.remove();
        s.marks = s.marks.filter(q => q !== prior);
      }
    }
    if (!m.stay) { m.until = now() + clamp(num(o.secs, 10), 2, 120) * 1000; const mine = s.marks.filter(q => !q.stay && q.by === m.by && q.until && q.until > now()); for (const q of mine.slice(0, Math.max(0, mine.length - 2))) q.until = Math.min(q.until, Math.max(now() + 1500, q.born + 4500)); for (const q of mine) if (q.on && q.on === m.on) q.until = Math.min(q.until, now() + 400); }   /* each mark stays its time; only a fourth of the same hand's at once ends the oldest (never before four and a half seconds), and a new mark on the same thing takes over from the old */   /* a ring is a gesture: it goes after its moment, or when the same hand marks the next thing; "stay": true keeps it ("we are here") */
    { const f = o.on && find(s, o.on), tg = f && (f.shape ? f.of : f); if ((tg && tg.kind === 'image') || (o.tmpOf && o.tmpOf.kind === 'image')) { m.pic = true; m.g.style.filter = 'drop-shadow(0 0 1.3px rgba(0,0,0,.95))'; } } s.marks.push(m); if (how === 'strike' && o.on && s.things[o.on]) s.things[o.on].el.classList.add('struck');
    if (o.dim && m.on && how !== 'spotlight') { /* "dim": everything else steps back while this is pointed at (other labels in the same picture, other things on the board), and returns when the mark goes */ const f = find(s, m.on), own = f && (f.shape ? f.of : f), keep = new Set([own && own.el, f && f.shape].filter(Boolean)), els = []; for (const k in s.things) { const t = s.things[k]; if (k === 'board' || !t.el || keep.has(t.el) || t.el.classList.contains('gone') || (own && own.el && (own.el.contains(t.el) || t.el.contains(own.el)))) continue; els.push(t.el); } if (own && own.el && f.shape) for (const q of own.el.querySelectorAll('svg text, svg g[id]')) if (!q.contains(f.shape) && !f.shape.contains(q)) els.push(q); const back = (m.stay ? 6 : clamp(num(o.secs, 10), 2, 60)) * 1000; for (const e of els) { e.style.transition = 'opacity .35s ease'; e.style.opacity = '.22'; } setTimeout(() => { for (const e of els) e.style.opacity = ''; }, back); }
    if (how === 'laser') m.g.classList.add('laser');
    return m;
  }
  function linkAdd(s, o) { const l = { from: o.from, to: o.to, a: o.a, b: o.b, auto: o.auto, id: o.id, label: str(o.label), color: o.color || 'gold', bend: o.bend, style: o.style, leader: o.leader, seed: 'l' + (++B.nAuto), g: sv('g', { class: 'mark link' }, s.over), sig: '', fresh: true }; { const onP = id => { const f = id && find(s, id), tg = f && (f.shape ? f.of : f); return !!(tg && (tg.kind === 'image' || tg.onPic)); }; if (onP(o.from) || onP(o.to)) l.g.style.filter = 'drop-shadow(0 0 1.3px rgba(0,0,0,.95))'; } s.links.push(l); return l; }
  function glowMark(m, b, u, host) {   /* two pointers that are light rather than ink. laser: a wide, soft, translucent glow on the place with a bright core, drifting in a slow small circle. spotlight: the rest of the board dims softly while the place stays lit */
    const g = m.g, k = m.size || 1; let cx = b.x + b.w / 2, cy = b.y + b.h / 2; while (g.firstChild) g.removeChild(g.firstChild); const c = col(m.color);
    if (m.how === 'laser') { const R = clamp(Math.max(b.w, b.h) * .42, u * .55, u * 1.7) * k, orb = sv('g', { class: 'orbit' }, g);
      sv('circle', { cx: f1(cx), cy: f1(cy), r: f1(R), fill: c, opacity: DARK[theme] ? .2 : .24, class: 'lz-soft' }, orb); sv('circle', { cx: f1(cx), cy: f1(cy), r: f1(R * .5), fill: c, opacity: .4, class: 'lz-mid' }, orb); sv('circle', { cx: f1(cx), cy: f1(cy), r: f1(R * .8), fill: 'none', stroke: c, 'stroke-width': f1(u * .07), opacity: .8, class: 'lz-ring' }, orb); sv('circle', { cx: f1(cx), cy: f1(cy), r: f1(u * .22), fill: c, stroke: '#fff', 'stroke-width': f1(u * .03), opacity: 1, class: 'lz-dot' }, orb);
      orb.style.setProperty('--orb', f1(Math.min(u * .22, R * .25)) + 'px'); }
    else { const W = host.width, H = host.height;
      let rx = b.w / 2 + u * 1.3 * k, ry = b.h / 2 + u * k;
      if (m.handoff) {
        const t = clamp((now() - m.handoff.at) / 420, 0, 1), w = t * t * (3 - 2 * t);
        [cx, cy, rx, ry] = m.handoff.from.map((v, i) => v + ([cx, cy, rx, ry][i] - v) * w);
        if (t >= 1) m.handoff = null;
      }
      m.aperture = [cx, cy, rx, ry];
      sv('path', { d: 'M0 0H' + f1(W) + 'V' + f1(H) + 'H0Z M' + f1(cx - rx) + ' ' + f1(cy) + 'A' + f1(rx) + ' ' + f1(ry) + ' 0 1 0 ' + f1(cx + rx) + ' ' + f1(cy) + 'A' + f1(rx) + ' ' + f1(ry) + ' 0 1 0 ' + f1(cx - rx) + ' ' + f1(cy) + 'Z', 'fill-rule': 'evenodd', fill: DARK[theme] ? '#000' : 'var(--bg)', opacity: DARK[theme] ? .5 : .6, class: 'dimmer' }, g); }
    m.fresh = false; }
  function layout() {   // called every frame: redraws a mark only when the thing it belongs to has moved or changed size
    requestAnimationFrame(layout); const s = B.slides[B.view]; if (!s) return; const host = s.el.getBoundingClientRect(); if (!host.width) return; { const t = now(); for (const k in s.things) if (s.things[k].m) modelFrame(s.things[k], t); } const u = parseFloat(getComputedStyle(s.el).fontSize) || 30;
    s.over.setAttribute('viewBox', '0 0 ' + f1(host.width) + ' ' + f1(host.height)); if (s.hl) s.hl.setAttribute('viewBox', s.over.getAttribute('viewBox'));
    for (const m of s.marks) {
      let b, sig;
      if (m.how === 'thread') { const ps = (m.els || []).map(e => { const r = e.getBoundingClientRect(); return [r.left - host.left + r.width / 2, r.top - host.top + r.height / 2]; }); if (ps.length < 2) continue; sig = ps.map(p => Math.round(p[0]) + ',' + Math.round(p[1])).join(' ') + theme; if (sig === m.sig) continue; m.sig = sig; redraw(m, [wline(ps[0][0] - u * .8, ps[0][1], ps[ps.length - 1][0] + u * .8, ps[ps.length - 1][1], rng(m.seed), u * .05)], u, .07); continue; }
      b = boxOf(s, m); if (!b || !b.w) continue;
      const regions = regionsFor(s, m);
      sig = [b.x, b.y, b.w, b.h].map(Math.round).join(',') + theme;
      if (sig === m.sig && !m.handoff && (regions === m.regions ||
          (regions && m.regions && regions.length === m.regions.length && regions.every((p,i) => p === m.regions[i])))) continue;
      m.sig = sig; m.regions = regions;
      m.line = m.how === 'highlight' && !regions && !m.group && !m.el && !m.words && b.h > u * 1.4 && b.w > u * 1.4 ? lineOf(s, m, host) : null;
      if (m.how === 'laser' || m.how === 'spotlight') { glowMark(m, b, u, host); continue; }
      redraw(m, markPath(m, b, u), u, m.how === 'highlight' || m.how === 'scribble' ? m.sweep || (b.h < u * 1.6 ? .62 : Math.min(.62, b.h / (clamp(Math.round(b.h / (u * .55)), 2, 7)) / u * 1.15)) * (m.size || m.kAuto || 1) * 1.15 : m.how === 'laser' ? .2 : m.how === 'box' || m.how === 'thread' ? .055 : .075, m.how === 'highlight' || m.how === 'scribble' ? .7 : 1); if (m.how === 'highlight' || m.how === 'scribble') m.g.setAttribute('opacity', DARK[theme] ? .46 : .75);   /* its layer is blended into the board as a real marker's ink is: the colour goes into the ground and the words under it keep their own ink */   /* the marker's passes overlap: the group's own opacity caps them, so many passes never build into a blot over a picture */
      if (m.how === 'highlight' || m.how === 'scribble') clipMarker(m, regions);
    }
    for (const l of s.links) {
      const eo = id => { const f = find(s, id); return f && (f.shape || f.el); }, A = l.a || eo(l.from), Z = l.b || eo(l.to); if (!A || !Z) continue; const rect = (e, id) => { const pin = e.querySelector && e.querySelector(':scope > circle[data-city]'); if (pin) return pin.getBoundingClientRect();   /* an arrow to a town goes to its dot, not to the box round its name */ const th = id && s.things[id], t = th && th.txt && th.txt.textContent.trim() ? th.txt : null; if (t) { const rg = document.createRange(); rg.selectNodeContents(t); const r = rg.getBoundingClientRect(); if (r.width) return r; } return e.getBoundingClientRect(); }, ra = rect(A, l.a ? null : l.from), rb = rect(Z, l.b ? null : l.to), sig = [ra.left, ra.top, ra.width, ra.height, rb.left, rb.top, rb.width, rb.height].map(Math.round).join(',') + theme; if (sig === l.sig) continue; l.sig = sig;
      const ca = [ra.left - host.left + ra.width / 2, ra.top - host.top + ra.height / 2], cb = [rb.left - host.left + rb.width / 2, rb.top - host.top + rb.height / 2], edge = (c, r, to) => { const dx = to[0] - c[0], dy = to[1] - c[1], kx = dx ? (r.width / 2 + u * .5) / Math.abs(dx) : 1e9, ky = dy ? (r.height / 2 + u * .32) / Math.abs(dy) : 1e9, k = Math.min(kx, ky); return [c[0] + dx * Math.min(k, .48), c[1] + dy * Math.min(k, .48), k]; };
      const p1 = edge(ca, ra, cb), p2 = edge(cb, rb, ca); if (p1[2] + p2[2] > .93) { /* the two things all but touch: there is no room for an arrow, and one drawn through the words is worse than none */ redraw(l, [], u, .07); const t0 = l.g.querySelector('text'); if (t0) t0.remove(); continue; }
      const style = l.style || (!l.leader && !l.bend && LK[theme].link) || 'curve';
      const direct = ['straight', 'elbow', 'bar', 'bold', 'compare'].includes(style) || l.bend === 0;
      const r = rng(l.seed), L = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) || 1, b0 = (l.bend ? (l.bend === 1 || l.bend === true ? .5 : l.bend) : direct ? 0 : .08 + r() * .06) * (l.bend ? 1 : (r() > .5 ? 1 : -1)), mid = k => [(p1[0] + p2[0]) / 2 - (p2[1] - p1[1]) * k, (p1[1] + p2[1]) / 2 + (p2[0] - p1[0]) * k];
      // A squared route leaves both boxes along their open axis. Only use
      // it when there's a clear gutter. The bow router can still go around text.
      let corners = null;
      if (style === 'elbow' && !l.bend) {
        const dx = cb[0] - ca[0], dy = cb[1] - ca[1];
        const gapX = Math.abs(dx) - (ra.width + rb.width) / 2;
        const gapY = Math.abs(dy) - (ra.height + rb.height) / 2;
        if (Math.max(gapX, gapY) > u * 2) {
          const ix = gapX >= gapY ? 0 : 1, iy = 1 - ix;
          const a = ca.slice(), b = cb.slice();
          a[ix] += Math.sign(cb[ix] - ca[ix]) * ((ix ? ra.height : ra.width) / 2 + u * .45);
          b[ix] -= Math.sign(cb[ix] - ca[ix]) * ((ix ? rb.height : rb.width) / 2 + u * .45);
          const c = a.slice(), d = b.slice();
          c[ix] = d[ix] = (a[ix] + b[ix]) / 2;
          if (Math.abs(c[iy] - d[iy]) > .2*u) corners = [a,c,d,b];
        }
      }
      let bk = b0; if (!l.bend) { /* an arrow drawn straight through a third thing is worse than a longer one that goes round it: try wider bows either side and take the first that is clear */ const obs = []; for (const k in s.things) { const t = s.things[k]; if (k === 'board' || !t.el || t.el === A || t.el === Z || t.el.contains(A) || t.el.contains(Z) || t.x === undefined) continue; const q = t.el.getBoundingClientRect(); if (q.width) obs.push([q.left - host.left, q.top - host.top, q.right - host.left, q.bottom - host.top]); }
        for (const E of [A, Z]) { const sg = E.ownerSVGElement; if (!sg) continue; for (const t of sg.querySelectorAll('text')) { if (E.contains(t) || t.closest('.gone, .base')) continue; const q = t.getBoundingClientRect(); if (q.width) obs.push([q.left - host.left, q.top - host.top, q.right - host.left, q.bottom - host.top]); } }   /* an arrow into a named part of a picture keeps off the picture's other words on its way in */
        if (corners && corners.slice(1).some((b, i) => {
          const a = corners[i];
          return obs.some(([x,y,X,Y]) => Math.max(a[0],b[0]) > x && Math.min(a[0],b[0]) < X &&
            Math.max(a[1],b[1]) > y && Math.min(a[1],b[1]) < Y);
        })) corners = null;
        const hits = k => { const m = mid(k); let n = 0; for (let i = 1; i < 12; i++) { const f = i / 12, x = (1 - f) * (1 - f) * p1[0] + 2 * f * (1 - f) * (2 * m[0] - (p1[0] + p2[0]) / 2) + f * f * p2[0], y = (1 - f) * (1 - f) * p1[1] + 2 * f * (1 - f) * (2 * m[1] - (p1[1] + p2[1]) / 2) + f * f * p2[1]; if (x < 0 || y < 0 || x > host.width || y > host.height) { n += 2; continue; } for (const q of obs) if (x > q[0] && x < q[2] && y > q[1] && y < q[3]) { n++; break; } } return n; };
        let best = hits(b0); if (best) for (const k of [-b0, .2, -.2, .32, -.32]) { const h = hits(k) + Math.abs(k) * 3; if (h < best - .5) { best = h; bk = k; } } }
      const point = p => f1(p[0]) + ' ' + f1(p[1]);
      const bend = bk * L, [mx,my] = corners ? [0,1].map(i => (corners[1][i] + corners[2][i]) / 2) : mid(bk);
      const end = corners ? corners[3] : p2, prev = corners ? corners[2] : [mx,my];
      const ds = [corners ? 'M' + corners.map(point).join('L') :
        bk ? smooth([p1, [mx, my], p2]) : 'M' + point(p1) + 'L' + point(p2)];
      if (!l.leader) {
        if (style === 'compare') ds.push(...whead(mx, my, p1[0], p1[1], r, u*.34));
        if (style === 'bar') {
          const a = Math.atan2(end[1]-prev[1], end[0]-prev[0]), x = Math.sin(a)*u*.29, y = Math.cos(a)*u*.29;
          ds.push('M' + point([end[0]-x,end[1]+y]) + 'L' + point([end[0]+x,end[1]-y]));
        } else ds.push(...whead(...prev, end[0], end[1], r, u * (style === 'bold' ? .55 : .34)));
      }
      l.dots = style === 'trail' || style === 'compare';
      redraw(l, ds, u, l.leader ? .03 : style === 'bold' ? .19 : style === 'trail' ? .095 : .07, l.leader ? .5 : undefined);
      if (l.label) { let t = l.g.querySelector('text'); if (!t) { t = sv('text', { class: 'lbl', 'text-anchor': 'middle' }, l.g); const said = l.label.trim(), wide = Math.max(14, Math.ceil(said.length / Math.ceil(said.length / 28)) + 4); let line = '';   /* long words on an arrow take as many even lines as they need */ for (const w of said.split(/\s+/)) { if (line && line.length + w.length >= wide) { sv('tspan', {}, t).textContent = line; line = ''; } line += (line ? ' ' : '') + w; } sv('tspan', {}, t).textContent = line; } const rows = [...t.children], sg = bend < 0 ? -1 : 1, nx = -(p2[1] - p1[1]) / L * sg, ny = (p2[0] - p1[0]) / L * sg; t.setAttribute('text-anchor', nx > .35 ? 'start' : nx < -.35 ? 'end' : 'middle'); t.setAttribute('y', f1(my + ny * u * (1.05 + (rows.length - 1) * .55) + u * (.32 - (rows.length - 1) * .55))); rows.forEach((r, i) => { r.setAttribute('x', f1(mx + nx * u * .7)); r.setAttribute('dy', i ? f1(u * 1.1) : 0); }); t.setAttribute('font-size', f1(u * .95));   /* a label on an arrow is read from the back of a room and on a printed page: near the size of the writing beside it, not a footnote */ t.setAttribute('fill', col(l.color)); }
    }
  }
  function redraw(m, ds, u, wk, op) { const keep = m.g.querySelector('text'); while (m.g.firstChild) m.g.removeChild(m.g.firstChild); const was = quick, hand = m.fresh && HANDMK.includes(m.how); if (!m.fresh || hand) quick = true; const rs = ds.map((d,i) => stroke(m.g, d, m.how === 'highlight' || m.how === 'scribble' ? marker(m.color) : col(m.color), u * wk, { dash: m.dots && !i ? u*.08 + ' ' + u*.19 : null, speed: 1.6, opacity: op, noglow: m.how === 'highlight' || m.how === 'scribble' })); quick = was;
    if (hand) { let t = 0; for (const r0 of rs) { const D = clamp(r0.len / u * 55, 260, 1100); for (const q of r0.paths) { q.style.strokeDasharray = r0.len + ' ' + r0.len; q.style.strokeDashoffset = r0.len; q.style.animation = 'drawin ' + Math.round(D) + 'ms ' + Math.round(t) + 'ms cubic-bezier(.35,.05,.45,1) forwards'; } t += D * .8; } }   /* a mark is drawn on as a hand draws it: you see the marker go down, pass after pass, rather than the mark appearing whole */
    m.fresh = false; if (keep) m.g.appendChild(keep); }
  const HANDMK = ['highlight', 'scribble', 'ring', 'underline', 'double', 'bracket', 'box', 'star', 'check', 'cross', 'strike', 'arrow'];

  // ---------- after a change: what follows a drawing is set straight, and the board says what it sees
  let fitT = 0;
  function changed() { clearTimeout(fitT); fitT = setTimeout(fit, quick ? 0 : 60); }
  function fit() {
    const s = B.slides[B.cur]; if (!s) return; labFollow(s); offView(s); keepClear(s); const v = survey(s); smallIn(s, v.notes); for (const k in s.things) { const th = s.things[k]; if (th.svg && th.svg._stuck && th.svg._stuck.length) { const m = th.svg._stuck.splice(0); (s.kcSaid = s.kcSaid || []).push(...Array.from(new Set(m)).slice(0, 3)); } } if (s.kcSaid) { v.notes = s.kcSaid.splice(0).slice(-3).concat(v.notes); } s.used = v.used; if (B.onChange) B.onChange({ used: v.used, wins: v.wins, boxes: v.boxes, free: v.free, notes: v.notes, where: v.where, off: v.off, wide: v.wide, seen: v.seen });
  }
  window.addEventListener('resize', changed);

  // ---------- operations
  function comeBack(i) {   /* an earlier board returns as the room last saw it; what changes on it is played a breath later, where it can be seen */
    settleBack(); const back = !quick && i !== B.cur; showSlide(i, true); if (back) { B.backQ = []; B.backT = setTimeout(settleBack, 1100); } }
  function settleBack() { const q = B.backQ; clearTimeout(B.backT); B.backQ = null; for (const [op, by] of q || []) apply(op, by); }
  /* The browser sets a new look a frame after the dissolve begins. What arrives in between waits for it, so that a first picture sent with its look is drawn in that look's ink. */
  function turning(set) {
    if (B.turn) B.turn.now();
    const turn = { ops: [], now() { if (B.turn !== turn) return; clearTimeout(turn.late); set(); B.turn = null; for (const [op, by] of turn.ops) apply(op, by); } };
    B.turn = turn; turn.late = setTimeout(turn.now, 600);
    return turn.now;
  }
  function apply(op, by) {
    if (!op || typeof op !== 'object') return; if (B.turn) { if (quick || op.op === 'look') B.turn.now(); else { B.turn.ops.push([op, by]); return; } } if (B.backQ) { if (['show', 'slide', 'look'].includes(op.op) || quick) settleBack(); else if (!op.aside) { B.backQ.push([op, by]); return; } } B.by = by || op.by || ''; B.fast = !!op.fast || (op.op === 'mark' && op.fast !== false);   /* a mark is a gesture at the moment: it never waits behind the pen */ const s = op.op === 'slide' || op.op === 'look' ? null : curS(); if (B.view !== B.cur && op.op !== 'show') showSlide(B.cur, true);
    B.paceOp = op.pace === 'slow' ? 2.2 : op.pace === 'quick' ? .5 : 1; if (op.sfx && B.sound && !quick) sfx(op.sfx);
    try {
      switch (op.op) {
        case 'slide': slideNew(op); break;
        case 'title': s.tTok = (s.tTok | 0) + 1; if (s.head) { s.head.style.transition = 'none'; s.head.style.transform = ''; s.head.style.opacity = ''; } titleSet(s, op.text, op.color); if (s.title) { const go = () => makeWay(s); if (quick) go(); else setTimeout(go, 80); } break;
        case 'add': if (['stamp', 'fade', 'develop', 'grow', 'stick'].includes(op.enter) && !quick && s) { /* not everything is written out: a thing can be set down whole, like a stamp or a card, or come up softly */ const had = new Set(Object.keys(s.things)); quick = true; try { add(op); } finally { quick = false; } for (const k in s.things) if (!had.has(k) && s.things[k].el) s.things[k].el.classList.add('enter-' + op.enter); } else add(op); break;
        case 'ask': case 'hold': break;   /* two hands once asked for pictures and kept room for them: the oldest recorded talks still carry these */
        case 'edit': if (!s.things[op.id] && find(s, op.id)) partEdit(s, op); else edit(op); break;
        case 'fill': add(op); break;
        case 'draw': {
          if (op.motion && !op.shapes && !op.svg && !op.animate) { motion(s, op); break; }
          const th = s.things[op.id || op.in] || (!(op.id || op.in) || (op.id || op.in) === 'board' ? inkOf(s) : null); if (th && th.kind === 'sketch' && th.id === 'board' && Array.isArray(op.shapes)) { for (const sh of op.shapes.slice(0, 40)) fill(s, th, { shapes: [sh && typeof sh === 'object' ? standClear(s, sh) : sh] }, false); } else if (th && th.kind === 'sketch') fill(s, th, { shapes: op.shapes }, false); else if (th && th.kind === 'art' && op.svg) artDraw(th, op); else if (th && th.kind === 'art' && op.animate) artAnimate(th, op, quick ? 0 : Math.max(0, B.penAt - now()));
          if (op.motion) motion(s, op);   // newly drawn parts now exist and the pen clock includes their strokes
          changed(); break; }
        case 'erase': for (const id of (op.id ? [op.id] : (Array.isArray(op.ids) ? op.ids : []))) erase(str(id, 50)); break;
        case 'mark': { if (Array.isArray(op.on)) { if (op.on.some(id => find(s, id))) markAdd(s, Object.assign({}, op, { on: op.on.filter(id => find(s, id)).map(String) })); break; } let o2 = op; const tg = s.things[str(op.on, 24)]; if (tg && Array.isArray(op.at) && op.at.length >= 2 && (tg.kind === 'image' || tg.svg)) { const nm = 'at' + (++B.nAuto); spotsSet(tg, { [nm]: [op.at[0], op.at[1], op.r !== undefined ? op.r : op.at[2] !== undefined ? op.at[2] : .03] }); o2 = Object.assign({}, op, { on: tg.id + '.' + nm, tmpOf: tg, tmpNm: nm }); } if (find(s, o2.on)) markAdd(s, o2); break; }   /* "at": [x, y] in fractions of the picture or drawing, from its top left: a ring on a place nobody named */
        case 'fade': { const dur = clamp(num(op.dur, .6), .1, 4), to = clamp(num(op.to, 0), 0, 1), back = num(op['for'], 0); for (const id of (Array.isArray(op.ids) ? op.ids : [op.id])) { const f = find(s, str(id, 50)); const e = f && (f.shape || f.el); if (!e) continue;
          clearTimeout(e._fadeBack);
          e.style.transition = 'opacity ' + dur + 's ease'; e.style.opacity = String(to);
          if (back > 0) e._fadeBack = setTimeout(() => { e.style.opacity = ''; }, back * 1000); } break; }
        case 'calm': { const f = find(s, op.id); const e = f && (f.shape || f.el); if (e) calmIn(e, !!op.soft); break; }
        case 'unmark': for (const m of s.marks.filter(q => q.on === op.on && !q.auto && (!op.how || q.how === op.how))) { releaseSpot(m); m.g.classList.add('gone'); setTimeout(() => m.g.remove(), 400); if (m.how === 'strike' && s.things[m.on]) s.things[m.on].el.classList.remove('struck'); } s.marks = s.marks.filter(q => !(q.on === op.on && !q.auto && (!op.how || q.how === op.how))); break;
        case 'link': if (find(s, op.from) && find(s, op.to)) linkAdd(s, op); break;
        case 'move': { const th = s.things[op.id]; if (!th && (Array.isArray(op.parts) || find(s, op.id))) { partMove(s, op); break; } if (th && th.free) { const back = th.tucked && (op.size || op.w || op.at) ? th.was || {} : null; if (back) untuck(s, th); const sc = num(op.scale, 0), o2 = back && !op.w && !op.size && !sc ? Object.assign({}, op, BLOCKS.includes(th.kind) ? { w: back.wU } : { size: back.tk }) : sc && !op.w && !op.size ? Object.assign({}, op, BLOCKS.includes(th.kind) ? { w: (th.wU || FREEW[th.kind] || 60) * sc } : { size: (th.tk || 1) * sc }) : op; if (op.turn !== undefined) th.el.style.rotate = f1(clamp(num(op.turn, 0), -180, 180)) + 'deg'; if (op.at || op.w || op.size || sc || op.turn === undefined) { if (op.at || op.w || op.size || sc) th.handT = now(); resize(s, th, o2); if (BLOCKS.includes(th.kind) && num(o2.w, 0)) shortfall(s, th, num(o2.w, 0)); } } else if (th) { place(s, th, op); changed(); } break; }
        case 'tuck': tuck(s, (op.id ? [op.id] : (Array.isArray(op.ids) ? op.ids : [])).map(v => str(v, 24)), op.to || op.at, op.drop); break;
        case 'swap': swapAny(s, op); break;
        case 'wipe': wipe(s, op); break;
        case 'camera': camera(s, op); break;
        case 'shed': if (op.in) shedIn(s, op); break;
        case 'labels': { const f = find(s, str(op.id, 40)), th = f && (f.of || s.things[str(op.id, 24)]); if (th && th.kind === 'art') { th.crowded = true; settleLabels(th, true); } changed(); break; }
        case 'view': (window.VIEWLOG = window.VIEWLOG || []).push([performance.now() / 1000, JSON.stringify(op.to || op.go || ''), by || '']); view(s, op); break;
        case 'lead': lead(s, op); break;
        case 'focus': { const id = op.id || null; s.el.classList.toggle('focus', !!id && !!s.things[id]); for (const k in s.things) s.things[k].el.classList.toggle('lit', k === id || (id && s.things[id] && s.things[id].el.contains(s.things[k].el)) || (id && s.things[k].el.contains(s.things[id] ? s.things[id].el : null))); break; }
        case 'say': case 'hush': if (B.onSay && !quick) B.onSay(op); break;
        case 'show': if (typeof op.slide === 'number') comeBack(op.slide - 1); break;
        case 'look': if (B.onLook) B.onLook(str(op.name, 16) || theme, quick ? Object.assign({}, op, { over: 0 }) : op); break;
        case 'clear': for (const k of Object.keys(s.things)) erase(k); break;
      }
      if (s && op.flip !== undefined && ['add', 'move', 'swap', 'draw'].includes(op.op) && s.things[op.id] && s.things[op.id].svg) flipSet(s.things[op.id], op.flip === 'toggle' ? !s.things[op.id].flipped : !!op.flip);   /* a drawing mirrored left to right, its words kept readable */
      if (s && (op.op === 'add' || op.op === 'edit' || op.op === 'draw' || op.op === 'swap') && s.things[op.id]) { const th = s.things[op.id]; if (op.from && op.op === 'add') baseFrom(s, th, str(op.from, 24)); if (op.spots && typeof op.spots === 'object') spotsSet(th, op.spots); }
    } catch (e) { console.error('board: could not ' + op.op, e); }
  }
  function flipSet(th, v) { if (!document.getElementById('flipcss')) { const st = document.createElement('style'); st.id = 'flipcss'; st.textContent = 'svg.flipx{scale:-1 1}svg.flipx text{transform-box:fill-box;transform-origin:center;scale:-1 1}'; document.head.appendChild(st); } th.flipped = !!v; th.svg.classList.toggle('flipx', !!v); changed(); }
  function picLay(th) { if (!th.lay) { th.lay = el('div', 'lay', th.win || th.frame); th.lay.style.cssText = 'position:absolute;inset:0;pointer-events:none;z-index:2'; } return th.lay; }   /* a photograph's own layer: places, marks and drawings laid on it, in its own coordinates, moving, growing, tucking and turning with it */
  function picWin(th, img, cr, hasRatio) { th.win = img.parentElement; th.nat = [img.naturalWidth || 1, img.naturalHeight || 1]; th.crop0 = !!cr; th.cr = cr || [0, 0, 1, 1]; if (!hasRatio) th.frame.style.aspectRatio = clamp(th.nat[0] * th.cr[2] / (th.nat[1] * th.cr[3]), .3, 4).toFixed(4); th.win.appendChild(picLay(th)); requestAnimationFrame(() => layPos(th)); }
  function picVis(th) { const cr = th.cr || [0, 0, 1, 1]; if (th.crop0 || !th.nat || !th.win) return cr; const W = th.win.offsetWidth, H = th.win.offsetHeight; if (!W || !H) return cr; const As = th.nat[0] / th.nat[1], Aw = W / H; return As > Aw ? [(1 - Aw / As) / 2, 0, Aw / As, 1] : [0, (1 - As / Aw) / 2, 1, As / Aw]; }   /* the part of the page the room can see, in fractions of the page as it was read */
  function layPos(th) { if (!th.lay) return; const R = picVis(th); for (const d of th.lay.children) { if (d._th) { ovMap(d._th); continue; } if (d.dataset.fx === undefined) continue; const fx = +d.dataset.fx, fy = +d.dataset.fy, fr = +d.dataset.fr; d.style.left = ((fx - fr - R[0]) / R[2] * 100).toFixed(3) + '%'; d.style.top = ((fy - R[1]) / R[3] * 100).toFixed(3) + '%'; d.style.width = (2 * fr / R[2] * 100).toFixed(3) + '%'; } }
  function ovMap(th) { const s = curS(), pic = s.things[th.onPic] || B.slides.map(q => q.things[th.onPic]).find(Boolean); if (!th.svg || !pic) return; if (!th.ovV) { const v = th.svg.viewBox.baseVal; th.ovV = [v.x, v.y, v.width, v.height]; } const V = th.ovV, R = picVis(pic), vb = [V[0] + R[0] * V[2], V[1] + R[1] * V[3], R[2] * V[2], R[3] * V[3]]; th.svg.setAttribute('viewBox', vb.map(f1).join(' ')); th.svg.setAttribute('preserveAspectRatio', 'none'); th.svg.style.aspectRatio = 'auto'; th.svg._vb0 = { x: vb[0], y: vb[1], w: vb[2], h: vb[3] }; }   /* the drawing's frame is the picture's: its viewBox, given in the picture's own pixels, is cut to the part of the picture in view */
  function spotsSet(th, spots) {   /* named places inside a picture or a drawing, as fractions of it ([x, y] or [x, y, r] from its top left): a ring, an arrow, a label's leader or the camera can then point into a photograph as into a drawing, and the place stays put when the picture moves, shrinks or is tucked */
    th.shapes = th.shapes || {}; for (const k of Object.keys(spots).slice(0, 24)) { const v = spots[k], nm = str(k, 24).replace(/[^\w-]/g, ''); if (!nm || !Array.isArray(v) || v.length < 2) continue; const x = clamp(num(v[0], .5), 0, 1), y = clamp(num(v[1], .5), 0, 1), r = clamp(num(v[2], .04), .01, .5); const old = th.shapes[nm]; if (old && old.classList && old.classList.contains('spot')) old.remove(); (th.spotDefs = th.spotDefs || {})[nm] = [x, y, r];
      if (th.svg) { const vb = th.svg.viewBox.baseVal, v0 = th.vb0 || { x: vb.x, y: vb.y, w: vb.width, h: vb.height }, g = sv('g', { class: 'mv spot' }, th.g || th.svg); g.dataset.aid = nm; sv('circle', { cx: f1(v0.x + x * v0.w), cy: f1(v0.y + y * v0.h), r: f1(r * v0.w), stroke: 'none', fill: 'none', opacity: 0 }, g); th.shapes[nm] = g; }
      else if (th.kind === 'image' && th.free) { const d = el('div', 'spot', picLay(th)); Object.assign(d.style, { position: 'absolute', transform: 'translateY(-50%)', aspectRatio: '1', pointerEvents: 'none' }); d.dataset.fx = x; d.dataset.fy = y; d.dataset.fr = r; d.dataset.aid = nm; th.shapes[nm] = d; layPos(th); } else { const host = th.frame || th.body || th.el; if (getComputedStyle(host).position === 'static') host.style.position = 'relative'; const d = el('div', 'spot', host); Object.assign(d.style, { position: 'absolute', left: (x - r) * 100 + '%', top: y * 100 + '%', transform: 'translateY(-50%)', width: 2 * r * 100 + '%', aspectRatio: '1', pointerEvents: 'none' }); d.dataset.aid = nm; th.shapes[nm] = d; } } }
  function baseFrom(s, th, from) {   /* a second drawing of the same place begins from the first one's landmarks: its first strokes, faint, in the same frame, so that the new view lines up with the old and its named parts can be pointed at again */
    const src = s.things[from] || B.slides.map(q => q.things[from]).find(Boolean); if (!src || !src.svg || !th.svg || !th.g) return; const vb = src.svg.viewBox.baseVal; if (!th.vb0) th.svg.setAttribute('viewBox', [vb.x, vb.y, vb.width, vb.height].map(f1).join(' '));
    const base = sv('g', { class: 'base', opacity: .38 }); th.g.insertBefore(base, th.g.firstChild); for (const c of Array.from(src.g.children)) { const ly = c._ly !== undefined ? c._ly : (c.firstElementChild && c.firstElementChild._ly); if (ly !== 0 || c.classList.contains('gone') || c.classList.contains('leader') || c.classList.contains('base')) continue; base.appendChild(c.cloneNode(true)); }   /* the base only: the first layer's strokes and named landmarks, not later overlays, marks or words */
    for (const e of Array.from(base.querySelectorAll('text, .leader'))) e.remove(); for (const g of Array.from(base.querySelectorAll('g'))) if (!g.querySelector('path, line, polyline, polygon, rect, circle, ellipse, use, image')) g.remove();
    for (const e of base.querySelectorAll('*')) { e.style.animation = ''; e.style.strokeDasharray = ''; e.style.strokeDashoffset = ''; e.style.opacity = ''; } for (const g of base.querySelectorAll('[data-aid]')) { th.shapes = th.shapes || {}; if (!th.shapes[g.dataset.aid]) th.shapes[g.dataset.aid] = g; } }
  function reset() { clearTimeout(B.backT); B.backQ = null; if (B.turn) B.turn.ops = []; B.slides.forEach(wakeSlide); B.slides.forEach(cancelDetail); document.getElementById('slides').textContent = ''; B.slides = []; B.cur = -1; B.view = -1; B.penAt = 0; }
  function setTheme(t, o) {   /* the look changes, and everything already on the board changes with it: each palette colour to its counterpart in the new one. "toward" and "mix" lean the colours part of the way to another look's, for a board that travels slowly from one manner to another */
    const prev = theme, was = NOW; theme = LOOKS.includes(t) ? t : 'night'; CYCLE = LK[theme].cycle; B.hand = o && ['live', 'pen', 'quick'].includes(o.hand) ? (o.hand === 'quick' ? '' : o.hand) : (o && o.toward && prev === theme ? B.hand : LK[theme].hand || ''); B.point = !!(o && o.point === true); document.body.classList.toggle('live', !!B.hand); for (const k of LOOKS) document.body.classList.toggle(k, theme === k);
    const to = o && LOOKS.includes(o.toward) && o.toward !== theme ? o.toward : null, mix = to ? clamp(num(o.mix, .3), 0, 1) : 0; B.lean = mix ? { toward: to, mix, hold: !DARK[theme] !== !DARK[to] } : null;
    if (mix) { NOW = {}; for (const k in PAL[theme]) NOW[k] = lean(PAL[theme][k], PAL[to][k] || PAL[theme][k], mix, B.lean.hold); } else NOW = PAL[theme]; if (prev === theme && was === NOW) return;
    const map = {}; for (const k in was) if (was[k].toLowerCase() !== NOW[k].toLowerCase()) map[was[k].toLowerCase()] = NOW[k]; const host = document.getElementById('slides'); if (!host) return;
    for (const e of host.querySelectorAll('[stroke], [fill]')) for (const a of ['stroke', 'fill']) { const v = e.getAttribute(a); if (v && map[v.toLowerCase()]) e.setAttribute(a, map[v.toLowerCase()]); }
    for (const e of host.querySelectorAll('svg.art text.lbl[font-size][paint-order]')) labelEdge(e);
    for (const e of host.querySelectorAll('[style*="--c"]')) { const v = e.style.getPropertyValue('--c').trim().toLowerCase(); if (map[v]) e.style.setProperty('--c', map[v]); }
    for (const e of host.querySelectorAll('g[filter]')) e.setAttribute('filter', 'url(#' + handF(((e.ownerSVGElement || {}).viewBox || { baseVal: {} }).baseVal.width) + ')'); CYCLE = LK[theme].cycle; { const q0 = quick; quick = true; for (const sl of B.slides) if (sl.title) titleSet(sl, sl.title); quick = q0; }
    for (const sl of B.slides) { for (const m of sl.marks.concat(sl.links)) m.sig = ''; } }
  requestAnimationFrame(layout);
  // getAnimations({subtree:true}) can walk the document's animation
  // list once per object. Retire a past slide once, then revisit it only
  // when the drawing changes or it becomes current again.
  const rested = new WeakMap();
  function wakeSlide(sl) {
    const observer = rested.get(sl);
    if (observer) { observer.disconnect(); rested.delete(sl); }
  }
  function rest() {
    const t = now();
    for (const sl of B.slides) {
      const gone = sl.marks.filter(m => m.until && t > m.until);
      for (const m of gone) {
        m.g.classList.add('gone');
        const g = m.g;
        setTimeout(() => g.remove(), 1400);
        releaseSpot(m);
      }
      if (gone.length) sl.marks = sl.marks.filter(m => !gone.includes(m));
      const past = sl !== B.slides[B.cur];
      if (past && rested.has(sl)) continue;
      for (const k in sl.things) {
        const th = sl.things[k];
        if ((!past && !th.tucked) || !th.el?.isConnected) continue;
        for (const an of th.el.getAnimations({subtree:true})) {
          const tm = an.effect?.getTiming();
          if (tm?.iterations === Infinity && !an.effect.target?.closest?.('.scrib')) {
            try { an.effect.updateTiming({iterations:Math.floor(an.effect.getComputedTiming().currentIteration || 0) + 1}); } catch (_) {}
          }
        }
        for (const am of th.el.querySelectorAll('animateMotion[repeatCount="indefinite"]')) {
          const b = am.parentNode; am.remove();
          if (b?.style) { b.style.transition = 'opacity .6s'; b.style.opacity = 0; }
        }
      }
      if (past) {
        const observer = new MutationObserver(() => wakeSlide(sl));
        observer.observe(sl.el, {subtree:true, childList:true, attributes:true, attributeFilter:['class','style','repeatCount']});
        rested.set(sl, observer);
      }
    }
  }
  function calmIn(e, soft) {   /* a motion that keeps going is stilled at the end of its round, or ("soft") kept but made quiet: half the swing, half the speed */
    const half = v => v.replace(/(scale[XY]?)\(([^)]*)\)/g, (m, f, a) => f + '(' + a.split(',').map(x => (1 + (parseFloat(x) - 1) / 2).toFixed(3)).join(',') + ')').replace(/(rotate|skew[XY]?)\((-?[\d.]+)deg\)/g, (m, f, a) => f + '(' + (parseFloat(a) / 2).toFixed(2) + 'deg)').replace(/translate\(([^)]*)\)/g, (m, a) => 'translate(' + a.split(',').map(x => (parseFloat(x) / 2).toFixed(2) + 'px').join(',') + ')');
    for (const an of e.getAnimations({ subtree: true })) { const tm = an.effect && an.effect.getTiming(); if (!tm || tm.iterations !== Infinity) continue; try { if (soft) { if (an.effect.getKeyframes) an.effect.setKeyframes(an.effect.getKeyframes().map(k => Object.assign({}, k, k.transform ? { transform: half(k.transform) } : {}))); an.updatePlaybackRate((an.playbackRate || 1) * .5); } else an.effect.updateTiming({ iterations: Math.floor(an.effect.getComputedTiming().currentIteration || 0) + 1 }); } catch (er) {} }
    for (const am of e.querySelectorAll('animateMotion[repeatCount="indefinite"]')) { if (soft) { am.setAttribute('dur', (parseFloat(am.getAttribute('dur')) * 2 || 4).toFixed(2) + 's'); continue; } const b = am.parentNode; am.remove(); if (b && b.style) { b.style.transition = 'opacity .6s'; b.style.opacity = 0; } } }
  setInterval(rest, 500);
  setInterval(() => { const s = B.slides[B.cur]; if (!s || now() < B.penAt || document.hidden) return; B.kcMoved = false; try { keepClear(s); } catch (e) {} if (B.kcMoved) changed(); }, 1000);   /* the rule is kept as things finish growing too, not only when an op arrives: a drawing that grew after its last send, a picture that loaded late */
  /* small sounds, made on the spot, silent unless the speaker has turned sound on (m): a step of the board may carry "sfx" */
  let AC = null; const SFX = { tick: [['n', 6000, 6000, .03, .5]], pop: [['s', 420, 140, .09, 1]], thud: [['s', 120, 48, .2, 1.2]], ding: [['s', 1320, 1320, .7, .6], ['s', 1980, 1980, .5, .3]], chime: [['s', 784, 784, .5, .5], ['s', 988, 988, .5, .5, .12], ['s', 1175, 1175, .8, .5, .24]], whoosh: [['n', 300, 2400, .38, .7]], scratch: [['n', 2600, 3200, .28, .35]], rise: [['s', 300, 900, .32, .7]], fall: [['s', 900, 280, .36, .7]], rimshot: [['s', 150, 90, .12, 1.1], ['s', 150, 90, .12, 1.1, .16], ['n', 7000, 5000, .5, .5, .34]], tada: [['s', 523, 523, .16, .6], ['s', 659, 659, .16, .6, .14], ['s', 784, 784, .7, .6, .28], ['s', 1047, 1047, .7, .45, .28]], blip: [['s', 880, 1320, .07, .6]] };
  function sfx(name) { const d = SFX[String(name)]; if (!d) return; try { AC = AC || new (window.AudioContext || window.webkitAudioContext)(); if (AC.state === 'suspended') AC.resume(); for (const [k, f0, f1, dur, vol, at] of d) { const t = AC.currentTime + (at || 0), g = AC.createGain(); g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.09 * vol, t + .012); g.gain.exponentialRampToValueAtTime(.0001, t + dur); g.connect(AC.destination); if (k === 's') { const o = AC.createOscillator(); o.type = 'sine'; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur); o.connect(g); o.start(t); o.stop(t + dur + .05); } else { const n = Math.ceil(AC.sampleRate * dur), bf = AC.createBuffer(1, n, AC.sampleRate), ch = bf.getChannelData(0); for (let i = 0; i < n; i++) ch[i] = Math.random() * 2 - 1; const src = AC.createBufferSource(), fl = AC.createBiquadFilter(); src.buffer = bf; fl.type = 'bandpass'; fl.Q.value = 1.2; fl.frequency.setValueAtTime(f0, t); fl.frequency.exponentialRampToValueAtTime(f1, t + dur); src.connect(fl); fl.connect(g); src.start(t); } } } catch (e) {} }
  window.BOARD = { apply, turning, reset, setTheme, lean, clashes, crossings: sl => crossedWords(sl || B.slides[B.cur]), sound: on => { B.sound = !!on; if (on) sfx('blip'); }, small: () => { /* writing too small to read from the back of a room: under 2.2% of the board's height (about 24 px on a 1080 screen). Things on the shelf are meant to be small and are not counted */ const sl = B.slides[B.cur], out = []; if (!sl) return out; const H = sl.el.querySelector('.canvas').getBoundingClientRect().height || 1; for (const e of sl.el.querySelectorAll('.canvas > .thing:not(.tucked) .txt, .canvas > .thing:not(.tucked) figcaption, .canvas > .thing:not(.tucked) svg text')) { const t = (e.textContent || '').trim(), r = e.getBoundingClientRect(), sr = sl.el.getBoundingClientRect(); if (!t || r.right < sr.left || r.left > sr.right || r.bottom < sr.top || r.top > sr.bottom || e.closest('.gone') || (e.classList.contains('txt') && e.querySelector('.txt'))) continue; const px = e instanceof SVGElement ? e.getBoundingClientRect().height / 1.25 : parseFloat(getComputedStyle(e).fontSize); if (px && px / H < .022) out.push({ text: t.slice(0, 24), pct: Math.round(px / H * 1000) / 10 }); } return out; }, place: boxes => { const s = B.slides[B.cur]; if (!s) return; for (const k in boxes) { const th = s.things[k], b = boxes[k]; if (!th || !th.free || !Array.isArray(b)) continue; th.x = b[0]; th.y = b[1]; th.el.style.transition = 'none'; th.el.style.left = pct(th.x, BW); th.el.style.top = pct(th.y, BH); } }, LOOKS, FONTS, look: () => theme, write, script, col, state: B, peek: d => showSlide(B.view + d, false), live: () => showSlide(B.cur, true), quickly: fn => { const was = quick; quick = true; try { fn(); } finally { quick = was; } }, fit: changed, stroke, wellipse, rng, sv };
})();
