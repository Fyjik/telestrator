// What the browser suites share: Playwright and the emulated headset (IWER), a page with a stand-in camera, requests to the server
// under test, one line for each check, and the closing line. PORT and TELE_DIR say which server; tools/all.sh sets both.
const fs = require('fs'), path = require('path'), http = require('http');
const top = path.join(__dirname, '..'), dir = process.env.TELE_DIR || top, out = path.join(dir, 'shots');
const PORT = +(process.env.PORT || 8822), origin = 'http://127.0.0.1:' + PORT;

function find(name) { // installed here, or in a project next to this one
  for (const p of module.paths.concat((process.env.NODE_PATH || '').split(':')).filter(Boolean)) if (fs.existsSync(path.join(p, name))) return path.join(p, name);
  const beside = path.join(top, '..');
  for (const project of fs.readdirSync(beside)) for (const sub of ['', 'tools']) { const p = path.join(beside, project, sub, 'node_modules', name); if (fs.existsSync(p)) return p; }
  throw Error(name + ' was not found: npm install ' + name);
}
const headset = () => fs.readFileSync(process.env.IWER || path.join(find('iwer'), 'build/iwer.min.js'), 'utf8') + ';window.XD=new IWER.XRDevice(IWER.metaQuest3);XD.installRuntime({forceInstall:true});XD.position.set(0,1.5,0);';

let browser = null, fails = 0; const errs = [], skipped = [];   // skipped: what the page or the server turned away. A suite that sends only good things can hold it to none
const ok = (name, good, extra) => { if (!good) fails++; console.log((good ? 'ok   ' : 'FAIL ') + name + (extra !== undefined ? '  ' + JSON.stringify(extra) : '')); };
const req = (method, p, body) => new Promise((res, rej) => { const text = body && (typeof body === 'string' ? body : JSON.stringify(body));
  const r = http.request({ host: '127.0.0.1', port: PORT, path: p, method, headers: text ? { 'Content-Length': Buffer.byteLength(text) } : {} }, x => { let s = ''; x.on('data', d => s += d); x.on('end', () => { if (x.statusCode >= 400) skipped.push(p + ' answered ' + x.statusCode); try { res(JSON.parse(s)); } catch (e) { res({}); } }); }); r.on('error', rej); if (text) r.write(text); r.end(); });
const draw = (look, body) => req('POST', '/draw?look=' + look, body);

const camera = () => { const f = process.env.TELE_CAM || path.join(dir, 'test/cam.y4m'); if (!fs.existsSync(f)) throw Error('no stand-in camera at ' + f + ' (a page without one waits for it for ever). Make one: ffmpeg -f lavfi -i testsrc2=s=1280x720:r=10:d=4 -pix_fmt yuv420p FILE'); return f; };
const launch = (...more) => require(find('playwright')).chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--use-file-for-fake-video-capture=' + camera(),
  '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio', '--autoplay-policy=no-user-gesture-required', ...more] });

// A fresh page. query adds to ?nomic=1&test=1. xr: in the emulated headset (window.XD). start: the button that begins, or null to stay
// on the start page. hide: no camera picture behind the drawings, for photographs. before(p): anything to put in place before it loads.
async function open(query = '', { xr = false, start = '#goWin', hide = false, before } = {}) {
  browser = browser || await launch();
  const ctx = await browser.newContext({ permissions: ['camera', 'microphone'], viewport: { width: 1280, height: 720 } }), p = await ctx.newPage();
  const W = ms => p.waitForTimeout(ms), J = (f, a) => p.evaluate(f, a);
  p.on('pageerror', e => errs.push(String(e.stack || e).slice(0, 400)));
  p.on('console', m => { const t = m.text(); if (m.type() === 'error' && !/Failed to load resource|ERR_/.test(t)) errs.push(t); else if (/nothing drawn|item skipped|kit tool|sketch:|failed/.test(t)) skipped.push(t.slice(0, 260)), console.log('  page: ' + t.slice(0, 260)); });
  if (xr) await p.addInitScript(headset());
  if (before) await before(p);
  await p.goto(origin + '/?nomic=1&test=1' + query); await W(1500);
  if (hide) await p.addStyleTag({ content: '#vid { visibility: hidden }' });
  if (start) { await p.click(start); await W(2000); }
  const tap = async (x = 640, y = 330, ms = 90) => { await p.mouse.move(x, y); await p.mouse.down(); await W(ms); await p.mouse.up(); };
  const pinch = async (ms = 100) => { const hold = v => J(v => XD.controllers.right.updateButtonValue('trigger', v), v); await hold(1); await W(ms); await hold(0); };   // in the headset
  const lookAt = async (x, y) => { const next = req('GET', '/next?who=Z&wait=20'); await W(300); await tap(x, y); return next; };   // a pinch, and what a watcher is told of it
  const look = async () => (await lookAt()).look;
  const idle = () => p.waitForFunction(() => !T.S.waitingFor && !(T.S.filmBusy > 0) && performance.now() > (T.S.voiceUntil || 0) + 1500, null, { timeout: 20000 }).then(() => true, () => false);   // the answer has been given, and a pinch now is a new question
  const shot = async (name, from) => { // from: [x, y, z, looking at x, y, z]
    if (from) { await J(v => { T.camera.position.set(v[0], v[1], v[2]); T.camera.lookAt(v[3], v[4], v[5]); T.camera.updateMatrixWorld(true); }, from); await W(250); }
    await p.screenshot({ path: path.join(out, name + '.png') }); };
  return { p, ctx, W, J, tap, pinch, lookAt, look, idle, shot };
}

async function suite(checks) {
  try { await checks(); } catch (e) { ok('ran to the end', false); console.error(e); }
  ok('no page errors', !errs.length, errs.length ? errs : undefined);
  if (browser) await browser.close();
  console.log(fails ? fails + ' FAILED' : 'all passed'); process.exit(fails ? 1 : 0);
}

module.exports = { skipped, suite, open, launch, ok, req, draw, errs, dir, out, origin, headset, find };
