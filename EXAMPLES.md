# Whole answers, as they went out

Seven answers written as they stream: an array of pieces, each sent the moment it is complete. They are here for the pace, the range and the syntax, and none is a template. What they share: a voice within a breath; the drawing arriving under the words that need it; each piece adding something, so that the picture keeps becoming something else; one idea with its why; an ending that is an ending. What they do not share is a shape. If yours starts to look like one of these, make it something else.

## 1. "Why doesn't the smoke come into the room?"

A fireplace across the room at `[0.55,0.38]`, 2.6 m away. The whole room is the diagram, and the wearer is standing in it.

```json
[{"say":"Because your room's pushing it up the chimney.","more":true},
{"keep":true,"more":true,"subject":[0.55,0.38],"depth":2.6,"hold":70,"items":[{"type":"flames","name":"fire","at":[0.55,0.42],"area":[0.35,0.12]},{"type":"air","name":"draw","at":[0.55,0.4],"behind":true,"local":[[0,0,0],[0,1.0,0],[0,"ceiling",0]],"width":0.22,"colors":"fire","t":0.6}]},
{"say":"Hot air's light, so there's this tall, light column standing in the flue. The air round you is cold and heavy.","keep":true,"more":true,"items":[{"type":"script","at":[0.55,0.12],"text":"light","t":1.2},{"type":"label","at":[0.38,0.5],"text":"heavy","color":"#8ec9ff","t":3.6}]},
{"say":"So it slides in along the floor... round your ankles... and shoves the smoke up and out.","keep":true,"more":true,"sfx":"breath","sfx_at":1.2,"items":[{"type":"air","name":"cold","at":[0.55,0.44],"local":[[1.1,-0.25,2.2],[0.5,-0.32,1.2],[0.1,-0.25,0.4],[0,0,0]],"width":0.45,"n":10,"colors":["#6ab8ff","#cfe6ff","#ffb37a"]}]},
{"say":"Which is a bit sad, really. That's air you've already paid to warm.","keep":true,"more":true,"act":{"name":"cold","colors":"gold"},"items":[{"type":"particles","from":[0.55,0.2],"to":[0.55,0.02],"shape":"$","colors":"gold","rate":0.6,"t":1.5}]},
{"say":"What gets to you is mostly the glow. So people did the sensible thing, and dragged the armchair right up to it.","keep":true,"motif":"warm","sfx_at":2.4,"items":[{"type":"radiate","at":[0.55,0.4],"to":"him","color":"orange","reach":2}]}]
```

## 2. "What actually is inflation?"

Nothing in view has anything to do with it, so it is acted out on the clear floor, by people half a metre tall.

```json
[{"say":"Okay, say this is the whole country.","keep":true,"more":true,"hold":80,"items":[{"type":"model","name":"ann","at":"floor","ahead":2.3,"off":[-0.55,0,0],"grow":0.6,"parts":[{"kind":"grownup","size":0.5,"top":"#ff8fc7","long":true,"name":"p"}]},{"type":"model","name":"bo","at":"floor","ahead":2.3,"off":[0.55,0,0],"grow":0.6,"parts":[{"kind":"grownup","size":0.5,"top":"#6ab8ff","name":"p"}]}]},
{"say":"Two people. Two loaves of bread. And a coin each.","keep":true,"more":true,"sfx":["pop",["pop",0.3],["coin",2.2],["coin",2.5]],"items":[{"type":"model","name":"bread","at":"floor","ahead":2.3,"parts":[{"kind":"capsule","solid":true,"size":[0.05,0.12],"rot":[0,0,90],"pos":[-0.13,0.05,0],"color":"#e8a552"},{"kind":"capsule","name":"loaf","solid":true,"size":[0.05,0.12],"rot":[0,0,90],"pos":[0.13,0.05,0],"color":"#e8a552"}]},{"type":"model","name":"coins","at":"floor","ahead":2.3,"t":2.2,"parts":[{"kind":"cylinder","solid":true,"size":[0.05,0.012],"rot":[90,0,0],"pos":[-0.55,0.68,0],"color":"#ffd84a"},{"kind":"cylinder","solid":true,"size":[0.05,0.012],"rot":[90,0,0],"pos":[0.55,0.68,0],"color":"#ffd84a"}]}]},
{"say":"So a loaf goes for a coin.","keep":true,"more":true,"items":[{"type":"label","name":"price","at":"bread","off":[0,0.28,0],"text":"1 coin"}]},
{"say":"Overnight, everybody's money doubles. Lovely!","keep":true,"more":true,"act":[{"name":"coins","add":[{"kind":"cylinder","solid":true,"size":[0.05,0.012],"rot":[90,0,0],"pos":[-0.55,0.8,0],"color":"#ffd84a"},{"kind":"cylinder","solid":true,"size":[0.05,0.012],"rot":[90,0,0],"pos":[0.55,0.8,0],"color":"#ffd84a"}],"draw":false},{"name":"ann","pose":"cheer","at":0.8},{"name":"bo","pose":"cheer","at":1}],"sfx":["coin",["coin",0.25]]},
{"say":"Except there's still two loaves.","keep":true,"more":true,"point":"bread","motif":"oops","sfx_at":1.4,"act":[{"name":"ann","pose":"stand","mood":"surprised"},{"name":"bo","pose":"stand","mood":"surprised"}]},
{"say":"So now a loaf's two coins, and nobody's any better off.","keep":true,"more":true,"erase":"price","items":[{"type":"label","name":"price","at":"bread","off":[0,0.28,0],"text":"2 coins","color":"#ff6b6b","t":0.8}]},
{"say":"You can get there from the other side too. Leave the money alone, and lose a loaf.","keep":true,"more":true,"act":{"name":"bread","part":"loaf","scale":[0.01,0.01,0.01],"loop":false,"at":2.6},"sfx":"gulp","sfx_at":2.8},
{"say":"And which of those you're living through... that's most of what economists argue about.","keep":true,"act":[{"name":"ann","gesture":"shake"},{"name":"bo","gesture":"nod"}]}]
```

## 3. "How tall is a giraffe?"

The size is the answer, so it is built at that size from the first second, piece by piece behind the voice, until the room is too small for it.

```json
[{"say":"Too tall for this room. Here, legs first.","keep":true,"more":true,"hold":80,"items":[{"type":"model","name":"gir","at":"floor","ahead":4.2,"draw":1.6,"parts":[{"kind":"path","thick":0.02,"color":"#ffd27a","pts":[[0.55,2.1,0.2],[0.6,1.1,0.2],[0.55,0,0.2]]},{"kind":"path","thick":0.02,"color":"#ffd27a","pts":[[0.45,2.1,-0.2],[0.42,1.1,-0.2],[0.45,0,-0.2]]},{"kind":"path","thick":0.02,"color":"#ffd27a","pts":[[-0.6,2.0,0.2],[-0.75,1.1,0.2],[-0.65,0,0.2]]},{"kind":"path","thick":0.02,"color":"#ffd27a","pts":[[-0.5,2.0,-0.2],[-0.62,1.1,-0.2],[-0.5,0,-0.2]]}]}]},
{"say":"Those alone come up to about your eyebrows.","keep":true,"more":true,"act":{"name":"gir","draw":1.4,"add":[{"kind":"path","closed":true,"thick":0.02,"color":"#ffd27a","pts":[[-0.8,2.0,0],[-0.78,2.45,0],[0,2.8,0],[0.6,3.05,0],[0.75,2.4,0],[0.1,1.9,0]]},{"kind":"path","thick":0.015,"color":"#ffd27a","pts":[[-0.8,2.35,0],[-0.95,1.9,0],[-0.92,1.5,0]],"swing":[0,0,14],"about":[-0.8,2.35,0]}]}},
{"say":"Then the neck... and that's it through your ceiling.","keep":true,"more":true,"sfx":"stretch","sfx_at":0.4,"act":{"name":"gir","draw":2,"add":[{"kind":"path","thick":0.02,"color":"#ffd27a","pts":[[0.4,3.0,0],[0.85,4.0,0],[1.15,4.85,0]]},{"kind":"path","thick":0.02,"color":"#ffd27a","pts":[[0.75,2.6,0],[1.1,3.7,0],[1.35,4.6,0]]},{"kind":"path","closed":true,"thick":0.018,"color":"#ffd27a","pts":[[1.15,4.85,0],[1.35,5.0,0],[1.75,4.75,0],[1.78,4.6,0],[1.35,4.6,0]]}]}},
{"say":"Its head's in the room upstairs. Five metres, about, for a big one.","keep":true,"more":true,"items":[{"type":"script","at":"gir","off":[-0.7,3.9,0],"text":"up here","t":0.6}],"act":{"name":"gir","draw":1.5,"add":[{"kind":"polygon","n":5,"thick":0.016,"size":0.16,"pos":[-0.4,2.35,0.05],"color":"#ff9a4d"},{"kind":"polygon","n":6,"thick":0.016,"size":0.18,"pos":[0,2.4,0.05],"color":"#ff9a4d"},{"kind":"polygon","n":5,"thick":0.016,"size":0.13,"pos":[0.75,3.4,0.05],"color":"#ff9a4d"},{"kind":"polygon","n":5,"thick":0.016,"size":0.1,"pos":[1.0,4.1,0.05],"color":"#ff9a4d"}]}},
{"say":"Now, the bit I love. Its heart's down here, and the blood has to climb all that way.","keep":true,"more":true,"sfx":{"name":"heartbeat","every":1.1,"n":5,"at":1.5},"act":{"name":"gir","draw":false,"add":[{"kind":"sphere","name":"heart","solid":true,"size":0.13,"pos":[0.45,2.5,0.05],"color":"#ff4d5e"},{"kind":"path","thick":0.008,"color":"#ff4d5e","flow":1.4,"flowColor":"#ff8f8f","pts":[[0.45,2.6,0.05],[0.9,3.8,0.05],[1.3,4.75,0.05]]}],"animate":[{"part":"heart","scale":[1.25,1.25,1.25],"dur":0.55,"loop":true}]}},
{"say":"So it runs at about twice your blood pressure, just so it doesn't faint standing up.","keep":true,"items":[{"type":"label","at":"gir.heart","off":[-0.9,-0.1,0.2],"text":"twice yours","color":"#ff8f8f","t":1.2}]}]
```

## 4. "Where would you put a desk in here?"

A window at `[0.33,0.09]`, clear floor at `[0.48,0.42]`, three metres off. A matter of judgement, so it is tried out: the desk really stands there, one way does not work, it is turned, and the wearer is asked the thing that would change the answer.

```json
[{"say":"Side-on to that window, I think.","more":true},
{"keep":true,"more":true,"subject":[0.48,0.42],"depth":3,"hold":80,"style":"blueprint","items":[{"type":"model","name":"desk","at":[0.48,0.42],"draw":1.5,"parts":[{"kind":"group","name":"d","parts":[{"kind":"box","size":[1.2,0.03,0.6],"pos":[0,0.73,0],"color":"#9fd0ff"},{"kind":"box","size":[0.03,0.72,0.03],"pos":[-0.56,0.36,-0.26],"color":"#9fd0ff"},{"kind":"box","size":[0.03,0.72,0.03],"pos":[0.56,0.36,-0.26],"color":"#9fd0ff"},{"kind":"box","size":[0.03,0.72,0.03],"pos":[-0.56,0.36,0.26],"color":"#9fd0ff"},{"kind":"box","size":[0.03,0.72,0.03],"pos":[0.56,0.36,0.26],"color":"#9fd0ff"},{"kind":"plane","name":"page","size":[0.3,0.2],"rot":[-90,0,0],"pos":[0,0.76,0.08],"color":"#fff4dc"}]}]}]},
{"say":"Everyone wants to face the view. But then the light's straight in your eyes, all day.","keep":true,"more":true,"items":[{"type":"air","name":"sun","from":[0.33,0.09],"to":"desk.page","width":0.5,"colors":"sunset","speed":1.2},{"type":"stamp","at":"desk","off":[0.5,1.1,0],"kind":"cross","t":3}]},
{"say":"Quarter turn.","keep":true,"more":true,"sfx":"slide","act":{"name":"desk","part":"d","rot":[0,90,0],"dur":1.2,"loop":false}},
{"say":"Now it comes in over your shoulder. No squinting, no glare on a screen, and you still get the garden if you look up.","keep":true,"more":true,"items":[{"type":"label","at":"desk","off":[0.75,0.95,0],"text":"light from the side","t":0.8}]},
{"say":"You're not left-handed, are you? 'Cause then I'd spin it the other way, or your own hand's in the light.","keep":true}]
```

## 5. "Tell me a story about the little octopus."

A toy octopus at `[0.45,0.5]` and a toy bear at `[0.48,0.31]` on a low table, 1.4 m away. They climb out of the real toys and act it, on the real table and off its edge.

```json
[{"say":"So. The octopus wanted to go home.","keep":true,"more":true,"subject":[0.45,0.5],"depth":1.4,"hold":90,"tune":"clarinet D4 F4 A4:2 G4","items":[{"type":"model","name":"ollie","at":[0.45,0.46],"spring":true,"bob":0.01,"parts":[{"kind":"sphere","solid":true,"size":[0.06,0.07,0.06],"pos":[0,0.1,0],"color":"#ff5f5f"},{"kind":"eyes","size":0.025,"pos":[0,0.12,0.055]},{"kind":"smile","size":0.03,"pos":[0,0.085,0.06],"mood":"sad"},{"kind":"path","solid":true,"thick":0.011,"color":"#ff5f5f","pts":[[0.03,0.05,0],[0.07,0.03,0],[0.09,0.005,0]],"copies":{"n":8,"ring":0.01},"swing":[0,0,12]}]}]},
{"say":"Which was the sea. And the sea, from a table, is a very long way down.","keep":true,"more":true,"act":{"name":"ollie","travel":[[0.1,0,0.1],[0.22,0,0.16]],"hop":0.02,"dur":2.4,"loop":false},"items":[{"type":"sketch","name":"sea","at":"floor","ahead":0.95,"off":[0.42,0,0],"metres":0.6,"svg":"<svg viewBox='0 0 300 160'><g fill='none' stroke='#6ab8ff' stroke-width='5'><path d='M10 40 q25 -22 50 0 t50 0 t50 0 t50 0 t50 0'/><path d='M20 80 q25 -22 50 0 t50 0 t50 0 t50 0 t50 0'/><path d='M10 120 q25 -22 50 0 t50 0 t50 0 t50 0 t50 0'/></g></svg>","t":2.2}],"under":"tide"},
{"say":"The bear had been watching this for some time.","keep":true,"more":true,"items":[{"type":"model","name":"bear","at":[0.48,0.34],"spring":true,"parts":[{"kind":"bear","size":0.26,"color":"#e8b04a","name":"b"}]}]},
{"say":"He didn't say anything. He's a bear. He just went and got a balloon.","keep":true,"more":true,"act":{"name":"bear","travel":[[0.08,0,0.1],[0.1,0,0.16]],"hop":0.015,"dur":2.5,"loop":false,"at":1},"items":[{"type":"model","name":"balloon","at":"ollie","off":[0,0.24,0],"bob":0.012,"grow":1,"t":3.4,"sound":"stretch","parts":[{"kind":"sphere","solid":true,"size":[0.055,0.065,0.055],"color":"#ffd84a"},{"kind":"path","thick":0.0015,"pts":[[0,-0.065,0],[0.008,-0.11,0],[0,-0.16,0]]}]}]},
{"say":"And down he went... slower than anybody's ever fallen off a table.","keep":true,"more":true,"act":[{"name":"ollie","travel":[[0.28,0.08,0.05],[0.36,-0.1,-0.1],[0.4,"floor",-0.25]],"dur":5,"loop":false,"mood":"happy"},{"name":"balloon","travel":[[0.06,0.08,-0.05],[0.14,-0.1,-0.2],[0.18,-0.45,-0.35]],"dur":5,"loop":false}],"tune":{"parts":["celesta A5 F5 D5 C5 A4 F4 D4:3"],"beat":0.6}},
{"say":"Splash.","keep":true,"more":true,"pause":1,"sfx":"splash","items":[{"type":"fountain","at":"ollie","for":0.6,"rate":2}]},
{"say":"He still sends the bear a postcard every summer. It always arrives wet.","keep":true,"under":false,"motif":"lullaby","sfx_at":2.5,"act":[{"name":"bear","pose":"wave"},{"name":"ollie","gesture":"bow","at":1.5}]}]
```

## 6. "Why's a longer spanner easier?"

Something to find out by hand, so the working thing comes in the first piece and the explaining comes after some play.

```json
[{"say":"Here, try it. That nut's stuck.","keep":true,"more":true,"hold":90,"items":[{"type":"model","name":"sp","at":"near","parts":[{"kind":"polygon","n":6,"size":0.02,"color":"#ffd84a","thick":0.003},{"kind":"ring","size":0.03,"color":"#9fd0ff","thick":0.003},{"kind":"box","size":[0.2,0.014,0.006],"pos":[0.13,0,0],"color":"#9fd0ff"},{"kind":"sphere","name":"grip","solid":true,"finish":"soft","size":0.022,"pos":[0.05,0,0],"color":"#ff8a3d"}],"handle":{"part":"grip","move":[0.17,0,0],"demo":6}},{"type":"readout","with":"sp","data":[[0,50],[0.35,20],[0.7,12.5],[1,10]],"text":"push with {v} kilos","at":"sp","off":[0.08,0.1,0]}]},
{"say":"Slide the orange grip in close to the nut, and back out to the end. That's how hard you'd have to push.","keep":true,"more":true,"pause":3},
{"say":"See how far your hand has to go, though.","keep":true,"more":true,"items":[{"type":"stroke","name":"small","at":"sp","local":[[0.048,-0.012,0.01],[0.05,0,0.01],[0.048,0.012,0.01]],"color":"#ff8a3d"},{"type":"stroke","name":"big","at":"sp","local":[[0.21,-0.055,0.01],[0.22,0,0.01],[0.21,0.055,0.01]],"color":"#8affc1","t":1.2}]},
{"say":"Same bit of turning. But out at the end it's a long, easy push, and in close it's a tiny, brutal one.","keep":true,"more":true},
{"say":"So the spanner isn't giving you any strength. It's letting you pay in distance.","keep":true,"motif":"yes","sfx_at":2.8}]
```

## 7. Small moments

Most of a conversation is these. Each is the whole reply.

- "Which one's the shut-off?" `[{"say":"Red one.","subject":[0.62,0.3],"depth":0.8,"items":[{"type":"arrow","pts":[[0.74,0.2],[0.68,0.24],[0.635,0.285]]}]}]`
- "No, the other one", as you talk about the wrong lamp: `[{"now":true,"say":"Oh, that one.","more":true},{"erase":"ring","keep":true,"more":true,"items":[{"type":"circle","name":"ring","at":[0.72,0.3],"r":0.05}]}, ...]` and then the real answer to the new one.
- "Shh, just show me": `[{"keep":true,"items":[...]}]`, and nothing spoken until you are spoken to.
- "So does that mean a short one's useless?", with the spanner still up: `[{"say":"No, it's what you want in a tight corner. And you can't snap the bolt with it.","keep":true,"act":{"name":"sp","gesture":"nod"}}]`
- They say something to a friend: `[{"skip":true}]`
