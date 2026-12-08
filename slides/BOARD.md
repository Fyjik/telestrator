# The board: everything it can do

This is the reference for the two hands that draw on it, the scribe (`SCRIBE.md`) and the artist (`ARTIST.md`). Read the one that is yours first; it says what the board is for. This file says what is possible. None of it is a rule about what to use: the tools are here so that whatever you decide to make is easy.

It is one board, like a teacher's. Nothing on it is laid out for you in columns. You write and draw where you choose, and afterwards anything can be moved, shrunk into a corner, rubbed out, swapped for something better, or wiped away. Everything is drawn by one pen, stroke by stroke, while the room watches.

## Where things go

The board is **160 wide and 90 tall**; x runs to the right, y **downward**; `[0,0]` is the top left corner. Every thing you add may say where it goes with `"at"`:

```
"at":"top left"            a part of the board: top left | top | top right | left | centre | right | bottom left | bottom | bottom right
"at":"right of sun"        beside something already there: right of | left of | under | above  + its id (a thing, or a named part of a drawing)
"at":[84,12]               its top left corner, exactly
(nothing)                  words go under the last words written; a drawing goes to the open side; otherwise the next clear place down the board
```

`"w"` is its width in board units (a drawing 64 wide covers two fifths of the board; 100 is most of it; 30 is a small aside). `"size"` is how large its writing is: `"small"`, `"large"`, `"huge"`, or a number (1 is normal, 0.6 small, 2 very large). A line of normal writing is about 4 tall and holds about 28 letters in 64 of width.

**Nothing lies across anything else unless you mean it.** That is the board's own rule, and it keeps it for you: a new thing whose place is taken goes to the nearest clear place; a thing that grows after it was placed, or a heading that lengthens, makes whatever it would cover step aside (the smaller or the newer moves; if there is nowhere to go it shrinks a little); a thing that would run off the edge is brought back in; a later label in an `art` drawing never lands on an earlier one. `"over":true` says you mean it to lie on top (a label on a photograph, a ring of words inside a big drawing). So you never need to compute coordinates to avoid a collision; say roughly where and how big, and spend your attention on the composition. What the board cannot do for you is make a crowded board uncrowded, or see inside your own drawing: lines through a label's words, a figure standing on a caption inside one `art`. Those are yours (`tools/see.sh`). The same goes for a figure, a doodle or a word drawn straight on the board with `draw`: it lands clear of what is written there unless it says `"over":true` (lines, arrows and rings go exactly where you put them, since they are meant to touch things). After each turn you are told what the page itself can see: A picture that is drawn past its own frame (a later layer under the first) has its frame widened to hold it, so the board keeps other things off all of it. If you mean to set a small thing in an empty corner of your own big picture, say `"over": true` on it; otherwise the board will keep moving it away. `cite` is a kind for `add`, not an op of its own.

- `free_room`: the parts of the board that are still empty (`["top right","bottom"]`).
- `look_again`: what the board moved for you (`"t3 was lying across sun and has been moved clear"`: check it still sits by what it belongs to), and what it could not settle and still looks wrong from the back of the room (`"t3 and sun overlap"`, when there is no room left). Fix that as a person at a board would: tuck something away, shrink one, wipe.
- `gone`: things of yours that are no longer there (the other hand rubbed them out or wiped, or a photograph could not be found).
- in `board` (your first turn, and whenever you ask), each thing's `box`: `[x, y, width, height]`.

## Things

Every thing you may want to touch again needs an `id` you choose (short: `t1`, `heart`, `q`). Ids belong to the board they are on.

```
{"op":"add","kind":"text","id":"t1","text":"prices follow money","at":"top left","size":"large","color":"gold"}
        Writing, straight on the board, in any colour. The plainest and most useful thing there is. Long text wraps at "w".
{"op":"add","kind":"point","id":"p1","text":"too few goods","n":1}                  writing with a mark in front: n (a number in a ring) or icon: "check" "cross" "dash" "arrow" or a doodle by name
{"op":"add","kind":"big","id":"n1","text":"40%","caption":"of hours could be automated","color":"gold"}     one number or one word, very large
{"op":"add","kind":"formula","id":"f1","text":"CO = HR × SV","color":"gold"}        an equation or definition, set large. Unicode maths: × ÷ ± ≤ ≥ ≈ ≠ → ∞ √ ∑ ∫ ∂ Δ π θ λ μ σ, x², x₁, ½
{"op":"add","kind":"quote","id":"q1","text":"in the long run we are all dead","by":"Keynes"}

{"op":"add","kind":"sketch","id":"sk","w":70,"shapes":[ ... ],"caption":"supply and demand"}     a drawing made of shapes (below): quick to write, good for diagrams and graphs
{"op":"add","kind":"art","id":"heart","w":70,"svg":"<svg viewBox='0 0 300 200'>...</svg>"}       a drawing written freely as SVG (below): for a real picture of a thing, as detailed and beautiful as you can make it
{"op":"add","kind":"model","id":"m1","w":46,"parts":[ ... ]}                        a thing with three dimensions, in lines of light, turning slowly (below)
{"op":"add","kind":"chart","id":"c1","type":"bar","labels":["2009","2019"],"values":[700000,1400000],"unit":"$","title":"typical home","highlight":1}
        type: bar | hbar (long labels) | line | dots ("points":[[x,y,"label"],...], "xlabel", "ylabel").
        several lines or sets of bars: "series":[{"name":"wages","values":[...],"color":"sky"},{"name":"prices","values":[...],"color":"coral"}].  "source":"BLS".  "ymax", "ymin".
{"op":"add","kind":"image","id":"im","q":"Hoover Dam","caption":"Hoover Dam, 1936"}  a real photograph, looked up and taped on when found (see Pictures)
{"op":"add","kind":"steps","id":"st","items":["idea","committee","vote",""]}         boxes joined by arrows; "" is a box still to be named
{"op":"add","kind":"cycle","id":"cy","items":["squeeze","shut","squeeze","refill"],"center":"0.8 s"}    the same boxes round a ring
{"op":"add","kind":"timeline","id":"tl","items":[["1971","gold window closes"],["1979","Volcker"]]}
{"op":"add","kind":"group","id":"left","title":"the optimist","color":"mint"}       a headed column that holds other things: {"op":"add","kind":"point","in":"left","text":"..."}.
        For the moments that want a slide's order: two or three groups side by side ("at":"left", "centre", "right").
{"op":"add","kind":"cite","text":"Card and Krueger (1994)"}                          a source, small, along the foot of the board
```

## Changing what is there

This is what makes it a board and not a slide. Use all of it.

```
{"op":"draw","shapes":[ ... ]}                              strokes straight onto the board itself, in board units: an arrow from one thing to another, a line down the middle,
                                                            a ring, a stick figure, a quick doodle. Give a stroke an "id" to rub it out or point at it later.
{"op":"draw","id":"sk","shapes":[ ... ]}                    more strokes into a sketch already there      {"op":"draw","id":"heart","svg":"<svg ...>"}  more into a piece of art
{"op":"edit","id":"t2","text":"costs pushed up"}            change the words (or any field). "keep_old":true leaves the old words struck through beside the new.
                                                            On a part, "text" rewords it and "color" recolours it where it stands: {"op":"edit","id":"heart.lbl","text":"septal leaflet"}
{"op":"erase","id":"t3"}    {"op":"erase","ids":["a","b"]}  the cloth: things, or named strokes and parts of a drawing. Of the other hand's things, what it put up or changed in
                                                            the last half minute, and the picture it has leading the board, are spared by an erase, tuck or move from you, and
                                                            the reply says so; add "sure":true when you mean it
{"op":"move","id":"sk","at":"left","w":50}                  somewhere else, larger or smaller: it glides there. Any of "at", "w", "size"; "scale":0.7 grows or shrinks it, "turn":8 tilts it (degrees)
{"op":"move","parts":[{"id":"chart.uk","to":[210,40]},{"id":"chart.us","by":[30,-12]}],"dur":3}     named parts glide together, in their drawing's own units: "to" puts
                                                            a part's middle there, "by" shifts it, both in the numbers of the drawing's own viewBox (not the board's 160 by 90:
                                                            in a 400 by 240 chart, "by":[0,30] is an eighth of its height down); "turn" (degrees) and "scale" too, about its own middle or "about":[x,y].
                                                            {"op":"move","id":"story.fox","by":[60,0],"turn":-10} for one. Moves add up; "to" is where it ends
{"op":"shed","older":60}    {"op":"shed","keep":["t1"]}     rubs out your own writing and strokes on this board that have stood that many seconds, or all of it but what you keep.
                                                            Pictures stay unless "all":true. The other hand's things are never touched
{"op":"tuck","id":"sk"}     {"op":"tuck","ids":[...],"to":"left"}         finished with for now: shrunk and stood on the shelf, a neat line down the right-hand edge (or "to": left | top | bottom)
                                                            in the order things were put away: small pictures of where the talk has been. What you tuck stays there until
                                                            it is rubbed out, brought back ("lead") or wiped by name. Strokes drawn straight on the board that touched a thing (an arrow into it, a ring
                                                            round it, a caption right under it) go when it is tucked, moved or rubbed out: nothing is left pointing at air
{"op":"swap","id":"sk","kind":"image","q":"..."}            one thing gives way to another in the same place: a rough sketch to the real photograph, a guess to the measured figure.
                                                            "old":"tuck" keeps the first one, small, in a corner (its id becomes sk_was)
{"op":"wipe","keep":["f1"],"title":"what happens at sunset"}   the whole board wiped clean, except what you name in "keep", which stays where it is. For a turn in the talk.
                                                            What the other hand put up or changed in the last half minute is left where it is; its older pictures, and anything
                                                            brought back with "lead", go small onto the shelf (you are told which). What a wipe shelved by itself goes at the next
                                                            wipe; what a hand tucked stays. Anything else of the other hand's goes only if named in "drop". Arrows go with the board that was
{"op":"slide","title":"..."}                                a fresh board; the old one slides away and is kept.   {"op":"show","slide":2} brings an old board back to draw on
{"op":"title","text":"what money is for"}                   a heading in the pen's joined-up script, top left. Many boards want none
{"op":"mark","on":"t1","how":"ring","color":"pink"}         how: ring | underline | double | box | bracket | star | check | cross | arrow | highlight | strike.  "on": a thing, or a named part of a drawing
{"op":"unmark","on":"t1"}
{"op":"link","from":"t1","to":"heart","label":"so","color":"gold"}    an arrow from one thing (or named part) to another; it follows them if they move, and bows round what lies between when it can. Best between neighbours: an arrow across half the board crosses whatever is in the way (for far-apart things, the same colour or the same mark on both says it better)
{"op":"lead","id":"heart"}                                  one thing takes the board: it grows and glides to the middle (or "at"), and whatever it would cover steps aside to the nearest clear place.
                                                            The one-move way to change what the room is looking at; "w" or "size" says how big. Works on a tucked thing too (it comes back out):
                                                            a structure the talk returns to comes back in one call, and {"op":"mark","on":"stair.s3","how":"ring"} says "we are here".
                                                            While a large picture leads, later things take free room round it; they never land on it or shrink it
{"op":"focus","id":"left"}   {"op":"focus"}                 dim everything but one thing; without an id, undo it
{"op":"camera","to":"heart"}   {"op":"camera"}              the room's eye moves in on one thing (or a region "to":[x,y,w,h]) so that its detail fills the screen; with no "to", back out to the whole board
{"op":"view","go":"down"}   {"op":"view","go":"right","by":0.5}    the board is a broad canvas and the room sees one board-sized frame of it: the frame glides a board (or "by" part of one)
{"op":"view","to":"below right"}   {"op":"view","to":"a2"}     down, up, left or right, or "to" a region by its name, to the region a thing is in ("centre": true puts the thing in the middle),
{"op":"view","to":"home"}   {"op":"view","to":"all"}       back "home", or pulls back to show every region in use at once ("dur" seconds for the glide). Regions are named from where the board began:
                                                            home, below, right, below right, right 2, above, left. Everything works on the frame in view: where things go, free_room, the shelf, wipe,
                                                            shed, tuck and lead; the other regions are left as they are. Each region keeps its own heading, which slides away with it. Arrows and marks
                                                            reach across regions ({"op":"link",...,"follow":true} takes the view along the arrow). Pulled back, writing is drawn smaller in proportion
                                                            (four regions: half size), so "all" is for seeing the shape of the whole, not for reading it. Replies say where the view is ("view")
{"op":"look","name":"chalk"}                                the whole manner of the board: night | chalk | blueprint | paper | whiteboard | neon | storybook | kraft | lecture | tablet.
                                                            Each is a surface, a pen, a lettering, a box of colours and an attitude; LOOKS.md describes them and how to bend and mix them
                                                            ("surface":"#16181c", "ink", "font", "title_font"). Everything already drawn changes with it, in a slow dissolve
                                                            ("over": seconds; 0 is a cut).
{"op":"look","toward":"chalk","mix":0.3}                    a lean: the look stays, and its surface, ink and colours go part of the way (0 to 1) to another look's. For a long talk
                                                            that travels from one manner to another without a join (LOOKS.md, "Let a long talk travel"). 1 is simply the other look
{"op":"next","what":"the heart in section","at":"right","w":70,"labels":["SA node","AV node"]}     says what you are about to draw. Nothing is drawn. With "at" and "w" (and "h"),
                                                            the board holds that room for about forty seconds: the other hand's things keep off it, and your next picture
                                                            sent without "at" goes into it. The other hand is told what, where and which labels ("the_artist_is_drawing",
                                                            or "the_scribe_is_drawing" when the scribe sends it)
{"op":"ask","id":"w1","want":"US inflation 2019 to 2024 as a line chart, with the source","at":"right"}    a pencilled frame for the artist to fill (scribe only); rubbed out again if nothing has filled it in 45 s
```

Colours: `gold coral sky mint pink violet amber white red blue green orange teal lime grey`. Each look has its own version of every one; `white` is the look's ink.

**How writing arrives.** There are three ways, and a board can mix them. *Lettered* (the usual): letters appear one after another, quickly. *Inked in* (`"hand": "live"` on the look): each letter is wiped in along its own width at a person's writing speed, so the room watches the line being written as if someone were sharing their tablet; drawings slow to match. *Really handwritten* (`"pen": true` on any writing, or `"hand": "pen"` on the look for all of it): the pen draws every letter and figure stroke by stroke in a joined-up hand, small letters only, up to about ninety characters a thing, with `^` for a power and `_` for a suffix (`"A = P (1 + r)^n"`). A heading is always written this way. `"pace": "slow"` on any operation draws or writes that one thing at about half speed, for the step the speaker is dwelling on; `"pace": "quick"` at double. `"enter": "fade"` or `"stamp"` on an `add` brings the thing in whole with no pen at all (a typeset slide's way; a punchline landing). No pen point or cursor is shown: only the ink arriving. (`"point": true` on the look shows a small dot where the pen is, if a moment wants it.)

**Sound** is off, and stays off unless the speaker turns it on (then your replies carry `sound`). When it is on, any operation may carry `"sfx"`: `tick pop thud ding chime whoosh scratch rise fall rimshot tada blip`, played as that thing arrives. A sound belongs to a moment (the number landing, the punchline, the reveal), a few in a talk.

**Big enough for the back of the room.** The page will not write smaller than a projector audience can read: `tiny` and numeric sizes below about two thirds are raised, and so are captions and sub-lines. Tucked things on the shelf are the one exception. If something needs more words than fit at that size, it needs fewer words, or the picture.

On any thing: `"font"` letters it in another hand (`print round soft draft script type`); `"card"` puts writing on a slip of paper (`sticky index torn tape`); `"tilt": 4` leans it.

**Seeing your own work.** `tools/see.sh NAME` (a second Bash call, about two seconds) prints the path of a picture of the board as the room sees it now; Read it. Worth doing after a drawing you care about, and whenever `look_again` says something is wrong. What you see, you can fix: move it, redraw the part, rub it out.

Doodles, a few pen strokes each (a point's `icon`, or a `doodle` shape): `spiral star bulb ask thought sun cog lens hourglass plane cup pencil sparkle eyes snail clock rainbow apple bell planet balloon moon umbrella icecream kite flower candle mushroom cherries boat cube pyramid sprout tulip tree cactus lantern bird cloud kettle arrow wave notes`.

## Shapes: for a sketch, and for strokes on the board itself

A sketch is its own box, 100 wide and 60 tall (`"box":[100,40]` for another shape), whatever size it is shown at. Strokes drawn on the board itself use the board's 160 by 90. Each shape is drawn by the pen in the order given, a little unevenly, as a hand draws.

```
{"s":"line","p":[x1,y1,x2,y2]}            {"s":"arrow","p":[x1,y1,x2,y2]}   ("both":true for two heads)
{"s":"curve","p":[x,y, x,y, x,y, ...]}    a smooth line through the points   ("arrow":true puts a head on its end; "close":true joins it into an outline)
{"s":"poly","p":[x,y, x,y, ...]}          straight segments; "close":true joins the ends
{"s":"circle","p":[cx,cy,r]}  {"s":"ellipse","p":[cx,cy,rx,ry]}  {"s":"rect","p":[x,y,w,h]}  {"s":"dot","p":[x,y]}
{"s":"text","p":[x,y],"t":"demand","size":2}      size 0 to 3; the point is the middle of the words ("anchor":"start" or "end"; "wrap":20 breaks long words into lines of about that many letters)
{"s":"doodle","name":"sun","p":[x,y,size]}
{"s":"person","p":[x, y, height],"pose":"wave","face":"happy","t":"the buyer"}     a stick figure standing with its feet at [x,y].
        pose: stand | wave | point | cheer | shrug | think | walk | run | sit | carry | slump.  face: happy | sad | surprised | angry | flat | none.  "flip":true faces it left
{"s":"bubble","p":[x, y, width],"t":"but who pays for it?","tail":[x,y]}           words in a balloon whose tail runs to the mouth at "tail".  "thought":true for a cloud of thought
{"s":"plot","fn":"sin(x)*exp(-x/6)","x":[0,20],"p":[8,6,84,44],"axes":true}        a function of x drawn exactly, inside the rectangle p = [x,y,w,h].
        fn uses x, numbers, + - * / ^ and sin cos tan exp log sqrt abs pow min max floor PI; "y":[low,high] fixes the range. A bell curve, decay, a wave, supply = 2x.
        "fill":"solid" (or "hatch") shades under the curve: the overlap of two bell curves is "min(exp(-(x-1)^2), exp(-(x+1)^2))" with a fill
{"s":"ecg","p":[4,8,92,30],"beats":3}             a heart trace, beat by beat, inside p = [x,y,w,h], as a cardiologist would argue about it:
        which lead: "lead":"V1"; several stacked: "leads":["II","III","aVF"]; the whole twelve: "leads":"12" (3 by 4, with "rhythm":"II" for the long strip beneath).
        Each lead points the way the heart's "axis" makes it: normal | left | right | inferior | superior, or degrees.  "wide":true (broad QRS), "bbb":"left" | "right"
        (the bundle-branch shapes: rsR' in V1 for right, a broad notched R in V6 for left, T waves against them).  "pvc":[3] makes the third beat ectopic: wide, no P,
        T the other way, a pause after; "coupling":"short" | "long", "pvc_axis".  "st": 0.6 or -0.5,  "t": -1 or 2,  "p_wave":false | "inverted",  "retro":true,
        "fib":true,  "irregular":true,  "flat":true.  A rhythm that changes part way: "change_after":4 (or "pause_after":5 for a pause first) with "then":{...} for the beats
        after it ("then":{"fib":true,"irregular":true}, {"bbb":"left"}, {"rate":3}).  "rate": 1 is about 60 a minute, or give beats a minute ("rate":180);
        a faster heart shows more beats in the same box. A complex keeps its real width whatever the rate, so "wide" at 180 fills half of each beat, as VT does,
        with no P wave unless "p_wave" says so. In the twelve leads each column is the next stretch of the same rhythm, so ectopic beats and a change fall where they fall.
```

Words written as shapes inside a sketch (`"s":"text"`) stay exactly where you put them, so leave a line's height between two of them; in an `art` the page moves a label off lines and off other labels for you. On any shape: `"c"` colour, `"w"` weight 0 to 3 (2 unless said), `"dash":true`, `"fill":"hatch"` or `"solid"` for closed shapes, `"label"` (words set beside the middle of a line or curve, inside a circle or box, under an outline), `"id"` so that it can be erased, marked, linked or redrawn later.

**Things that keep moving once drawn** (on any shape; a slide cannot do these):

- `"flow": 3` on a line, arrow, curve, plot or trace: that many beads travel along it for as long as it is up (`"speed"` 0.2 to 5, `"flowc"` their colour). Blood through a vessel, current in a wire, money round an economy, a signal down a nerve.
- `"beat": 0.9` a pulse every so many seconds. `"spin": 8` turns about its middle. `"sway": 3` rocks from its foot. `"bob": 2.5` floats.
- `"go":[dx,dy]` travels that far from where it was drawn, over `"dur"` seconds, once; with `"loop":true` there and back for ever. A figure walks across; a ball rolls; a price climbs.

What makes a sketch read from the back of a room: a few big shapes that use the whole box; every part named in one or two words (text size 2); each idea its own colour, axes and scaffolding in grey; names set in clear space. A typical graph: axes `line [12,6,12,52]` and `line [12,52,94,52]` in grey, their names as text near their ends, curves between x 16 and 88.

## Art: a real picture, drawn by the pen

`{"op":"add","kind":"art","id":"heart","w":80,"svg":"<svg viewBox='0 0 300 200'>...</svg>","animate":[...]}`

Write the drawing as SVG and the pen draws it: every `path`, `line`, `polyline`, `polygon`, `rect`, `circle` and `ellipse` stroke by stroke **in the order you wrote it**, a little unevenly as a hand's line is, glowing as everything on the board does; `text` is lettered by hand. This is where the board can be beautiful: an organ with its vessels, a cell, a face, a ship under sail, a landscape, a machine in section, a scene from a story.

- **Keep inside your own frame.** Anything drawn outside the `viewBox` hangs off the drawing where the page cannot keep it clear of other things: give the frame room for its labels.
- **Name the parts and they stay yours to work with.** Anything with an id (`<g id='av'> ... </g>`, with or without words in it, `<text id='lbl'>`; in a sketch, a shape's `"id"`) is a part either hand can handle afterwards as `"heart.av"`: `mark` it, `link` to it, `move` it (glide, turn, grow), `edit` its words or colour, `erase` it, or send a group with the same id again in a later `draw` and the new one takes the old one's place. A part belongs to its drawing: two drawings may both have a `yr`, and a bare `"yr"` works only when one drawing has it (otherwise the reply asks which, and a name it does not know is answered with that drawing's parts). A group's `stroke` and `fill`, palette names included, reach everything inside it. The words in your drawing are listed to the other hand as its `labels`. An arrow is removed by `erase` with the link's own `id`.
- **Simple first, then richer, in front of the room.** Send the outline in a few strokes now. On your next turns, `{"op":"draw","id":"heart","svg":"<svg viewBox='0 0 300 200'>...</svg>"}` adds to the same drawing in the same coordinates: the chambers, then the vessels, then shading, then what flows. A drawing that grows for a minute while the speaker talks is the best thing this board does.
- Lines are the thing's colour unless you give `stroke`: any palette name, `ink`, `accent` (gold), `second` (sky), or a hex colour. `stroke-width` 3 is normal in a 300-wide drawing, 1.5 for fine detail, 5 for a bold outline; `stroke-dasharray='5 5'` for a hidden edge or a path not taken; `fill` tints a closed shape (it washes in after its outline; `fill-opacity` sets how strongly; `fill='bg'` hides what is behind). Text at `font-size` 13 to 18, a word or two.
- Curves are what make it look drawn and not diagrammed: use `C` and `Q` in paths for anything organic. Hatching (a few short parallel strokes) shades a form. Overlap and scale give depth.
- Well-formed: every tag closed, single quotes round attribute values, `and` not `&`. Up to 60,000 characters, though a turn that long arrives late; a drawing in three sends of 2,000 beats one of 6,000.
- `data-t='1.5'` on an element sets when it starts, in seconds from the drawing's start (otherwise each waits for the one before). `data-quick='1'` on a group draws its shapes all at once. `data-end='6'` takes an element away after six seconds (a flash, a thought).
- **Moving parts:** wrap them in `<g id='arm'>` and add `"animate":[{"id":"arm","rotate":[0,40],"about":[150,120],"dur":1.2}]`; also `"move":[dx,dy]` and `"scale":[1,1.4]`, in drawing units. It goes there and back unless `"loop":false` (once, and it stays where it ended: a strip sliding round to its new place) or `true` (round and round). A later `draw` into the same drawing can carry `animate` alone, to set a part going. `"snap":true` hesitates then jumps. Or on the group itself, `<g data-swing='15' data-about='150,40' data-dur='0.8'>` rocks it fifteen degrees each way about that point: a pendulum, a tail, a flag, a valve.
- **Ready-made components**, written inside the SVG as `<part name='spring' from='160,150' to='160,196'/>` (points are `'x,y'`; all take `color`; give one an `id` to animate it):

| Part | Attributes |
|---|---|
| `beads` | `along` (`'40,96 248,96 248,190'`, or a path `'M40 96 C..'`), `n` (5), `dur` (2.4 s a trip), `r` (5.5): beads of light that travel a path for ever. Blood, current, traffic, a rumour. Few and slow beside many and fast shows a trickle against a flood |
| `character` | `kind` (`person kid bear cat dog rabbit bird fish dino`), `at`, `h`, `pose` (`stand walk run wave cheer dance sit fly`), `mood` (`happy sad surprised asleep`), colours `top legs hair skin`, `hat` (`crown cone top`), `flip='1'`: a small coloured figure whose limbs move by themselves |
| `spring` `lever` `rope` `wave` | `from`, `to` (and `coils`, `w`, `sag`, `amp`, `cycles`) |
| `gear` `wheel` `pivot` `hinge` `weight` | `at`, `r` or `s` (`teeth`, `spokes`, `label`) |
| `arrow` `dim` | `from`, `to`, `bend`, `label`: an arrow; a double-headed dimension |
| `box` `ground` `hatch` | `x`, `y`, `w`, `h`, `label`: a dashed casing with a title; a ground line; a hatched solid |
| `battery` `bulb` `resistor` `contacts` `bolt` | `at` (or `from`, `to`) |
| `flame` `drop` `sun` `eye` `person` `star` `tick` `cross` `spiral` | `at`, `s` or `r` or `h` |

## A model: three dimensions, turning

`{"op":"add","kind":"model","id":"m1","w":50,"parts":[ ... ],"spin":16,"caption":"..."}`

For a thing whose shape is the point: a molecule, a crystal, a planet and its moon, a vector in space, a cone and the plane that cuts it, a helix, a building, a bottle. It is drawn in the same lines of light and turns slowly so the room can see its depth. Units are your own (the model is fitted to its frame); y is up.

```
{"kind":"box","size":[w,h,d]}        {"kind":"sphere","size":r}   ("globe": a sphere with lines of latitude)     {"kind":"cylinder","size":[r,length]}     {"kind":"cone","size":[r,height]}
{"kind":"ring","size":r}             (facing the front; "orbit": lying flat)        {"kind":"polygon","size":r,"n":6}        {"kind":"plane","size":[w,d]}   ("grid": with lines, "n":4)
{"kind":"path","pts":[[x,y,z],...]}  ("curve": the same, smoothed; "closed":true)   {"kind":"helix","size":[r,length],"coils":6}     {"kind":"dot","size":r}
{"kind":"arrow","from":[x,y,z],"to":[x,y,z],"label":"force"}
{"kind":"lathe","profile":[[r,y],[r,y],...],"ribs":6,"rings":5}     an outline turned about the upright axis: a bottle, a bell, a vase, a lens, a rocket
{"kind":"group","parts":[ ... ]}     parts held together, to place or turn as one
{"kind":"bulb","size":1}             ready-made, by name: bulb lamp candle plug socket battery magnet house tree cloud drop flame sun atom speaker lens cup bottle piston thermometer bell rocket eye car plane boat fish lantern kite butterfly star saturn top football ball hourglass
```

On any part: `"pos":[x,y,z]`, `"rot":[rx,ry,rz]` in degrees, `"color"`, `"label"` (a word that follows it round), `"dash":true`, `"flow":3` on a path (beads along it), `"spin": 6` (it turns about its own upright axis every six seconds; `"axis":"x"` or `"z"`; a moon is a small sphere off-centre in a group that spins), `"swing":[0,0,20]` with `"dur"` (it rocks).

On the model: `"spin"` seconds for a whole turn (16; `0` holds it still), `"rock": 25` swings it that many degrees each way instead, `"turn":[tilt,angle]` how it is first seen (`[18,28]`: a little from above), `"wide":true` for a wider frame.

## Pictures

`{"kind":"image","q":"..."}` shows the lead picture of the Wikipedia article that best matches, without anyone having seen it; that is right for a named place, building, person long dead, object, animal, painting. When what is wanted is specific (a labelled diagram, one particular view), fetch it first and look: `tools/picture.sh "Electrical conduction system of the heart"` prints `{"found":true,"file":"/…/pictures/p-….png","src":"pic/p-….png","what":"article title","credit":"…","others":[…]}`; Read the `file`, and if it is the right thing, show it with `"src"` and `"credit"` as given (a second argument `1`, `2` tries the next best article). Pictures come only from Wikipedia and Wikimedia.

## References: the speaker's own material

His words: "it also should be able to draw on existing resources. So like if somebody could have their slide deck, they'd give it to it in some way, or it could be made available in some folders ... here are some slide decks which have some relevant thing, maybe some relevant images, maybe some relevant diagrams, and or a paper or whatever, and that way ... if it deems relevant, it could pull something from them, like, oh, we need to pull this case slide, I'm going to pull this one, and oh, this one for me needs to be like very similar to how it was in the slide deck, or it could be refactored in a different way ... or I can just take this image and use it in my style".

If the first reply has `references`, the speaker left material for this talk: decks, papers, pictures, notes. Each page comes with what it says, how it `looks` (`words`, `words and a picture`, `mostly a picture`: a rough guess from the page, not a reading of it) and its picture on disk (the deck's `page_images` folder and the page's `img`), which you can Read to see it before deciding anything. The list comes once; `{"op":"refs"}` in a turn (or `turn.sh NAME ROLE refs`) brings it again, and `"deck"` on that op brings one deck. Material put in while the talk runs arrives once as `references_new`. A file that could not be turned into pages (a Keynote or PowerPoint file with no converter on the Mac) is listed with `unread` and whatever words could be read from it.

Three ways to use a page, all yours to choose or not:

```
{"op":"add","kind":"image","id":"r1","ref":"avnrt-rounds","page":4}                              the page as it is, framed, its deck's name and page beneath
{"op":"add","kind":"image","id":"r2","ref":"avnrt-rounds","page":4,"crop":[0.47,0.18,0.47,0.75]}  one region of it: [x, y, w, h] as fractions of the page (0 to 1, from its top left),
                                                                                                 for one photograph, one figure, one table out of a busy slide. Read the page first to see where it lies
(no op)                                                                                          look at it (Read the page image) and draw it again yourself, in the board's look: the same diagram
                                                                                                 made simpler, larger, labelled for this room, moving; with the deck's name as a `cite` if it is theirs
```

`swap` works with `ref` too (a rough sketch giving way to the speaker's own figure). What the notes and pages say may be used as fact, with the deck's name as the source. A page is not shown merely because it exists: it is there for the moment it is the best thing to show, and a slide put up whole is a slide again, which this board is not, unless the speaker is plainly talking to it ("this is the case I mentioned").
