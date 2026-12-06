# The kit

Everything you can draw and play, so that you spend your thought on what to teach and not on geometry. Every ready-made thing is a head start and none is a cage: mix them, bend them with their options, add your own strokes on top, or ignore them and build from scratch. Everything is drawn with a pen of light, stroke by stroke, in the room.

## The palette, and when each part of it shines

Different things suit different situations. Let the subject choose, and expect the choice to differ from last time.

- **In the room itself**: paths in metres through the air, things on the floor at real size, models standing beside the real thing or at arm's length. What these glasses can do that nothing else can; the first place to look (next section).
- **Built things**: a `model` in lines of light, from forty ready-made objects and from free shapes, with parts that really move. Best for mechanisms, insides, anything small and lovely, anything your words name.
- **Motion**: `air`, `flow`, `radiate`, `currents`, `rays`, `drops`, `sweep`, `orbit`, `arc`, `mover`, `wave`. Use the motion that fits: warmth, light or sound given off is `radiate`; air, steam or smoke, `air`; something travelling a route, `flow`; falling, `drops`; a swing or a turn, `sweep` or `orbit`. He noticed the same streaks being used for everything.
- **The pen on the real thing**: `circle`, `callout`, `point`, `trace`, `corners`, `underline`, `brace`, `hoop`, `area`, `ruler`, `stroke`. The telestrator proper, for when the thing itself holds the answer and he needs to be shown where to look.
- **A drawing that grows**: a `sketch` over several steps, with moving `<part>`s; `loupe`; `layers`. For what has no place in the room, or is clearest flat.
- **Words**: `label`, `script` (a word or two written out in joined-up light as he watches), `note`, `chain`, `timeline`, `versus`, `tree`, `formula`. He likes the lettering a great deal and disliked boxes. Sometimes plenty of words well laid out is right; sometimes one small tag beside a part; sometimes none.
- **A story with people in it**: `figure`s that act, a `person`, coins or goods moving between them along a `flow`, a price that changes. For money, rules, incentives, history.
- **A number made visible**: `gauge`, `share`, `seesaw`, `graph`, `measure`, `bars`. Only for numbers you actually know.
- **Sound and music**: `sfx` on the event itself, a `motif` at the turn, a `tune` of your own, an `under`score for a long demonstration (last section but two).
- **Light**: six pens (`style` in WATCHER.md), each a different light and a different hand.

Mix them: a good longer answer often moves between the pen on the thing, something built beside it and back to the thing. And invent: `sketch` draws anything you can describe as lines, `model` anything you can build from curves and solids, `tune` and `tone` anything you can hear, and nobody has yet used a tenth of what they can do.

## In the room, in three dimensions: reach for this first

He stands in a real room wearing the glasses, and everything you draw is really there in it, at a real distance and a real size, and he can look round and up and down at it. A picture point `[u,v]` only says where a thing in the photo is. To draw **in the room** you work in metres, and it takes one extra field:

| You want | Write |
|---|---|
| a path through the air from a real thing | `"at":[u,v],"local":[[0,0,0],[0,0.6,0.5],[0.4,0.2,1.2]]` on a `stroke`, `arrow`, `mover` or `flow`: metres from that thing, **x to his right, y up, z toward him** |
| a path that starts somewhere other than a thing in the picture | the anchor may be a room word: `"at":"me","local":[[0.3,0,0],[0,2,-4],[0,"floor",-9]]` leaves from beside him (a throw, a breath, his voice); `"at":"floor","ahead":2` starts on the floor ahead; `"at":"ceiling"` on the ceiling. `"off"` shifts the anchor. Negative z is away from him |
| ... that reaches him | end the path with `"me"`: `"local":[[0,0,0],"me"]` (also among picture points, `"pts":[[u,v],"me"]`, and as an `arc`'s `to`) |
| ... that goes by way of the ceiling or the floor | a height may be a word: `[0,"ceiling",1.4]` is on the real ceiling 1.4 m toward him from the thing; `[0,"floor",0.5]` on the floor |
| anything at all standing on the floor in front of him | `"at":"floor"` on the item, with `"ahead":2` (metres in front of him, 1.8 if left out): a `model`, a `figure`, a `script`, a `label`, a ring. The thing's own base sits on the floor: a `figure` stands on it, and a `model`'s origin is on it, so build its parts upward from y 0 |
| ... or on the ceiling, or at him | `"at":"ceiling"` (above the spot `ahead` metres in front), `"at":"me"` (a spot just in front of his chest: with `"off"` it is the way to hang a word or a mark at his shoulder, at arm's length, at head height beside him). Words always turn to face him |
| anything a known distance from a real thing or from one of those spots | add `"off":[x,y,z]` in metres to any item: `"at":[u,v],"off":[0,0.5,0]` is half a metre above the thing; `"at":"floor","ahead":2,"off":[-1,0,0]` is on the floor two metres ahead and one to his left; `"off":[0,"ceiling",0]` is on the ceiling above the thing |
| a plan, a footprint, a court, a map at real size | `{"type":"sketch","at":"floor","metres":2,"svg":"..."}`: laid flat on the floor in front of him, `metres` wide (its height follows the `viewBox`), far edge away from him, starting a step ahead of his feet (`"ahead"` moves its middle; `"off":[x,0,z]` shifts it). Groups with `data-z` stand up from it by that many drawing units: a net, a wall, a goal |
| a drawing at a true size anywhere | `"metres":1.2` on any `sketch` makes it that wide in the room whatever its distance |
| a thing built in the room | a `model` (next section): ready-made objects and free shapes in metres, drawn in lines of light, with parts that turn and slide and beads that flow |
| a small thing held up close for him to look round | `"at":"near"` on a `model` (or anything): half a metre in front of him, a little under his eyes (`"ahead":0.7` moves it out). It stays put in the room, so he can lean in and move round it, and it steps a hand's width aside by itself when the real thing is close and straight ahead, so that both can be seen. Build it upward from y 0, within about 30 cm, with thinner lines than far things (`"thick":0.0015` on its parts), and say "lean in" or "look at it from the side". `"off"` hangs a word or a second thing beside it |
| a built thing that rises or is assembled | `"grow":2` on a `model`: it stretches up from its base over that many seconds (a stack, a tower, a plant, a level rising); `"build":3`: its parts appear one after another in the order listed, over that many seconds (a wall laid course by course, a year of boxes stacked month by month) |
| a built thing that travels | `"travel":[[0,0,1],[0.8,0.4,1.6],"me"]` on a `model`: the whole thing moves along those points (metres from where it stands; `"me"` and the height words work), there and back in `"dur"` seconds each way; `"loop":true` goes round and round, `false` goes once, `"face":true` turns it to face the way it goes |
| a ball thrown, a jet, a bounce | `arc` (below): give `from` and `to` distances (`[u,v,d]`); either end may be `"me"`. `"height"` is the rise at the top in metres (a third of the length if left out) |
| a curve standing up from a floor drawing | a `stroke`, `flow` or `mover` with `"at":"floor"`, the drawing's own `"ahead"`, and a `local` path in metres from the drawing's middle: `"local":[[0,0,1.2],[0,0.9,0],[0,0,-1.2]]` is an arc over a net |
| inside or behind the real thing | `"behind": true` or metres (see "Behind, in front of, and round the real thing") |

Things on a floor drawing line up with it when they share its anchor: give the drawing `"ahead":2.5`, and anything meant to stand or move on it `"at":"floor","ahead":2.5` with `off` or `local` measured from the drawing's middle. The floor is measured by the glasses where they have seen it (else taken as 1.4 m under his head); the ceiling is taken as 2.5 m above the floor unless you put `"ceiling_m": 3` at the top of the answer.

Five patterns that cover most of it: **something small and worth looking round** (a lock, a valve, a molecule, a flower, a planet and its moon: a `model` at `"near"`, built of `lathe`, `path` and the ready shapes, with something turning or flowing in it); **something travels** (sound, air, light, water, a signal, a ball: a `flow` or `mover` on a `local` path from the real thing, over real distances, to where it really goes, often to him); **something has a size or a footprint** (a court, a turning circle, how big a whale is, where the furniture would go: a floor `sketch` with `metres`, a `figure` on it for scale); **something is built or works** (a mechanism, a planet, a molecule: a `model` with moving parts, standing beside the real thing or on the floor, or `behind` the real casing). And **something comes to life or a story is told** (a toy, the people in a painting, a scene from a book, an animal at its true size): solid figures that `spring` out of the real thing, stand on the real table or floor, and do what your lines say, one `act` at a time, with a tune under them. When what you draw will leave his view (overhead, at his feet, behind him), say so: "look up", "it's at your feet".

## Building things: `model`

`{"type":"model","light":true,"at":"near","parts":[...],"animate":[...]}` is a thing built in three dimensions, standing in the room. A part is made one of two ways, and one model can mix them. **In lines of light** (the model's `"light": true`, which every model should carry): its edges and axis drawn with the pen, the way to show what is not a surface: a mechanism's works, a casing you see through, a force, a path, an orbit. **Solid** (`"solid": true` on the part): a thing with a body, something he can walk round: a toy, a creature, a fruit, a cup. Unless you say otherwise it is drawn in the same hand as everything else, a line of light in its own colour round its form with only a thin tint inside (`"finish":"sketch"`, the one used when you name none; `"wash": 0.5` thickens the tint). Three other finishes are there to mix in when they suit, set by `"finish"` on the part, on its group or figure, or once on the whole model: `"soft"` (filled with clear colour, a hand's line round it), `"crayon"` (a crayon drawing in the round: off true, paper showing between the strokes, the line wavering and breaking, colour running past it; charming on a toy or a storybook character, harder to read on something intricate or large) and `"clean"` (exact, flat colour, an even line, for when the shape itself is the lesson). His words on these: "it can mix and match different things ... if it's right, it could be used", and of crayon, "this should probably not be the default thing". Finer dials, seldom needed: `"lumpy": 0` to `2`, `"spill"`, `"outline": false`, `"edge": 2`, `"line": "#ffd98a"`, `"plain": true` (flat, unshaded: the white of an eye). A solid pear inside a ghosted crate of light, a solid piston in a barrel of lines, a solid bear beside a doorway of light: mixing them reads best. Place it with `"at":[u,v]` or `[u,v,d]`, a room word (`"near"`, `"floor"`, `"me"`), or leave `at` out and it finds room beside the subject. Parts are in metres, measured from the model's own origin (x to his right, y up, z toward him); build upward from y 0 when it stands on something.

**Ready-made objects.** His words: "you could even push them further, like to show objects"; of an answer about a socket, "it didn't really show a lamp or things like that". When your words name a thing, put the thing there: `{"kind":"bulb","size":0.12,"pos":[0,0.1,0]}`. `size` is the object's height in metres (0.12 if left out). The objects: `bulb`, `lamp`, `candle`, `flame`, `plug`, `socket`, `battery`, `magnet`, `gear` (`"teeth"`), `wheel` (`"spokes"`), `fan` (`"blades"`), `speaker`, `piston`, `lens`, `thermometer`, `bell`, `cup`, `bottle`, `drop`, `cloud`, `sun`, `atom`, `eye`, `person`, `house`, `tree`, `car`, `plane`, `boat`, `rocket`, `fish`, `butterfly`, `jellyfish`, `kite`, `lantern`, `star`, `saturn`, `top`, `hourglass`. Some have inner parts you can move by name once the object has a `name`: a `speaker` named `"spk"` has `"spk.cone"`, `"spk.coil"`, `"spk.magnet"`; a `piston` has `.head`, `.rod`, `.barrel`; a `bulb` has `.filament`; a `rocket` has `.jet`; a `butterfly` has `.left` and `.right`.

**Ready-made figures, solid and alive.** `{"kind":"bear","size":0.25,"pose":"wave","top":"#e2574c","name":"ted"}` is a teddy in a red shirt, a quarter of a metre tall, waving. The figures: `bear`, `kid`, `grownup`, `cat`, `dog`, `rabbit`, `bird`, `dino`. Each stands on y 0, is `size` tall and faces him (`"rot":[0,-70,0]` turns it side-on; a model that travels with `"face": true` turns to face where it is going). `pose`: `stand`, `walk`, `run`, `wave`, `cheer`, `dance`, `sit` (and `fly` for the bird); the limbs keep moving by themselves. Colours: `color` (fur, feathers, hide), and for people `top`, `legs`, `hair`, `skin`, with `"dress": true` and `"long": true` (hair). Named limbs for your own `animate`: `ted.head`, `.armL`, `.armR`, `.legL`, `.legR`, `.body`; animals have `.tail`, `.head`, `.legFL` ...; the bird `.wingL`, `.wingR`; the dino `.jaw`, `.tail`. To change a figure's pose later, `erase` it by name and send its one line again with the new pose. These are a start, and the blocks below make anything else.

**Making your own thing or creature: the blocks.** Most of what you build will not be on any list, and it takes about ten short lines:
- any shape with `"solid": true` and a `color`: `sphere` (squash it with three radii), `capsule`, `box`, `cone`, `cylinder`, a `lathe` profile (a body, a pot, a hat, a pear), a `path` (a tube: an arm, a handle, a tail, a stem);
- `{"kind":"group","name":"leg","about":[x,y,z],"swing":[30,0,0],"parts":[...]}`: parts held together so that they turn as one about a pin (a leg with its foot, an arm with its hand, a lid, a jaw). Groups nest, and an `animate` reaches inside by name (`"leg.foot"`);
- `"swing":[rx,ry,rz]` on any part or group: it rocks by itself (`dur`, `phase`), so things walk, wag, flap and nod with no `animate` list;
- `"copies":{"n":5,"ring":0.03}` on any part: five of it round the upright axis, each facing outward (a bottle's five feet, petals, a crown's points, table legs, teeth on a wheel). The part's own `pos` is the ring's middle, and each copy is turned about y by its place on the ring, so write the one part as it should sit at the front (toward him) and the rest follow; `{"n":4,"step":[0.04,0,0]}`: four in a row (books, stairs, a fence);
- `{"kind":"eyes","size":0.03,"pos":[0,0.13,0.12]}` and `{"kind":"smile","size":0.06,"pos":[0,0.07,0.13]}` (`"sad": true` turns it down): a face for anything. Put them on the front (+z) of a kettle, a bottle, a planet, a radiator, and it is a character;
- then the whole model's `travel`, `hop`, `spring`, `spin`, `grow`, and a later step's `act`.

A kettle that walks, whole: `{"type":"model","light":true,"at":"near","name":"kettle","hop":0.02,"travel":[[0.3,0,0]],"parts":[{"kind":"lathe","solid":true,"profile":[[0,0],[0.055,0.005],[0.065,0.05],[0.05,0.1],[0.025,0.115],[0,0.12]],"color":"#6bb8ff"},{"kind":"path","solid":true,"pts":[[0.06,0.06,0],[0.1,0.08,0],[0.12,0.11,0]],"thick":0.009,"color":"#6bb8ff"},{"kind":"path","solid":true,"pts":[[-0.05,0.1,0],[-0.1,0.08,0],[-0.095,0.04,0],[-0.06,0.025,0]],"thick":0.006,"color":"#ff8fc7"},{"kind":"eyes","size":0.018,"pos":[0,0.065,0.062]},{"kind":"smile","size":0.03,"pos":[0,0.035,0.065]},{"kind":"group","about":[-0.025,0.01,0],"swing":[30,0,0],"dur":0.4,"parts":[{"kind":"capsule","solid":true,"size":[0.008,0.03],"pos":[-0.025,-0.015,0],"color":"#ffd84a"}]},{"kind":"group","about":[0.025,0.01,0],"swing":[30,0,0],"dur":0.4,"phase":3.14,"parts":[{"kind":"capsule","solid":true,"size":[0.008,0.03],"pos":[0.025,-0.015,0],"color":"#ffd84a"}]}]}`

**Plain shapes** (each in lines of light, or solid with `"solid": true`). `{"kind":"box","size":[w,h,d]}`; a `sphere` takes one radius or `[rx,ry,rz]`; `cylinder`, `capsule` (a thin one is a rod) and `cone` take `[radius,length]` and stand along y; a `ring` takes its radius and stands upright facing him (`"rot":[90,0,0]` lays it flat); `plane`; `spring` is a real coil (`"size":[radius,length]`, `coils`); `{"kind":"polygon","n":6,"size":0.03,"dots":true}` is a flat ring of `n` corners with a bead at each (a sugar's ring, a nut, a honeycomb cell).

**Free shapes, which build almost anything else.**
- `{"kind":"path","pts":[[x,y,z],...]}` (three numbers to a point): any line through the air, smoothed (`"smooth":false` keeps corners, `"closed":true` joins the ends): an orbit, a wing's section, a wire, a pipe's run, an outline. `"flow":0.3` sends beads of light along it at that many metres a second (current in a wire, blood in a vessel, air over the wing; `"flowColor"`, `"colors"`, `"beads"`; `"flowAt": 2` starts the beads two seconds in, on the word that needs them). Solid, it is a rope, a stem, a pipe, a snake of that `thick`ness.
- `{"kind":"lathe","profile":[[radius,height],...]}`: an outline turned about the upright axis, listed from the bottom up: a bottle, a bell, a lens, a rocket, a vase (`"rings"` and `"ribs"` set how many lines draw it). Solid, it is the thing itself in colour: a mug, a pear, a mushroom, a chess pawn.
- `{"kind":"arrow","from":[x,y,z],"to":[x,y,z]}`: a force, a push, an axis.
- `{"kind":"wave","from":[x,y,z],"to":[x,y,z],"cycles":4,"amp":0.02}`: a wave drawn for you between two points (sound, light, a radio signal, a ripple), and it takes `flow` like a path.

**Painted worlds.** `{"kind":"sphere","solid":true,"look":"earth","size":0.05}` is a globe coloured in crayon, with a hand-inked edge that always faces him: `look` may be `earth`, `moon`, `sun`, `mars` or `jupiter` (`"outline":false` leaves the edge off). Spin it with `animate` and `"loop":true`. He prefers these to an outline: "it's better if you can see the Earth and it's colored".

**Every part** takes `pos`, `rot` (degrees about x, y, z; a `lathe`, `spring` or `cylinder` stands along y, so `"rot":[90,0,0]` tips its top toward him), `color`, `thick` (line weight in metres, 0.003 unless you say; 0.0015 for something held close), `ghost` (fainter: a casing, a hidden edge), a `name`, `"about":[x,y,z]` if it turns on a pin there, and `"swing":[0,0,20]` to rock by itself for ever, twenty degrees each way about z (about its pin; `dur` seconds a swing, `phase` to set two limbs against each other): a tail, a wing, a leg, a pendulum, a nodding head, with no `animate` needed. A solid part also takes `"outline": false` (no inked edge) and `"line"` (the edge's colour).

**The hand.** Lines of light are drawn as a hand draws them: a ring comes round a little wide and overlaps where it began, an edge bows and runs a touch past its corner, a long curve drifts. `"hand"` on a model or on one part sets how freely: 0 is exact, 1 a steady hand, 2 a loose doodle. Left out, it follows the pen (`chalk` loose, `tele` steady, `blueprint` nearly exact). Loosen it for something friendly, organic or funny; tighten it where two parts must visibly meet.

**Moving parts.** `"animate":[{"part":"lever","rot":[0,0,-44],"snap":true,"dur":1.5},{"part":"spring","scale":[1,0.6,1]}]`: `rot` in degrees, `move` in metres, `scale` as factors. It goes there and back for ever unless `"loop":false` (once); `"loop":true` keeps a `rot` turning round and round (a wheel, a planet), while a `move` or `scale` under `"loop":true` goes smoothly there and back (a cone pumping, a piston, a lung). `"color":"#ff5a3c"` in an entry turns the part to that colour over the same time (water heating, a fruit ripening, a lamp coming on; it goes and comes back unless `"loop":false`). `snap` hesitates and jumps, as a sprung part does; `"delay":0.3` starts it later, so a row of parts can move one after another like a wave; `"part"` may be a list of names, to move several as one. So `{"part":"spk.cone","move":[0,0,0.01],"dur":0.12,"loop":true}` makes a speaker's cone really pump, and a `gear` with `{"part":"g1","rot":[0,0,360],"dur":3,"loop":true}` really turns.

**The whole thing.**
| Field | What it does |
|---|---|
| `"swing":25`, `"spin":40`, `"bob":0.02` | rocks it gently so its depth shows, turns it, floats it |
| `"turn":[15,0,0]` | tips or turns the whole model where it stands, degrees about x, y, z: an orbit tilted so that it is not seen edge-on, a machine lying on its side |
| `"scale":2` | enlarges the whole |
| `"grow":2` | it stretches up from its base over that many seconds (a stack, a tower, a plant, a level rising) |
| `"build":3` | its parts appear one after another in the order listed, over that many seconds (a wall laid course by course, a row of rings counted out) |
| `"life":4` | shown for four seconds, then drawn back in and gone: a ruler, a row of guide rings, a ghost of where something was ("they can be added on for just a moment and then removed") |
| `"travel":[[0,0,1],[0.8,0.4,1.6],"me"]` | the whole thing moves along those points (metres from where it stands; `"me"` and the height words work), there and back in `"dur"` seconds each way; `"loop":true` goes round and round (from the last point on to where it began, as a closed ring: it does not turn back), `false` once, `"face":true` turns it to face the way it goes |
| `"circle":0.3` | the short way to go round: a ring of that radius in metres through where it stands, facing the way it goes, once round in `"dur"` seconds. `"centre":[x,y,z]` (metres from where it stands) puts the ring's middle there, so two dancers given the same middle go round each other; a negative radius goes the other way |
| `"zoom":{"to":0.05,"at":3,"dur":1.5}` | it shrinks (or swells) smoothly about its own origin, as a camera pulling back would show it: the Earth and Moon dwindling to a speck so that the Sun can come into the picture. A later step can do the same to a named model with `"zoom":{"name":["earth","path"],"to":0.004,"dur":1.4,"at":0.9}` on the step |
| `"spring": true` | it leaps out of the real thing he asked about and lands where it stands, growing as it comes, as a figure springs from a pop-up book (`"spring":[u,v]` leaps from that picture point). Works on any item, wherever it lands: `"at":"floor"` with `"spring":true` leaps from the thing down to the floor |
| `"hop":0.03` | it bounces along as it travels, as a walking toy does (metres) |
| `"sound":"pump"` | a sound that plays as it appears (see "Sound and music") |

**Setting an earlier thing in motion.** A later step can move anything that has a `name`, without sending it again: `"act":{"name":"ted","travel":[[0,0.1,0.2],[-0.2,"floor",0.5],[-0.5,"floor",1.4]],"hop":0.03,"dur":5,"loop":false}` on the step (points in metres from where it stands now; `"to":[x,y,z]` for one straight move; `"circle"` as above; `"hop"` and `"bob"` in metres, 0.02 to 0.05 for a toy; `"sway"` in degrees each way, 5 to 15; `"dur"` seconds; `"at"` seconds into the step; `"face": true` turns it the way it is going). `"pose":"wave"` on an act changes a ready-made figure's pose where it stands, alone or together with a move, so one bear stands, waves, walks off and dances without being sent again. `"into": true` ends it: the thing leaps back into the real thing he asked about, shrinking as it goes, and is gone (`"into":[u,v]` for some other spot in the picture; after a `travel` or `to` in the same act it leaves when the move is over), the opposite of `spring`. So a figure is built once, and then walks off, jumps down, comes over to him, goes home. A list of several acts moves several things.

Things to know. A thing must be big enough to read from where he stands: about a tenth of its distance (twenty centimetres at two metres), so build a figure beside a far thing at that size, or bring a small one to `"near"`. Items that share an anchor share an origin: two models both at `"near"` (or both at the same `[u,v]`) are measured from the same point, so a thing can be built up over several steps. A model's `animate` moves only its own parts: to set a part of an earlier model moving in a later step, give it the `animate` with a `delay` when you first build it, or send the model again (and `"erase"` the old one by its `name`). Marks that belong on a model go in the room with it (`"at":"near","off":[x,y,z]` on a `label`, `script` or `circle`), not at a `[u,v]` on the picture, which lands on whatever real thing is behind.

## Motion in the room

| Item | What it does |
|---|---|
| `{"type":"arrow","pts":[[u,v],[u,v],[u,v]]}` | an arrow along a path; or `from`/`to` with `bend` |
| `{"type":"stroke","pts":[...]}` | a freehand line: trace an edge, a load path, an outline |
| `{"type":"mover","pts":[...],"dur":2}` | one bright bead travelling a path, leaving a line |
| `{"type":"flow","pts":[...],"speed":2.4}` | soft streaks gliding along a path (`paths` for several): water in a pipe, current in a wire, traffic. `"beads":true` for round beads; `"line":false` hides the guide line; `"colors":[...]` shades the beads as they travel. A path that crosses the room gets more and larger beads by itself |
| `{"type":"air","at":[u,v],"local":[[0,0,0],[0,0.9,0.2],[0.2,"ceiling",1.2],[0.3,0.4,2.2],[0.1,"floor",1.2]],"closed":true,"colors":["#ff8a3d","#ffd9a8","#6ab8ff"]}` | a wide stream of soft glowing wisps drifting along a path through the room (`pts` in picture points works too): warm air off a radiator, a draught, steam, smoke, a smell, breath, a crowd. `colors` shade it along its length (warm where it leaves, cool where it sinks), `closed` makes it a loop that keeps circulating, `width` is the stream's width in metres, `n` how many wisps (7), `speed` in metres a second, `life` seconds. What he asked for in place of a single line of beads: "color or even more air-like things ... than just one string". (`stream`, `smoke` and `breeze` are the same thing.) |
| `{"type":"currents","at":[u,v],"w":0.15,"len":0.25,"dir":"up","n":5,"life":6}` | air or heat drifting from a place: several swaying streams starting along a line `w` wide at `at` and travelling `len` in `dir`. `"fan":1` spreads them; `"sway"` sets the waver. Warm air over a radiator, a draught under a door, steam, smoke |
| `{"type":"rays","at":[u,v],"n":7,"len":0.1,"spread":120,"dir":"up"}` | beads streaming out from a point: light, heat, sound, sparks. `dir` is `up`, `down`, `left`, `right` or degrees anticlockwise from right; `spread` is the width of the fan (360 for all round); `"wavy":true` makes them waver like heat |
| `{"type":"wave","from":[u,v],"to":[u,v],"amp":0.03,"cycles":3,"chop":0.4}` | a travelling wave; `chop` flattens the start of each half-cycle, as a dimmer does |
| `{"type":"sweep","pivot":[u,v],"tip":[u,v],"angle":85,"axis":"up"}` | how a thing swings: a ghost edge turning about its hinge, tracing its arc. `axis`: `up` (door), `view` (wheel, lever), `right` (lid) |
| `{"type":"orbit","at":[u,v],"r":0.08,"tilt":20,"beads":2}` | beads circling a thing on a ring |
| `{"type":"arc","from":[u,v,d],"to":[u,v,d],"height":0.3}` | a throw, a jet, a bounce: a true arc through the room with a ball travelling it |
| `{"type":"drops","from":[u,v],"len":0.15,"every":1.6,"color":"cream"}` | drips: a drop swells at `from`, falls straight down the real room and splashes, again and again, with a small sound. `to` gives the landing spot instead of `len`; with neither, the drop falls to the real floor or table below when the glasses have found one; `n` up to 4 drops in rotation. Wax, a leaking tap, rain off an edge, sweat, condensation |


Every path here can run through the room in metres (`local`), start on the floor, the ceiling or at him, and end at `"me"`: see "In the room".

## Pointing things out on the real thing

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

## Behind, in front of, and round the real thing

The glasses measure how far away things are, so every item sits at the real distance of whatever is at its spot. Any item also takes:

| Field | What it does |
|---|---|
| `"behind": true` | sits on whatever is behind the real thing there: the wall behind a lamp, the floor behind a chair. If nothing farther is measured, it sits a little behind the thing. |
| `"behind": 0.3` | sits that many metres behind the thing's surface |
| `"front": 0.3` | floats that many metres in front of it (`true` for a little in front) |

Things behind a real object stay visible through it, like an X-ray. Use this freely when it shows the idea: a reflector behind a bulb, pipes behind a wall, the far side of a mechanism, a halo behind a statue.

## Words, numbers and ready-made drawings (each one line)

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

## Drawing your own: `sketch`

`{"type":"sketch","w":0.45,"svg":"<svg viewBox='0 0 300 220'>...</svg>","animate":[...]}`

Every `path`, `line`, `polyline`, `polygon`, `rect`, `circle` and `ellipse` is drawn with the pen in the order you wrote it; `text` becomes hand lettering. Write the elements in the order you will talk about them.

- Draw big and bold: fill the `viewBox` to its edges, a few strokes, each one meaning something. Lines are the pen colour unless you give `stroke` (`accent`, `second`, or a hex); `stroke-width` 4 is normal for the main lines of a teaching drawing, 2.5 for fine ones; `stroke-dasharray` makes a dashed line for a casing or a hidden edge; `fill` tints a closed shape. Text at `font-size` 20 to 26 in a 300-wide space, and only a word or two.
- It must be well-formed: every tag closed, single quotes round attribute values, `and` not `&`.
- A handful of elements per step, drawn true: parts that meet where they should, labels beside their parts.
- To add to a drawing in a later step, send another `sketch` with the same `w` and `viewBox` (and the same board): the new strokes land on the same drawing.
- `data-t='1.5'` on an element sets when it starts, in seconds; `data-z='20'` on a group lifts it off the surface toward him, for layered mechanisms.
- **Moving parts:** wrap them in `<g id='name'>` and add `"animate":[{"id":"name","rotate":[0,40],"about":[x,y],"dur":1.2}]`. Also `"move":[dx,dy,dz]` and `"scale":[1,1.4]`, in drawing units; rotation is clockwise in degrees about `about`, and scaling grows from `about` too (the middle of the whole drawing if you give none, so give it). It goes there and back unless `"loop":false` (once) or `true` (round and round: a `move` then starts again from the beginning each time, though for anything that flows the `beads` part below does it in one element, along any path). `"snap":true` hesitates and then jumps, as a sprung part does. The group you animate must be in the same `sketch` item as the `animate`: to move something drawn in an earlier step, draw it again (same place, with its `id`) in the step that moves it.

### Cut-outs: a drawing that stands up, in colour

A sketch need not be a board. `"paint": true` colours its filled shapes in with crayon strokes; `"stand": true` stands it upright with its bottom edge on the spot you name (`"at":"floor"`, `"near"`, a `[u,v]` on the table, with `off`); give it `metres`. And the whole drawing moves as a model does: `spring`, `travel` (with `dur`, `loop`), `hop`, `bob`, `"sway": 3` (degrees, rocking like a cut-out on a stick). So a page can come alive: a backdrop standing at the back of the table, a tree nearer, a figure nearer still, each its own sketch at its own depth, like a toy theatre. Inside one sketch, `data-z` lifts a group toward him in the same way. Flat drawings are one option among several: for a thing or a character, the solid figures of a `model` usually come first, and a cut-out scene is the backdrop behind them, a page brought to life, or a change of style.

- `<part name='character' kind='kid' at='150,200' h='120' pose='wave' top='#59c98a'/>` draws a coloured figure with limbs that move by themselves: `kind` `person`, `kid`, `bear`, `cat`, `dog`, `rabbit`, `bird`, `fish`, `dino`; `pose` `stand`, `walk`, `run`, `wave`, `cheer`, `dance`, `sit`, `fly`; `mood` `happy`, `sad`, `surprised`, `asleep`; colours `top`, `legs`, `hair`, `skin`, `color`; `dress='1'`, `long='1'`, `hat='crown'` (or `cone`, `top`); `flip='1'` faces it the other way. Give it an `id` and `animate` can walk it across the drawing.
- Any group moves by itself with `<g data-swing='15' data-about='x,y' data-dur='0.8'>`: it rocks fifteen degrees each way about that point (a tail, a branch, a flag, a pendulum). `"loop":"swing"` on an `animate` entry does the same, steadily, with no pause.
- `data-quick='1'` on a group draws its shapes all at once (a figure of many small pieces); `data-end='6'` takes an element away six seconds in (a thought bubble, a cloud that passes).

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

## Placing things without thinking about it

- Positions and sizes everywhere are in fractions of the picture's WIDTH, across and down alike (see "Where things go" in WATCHER.md): the scene's bottom edge is at about v 0.56.
- Put `"subject": [u, v]` at the top of your answer: the thing you are talking about. Anything that needs room (a sketch, a chain, a graph, a note, a model) and has no `at` then finds its own place: the page looks at the picture, picks the calmest empty patch near the subject, keeps clear of the subject and of everything already drawn, and stays inside his view. Give `at` only when you want a particular spot. `"beside": [u, v]` finds room near some other point.
- A place is remembered by its **board**. Everything sent to the same board in one lesson lands in the same spot, so later steps add to the same drawing. A `sketch` uses the board `"main"` unless you name another; each ready-made tool uses a board of its own name. So a sketch built over four steps stays put, and a `graph` sent afterwards finds fresh room. Name a board (`"board": "b"`) to start a second drawing somewhere else. `"erase": "all"` on a step wipes the drawings and forgets the boards.
- A board you place yourself with `at` goes **beside** the thing, clear of it. If its edge would cut across the thing he asked about (your `subject`), the page slides it clear and may make it a little smaller, so leave the thing its own space when you choose `at`. To lay a drawing on the thing on purpose, centre it there or add `"over":true`.
- Words (`label`, `callout`, `point`) are still laid out automatically and kept off everything else.
- `"surface"`: `"wall"` (default, upright facing him), `"floor"` or `"table"` (lying flat), `"air"` (tilted to face him). `"turn": 35` swings a wall drawing to match a wall seen at an angle.
- Every item takes `"life": 6` (it fades by itself after that many seconds) and `"name": "word"`. `"erase": "all"` or `"erase": ["word", ...]`, at the top level of an answer or on a step, rubs out everything drawn so far or just the things named.
- Every item takes `color`: `"ink"` (the pen), `"accent"`, `"second"`, or a soft named colour (`red`, `green`, `blue`, `orange`, `pink`, `purple`, `white`, `cream`). The same names work for `stroke` and `fill` inside a sketch. Avoid neon hex colours. It also takes `w` (width as a fraction of the picture, usually 0.2 to 0.4), `t` (seconds after its step starts).

## Sound and music

Four kinds, each a field on a step (or on a single answer). All are quiet and sit under your voice. The rule of thumb he gave: sparse by default, "and then more dense things for other moments where it's more earned".

- `"sfx"`: a small synthesised sound, instant: `click`, `snap`, `pop`, `tick`, `tap`, `knock`, `clunk`, `ratchet`, `ding`, `chime`, `bell`, `ring`, `beep`, `buzz`, `pluck`, `boing`, `stretch`, `sparkle`, `shimmer`, `whoosh`, `swish`, `zip`, `wind`, `gust`, `breath`, `flap`, `swell`, `pulse`, `spark`, `zap`, `laser`, `hum`, `whirr`, `engine`, `pump`, `rumble`, `launch`, `rise`, `fall`, `bubble`, `drip`, `drop`, `pour`, `water`, `rain`, `splash`, `steam`, `sizzle`, `crackle`, `thud`, `bounce`, `heartbeat`, `clock`, `creak`. `"sfx_at": 1.2` sets the second within the step (it times a `motif` too).
  - **On the thing that makes it.** Any item may carry `"sound":"pump"`: it plays when that item appears (its `t`), so the piston clunks as it is drawn and the drop splashes when it lands. This is the way he asked for sound to be used: "music, sound effects ... where it's relevant within the animations themselves".
  - **Several, timed, repeated.** `"sfx":["whirr",["clunk",1.6],["ding",2.4]]` plays each at its second; `"sfx":{"name":"tick","every":0.5,"n":6,"at":1}` repeats one (a clock, a heartbeat, footsteps, a ratchet).
  - **Made to order.** When none of the names is the sound of your thing, describe it: `{"tone":[220,880],"dur":0.5,"wave":"sine","vol":0.5}` is a pitch gliding from 220 to 880 Hz (a kettle coming to the boil, a motor spinning up, a slide whistle); `{"noise":[400,3000],"dur":0.8,"q":2}` is a band of hiss sweeping upward (a wave, a jet, tearing paper); both together make a thing with a body and a breath. It goes wherever a name goes, including an item's `"sound"` and the lists above.
- `"motif"`: a short musical phrase composed for this and played on real instruments, for a moment that has earned it: the turn of an answer, a reveal, a payoff. There are forty-three, on purpose: reach for a different colour each time rather than the same harp. Put it on the step whose line and drawing it goes with, and time it with `sfx_at` to the instant the thing happens. By what the step is about:
  - *It lands*: `reveal` (here it is), `eureka` (a ping, then a bright chord rolled upward: it clicks), `tada` (a very small trumpet fanfare, pleased with itself), `yes`, `done`.
  - *A question, a doubt*: `curious` (a flute turning on three notes), `hmm` (a bassoon thinking it over), `suspense` (three low plucks and a held breath), `eerie` (a thin sliding tone from an old film: strange but true), `oops` (a tuba sits down lower than it meant to: not quite, a common mistake).
  - *Light-hearted*: `playful` (a skip and a hop), `mischief` (a clarinet tiptoeing down, with a wink), `breezy` (somebody whistles five easy notes: nothing to it), `swing` (a double bass walks four steps and a vibraphone lands a cool chord: a neat trick), `sunny` (a steel pan: warm weather, holidays).
  - *Size and force*: `tiny` (a celesta on tiptoe, very high), `vast` (low strings stacking up to high ones: the very large, the very far), `grand` (low strings opening wide), `heavy` (a drum roll into one great stroke with a tuba: weight, impact), `cosmic` (a far choir, falling crystal notes, a ping going off into the distance: space), `deep` (sonar and a whale: underwater, underground, far inside).
  - *Nature and life*: `flowing` (a harp rippling: water, air, current), `ocean` (one wave coming in under strings), `growing` (a cello climbs and the strings open out), `bloom` (a synthesiser chord unfolding from dark to bright: something opens), `alive` (two soft heartbeats and warm strings: a living thing), `shine` (a bright chord and a glockenspiel scattering upward: light), `spark` (bright blips leaping up: electricity), `falling` (a kalimba tumbling down and bouncing once), `night` (an electric piano chord and crickets), `lullaby` (a music box in three: small, asleep).
  - *Warmth and feeling*: `wonder` (a harp run finishing high on a celesta), `calm` (one piano note over a warm chord), `warm` (a nylon guitar strum and three notes home), `strum` (an open steel-string chord, bright), `cold` (bare vibraphone fifths), `sad` (a small falling sigh).
  - *Places, times, things made*: `past` (a harpsichord and a music box: long ago), `faraway` (a koto and a bamboo flute: another country), `folk` (a banjo roll and a harmonica: home-made, everyday), `street` (an accordion's bar of waltz: a city, a café, food), `machine` (a marimba ticking, a cog, a clunk: mechanisms), `journey` (a walking bass under a striding tune: something travels).
- `"tune"`: your own. `"tune": "kalimba D5 F#5 A5:2"` plays those notes in order; a note is a letter, an optional `#` or `b`, and an octave; `:2` makes it last two beats (one if left out), `r` is a rest, `+` joins notes into a chord (`D4+A4`). Several lines sound together: `"tune": ["harp D4 A4 D5 F#5:3", "cello D2:6"]`. For a different pace: `{"parts": [...], "beat": 0.3}` (seconds a beat; 0.24 if left out). Thirty-two instruments. Struck and plucked: `kalimba`, `celesta`, `glock`, `musicbox`, `marimba`, `xylo`, `vibes`, `bells`, `steeldrum`, `harp`, `pizz`, `piano`, `epiano`, `harpsichord`, `guitar` (nylon), `steel` (steel-string), `banjo`, `koto`, `bass` (a plucked double bass), `timpani`. Held: `flute`, `clarinet`, `bassoon`, `whistle`, `ocarina`, `accordion`, `trumpet` (muted), `horn`, `tuba`, `cello`, `strings`, `choir`. The instrument is half the joke or half the mood: a tuba for the elephant, a whistle for the kettle, a koto for the tea. Keep it to a phrase: a handful of notes says more than a melody, and it should end before your line does.
- `"under"`: an underscore, for a longer piece that has earned real music: a demonstration that runs ten seconds or more with something turning, travelling or building. `"under": "orbit"` on a step lays one of thirteen quiet loops under it, and it carries on under the steps after until the answer ends or a step says `"under": false`. They are fuller than anything else here, so one to an answer at most, and none for a quick reply: `drift` (slow pad chords, a harp climbing through), `clock` (a marimba ticking over: work being done), `lull` (a music-box waltz), `air` (rolled vibraphone chords, a long flute note), `rain` (single piano notes falling), `tide` (strings swelling), `porch` (a nylon guitar picking), `garden` (kalimba bird calls, a flute answering), `harbour` (minor, two cellos, a buoy bell), `lantern` (a music box in slow four), `meadow` (soft strings stepping down, guitar harmonics), `orbit` (a celesta going round six notes: things that circle), `loom` (two marimbas weaving: things being built).
- **What plays without you.** While you think, he hears one of thirty-nine sparse atmospheres (a far guitar note, rain, a singing bowl), chosen for him and faded out as your first words arrive; he can switch them off. You do not start or stop them. They are deliberately thin so that he can talk over them; the music that means something is yours to place.

## When something is wrong

`draw.sh` checks each answer and prints `warnings` in plain words: a point outside the picture, an unknown item or part, SVG that is not well-formed, a spoken line that is too long or padded, a crowded sketch. The answer is still sent. Read them, and do not repeat the mistake in the next answer.

## Adding to the kit

Make whatever you need on the spot: that is what `path`, `lathe`, `sketch`, `tune` and `tone` are for, and an answer built from them is as welcome as one built from ready-made things. If something would have been quicker ready-made, say so with `"wish": "..."` at the top of an answer (or in your closing report), and it will be considered for the kit afterwards. The ready-made drawings and parts live in `kit.js` and the objects in `props.js`: each is one small function, and a new one is a new function there.
