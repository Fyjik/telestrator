// Run from a checkout of Fyjik/telestrator. The destination is the user's
// own Vinext Site starter, with its original identity and runtime.
import {readFileSync, writeFileSync, existsSync, cpSync, mkdirSync, readdirSync} from 'node:fs'
import {resolve, dirname, join} from 'node:path'
import {guide} from './guide.mjs'
import {fileURLToPath} from 'node:url'

const src = dirname(fileURLToPath(import.meta.url))
const slides = resolve(src, '../..')
const root = resolve(slides, '..')
if (!process.argv[2]) throw Error('Usage: node install.mjs /path/to/dedicated-site')
const dest = resolve(process.argv[2])
const read = f => readFileSync(f,'utf8')
const hosting = join(dest,'.openai/hosting.json')
const config = JSON.parse(read(hosting))
const home = read(join(dest,'app/page.tsx'))
const existing = existsSync(join(dest,'app/mcp/route.ts')) &&
  read(join(dest,'app/mcp/route.ts')).includes("name:'board_turn'")
if (config.static || config.r2 || (config.d1 && config.d1 !== 'DB') ||
    !existsSync(join(dest,'app/chatgpt-auth.ts')) ||
    (!existing && (config.d1 || readdirSync(join(dest,'drizzle')).some(f => f.endsWith('.sql')) ||
      !home.includes('const sidebarWidths') || existsSync(join(dest,'app/mcp')))))
  throw Error('Use a fresh, dedicated Vinext starter or your existing Telestrator Site.')

// Apply only web-specific wording and startup hooks. Fail loudly on a
// desktop change instead of silently shipping a broken connection.
let html = read(join(slides,'index.html'))
function patch(from, to) {
  if (html.split(from).length !== 2) throw Error('Review Slides change near: ' + from)
  html = html.replace(from, () => to)
}
patch('<script src="presenter.js"></script>', read(join(src,'ui/connect.html')) +
  '<script src="presenter.js"></script>\n<script src="site.js"></script>')
patch('<title>live slides</title>','<title>Telestrator Slides</title><link rel="icon" href="data:,">')
patch('<div id="more">','<div id="more"><button id="newTalk" hidden>new talk</button>')
patch('<button id="finish"', '<button id="reconnect" hidden>Connect Tom</button><button id="finish"')
patch("const LOCAL = ['127.0.0.1', 'localhost', '[::1]'].includes(location.hostname)", 'const LOCAL = false')
patch('  const L = { on: false', "  for (const key of ['keep','stt','engine','see','private']) Q.delete(key);\n  const L = { on: false")
patch("else if (e.key === 'l' && !L.demo) liveToggle();", '')
patch("navigator.sendBeacon?.('ear', JSON.stringify({pid:L.pid, off:true}))","Site.release(L.pid)")
patch("if (on && L.ended) life?.begin(true);", "if (on && L.ended) { $('finish').click(); return; }")
patch("if (L.started && !L.on && !L.auto && st.ear !== 'other'", "if (L.started && !L.on && !L.viewOnly && !L.auto && st.ear !== 'other'")
patch('    L.started = true;', '    if (!Site.ready(L)) return;\n    L.started = true;')
patch("if (hello && !met", "if (hello && Q.has('welcome') && !met")
patch("if (st.ear === 'other' && L.wantMic) {", "setTimeout(checkStart, 3000);\n      if (st.ear === 'other' && L.wantMic) {")
patch("hint.textContent = 'Waiting for Tom. If this stays here, ask your assistant to connect Tom to this board.';",
  "hint.textContent = st.ended ? 'Press start to resume, or choose new talk.' : 'Press start to connect Tom in ChatGPT Work.';")
patch('        setTimeout(checkStart, 2500);','')
patch('Ask your assistant to start Telestrator again.', 'Sign in to the Site and reload.')
patch('check that Telestrator is still running in Terminal. if it stopped, open Start Telestrator.command again.', 'check your internet connection and sign in to the Site again.')
patch('ask your assistant to connect Tom to this board. You can keep talking.', 'open status and choose Connect Tom to continue in Work.')
html = html.replaceAll('check the Telestrator window in Terminal.', 'check the Work chat.')
patch('Kept on this computer', 'Recent words and pages saved on this Site')
patch('    if (presenter && (!L.auto', '    if ((presenter || (!L.auto && !L.clean && !L.wantMic && !L.otherScreen)) && (!L.auto')
patch("        L.viewOnly = true;", "        L.viewOnly = true; L.otherScreen = true;")

patch('const op = f.op, age = elapsed - f.t;', `const op = f.op, age = elapsed - f.t;
    if (age < 0) {
      const talk = L.sid;
      setTimeout(() => {
        if (talk === L.sid && !L.ended) BOARD.apply(op, f.by);
      }, -age * 1000);
      return;
    }`)
const instructions = guide(read(join(slides,'tom/tom_brief.py')))
const pen = join(dest,'public/pen')
mkdirSync(pen,{recursive:true})
for (const f of ['app','db','drizzle']) cpSync(join(src,f),join(dest,f),{recursive:true})
for (const f of ['scribe.js','kit.js','props.js','fonts','LICENSE'])
  cpSync(join(root,f),join(pen,f),{recursive:true})
for (const f of ['board.js','ink.js','presenter.js','looks'])
  cpSync(join(slides,f),join(pen,f),{recursive:true})
writeFileSync(join(dest,'app/guide.json'),JSON.stringify(instructions))
cpSync(join(slides,'lucide.json'),join(dest,'app/lucide.json'))
cpSync(join(slides,'lucide-license.txt'),join(pen,'lucide-license.txt'))
cpSync(join(slides,'demos/welcome.json'), join(pen,'welcome.json'))
cpSync(join(src,'ui/site.js'), join(pen,'site.js'))
writeFileSync(join(pen,'index.html'), html)
config.d1 = 'DB'
config.capabilities = [...new Set([...(config.capabilities || []), 'mcp'])]
writeFileSync(hosting, JSON.stringify(config,null,2)+'\n')
console.log('Slides installed. Build and publish the private Site with Sites.')
