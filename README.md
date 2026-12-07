# Telestrator

A telestrator for everyday life. You wear AR glasses, pinch at something, and Claude draws on the real room in three dimensions and talks you through it: a ring round the thing, heat radiating from a fireplace toward you, a mechanism built in the air beside it with a lever that really swings.

![The start page](docs/start-page.png)

After the first pinch you can simply keep talking: follow-up questions need no gesture. Now and then, when you rest your eyes on something, a question appears beside it in handwriting ("why doesn't a paper cup go soggy?"); pinch if you want the answer, or let it drift away.

A tutorial of under a minute opens with a spoken line and two quick pre-made questions, answered in drawing and voice exactly as a live one is: how does a heater warm a room (the air it warms rises, crosses the room toward you, cools and goes back along the floor), how far away is the Moon (at true scale: a crayon-coloured Earth 8 cm across at arm's length, thirty of its own widths strung away across the room to a Moon the size of a marble), and then the whole of that shrinks to a speck as the Sun comes into the picture, four hundred times further. Then you practise the three gestures, and it moves on only when each is done right.

Watchers are asked to draw in the room itself before drawing a picture of it: a path can run in metres from a real object up to the ceiling and down to you, and a plan can be laid on the floor in front of you at its real size. Any drawn thing can be placed in metres (on the floor ahead, at the ceiling, beside you, or offset from a real object), and a small wire model can travel along a path through the room. The kit opens with one page on this, and the server adds a gentle note when an answer comes out flat. A small thing worth looking round (a lock, a molecule, a bottle) can be built at arm's length (`"at":"near"`) from free parts: any curve through the air, any outline turned about its axis, arrows, and beads of light flowing along a curve. Whether an answer goes across the room, on the object, close up or flat is the watcher's own choice each time.

![The tutorial's examples](docs/tutorial-examples.png)

While it thinks, it writes short notes in the air in a hand-drawn script, with doodles:

![Waiting notes](docs/waiting-notes.png)

Every answer is drawn as lines of light, in one of six pens:

![The six pens](docs/pens.png)

This is a personal prototype, built in a few days of conversation between Hemanth and Claude Code. It runs on one person's Mac and one pair of glasses (XReal Aura, Android XR, Chrome). It is shared as it is.

## How it works

- `index.html` (with `scribe.js`, `kit.js`, `props.js`, `three.min.js`) is a WebXR page that runs in the glasses' browser. A pinch takes a picture at the camera's full size, with the pose of the head, and posts it to the server. Answers come back in small pieces as drawing commands, which the page places in the room (using depth sensing where the glasses grant it) and plays with a voice that starts as soon as its first sound arrives.
- `server.py` is a small Python server with no dependencies. It queues the pictures, hands them to the watchers, checks their answers, makes the voice (ElevenLabs; failing that an offline neural voice, Kokoro, if you set it up with `tools/localvoice.py`; failing that the Mac's own `say`), transcribes speech, and keeps a journal.
- The watchers are Claude sub-agents started from a Claude Code session. Each loops on `tools/wait.sh` (wait for a picture) and `tools/draw.sh` (answer it), and may look closer (`zoom.sh`), look again (`peek.sh`), listen back (`hear.sh`), search its own journal (`recall.sh`) or the web when an answer needs it. `WATCHER.md` is their brief, written as nudges with reasons and not as rules: what to say, what to draw, in what order and whether to speak at all are theirs to judge. `KIT.md` lists everything they can draw.
- `showcase.json` holds the tutorial's pre-made examples and spoken lines, in the same form as a live answer.
- `sounds/` holds the music and sound: a start-up motif, the tutorial's underscore, thirty-nine sparse atmospheres for the seconds spent waiting (a far guitar note, rain, a singing bowl; quiet enough to talk over, and there is a switch for them on the start page) and sixteen fuller ones with a tune that take a wait now and then, thirteen fuller loops, forty-three short motifs and one-note samples of thirty-two instruments, all written note by note in `sounds/make.py` and rendered through a soundfont. A watcher may put a sound effect, a named motif, a few bars of its own (`tune`) or an underscore under the steps of an answer.
- While a watcher thinks, a few small things in lines of light keep the wearer company (`companyPlan` in `index.html`): little in front of them, more to the sides and behind, and often a small wordless story (a cloud rains on a sprout and a rainbow comes; a rabbit catches a falling star) with a few notes of its own. `tools/tales.cjs` films them.
- `props.js` holds forty ready-made objects drawn in lines of light (a bulb, a battery, a speaker whose cone moves, a rocket), which a watcher can stand in the room by name; the page can also draw soft coloured streams of air and globes coloured in crayon. A watcher can also build solid things from plain shapes, turned profiles and tubes, hold parts together in groups that swing about a pin, and stand ready-made figures in the room (a bear, a child, a cat, a dinosaur) that walk, wave and dance. Unless told otherwise a solid is sketched like everything else, a hand's line of light round its form with a faint tint inside; it can instead be filled with clear colour, be a crayon drawing in the round (off true, paper showing between the strokes, colour running past the line), or be exact. Anything drawn can spring out of the real thing, travel, hop, go round in a circle, and be set moving again by a later sentence, which can also change a figure's pose, turn a part another colour, or send the thing leaping back into the real one. The home style is a hand sketching in light; filled and crayon solids, painted globes and stand-up cut-outs are there to mix in. Labels are lettered in handwriting faces that come with the page (`fonts/`). Everything is drawn as a hand would draw it: rings overlap where they began, edges run a little past their corners, and how loose the hand is can be set. While an answer is being thought about, a few of these objects drift in to keep the wearer company and leave when it is ready.
- `tools/see.cjs` replays a stored answer over its own picture and makes contact sheets, and also shows it from the side and from above with its size in the room, which is how answers are judged and the brief improved. `TILT=30` films it as he would see it looking down at the floor. `tools/rehearse.py` replays stored looks, with or without spoken requests, to a watcher on a staging copy, so that the whole loop can be practised and timed without the glasses. `tools/room.cjs` tests that things placed in metres land where they should, `tools/near.cjs` the close-up models, and `tools/strip.cjs` films the whole tutorial at a picture a second.
- `CLAUDE.md` describes the system for a Claude Code session working on it: how to boot it, how the parts fit, how to test.

Gestures: a quick pinch asks about what you are looking at; pinch and hold to ask aloud; hold and move to circle one thing; two quick pinches stop everything. For two minutes after a pinch or an answer, anything said aloud that sounds meant for Claude is answered without a pinch. A pinch while an offered question is showing takes it up.

## Running it

You need Python 3, [cloudflared](https://github.com/cloudflare/cloudflared) (for a public https link the glasses can open), Claude Code, and glasses or a headset whose browser supports WebXR `immersive-ar` with hand tracking. Without glasses the page also runs in an ordinary browser window using the webcam.

1. `./start.sh` starts the server on port 8822 and a tunnel, and prints the link.
2. In Claude Code, start two watcher sub-agents with the prompt in `CLAUDE.md` ("Booting it up").
3. Open the link on the glasses and press Start.

Optional: put an ElevenLabs API key in a file called `elevenlabs.key` next to `server.py` for the voice and for transcribing spoken questions. Without it the Mac's `say` voice is used and spoken questions are not understood.

The brief and some tools contain absolute paths from the machine this was built on (`/Users/hemanthasirvatham/Claude/telestrator`); change them to wherever you put the folder. The tests in `tools/*.cjs` expect Playwright, the IWER WebXR emulator and a `test/cam.y4m` camera file, which are not included.

## Privacy

The page sends pictures from the glasses' camera, and speech from the microphone while it is in use (within two minutes of a pinch or an answer), to the server on your own computer, which keeps them. With an ElevenLabs key, that speech and the answers' words go to ElevenLabs to be transcribed and spoken; a watcher's web search carries only the name of a thing. The link made by `start.sh` is public while the tunnel is running. Pictures, recordings, transcripts and keys are not part of this repository.

## Credits

[three.js](https://threejs.org) (MIT). The tutorial's hand is the WebXR Input Profiles generic hand model (MIT), fetched at run time. Barlow Condensed (SIL Open Font License) for the start page. The handwriting and doodles in `scribe.js` were drawn for this project. The music in `sounds/` was composed for this project and rendered with the GeneralUser GS soundfont by S. Christian Collins.
