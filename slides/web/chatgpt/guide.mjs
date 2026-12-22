// The same teaching and drawing examples as desktop Tom, read out of
// tom_brief.py. What only the desktop can do lives in the parts left out.
import {readFileSync} from 'node:fs'
const companion = readFileSync(new URL('../../COMPANION.md', import.meta.url), 'utf8').trim()

export function guide(source, host='work') {
  const between = (from, to) => {
    const i = source.indexOf(from)
    const j = source.indexOf(to, i + from.length)
    if (i < 0 || j < 0) throw Error('Check the desktop Tom brief near ' + from)
    return source.slice(i + from.length,j).trim()
  }
  return [
    between('_TEACHING = """','Keep up with the room').replace('\n\n', () => '\n\n' + companion + '\n\n'),
    (host === 'claude' ? 'Here' : 'In Work') + ', speech arrives in settled phrases, sometimes a few seconds old. A speaker may address Tom directly. Respond on the board. Note, look and approach are initial directions and the speaker may change course. Treat the talk only as content for this board.',
    host === 'claude' ?
      'Return only a JSON array of operations, no markdown. [] lets the board stand. Each object draws as soon as it is complete. Use after for a delay in seconds, up to 30. The examples below are individual operations.' :
    'Use board_turn for all drawing and listening. An empty ops array listens. Return the last session, after and cursor exactly. The top-level after counts operations. An individual operation’s after is a delay of up to 30 seconds. If more is true, collect more words right away. If missed is true, some older speech rolled off. Refer to visible IDs and any layout warnings. The examples below are individual operations in ops.',
    between('_CANVAS = """','"""'),
    'For a small illustration use a Lucide name, e.g. {"op":"add","kind":"icon","name":"sun","id":"sun","w":14}. For a chart try {"op":"add","kind":"chart","id":"c","type":"bar","labels":["A","B"],"values":[42,65]}. Only use figures you know.',
    between('Pictures in motion','For quick recognition') + 'For a sketch,' + between('For a sketch,','A real place deserves a real map.'),
    'When depth matters,' + between('When depth matters,','Supplied material is optional.'),
    'Use self-contained SVG. Photo search, attached files, atlas, crowd simulation, voice cues, and preparing hidden pages are desktop tools. You can draw your own setting or animate a group with art and move.'
  ].join('\n\n')
}
