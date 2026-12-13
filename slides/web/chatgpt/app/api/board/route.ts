import {board,json} from '../../store'
export async function POST(req:Request) {
  const uid = req.headers.get('oai-authenticated-user-id')
  if (!uid) return json({error:'Sign in to the site.'},401)
  if (!req.headers.get('content-type')?.startsWith('application/json') ||
      req.headers.get('sec-fetch-site') === 'cross-site') return json({},403)
  try {
    const a = await req.json() as any
    if (!['status','feed','ear','say','note','end','resume','reset'].includes(a.action)) return json({},400)
    return json(await board(uid,a.action,a))
  } catch(e) { return json({error:String(e)},400) }
}
