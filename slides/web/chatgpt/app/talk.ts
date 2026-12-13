// One active talk per authenticated Site user. Offsets never move backwards,
// even when an old page or old speech falls outside the reconnect window.
type Mark = Record<string, any>
type Cue = { text: string, approach: string, look: string }
type Talk = {
  lines: string[], ink: Mark[], last: number, seen: number,
  times: number[], base: number, first: number, ended: boolean,
  mic: string, until: number, cue?: Cue, changed?: boolean, layout?: Mark
}
export type Row = {session: string, rev: number, data: string}
export const empty = (): Talk => ({
  lines: [], ink: [], last: 0, seen: 0, times: [], base: 0, first: 0,
  ended: false, mic: '', until: 0
})
const bytes = (x: unknown) => new TextEncoder().encode(JSON.stringify(x)).length
const ops = new Set('slide add edit draw erase clear title mark unmark link lead focus camera move hold look wipe fade calm tuck swap view show shed labels fill'.split(' '))
const kinds = new Set('text point big formula quote sketch art chart model steps timeline cycle group cite'.split(' '))
function validate(marks: Mark[]) {
  if (!Array.isArray(marks) || marks.length > 16 || bytes(marks) > 32000)
    throw Error('Break the drawing into smaller steps.')
  for (const m of marks) {
    if (!ops.has(m?.op) || (m.op === 'add' && !kinds.has(m.kind)))
      throw Error('Use a supported board operation and kind, such as add with kind art.')
    if (JSON.stringify(m).includes('__proto__')) throw Error('Choose a different ID.')
    if (m.after != null && (!Number.isFinite(m.after) || m.after < 0 || m.after > 30))
      throw Error('Use a delay of 0 to 30 seconds.')
    if (m.svg && /(javascript:|<script|<foreignObject|<image\b|data:|https?:\/\/|\bon\w+\s*=)/i.test(String(m.svg).replaceAll('http://www.w3.org/2000/svg','')))
      throw Error('Use self-contained drawings with no links or scripts.')
  }
}
function trimPages(t: Talk) {
  // Discard whole pages only. Active IDs and incremental strokes must survive.
  while (bytes(t.ink) > 256000) {
    const i = t.ink.findIndex((m, j) => j > 0 && m.op === 'slide')
    if (i < 0) throw Error('This page is full. Begin your next turn with a slide operation.')
    t.base += i
    t.ink.splice(0, i)
    t.times.splice(0, i)
  }
}
export function step(row: Row, action: string, a: Mark, now: number) {
  // Defaults keep boards made with the original rehearsal usable.
  const t: Talk = {...empty(), ...JSON.parse(row.data)}
  if (!t.times.length && t.ink.length) t.times = t.ink.map(() => 0)
  const session = row.session, seq = t.base + t.ink.length, spoken = t.first + t.lines.length
  const same = session === a.session
  const alive = !t.ended && t.last > 0 && now - t.last < 90000
  const status = () => ({
    author: alive ? 'Tom' : false, scribe: false, hand: alive ? 'listening' : 'waiting',
    ear: t.mic && now < t.until ? (t.mic === a.pid ? 'here' : 'other') : 'off',
    ended: t.ended, hasContent: !!(seq || spoken), session, tom_n: t.last
  })
  const read = (reply: Mark) => ({reply, write: null})
  const save = (reply: Mark, next = session) => ({
    reply, write: {session: next, data: JSON.stringify(t)}
  })
  if (action === 'status') return read(status())
  if (action === 'feed') {
    const from = same && Number.isSafeInteger(a.after) ? Math.max(0, a.after - t.base) : 0
    const frames = t.ink.slice(from).map((op,i) => ({op, by:'Tom', t:t.times[from+i]/1000}))
    frames.sort((a,b) => a.t-b.t)
    const feed = {sid: session, seq, instance:'site', elapsed:now/1000, ops:frames,
      status:status(), cap:spoken, hearing:t.lines.at(-1)}
    // Get the presenter's actual layout (not the projector's) on the next
    // poll. Ignore duplicate reports and layouts for earlier ink.
    let dirty = false
    if (same && feed.status.ear === 'here' && (a.listening === false || t.until - now < 8000)) {
      if (a.listening === false) t.mic = ''
      else t.until = now + 18000
      dirty = true
    }
    if (same && a.after === seq && a.layout && a.layout.seq === seq && bytes(a.layout) <= 2000 &&
        JSON.stringify(a.layout) !== JSON.stringify(t.layout)) {
      t.layout = a.layout
      dirty = true
    }
    return dirty ? save(feed) : read(feed)
  }
  if (action === 'turn' && (t.ended || (a.session && !same)))
    return read({ended:true, instruction:'This presentation has ended. Stop calling board_turn.'})
  if (!same && action !== 'turn') throw Error('The talk has changed. Refresh the board.')
  if (action === 'reset') {
    Object.assign(t, empty(), {cue:undefined, changed:false, layout:undefined})
    const next = crypto.randomUUID()
    return save({session:next}, next)
  }
  if (action === 'end' || action === 'resume') {
    t.ended = action === 'end'
    t.mic = ''
    t.last = 0
    return save({session, ended:t.ended})
  }
  if (t.ended && action === 'ear' && a.off) return read(status())
  if (t.ended) throw Error('Resume the talk first.')
  if (action === 'note') {
    t.cue = {text:String(a.text || '').slice(0,300), look:String(a.look || '').slice(0,32),
      approach:String(a.approach || '').slice(0,32)}
    t.changed = true
    return save({session})
  }
  if (action === 'ear') {
    if (!a.pid || typeof a.pid !== 'string') throw Error('Missing microphone identity.')
    if (a.off && t.mic !== a.pid) return read(status())
    t.mic = a.off ? '' : a.pid
    t.until = now + 18000
    return save(status())
  }
  if (action === 'say') {
    if (!a.typed && status().ear !== 'here') return read({ok:false,ear:status().ear})
    const line = String(a.text || '').trim()
    if (!line || line.length > 4000) throw Error('Try a shorter phrase.')
    t.lines.push(line)
    while (t.lines.length > 200 || bytes(t.lines) > 48000) {
      t.lines.shift()
      t.first++
    }
    return save({ok:true})
  }
  if (action !== 'turn') throw Error('Unknown action.')
  const marks: Mark[] = a.ops ?? []
  validate(marks)
  if (marks.length && (!same || a.after !== seq))
    throw Error('This board changed. Read it again with empty ops.')
  if (marks.length) {
    t.layout = undefined
    t.ink.push(...marks)
    t.times.push(...marks.map(m => now + (m.after || 0)*1000))
    trimPages(t)
  }
  const asked = same && Number.isSafeInteger(a.cursor) ? a.cursor : Math.min(t.seen, Math.max(0, spoken-3))
  let cursor = Math.max(t.first, Math.min(asked, spoken))
  const lines: string[] = []
  let length = 0
  while (cursor < spoken && length < 2800) {
    const line = t.lines[cursor++ - t.first]
    length += line.length
    lines.push(line)
  }
  const reply = {session, after:seq + marks.length, cursor, speech:lines.join('\n'),
    layout:t.layout?.seq === seq && !marks.length && (lines.length || !same || t.layout?.warnings?.length)
      ? t.layout : undefined,
    more:cursor < spoken || undefined, missed:asked < t.first || undefined,
    direction:(!same || t.changed) ? t.cue : undefined,
    recent_marks:(!same || a.after !== seq) ? t.ink.slice(-10).map(({op,kind,id,text}) =>
      ({op,kind,id,text:typeof text === 'string' ? text.slice(0,100) : undefined})) : undefined}
  t.seen = Math.max(t.seen, cursor)
  t.last = now
  t.changed = false
  return save(reply)
}
