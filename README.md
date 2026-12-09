# Telestrator

A telestrator for everyday life. You wear AR glasses, pinch at something, and Claude draws on the real room in three dimensions and talks you through it: a ring round the thing, heat radiating from a fireplace toward you, a mechanism built in the air beside it with a lever that really swings.

![The start page](docs/start-page.png)

After the first pinch you can simply keep talking: follow-up questions need no gesture. Now and then, when you rest your eyes on something, a question appears beside it in handwriting ("why doesn't a paper cup go soggy?"); pinch if you want the answer, or let it drift away.

A tutorial of under a minute opens with a spoken line and two quick pre-made questions, answered in drawing and voice exactly as a live one is: how does a heater warm a room (the air it warms rises, crosses the room toward you, cools and goes back along the floor), how far away is the Moon (at true scale: a crayon-coloured Earth 8 cm across at arm's length, thirty of its own widths strung away across the room to a Moon the size of a marble). Then you practise the three gestures, and it moves on only when each is done right.

Watchers are asked to draw in the room itself before drawing a picture of it: a path can run in metres from a real object up to the ceiling and down to you, and a plan can be laid on the floor in front of you at its real size. Any drawn thing can be placed in metres (on the floor ahead, at the ceiling, beside you, or offset from a real object), and a small wire model can travel along a path through the room. The kit opens with one page on this, and the server adds a gentle note when an answer comes out flat. A small thing worth looking round (a lock, a molecule, a bottle) can be built at arm's length (`"at":"near"`) from free parts: any curve through the air, any outline turned about its axis, arrows, and beads of light flowing along a curve. Whether an answer goes across the room, on the object, close up or flat is the watcher's own choice each time.

![The tutorial's examples](docs/tutorial-examples.png)

While it thinks, it writes short notes in the air in a hand-drawn script, with doodles:

![Waiting notes](docs/waiting-notes.png)

Every answer is drawn as lines of light, in one of six pens:

![The six pens](docs/pens.png)

This is a personal prototype, built in a few days of conversation between Hemanth and Claude Code. It runs on one person's Mac and one pair of glasses (XReal Aura, Android XR, Chrome). It is shared as it is.

There is a second piece in `slides/`, for a screen instead of a room: **Telestrator Slides**, described below. And `AGENTS.md` is written for any other AI agent (Codex, ChatGPT, another Claude) that is asked to run or adapt either piece.

## Telestrator Slides: a board that draws itself while you talk

You talk to a room with no slides prepared. On the screen behind you a board listens and sketches itself into existence as you go: a heading, a drawing that starts rough and gains detail, a number, a little figure, a real chart with its source, a photograph taped up. When you move on, what was there is tucked small into a corner, rubbed out, or swapped for something better. When you correct yourself, the board corrects itself in front of everyone. Say "keep this one loose and fun" or "now a bit more formal" at any point, in plain words, and it changes manner.

![A worked lesson, handwritten: completing the square](docs/slides-tablet.jpg)

![One hand-drawn picture that builds: the nerve impulse](docs/slides-spike.jpg)

![A chalk board that grew for five minutes: a cardiology lecture](docs/slides-avnrt.jpg)

*Three boards from rehearsals (written talks played at speaking pace to the two agents): a tablet-style lesson with the working really handwritten, a two-minute-science sketch, and a lecture on chalk. They are unretouched, faults included.*

It is a board and not a slide deck: one free surface on which things are written, drawn, moved, shrunk, linked, ringed and wiped, with a camera that can move in on a detail. The screen is a frame on a wider canvas: the view can glide down or aside to fresh room beside what is drawn, so a diagram can branch out beneath itself, a tangent can go to new ground and come home, and the view can pull back to show how the parts connect. It has ten looks to start from (a night board in lines of light, chalk, blueprint, a paper notebook, a whiteboard, neon, a storybook, crayon on brown paper, a formal typeset one, and a plain black tablet for a worked lesson), each with its own surface, pen, lettering, colours and way of showing things; a look can be bent, mixed, and over a long talk slowly leaned into another. In any look the writing can arrive three ways: lettered quickly, inked in at a person's writing speed as if someone were sharing their tablet, or truly handwritten, every letter and figure drawn by the pen stroke by stroke. Nothing is written smaller than the back of a room can read.

A drawing can be as plain or as rich as the moment wants. The artist can build one up the way a person sketches, a light pencil construction, then ink, then washes, hatching and shading, naming each material in plain words (`slides/ink.js` renders each in the board's own manner), or keep it to two curves and an arrow when the idea is a relation. It can lay its marks over a real photograph or a page of your own deck, ring a point in it, and add a small key saying what we are looking at, from where and which way is up. Motion plays once and rests unless the agent means it to go on; marks fade after their moment.

How it works, in `slides/`:

- `index.html` and `board.js` are the page. It listens (below, "Choosing how it listens") and draws. The page is strict about mechanics so that the agents need not be: nothing lands on top of anything else unless it is meant to, a thing that grows makes its neighbours step aside, the main picture is never squeezed by later writing, room an agent has asked to keep for a drawing on its way is kept, and a wipe by one agent never destroys what the other has only just drawn. Any named part of a drawing (a label, a bubble on a chart, a figure in a scene) can be moved, turned, reworded or rubbed out on its own.
- `server.py` (port 8830, no dependencies) keeps the talk and a model of the board, hands new words to two agents, and tells each what the other has drawn and is about to draw.
- **The scribe** (a fast model; two to three seconds a turn) keeps up with the voice: words, marks, quick strokes, moving and tucking things. **The artist** (a careful one) draws the real pictures stroke by stroke, looks things up, checks a photograph before showing it, chooses the look and tends the composition, and can look at a picture of its own board and fix what it sees. Their briefs are `SCRIBE.md` and `ARTIST.md`; `BOARD.md` lists everything the board can do and `LOOKS.md` describes the ten looks and the ways writing can arrive. Either seat can be taken by a Claude agent or by Codex (`tools/codex.sh`; see `AGENTS.md`). Or one **author** takes the board alone, words and pictures both (`AUTHOR.md`, `turn.sh NAME author`): a little slower to update, and in side-by-side comparisons on two talks the better teacher. Whoever draws keeps a running plan (`{"op":"plan"}`: the question this stretch answers, the picture that carries it, what the board should say at the end), returned to every hand with each turn.
- `tools/rehearse.sh` plays a written talk to the board at speaking pace, as raw as speech recognition delivers it, films the result and counts overlaps; that is how the briefs and the board were improved, most recently on transcripts of real talks of very different kinds (lectures, a keynote, a story, stand-up, classes), played to agents told nothing about them. `tools/sample.sh` makes a video of the board drawing itself to a real recording, the recording's own sound underneath, with every word delivered at its true moment. `demos/` holds a recorded board the opening page can replay ("watch a demo").

To run it: `slides/start.sh`, open `http://127.0.0.1:8830` in Chrome, start a scribe and an artist (the prompts are in `CLAUDE.md`, and `AGENTS.md` explains the loop for any agent), press start and talk.

### Giving it your own material

Put slides (PDF; PowerPoint or Keynote too if LibreOffice is installed, otherwise export to PDF), papers, pictures or notes in `slides/refs/` before the talk, or while it runs. The board may show a page, lift one figure out of it, or redraw it in its own style, when the talk reaches it. Both agents are told what each page says and whether it is mostly a picture, and can look at the page before using it; they are asked not to put a page up merely because it is there. `SLIDES_REFS=refs/mytalk` keeps one talk's material in a folder of its own.

### Choosing how it listens

- **The browser's own recognition** is the default: Chrome and Edge on a computer, Chrome on Android. It is free and immediate; the sound goes to the browser's maker.
- **Live transcription** is a choice (it also works in a browser with no recognition of its own): add `?stt=live` to the address, or press `l` during the talk (press it again to go back). It uses ElevenLabs' real-time transcription with a key in `elevenlabs.key` beside the main `server.py`, at about 24 credits a minute of talk (roughly 1,400 an hour, silence included); `?stt=live&engine=openai` uses OpenAI's instead, with a key in `openai.key` in the same place (that path is written but has not been tried). The page never sees a key: the server hands it a short-lived token for each session. The board's own words are passed to the service as terms to expect. If the key is missing or refused, the page says why and goes back to the browser's recognition.
- **Telling voices apart** (live transcription only, ElevenLabs only): add `&voices=1`, as in `?stt=live&voices=1`. It switches to ElevenLabs' Scribe v3 Live with speaker separation, at the same price and with no added delay: each phrase is attributed to the voice that spoke most of it, and when that is not the talk's main voice (the one with the most words so far) the agents see the phrase begin "(another voice)", a hint that a question or remark came from the room. Nothing else changes, and without `voices=1` nothing changes at all. Voices are told apart within one connection to the service, so after a reconnect the first twenty or so words carry no mark.
- **From a public link** live transcription is off, because anyone with the link could spend your credits. Start the server with `SLIDES_STT_PUBLIC=1` to allow it; then only the screen that is listening may use it, and it stops after two hours a day (`SLIDES_STT_DAY_MINUTES`).

### Presenting with it

One computer runs the server and the two agents. Any number of screens can show the board; exactly one of them listens.

- **A laptop on its own.** Open `http://127.0.0.1:8830` in Chrome, allow the microphone, press start, talk. `f` is full screen; the screen is kept awake; the pointer and the controls hide when you stop moving.
- **A projector or a television (HDMI, AirPlay).** Mirror the display, or drag the Chrome window to the second display and press `f`. The board is 16:9 and is letterboxed on anything else. The laptop's microphone hears you from a lectern; if you walk about, use a clip-on or Bluetooth microphone (choose it as the system input: the status view names the one in use), or use your phone as the microphone (below).
- **A video call (Zoom, Meet, Teams).** Share the Chrome window (or the tab), not the whole screen. The board listens through the same microphone as the call, so it hears only you if you wear headphones; on loudspeakers it will also hear the others. Space pauses listening while someone else talks. In Zoom's companion or dual-monitor mode, put the board on the screen you are sharing.
- **Your phone as microphone and remote.** `slides/start.sh link` prints a public link. Open it on the phone (Chrome on Android; Safari has no speech recognition, see below) and press start there; open the same link or the local address on the screen that shows the board and choose "just show the board". Whichever screen you last told to listen is the only one that listens; the others say so and show the words they are being sent. Held upright, the phone shows the board small with the status and the controls beneath it.
- **The words it hears** are not shown on the board unless you want them: press `c`, or add `?cap=1` to the address, for a quiet line of them at the foot. `?clean=1` hides the status light too, for recording the board.
- **Steering it.** Say how you want it before you start (the box on the opening page) or at any moment by pressing `t` and typing ("more formal", "handwritten, like a tablet lesson", "bigger drawings", "less text"). Left and right arrows (or a presenter's clicker) look back at earlier boards.

**When something is not working**, press `s` (or tap the small light in the corner). The status view says, in plain words: whether this screen is listening or another is; which microphone; the last words heard and how long ago; whether the scribe and the artist are at the board; when the board last drew and how far it runs behind your words; the connection; how many screens are open. The light itself is green when all is well, amber when something needs a look, red when nothing can work, and the board writes the reason across itself only when it is serious and nothing has been drawn yet. The cases it names: microphone blocked for the page; no microphone; a microphone that is open but silent; sound but no words (the browser's speech service is not answering, or the language is wrong: add `?lang=en-GB` or another code to the address); nobody listening; no scribe yet; connection lost.

**Browsers.** Chrome and Edge on a computer and Chrome on Android recognise speech as you talk, at no cost; the sound goes to the browser's maker for that. Safari and Firefox do not: there the page says so and can still show the board while another screen listens, or use live transcription (above). On the computer that runs the server, `r` records and transcribes in short pieces through ElevenLabs instead. Nothing that spends credits ever starts by itself.

All of the above has been tested with stand-in microphones and several headless browser windows at once (a laptop, a second screen, a phone upright), and live transcription with synthetic voices in about a dozen kinds of sound (a noisy room, a far microphone in a hall, a phone line, a video call, a dropped connection). It has been used once with a real voice, through the browser's recognition; it has not yet been tried on a real projector or in a real call, and live transcription has heard a real voice only as a recording of one of his classes played into a stand-in microphone (about 6 words in 100 wrong, finals about half a second after the words, and with `voices=1` every student turn the service separated marked and no false marks).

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
