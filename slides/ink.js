/* ink.js: the artist's materials on the Slides board. Loaded after board.js.
   A drawing (kind art) asks for a material by name in plain attributes, and this page owns every filter, gradient, mask and clip behind it, so the
   hand's SVG stays inside the allow-list:  stroke="pencil" | "nib" | "brush" | "marker" | "crayon" | "chalk" | "glow" | "lit" | "deep"  (":colour" after any),
   fill="wash:teal" (the look's own wash) | "water:sky" (watercolour in any look) | "gouache:coral" (opaque) | "flat" | "tint" | "marker:gold" | "crayon:red" | "pastel:pink" | "form:sky" | "glow:gold" | "deep" | "lit",
   shade="hatch 45 | cross | stipple | soft | cast | lit | shine | grain | even | fine" (a colour may follow),
   in="spread | fade | settle | grow | pop | swing | breathe | beat",  fade="6",  pace="slow | hand | quick",  t="1.2" (seconds after the turn begins),  keep (a pencil line that should not recede),
   and a later layer can colour or ink what is already there without repeating it:  <paint on="body valve" fill="wash:coral" stroke="nib" shade="soft lit" in="beat" t="1"/>.
   Each look gives every material its own character (P below). Two hooks in board.js call INK.tag (a new tag) and INK.el (every shape as it is drawn). */
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg', PI = Math.PI;
  const sv = (tag, a, p) => { const e = document.createElementNS(NS, tag); for (const k in a || {}) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  const f2 = v => (Math.round(v * 100) / 100).toString(), clamp = (v, a, b) => Math.max(a, Math.min(b, v)), now = () => performance.now();
  const look = () => (window.BOARD && BOARD.look ? BOARD.look() : 'night');
  const DARK = { cinema: 1, pop: 1, arcade: 1, cutout: 1, reef: 1, night: 1, chalk: 1, blueprint: 1, neon: 1, kraft: 1, tablet: 1 };
  /* what each look does with each material: wash is the look's own way of laying colour in; hatch its pen for shading; pencil its construction line; deep its darkest dark; lit its highlight */
  const P = {
    porcelain: { wash: 'wc', pool: 1.18, hatch: { w: .65, gap: 3.8, op: .56 }, pencil: { c: '#39668e', op: .58, w: .76 }, deep: '#102f57', lit: '#ffffff', glow: .35 },
    cutout: { wash: 'flat', hatch: { w: 1.7, gap: 6.5, op: .78, grain: 1 }, pencil: { c: '#f1bf9c', op: .6, w: 1.15, grain: 1 }, deep: '#170c23', lit: '#fff4ce', glow: .35 },
    transit: { wash: 'flat', hatch: { w: 1.25, gap: 5, op: .82, even: 1 }, pencil: { c: '#454039', op: .64, w: .8 }, deep: '#151a1e', lit: '#fff6d7', glow: .28 },
    reef: { wash: 'light', hatch: { w: .9, gap: 4.8, op: .47 }, pencil: { c: '#adf6f1', op: .47, w: .84 }, deep: '#01182b', lit: '#edfff6', glow: .93 },
    press: { wash:'tint', hatch:{w:.66,gap:3.4,op:.84,even:1}, pencil:{c:'#3c3430',op:.77,w:.6}, deep:'#1a1515', lit:'#fff9ed', glow:.16 },
    cinema: { wash:'flat', hatch:{w:1,gap:5,op:.45}, pencil:{c:'#efdbc2',op:.54,w:.95}, deep:'#06090d', lit:'#fff1cc', glow:.58 },
    fern: { wash:'wc', pool:1.12, hatch:{w:.8,gap:4.1,op:.54}, pencil:{c:'#29533a',op:.67,w:.9}, deep:'#193b30', lit:'#ffffea', glow:.26 },
    pop: { wash:'flat', hatch:{w:2.4,gap:6.4,op:.93,even:1}, pencil:{c:'#ced4ff',op:.76,w:1.18}, deep:'#11134e', lit:'#ffffeb', glow:.15 },
    arcade: { wash:'flat', hatch:{w:1.5,gap:5.4,op:.82,even:1}, pencil:{c:'#b2adc9',op:.72,w:.85}, deep:'#090625', lit:'#fffbd3', glow:.25 },
    night: { wash: 'light', hatch: { w: 1, gap: 5.2, op: .5 }, pencil: { c: '#8fa4bd', op: .5, w: .9 }, deep: '#020409', lit: '#ffffff', glow: 1 },
    chalk: { wash: 'smudge', hatch: { w: 1.6, gap: 6.5, op: .6, grain: 1 }, pencil: { c: '#cfdcd3', op: .38, w: 1.1, grain: 1 }, deep: '#0b1b15', lit: '#ffffff', glow: .6 },
    blueprint: { wash: 'tint', hatch: { w: .75, gap: 4.6, op: .75, even: 1 }, pencil: { c: '#c6dbf6', op: .5, w: .7 }, deep: '#051634', lit: '#ffffff', glow: .7 },
    paper: { wash: 'wc', pool: 1, hatch: { w: .8, gap: 4.2, op: .62 }, pencil: { c: '#767a84', op: .55, w: .85, grain: 1 }, deep: '#241d16', lit: '#fffdf6', glow: .5 },
    whiteboard: { wash: 'marker', hatch: { w: 1.7, gap: 6.8, op: .55 }, pencil: { c: '#a9b2ba', op: .7, w: 1 }, deep: '#1b1f23', lit: '#ffffff', glow: .5 },
    neon: { wash: 'glowfill', hatch: { w: 1.1, gap: 7.5, op: .6 }, pencil: { c: '#8d7fb3', op: .45, w: .9 }, deep: '#000000', lit: '#ffffff', glow: 1.4 },
    storybook: { wash: 'wc', pool: 1.35, hatch: { w: .85, gap: 4.4, op: .62 }, pencil: { c: '#8a7558', op: .5, w: .9, grain: 1 }, deep: '#2a1b0e', lit: '#fbf3dc', glow: .5 },
    kraft: { wash: 'crayon', hatch: { w: 2.1, gap: 7.5, op: .75, grain: 1 }, pencil: { c: '#f3e3c9', op: .5, w: 1.1, grain: 1 }, deep: '#24160a', lit: '#fffdf2', glow: .6 },
    lecture: { wash: 'tint', hatch: { w: .55, gap: 3.1, op: .68 }, pencil: { c: '#9b978e', op: .55, w: .65 }, deep: '#1c1917', lit: '#ffffff', glow: .4 },
    tablet: { wash: 'hilite', hatch: { w: .85, gap: 5, op: .55 }, pencil: { c: '#70747b', op: .6, w: .85 }, deep: '#000000', lit: '#ffffff', glow: .9 },
  };
  const prof = () => P[look()] || P.night;
  const FILLM = ['wash', 'water', 'light', 'flat', 'gouache', 'marker', 'crayon', 'pastel', 'form', 'glow', 'deep', 'lit', 'tint'], STROKEM = ['fine', 'felt', 'highlighter', 'pencil', 'nib', 'brush', 'marker', 'crayon', 'chalk', 'glow', 'lit', 'deep'];
  const PALN = ['gold', 'coral', 'sky', 'mint', 'pink', 'violet', 'amber', 'white', 'red', 'blue', 'green', 'orange', 'teal', 'lime', 'grey'];
  const mat = (v, list) => { const m = String(v || '').trim().toLowerCase().match(/^([a-z]+)(?:\s*:\s*([#\w]+))?$/); return m && list.includes(m[1]) ? { m: m[1], c: m[2] || '' } : null; };
  const attr = (c, k) => { if (!c || !c.getAttribute) return null; const v = c.getAttribute(k); return v !== null ? v : c.getAttribute('data-' + k); };
  const up = (c, k) => { for (let n = c; n && n.getAttribute; n = n.parentNode) { const v = attr(n, k); if (v !== null) return v; if (n.localName === 'svg') break; } return null; };
  function colr(name, th, d) { name = String(name || '').trim().toLowerCase(); if (!name) return d; if (/^#[0-9a-f]{3}([0-9a-f]{3})?$/.test(name)) return name; if (name === 'ink' || name === 'currentcolor') return BOARD.col(th && th.color || 'white'); if (name === 'accent') return BOARD.col('gold'); if (name === 'second') return BOARD.col('sky'); if (name === 'deep') return prof().deep; if (name === 'lit') return prof().lit; if (PALN.includes(name)) return BOARD.col(name); return d; }
  const hex = c => { c = String(c || ''); if (/^#[0-9a-f]{3}$/i.test(c)) c = '#' + c[1] + c[1] + c[2] + c[2] + c[3] + c[3]; return /^#[0-9a-f]{6}$/i.test(c) ? [1, 3, 5].map(i => parseInt(c.substr(i, 2), 16)) : null; };
  const mix = (a, b, t) => { const x = hex(a), y = hex(b); if (!x || !y) return a; return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, '0')).join(''); };

  /* ---------- the page's own defs: every filter, gradient, mask and clip lives here, made on demand and kept */
  let DEFS = null, NID = 0; const CACHE = {};
  const defs = () => { if (DEFS && DEFS.isConnected) return DEFS; const s = sv('svg', { width: 0, height: 0, 'aria-hidden': 'true', id: 'ink-defs' }); s.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden'; document.body.appendChild(s); DEFS = sv('defs', {}, s); return DEFS; };
  const nid = k => 'ink' + (++NID) + k;
  /* filters work in the drawing's own units, so grain and ragged edges keep one size on screen whatever the viewBox; the region is the drawing's frame, generously, so a straight line never has an empty box */
  function filt(kind, th) { const U = th.vw / 300, vb = th.svg.viewBox.baseVal, W = vb.width || 300, H = vb.height || 200, key = kind + '|' + Math.round(U * 8) + '|' + Math.round(vb.x) + ',' + Math.round(vb.y) + ',' + Math.round(W) + ',' + Math.round(H); if (CACHE[key]) return CACHE[key];
    const id = nid('f'), F = sv('filter', { id, filterUnits: 'userSpaceOnUse', x: f2(vb.x - W * .6), y: f2(vb.y - H * .6), width: f2(W * 2.2), height: f2(H * 2.2), 'color-interpolation-filters': 'sRGB' }, defs());
    const turb = (bf, oct, seed, res) => sv('feTurbulence', { type: 'fractalNoise', baseFrequency: bf, numOctaves: oct, seed, result: res }, F);
    const disp = (sc, inn, res) => sv('feDisplacementMap', { in: inn || 'SourceGraphic', in2: 'n', scale: f2(sc * U), xChannelSelector: 'R', yChannelSelector: 'G', result: res || 'd' }, F);
    const grain = (bf, a, b, inn) => { turb(bf, 2, 9, 'g'); sv('feColorMatrix', { in: 'g', type: 'matrix', values: '0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  ' + a + ' 0 0 0 ' + b, result: 'ga' }, F); sv('feComposite', { in: inn || 'd', in2: 'ga', operator: 'in', result: 'gr' }, F); };
    const blur = (s, inn) => sv('feGaussianBlur', { in: inn || 'd', stdDeviation: f2(s * U) }, F);
    const lo = f2(.03 / U), q = v => f2(v / U);
    if (kind === 'wc') { turb(lo, 3, 5, 'n'); disp(6); grain(q(.11), .72, .68); }
    else if (kind === 'pool') { turb(lo, 3, 5, 'n'); disp(6); blur(1.1); }
    else if (kind === 'lightwash') { turb(lo, 3, 5, 'n'); disp(4); blur(.6); }
    else if (kind === 'edgeglow') { turb(lo, 3, 5, 'n'); disp(4); blur(2.2); }
    else if (kind === 'smudge') { turb(lo, 3, 5, 'n'); disp(4); grain(q(.03) + ' ' + q(.55), 2.7, -.62); blur(.35, 'gr'); }
    else if (kind === 'crayon') { turb(lo, 2, 5, 'n'); disp(2.5); grain(q(.22) + ' ' + q(.95), 2.6, -.45); }
    else if (kind === 'pastel') { turb(lo, 2, 5, 'n'); disp(2); grain(q(.8), 2.3, -.3); blur(.3, 'gr'); }
    else if (kind === 'gouache') { turb(lo, 2, 5, 'n'); disp(1.6); grain(q(.6), .5, .78); }
    else if (kind === 'graphite') { turb(q(.09), 2, 3, 'n'); disp(.7); grain(q(1.3), 2.6, -.4); }
    else if (kind === 'crayline') { turb(q(.09), 2, 3, 'n'); disp(1); grain(q(.12) + ' ' + q(1.4), 3, -.7); }
    else if (kind === 'blur') { sv('feGaussianBlur', { in: 'SourceGraphic', stdDeviation: f2(2.8 * U) }, F); }
    else if (kind === 'blurs') { sv('feGaussianBlur', { in: 'SourceGraphic', stdDeviation: f2(1.4 * U) }, F); }
    return (CACHE[key] = 'url(#' + id + ')'); }
  /* a mask that fades a thing across its own box: from (x1,y1) to (x2,y2) in fractions, opacity a to b */
  function gmask(x1, y1, x2, y2, a, b, mid) { const key = ['gm', x1, y1, x2, y2, a, b, mid].join(','); if (CACHE[key]) return CACHE[key]; const g = sv('linearGradient', { id: nid('g'), x1, y1, x2, y2 }, defs()); sv('stop', { offset: 0, 'stop-color': '#fff', 'stop-opacity': a }, g); if (mid) sv('stop', { offset: mid[0], 'stop-color': '#fff', 'stop-opacity': mid[1] }, g); sv('stop', { offset: 1, 'stop-color': '#fff', 'stop-opacity': b }, g);
    const id = nid('m'), m = sv('mask', { id, maskContentUnits: 'objectBoundingBox', x: -.3, y: -.3, width: 1.6, height: 1.6 }, defs()); sv('rect', { x: -.3, y: -.3, width: 1.6, height: 1.6, fill: 'url(#' + g.id + ')' }, m); return (CACHE[key] = 'url(#' + id + ')'); }
  function grad(kind, stops, o) { const key = kind + JSON.stringify(stops) + JSON.stringify(o || {}); if (CACHE[key]) return CACHE[key]; const g = sv(kind, Object.assign({ id: nid('g') }, o || {}), defs()); for (const s of stops) sv('stop', { offset: s[0], 'stop-color': s[1], 'stop-opacity': s[2] === undefined ? 1 : s[2] }, g); return (CACHE[key] = 'url(#' + g.id + ')'); }
  function clipOf(e) { if (e._inkClip && e._inkClip.isConnected) return 'url(#' + e._inkClip.id + ')'; const cp = sv('clipPath', { id: nid('c') }, defs()), k = bare(e); k.removeAttribute('transform'); cp.appendChild(k); e._inkClip = cp; return 'url(#' + cp.id + ')'; }

  /* ---------- geometry */
  const GEO = 'path,line,polyline,polygon,rect,circle,ellipse';
  function bare(e) { const k = e.cloneNode(false); for (const a of Array.from(k.attributes)) if (!/^(d|x|y|x1|y1|x2|y2|cx|cy|r|rx|ry|points|width|height|transform)$/.test(a.name)) k.removeAttribute(a.name); return k; }
  function closed(e) { const n = e.localName; if (/^(rect|circle|ellipse|polygon)$/.test(n)) return true; if (n === 'line' || n === 'polyline') return false; const d = e.getAttribute('d') || ''; if (/z\s*$/i.test(d)) return true; try { const L = e.getTotalLength(), a = e.getPointAtLength(0), b = e.getPointAtLength(L); return Math.hypot(a.x - b.x, a.y - b.y) < Math.max(2, L * .04); } catch (er) { return false; } }
  const bbox = e => { try { const b = e.getBBox(); return b.width || b.height ? b : null; } catch (er) { return null; } };
  const strokeOf = (e, th) => { if (e.classList.contains('ink-pencil')) return BOARD.col(th.color || 'white'); const s = e.getAttribute('stroke'); return s && s !== 'none' && !/^var/.test(s) ? s : BOARD.col(th.color || 'white'); };

  /* ---------- timing: what the pen is doing. The board times an outline; colour comes after its line, shade after its colour */
  function timing(e, quick) { if (quick) return { d: 0, dur: 0 }; const ms = v => { v = String(v || '').split(',')[0].trim(); return v.endsWith('ms') ? parseFloat(v) : v.endsWith('s') ? parseFloat(v) * 1000 : 0; }; return { d: ms(e.style.animationDelay) || 0, dur: ms(e.style.animationDuration) || 0 }; }
  const PEN0 = { penAt: 0 }, pen = () => (window.BOARD && BOARD._B ? BOARD._B() : PEN0);   /* the board's own pen clock when it shares it, else one of ours */
  function penTake(ms) { const B = pen(), t = now(); let lag = Math.max(0, B.penAt - t); if (lag > 1600) lag = 1600; B.penAt = t + lag + ms; return lag; }
  const anim = (el, kf, o) => { try { return el.animate(kf, Object.assign({ fill: 'both' }, o)); } catch (er) { return null; } };
  const after = (ms, fn) => setTimeout(fn, Math.max(0, ms));

  /* ---------- where a made thing goes: under its line, in a fixed order (cast shadow, colour, grain, shadow, hatching, lit edge, shine, the line, ink over it) */
  const RANK = { cast: 0, fill: 1, grain: 2, soft: 3, hatch: 4, lit: 5, shine: 6, line: 7, ink: 8 };
  function put(r, el, rank) { const e = r.e, par = e.parentNode; if (!par) return el; el._inkRank = RANK[rank]; el._inkOf = e; el.classList.add('ink-m'); if (e._t !== undefined) { el._t = e._t; el._ly = e._ly; } let ref = null; if (RANK[rank] < RANK.line) { ref = e; for (const s of Array.from(par.children)) if (s._inkOf === e && s._inkRank > RANK[rank]) { ref = s; break; } } else { ref = e.nextSibling; while (ref && ref._inkOf === e && ref._inkRank <= RANK[rank]) ref = ref.nextSibling; } par.insertBefore(el, ref); r.made.push(el); return el; }

  /* ---------- colour laid in */
  const SOLID = ['gouache', 'flat', 'form', 'deep', 'lit'];
  const thin = r => { const own = r.c && r.c.getAttribute ? parseFloat(r.c.getAttribute('fill-opacity')) : NaN, o = isFinite(own) ? own : r.e._fo; return isFinite(o) ? clamp(o, 0, 1) : 1; };
  /* ink darkens paper, and sits on top of paint: a gold line over a solid dark shape multiplied into it and came out brown */
  const onPaint = r => { const a = r.e.getBoundingClientRect(), x = a.left + a.width / 2, y = a.top + a.height / 2; return RECS.some(q => q !== r && q.th === r.th && q.fill && SOLID.includes(q.fill.m) && q.e.isConnected && (q.e.compareDocumentPosition(r.e) & 4) && thin(q) > .4 && (b => x > b.left && x < b.right && y > b.top && y < b.bottom)(q.e.getBoundingClientRect())); };
  function fillMat(r, at, quick) { const e = r.e, th = r.th, p = prof(), U = th.vw / 300, L = look(), m = r.fill.m, col = colr(r.fill.c, th, r.fill.c ? null : strokeOf(e, th)) || strokeOf(e, th);
    let kind = m === 'wash' ? p.wash : m === 'water' ? (DARK[L] ? p.wash : 'wc') :   /* watercolour needs a pale ground: on a dark surface it would only darken, so there it is the look's own way of laying colour */
      m === 'gouache' ? 'flat' : m === 'glow' ? 'glowfill' : m; const wrap = sv('g', {}), body = bare(e); body.setAttribute('stroke', 'none'); wrap.appendChild(body); let edge = null, reveal = r.inn === 'fade' ? 'fade' : 'spread';
    const light = !DARK[L];
    if (kind === 'wc') { body.setAttribute('fill', col); body.setAttribute('fill-opacity', L === 'storybook' ? .5 : .42); body.setAttribute('filter', filt('wc', th)); body.style.mixBlendMode = 'multiply'; edge = bare(e); edge.setAttribute('fill', 'none'); edge.setAttribute('stroke', mix(col, p.deep, .18)); edge.setAttribute('stroke-width', f2(2.3 * U * (p.pool || 1))); edge.setAttribute('stroke-opacity', .5); edge.setAttribute('filter', filt('pool', th)); edge.style.mixBlendMode = 'multiply'; }
    else if (kind === 'light') { body.setAttribute('fill', col); body.setAttribute('fill-opacity', .3); body.setAttribute('filter', filt('lightwash', th)); edge = bare(e); edge.setAttribute('fill', 'none'); edge.setAttribute('stroke', col); edge.setAttribute('stroke-width', f2(4 * U)); edge.setAttribute('stroke-opacity', .65); edge.setAttribute('filter', filt('edgeglow', th)); }
    else if (kind === 'smudge') { body.setAttribute('fill', col); body.setAttribute('fill-opacity', .62); body.setAttribute('filter', filt('smudge', th)); }
    else if (kind === 'crayon') { body.setAttribute('fill', col); body.setAttribute('fill-opacity', .9); body.setAttribute('filter', filt('crayon', th)); if (light) body.style.mixBlendMode = 'multiply'; reveal = r.inn || 'wipe'; }
    else if (kind === 'pastel') { body.setAttribute('fill', col); body.setAttribute('fill-opacity', .72); body.setAttribute('filter', filt('pastel', th)); }
    else if (kind === 'tint') { body.setAttribute('fill', col); body.setAttribute('fill-opacity', L === 'blueprint' ? .17 : .24); }
    else if (kind === 'hilite') { body.setAttribute('fill', col); body.setAttribute('fill-opacity', .38); }
    else if (kind === 'glowfill') { body.setAttribute('fill', grad('radialGradient', [[0, col, .55], [.7, col, .22], [1, col, .1]])); edge = bare(e); edge.setAttribute('fill', 'none'); edge.setAttribute('stroke', col); edge.setAttribute('stroke-width', f2(5 * U)); edge.setAttribute('stroke-opacity', .45); edge.setAttribute('filter', filt('edgeglow', th)); }
    else if (kind === 'flat') { body.setAttribute('fill', col); body.setAttribute('fill-opacity', .94); body.setAttribute('filter', filt('gouache', th)); reveal = r.inn || 'fade'; }
    else if (kind === 'deep') { body.setAttribute('fill', p.deep); body.setAttribute('fill-opacity', .93); if (light) body.setAttribute('filter', filt('gouache', th)); reveal = r.inn || 'fade'; }
    else if (kind === 'lit') { body.setAttribute('fill', p.lit); body.setAttribute('fill-opacity', .9); if (light) body.setAttribute('filter', filt('gouache', th)); reveal = r.inn || 'fade'; }
    else if (kind === 'form') { const b = bbox(e) || { width: 1, height: 1 }, a = b.width / Math.max(1e-6, b.height), lt = mix(col, p.lit, .5), dk = mix(col, p.deep, .55);
      body.setAttribute('fill', a > 2.4 ? grad('linearGradient', [[0, mix(col, p.deep, .3)], [.28, lt], [.5, col], [1, dk]], { x1: 0, y1: 0, x2: 0, y2: 1 }) : a < 1 / 2.4 ? grad('linearGradient', [[0, mix(col, p.deep, .3)], [.28, lt], [.5, col], [1, dk]], { x1: 0, y1: 0, x2: 1, y2: 0 }) : grad('radialGradient', [[0, lt], [.5, col], [1, dk]], { cx: .5, cy: .5, r: .7, fx: .34, fy: .3 }));
      body.setAttribute('fill-opacity', .96); if (light) body.setAttribute('filter', filt('gouache', th)); reveal = r.inn || 'fade'; }
    else if (kind === 'marker') { wrap.removeChild(body); const b = bbox(e); if (!b) return; const g = sv('g', { 'clip-path': clipOf(e) }, wrap), gap = 6 * U, ds = hatchD(b, 32, gap, r.seed, .025, gap, true); const pas = []; for (const d of ds) { if (!d) continue; const pa = sv('path', { d, fill: 'none', stroke: col, 'stroke-width': f2(gap * 1.25), 'stroke-opacity': light ? .46 : .72, 'stroke-linecap': 'butt' }, g); if (light) pa.style.mixBlendMode = 'multiply'; pas.push(pa); } if (e.getAttribute('transform')) g.setAttribute('transform', e.getAttribute('transform')); put(r, wrap, 'fill'); if (!quick) for (const pa of pas) drawIn(pa, at, clamp(pa.getAttribute('d').split('M').length * 110, 300, 1400)); return; }
    else return;
    if (SOLID.includes(m)) body.setAttribute('fill-opacity', f2(+body.getAttribute('fill-opacity') * thin(r)));   /* solid paint thinned by whoever asked for it */
    if (edge) wrap.appendChild(edge);
    put(r, wrap, 'fill'); if (quick) return;
    if (reveal === 'spread') spread(wrap, e, at, r); else if (reveal === 'wipe') wipe(wrap, e, at); else anim(wrap, [{ opacity: 0 }, { opacity: 1 }], { duration: 600, delay: at, easing: 'ease-out' });
    if (edge) { anim(edge, [{ opacity: 0 }, { opacity: 1, offset: .6 }, { opacity: .8 }], { duration: 1300, delay: at + 520, easing: 'ease-out' }); } }
  /* a wash spreads from where the brush touched down, its rim soft, and settles */
  function spread(wrap, e, at, r) { const b = bbox(e); if (!b) return; let o = null; const fr = r && r.from; if (fr) { const q = String(fr).split(/[\s,]+/).map(parseFloat); if (q.length > 1 && isFinite(q[0])) o = { x: q[0], y: q[1] }; } if (!o) { try { const p0 = e.getPointAtLength(0); o = { x: p0.x * .6 + (b.x + b.width * .4) * .4, y: p0.y * .6 + (b.y + b.height * .35) * .4 }; } catch (er) { o = { x: b.x + b.width * .35, y: b.y + b.height * .35 }; } }
    const R = Math.max(...[[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]].map(q => Math.hypot(q[0] - o.x, q[1] - o.y))) * 1.45 + 2, id = nid('s'), mk = sv('mask', { id, maskUnits: 'userSpaceOnUse', x: f2(b.x - b.width), y: f2(b.y - b.height), width: f2(b.width * 3), height: f2(b.height * 3) }, defs());
    const g = sv('g', { transform: 'translate(' + f2(o.x) + ' ' + f2(o.y) + ')' }, mk), c = sv('circle', { r: f2(R), fill: grad('radialGradient', [[0, '#fff', 1], [.72, '#fff', 1], [1, '#fff', 0]]) }, g); if (e.getAttribute('transform')) mk.setAttribute('transform', e.getAttribute('transform'));
    wrap.setAttribute('mask', 'url(#' + id + ')'); const dur = clamp(600 + Math.sqrt(b.width * b.height) * 6, 700, 1700); anim(c, [{ transform: 'scale(0.02)' }, { transform: 'scale(1)' }], { duration: dur, delay: at, easing: 'cubic-bezier(.25,.6,.3,1)' }); after(at + dur + 60, () => { wrap.removeAttribute('mask'); mk.remove(); }); }
  /* crayon goes on in strokes across the shape: a wipe from left to right */
  function wipe(wrap, e, at) { const b = bbox(e); if (!b) return; const id = nid('w'), mk = sv('mask', { id, maskUnits: 'userSpaceOnUse', x: f2(b.x - 5), y: f2(b.y - 5), width: f2(b.width + 10), height: f2(b.height + 10) }, defs()), rc = sv('rect', { x: f2(b.x - 5), y: f2(b.y - 5), width: f2(b.width + 10), height: f2(b.height + 10), fill: '#fff' }, mk); if (e.getAttribute('transform')) mk.setAttribute('transform', e.getAttribute('transform')); rc.style.transformBox = 'fill-box'; rc.style.transformOrigin = '0 50%'; wrap.setAttribute('mask', 'url(#' + id + ')'); const dur = clamp(500 + b.width * 4, 600, 1500); anim(rc, [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }], { duration: dur, delay: at, easing: 'cubic-bezier(.4,.2,.4,1)' }); after(at + dur + 60, () => { wrap.removeAttribute('mask'); mk.remove(); }); }
  function drawIn(pa, at, dur) { let L = 0; try { L = pa.getTotalLength(); } catch (er) {} if (!L) return; pa.style.strokeDasharray = L + ' ' + L; anim(pa, [{ strokeDashoffset: L }, { strokeDashoffset: 0 }], { duration: dur, delay: at, easing: 'cubic-bezier(.4,.1,.4,1)' }); after(at + dur + 50, () => { pa.style.strokeDasharray = ''; }); }

  /* ---------- hatching: one path of short strokes, clipped to the shape, gathering on the shadow side (on a dark board, where the light falls, as chalk and scratchboard do) */
  function rnd(seed) { let x = (seed * 2654435761) >>> 0 || 7; return () => { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; return x / 4294967296; }; }
  function hatchD(b, ang, gap, seed, jit, ext, parts) { const R = rnd(seed || 1), a = ang * PI / 180, cx = b.x + b.width / 2, cy = b.y + b.height / 2, Rr = Math.hypot(b.width, b.height) / 2 + gap, ds = ['', '']; let d = '', n = 0; if (ext) b = { x: b.x - ext, y: b.y - ext, width: b.width + ext * 2, height: b.height + ext * 2 };
    for (let o = -Rr; o <= Rr && n < 220; o += gap * (.85 + R() * .3), n++) { const aa = a + (R() - .5) * (jit === undefined ? .05 : jit), dx = Math.cos(aa), dy = Math.sin(aa), px = cx - dy * o, py = cy + dx * o; let t0 = -1e9, t1 = 1e9;
      for (const [p, dd, lo, hi] of [[px, dx, b.x, b.x + b.width], [py, dy, b.y, b.y + b.height]]) { if (Math.abs(dd) < 1e-9) { if (p < lo || p > hi) { t0 = 1; t1 = 0; } continue; } let u0 = (lo - p) / dd, u1 = (hi - p) / dd; if (u0 > u1) [u0, u1] = [u1, u0]; t0 = Math.max(t0, u0); t1 = Math.min(t1, u1); }
      if (t1 - t0 < gap * .3) continue; const s0 = ext ? t0 : t0 + (t1 - t0) * R() * .06, s1 = ext ? t1 : t1 - (t1 - t0) * R() * .06, seg = 'M' + f2(px + dx * s0) + ' ' + f2(py + dy * s0) + 'L' + f2(px + dx * s1) + ' ' + f2(py + dy * s1); d += seg; ds[n % 2] += seg; }
    return parts ? ds : d; }
  /* everywhere but the shape itself: a shadow falls beside a thing, and never shows through thin colour */
  function outside(e, b, m) {
    const id = nid('o'), box = { x: f2(b.x - m), y: f2(b.y - m), width: f2(b.width + 2 * m), height: f2(b.height + 2 * m) };
    const mk = sv('mask', { id, maskUnits: 'userSpaceOnUse', ...box }, defs()), hole = bare(e);
    sv('rect', { ...box, fill: '#fff' }, mk);
    hole.removeAttribute('transform'); hole.setAttribute('fill', '#000'); hole.setAttribute('fill-opacity', 1); hole.setAttribute('stroke', 'none');
    mk.appendChild(hole);
    return 'url(#' + id + ')';
  }
  function shadeMat(r, at, quick) { const e = r.e, th = r.th, p = prof(), U = th.vw / 300, L = look(), light = !DARK[L], b = bbox(e); if (!b) return; const tk = String(r.shade).toLowerCase().split(/[\s,]+/).filter(Boolean);
    const tcol = tk.find(t => PALN.includes(t) || /^#[0-9a-f]{3,6}$/.test(t)), angT = tk.find(t => /^-?\d+(\.\d+)?$/.test(t)), ang = angT !== undefined ? parseFloat(angT) : 45, even = tk.includes('even') || p.hatch.even, fc = r.fill ? (colr(r.fill.c, th, null) || strokeOf(e, th)) : null;
    const hc = tcol ? colr(tcol, th) : light ? mix(fc || strokeOf(e, th), p.deep, fc ? .55 : .1) : mix(fc || strokeOf(e, th), p.lit, fc ? .45 : 0), tf = e.getAttribute('transform'), wrapT = el => { if (tf) el.setAttribute('transform', tf); return el; };
    let t = at; const step = () => { const v = t; t += 260; return v; };
    if (tk.includes('cast')) { const g = wrapT(sv('g', {})), k = bare(e); k.removeAttribute('transform'); k.setAttribute('fill', p.deep); k.setAttribute('fill-opacity', light ? .3 : .6); k.setAttribute('stroke', 'none'); k.setAttribute('filter', filt('blur', th)); k.setAttribute('transform', 'translate(' + f2(3.2 * U) + ' ' + f2(4.6 * U) + ')'); g.appendChild(k); if (light) k.style.mixBlendMode = 'multiply'; g.setAttribute('mask', outside(e, b, 14 * U)); put(r, g, 'cast'); if (!quick) anim(g, [{ opacity: 0 }, { opacity: 1 }], { duration: 900, delay: step(), easing: 'ease-out' }); }
    if (tk.includes('grain')) { const g = wrapT(sv('g', { 'clip-path': clipOf(e) })), rc = sv('rect', { x: f2(b.x), y: f2(b.y), width: f2(b.width), height: f2(b.height), fill: fc || hc, 'fill-opacity': .35, filter: filt('crayon', th) }, g); if (light) rc.style.mixBlendMode = 'multiply'; put(r, g, 'grain'); if (!quick) anim(g, [{ opacity: 0 }, { opacity: 1 }], { duration: 700, delay: step() }); }
    if (tk.includes('soft')) { const g = wrapT(sv('g', { 'clip-path': clipOf(e) })), rc = sv('rect', { x: f2(b.x - 1), y: f2(b.y - 1), width: f2(b.width + 2), height: f2(b.height + 2), fill: grad('linearGradient', [[0, p.deep, 0], [.45, p.deep, light ? .06 : .1], [1, p.deep, light ? .5 : .62]], { x1: .15, y1: .1, x2: .95, y2: .95 }) }, g); if (light) rc.style.mixBlendMode = 'multiply'; put(r, g, 'soft'); if (!quick) anim(g, [{ opacity: 0 }, { opacity: 1 }], { duration: 1100, delay: step(), easing: 'ease-out' }); }
    const hatchOne = (a2, maskT, w, op) => { const g = wrapT(sv('g', { 'clip-path': clipOf(e) })), d = hatchD(b, a2, p.hatch.gap * U * (tk.includes('fine') ? .7 : 1), (r.seed || 3) + a2), gg = sv('g', even ? {} : { mask: maskT }, g), pa = sv('path', { d, fill: 'none', stroke: hc, 'stroke-width': f2(p.hatch.w * U * (w || 1)), 'stroke-opacity': op || p.hatch.op, 'stroke-linecap': 'round' }, gg); if (p.hatch.grain) pa.setAttribute('filter', filt('crayline', th)); put(r, g, 'hatch'); if (!quick) drawIn(pa, step(), clamp(d.split('M').length * 38, 350, 1500)); };
    const sh = light ? gmask(0, 0, 1, 1, 0, 1, [.35, .15]) : gmask(0, 0, 1, 1, 1, 0, [.6, .2]), sh2 = light ? gmask(0, 0, 1, 1, 0, 1, [.55, 0]) : gmask(0, 0, 1, 1, 1, 0, [.45, 0]);
    if (tk.includes('hatch') || tk.includes('cross')) hatchOne(ang, sh);
    if (tk.includes('cross')) hatchOne(ang + 90, sh2, .9);
    if (tk.includes('stipple')) { const R = rnd((r.seed || 5) * 7), n = clamp(Math.round(b.width * b.height / Math.pow(p.hatch.gap * U * .4, 2)), 60, 1400), pts = []; for (let i = 0; i < n * 3 && pts.length < n; i++) { const x = b.x + R() * b.width, y = b.y + R() * b.height, s = clamp(((x - b.x) / b.width + (y - b.y) / b.height) / 2, 0, 1), dens = light ? Math.pow(s, 2.2) : Math.pow(1 - s, 2.2); let inside = true; try { inside = e.isPointInFill(new DOMPoint(x, y)); } catch (er) {} if (inside && R() < dens) pts.push([x, y, dens]); } pts.sort((a, c) => c[2] - a[2]);
      const g = wrapT(sv('g', {})), pa = sv('path', { d: pts.map(q => 'M' + f2(q[0]) + ' ' + f2(q[1]) + 'l.01 0').join(''), fill: 'none', stroke: hc, 'stroke-width': f2(p.hatch.w * U * 1.15), 'stroke-opacity': Math.min(1, p.hatch.op + .25), 'stroke-linecap': 'round' }, g); put(r, g, 'hatch'); if (!quick) { anim(pa, [{ opacity: 0 }, { opacity: 1 }], { duration: 900, delay: step(), easing: 'ease-out' }); } }
    if (tk.includes('lit')) { const k = bare(e); k.removeAttribute('transform'); k.setAttribute('fill', 'none'); k.setAttribute('stroke', p.lit); k.setAttribute('stroke-width', f2(5 * U)); k.setAttribute('stroke-opacity', light ? .9 : .8); k.setAttribute('stroke-linecap', 'round'); const g = wrapT(sv('g', { 'clip-path': clipOf(e) })), g2 = sv('g', { mask: gmask(0, 0, 1, 1, 1, 0, [.36, .5]) }, g); g2.appendChild(k); put(r, g, 'lit'); if (!quick) anim(g, [{ opacity: 0 }, { opacity: 1 }], { duration: 700, delay: step(), easing: 'ease-out' }); }
    if (tk.includes('shine')) { const g = wrapT(sv('g', { 'clip-path': clipOf(e) })), el = sv('ellipse', { cx: f2(b.x + b.width * .32), cy: f2(b.y + b.height * .27), rx: f2(b.width * .14), ry: f2(b.height * .085), fill: p.lit, 'fill-opacity': light ? .85 : .7, filter: filt('blurs', th), transform: 'rotate(-32 ' + f2(b.x + b.width * .32) + ' ' + f2(b.y + b.height * .27) + ')' }, g); put(r, g, 'shine'); if (!quick) anim(g, [{ opacity: 0 }, { opacity: 1 }], { duration: 500, delay: step(), easing: 'ease-out' }); } }

  /* ---------- lines: pencil, tapered ink, marker, crayon, glow */
  function taperD(e, w0, kind, seed) { const dd = e.tagName === 'path' ? e.getAttribute('d') || '' : '', subs = /^\s*M[^m]*$/.test(dd) ? dd.split(/(?=M)/).filter(x => x.trim()) : [];
    if (subs.length > 1) return subs.map((x, i) => { const t = sv('path', { d: x }, e.parentNode); const o = taperOne(t, w0, kind, (seed || 11) + i); t.remove(); return o; }).join(' ');
    return taperOne(e, w0, kind, seed); }
  function taperOne(e, w0, kind, seed) { let L = 0; try { L = e.getTotalLength(); } catch (er) { return ''; } if (!L) return ''; const cl = closed(e), n = clamp(Math.round(L / Math.max(.6, w0 * .45)), 10, 260), pts = []; for (let i = 0; i <= n; i++) { const q = e.getPointAtLength(L * i / n); pts.push([q.x, q.y]); }
    const R = rnd(seed || 11), wob = [R() * 6, R() * 6], left = [], right = [];
    for (let i = 0; i <= n; i++) { const a = pts[Math.max(0, i - 1)], c = pts[Math.min(n, i + 1)], tx = c[0] - a[0], ty = c[1] - a[1], tl = Math.hypot(tx, ty) || 1, nx = -ty / tl, ny = tx / tl, t = i / n, phi = Math.atan2(ty, tx);
      let w; if (kind === 'nib') { w = w0 * (.22 + .78 * Math.abs(Math.sin(phi - .7))); if (!cl) w *= Math.pow(clamp(Math.min(t / .07, (1 - t) / .1), 0, 1), .6); }
      else { w = w0 * 1.45 * (cl ? .62 + .38 * Math.abs(Math.sin(phi - .5)) : .1 + .9 * Math.pow(Math.sin(PI * clamp(t * 1.12, 0, 1)), .55) * (1 - .3 * t)); }
      w *= 1 + .09 * Math.sin(t * 9 + wob[0]) + .05 * Math.sin(t * 23 + wob[1]); w = Math.max(w0 * .06, w); left.push([pts[i][0] + nx * w / 2, pts[i][1] + ny * w / 2]); right.push([pts[i][0] - nx * w / 2, pts[i][1] - ny * w / 2]); }
    const P2 = q => f2(q[0]) + ' ' + f2(q[1]); return 'M' + left.map(P2).join('L') + 'L' + right.reverse().map(P2).join('L') + 'Z'; }
  function strokeMat(r, tm, quick, later) { const e = r.e, th = r.th, p = prof(), U = th.vw / 300, L = look(), light = !DARK[L], m = r.stroke.m, sw0 = parseFloat(r.c && r.c.getAttribute && r.c.getAttribute('stroke-width')), col = colr(r.stroke.c, th, null) || strokeOf(e, th);
    if (m === 'fine' || m === 'felt' || m === 'highlighter') {
      const pen = later ? bare(e) : e;
      const hi = m === 'highlighter';
      pen.setAttribute('stroke', col);
      pen.setAttribute('stroke-width', f2(isFinite(sw0) ? sw0 : U * (hi ? 13 : m === 'felt' ? 5 : 1.2)));
      pen.setAttribute('stroke-linecap', hi ? 'square' : 'round');
      pen.setAttribute('stroke-opacity', hi ? .36 : m === 'felt' ? .93 : 1);
      if (hi) pen.style.mixBlendMode = light ? 'multiply' : 'screen';
      if (later) {
        pen.setAttribute('fill', 'none');
        put(r, pen, 'ink');
        if (!quick) drawIn(pen, tm.d, 550);
        return 550;
      }
      return;
    }
    if (later && m !== 'nib' && m !== 'brush') { const k = bare(e); k.setAttribute('fill', 'none'); k.setAttribute('stroke-linecap', 'round'); k.setAttribute('stroke-linejoin', 'round'); const w = isFinite(sw0) ? sw0 : parseFloat(e.getAttribute('stroke-width')) || 3 * U; if (m === 'pencil') { k.setAttribute('stroke', p.pencil.c); k.setAttribute('stroke-width', f2(p.pencil.w * 1.3 * U)); k.setAttribute('stroke-opacity', p.pencil.op); if (p.pencil.grain) k.setAttribute('filter', filt('graphite', th)); } else if (m === 'glow') { k.setAttribute('stroke', col); k.setAttribute('stroke-width', f2(w * (light ? 3.2 : 4.2))); k.setAttribute('stroke-opacity', light ? .28 : .42 * p.glow); if (!light) k.setAttribute('filter', filt('blur', th)); else k.style.mixBlendMode = 'multiply'; } else { k.setAttribute('stroke', m === 'lit' ? p.lit : m === 'deep' ? p.deep : col); k.setAttribute('stroke-width', f2(m === 'marker' && !isFinite(sw0) ? 4.2 * U : m === 'crayon' || m === 'chalk' ? w * 1.35 : w)); if (m === 'marker') { k.setAttribute('stroke-opacity', light ? .8 : .85); if (light) k.style.mixBlendMode = 'multiply'; } if (m === 'crayon' || m === 'chalk') k.setAttribute('filter', filt('crayline', th)); } put(r, k, m === 'glow' ? 'lit' : 'ink'); let len = 0; try { len = e.getTotalLength(); } catch (er) {} const dur = clamp(len / (th.vw * .55) * 1000, 350, 1800) * (r.pace === 'slow' ? 2 : 1); if (!quick) drawIn(k, tm.d, dur); return dur; }
    if (m === 'pencil') { const pc = r.stroke.c ? mix(colr(r.stroke.c, th, p.pencil.c), p.pencil.c, .35) : p.pencil.c; e.setAttribute('stroke', pc); e.setAttribute('stroke-width', f2(isFinite(sw0) ? sw0 * .6 : p.pencil.w * 1.3 * U)); e.setAttribute('stroke-opacity', p.pencil.op); if (p.pencil.grain) e.setAttribute('filter', filt('graphite', th)); e.classList.add('ink-pencil'); if (!quick && !later) { const tmx = timing(e, false); if (tmx.dur) e.style.animationDuration = Math.round(tmx.dur * .7) + 'ms'; } return; }
    if (m === 'lit' || m === 'deep') { e.setAttribute('stroke', m === 'lit' ? p.lit : p.deep); return; }
    if (m === 'marker') { e.setAttribute('stroke', col); e.setAttribute('stroke-opacity', light ? .8 : .85); e.setAttribute('stroke-linecap', 'square'); if (light) e.style.mixBlendMode = 'multiply'; if (!isFinite(sw0)) e.setAttribute('stroke-width', f2(4.2 * U)); return; }
    if (m === 'crayon' || m === 'chalk') { e.setAttribute('stroke', col); e.setAttribute('filter', filt('crayline', th)); e.setAttribute('stroke-width', f2((isFinite(sw0) ? sw0 : 3 * U) * 1.35)); return; }
    if (m === 'glow') { const k = bare(e); k.setAttribute('fill', 'none'); k.setAttribute('stroke', col); const w = isFinite(sw0) ? sw0 : 3 * U; k.setAttribute('stroke-width', f2(w * (light ? 3.2 : 4.2))); k.setAttribute('stroke-opacity', light ? .28 : .42 * p.glow); k.setAttribute('stroke-linecap', 'round'); if (!light) k.setAttribute('filter', filt('blur', th)); else k.style.mixBlendMode = 'multiply'; put(r, k, 'lit'); e.setAttribute('stroke', light ? col : mix(col, '#ffffff', .45)); if (!quick) anim(k, [{ opacity: 0 }, { opacity: 1 }], { duration: 700, delay: tm.d + tm.dur * .6 }); return; }
    if (m === 'nib' || m === 'brush') { const w0 = isFinite(sw0) ? sw0 : (m === 'nib' ? 3.2 : 4.2) * U, d = taperD(e, w0, m, r.seed); if (!d) return; const tp = sv('path', { d, fill: col, stroke: 'none' }); if (e.getAttribute('transform')) tp.setAttribute('transform', e.getAttribute('transform')); if (light && !onPaint(r)) tp.style.mixBlendMode = 'multiply'; put(r, tp, 'ink'); if (!later) e.setAttribute('stroke-opacity', 0);
      if (quick) return; let len = 0; try { len = e.getTotalLength(); } catch (er) {} const dur = later ? clamp(len / (th.vw * .55) * 1000, 350, 1800) * (r.pace === 'slow' ? 2 : 1) : (tm.dur || 500), b = bbox(e) || { x: 0, y: 0, width: 300, height: 200 }, id = nid('t'), mk = sv('mask', { id, maskUnits: 'userSpaceOnUse', x: f2(b.x - w0 * 4), y: f2(b.y - w0 * 4), width: f2(b.width + w0 * 8), height: f2(b.height + w0 * 8) }, defs()), k = bare(e); k.removeAttribute('transform'); k.setAttribute('fill', 'none'); k.setAttribute('stroke', '#fff'); k.setAttribute('stroke-width', f2(w0 * 3.2)); k.setAttribute('stroke-linecap', 'round'); k.setAttribute('stroke-linejoin', 'round'); mk.appendChild(k);
      tp.setAttribute('mask', 'url(#' + id + ')'); k.style.strokeDasharray = (len + 1) + ' ' + (len + 1); anim(k, [{ strokeDashoffset: len + 1 }, { strokeDashoffset: 0 }], { duration: dur, delay: tm.d, easing: 'cubic-bezier(.45,.05,.4,1)' }); after(tm.d + dur + 80, () => { tp.removeAttribute('mask'); mk.remove(); }); return dur; } }

  /* ---------- motion with craft: an entrance or one beat, then rest. Never a loop */
  function motion(host, how, at) { if (!host || !how || host._inkMoved === how) return; host._inkMoved = how; host.style.transformBox = 'fill-box';
    const O = (x, y) => { host.style.transformOrigin = x + ' ' + y; };
    if (how === 'settle') { O('50%', '100%'); anim(host, [{ transform: 'translateY(-7%)', opacity: 0 }, { transform: 'translateY(1.2%)', opacity: 1, offset: .62 }, { transform: 'translateY(-.4%)', offset: .82 }, { transform: 'none', opacity: 1 }], { duration: 950, delay: at, easing: 'cubic-bezier(.3,.6,.4,1)', fill: 'backwards' }); }
    else if (how === 'grow') { O('50%', '100%'); anim(host, [{ transform: 'scale(.12)', opacity: 0 }, { transform: 'scale(1.04)', opacity: 1, offset: .7 }, { transform: 'none', opacity: 1 }], { duration: 1200, delay: at, easing: 'cubic-bezier(.2,.7,.3,1)', fill: 'backwards' }); }
    else if (how === 'pop') { O('50%', '50%'); anim(host, [{ transform: 'scale(0)', opacity: 0 }, { transform: 'scale(1.1)', opacity: 1, offset: .6 }, { transform: 'none', opacity: 1 }], { duration: 520, delay: at, easing: 'cubic-bezier(.3,.7,.4,1)', fill: 'backwards' }); }
    else if (how === 'fade') { anim(host, [{ opacity: 0 }, { opacity: 1 }], { duration: 800, delay: at, easing: 'ease-out', fill: 'backwards' }); }
    else if (how === 'swing') { O('50%', '0%'); anim(host, [{ transform: 'rotate(0deg)' }, { transform: 'rotate(7deg)', offset: .2 }, { transform: 'rotate(-4.5deg)', offset: .45 }, { transform: 'rotate(2deg)', offset: .68 }, { transform: 'rotate(-.7deg)', offset: .86 }, { transform: 'none' }], { duration: 2300, delay: at, easing: 'ease-in-out', fill: 'none' }); }
    else if (how === 'breathe') { O('50%', '55%'); anim(host, [{ transform: 'none' }, { transform: 'scale(1.035)', offset: .45 }, { transform: 'none' }], { duration: 2000, delay: at, easing: 'ease-in-out', fill: 'none' }); }
    else if (how === 'beat') { O('50%', '50%'); anim(host, [{ transform: 'none' }, { transform: 'scale(1.16)', offset: .28 }, { transform: 'scale(.97)', offset: .6 }, { transform: 'none' }], { duration: 640, delay: at, easing: 'ease-out', fill: 'none' }); } }
  function fadeAway(els, at, secs) { const t = at + Math.max(0, secs) * 1000; for (const el of els) if (el) anim(el, [{ opacity: el.style.opacity || 1 }, { opacity: 0 }], { duration: 1200, delay: t, easing: 'ease-in', fill: 'forwards' }); }
  const RECS = [];
  /* construction lines step back when the next layer of the same drawing begins, unless kept */
  function recede(th) { const ly = th.layers | 0; for (const r of RECS) { if (r.th !== th || !r.stroke || r.stroke.m !== 'pencil' || r.keep || r.receded || r.layer >= ly || !r.e.isConnected) continue; r.receded = true; anim(r.e, [{ opacity: 1 }, { opacity: .32 }], { duration: 1600, delay: 250, easing: 'ease-in-out', fill: 'forwards' }); } }

  function build(r, tm, quick, later) { const e = r.e; if (!e.isConnected) return; r.seed = r.seed || (1 + (RECS.length * 7919) % 9973);
    let t1 = tm.d + tm.dur; if (r.pace && !quick && !later && tm.dur) { const L = (() => { try { return e.getTotalLength(); } catch (er) { return 0; } })(), nd = r.pace === 'hand' ? clamp(L / (r.th.vw * .32) * 1000, 500, 6000) : tm.dur * (r.pace === 'slow' ? 2.4 : r.pace === 'quick' ? .5 : 1); e.style.animationDuration = Math.round(nd) + 'ms'; tm = { d: tm.d, dur: nd }; t1 = tm.d + nd; }
    if (r.stroke) { const anew = later && r.stroke.c && ['nib', 'brush', 'fine', 'felt', 'marker'].includes(r.stroke.m) ? [...((e.parentNode || {}).children || [])].filter(k => k._inkOf === e && k._inkRank === RANK.ink) : null;
      const d2 = strokeMat(r, tm, quick, later); if (later && d2) t1 = tm.d + d2 * .85;
      if (anew) {   /* a line inked again in a colour of its own changes colour: the new line lies over the old one, which goes as it comes, and the two do not mix to mud */
        for (const k of e.parentNode.children) if (k._inkOf === e && k._inkRank === RANK.ink && !anew.includes(k)) k.style.mixBlendMode = 'normal';
        const gone = () => { e.setAttribute('stroke-opacity', 0); anew.forEach(k => k.remove()); }, wait = tm.d + (d2 || 0);
        if (quick) gone(); else { for (const k of anew) anim(k, [{ opacity: 1 }, { opacity: 0 }], { duration: 300, delay: wait - 150, fill: 'forwards' }); setTimeout(gone, wait + 160); } } }
    if (r.fill) fillMat(r, later ? (r.stroke ? t1 : tm.d) : t1 - Math.min(250, tm.dur * .25), quick);
    if (r.shade) shadeMat(r, later ? (r.fill ? t1 + 700 : r.stroke ? t1 : tm.d) : t1 + (r.fill ? 900 : 150), quick);
    if (r.fade !== null && r.fade !== undefined && !quick) fadeAway(later ? r.made : [e].concat(r.made), later ? Math.max(t1, tm.d + 1500) : t1, parseFloat(r.fade) || 0); }

  /* ---------- the two hooks */
  const INK = window.INK = {
    P, materials: { fill: FILLM, stroke: STROKEM, shade: ['hatch', 'cross', 'stipple', 'soft', 'cast', 'lit', 'shine', 'grain', 'even', 'fine'], in: ['spread', 'fade', 'settle', 'grow', 'pop', 'swing', 'breathe', 'beat'] },
    /* every shape of a drawing, as the board draws it: its raw element c says what it is made of */
    el(e, c, c2, host, th, quick) { try { recede(th);
        const fill = mat(c2 && c2.fill, FILLM), stroke = mat(c2 && c2.stroke, STROKEM), shade = up(c, 'shade'), pace = up(c, 'pace'), fade = attr(c, 'fade'), inn = attr(c, 'in'), pIn = c.parentNode && c.parentNode.localName === 'g' ? attr(c.parentNode, 'in') : null, from = attr(c, 'from');
        if (pIn && host && host !== th.g && !host._inkMoved) { const h = host; queueMicrotask(() => { const tm = timing(e, quick); if (!quick) motion(h, pIn, /^(breathe|beat|swing)$/.test(pIn) ? Math.max(0, pen().penAt - now()) + 250 : tm.d); }); }
        if (!fill && !stroke && !shade && !pace && fade === null && !inn) return;
        const r = { e, c, th, host, fill, stroke, shade, pace, fade, inn, from, keep: c.hasAttribute('keep') || c.hasAttribute('data-keep'), made: [], layer: th.layers | 0 };
        queueMicrotask(() => { try { const tm = timing(e, quick); build(r, tm, quick, false); if (inn && !/^(spread|fade)$/.test(inn) && host && host !== th.g && !quick) motion(host, inn, /^(breathe|beat|swing)$/.test(inn) ? tm.d + tm.dur + 300 : tm.d); RECS.push(r); } catch (er) { console.warn('ink', er); } }); } catch (er) { console.warn('ink', er); } },
    /* <paint on="a b" fill=".." stroke=".." shade=".." in=".." t="1.5" fade="4"/>: colour, ink, shade or move what is already drawn, in its own place, for a few characters */
    tag(name, c, into, cx, th, quick) { if (name !== 'paint') return false; try { recede(th);
        const on = String(attr(c, 'on') || 'all').split(/[\s,]+/).filter(Boolean), fill = mat(attr(c, 'fill'), FILLM), stroke = mat(attr(c, 'stroke'), STROKEM), shade = attr(c, 'shade'), inn = attr(c, 'in'), fade = attr(c, 'fade'), pace = attr(c, 'pace'), tt = parseFloat(attr(c, 't')), from = attr(c, 'from');
        const hosts = []; for (const id of on) { if (id === 'all' || id === '*') { hosts.push(th.g); continue; } const h = th.shapes && th.shapes[id.replace(/[^\w.-]/g, '')]; if (h && h.isConnected) hosts.push(h); }
        const els = []; for (const h of hosts) for (const g of h.querySelectorAll(GEO)) { if (g.closest('.ink-m, .gone, defs, mask, clipPath') || g.classList.contains('bead') || g.classList.contains('leader') || g.classList.contains('hatching') || els.includes(g)) continue; els.push(g); }
        const shut = els.filter(closed), forFill = shut.length ? shut : els, stagger = clamp(1400 / Math.max(1, els.length), 60, 220), total = 900 + els.length * stagger + (fill ? 900 : 0) + (shade ? 900 : 0);
        queueMicrotask(() => { try { const d0 = quick ? 0 : isFinite(tt) ? tt * 1000 : penTake(Math.min(total, 3200)); let i = 0;
          for (const g of els) { const r = { e: g, c, th, from, host: g.parentNode, fill: fill && forFill.includes(g) ? fill : null, stroke: stroke && g.getAttribute('stroke') !== 'none' ? stroke : null, shade: shade && forFill.includes(g) ? shade : null, pace, fade, inn: inn && /^(spread|fade)$/.test(inn) ? inn : null, keep: false, made: [], layer: th.layers | 0 }; r.later = true; if (!r.fill && !r.stroke && !r.shade && fade === null) continue; build(r, { d: d0 + i * stagger, dur: 0 }, quick, true); RECS.push(r); i++; }
          if (inn && !/^(spread|fade)$/.test(inn) && !quick) for (const h of hosts) if (h !== th.g) { h._inkMoved = null; motion(h, inn, d0 + (fill || stroke ? 600 : 0)); }
          if (!els.length && fade !== null && !quick) fadeAway(hosts, d0, parseFloat(fade) || 0);
          } catch (er) { console.warn('ink paint', er); } });
      } catch (er) { console.warn('ink paint', er); } return true; },
    rebuild() { for (let i = RECS.length - 1; i >= 0; i--) { const r = RECS[i]; if (!r.e.isConnected) { RECS.splice(i, 1); continue; } for (const m of r.made) m.remove(); r.made = []; if (r.stroke && r.stroke.m === 'pencil') { r.e.removeAttribute('filter'); } build(r, { d: 0, dur: 0 }, true, !!r.later); } },
  };
  /* a change of look re-makes every material in the new look's character */
  let LOOKNOW = null; const mo = new MutationObserver(() => { const l = look(); if (LOOKNOW !== null && l !== LOOKNOW) setTimeout(() => INK.rebuild(), 30); LOOKNOW = l; }); const startMO = () => { LOOKNOW = look(); mo.observe(document.body, { attributes: true, attributeFilter: ['class'] }); }; if (document.body) startMO(); else addEventListener('DOMContentLoaded', startMO);
})();
