import test from 'node:test'
import assert from 'node:assert/strict'
import {empty,step} from './app/talk.ts'

function board(data = empty()) {
  let row = {session:'talk',rev:0,data:JSON.stringify(data)}
  let now = 100000
  return {
    tick(ms) { now += ms },
    read() { return JSON.parse(row.data) },
    call(action,args={}) {
      const result = step(row,action,{session:row.session,...args},now)
      if (result.write) row = {...result.write,rev:row.rev+1}
      return result.reply
    }
  }
}

test('an hour of speech, drawings and pauses past the old rehearsal caps', () => {
  const b = board()
  let cursor = 0, after = 0
  for (let i=0;i<720;i++) {
    b.tick(5000)
    const text = 'A long talk. '.repeat(8) + i
    b.call('say',{typed:true,text})
    const ops = i % 10 ? [] : [{op:'slide',title:String(i)},
      {op:'add',id:'sky',kind:'art',svg:"<svg viewBox='0 0 320 120'>" + ' '.repeat(4750) + '</svg>'}]
    const r = b.call('turn',{after,cursor,ops})
    assert.equal(r.speech,text)
    assert.equal(r.cursor,++cursor)
    assert.equal(r.after,after+ops.length)
    const f = b.call('feed',{after})
    assert.deepEqual(f.ops.map(frame=>frame.op),ops)
    after = r.after
  }
  assert.ok(b.read().first > 0 && b.read().base > 0)
  const join = b.call('feed',{after:0})
  assert.equal(join.ops[0].op.op,'slide')
  assert.equal(join.seq,after)
  assert.equal(b.call('turn',{cursor:0}).missed,true)
})

test('an idle illustrator can reconnect with the last cue and recent context', () => {
  const b = board()
  b.call('note',{text:'Young audience',approach:'pictures'})
  b.call('say',{typed:true,text:'Gravity'})
  const a = b.call('turn',{session:undefined})
  assert.equal(a.direction.approach,'pictures')
  assert.equal(b.call('status').author,'Tom')
  b.tick(40000)
  assert.equal(b.call('status').author,'Tom')
  b.tick(51000)
  assert.equal(b.call('status').author,false)
  const r = b.call('turn',{session:undefined})
  assert.equal(r.speech,'Gravity')
  assert.equal(r.direction.text,'Young audience')
})

test('repeated submissions, end, resume and a stale chat after a new talk', () => {
  const b = board()
  const ops = [{op:'title',text:'First talk'}]
  b.call('turn',{after:0,ops})
  assert.throws(()=>b.call('turn',{after:0,ops}))
  b.call('end')
  assert.equal(b.call('ear',{pid:'old',off:true}).ear,'off')
  assert.equal(b.call('turn',{after:1,ops}).ended,true)
  assert.throws(()=>b.call('say',{typed:true,text:'late'}))
  b.call('resume')
  assert.equal(b.call('turn').after,1)
  b.call('reset')
  assert.equal(b.call('turn',{session:'talk',after:0,ops}).ended,true)
  assert.throws(()=>b.call('say',{session:'talk',typed:true,text:'late'}))
  assert.equal(b.call('turn').after,0)
})

test('a projector never claims the microphone, and only its owner renews the lease', () => {
  const b = board()
  b.call('ear',{pid:'a'})
  b.tick(15000)
  assert.equal(b.call('feed',{pid:'b'}).status.ear,'other')
  assert.equal(b.call('say',{pid:'b',text:'No'}).ok,false)
  assert.equal(b.call('feed',{pid:'a'}).status.ear,'here')
  b.tick(10000)
  assert.equal(b.call('say',{pid:'a',text:'Hello'}).ok,true)
  b.tick(20000)
  assert.equal(b.call('status',{pid:'b'}).ear,'off')
})

test('older rehearsal rows, including ink, can still be opened', () => {
  const b = board({lines:['Welcome'],ink:[{op:'title',text:'Hello'}],last:0,seen:0})
  assert.equal(b.call('feed').ops[0].op.text,'Hello')
  assert.equal(b.call('turn').speech,'Welcome')
  assert.throws(()=>b.call('turn',{after:1,ops:[{op:'add',kind:'art',svg:'<script/>'}]}))
})

test('recovery drains a backlog in order, then waits without skipping a line', () => {
  const b = board()
  const lines = Array.from({length:50},(_,i)=>String(i).padEnd(150,'w'))
  for (const text of lines) b.call('say',{text,typed:true})
  const result = []
  let r = {cursor:0}
  do {
    r = b.call('turn',{cursor:r.cursor})
    result.push(...r.speech.split('\n'))
  } while (r.more)
  assert.deepEqual(result, lines)
  assert.equal(b.call('turn',{cursor:r.cursor}).speech,'')
})

test('Tom gets feedback on the current drawing, with stale reports ignored', () => {
  const b = board()
  b.call('turn',{after:0,ops:[{op:'title',text:'First talk'}]})
  const layout = {seq:1, visible:['a'], warnings:['overlap']}
  b.call('feed',{after:1,layout})
  assert.deepEqual(b.call('turn').layout,layout)
  b.call('turn',{after:1,ops:[{op:'slide'}]})
  b.call('feed',{after:1,layout})
  assert.equal(b.call('turn').layout,undefined)
})

import {guide} from './guide.mjs'
import {readFileSync} from 'node:fs'
import {expand} from './app/marks.ts'
const asset = file => readFileSync(new URL('../../'+file,import.meta.url),'utf8')
const icons = JSON.parse(asset('lucide.json'))

test('desktop teaching and examples travel with the Site and match the web vocabulary', () => {
  const brief = guide(asset('tom/tom_brief.py'))
  assert.match(brief,/You are Tom/)
  assert.doesNotMatch(brief,/\baddressed_to_you\b|"op":"cue"|"kind":"map"/)
  const examples = brief.split('\n').filter(s => s.startsWith('{')).map(s => expand(JSON.parse(s),icons))
  assert.ok(examples.length > 25)
  for (const op of examples) board().call('turn',{after:0,ops:[op]})
})

test('ordinary teaching text and artwork have separate validation', () => {
  const b = board()
  const ops = [{op:'add',kind:'formula',text:'one = 1'},
    {op:'add',kind:'text',text:'Data: 42% of orbits',card:'ticket'},
    expand({op:'add',kind:'icon',name:'sun'},icons),
    expand({op:'reply',text:'Yes, still here.'},icons)]
  b.call('turn',{after:0,ops})
  assert.equal(b.read().ink[2].kind,'art')
  assert.ok(b.read().ink[3].life>0)
  assert.throws(()=>expand({op:'add',kind:'icon',name:'toString'},icons))
  assert.throws(()=>b.call('turn',{after:4,ops:[{op:'add',kind:'art',svg:'<svg onload="bad()"/>'}]}))
})

test('timed reveals use one clock across presenter, projector and late joins', () => {
  const b = board()
  const ops = [{op:'title',text:'Late',after:3},{op:'add',kind:'text',text:'Early'}]
  b.call('turn',{after:0,ops})
  const live = b.call('feed',{after:0})
  assert.deepEqual(live.ops.map(o => o.t - live.elapsed),[0,3])
  b.tick(5000)
  const late = b.call('feed',{after:0})
  assert.deepEqual(late.ops.map(o => o.t - late.elapsed),[-5,-2])
})
