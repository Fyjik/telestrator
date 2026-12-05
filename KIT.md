# The kit

Ready-made things to draw, so that you spend your thought on what to teach and not on geometry. Every one is a go-to, none is a cage: mix them, bend them with their options, add your own strokes on top, or ignore them and draw from scratch with `sketch`. All of them are drawn with the pen, stroke by stroke, in the room.

## Placing things without thinking about it

- Positions and sizes everywhere are in fractions of the picture's WIDTH, across and down alike (see "Where things go" in WATCHER.md): the scene's bottom edge is at about v 0.56.
- Put `"subject": [u, v]` at the top of your answer: the thing you are talking about. Anything that needs room (a sketch, a chain, a graph, a note, a model) and has no `at` then finds its own place: the page looks at the picture, picks the calmest empty patch near the subject, keeps clear of the subject and of everything already drawn, and stays inside his view. Give `at` only when you want a particular spot. `"beside": [u, v]` finds room near some other point.
- A place is remembered by its **board**. Everything sent to the same board in one lesson lands in the same spot, so later steps add to the same drawing. A `sketch` uses the board `"main"` unless you name another; each ready-made tool uses a board of its own name. So a sketch built over four steps stays put, and a `graph` sent afterwards finds fresh room. Name a board (`"board": "b"`) to start a second drawing somewhere else. `"erase": "all"` on a step wipes the drawings and forgets the boards.
- A board you place yourself with `at` goes **beside** the thing, clear of it. If its edge would cut across the thing he asked about (your `subject`), the page slides it clear and may make it a little smaller, so leave the thing its own space when you choose `at`. To lay a drawing on the thing on purpose, centre it there or add `"over":true`.
- Words (`label`, `callout`, `point`) are still laid out automatically and kept off everything else.
- `"surface"`: `"wall"` (default, upright facing him), `"floor"` or `"table"` (lying flat), `"air"` (tilted to face him). `"turn": 35` swings a wall drawing to match a wall seen at an angle.
- Every item takes `"life": 6` (it fades by itself after that many seconds) and `"name": "word"`. `"erase": "all"` or `"erase": ["word", ...]`, at the top level of an answer or on a step, rubs out everything drawn so far or just the things named.
- Every item takes `color`: `"ink"` (the pen), `"accent"`, `"second"`, or a soft named colour (`red`, `green`, `blue`, `orange`, `pink`, `purple`, `white`, `cream`). The same names work for `stroke` and `fill` inside a sketch. Avoid neon hex colours. It also takes `w` (width as a fraction of the picture, usually 0.2 to 0.4), `t` (seconds after its step starts).

## Behind, in front of, and round the real thing

The glasses measure how far away things are, so every item sits at the real distance of whatever is at its spot. Any item also takes:

| Field | What it does |
|---|---|
| `"behind": true` | sits on whatever is behind the real thing there: the wall behind a lamp, the floor behind a chair. If nothing farther is measured, it sits a little behind the thing. |
| `"behind": 0.3` | sits that many metres behind the thing's surface |
| `"front": 0.3` | floats that many metres in front of it (`true` for a little in front) |

Things behind a real object stay visible through it, like an X-ray. Use this freely when it shows the idea: a reflector behind a bulb, pipes behind a wall, the far side of a mechanism, a halo behind a statue.

## Pointing things out

| Item | What it does |
|---|---|
| `{"type":"callout","at":[u,v],"r":0.07,"ry":0.09,"text":"Two words"}` | a hand-drawn loop with a name beside it. `r` half-width, `ry` half-height, both in fractions of the picture's width (equal values make a circle). No `text` for a bare loop. `"mark":"hoop"` stands a ring round the thing. |
| `{"type":"point","to":[u,v],"text":"Two words"}` | an arrow to a spot with words at its tail |
| `{"type":"trace","pts":[[u,v],[u,v],[u,v]],"text":"Two words"}` | the pen runs along a real edge or outline through your points, with the name at its end |
| `{"type":"corners","at":[u,v],"r":0.06,"ry":0.05,"text":"Two words"}` | four corner ticks round a thing, like a viewfinder, with the name beneath. Good for a framed or boxy thing. |
| `{"type":"radiate","at":[u,v],"r":0.04,"reach":1.5,"to":"him","color":"orange"}` | something given off by a thing (warmth, light, sound, a smell): rings that leave it, travel out into the room and thin away after `reach` metres. `to`: `"him"` (default: straight toward the wearer), `"up"`, `"down"`, `"left"`, `"right"` or `"all"`. `grow` (how much the rings widen, default 2.6), `speed` (seconds per trip), `n`, `life` |
| `{"type":"script","at":[u,v],"text":"cold air","size":1,"turn":30}` | one to three words written out by the pen in joined-up light, letter by letter, shading from the pen's colour into its accent (`at` is the middle of the words; `turn` stands it at an angle to him, in degrees, so it can run along a wall or away into the room). Small letters only (a to z, and `… . , ' ? ! -`); `"speed": 60` writes it quickly, for a longer line such as a question. For a name, a title over a drawing, one word that is the point. Not for sentences: use `label` or `note` for anything to be read at a glance |
| `{"type":"underline","at":[u,v],"w":0.12,"text":"Two words"}` | a quick double stroke under a thing (`at` is the middle of the stroke, just below the thing), with the name at its end |
| `{"type":"count","at":[[u,v],[u,v],[u,v]]}` | ticks like things off one by one, numbered |
| `{"type":"brace","from":[u,v],"to":[u,v],"text":"about 80 cm","side":"above"}` | a curly brace along a span |
| `{"type":"loupe","at":[u,v],"r":0.02,"svg":"...elements in a 200 by 200 space..."}` | a magnifying glass: a ring on a small detail, a big ring beside it with the detail drawn large, joined by two lines. Draw inside it with plain SVG elements and `<part>`s. |
| `{"type":"ruler","from":[u,v,d],"to":[u,v,d]}` | a graduated ruler along a real edge; the length is worked out from your distances and labelled "about". `unit`: `cm`, `m`, `in`, `ft`. |
| `{"type":"stamp","at":[u,v],"kind":"star"}` | a quick reaction beside a thing: `star`, `tick`, `cross`, `bang`, `question` |
| `{"type":"label","at":[u,v],"text":"Words","to":[u,v]}` | hand-lettered words at `at`; `to` joins them to the thing with a curved flick of the pen |
| `{"type":"area","pts":[[u,v],[u,v],[u,v],[u,v]],"color":"cream"}` | a soft filled patch over a real region (three or more corners, in order): light up a plate, a panel, a stretch of floor |
| `{"type":"circle","at":[u,v],"r":0.06,"ry":0.05}` | the plain ring round a thing (never drawn narrower than 0.03). `spot` is the same as a soft filled disc; `{"type":"x","at":[u,v]}` a cross: not this one |
| `{"type":"measure","from":[u,v],"to":[u,v],"text":"80 cm"}` | a dimension line between two points, with its figure |
| `{"type":"tip","show":"hand down"}` | a small moving picture of a gesture, played by the tutorial's own hand of light, for a word of advice about using the glasses: `pinch` (one quick pinch and the hand falls away), `hand down` (the hand dropping out of the view), `speak` (pinch held while a speech bubble fills), `circle` (pinch held and drawn round in a ring). It finds a place beside the subject, about arm's length away, and leaves by itself after a few seconds (`at`, `size`, `life` if you want otherwise). Only for that purpose |
| `{"type":"hoop","at":[u,v],"r":0.06}` | a ring of light with real thickness standing round the thing in the room (`spin`, `tilt`, `width`); `bubble` is a sphere of light round it, `beam` a shaft of light on it. None of the three has been used yet |

## Motion in the room

| Item | What it does |
|---|---|
| `{"type":"arrow","pts":[[u,v],[u,v],[u,v]]}` | an arrow along a path; or `from`/`to` with `bend` |
| `{"type":"stroke","pts":[...]}` | a freehand line: trace an edge, a load path, an outline |
| `{"type":"mover","pts":[...],"dur":2}` | one bright bead travelling a path, leaving a line |
| `{"type":"flow","pts":[...],"speed":2.4}` | soft streaks gliding along a path (`paths` for several): water in a pipe, current in a wire, traffic. `"beads":true` for round beads; `"line":false` hides the guide line |
| `{"type":"currents","at":[u,v],"w":0.15,"len":0.25,"dir":"up","n":5,"life":6}` | air or heat drifting from a place: several swaying streams starting along a line `w` wide at `at` and travelling `len` in `dir`. `"fan":1` spreads them; `"sway"` sets the waver. Warm air over a radiator, a draught under a door, steam, smoke |
| `{"type":"rays","at":[u,v],"n":7,"len":0.1,"spread":120,"dir":"up"}` | beads streaming out from a point: light, heat, sound, sparks. `dir` is `up`, `down`, `left`, `right` or degrees anticlockwise from right; `spread` is the width of the fan (360 for all round); `"wavy":true` makes them waver like heat |
| `{"type":"wave","from":[u,v],"to":[u,v],"amp":0.03,"cycles":3,"chop":0.4}` | a travelling wave; `chop` flattens the start of each half-cycle, as a dimmer does |
| `{"type":"sweep","pivot":[u,v],"tip":[u,v],"angle":85,"axis":"up"}` | how a thing swings: a ghost edge turning about its hinge, tracing its arc. `axis`: `up` (door), `view` (wheel, lever), `right` (lid) |
| `{"type":"orbit","at":[u,v],"r":0.08,"tilt":20,"beads":2}` | beads circling a thing on a ring |
| `{"type":"arc","from":[u,v,d],"to":[u,v,d],"height":0.3}` | a throw, a jet, a bounce: a true arc through the room with a ball travelling it |
| `{"type":"drops","from":[u,v],"len":0.15,"every":1.6,"color":"cream"}` | drips: a drop swells at `from`, falls straight down the real room and splashes, again and again, with a small sound. `to` gives the landing spot instead of `len`; with neither, the drop falls to the real floor or table below when the glasses have found one; `n` up to 4 drops in rotation. Wax, a leaking tap, rain off an edge, sweat, condensation |


`stroke`, `arrow`, `mover` and `flow` also take `"at":[u,v]` with `"local":[[x,y,z],...]` in metres round that point (x right, y up, z toward him), for anything that curves through space. In `local`, a height may be the word `"ceiling"` or `"floor"` (`[0,"ceiling",1.4]`: on the real ceiling, 1.4 m toward him from the thing), and a whole point may be `"me"`: just in front of his face, so a thing is seen to reach him. `"me"` also works among picture points (`"pts":[[u,v],"me"]`) and as an `arc`'s `to`. The ceiling is taken as 2.5 m above the floor; `"ceiling_m": 3` at the top of the answer says otherwise.

**On the floor, at a real size.** `{"type":"sketch","at":"floor","metres":2,"svg":"..."}` lays the drawing flat on the floor in front of him, `metres` wide (its height follows the `viewBox`), top edge away from him, starting a step ahead of his feet (`"ahead": 2.5` moves its middle that many metres away). Groups with `data-z` stand up off the floor by that many drawing units: a net, a wall, a figure. With `metres` any sketch, on any surface, is that wide in the real room whatever its distance. To make something travel over a floor drawing, give a `stroke`, `arrow`, `mover` or `flow` the same anchor: `{"type":"mover","at":"floor","ahead":2.5,"local":[[-0.6,0,0.4],[0,0.9,0],[0.6,0,-0.4]]}` starts from the middle of a floor drawing that has `"ahead":2.5` (x to his right, y up from the floor, z toward him), so give both the same `ahead`.

## Ready-made drawings (each one line)

These are mostly hand-lettered words and numbers arranged on the wall. He likes the lettering; what he disliked was boxes and the same card every time. So use them when words, a quantity, a sequence or a comparison really are the point: sometimes one small one as an extra, sometimes a whole answer built from them, often none. They place themselves beside the subject. Each accepts `"extra": "<svg elements>"` to add your own strokes on top, in the drawing space given.

| Item | For | Space |
|---|---|---|
| `{"type":"chain","links":["push past centre",["spring flips","stored push"],"contacts shut"]}` | one thing leading to the next: hand-lettered words joined by drawn arrows, appearing one by one. Keep each link to two or three words. | 300 wide, or 170 when stacked |
| `{"type":"cycle","stages":["evaporates","condenses","falls","runs off"]}` | anything that goes round: a bead circles the loop | 300 x 236 |
| `{"type":"layers","bands":[["paint","0.1 mm"],["plaster","2 cm"],["lath"]],"explode":true}` | a cross-section in bands; `explode` lifts them apart toward him | 300 wide |
| `{"type":"bars","title":"Heat into the room","rows":[["open fire",10,"10%"],["stove",75,"75%"]],"mark":1}` | quantities side by side; `mark` highlights a row | 300 wide |
| `{"type":"gauge","min":0,"max":240,"value":120,"label":"mains","unit":"V"}` | one number on a dial; the needle swings to it | 300 x 180 |
| `{"type":"seesaw","left":["cost",3],"right":["benefit",5]}` | a trade-off or leverage: the beam tips toward the heavier | 300 x 180 |
| `{"type":"share","pct":37,"label":"of the heat reaches you"}` | a share of a whole | 300 x 168 |
| `{"type":"versus","left":["Wood","tall flame","deep box"],"right":["Coal","low glow","shallow grate"]}` | two things compared, row by row | 300 wide |
| `{"type":"tree","root":"door locks","children":["warded","lever",["pin tumbler",["Yale, 1861"]]]}` | kinds of a thing, parts of a whole, a lineage | 300 wide |
| `{"type":"timeline","points":[["1790s","Rumford"],["1850s","coal grates"]],"now":1}` | what came when | |
| `{"type":"graph","x":"year","y":"price of light","pts":[[1800,100],[1900,8],[2000,0.2]],"mark":[1900,8,"electric bulb"]}` | a hand-drawn curve. Only draw a shape you actually know. | |
| `{"type":"formula","text":"F = k x","notes":[["k","how stiff the spring is"],["x","how far you push"]]}` | a relation written large, with what each symbol means | 300 wide |
| `{"type":"note","title":"Why it snaps","lines":["The spring stores your push.","Past centre it lets go at once."]}` | a few handwritten lines on the wall, when words are the right thing | 300 wide |
| `{"type":"figure","at":[u,v,d],"h":1.75}` | a stick figure of a known height standing at a spot (`at` is where its feet are), for scale. Make it small (`"h":0.12` on a table) and give it `"act"` to bring it to life: `flinch` (jerks back each time a drop lands, when it shares `every` with some `drops`), `jump`, `sway`, `nod`. `"text"` puts a word beside it. | |
| `{"type":"model","light":true,"parts":[...],"swing":25,"animate":[...]}` | a thing built in three dimensions, standing in the room. With `"light": true` (prefer it) every part is drawn in lines of light like everything else: its edges, its axis, its coil; without it the parts are plain solids. Place it with `"at":[u,v]` (or `[u,v,d]`); left out, it finds room beside the subject. Parts: `{"kind":"box","size":[w,h,d],"pos":[x,y,z],"rot":[rx,ry,rz],"color":"#39b0ff"}` in metres, measured from the model's own middle (a `sphere` takes one radius or `[rx,ry,rz]`; `cylinder`, `capsule` and `cone` take `[radius,length]` and stand along y; a `ring` takes its radius), kinds `box`, `sphere`, `cylinder`, `capsule` (a thin one is a rod), `cone`, `ring`, `plane`, and `spring` (a real coil: `"size":[radius,length]`, `coils`). Give a part a `name`, and `"about":[x,y,z]` if it turns on a pin there. Moving parts: `"animate":[{"part":"lever","rot":[0,0,-44],"snap":true,"dur":1.5},{"part":"spring","scale":[1,0.6,1]}]` (`rot` in degrees, `move` in metres, `scale` as factors; there and back, or `"loop":false` once, `true` round and round; `snap` hesitates and jumps). `scale` enlarges the whole; `swing` (degrees) rocks it gently so its depth shows, `spin` turns it, `bob` floats it. | |

## Drawing your own: `sketch`

`{"type":"sketch","w":0.45,"svg":"<svg viewBox='0 0 300 220'>...</svg>","animate":[...]}`

Every `path`, `line`, `polyline`, `polygon`, `rect`, `circle` and `ellipse` is drawn with the pen in the order you wrote it; `text` becomes hand lettering. Write the elements in the order you will talk about them.

- Draw big and bold: fill the `viewBox` to its edges, a few strokes, each one meaning something. Lines are the pen colour unless you give `stroke` (`accent`, `second`, or a hex); `stroke-width` 4 is normal for the main lines of a teaching drawing, 2.5 for fine ones; `stroke-dasharray` makes a dashed line for a casing or a hidden edge; `fill` tints a closed shape. Text at `font-size` 20 to 26 in a 300-wide space, and only a word or two.
- It must be well-formed: every tag closed, single quotes round attribute values, `and` not `&`.
- A handful of elements per step, drawn true: parts that meet where they should, labels beside their parts.
- To add to a drawing in a later step, send another `sketch` with the same `w` and `viewBox` (and the same board): the new strokes land on the same drawing.
- `data-t='1.5'` on an element sets when it starts, in seconds; `data-z='20'` on a group lifts it off the surface toward him, for layered mechanisms.
- **Moving parts:** wrap them in `<g id='name'>` and add `"animate":[{"id":"name","rotate":[0,40],"about":[x,y],"dur":1.2}]`. Also `"move":[dx,dy,dz]` and `"scale":[1,1.4]`, in drawing units; rotation is clockwise in degrees about `about`, and scaling grows from `about` too (the middle of the whole drawing if you give none, so give it). It goes there and back unless `"loop":false` (once) or `true` (round and round: a `move` then starts again from the beginning each time, though for anything that flows the `beads` part below does it in one element, along any path). `"snap":true` hesitates and then jumps, as a sprung part does. The group you animate must be in the same `sketch` item as the `animate`: to move something drawn in an earlier step, draw it again (same place, with its `id`) in the step that moves it.

### Parts: components you do not have to draw

Inside any sketch (or `loupe`, or `extra`), write `<part name='spring' from='160,150' to='160,196'/>` and a well-proportioned component is drawn there. Give a part an `id` to animate it. Points are `'x,y'`.

| Part | Attributes |
|---|---|
| `spring` | `from`, `to`, `coils`, `w` |
| `pivot` | `at`, `r`, `stand='1'` for a support under it |
| `lever` | `from`, `to`, `w` |
| `gear`, `wheel` | `at`, `r`, `teeth` or `spokes` |
| `weight` | `at`, `s`, `label` |
| `rope` | `from`, `to`, `sag` |
| `hinge` | `at`, `h` |
| `box` | `x`, `y`, `w`, `h`, `label`: a dashed casing with a title |
| `ground`, `hatch` | `x`, `y`, `w` (and `h`): a ground line, a hatched solid such as a wall in section |
| `arrow`, `dim` | `from`, `to`, `bend`, `label`: an arrow; a double-headed dimension |
| `battery`, `bulb`, `resistor`, `contacts`, `bolt` | `at` (or `from`/`to`); `contacts` takes `gap`, or `closed='1'` |
| `beads` | `along` (`'40,96 248,96 248,190'` for corners, or an SVG path `'M40 96 C..'` for curves), `n` (how many, 5), `dur` (seconds for one trip, 2.4), `r` (5.5): beads of light that travel the path round and round by themselves, no `animate` needed. Current in a wire, water in a pipe, air round a room, blood, traffic, a signal. Fewer and slower beads (`n='2' dur='6'`) beside many fast ones is how "a flood" and "a trickle" are shown |
| `flame`, `drop`, `sun`, `wave` | `at`, `s` or `r`; `wave` takes `from`, `to`, `amp`, `cycles` |
| `person`, `eye` | `at`, `h` or `s` |
| `star`, `tick`, `cross`, `spiral` | `at`, `r` or `s` |

All take `color`. Example, a sprung lever in six short elements:

`<svg viewBox='0 0 300 220'><part name='box' x='70' y='40' w='160' h='160' label='inside'/><part name='lever' id='arm' from='150,120' to='118,44'/><part name='pivot' at='150,120'/><part name='spring' from='160,150' to='160,196'/><text x='170' y='124'>pin</text><text x='176' y='180' fill='second'>spring</text></svg>`

## Sound and music

Three kinds, each a field on a step (or on a single answer). All are quiet and sit under your voice.

- `"sfx"`: a small synthesised sound, instant: `click`, `snap`, `pop`, `tick`, `tap`, `knock`, `ding`, `chime`, `sparkle`, `whoosh`, `wind`, `swell`, `spark`, `zap`, `hum`, `rise`, `fall`, `bubble`, `drip`, `splash`, `thud`, `bounce`, `heartbeat`, `creak`. `"sfx_at": 1.2` sets the second within the step (it times a `motif` too).
- `"motif"`: a short musical phrase composed for this and played on real instruments: `wonder` (a harp run finishing high on a celesta), `reveal` (here it is), `past` (a harpsichord and a music box: long ago), `suspense` (three low plucks and a held breath), `playful` (a skip and a hop), `calm` (one piano note over a warm chord), `grand` (low strings opening wide), `sad` (a small falling sigh), `yes`, `done`.
- `"tune"`: your own. `"tune": "kalimba D5 F#5 A5:2"` plays those notes in order; a note is a letter, an optional `#` or `b`, and an octave; `:2` makes it last two beats (one if left out), `r` is a rest, `+` joins notes into a chord (`D4+A4`). Several lines sound together: `"tune": ["harp D4 A4 D5 F#5:3", "cello D2:6"]`. For a different pace: `{"parts": [...], "beat": 0.3}` (seconds a beat; 0.24 if left out). Instruments: `kalimba`, `celesta`, `glock`, `musicbox`, `marimba`, `xylo`, `harp`, `pizz`, `piano`, `harpsichord`, `guitar`, `flute`, `clarinet`, `cello`, `strings`. Keep it to a phrase: a handful of notes says more than a melody, and it should end before your line does.

## When something is wrong

`draw.sh` checks each answer and prints `warnings` in plain words: a point outside the picture, an unknown item or part, SVG that is not well-formed, a spoken line that is too long or padded, a crowded sketch. The answer is still sent. Read them, and do not repeat the mistake in the next answer.

## Adding to the kit

The ready-made drawings and parts live in `kit.js`: each is one small function that writes SVG. A new one is a new function there; nothing else needs to change.
