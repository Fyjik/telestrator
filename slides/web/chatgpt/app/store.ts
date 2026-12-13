import {env} from 'cloudflare:workers'
import {empty, step, type Row} from './talk'

export const json = (d:unknown,status=200) =>
  Response.json(d,{status,headers:{'cache-control':'private,no-store'}})

export async function board(owner:string, action:string, args:Record<string,unknown>): Promise<Record<string,any>> {
  if (!owner) throw Error('Sign in to open your board.')
  const db = env.DB!
  if (action === 'probe') {
    // Confirm the schema exists, even before a new owner has a board.
    await db.prepare('SELECT rev FROM boards WHERE owner=?').bind(owner).first()
    return {connected:true,version:3}
  }
  for (let i=0; i<6; i++) {
    const row = await db.prepare('SELECT session,rev,data FROM boards WHERE owner=?').bind(owner).first<Row>()
    if (!row) {
      await db.prepare('INSERT OR IGNORE INTO boards VALUES(?,?,?,?)')
        .bind(owner,crypto.randomUUID(),0,JSON.stringify(empty())).run()
      continue
    }
    const {reply,write} = step(row,action,args,Date.now())
    if (!write) return {...reply, rev:row.rev}
    const result = await db.prepare('UPDATE boards SET data=?,session=?,rev=rev+1 WHERE owner=? AND rev=?')
      .bind(write.data,write.session,owner,row.rev).run()
    if (result.meta.changes === 1) return {...reply, rev:row.rev+1}
  }
  throw Error('Please try again.')
}

// Sleep between reads. Idle Work turns only check the revision, never the drawing history.
export async function wait(owner:string, rev:number, seconds:number) {
  const until = Date.now() + Math.min(10,seconds)*1000
  while (Date.now() < until) {
    await new Promise(resolve => setTimeout(resolve,700))
    const row = await env.DB!.prepare('SELECT rev FROM boards WHERE owner=?').bind(owner).first<{rev:number}>()
    if (row?.rev !== rev) return true
  }
  return false
}
