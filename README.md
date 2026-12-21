# Telestrator

**Here for the live slides that draw as you speak?** [Start on Mac or Windows](START.md) or [use ChatGPT Work or Claude in your browser](slides/web/). No glasses needed.

**Put on the glasses, press Start and ask a question.** Try “What’s that?” or “Show me how it works.” Claude or Astra can talk with you, point out a detail in front of you, or draw a working model right beside it.

![The start page](docs/start-page.png)

You can keep talking, ask about something else, or point to a detail. A pinch still works when the room is noisy or the microphone is unavailable. Two quick pinches stop an answer.

**Try “Can I conduct an orchestra?”** Bring either hand down for a beat. Or ask for a violin, then ask to play the one you see. The [examples](tools/examples/) include music, a moving painting and an orbital model. Under **Look**, leave **Its choice** on or pick a starting style. You can change your mind out loud.

With **Can speak up on its own** on, your companion can notice something, ask you a question or come back to what you were doing together. Turn it off if you prefer to start the conversation yourself.

**Try “Give me a football to throw.”** Cup your hand around it and open your fingers as you swing. Try a wrist twist and watch the laces. Pinching works too.

Hands-free starts with two quick examples. For guided practice and gesture-led questions, choose **Original pinch mode** beside Settings before you start. Choose **Hands-free mode** to switch back. Both use the same agent.

Watchers are asked to draw in the room itself before drawing a picture of it: a path can run in metres from a real object up to the ceiling and down to you, and a plan can be laid on the floor in front of you at its real size. Any drawn thing can be placed in metres (on the floor ahead, at the ceiling, beside you, or offset from a real object), and a small wire model can travel along a path through the room. The kit opens with one page on this, and the server adds a gentle note when an answer comes out flat. A small thing worth looking round (a lock, a molecule, a bottle) can be built at arm's length (`"at":"near"`) from free parts: any curve through the air, any outline turned about its axis, arrows, and beads of light flowing along a curve. Whether an answer goes across the room, on the object, close up or flat is the watcher's own choice each time.

![The tutorial's examples](docs/tutorial-examples.png)

While it thinks, it writes short notes in the air in a hand-drawn script, with doodles:

![Waiting notes](docs/waiting-notes.png)

Every answer is drawn as lines of light, in one of six pens:

![The six pens](docs/pens.png)

This is a personal prototype, built in a few days of conversation between Hemanth and Claude Code. It runs on one person's Mac and one pair of glasses (XReal Aura, Android XR, Chrome). It is shared as it is.

There is a second piece in `slides/`, for a screen instead of a room: **Telestrator Slides**, described below. And `AGENTS.md` is written for any other AI agent (Codex, ChatGPT, another Claude) that is asked to run or adapt either piece.

## Telestrator Slides: a board that draws itself while you talk

### On your computer · best for a talk

Open **Codex** or **Claude Code** on the Mac or Windows computer you'll speak into. Choose **Local** or **This computer** if asked. Paste this into a new chat and press **Enter**.

> Set up Telestrator Slides on my computer from https://github.com/Fyjik/telestrator using START.md. Check for updates, connect Tom, verify he’s ready and open the board for me.

Leave the app open. On the board, click **start**, allow the microphone and say “Tom, draw a sun.” Once it appears, just keep talking. [Computer setup and help](START.md).

### In your browser · ChatGPT Work or an experimental Claude Artifact

Open Chrome. Sign in to [ChatGPT](https://chatgpt.com/) and choose **Work**, or open [Claude](https://claude.ai/) if it can create private AI-powered Artifacts. Paste this and press **Enter**.

> Set up my own private Telestrator Slides in this browser using https://github.com/Fyjik/telestrator and slides/web/README.md. Use Sites in ChatGPT or an AI-powered Artifact in Claude. Check that Tom can draw, give me my link and walk me through starting.

Open the link you get. Press **start**. If you see **Copy prompt**, click it, paste into the Work chat and send. Return to the board and press **start** again. Allow the microphone and say “Tom, draw a sun.” If you see a typing box, type it and press **Enter**. [Browser setup and limits](slides/web/). This requires Sites and a plugin in ChatGPT, or a compatible multi-file Artifact in Claude. Some Claude accounts can only do the setup from Claude Code or Cowork.

### Giving a talk

You talk to a room with no slides prepared. On the screen behind you a board listens and sketches itself into existence as you go: a picture of what you are describing, a map, a chart with its source, a photograph, a question set large, a highlighter dragged over the part you have just named. When you move on, what was there is tucked into a corner, faded, rubbed out, or swapped for something better; when the talk turns, a new board comes in and the old one can come back later. Say "keep this one loose and fun" or "now a bit more formal" at any point, in plain words, and it changes manner.

![A worked lesson, handwritten: completing the square](docs/slides-tablet.jpg)

![One hand-drawn picture that builds: the nerve impulse](docs/slides-spike.jpg)

![A chalk board that grew for five minutes: a cardiology lecture](docs/slides-avnrt.jpg)

*Three boards from early rehearsals (written talks played at speaking pace): a tablet-style lesson with the working really handwritten, a two-minute-science sketch, and a lecture on chalk. They are unretouched, faults included.*

It is a board and not a slide deck: one free surface on which things are written, drawn, moved, shrunk, linked, ringed and wiped, with a camera that can move in on a detail. The screen is a frame on a wider canvas: the view can glide down or aside to fresh room, so a diagram can branch out beneath itself and a tangent can go to new ground and come home. It has nineteen looks to start from (a night board in lines of light, chalk, blueprint, a paper notebook, a whiteboard, neon, a storybook, crayon on brown paper, a formal typeset one, a plain black tablet for a worked lesson, cobalt brushwork on porcelain, a paper theatre of cut-outs, a transit map's routes and type, layers of light in dark water, newsprint, cinema, a botanical plate, a bold poster and pixel art), each with its own surface, pen, lettering, colours and way of showing things; a look can be bent, mixed, and over a long talk slowly leaned into another. Writing can arrive lettered quickly, inked in at a person's writing speed, or truly handwritten, every letter drawn by the pen. Nothing is written smaller than the back of a room can read.

A drawing can be as plain or as rich as the moment wants: two curves and an arrow, or a light pencil construction, then ink, washes, hatching and shading, each material named in plain words (`slides/ink.js` renders it in the board's own manner). It can lay its marks over a real photograph or a page of your own deck, ring a point in it, and add a small key saying what we are looking at and which way is up. Marks are drawn on as a hand draws them and fade after their moment; motion plays once and rests unless it is meant to go on. Some things come ready to hand so that a board need not look like a deck: about 23,000 small pictures in eleven styles, found by a plain word in the look's own manner; a real map drawn from true outlines, with cities and routes that goods or armies travel along; and a crowd of small figures that rearranges itself, a distribution or a vote shown as the people in it (`slides/scenes.py`; credits in `slides/packs/LICENSES.md` and `slides/maps/LICENSES.md`). It also has a film's moves: a new board can be pushed into, pulled back from or dissolved to; any operation can be timed to land a few seconds later, so one send plays out as a short sequence; a number can count up to its value; a photograph can be held on with a slow push-in. `slides/BOARD.md` opens with this repertoire. None of it is a rule: the author chooses the form each moment calls for, and a plain slide is one of them.

**One author at the board, called Tom.** A single agent draws everything. It hears your words as they are said, brings what it knows of the subject (the mechanism, the example, the real figures, the picture you did not mention), and decides what goes up and when. Quick things land at once and leave by themselves (a highlight on the part you name, a note, a label, an icon); larger things are composed with care, often built off the board and faded in when the talk reaches them. Pointers can be armed ahead, so they go up the instant you say the words. The room can speak to it by name: "Tom, put that on the board", "go back to the map", "are you there?". A drop of ink shows it heard, it does what was asked, and if a word back suits, it writes a short line in flowing ink that sinks into the page once read.

How it works, in `slides/`:

- `index.html`, `board.js` and `ink.js` are the page. It listens (below, "Choosing how it listens") and draws. The page is strict about mechanics so that the agent need not be: nothing lands on top of anything else unless it is meant to, a thing that grows makes its neighbours step aside, the main picture is never squeezed by later writing, and any named part of a drawing (a label, a bubble on a chart, a figure in a scene) can be moved, turned, reworded or rubbed out on its own. A small status line says whether it is listening, drawing, or that Tom heard you, and warns in plain words when the listening screen or the agent has gone quiet.
- `server.py` (port 8830, no dependencies) keeps the talk and a model of the board, and talks to the agent through one shell command, `tools/turn.sh`: post your drawing operations, get back what is new. `tools/words.sh` streams the talk phrase by phrase for an agent that can be told of new lines while it works.
- `AUTHOR.md` is the agent's brief: what a live visual aid is for, the arc of a talk, two speeds, pointing on time, talking with the room. `BOARD.md` lists everything the board can do and `LOOKS.md` describes the nineteen looks. The author can be a Claude agent or Codex (`tools/codex.sh NAME author`; see `AGENTS.md`). Two older set-ups are kept as alternatives: a fast scribe and a careful artist sharing the board (`SCRIBE.md`, `ARTIST.md`), and proposers who prepare options for the author to use or ignore (`PROPOSER.md`).
- `tom/` is a second, faster way to run the author: one Codex conversation held open, each drawing operation posted the moment it is written, the server in a local-only mode (`LOCAL-MAC.md`; `Start Telestrator.command`).
- `tools/sample.sh` makes a video of the board drawing itself to a real recording, the recording's own sound underneath, every word delivered at its true moment and the agent told nothing about the talk beforehand. `tools/rehearse.sh` plays a written talk at speaking pace and films the board. `demos/` holds a recorded board the opening page can replay ("watch a demo").

To run it: `slides/start.sh`, open `http://127.0.0.1:8830` in Chrome, start the author (the prompt is in `CLAUDE.md`, "Starting it"; `AGENTS.md` explains the loop for any agent), press start and talk.

### Giving it your own material

Put slides (PDF; PowerPoint or Keynote too if LibreOffice is installed, otherwise export to PDF), papers, pictures or short notes in `slides/refs/` before the talk, or while it runs. The board may show a page, lift one figure out of it, or redraw it in its own style, when the talk reaches it. Slides prepares the pages in the background and lets Tom know when they’re ready. Tom gets a preview of the first 32 pages, can look at any page and knows what each one says. `SLIDES_REFS=refs/mytalk` keeps one talk's material in a folder of its own. Most talks come with nothing, and that is the usual case: the agent works from the words as they are said, what it knows, and real pictures it finds on Wikipedia and Wikimedia Commons.

The board hears a talk only as it is given. A transcript or captions of the talk left in the folder are not read (`.vtt`, `.srt`, timed word lists, files named as transcripts, and text files that are timestamped or longer than notes run).

### Choosing how it listens

- **The browser's own recognition** is the default: Chrome and Edge on a computer, Chrome on Android. It is free and immediate; the sound goes to the browser's maker.
- **Live transcription** is a choice (it also works in a browser with no recognition of its own): add `?stt=live` to the address, or press `l` during the talk (press it again to go back). It uses ElevenLabs' real-time transcription with a key in `elevenlabs.key` beside the main `server.py`, at about 24 credits a minute of talk (roughly 1,400 an hour, silence included); `?stt=live&engine=openai` uses OpenAI's instead, with a key in `openai.key` in the same place (that path is written but has not been tried). The page never sees a key: the server hands it a short-lived token for each session. The board's own words are passed to the service as terms to expect. If the key is missing or refused, the page says why and goes back to the browser's recognition.
- **Telling voices apart** (live transcription only, ElevenLabs only): add `&voices=1`, as in `?stt=live&voices=1`. It switches to ElevenLabs' Scribe v3 Live with speaker separation, at the same price and with no added delay: each phrase is attributed to the voice that spoke most of it, and when that is not the talk's main voice (the one with the most words so far) the agent sees the phrase begin "(another voice)", a hint that a question or remark came from the room. Nothing else changes, and without `voices=1` nothing changes at all. Voices are told apart within one connection to the service, so after a reconnect the first twenty or so words carry no mark.
- **From a public link** live transcription is off, because anyone with the link could spend your credits. Start the server with `SLIDES_STT_PUBLIC=1` to allow it; then only the screen that is listening may use it, and it stops after two hours a day (`SLIDES_STT_DAY_MINUTES`).

### Presenting with it

One computer runs the server and the agent. Any number of screens can show the board; exactly one of them listens.

- **A laptop on its own.** Open `http://127.0.0.1:8830` in Chrome, allow the microphone, press start, talk. `f` is full screen; the screen is kept awake; the pointer and the controls hide when you stop moving.
- **TV or projector.** In desktop Chrome, click **Cast** before or during the talk. Choose a display. It gets just the drawings. Click **Stop casting** to disconnect. If your TV is missing, check the Wi-Fi and try Chrome’s **⋮ → Cast, save, and share → Cast** from the audience tab. For HDMI you can also move the audience window to the second screen and press **F**. If you walk around, a clip-on mic or your phone can pick up your voice.
- **Mirroring a phone.** Tap **Cast** on Android or **AirPlay** on iPhone for the steps. Follow the phone’s instructions, then come back to Slides. **Hide controls** keeps the mic running. Tap the board to restore them. Mirroring can show other things on your phone, too.
- **A video call (Zoom, Meet, Teams).** Click **Audience window** on the bottom bar and share just **Telestrator — Audience**. Your settings and typed requests stay in the first window. The board listens through the same microphone as the call, so it hears only you if you wear headphones; on loudspeakers it will also hear the others. Space pauses listening while someone else talks. In Zoom's companion or dual-monitor mode, put the board on the screen you are sharing.
- **Your phone as microphone and remote.** `slides/start.sh link` prints a public link. Open it on the phone (Chrome on Android; Safari has no speech recognition, see below) and press start there; open the same link or the local address on the screen that shows the board and choose **Microphone → Start without a mic**. If it already sees the other microphone, press **start**. Whichever screen you last told to listen is the only one that listens; the others say so and show the words they are being sent. Held upright, the phone shows the board small with the status and the controls beneath it.
- **The words it hears** are not shown on the board unless you want them: press `c`, or add `?cap=1` to the address, for a quiet line of them at the foot. `?clean=1` hides the status light too, for recording the board.
- **Presentation style.** **Choose a style → Presentation style** shows the same idea in six different ways. Leave it to Tom or pick Formal, Playful, Picture book, In motion or Detailed notes. This preference is independent of the starting look. Tom gets the idea once at the start and adapts as you speak. You can say “Tom, draw that instead” at any point. The browser remembers the choice. Select “Tom’s choice” to clear it.
- **Steering it.** Tell Tom what you want as you begin or at any time. You can also press `t` and type ("more formal", "handwritten, like a tablet lesson", "bigger drawings", "less text"). **Choose a style → Colors & fonts** opens a chooser with a small picture of the same moment in each of the nineteen looks: pick the one that suits you and your room, or leave it to Tom. The browser remembers your pick. It is where the board begins, not a rule: Tom is told it is your preference and may still bend it, or change it when the talk plainly wants something else or you ask. Left and right arrows (or a presenter's clicker) look back at earlier boards.

**An author that can hear.** When the streaming author's model takes audio (GPT-6.3 Astra does), it may ask to hear the room itself for a moment: how something was said, laughter, a word the recogniser mangled, a tune someone hums. The listening page uses a separate rolling buffer of the last minute and a half in memory, and the few seconds the author asks for go to that model with the turn that asked. It is the author's choice and mostly it works from the words. `TOM_HEAR=0` turns it off. Words stay the author's first sense, because they arrive within a second of the voice and can change a drawing while it is being made, where sound can only be handed over once a stretch of it has ended; measured on the same class, a turn that also carries the sound starts drawing about half a second later. For a talk full of names and terms, an accent the recogniser struggles with, or music, `python3 slides/go.py --hear always` has every turn carry the sound since the last one, with the words as a guide (`--hear off` for words only).

**Save and resume on your computer.** Choose **End** and confirm. The start screen shows the latest saved talk, its title, date, duration and page count. **Resume** restores the words and board and starts a new take. The old version stays intact. Select **All talks** for the full list, including recoverable records from older releases. If a session was interrupted, Slides can recover the last saved board and read later events from its replay log. A crash can lose the last few seconds of audio.

**Open folder** shows `slides/sessions/Talks/` on the presenting computer. Each folder uses the date, time and a title from Tom’s board or the opening words. Inside are **Transcript.txt**, the **Recording** audio files, **Slides.pdf** when ready, and **Board.json** and **Talk.json** for resuming. Pausing or changing mics starts a new audio file when listening resumes. A continuation includes the earlier words and drawings and points to the original take for its audio. The replay logs stay in `slides/sessions/`. Use the same installation and port after restarting.

**Audio** is on by default on the local presentation page in supported browsers. To keep only the transcript and board, open **Microphone** and turn **Save mic audio** off before starting, or use `?keep=0`. The audience window never records. Browser-only Sites and Artifacts use their own storage.

**PDF** downloads all finished pages in order once Chrome or Edge has prepared them locally. Later edits appear on the original page. Animation, empty boards and temporary highlights are omitted. You can resume the complete board even when the PDF is unavailable. Set `SLIDES_DECK=0` to skip PDF creation.

**Ultra privacy mode** is off by default. Set it on the start screen or in **Sound & status** (`s`). The setting at **End** applies to the whole current take. On discards its local files, including any earlier recording from the same take. Off saves the whole talk, even if you tried the switch first. While presenting, Slides can use temporary files including audio. After a crash the next launch on the same port cleans up the interrupted private take. Earlier saved versions and your own reference files remain. This setting controls the local Slides archive. The speech and AI services still process the talk under their own terms. To start with this setting on, use `?private=1` or `python3 slides/go.py --private`.

**When something is not working**, press `s` (or tap the status light on the bottom bar). The status view says, in plain words: whether this screen is listening or another is; which microphone; the last words heard and how long ago; whether the agent is at the board, listening or drawing; when the board last drew and how far it runs behind your words; the connection; how many screens are open. The light itself is green when all is well, amber when something needs a look, red when nothing can work, and the board writes the reason across itself only when it is serious and nothing has been drawn yet. The cases it names: microphone blocked for the page; no microphone; a microphone that is open but silent; sound but no words (the browser's speech service is not answering, or the language is wrong: add `?lang=en-GB` or another code to the address); nobody listening; the listening screen hears nothing (another screen is meant to listen but sends no words: press space to listen here instead); the agent has gone quiet (words arriving but no turn for over a minute); connection lost. Chrome's recogniser sometimes stalls without saying so; the page notices and starts it again by itself.

**Browsers.** Chrome and Edge on a computer and Chrome on Android recognise speech as you talk, at no cost; the sound goes to the browser's maker for that. Safari and Firefox do not: there the page says so and can still show the board while another screen listens, or use live transcription (above). On the computer that runs the server, `r` records and transcribes in short pieces through ElevenLabs instead. Nothing that spends credits ever starts by itself.

All of the above has been tested with stand-in microphones and several headless browser windows at once (a laptop, a second screen, a phone upright), and live transcription with synthetic voices in about a dozen kinds of sound (a noisy room, a far microphone in a hall, a phone line, a video call, a dropped connection). It has been used live with real voices twice, a first test and a forty-minute group discussion; it has not yet been tried on a real projector or in a real call, and live transcription has heard a real voice only as a recording of one of his classes played into a stand-in microphone (about 6 words in 100 wrong, finals about half a second after the words, and with `voices=1` every student turn the service separated marked and no false marks).

## How it works

- `index.html` (with `scribe.js`, `kit.js`, `props.js`, `three.min.js`) is a WebXR page that runs in the glasses' browser. Speech or a pinch takes a picture at the camera's full size, with the pose of the head, and posts it to the server. Answers come back in small pieces as drawing commands, which the page places in the room (using depth sensing where the glasses grant it) and plays with a voice that starts as soon as its first sound arrives.
- `server.py` is a small Python server with no dependencies. It queues the pictures, hands them to the watchers, checks their answers, makes the voice (ElevenLabs; failing that an offline neural voice, Kokoro, if you set it up with `tools/localvoice.py`; failing that the Mac's own `say`), transcribes speech, and keeps a journal.
- The watchers can be Claude Code sub-agents or Astra through a signed-in Codex app. Claude loops on `tools/wait.sh` (wait for a picture) and `tools/draw.sh` (answer it), and may look closer (`zoom.sh`), look again (`peek.sh`), listen back (`hear.sh`), search its own journal (`recall.sh`) or the web when an answer needs it. `WATCHER.md` is their brief, written as nudges with reasons and not as rules: what to say, what to draw, in what order and whether to speak at all are theirs to judge. `KIT.md` lists everything they can draw.
- Astra speaks its first sentence before it does its thinking, and its drawings go up stroke by stroke and part by part as it writes them (`tools/growing.py`). The page then keeps every drawing beside the sentence it belongs to. `EXAMPLES.md` shows six whole answers, and `tools/scenes.cjs` asks questions over a photograph, films the replies and times them.
- `showcase.json` holds the tutorial's pre-made examples and spoken lines, in the same form as a live answer.
- `sounds/` holds the music and sound: a start-up motif, the tutorial's underscore, thirty-nine sparse atmospheres for the seconds spent waiting (a far guitar note, rain, a singing bowl; quiet enough to talk over, and there is a switch for them on the start page) and sixteen fuller ones with a tune that take a wait now and then, thirteen fuller loops, forty-three short motifs and one-note samples of thirty-two instruments, all written note by note in `sounds/make.py` and rendered through a soundfont. A watcher may put a sound effect, a named motif, a few bars of its own (`tune`) or an underscore under the steps of an answer.
- When a watcher chooses to show a wait, a few small things in lines of light keep the wearer company (`companyPlan` in `index.html`): little in front of them, more to the sides and behind, and often a small wordless story (a cloud rains on a sprout and a rainbow comes; a rabbit catches a falling star) with a few notes of its own. `tools/tales.cjs` films them.
- `props.js` holds forty ready-made objects drawn in lines of light (a bulb, a battery, a speaker whose cone moves, a rocket), which a watcher can stand in the room by name; the page can also draw soft coloured streams of air and globes coloured in crayon. A watcher can also build solid things from plain shapes, turned profiles and tubes, hold parts together in groups that swing about a pin, and stand ready-made figures in the room (a bear, a child, a cat, a dinosaur) that walk, wave and dance. Unless told otherwise a solid is sketched like everything else, a hand's line of light round its form with a faint tint inside; it can instead be filled with clear colour, be a crayon drawing in the round (off true, paper showing between the strokes, colour running past the line), or be exact. Anything drawn can spring out of the real thing, travel, hop, go round in a circle, and be set moving again by a later sentence, which can also change a figure's pose, turn a part another colour, or send the thing leaping back into the real one. The home style is a hand sketching in light; filled and crayon solids, painted globes and stand-up cut-outs are there to mix in. Labels are lettered in handwriting faces that come with the page (`fonts/`). Everything is drawn as a hand would draw it: rings overlap where they began, edges run a little past their corners, and how loose the hand is can be set. While an answer is being thought about, a few of these objects drift in to keep the wearer company and leave when it is ready.
- `tools/see.cjs` replays a stored answer over its own picture and makes contact sheets, and also shows it from the side and from above with its size in the room, which is how answers are judged and the brief improved. `TILT=30` films it as he would see it looking down at the floor. `tools/rehearse.py` replays stored looks, with or without spoken requests, to a watcher on a staging copy, so that the whole loop can be practised and timed without the glasses. `tools/room.cjs` tests that things placed in metres land where they should, `tools/near.cjs` the close-up models, and `tools/strip.cjs` films the whole tutorial at a picture a second.
- `CLAUDE.md` describes the system for a Claude Code session working on it: how to boot it, how the parts fit, how to test.

Gestures: a quick pinch asks about what you are looking at; pinch and hold to ask aloud; hold and move to circle one thing; two quick pinches stop everything. Hands-free conversation starts when the page opens the microphone. In classic mode it lasts for two minutes after a pinch or an answer. A pinch while an offered question is showing takes it up.

## Running it

You need Python 3, [cloudflared](https://github.com/cloudflare/cloudflared) (for a public https link the glasses can open), a signed-in Codex app or Claude Code, and glasses or a headset whose browser supports WebXR `immersive-ar` with hand tracking. Without glasses the page also runs in an ordinary browser window using the webcam.

1. For **Astra**, run `python3 tools/astra.py --check` on the Mac. This checks GPT-6.3 Fast with a real tool call on your Codex plan before you open a link. If you prefer Standard, add `--tier default` to both Astra commands. For **Claude**, skip this step.
2. Run `./start.sh` to start the server and its public tunnel. Keep the Mac awake. Only give the link to the wearer.
3. Run `python3 tools/astra.py` and leave it open, or use the Claude watcher prompt in `CLAUDE.md` (“Booting it up”). You can run both. Each pinch goes to just one of them.
4. Open the link on the glasses and press **Start**. When finished, run `./stop.sh`.

**Both watchers can look back or watch what happens next.** They can revisit part of the last minute, listen for a correction, or ask the camera for a short movie of the next few seconds. The history is a sequence of pictures with sound. The full movie is recorded only on request. With ffmpeg installed, both can get timed pictures and a WAV from that movie. The shell gets the movie itself and defaults to pictures and available words. Use `--sound` for audio. Astra can slow down a detail by requesting more frames from the same movie. A watcher that can't listen directly can read the available words. A fresh measured view lets it draw where you're looking now.

### Try the experimental Live voice

For a more conversational voice, use **one Astra watcher**. In step 3 above run `python3 tools/astra.py --live-voice`. Open the **new link printed by Astra** and leave **Try Live with Astra** checked. Keep **Speaks aloud** on. Try asking about something in front of you, changing your mind mid-answer, or saying “Just show me.” You can try it without glasses in a browser with a mic.

This uses your signed-in Codex account. While Live is connected the mic streams continuously to OpenAI, including between sentences. Keep the link with the wearer. It allows one browser at a time to start a voice call on that account. Voice usage may count separately. Live has its own voice. Untick the trial option before starting to use your regular voice. The usual link, the Claude watcher and classic mode still work as before.

The experimental connection requests GPT-Live-1.2. Support varies by account and Codex build. If the call fails, the page uses the regular voice for new questions. Pending drawings can still arrive with the browser’s own voice. You may need to repeat an interrupted question. Pause, mute and exit close the call. Pause and resume to retry. Resuming starts a new voice connection, so the voice can lose the thread even though Astra keeps its context.

**How the pieces work together.** The browser streams the microphone directly to Live over WebRTC. The existing Astra Fast session independently gets overlapping sound, measured pictures and the usual drawing, hand, depth, search and replay tools. Astra handles visual perception. On each look it can read recent speech fragments, share a quiet observation, draw, pose a question or do nothing. The page reports marks as they appear. Transcripts are approximate and a drawn mark can be outside the wearer's view.

The [Live prompting guide](https://developers.openai.com/api/docs/guides/live-prompting) and [server controls](https://developers.openai.com/api/docs/guides/voice-server-controls?api=live) describe the split. This experiment uses the Codex app's v3 control connection and client-managed handoffs. It keeps the existing watcher as the artist, avoids another paid API integration and never asks you to paste credentials. The app may start its own delegation turns and does not confirm the served model ID. Test on the intended headset before relying on it.

### Talking and moving

Just talk. Try “Show me a butterfly that comes with me, and leave a flower here.” Turn to the side, then ask “Leave the butterfly here too.” A pinch is optional. The glasses animate and position the drawings locally, so a turn or a step doesn't need another model response.

**The agent can join in while you’re speaking.** It might start a sketch, speak briefly, or wait and listen. A pause lets it know you may have finished. You can keep talking, interrupt it, or change your mind.

With direct hearing and ffmpeg, Astra gets the opening view and the first few seconds of sound, then updated views and sound as you go. Short questions travel once. If you prefer to finish first, turn off **Join in while I’m speaking** in Settings. The browser remembers. For one visit, `?stream=0` waits for pauses and `?stream=audio` enables live sound.

For Claude or another text watcher, **Use browser speech recognition** sends developing words when supported. The browser may process speech remotely. If recognition is unavailable, the microphone recording goes through the usual transcription path at a pause. For local transcription, turn off browser recognition and configure Whisper below. Use `?stream=1` to try browser recognition for one visit.

**Try another medium.** Ask for a watercolor wildflower you can walk around, a butterfly with wings in broken strokes of color, or a flat painting of a lily pond. Say what you want to change as it appears. The examples are editable. See [things to try](tools/examples/README.md).

We tested microphone playback and simulated movement in a browser. The actual headset's microphone, recognition service and speaker echo still need a field test.

**Other choices.** `?classic=1` restores the original pinch controls. When Astra can hear audio, it listens directly to questions in either mode. With `python3 tools/astra.py`, use `--words` for transcription, `--senses` to include a short sequence of camera frames with a moving or marked pinch, or `--effort medium` or `high` to change reasoning effort. Low is the default. A conventional Claude watcher gets complete questions and can use the same spatial tools. See the [watcher guide](WATCHER.md#in-conversation).

**Transcription.** Claude and text-only sessions use the existing transcription service. On Apple silicon you can instead run the server in a Python environment with `mlx-whisper` and ffmpeg installed, setting `TELE_WHISPER` to the folder containing a downloaded MLX Whisper model. This keeps transcription local. Direct hearing does not need Whisper. Voice playback is a separate choice.

**Tools.** A fresh signed-in Codex session can use live web search, calculations and image inspection alongside the glasses or drawing tools. No separate API key is needed for web search. It has its own history, temporary read-only workspace and the capabilities offered by the installed client. For the context of an existing assistant conversation, run the watcher loop directly from that conversation using [the agent guide](AGENTS.md).

**Personal tools.** On your own machine, setting `TELE_PERSONAL_TOOLS=1` before starting the Codex author or watcher also exposes your installed plug-ins and tool servers to that session. Only use this with a trusted microphone and participants. Anyone who can submit speech or text to that room can influence its agent. Leave it unset for shared rooms and public links. The Slides `--no-search` switch takes priority.

Use a recent Codex app for Astra. For a shell-based watcher, see [AGENTS.md](AGENTS.md).

Optional: put an ElevenLabs API key in a file called `elevenlabs.key` next to `server.py` for the voice and for transcribing spoken questions. Without that key the Mac uses `say` for playback. Spoken questions still work with Astra direct hearing or local Whisper. Astra can hear a correction during its own speech. Watchers that need written words can use transcription.

The brief and some tools contain absolute paths from the machine this was built on (`/Users/hemanthasirvatham/Claude/telestrator`); change them to wherever you put the folder. The tests in `tools/*.cjs` expect Playwright, the IWER WebXR emulator and a `test/cam.y4m` camera file, which are not included.

## Privacy

The page sends pictures from the glasses' camera, and speech from the microphone while listening, to the server on your own computer, which keeps them. Your chosen agent receives the material it uses to answer. A web lookup sends the search terms. If you use ElevenLabs for transcription or playback, the audio or words needed for that step go to ElevenLabs. The link made by `start.sh` is public while the tunnel is running. Pictures, recordings, transcripts and keys are not part of this repository.

## Credits

[three.js](https://threejs.org) (MIT). The tutorial's hand is the WebXR Input Profiles generic hand model (MIT), fetched at run time. Barlow Condensed (SIL Open Font License) for the start page. The handwriting and doodles in `scribe.js` were drawn for this project. The music in `sounds/` was composed for this project and rendered with the GeneralUser GS soundfont by S. Christian Collins.
