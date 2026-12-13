// Translate a couple of conveniences that the desktop Python server
// normally expands. Every result is a native operation of board.js.
type Op = Record<string,any>
export function expand(op:Op, icons:Record<string,string>): Op {
  if (op?.op === 'reply') {
    const text = String(op.text || '').trim().slice(0,180)
    return {pen:true,size:'large',fast:true,life:op.for ?? Math.max(6,4+text.length*.09),
      leave:'sink',card:'veil',at:op.near ? 'right of '+op.near : 'bottom',
      ...op,op:'add',kind:'text',text}
  }
  if (op?.op !== 'add' || op.kind !== 'icon') return op
  const name = String(op.name || '').toLowerCase().trim().replaceAll(' ','-')
  if (!Object.hasOwn(icons,name)) throw Error('Unknown Lucide name. Try another or draw it with art.')
  const stroke = typeof op.color === "string" && /^(#[a-f0-9]{6}|[a-z]+)$/i.test(op.color) ? op.color : 'ink'
  const svg = icons[name].replaceAll('currentColor',stroke)
  return {w:14, ...op, kind:'art',svg:"<svg viewBox='-1 -1 26 26'>"+svg+'</svg>'}
}
