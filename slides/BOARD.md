# The board: everything it can do

This is the reference for its author, who owns words and pictures alike. Read `AUTHOR.md` first; it says what the board is for. This file says what is possible. None of it is a rule about what to use: the tools are here so that whatever you decide to make is easy.

It is one board, like a teacher's. Nothing on it is laid out for you in columns. You write and draw where you choose, and afterwards anything can be moved, shrunk into a corner, rubbed out, swapped for something better, or wiped away. Everything is drawn by one pen, stroke by stroke, while the room watches.

The board is also a canvas larger than the screen: the room sees one board-sized frame of it, and `view` glides the frame. A worked example, a diagram that subdivides: the heart goes up in the frame you start in; when the talk turns to its four chambers, `{"op":"view","go":"down","by":0.5}` slides the frame half a board down, the heart's lower half still in sight at the top, and the four chambers are drawn beneath it, linked up to the heart (`link`); `{"op":"view","to":"home"}` comes back, and `{"op":"view","to":"all"}` at the end pulls back to show the whole tree. The full op is under "Changing what is there".

## A repertoire of moves

A good explainer film has a vocabulary, and the board has a ready way to make each move, so that live, with no time to spare, the right one is a line away. These are starting points to combine and go beyond, never a list to stay inside; each is explained further down.

| The move | One way to make it here |
|---|---|
| **Build** a picture while he talks | an `art` in layers: outline now, then `draw` into the same id (detail, wash, what flows); light `pencil` first, then `<paint>` inks it |
| **A scene as the stage** | one wide `art` or `map` is the ground, and the rest happens in it: `draw` into its id, or stand a word, an icon or a figure in it with `"over": true` and `"near": "scene.part"` (or a named `spots` place), so it stays where you mean it and is not moved to a clear corner |
| **Push in** on a detail, **pull back** to the whole | `{"op":"camera","to":"heart.av","zoom":1.7,"for":6}`; `{"op":"view","to":"all"}` |
| **Hold on a still** | a photograph with `"drift": true` (a slow push-in that settles), `spots` named in it, a `mark` on one |
| **Cut** to a new board, in a manner that means something | `{"op":"slide","title":"...","how":"zoom"}` pushes through the old board into the new (going inside a thing); `"out"` pulls back (the bigger picture); `"up"` and `"down"` change level; `"fade"` dissolves; left out, the old board slides aside |
| **Match cut**: one thing stays while the world changes round it | `{"op":"wipe","keep":["fig"]}`; or `move` it to a corner and build beside it; `swap` a rough thing for the real one in place |
| **Reveal** something prepared | `"hold":"NAME"` on its ops while he leads up to it, then `{"op":"reveal","id":"NAME","wipe":true}` |
| **A timed sequence** from one send | `"after": seconds` on any op: the map now, the first route `"after": 2`, a spotlight `"after": 5`, the label `"after": 6`, while you go on listening |
| **Something travels** | `move` with `parts` (each with `by`, `arc`, `delay`); `<part name='beads'>` along a path; `routes` with `flow` on a map |
| **Stretch and squash** | `animate` with `"scale": [[1,1],[1.6,0.6]]` and `about`: a distribution spreading out, a spring compressed, a budget squeezed |
| **A crowd reshuffles** | a `crowd`, then `{"op":"draw","id":"c","arrange":"split"}` |
| **A number lands** | `{"op":"add","kind":"big","text":"$2,500 a year","from":0}` counts up to its value; `"enter":"stamp"` sets a word down whole |
| **Call out** the thing being said | `cue` armed ahead; `mark` with `spotlight`, `laser`, `highlight`; a `label` with `life` |
| **Side by side** | `{"op":"lead","id":["before","after"]}`; two `crowd`s, two maps, a photograph and its drawing |
| **Put it aside and bring it back** | `tuck` to the shelf and `lead` it back; `{"op":"show","slide":2}` returns to an old board as it was, ready for what has happened since to happen to it (`move` a part, `draw` on it) |
| **Rub out, thin out** | `erase` (it is rubbed away), `shed` old writing, `fade` labels aside for a few seconds |
| **Characters and props** | `icon` with `anim` (23,000 pictures in the look's own manner); `<part name='character'>` with a pose and mood; stick figures and balloons in a `sketch` |
| **The real thing** | `tools/picture.sh` (Wikipedia, or all of Wikimedia Commons) with `"enter":"develop"`; an `art` laid `on` the photograph to trace or label it; a `map` of the real place |
| **Data, exactly** | `chart` with real figures and a `cite`; a `plot` of a function; an `ecg` |

And the forms of thinking on paper, which are as much the board's as the film's:

| The form | One way to make it here |
|---|---|
| **A point and its sub-point** | a smaller line `"at":"under ID"` (`"size": 0.85`, a quieter colour: smaller than that is lost from the back of a room); a `group` with a title and children |
| **A note in the margin**, a post-it, a scrap | any writing with `"card"`: `sticky`, `index`, `torn`, `tape`; or on a small object: `tag` (a price tag), `ticket`, `label` (masking tape), `badge` (a sticker), `stamp` (inked on); `"tilt"`; `"enter":"stick"` presses it on; `"life"` if it is only for the moment (`tools/quick.sh NAME note "..."` does it in one) |
| **A chain of reasoning** | `steps`, or things joined with `link` (an arrow with a word on it); a `cycle` when it closes on itself |
| **A fork, a tree, a table** | drawn in a `sketch` or an `art`, the words set in its cells or at its branches |
| **A worked sum** | `formula` lines one under another, the step that matters marked; a `big` for the answer |
| **A correction** | `mark` with `strike` and the right word beside it; `edit` with `"keep_old": true` |
| **Gathering, weighing, contrasting** | a `bracket` round several lines; two columns of your own placing; a balance or a tug-of-war drawn as art |
| **A second voice** | a balloon in a `sketch`; a `quote` with `by`; a slip in another hand (`"font"`) |

## Where things go

The board is **160 wide and 90 tall**; x runs to the right, y **downward**; `[0,0]` is the top left corner. Every thing you add may say where it goes with `"at"`:

```
"at":"top left"            a part of the board: top left | top | top right | left | centre | right | bottom left | bottom | bottom right
"at":"right of sun"        beside something already there: right of | left of | under | above  + its id (a thing, or a named part of a drawing)
"at":[84,12]               its top left corner, exactly
(nothing)                  words go under the last words written; a drawing goes to the open side; otherwise the next clear place down the board
```

`"w"` is its width in board units (a drawing 64 wide covers two fifths of the board; 100 is most of it; 30 is a small aside). `"size"` is how large its writing is: `"small"`, `"large"`, `"huge"`, or a number: 1 is normal and 2 very large, down to 0.8 for writing and 0.5 for a block such as a chart, up to 3.2. A line of normal writing is about 4 tall and holds about 28 letters in 64 of width.

**Nothing lies across anything else unless you mean it.** That is the board's own rule, and it keeps it for you: a new thing whose place is taken goes to the nearest clear place; a thing that grows, or a heading that lengthens, makes whatever it would cover step aside (the smaller or the newer moves, and shrinks a little if there is nowhere to go); a thing running off the edge is brought back in, and a picture (the lead one too) is kept wholly inside the frame, shrunk if it must be; a label in an `art` that lies across lines or other words is nudged a little (about its own height at most, or set a little smaller), and if that does not clear it, it stays where you put it and the reply says which label lies on what, for you to move, drop or give a fresh view. The board never carries a label across a drawing; when it moves a thing more than a little, the reply says where. `"over":true` says you mean it to lie on top (a label on a photograph, a small thing in an empty corner of your own big picture). So say roughly where and how big, and spend your attention on the composition. What the board cannot do is make a crowded board uncrowded, or judge your drawing (`tools/see.sh`). A figure, a doodle or a word drawn straight on the board with `draw` also lands clear unless it says `"over":true` (lines, arrows and rings go exactly where you put them). A picture drawn past its own frame has the frame widened round it, the drawing staying where it was.

**Return means return.** A drawing put away (`tuck`) is kept as it was drawn: nothing on the shelf enlarges its labels or widens its frame. When it comes back (`lead`, or a `move` with `w`), it comes back in one glide, at the width asked, at its own proportions, its labels at the sizes you gave them; loose writing in the way steps aside rather than the picture shrinking. If it still cannot have the width, the reply says so plainly with why (`"a-ra: asked 100 wide, is 46 wide: at 100 wide it would be 120 tall and the board is 90"`, or which things hold the room beside it).

**Labels by part.** A label written as its own thing beside a named part (`{"op":"add","kind":"text","text":"AV node","at":"right of heart.av"}`) is set in the picture's own empty space beside that part (judged by the drawn lines, not by boxes; a long label may fold onto two lines to fit), with a short thin leader if it is not touching; only where there is no room inside does it go just outside, on the side nearest the part. It stays with the part when the picture moves or grows, goes onto the shelf with it, and comes back with it; `spots` name places in a photograph the same way (below). Labels written inside an art are measured against the drawing as it stands on the board: raised toward the back row's floor while the drawing is standing small, back to your size as it grows, and left alone while it is on the shelf.

**Writing beside the lead picture.** When one picture leads the board (the one set by `lead`, or else the largest), a label that names one of its parts (`"at":"right of heart.av"`) goes beside that part, as under Labels by part, not into a column; other writing that would otherwise be pushed far from where it asked to go is set in the clear band beside the picture, re-wrapped to fit it if need be. Writing is never shrunk below what the back row can read: if no band or region has room, it goes as near as it can and `look_again` says the board is too full. A `lead` leaves that band by itself (a lead picture takes about two thirds of the board's width, leaving a column for writing, unless you give `w` and `at`).
- Every word inside an `art` is a part even if you did not name it (`<text>` without an id is given one, `w12`), and so is every shape drawn without an `id`, in a sketch or straight on the board (`fig13`, `arro14`, `line15`): the listing shows those names, so a stray arrow can be rubbed out alone (`{"op":"erase","ids":["s-curve.arro14"]}`). Rubbing out a named group takes the named parts inside it with it.

## What a reply can carry

Only what applies is there.

- `free_room`: the parts of the board that are still empty (`["top right","bottom"]`).
- `look_again`: what the board moved for you (`"t3 was lying across sun and has been moved clear"`: check it still sits by what it belongs to), and what it could not settle and still looks wrong from the back of the room (`"t3 and sun overlap"`, when there is no room left). Fix that as a person at a board would: tuck something away, shrink one, wipe.
- `gone`: things of yours that are no longer there (rubbed out by the page, or a photograph that could not be found). `the_page_itself_did`: what else the page changed since your last turn (a passing note taken away, a cue that fired).
- in `board`, each thing's `box`: `[x, y, width, height]`; `look`, the look the room is seeing (or that none has been chosen yet); and `earlier_slides`, each past board's number, title, what it `has` on it, and `stood_s`, how long it stood. A scene people already know, brought back with `show` and changed, is often the best next picture.
- `this_board`: `up_s` (how long this board has stood), `words_said_since`, `things` and `writing` (how many things it holds, and how many of them are writing), and to a streaming author `picture_ago_s` (how long since the drawing itself last changed). Facts to judge your own pace by.
- `new` (settled words since your last turn; `ended` finishes the sentence you had as `unfinished`), `unfinished` (the half-heard sentence: the live edge), `said_before_that` (the last of what you had already, for context), `said_before` on your first turn.
- `addressed_to_you`, `perhaps_to_you` (speech to the board: see "Tom talks back"), `the_speaker_typed_this_for_you` (take it seriously), `starting_approach` (how the speaker would like the story told, whatever the look: a preference to adapt freely, with their note and what they say later), `the_speaker_chose_a_look_to_start_in` (their taste or their room; the board is already in it, yours to bend, or to leave when the talk plainly wants another).
- `the_talk_moved_on` (after a `check`), `while_you_composed` (now and then, how much was said during a long turn), `held` (what waits off the board), `proposals` (rare: options a proposer has prepared off the board, to reveal, adapt or let go), `warnings`, `used`, `view` and `in_view`, `references`.
- `quiet_s`, `the_room_is_quiet`, and `stop` with its `why`. `private_session` means the speaker asked that nothing of this talk be kept on the computer: the server writes no record, and you keep no notes or files of it either.
- `what_a_viewer_sees`: one line, when it has changed: the main picture's real size on the board, how many labels it has and how small the smallest is, and whether anything overlaps (`"a-ra (the main picture) stands 46 of 160 wide and 40 of 90 high, 21 labels, the smallest 1.6% of the board high (too small for the back row); 2 overlaps between things"`).
- `a_picture_of_the_board`: the path of a picture of the board as the room sees it, taken in the background at most once a minute when it has changed. "Seeing your own work", below, is how to take one now.

**The plan.** `{"op":"plan","text":"..."}` is never drawn. The board keeps the latest one and puts it at the top of every reply as `the_plan` (`text`, `by`, `age_s`) until you send another.

## Things

Every thing you may want to touch again needs an `id` you choose (short: `t1`, `heart`, `q`). Ids belong to the board they are on.

```
{"op":"add","kind":"text","id":"t1","text":"prices follow money","at":"top left","size":"large","color":"gold"}
        Writing, straight on the board, in any colour. The plainest and most useful thing there is. Long text wraps at "w".
{"op":"add","kind":"point","id":"p1","text":"too few goods","n":1}                  writing with a mark in front: n (a number in a ring) or icon: "check" "cross" "dash" "arrow" or a doodle by name
{"op":"add","kind":"big","id":"n1","text":"40%","caption":"of hours could be automated","color":"gold"}     one number or one word, very large; it shrinks to fit the clear room there is ("fit": true does the same for large writing)
{"op":"add","kind":"formula","id":"f1","text":"CO = HR × SV","color":"gold"}        an equation or definition, set large. Unicode maths: × ÷ ± ≤ ≥ ≈ ≠ → ∞ √ ∑ ∫ ∂ Δ π θ λ μ σ, x², x₁, ½
{"op":"add","kind":"quote","id":"q1","text":"in the long run we are all dead","by":"Keynes"}

{"op":"add","kind":"sketch","id":"sk","w":70,"shapes":[ ... ],"caption":"supply and demand"}     a drawing made of shapes (below): quick to write, good for diagrams and graphs
{"op":"add","kind":"art","id":"heart","w":70,"svg":"<svg viewBox='0 0 300 200'>...</svg>"}       a drawing written freely as SVG (below): plain lines, or as rich as the thing deserves:
        "<svg viewBox='0 0 300 200'><part name='orient' shape='heart' from='right' up='head' at='40,40' size='60'/><path id='ra' d='M90 60 C..Z' stroke='nib' fill='water:coral' shade='soft'/>...</svg>"
{"op":"add","kind":"image","id":"p7","ref":"DECK","page":7,"w":60}   then   {"op":"mark","on":"p7","at":[0.42,0.61],"r":0.04}     the speaker's own page, a point on it ringed
{"op":"add","kind":"model","id":"m1","w":46,"parts":[ ... ]}                        a thing with three dimensions, in lines of light, turning slowly (below)
{"op":"add","kind":"chart","id":"c1","type":"bar","labels":["2009","2019"],"values":[700000,1400000],"unit":"$","title":"typical home","highlight":1}
        type: bar | hbar (long labels) | line | dots ("points":[[x,y,"label"],...], "xlabel", "ylabel").
        several lines or sets of bars: "series":[{"name":"wages","values":[...],"color":"sky"},{"name":"prices","values":[...],"color":"coral"}].  "source":"BLS".  "ymax", "ymin".
{"op":"add","kind":"image","id":"im","q":"Hoover Dam","caption":"Hoover Dam, 1936"}  a real photograph, looked up and taped on when found (see Pictures)
{"op":"add","kind":"steps","id":"st","items":["idea","committee","vote",""]}         boxes joined by arrows; "" is a box still to be named
{"op":"add","kind":"list","id":"rank","items":[{"id":"mars","text":"A crewed ship to Mars","by":"Lee","value":"20%"}, "plain words do too"]}
        anything kept in order: a ranking, an agenda, votes, scores, ideas to come back to. The board keeps the order, so you say only what changes and the room sees the rows travel:
        {"op":"edit","id":"rank","swap":["mars","ai"]}   {"op":"move","id":"rank.ai","to":1}   "order":["ai","mars"]   "sort":"high"   "set":[{"id":"ai","value":"5%"}]   "back":true (the order before; 2 for the one before that)
        Everything on a row goes with it: "by", "value", "note" (its small print), "maybe" (what someone has proposed, pencilled in until it is settled; "" takes it away), "done", "color" (a person's or a side's).
        A row is a part, by its name or by where it stands now: rank.ai or rank.3 can be marked, edited or rubbed out alone. A new row is a "set" with a new id and its text, and "to" for its place.
        "bars":true draws each value as a length. "numbers":false for plain dots, "cols":2, "title", "size", "w". The writing grows with the width: a list the whole table is working on can have most of the board ("w":130), one only kept at hand can be small at the side.
{"op":"add","kind":"cycle","id":"cy","items":["squeeze","shut","squeeze","refill"],"center":"0.8 s"}    the same boxes round a ring
{"op":"add","kind":"timeline","id":"tl","items":[["1971","gold window closes"],["1979","Volcker"]]}
{"op":"add","kind":"group","id":"left","title":"the optimist","color":"mint"}       a headed column that holds other things: {"op":"add","kind":"point","in":"left","text":"..."}.
        For the moments that want a slide's order: two or three groups side by side ("at":"left", "centre", "right").
{"op":"add","kind":"cite","text":"Card and Krueger (1994)"}                          a source, small, along the foot of the board
```

## Changing what is there

This makes it a board, not a slide.

```
{"op":"draw","shapes":[ ... ]}                              strokes straight onto the board itself, in board units: an arrow from one thing to another, a line down the middle,
                                                            a ring, a stick figure, a quick doodle. Give a stroke an "id" to rub it out or point at it later.
{"op":"draw","id":"sk","shapes":[ ... ]}                    more strokes into a sketch already there      {"op":"draw","id":"heart","svg":"<svg ...>"}  more into a piece of art
{"op":"edit","id":"t2","text":"costs pushed up"}            change the words (or any field). "keep_old":true leaves the old words struck through beside the new.
                                                            On a part, "text" rewords it and "color" recolours it where it stands: {"op":"edit","id":"heart.lbl","text":"septal leaflet"}
{"op":"erase","id":"t3"}    {"op":"erase","ids":["a","b"]}  the cloth: things, or named strokes and parts of a drawing
{"op":"move","id":"sk","at":"left","w":50}                  somewhere else, larger or smaller: it glides there. Any of "at", "w", "size"; "scale":0.7 grows or shrinks it, "turn":8 tilts it (degrees), "flip":true mirrors a drawing left to right (its words stay readable; also on an add with "from")
{"op":"move","parts":[{"id":"chart.uk","to":[210,40]},{"id":"chart.us","by":[30,-12]}],"dur":3}     named parts glide together, in their drawing's own units: "to" puts
                                                            a part's middle there (a word as if written with that x and y), "by" shifts it, both in the numbers of the drawing's own viewBox (not the board's 160 by 90:
                                                            in a 400 by 240 chart, "by":[0,30] is an eighth of its height down); "turn" (degrees) and "scale" too, about its own middle or "about":[x,y].
                                                            A label moved onto other words or lines is nudged a little, or left and said; "over": true keeps it where you put it.
                                                            {"op":"move","id":"story.fox","by":[60,0],"turn":-10} for one. Moves add up; "to" is where it ends; its labels ride along ("upright":true keeps them level)
{"op":"shed","older":60}    {"op":"shed","keep":["t1"]}     rubs out the writing and strokes on this board that have stood that many seconds, or all of it but what you keep.
                                                            Pictures stay unless "all":true. If nothing is old enough, the reply says how long the oldest has stood
{"op":"shed","in":"heart","older":60}                       inside one drawing: its later layers (named parts, and unnamed labels and strokes sent after the first drawing) not referred to for that
                                                            long fade out; the first drawing stays. "keep":["ra"] spares parts. For one picture that has carried a whole talk
{"op":"labels","id":"heart"}                                nudges every label in that drawing a little off lines and other words, as the board does by itself after each layer;
                                                            a label that cannot be cleared that way is named in the reply for you to move or drop. It never carries one far
{"op":"tuck","id":"sk"}     {"op":"tuck","ids":[...],"to":"left"}         finished with for now: shrunk and stood on the shelf, a neat line down the right-hand edge (or "to": left | top | bottom)
                                                            in the order things were put away: small pictures of where the talk has been. The shelf never covers what stands
                                                            on the board: where it would, the thing goes to clear room nearby, or the reply says there is none. What you tuck stays there until
                                                            it is rubbed out, brought back ("lead") or wiped by name. Strokes drawn straight on the board that touched a thing (an arrow into it, a ring
                                                            round it, a caption right under it) go when it is tucked, moved or rubbed out: nothing is left pointing at air
{"op":"swap","id":"sk","kind":"image","q":"..."}            one thing gives way to another in the same place: a rough sketch to the real photograph, a guess to the measured figure. Rings, places and drawings laid on the old one stay on top of the new one where they were (`"marks": false` lets them go with it).
                                                            "old":"tuck" keeps the first one, small, in a corner (its id becomes sk_was)
{"op":"wipe","keep":["f1"],"title":"what happens at sunset"}   the whole board wiped clean, except what you name in "keep", which stays where it is. For a turn in the talk.
                                                            What you placed or brought back on purpose (a "move", a "lead", the shelf) stands small on the shelf instead, and the reply
                                                            says which: name it in "drop", or erase it, when it is done with. Arrows go with the board that was
{"op":"slide","title":"..."}                                a fresh board; the old one slides away and is kept.   {"op":"show","slide":2} brings an old board back to draw on
{"op":"title","text":"what money is for"}                   the board's heading, in the look's own style and place (a large line of writing is only a line). Many boards want none. On night and paper, one written all in small letters is penned in the joined-up script
{"op":"mark","on":["board.k1","board.k2","t3"],"how":"box"}   one ring or box round several things or strokes together
{"op":"mark","on":"t1","how":"ring","color":"pink"}         how: ring | underline | double | box | bracket | star | check | cross | arrow | highlight | scribble | strike | laser | spotlight. Each is drawn on by hand, stroke after stroke; a highlight sizes itself to what it covers (a broad sweep over a picture, a narrow pass over a word), and `size` (0.5 to 3) overrides.  "on": a thing, or a named part of a drawing; with "at": [x, y] (fractions of a picture or drawing) a place in it
                                                            (a ring goes round the part's strokes, not its label; "words": true takes the label in). A mark is a gesture timed to the word: it fades after
                                                            about ten seconds ("secs"), and a new mark on the same thing takes over from it; "stay": true keeps it ("we are here"). Strike, check and cross stay.
{"op":"unmark","on":"t1"}
{"op":"link","from":"t1","to":"heart","label":"so","color":"gold"}    an arrow from one thing (or named part) to another; it follows them if they move, and bows round what lies between when it can. Best between neighbours: an arrow across half the board crosses whatever is in the way (for far-apart things, the same colour or the same mark on both says it better).
                                                            "style" says what kind of relation: straight | curve (a sweeping arrow) | elbow (right-angled) | trail (a dotted path) | bold | compare (dotted, two heads) | bar (a stop at the receiving end)
{"op":"lead","id":["p1","p3"]}                              two (or three) pictures to be seen together: laid out once, side by side, the same height, each as large as fits; nothing slides over anything and nothing has to grow back later. Better than shrinking the first by hand and placing the second beside it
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
{"op":"look","name":"chalk"}                                the whole manner of the board: night | chalk | blueprint | paper | whiteboard | neon | storybook | kraft | lecture | tablet | porcelain | cutout | transit | reef | press | cinema | fern | pop | arcade.
                                                            Each is a surface, a pen, a lettering, a box of colours and an attitude; LOOKS.md describes them and how to bend and mix them
                                                            ("surface":"#16181c", "ink", "font", "title_font"). Everything already drawn changes with it, in a slow dissolve
                                                            ("over": seconds; 0 is a cut).
{"op":"look","toward":"chalk","mix":0.3}                    a lean: the look stays, and its surface, ink and colours go part of the way (0 to 1) to another look's. For a long talk
                                                            that travels from one manner to another without a join (LOOKS.md, "Let a long talk travel"). 1 is simply the other look
{"op":"plan","text":"..."}                                  never drawn: the running plan, returned at the top of every reply as "the_plan" (above)
```

Colours: `gold coral sky mint pink violet amber white red blue green orange teal lime grey`. Each look has its own version of every one; `white` is the look's ink, so milk or snow on a pale look is `#fff`.

**How writing arrives.** There are three ways, and a board can mix them. *Lettered* (the usual): letters appear one after another, quickly. *Inked in* (`"hand": "live"` on the look): each letter is wiped in along its own width at a person's writing speed, so the room watches the line being written as if someone were sharing their tablet; drawings slow to match. *Really handwritten* (`"pen": true` on any writing, or `"hand": "pen"` on the look for all of it): the pen draws every letter and figure stroke by stroke in a joined-up hand, small letters only, up to about ninety characters a thing, with `^` for a power and `_` for a suffix (`"A = P (1 + r)^n"`). A heading is always written this way. `"pace": "slow"` on any operation draws or writes that one thing at about half speed, for the step the speaker is dwelling on; `"pace": "quick"` at double. `"enter": "fade"` or `"stamp"` on an `add` brings the thing in whole with no pen at all (a typeset slide's way; a punchline landing). No pen point or cursor is shown: only the ink arriving. (`"point": true` on the look shows a small dot where the pen is, if a moment wants it.)

**Sound** is off, and stays off unless the speaker turns it on (then your replies carry `sound`). When it is on, any operation may carry `"sfx"`: `tick pop thud ding chime whoosh scratch rise fall rimshot tada blip`, played as that thing arrives. A sound belongs to a moment (the number landing, the punchline, the reveal), a few in a talk.

**Big enough for the back of the room.** The page will not write smaller than a projector audience can read: a number below 0.8 is taken as 0.8 (`small` is 0.84 and `tiny` 0.74), and captions, sub-lines and the labels in a drawing are raised when they fall too low. Tucked things on the shelf are the one exception. If something needs more words than fit at that size, it usually wants fewer words, or the picture.

On any thing: `"font"` letters it in another hand (`print round soft draft script type sans`); `"card"` puts writing on a slip of paper (`sticky index torn tape`) or a small object (`tag ticket label badge stamp tab plaque pennant`; `color` is the paper, or a stamp's ink); `"tilt": 4` leans it.

**Seeing your own work.** `tools/see.sh NAME` (a second call, well under a second) prints the path of a picture of the board as the room sees it now, with the last minute of talk under it; Read it. `{"op":"see"}` in a turn, or `see` as turn.sh's third argument, does the same from inside the turn and puts the path in the reply's `a_picture_of_the_board` (a sandboxed author can use it too). Worth doing after a drawing you care about, and whenever `look_again` says something is wrong. What you see, you can fix: move it, redraw the part, rub it out.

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

Words written as shapes inside a sketch (`"s":"text"`) stay exactly where you put them, so leave a line's height between two of them; in an `art` the page nudges a label a little off lines and other labels, and tells you of any it cannot clear. On any shape: `"c"` colour, `"w"` weight 0 to 3 (2 unless said), `"dash":true`, `"fill":"hatch"` or `"solid"` for closed shapes, `"label"` (words set beside the middle of a line or curve, inside a circle or box, under an outline), `"id"` so that it can be erased, marked, linked or redrawn later.

**Things that move once drawn** (on any shape; a slide cannot do these). Each plays a few times and rests; `"times"` sets how many, and `"loop": true` keeps it going for as long as its thing stands on the board (it rests only when tucked or on another board). `{"op":"calm","id":"X"}` stills it at the end of its round, `{"op":"calm","id":"X","soft":true}` keeps it, quieter (half the swing, half the speed):

- `"flow": 3` on a line, arrow, curve, plot or trace: that many beads travel along it, three trips (`"speed"` 0.2 to 5, `"flowc"` their colour). Blood through a vessel, current in a wire, money round an economy, a signal down a nerve.
- `"beat": 0.9` three pulses, so many seconds apart, then still. `"spin": 8` turns about its middle. `"sway": 3` rocks from its foot. `"bob": 2.5` floats.
- A single `draw` can add strokes and move them when the pen finishes. Try `{"op":"draw","id":"scene","shapes":[{"s":"circle","id":"ball","p":[10,20,4]}],"motion":"travel","parts":["ball"],"by":[32,0],"dur":1.2,"stay":true}`. Travel lands by default, including for a late projector. For a return use `"swing":true` or `"stay":false`. Repeated travel gestures with `times` also return.
- `"go":[dx,dy]` travels that far from where it was drawn, over `"dur"` seconds, once; with `"loop":true` there and back for as long as it stands. A figure walks across; a ball rolls; a price climbs.

What makes a sketch read from the back of a room: a few big shapes that use the whole box; every part named in one or two words (text size 2); each idea its own colour, axes and scaffolding in grey; names set in clear space. A typical graph: axes `line [12,6,12,52]` and `line [12,52,94,52]` in grey, their names as text near their ends, curves between x 16 and 88.

## Art: a real picture, drawn by the pen

`{"op":"add","kind":"art","id":"heart","w":80,"svg":"<svg viewBox='0 0 300 200'>...</svg>","animate":[...]}`

Write the drawing as SVG and the pen draws it: every `path`, `line`, `polyline`, `polygon`, `rect`, `circle` and `ellipse` stroke by stroke **in the order you wrote it**, a little unevenly as a hand's line is, glowing as everything on the board does; `text` is lettered by hand. This is where the board can be beautiful: an organ with its vessels, a cell, a face, a ship under sail, a landscape, a machine in section, a scene from a story.

- **Keep inside your own frame.** Anything drawn outside the `viewBox` hangs off the drawing where the page cannot keep it clear of other things: give the frame room for its labels.
- **Name the parts and they stay yours to work with.** Anything with an id (`<g id='av'> ... </g>`, with or without words in it, `<text id='lbl'>`; in a sketch, a shape's `"id"`) is a part you can handle afterwards as `"heart.av"`: `mark` it, `link` to it, `move` it (glide, turn, grow), `edit` its words or colour, `erase` it, or send a group with the same id again in a later `draw` and the new one takes the old one's place. A part belongs to its drawing: two drawings may both have a `yr`, and a bare `"yr"` works only when one drawing has it (otherwise the reply asks which, and a name it does not know is answered with that drawing's parts). A group's `stroke`, `fill`, `stroke-width` and `font-size`, palette names included, reach everything inside it. The words in your drawing are listed as its `labels`. An arrow is removed by `erase` with the link's own `id`.
- **Simple first, then richer, in front of the room.** Send the outline in a few strokes now. On your next turns, `{"op":"draw","id":"heart","svg":"<svg viewBox='0 0 300 200'>...</svg>"}` adds to the same drawing in the same coordinates: the chambers, then the vessels, then shading, then what flows. A drawing that grows for a minute while the speaker talks is the best thing this board does.
- Lines are the thing's colour unless you give `stroke`: any palette name, `ink`, `accent` (gold), `second` (sky), or a hex colour. `stroke-width` 3 is normal in a 300-wide drawing, 1.5 for fine detail, 5 for a bold outline; `stroke-dasharray='5 5'` for a hidden edge or a path not taken; `fill` tints a closed shape: a pale wash, about a fifth of the colour, that comes in after its outline, so for a solid coat, a sheet of paper or a figure in front of something, `fill='gouache:navy'` or `fill-opacity='1'`; `fill='bg'` hides what is behind. Text at `font-size` 13 to 18, a word or two; a label smaller than the back row can read is set larger by the page, as writing is.
- Curves are what make it look drawn and not diagrammed: use `C` and `Q` in paths for anything organic. Hatching shades a form: by hand (a few short parallel strokes), or `shade='hatch 45'` (below). Overlap and scale give depth.
- **Materials, by name** (the page owns every filter and gradient behind them; a colour follows a colon, `wash:teal`, `nib:#7d2a20`, else the shape's own). `stroke=`: `pencil` (light construction, recedes when the next layer comes), `nib` (thick and thin), `brush` (swells and tapers), `marker`, `felt`, `fine` (a thin technical line), `highlighter` (broad, translucent), `crayon`, `chalk`, `glow`, `lit`, `deep`. `fill=`: `wash` (the look's own way of laying colour: watercolour, luminous wash, chalk, tint, crayon, highlighter), `water` (watercolour anywhere), `gouache` or `flat` (opaque), `tint` (thin, even), `marker`, `crayon`, `pastel`, `form` (light to dark: volume), `glow` (lamps, a beam), `deep`, `lit`. `shade=` (several; a colour may follow): `hatch 45`, `cross`, `even`, `fine`, `stipple`, `soft` (shadow inside), `cast` (shadow beside), `lit` (lit rim), `shine`, `grain`. `<paint on='body valve' stroke='nib' fill='water:coral' shade='soft'/>` in a later `draw` inks, colours or shades named parts already there without repeating their geometry. Each look renders the same names in its own manner (LOOKS.md).
- **An order that works for a picture that deserves it:** construction in light `pencil`; the line, a `<paint>` in ink over the parts that matter; colour and shade; then the point, the one thing that moves or lights (first, if the talk is quick). A bicycle on paper, three turns and about 2,200 characters:

  ```
  add art   <g id='wheels' stroke='pencil'> two circles </g><g id='frame' stroke='pencil'> the frame </g>
  draw      <paint on='frame' stroke='nib:coral' stroke-width='6'/>; thin spokes; a shadow in wash:grey; <paint on='wheels' stroke='brush:deep'/>
  draw      the steering axis dashed in gold; <g id='trail' in='beat'> the two contact points </g>; the word "trail"
  ```
- Well-formed: every tag closed, single quotes round attribute values, `and` not `&`. Three sends of 2,000 characters beat one of 6,000.
- **Timing and motion, one vocabulary.** `data-t='1.5'` on an element sets when it starts, in seconds from the drawing's start (otherwise each waits for the one before; `t` on a `paint`). `data-quick='1'` on a group draws its shapes all at once. `data-end='6'` takes an element away after six seconds (a flash, a thought; `fade` on a `paint`). `pace='hand'`, `'slow'` or `'quick'` sets how fast a line is drawn. `in=` is an element's entrance, played once: `spread`, `fade`, `settle`, `grow`, `pop` arrive and stay; `swing`, `breathe`, `beat` are one beat and rest. Anything that should go on moving is a part with `animate` and `"loop": true` (below), never an `in`.
- **Places inside a picture.** `"spots":{"cs":[0.42,0.61],"fo":[0.5,0.32,0.08]}` on an `add` or `edit` of an image (a photograph, a speaker's page) or an art names places in it as fractions from its top left (and a radius): `a-photo.cs` can then be ringed, linked to, labelled with a leader or zoomed on with `camera`, and the place stays locked to the picture when it moves, shrinks or is tucked. For a place nobody named, `{"op":"mark","on":"ph","at":[0.38,0.62],"r":0.03}` rings it in one call, in the same fractions. To draw on a photograph, lay an art on it: `{"op":"add","kind":"art","id":"ov","on":"ph","svg":"<svg viewBox='0 0 1594 1424'>..."}` with the picture's own pixel size as its viewBox (the listing gives it as `px`, beside the picture's `window` on the board and, for a crop, the part of the page it `shows`); its strokes, labels and parts then sit exactly on the picture and move, grow, tuck and swap with it. A photograph's frame takes the picture's own shape unless you give a `ratio`. To read a small place truthfully first, `tools/look.sh pic/NAME x y w h` (or `ref/DECK/N`, or a file) prints a picture of that region enlarged, with grid lines in fractions of the whole picture: Read it. `"from":"a-koch"` on a new art starts it from that drawing's base, faint and in the same frame: its first layer's strokes and named landmarks only, without words, later layers, marks or links, so a second view lines up with the first and starts clean.
- **Moving parts:** wrap them in `<g id='arm'>` and add `"animate":[{"id":"arm","rotate":[0,40],"about":[150,120],"dur":1.2}]`; also `"move":[dx,dy]` and `"scale":[1,1.4]`, in drawing units. A change lands and holds by default. `"swing":true` returns to the start, `"times":3` gives three cycles and `"loop":true` continues until you `calm` it. Use `"linear":true` for constant speed, `"steps":6` for six jumps in place of a glide. It turns and grows about the part's own middle unless `"about"` names a point, and a part that grows keeps its words at their size. A later `draw` into the same drawing can carry `animate` alone, to set a part going. `"snap":true` hesitates then jumps. Or on the group, `<g data-swing='15' data-about='150,40' data-dur='0.8'>` rocks it fifteen degrees each way, three times and still (`data-times`, `data-loop='true'`): a pendulum, a tail, a valve.
- **Change an outline.** Give a single continuous SVG `path` an id. Later, on that same art, try `{"op":"draw","id":"coast","animate":[{"id":"shore","morph":"M0 48 Q80 5 160 48","dur":3}]}`. The endpoints and curves can differ. The board matches the strokes by distance, even on closed outlines drawn from opposite sides. Use `"morph":"original"` to return. A complex silhouette can be several named paths moving together.
- **Reveal part of a picture.** A named group can look out through a shrinking or traveling window. `{"op":"draw","id":"coast","animate":[{"id":"bay","iris":[[80,45,100,70],[80,45,24,30]],"dur":3}]}` closes in on the bay. Each stop is `[centerX,centerY,radiusX,radiusY]` in drawing units. Reverse the stops to open it. The picture inside can move independently.
- **Let type carry the action.** On a named SVG `text`, try `{"op":"draw","id":"coast","animate":[{"id":"away","tracking":[0,2],"dur":2}]}`. These are the extra spaces between letters in drawing units. With `text-anchor='middle'` the word opens from its centre. Leave room for it. A small change can make a big difference.
- **Flipbook.** Give the alternate poses sibling ids in a drawing. Put them under a named parent if the whole figure also travels. `{"op":"draw","id":"scene","animate":[{"id":"bird","move":[[0,0],[32,-18],[73,-21]],"dur":3},{"poses":["up","wide","down","wide"],"times":4,"dur":0.65}]}` flaps the wings four times, glides and settles with wings spread. Each pose gets the same share of one pass. Repeat one to linger. For a figure receding down a path, combine move and scale on the parent while its legs change pose. For a transformation, draw distinct stages. The last drawing holds. Set poses alongside the drawing in one operation so they never pile up.
- **Ready-made components**, written inside the SVG as `<part name='spring' from='160,150' to='160,196'/>` (points are `'x,y'`; all take `color`; give one an `id` to animate it):

| Part | Attributes |
|---|---|
| `beads` | `along` (`'40,96 248,96 248,190'`, or a path `'M40 96 C..'`), `n` (5), `dur` (2.4 s a trip), `r` (5.5): beads of light that travel a path a few times (for as long as it stands, with `loop`). Blood, current, traffic, a rumour. Few and slow beside many and fast shows a trickle against a flood |
| `character` | `kind` (`person kid bear cat dog rabbit bird fish dino`), `at`, `h`, `pose` (`stand walk run wave cheer dance sit fly`), `mood` (`happy sad surprised asleep`), colours `top legs hair skin`, `hat` (`hard` for a site or a factory, `crown`, `top`, `cone` for a party), `flip='1'`: a small coloured figure whose limbs move by themselves |
| `spring` `lever` `rope` `wave` | `from`, `to` (and `coils`, `w`, `sag`, `amp`, `cycles`) |
| `gear` `wheel` `pivot` `hinge` `weight` | `at`, `r` or `s` (`teeth`, `spokes`, `label`) |
| `arrow` `dim` | `from`, `to`, `bend`, `label`: an arrow; a double-headed dimension. `bend` is a fraction of the arrow's length (0.2 a gentle bow, negative the other way) |
| `box` `ground` `hatch` | `x`, `y`, `w`, `h`, `label`: a dashed casing with a title; a ground line; a hatched solid |
| `battery` `bulb` `resistor` `contacts` `bolt` | `at` (or `from`, `to`) |
| `flame` `drop` `sun` `eye` `person` `star` `tick` `cross` `spiral` | `at`, `s` or `r` or `h` |
| `orient` | `at`, `size` (120), `shape` (`heart body box globe`), `from` (`right left front back above below`), `spot` (`'x,y'` in fractions of the shape: the region tinted), `up` (its word), `say`: a small key to what we look at, from where, and which way is up |

## Ready-made scenes: a real map, a crowd

Each becomes an ordinary `art` with named parts. Marks, cues, links, `move`, `fade`, `camera` and later layers all work on it. The listing keeps `scene` (`map` or `crowd`) and a map’s `bounds` in degrees and its `size` on the board. Return to an earlier board with `show` and you can still add to its map or rearrange its crowd.

**A map.** `{"op":"add","kind":"map","id":"m","of":"atlantic","at":[4,12],"w":150,"color":{"Ireland":"mint","Morocco":"gold"},"cities":["Lisbon"],"routes":[{"from":"Galway","to":"Dakar","label":"swallows","flow":true}]}`

- `of` frames it: a region (`world`, `europe`, `western europe`, `eastern europe`, `africa`, `asia`, `east asia`, `south asia`, `southeast asia`, `middle east`, `north america`, `central america`, `south america`, `latin america`, `caribbean`, `oceania`, `atlantic`, `north atlantic`, `mediterranean`, `indian ocean`, `pacific rim`, `british isles`, `usa`, `thirteen colonies`, `us mexico border`), a country or a list of places, or `[west, south, east, north]` in degrees. Left out, the map frames whatever `color`, `cities` and `routes` name.
- The land round about is drawn at once in a faint line (part `land`). `color` names the countries, or US states (with `of` `"usa"` or `"states": true`), that the pen then draws and washes one by one in the order given, each lettered with its name (`"labels": false` for none, or a list of the ones to letter). A part is named for the word you used: `m.ireland`, `m.texas`.
- A `highlight` or `scribble` on `m.ireland` follows the coastline. For the same effect in your own art, put `data-region="1"` on a closed path inside a named group and mark the group.
- `cities` knows over 7,000 places offline. Accents are optional. Give a state or country for namesakes. For smaller US towns include the state (`"Rochester, Minnesota"`, `"Concord, MA"`), or pin any spot with `{"name":"Fort Sumter","at":[-79.87,32.75]}` (longitude, latitude). On local maps the pin can read just `Concord` while the address stays `Concord, MA`. Set your own lettering with `{"name":"Concord, MA","label":"Concord, Mass."}`. When a city shares a region’s name, its part takes `-city`, as in `m.new-york-city`. A route using a pin’s name goes to the pin, even on a later layer.
- `routes`: `{"from","to"}` between any two places (cities, countries, or `[lon, lat]`), with `label`, `color`, `bend` and `"flow": true` for beads travelling along it. A route is the part `m.to-lisbon` (or its `id`).
- `areas`: `{"name":"Saharan dust","color":"amber","points":[[-8,16],[14,15],[16,26],...]}` washes in a region you outline in degrees, so a claim, a storm or the range of a bird sits true on the land. It is the part `m.saharan-dust`, lettered with its name unless `"label": false`.
- Later, `{"op":"draw","id":"m","color":{...},"areas":[...],"cities":[...],"routes":[...]}` adds to the same map in its own words, and an area named again with new points bends into its new outline over `dur` seconds: the dust reaches the sea, the second voyage sails. A `draw` with `svg` works too, in the map's own frame (400 wide).

**A crowd.** `{"op":"add","kind":"crowd","id":"c","w":70,"mark":"person","arrange":"bell","groups":[{"n":60,"color":"violet","label":"purple","center":0.4,"spread":0.1},{"n":60,"color":"mint","label":"green","center":0.6,"spread":0.1}],"axis":["poorer","richer"]}`

- Many small marks (`mark`: `dot`, `person`, `coin`, `square`), one colour (`n`, `color`) or several `groups` (`n`, `color`, `label`). Up to 240 marks; ask for more and each stands for several.
- `arrange`: `scatter` (a loose crowd), `grid`, `bell` (a histogram of individuals along an axis: each group has a `center` and a `spread`, as fractions of the width; `axis` letters its two ends), `split` (each group gathered in its own place, lettered), `bars` (each group a column, so heights compare), `line`, `ring`, `pile`.
- Later, `{"op":"draw","id":"c","arrange":"split"}` glides every mark to its new place, and `{"op":"draw","id":"c","groups":[{"label":"purple","spread":0.2}]}` changes one group's `center` or `spread` in a bell while the room watches the crowd reshape. A group in that list that the crowd does not have yet, given with its `n`, walks in and joins it (`{"label":"orange","n":60,"color":"orange","center":0.6}`); a crowd begun as one unnamed mass takes the first group's label and colour where it stands, so naming it later does not double it. `{"op":"draw","id":"c","tint":{"n":6,"where":"right","color":"gold"}}` recolours the six furthest right (`left`, `top`, `bottom`, or any other word for six at random).
- Each mark is a part (`c.m0`, `c.m1`, ...): ring one, link to it, move it out of the crowd.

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

## Quick marks, layers, and boards built in the background

**Move on a spoken phrase.** `{"op":"cue","when":["high tide"],"on":"coast","animate":[{"id":"shore","morph":"M0 36 Q80 8 160 36","dur":1.5}]}` waits for “high tide” and bends the shoreline once. Use the art id for `on` and its part names in the tracks. It can fire from the first recognition of the words, even as the author is still composing. It expires after `for` seconds (default 240) and cannot move a different drawing with the same id.

**Pointing as he says it.** `{"op":"cue","when":["right atrium","RA"],"on":"heart.ra","how":"scribble"}` arms an attention mark: nothing shows until the speaker says one of the `when` phrases, and then the mark goes up within a second (it is matched on his words as they come, before the phrase is finished) and fades after `secs` (7 by default). `on` is anything a mark takes: a thing, a named part (`heart.ra`), a place in a picture or page (with `"at": [x, y]`), or words on the board. `how`: `laser` (a soft glowing pointer for one precise place), `scribble` (a few quick passes of a highlighter over it, the right mark for a region of a picture or page), `highlight`, `ring`, `underline`, `arrow`, `box`. `"dim": true` fades every other label and thing while it shows, `"note": "the AV node"` puts a rough label beside it for the same moment, `"again": true` re-arms it (at most every 12 s), `"for": 300` how long it stays armed (240 s by default). `"cues": true` on an `add` of an art arms one for every named part that has a label in it, on the label's own words, re-armed each time (`"cues": "laser"` for a pointer rather than a scribble). A cue is for words still to come; if they went by while you were writing it, it goes at once. In place of `on`, `"do": [ops]` holds any operations at all for the words: a drawing that appears, a part that moves, a thing that leaves. A cue waits while what it points at is not on the board, so you can arm cues for a held drawing before you reveal it. What you arm for one board stays with that board: on another it goes up only if it is about something that stands there too, or brings its own board. `{"op":"uncue"}` drops all of yours, with `"when"` only the ones for those words. Marks sent in a turn also land at once rather than waiting behind the pen.

**The passing layer.** `tools/quick.sh NAME WHAT ...` puts something up at once, without waiting for your turn, and it leaves by itself: marks (`highlight` a messy marker, `scribble`, `ring`, `underline`, `double`, `box`, `arrow`, `star`, `laser` a soft glowing pointer for one precise place, `spotlight` the rest of the board dimmed round one thing) on words on the board, an id, or a part such as `heart.av`, with an optional short note as the next argument; `note "TEXT"` (a post-it in the board's look, peeled away after), `label "TEXT"` (a few words, faded after), `icon NAME` (from the look's pack). `near WORDS` says beside what; `for N` how many seconds it stays (marks 7, notes 9, labels and icons 7); `size K` (0.5 to 3) a bigger or finer mark. Any operations piped into `tools/quick.sh NAME` go up the same way. On any op, `"fast": true` draws it at once beside whatever the pen is busy with; on any `add`, `"life": N` takes it away after N seconds and `"leave"` says how (`fade`, `peel`, `slide`, `rub`); a mark's `"secs"` and `"size"` set how long it stays and how big it is. Up to three of your marks stand at once; a fourth ends the oldest, and a new mark on the same thing takes over from the old. On a full board a passing note, label or icon sits beside its thing over whatever is there, for its few seconds, on whichever side fits, instead of being pushed to a far corner.

**Tom can speak aloud.** `{"op":"say","text":"..."}` (or `tools/quick.sh NAME say "..."`) says a line through the speakers, in Tom's own voice or another of those in `you_can_speak` (`"voice":"alice"`); `"lines":[{"voice":"alice","text":"..."},{"voice":"don","text":"...","do":[ops]}]` is an exchange, each line's `do` going up as it begins. A direction in square brackets (`[whispers]`, `[laughs]`) is performed. It waits up to 8 s for a gap in the talk (`"now":true` does not), stops if somebody speaks over it or at `{"op":"hush"}`, and `your_voice` in a later reply tells what the room heard and what it did not. The board does not take it for the room's own talk.

**Tom talks back.** `{"op":"reply","text":"..."}` (or `tools/quick.sh NAME reply "..."`) writes a short answer in flowing ink, as if live, and lets it sink into the page after `for` seconds (by default about the time it takes to read); `near` puts it beside a thing, `at` anywhere. When the board is called by name ("Tom, ..."), your turn carries `addressed_to_you`, and a drop of ink (`tom-hears`) is already on the board; a `reply` takes its place. Words that only might be for the board ("are you there", "next slide", "could you show us the map") come as `perhaps_to_you`, with no ink, for you to judge.

**Layers.** `{"op":"fade","ids":["labels","arrows"],"to":0.1,"for":5}` fades things or parts down (to 0 is gone from sight), and after `for` seconds brings them back; leave out `for` and they stay faded until another `fade` with `"to":1`. With it a board can step aside for a moment: fade the labels, show an alternative or a little animation with `life`, and let the labels return.

**Prepared off the board.** Any op with `"hold": true` (kept by its id) or `"hold": "NAME"` (kept in a group) waits off the board; later `draw`, `edit` or `mark` ops aimed at a held drawing wait with it. `{"op":"reveal","id":"NAME"}` puts it up, everything fading in; add `"wipe": true` (or a list of ids to keep) to crossfade the board into it, `"slide": "Heading"` (or `true` for no heading of its own) to bring it in as a new board, or `"replace": [ids]` to have it take those things' place. `{"op":"unhold","id":"NAME"}` drops it unseen. It can also go up on the speaker's own words: `{"op":"cue","when":["second experiment"],"reveal":"NAME","slide":"The second experiment"}` waits for the phrase, so a board you saw coming is there as it is said. Replies list what you hold as `held`. So the next board, or a better framing of this one, can be built while the talk goes on, and switched in when you are sure. **Look before you leap:** `{"op":"check"}` first in a turn's list (with `"words": N`, 12 by default) holds everything that turn would add or draw as `draft`, unseen, if N or more words were said since your last turn, and the reply says what (`the_talk_moved_on`); `reveal` it (with `"slide"` or `"wipe"` as you meant), adapt it first, or `unhold` it.

**Icons and small illustrations, in the look's own style.** `{"op":"add","kind":"icon","name":"rocket","at":"right of q","w":10}` draws an icon from the sets that suit the current look (freehand marker icons on the whiteboard and chalk, coloured doodles on paper, flat colour pictures in storybook and cutout, technical line icons on the blueprint and transit, silhouettes on kraft, and so on). Eleven sets, about 23,000 pictures, are kept with the board (`packs/sets/`, credits in `packs/LICENSES.md`), so a plain word for a thing (`farmer`, `ship`, `crown`, `microscope`, `factory`) is found at once and offline; two words narrow it (`money bag`, `sailing ship`). `"names":["factory","truck","store"]` draws a row, with `"labels"` under them; `"pack"` borrows another look's sets (`"storybook"`, `"blueprint"`) or names one set (`game-icons`, `fluent-emoji-flat`, `streamline-freehand`, `doodle-icons`, `tabler`, `ph`, `carbon`, `healthicons`, `icon-park-outline`, `streamline-freehand-color`, `streamline-plump-color`); `"color"` colours line icons; `"anim"` gives a ready motion: `bob`, `sway`, `spin`, `pulse`, `beat`, `hop`, `shake`, `grow`, or an entrance `pop`, `fade`, `settle`. The icon becomes an `art` you can draw on, move, ring and animate like any other (its parts are named after the words). A word no set has says so in the reply: draw that one yourself. For your own art, `tools/icon.sh "QUERY" [N]` prints icons as SVG to drop inside it: `<g transform='translate(40 30) scale(3)' stroke='sky' fill='none'>SVG</g>`.

**The talk's sound**, if you want it: `tools/audio.sh NAME [SECONDS]` writes the last SECONDS of it as one file and prints its path (when the board keeps sound; never expected).

## Pictures

`{"kind":"image","q":"..."}` shows the lead picture of the Wikipedia article that best matches, without anyone having seen it; that is right for a named place, building, person long dead, object, animal, painting. When what is wanted is specific (a labelled diagram, one particular view), fetch it first and look: `tools/picture.sh "Electrical conduction system of the heart"` prints `{"found":true,"file":"/…/pictures/p-….png","src":"pic/p-….png","what":"article title","credit":"…","others":[…]}`; Read the `file`, and if it is the right thing, show it with `"src"` and `"credit"` as given (a second argument `1`, `2` tries the next best article). `tools/picture.sh "QUERY" 0 commons` searches all of Wikimedia Commons instead (any photograph, diagram, map, engraving or scan, with `about` and `others`). Pictures come only from Wikipedia and Wikimedia. Any `add` may carry `"enter"`: `fade`, `stamp`, `stick` (pressed on, as a sticker or a tag is), `develop` (a photograph coming up like a print) or `grow`.

## References: the speaker's own material

His words: "it also should be able to draw on existing resources. So like if somebody could have their slide deck, they'd give it to it in some way, or it could be made available in some folders ... here are some slide decks which have some relevant thing, maybe some relevant images, maybe some relevant diagrams, and or a paper or whatever, and that way ... if it deems relevant, it could pull something from them, like, oh, we need to pull this case slide, I'm going to pull this one, and oh, this one for me needs to be like very similar to how it was in the slide deck, or it could be refactored in a different way ... or I can just take this image and use it in my style".

If the first reply has `references`, the speaker left material for this talk: decks, papers, pictures, notes; its `contact_sheet` is one picture of every page, worth a Read before a page's own image. Each page comes with what it says, how it `looks` (`words`, `words and a picture`, `mostly a picture`: a rough guess from the page, not a reading of it) and its picture on disk (the deck's `page_images` folder and the page's `img`), which you can Read to see it before deciding anything. The list comes once; `{"op":"refs"}` in a turn (or `turn.sh NAME ROLE refs`) brings it again, and `"deck"` on that op brings one deck. Material put in while the talk runs arrives once as `references_new`. A file that could not be turned into pages (a Keynote or PowerPoint file with no converter on the Mac) is listed with `unread` and whatever words could be read from it.

Three ways to use a page, all yours to choose or not:

```
{"op":"add","kind":"image","id":"r1","ref":"avnrt-rounds","page":4}                              the page as it is, framed, its deck's name and page beneath
{"op":"add","kind":"image","id":"r2","ref":"avnrt-rounds","page":4,"crop":[0.47,0.18,0.47,0.75]}  one region of it: [x, y, w, h] as fractions of the page (0 to 1, from its top left),
                                                                                                 for one photograph, one figure, one table out of a busy slide. Read the page first to see where it lies.
                                                                                                 On a cropped page, "spots" and a mark's "at" are still fractions of the WHOLE page (as in the page image you read), not of the part shown
(no op)                                                                                          look at it (Read the page image) and draw it again yourself, in the board's look: the same diagram
                                                                                                 made simpler, larger, labelled for this room, moving; with the deck's name as a `cite` if it is theirs
```

`swap` works with `ref` too (a rough sketch giving way to the speaker's own figure). What the notes and pages say may be used as fact, with the deck's name as the source. A page earns its place at the moment it is the best thing to show; a slide put up whole tends to turn the board back into a slide, which suits best when the speaker is plainly talking to it ("this is the case I mentioned").
