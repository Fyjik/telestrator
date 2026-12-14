// Assemble an interactive Claude Artifact with Node 22.13+ and no packages.
// Put the page, board and teaching assets in a new folder. No live talks.
import {readFileSync, writeFileSync, mkdirSync, copyFileSync, existsSync, readdirSync} from 'node:fs'
import {join, resolve, dirname} from 'node:path'
import {stripTypeScriptTypes} from 'node:module'
import {fileURLToPath} from 'node:url'
import {guide} from '../chatgpt/guide.mjs'

if (!process.argv[2]) throw Error('Usage: node slides/web/claude/build.mjs <empty-directory>')
const here = dirname(fileURLToPath(import.meta.url))
const slides = resolve(here,'../..'), root = dirname(slides)
const dest = resolve(process.argv[2])
if (existsSync(dest) && readdirSync(dest).length) throw Error('Choose an empty folder. No files changed.')
const read = path => readFileSync(path,'utf8')
function copy(src, path) {
  const target = join(dest,path)
  mkdirSync(dirname(target),{recursive:true})
  copyFileSync(src,target)
}

let html = read(join(slides,'index.html'))
function patch(original, replacement) {
  if (html.split(original).length !== 2) throw Error('Review desktop change near '+original.slice(0,55))
  html = html.replace(original,()=>replacement)
}
patch('<title>live slides</title>',`<title>Telestrator Slides</title>
<meta name="claude:search" content="Tom illustrates while you speak or type. A live visual aid for a talk or class.">
<link rel="icon" href="data:,">
<script src="web.js"></script>`)
patch('  const L = { on: false', `  for (const key of ['stt','engine','go','see','clean','keep','private','mic','demo']) Q.delete(key);
  const L = { on: false`)
patch("const LOCAL = ['127.0.0.1', 'localhost', '[::1]'].includes(location.hostname)", 'const LOCAL = false')
patch("else if (e.key === 'l' && !L.demo) liveToggle();", '')
patch('    if (L.on === on ||', `    if (on && !TELE_WEB.dictation) return TELE_WEB.typeLine();
    if (on) L.wantMic = true;
    if (L.on === on ||`)
patch('    L.started = true;', `    if (!TELE_WEB.canStart()) return;
    L.wantMic = L.wantMic && TELE_WEB.dictation;
    L.started = true;`)
patch("  $('go').onclick = () => start();", "  TELE_WEB.bind(L);\n  $('go').onclick = () => start();")
patch('<button id="go">', '<button id="go" disabled>')
patch('Tom draws as you talk.', 'Getting the board ready…')
// Only one screen. Dictation needs the user's click, before any await.
const begin = html.indexOf("  $('show').onclick = () => {")
const end = html.indexOf('  async function full()',begin)
if (begin < 0 || end < begin) throw Error('Review presenter controls')
html = html.slice(0,begin) + `  $('show').onclick = () => {
    if (TELE_WEB.canStart()) { L.wantMic = false; start(); }
  };
  function checkStart() { TELE_WEB.opening(); }
` + html.slice(end)
patch('    if (!SEE && !L.clean) panelTimer = setInterval(panel, 700);', `    if (!SEE && !L.clean) panelTimer = setInterval(panel, 700);
    if (!L.wantMic) TELE_WEB.typeLine();`)
patch('const SR = window.SpeechRecognition || window.webkitSpeechRecognition;', 'const SR = TELE_WEB.Recognizer;')
patch('    clearInterval(L.dog); L.resAt','    if (TELE_WEB.dictation) return;\n    clearInterval(L.dog); L.resAt')
patch("navigator.sendBeacon?.('ear', JSON.stringify({pid:L.pid, off:true}))","post('ear', {pid:L.pid, off:true})")
patch('    if (L.ended) return null;',`    if (L.ended) return null;
    if (TELE_WEB.warning) return ['Tom paused', TELE_WEB.warning, 1];
    if (TELE_WEB.micHint) return ['mic paused', TELE_WEB.micHint, 1];
    if (!L.on && !L.wantMic) return null;`)
patch("const engine = L.how === 'live' ?", "const engine = TELE_WEB.dictation ? 'Claude dictation' : L.how === 'live' ?")
patch('Kept on this computer','In this tab until you reload')
patch('Share only Telestrator — Audience. Double-click there for full screen.', 'Share this tab. Close this panel before presenting.')
patch('check that Telestrator is still running in Terminal. if it stopped, open Start Telestrator.command again.', 'reopen this Artifact in Claude.')
html = html.replaceAll('check the Telestrator window in Terminal.', 'check your connection to Claude.')
patch('const op = f.op, age = elapsed - f.t;',`const op = f.op, age = elapsed - f.t;
    if (age < 0) {
      const talk = L.sid;
      setTimeout(() => {
        if (talk === L.sid && !L.ended) BOARD.apply(op, f.by);
      }, -age * 1000);
      return;
    }`)

// Reuse the Site's state machine and drawing validation, all in one script.
// No CDN, remote localhost, or browser-side package loader.
const shared = ['talk', 'marks'].map(name =>
  stripTypeScriptTypes(read(join(here,'../chatgpt/app',name+'.ts'))).replace(/^export /gm,''))
const data = {
  guideText: guide(read(join(slides,'tom/tom_brief.py')), 'claude'),
  icons: JSON.parse(read(join(slides,'lucide.json'))),
  welcome: JSON.parse(read(join(slides,'demos/welcome.json')))
}
const code = read(join(here,'web.js')).replace('/* bundled board */', () =>
  shared.join('\n')+'\nconst {guideText,icons,welcome} = '+JSON.stringify(data)+';\n')
mkdirSync(dest, {recursive:true})
writeFileSync(join(dest,'index.html'),html)
writeFileSync(join(dest,'web.js'),code)
for (const file of ['board.js','ink.js','presenter.js']) copy(join(slides,file),file)
for (const file of ['scribe.js','kit.js','props.js']) copy(join(root,file),file)
for (const [dir,pattern] of [['fonts',/\.(woff2|ttf)$/],['slides/looks',/\.(jpg|webp)$/]]) {
  for (const file of readdirSync(join(root,dir)).filter(f => pattern.test(f)))
    copy(join(root,dir,file),join(dir.split('/').at(-1),file))
}
for (const file of ['LICENSE','fonts/LICENSES.md','fonts/Lora-OFL.txt','slides/lucide-license.txt'])
  copy(join(root,file),'licenses/'+file.replaceAll('/','-')+'.txt')
console.log('Claude Artifact assembled in '+dest)
