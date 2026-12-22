# Telestrator

**An assistant asked by someone new to set up or start Telestrator Slides on their computer: read `START.md` and follow it; nothing below is needed for that.** Everything below is the working notebook of the build on Hemanth's Mac, with that Mac's paths.

A live companion that sees, hears, talks and draws. On his AR glasses (XReal Aura, Android XR, Chrome, WebXR) it draws on the real room in three dimensions and explains aloud; its sibling in `slides/` is a board that draws itself while someone talks. Started 1 Dec 2026.

This page says how things are now. How they came to be, run by run and in his words, is in `HISTORY.md` (private, on the Mac) and the memory notes `live-telestrator-glasses` and `telestrator-slides`: read the last sections before changing anything he has commented on. When something changes, change the sentence that describes it here, and put the story in `HISTORY.md`; do not append a paragraph per session.

## Booting it up (when he says "boot up the telestrator" or similar)

1. `/Users/hemanthasirvatham/Claude/telestrator/start.sh` (about 6 s; prints the link, also in `link.txt`; it leaves a running tunnel alone, so the link survives a restart of the server) and, side by side, `python3 /Users/hemanthasirvatham/Claude/telestrator/tools/astra.py --check`, which asks the signed-in Codex for GPT-6.3 Astra on its fast tier. If start.sh prints `VOICE PROBLEM: ...`, say so in the same line as the link: answers would come in a fallback voice (5 Dec: he heard "the terrible Mac voice" and stopped).
2. In the background: `python3 /Users/hemanthasirvatham/Claude/telestrator/tools/astra.py`. When `curl -s 127.0.0.1:8822/state` lists Astra in `watchers_waiting`, give him the link in one line.

If the check fails, two Claude watchers do the same job (they give rich answers and are slower to their first word). Two Agent calls (general-purpose, model `opus`, in the background), named with the next two unused letters, each with this prompt:

> Your NAME is A. First, in ONE message, make five Read calls: /Users/hemanthasirvatham/Claude/telestrator/WATCHER.md, /Users/hemanthasirvatham/Claude/telestrator/EXAMPLES.md, /Users/hemanthasirvatham/Claude/telestrator/slides/COMPANION.md, then /Users/hemanthasirvatham/Claude/telestrator/KIT.md with limit 177, then the same KIT.md with offset 178 (the kit is too long for one read). Then do exactly what WATCHER.md says, starting the loop at once. This is the live run: Hemanth is about to put his glasses on, and the pictures will be of his real surroundings. Another Claude is watching alongside you and takes some of the looks; each look goes to only one of you, and the `earlier` field tells you what the other said. Run the wait command in the foreground with a Bash timeout of 600000. Stop when the file's Ending section says to. In your final report (two lines; start with RELAY if you stopped after twelve looks) say how many looks you answered, any warnings draw.sh printed, and anything that looked odd in the pictures.

With Claude watchers also run `tools/doorbell.sh` in the background: it ends with `RING: ...` when the glasses want a watcher and none is there (start two and run it again) and with `SERVER STOPPED` when the server goes. A report that starts with RELAY needs a replacement. Claude watchers stay on Opus: on four of his own looks Sonnet was 3.5 s faster, thinner, and wrong about the subject once.

One Read returns about the first 60,000 characters of a file, so each half of the kit must stay under that. `/state` also shows `page_seen_s_ago` and `voice` (`ok`, or why the last line could not be made); if the server ran overnight, look at `voice` before giving him the link. Astra stays until `./stop.sh`, which shuts everything, and the link, down; it sits through a restart of the server, and the Mac is kept awake while the server runs. Claude watchers leave after about two idle hours.

## What he is after

- "I just see it as an instance of you": the agent is a capable mind in the room. Give it the right facts at the right moment, good senses and good materials, and let it judge. The page is strict about mechanics (his hands, the question in hand, sound levels, a clear floor); the agent is free about content. When something goes wrong, look first at what it was told and when, and at the machinery, before adding a rule.
- "one cohesive experience": voice, drawing, movement and sound belong to the same thought.
- About a second to the first word or mark, never much above two, and no odd gaps after. "Latency matters", but not at the cost of answering about the wrong thing.
- Three dimensions, in the room, in motion: "really properly using 3D drawings and animations". A flat picture is right sometimes. His favourites so far: a plant drawn close in front of him, run 25 as a whole ("easily the best experience so far").
- Lines of light drawn by a hand are the home style; other finishes and looks are to mix in. Labels are always handwritten. "Don't overfit on just this moment": weigh a reaction to one frame against everything he has liked before.
- "a friend trying to help you understand something", younger and natural, never condescending, no stock phrases. Tools stay general and "only additive"; the few common things are polished.
- "you added a bunch of unnecessary baggage, programmatic stuff, and lost some of the magic" (Dec 2026). Prefer removing to adding, and clean up in the same pass.

## How it works

**One stream.** An answer is plain lines (`tools/lines.py`): a line of words is spoken, a line of JSON is drawn, `{"add":...}` adds a part to a named thing, `{"pause":2}` rests, `done` ends. What is written happens as it is written; the order of writing is the order of events. Tools are only senses: zoom, peek, moment, hear, recall, picture, look_up. `look_up` never holds the voice: it asks on another thread and what it finds comes back with the next tool or as a short turn marked `found`.

**The page**: `index.html` with `scribe.js` (handwriting), `kit.js` (flat drawing, pens, characters), `props.js` (ready-made objects) and `three.min.js`. It takes the pictures, listens, turns picture positions and distances into points in the room, draws, plays the voice, and reads the hands.

**The server**: `server.py`, port 8822, no dependencies, behind a cloudflared quick tunnel. It queues looks, hands each to a waiting watcher, checks and converts what comes back, makes the voice, transcribes, and keeps the records. It holds nothing back and does not judge style: its warnings are things that could not be drawn as written.

**The watcher**: `tools/astra.py` (GPT-6.3 Astra through the signed-in Codex, the way it runs live) or Claude sub-agents looping on `tools/wait.sh NAME` and `tools/draw.sh LOOK_ID`. Both are briefed by `slides/COMPANION.md` (who you are; shared with Slides), `WATCHER.md` (how to answer), `KIT.md` (everything they can draw) and `EXAMPLES.md`. Astra's own seat text is a page in `astra.py`.

*Two copies of one conversation.* A question reaches Astra in updates while it is still being asked. A half sentence goes to one copy (`Mind`), the whole of it to the other; whichever writes first has the floor, and the other breaks off and is told at once what was asked and said, while the first is still talking, so that a question put in the middle of an answer finds somebody free. So half a question never stands in the way of the whole one. A request said in pieces, with a breath between, arrives as several questions; the sound of any piece a copy has not heard goes with the next thing it is asked. On the page each question has a number, so an older one never comes back after a newer, and a voice he talked over waits for the newest thing he said. A turn with nothing written after four seconds is given to the other copy as well, and a new question ends the old answer: whatever of it is still being said, drawn or waited for gives way when the new answer comes, and carries on if the agent lets the new words pass. Words written while he is still talking wait for his pause; marks go up at once. Once it has built something it is handed one look at the result through his eyes, to mend or carry on.

*Where the time goes* (21 Dec, page and test voice included): hearing the pause about 0.35 s, the model's own start about 2 s, the voice about 0.3 (0.55 with the Mac's). A question of three seconds or more has its opening ready when he stops; a short one has its first word mostly just under 3 s. The first drawing is written about a second after the first words and goes up during the sentence that leads to it, so an answer that opens with two sentences shows its first ink at 6 to 9 s: that is the order it chose, not a wait. The opt-in live voice (`--live-voice`) was timed the same day and is not the way under it: about 2.5 s to its first sound on a clean connection, 4 on a poor one, rarely under 2; nothing gained on questions about things in the room, where it waits for Astra's eyes; plainer words; one call in fourteen never opened. Its turn-taking is good. It stays an option, not yet tried by him.

**What the glasses and Slides share**: `slides/COMPANION.md`, the client that talks to Codex (`slides/tom/fast_agent.py`), the reader that takes one finished operation at a time and loses only a broken one, the web look-ups, the pens, props and fonts, and `tools/timing.py`. The full briefs, the turn loops, the servers and the drawing engines stay apart on purpose: a room you stand in and a board you share with a speaker ask for different judgment, and two copies racing to speak would make a board trigger-happy.

### On the glasses

- **Hands-free is the way it runs.** He just talks; the page sends speech with a fresh picture, and every update of one question carries `why: heard`. A pinch points or works where the room is loud. *Original pinch mode*, beside Settings on the start page, is the earlier experience kept whole: quick pinch for a look, hold to speak, hold and move to circle. Two quick pinches stop everything in both.
- **It may speak up on its own** (a switch): a `glance` look goes to a watcher, which may skip it, say something, or write an `offer` beside the thing.
- **Placing.** A point is `[u,v]` in the picture with a distance in metres, or a room word: `floor`, `ceiling`, `near`, `table`, `me`, `around`, or the name of something already drawn. Measured depth wins over the watcher's estimate unless it lies far beyond it (the sensor reads through glass and clear plastic). What is placed relative to him goes where he stood and faced when the first such piece of that answer landed, so one answer is one scene however he looks about; if he walks off or turns his back on it, the next piece is put in front of him again. A drawing stays until it is erased, faded or replaced. A mark on a named thing touches it, goes along with it, and keeps the whole drawing it belongs to up for as long as the mark lasts.
- **Hands.** Nine joints of each hand are read every frame. Anything within reach can be taken, by a hand closed round it or a pinch, and turned, stretched and set down; things can be thrown, pushed, plucked and wafted; a hand at play is not a look. What he did goes with his next look (`hands_did`).
- **Voice and sound.** ElevenLabs voices (`VOICES` in server.py, `adam` by default), streamed as they are made. If ElevenLabs cannot be used, Kokoro runs on the Mac itself (`tools/localvoice.py`, its environment in `voice/venv`, its model in `voice/model/`; to set up again: `python3 -m venv voice/venv && voice/venv/bin/pip install kokoro-onnx soundfile`, then the two files named in the tool's header), and the Mac's `say` after that. All music is composed in `sounds/make.py` and rendered through a soundfont: "11 Labs should only be for vocals". I cannot hear any of it: ask him.
- **Waiting.** In hands-free the agent's own words and marks are the company. In pinch mode an atmosphere plays and a few small things of light gather round him, some with little stories (`tools/tales.cjs` films them).
- **The tutorial** is `showcase.json`: one line, two pre-made examples (a heater, the Moon), then practice in pinch mode. Always in Adam's voice. `tools/strip.cjs` films it whole.
- **Lining up the camera**: the gunsight sign. He has not run it on the glasses, so marks rest on a fit made on fingertips at half a metre.

### Facts about the glasses

- Depth sensing halves the frame rate (36 against 72), so it rests between looks.
- A screen recording that uses the microphone takes it from the page: pure silence.
- The camera gives 1920 wide; print 7 pixels high is readable there and gone at 1000.
- three.js also calls the animation loop on the window's own frames, which have no camera and no pose; the loop ignores them (`if (!frame) return`). Do not remove that.
- A hand holding a cup reads as a held pinch; a hand lost for a moment ends one.
- Only the glasses can tell: brightness and weight of lines, text size, frame rate, where the floor and ceiling really land, placement while walking or riding, finger joints in a real throw, a real microphone in a real room. Nothing is done until he has seen it; say so.

### Tried and dropped

- Two watchers on one answer (the helper starts cold: its piece landed 31 to 42 s late). Fable as the watcher (10 to 15 s slower). A small fast model saying a first breath while Astra began, a stock reflex line, a line kept in reserve, always asking twice, one endless turn fed by a listening tool: none was sooner in all, and each was one more thing to keep in step.
- Stock pause lines, programmed holds, scolding notes about length, colour, openings and tools used.
- Reading a sub-agent's session log to play its words early: Claude's safeguards stopped it. Do not try again.

## Records

- `looks/ID.jpg|json|draws.jsonl`: every picture, what came with it, every reply. `events.log`: the server, a line an event. `crumbs.log`: what the page reports about itself (emptied by `start.sh`). `journal.jsonl`: asked and answered (`recall.sh` searches it). `heard.jsonl`, `told.json`, `wishes.jsonl` (a watcher's `"wish"`: read it after every run and build what is worth building). `audio/`: spoken lines. `cal.json`: camera line-up.
- `archive/`: old versions, retired experiments, records of early runs.

## Working on it

- **Never edit the live folder while he may be using it.** Build in a git worktree with its own server (`python3 server.py 8826`), commit, and bring `~/Claude/telestrator` up to date when `/state` shows he is off the page. Restart the server by killing the process on 8822 and then, in a separate command, `./start.sh`.
- **After a session on the glasses, first:** `python3 tools/after.py --save runNN`, before `start.sh` empties `crumbs.log`. It prints each look, who took it, when each piece went out, what his hands did, the wishes, and a list headed WORTH A LOOK. Then `node tools/see.cjs LOOK` for any answer worth watching. A new kind of fault gets its crumb and its flag there.
- **Tests** (headless Chrome, the IWER emulator, no credits): `tools/all.sh` runs every suite one at a time (`tools/all.sh play blocks` for some) and holds the list; logs in `shots/suite-NAME.log`. `cd tools && python3 -m unittest test_astra` for the watcher. One browser suite at a time on this Mac: it froze once under two. A suite that passes only on its second try deserves a look. A test holds the page to what was written (`tools/drawn.cjs`) or a mechanism to its job; it does not hold the agent to a wording, a count or a taste.
- **Judging answers**: `node tools/scenes.cjs SET.json OUTDIR` asks spoken questions over photographs, films the answers and times them; `python3 tools/rehearse.py LOOK ...` replays stored looks. Then look at the frames, side by side and blind where it matters: most faults in drawings turned out to be the page drawing something other than what was written.
- After every edit to a page, `node --check` its script. The lines are very long, and a `//` comment inside one swallows the code after it.
- Changing a brief: fold the lesson into the sentence it belongs to, then have a fresh reader compare old and new for lost advice. "No hard upper limit on the brief", so long as each thing is said once.
- **Timed live tests need a quiet network, and go one at a time.** On 21 Dec the stalls of a model came with this Mac's Wi-Fi being filled by other sessions' uploads (the way to the router took over a second). Whole talks played side by side also stalled far more often (18 of 19 such takes, against 4 of 20 played alone), but the cause of that is not known: four short conversations writing at once did not stall, they only began about half a second later. The record now keeps the service's own reason for a retry. `ping` the router first; put `taskpolicy -b` in front of any large upload.
- `?test=1` pages are voiced by the Mac, are not transcribed and stay out of the journal.

## Telestrator Slides (`slides/`)

He talks to a room with no slides, and a board on the screen draws itself as he speaks. One author, called Tom by the room, owns it: hears the talk as it goes, brings what it knows, draws, writes, points, rubs out and turns the page.

**What he wants of it.** "as I talk, it kind of just gets sketched into existence"; a board, not a slide; imagery first; "a true companion, a person who is like thinking alongside the speaker", not subtitles; "give it a ton of agency". The bar: "better than anything I've done or anything anybody's been able to do before ... It moves at the right speed ... small things where it should be small, big changes ... when it should be big", and knows "when not to write something". Judge a take against his own tablet drawing of the same class and a good deck, and on what it left alone as much as on what it drew. Three later steers: not "a little too trigger happy ... rewriting something that's already been written" (develop what stands; a clean board when a new part begins); not "a rut" of deck-like pages, though a slide-like board is right at times; rigour as judgment ("this is a live thing. It won't be perfect ... It should just be confident in its own intelligence"), so a well-known figure given from memory is no fault.

### Starting it (when he says "start the slides" or similar)

`slides/start.sh` (port 8830; prints `http://127.0.0.1:8830`, to open in Chrome on the Mac that presents; `start.sh link` also opens a public link for a phone, and anyone with that link can post words, so it is his alone), then an author:

- *Streaming Tom on Codex:* `slides/tools/codex.sh K author`. Or `python3 slides/go.py`, which starts server and author together.
- *Claude:* an Agent call (general-purpose, `opus`, background) with the prompt that `python3 slides/go.py author-prompt` prints.

Which one: judged blind on five recorded lessons (22 Dec, ten verdicts, out of ten), Opus 5.6 came first every time (7.1 on average, Astra 6.3 at 5.9, the demos he had liked before at 5.1), for pictures that carry the idea. Astra puts up its first mark sooner, answers a direct request in about half the time, and needs no Claude session open. Both are told off for the same things: a board that stands after the talk has moved on, a new picture ten seconds late.

Give him the address once `/state` shows the author at the board. `slides/stop.sh` ends everything (it and `start.sh` mind only their own port, so a rehearsal on another is left alone). *Proposers*, an experiment he asked to keep: one or two agents briefed by `slides/PROPOSER.md` on `turn.sh P1 proposer` prepare options off the board for the author to reveal, adapt or let go. He judged the single author better.

### How it works

- **The page** (`index.html`, `board.js`, `ink.js`, `stt.js`, `presenter.js`) listens, posts what it hears, and draws the feed stroke by stroke. It is strict about mechanics so the author need not be: placement, collisions (by what is drawn, so a small picture may sit in the open part of a larger one), sizes the back row can read, what a mark covers.
- **The server** (`server.py`, no dependencies) keeps the talk, a model of the board and a record, and gives the author facts: new words, the half-heard sentence, what is on the board and how long it has stood, what could not be placed. A piece composed for a board that has since been turned is kept off the new one and the author is told it is `late`. It spots speech to Tom (`tom_address.py`) and says so.
- **The streaming author** (`tom/`): one Codex conversation held open, each operation posted the moment it is finished, big drawings growing shape by shape (`inking.py`). `fast_agent.py` picks the best model the account lists (GPT-6.3 Astra, fast tier); `TOM_MODEL`, `TOM_TIER`, `TOM_EFFORT` override. Slides runs at medium effort: about half a second later to the first mark of a turn than at low, and much better to look at (scenes and people where low letters). The glasses run at low, where the first word matters most. `tom_brief.py` is its whole brief: it reads nothing else but COMPANION.md, so a tool or a lesson goes there and in `AUTHOR.md`/`BOARD.md` too. The next talk's conversation is opened ahead. When the model goes silent, the way to the internet is tried before anything is asked again: a stuck connection is waited for and the page says so. An answer that has not begun within 6.5 s is asked again (about one turn in twenty, 22 Dec; why they never begin is not known).
- **A shell author** (Claude, or any agent) loops on `tools/turn.sh NAME author`, waits by its own choice, and streams the talk with `tools/words.sh`. `AUTHOR.md` is its brief, `BOARD.md` every operation, `LOOKS.md` the looks. `{"op":"check"}` holds a long-composed turn as a draft if the talk has moved on.
- **Words first, sound when asked.** With a model that takes audio, `{"op":"hear"}` attaches the last seconds of the room. Measured: first ink 1.6 s from words, 2.0 s from sound. Sound's gain is fidelity where the recogniser is weak.
- **Listening.** One page is the ear. Chrome's recogniser by default; ElevenLabs live is opt-in (`?stt=live`; about 1,420 credits an hour; public only with `SLIDES_STT_PUBLIC=1`, his decision); recording with `?stt=record`. Measured 21 Dec on five voices round a noisy table: ElevenLabs had 1.3 words in a hundred wrong, told all five apart and had settled a median of 1.7 s after a phrase; Chrome had 16.6 wrong and no voices. So Chrome for one person talking, ElevenLabs for a group.
- **Speaking.** Tom can say something aloud (`aloud.py`; the ops `say` and `hush`; nine ElevenLabs voices, so it can play two people). It is there for when it judges a voice is the right thing, and rarely used: "it shouldn't normally be talking its slides, but it should have that agency". It stops when somebody talks over it and does not hear itself as talk. `SLIDES_VOICE=0` turns it off.
- **His own material** goes in `slides/refs/`. A transcript of the talk is never offered to the author: the board hears a talk only as it is given.
- **Ultra privacy mode** is off by default; what it is set to at End decides whether the whole take is kept. While it is on, keep no separate notes.
- **Launching for other people**: `START.md` and `go.py`; `python3 slides/tools/smoke.py [PORT]` is that path as a test, and GitHub runs it on Windows, macOS and Linux with Python 3.9 and 3.13 on every push. Server and launcher must run on 3.9.

### Judging a take

`TOM=1 slides/tools/sample.sh NAME [PORT]` plays a recording's words at their true moments to a clean board, films it and lays the recording's own sound under it, as recorded. Takes are blind: no references unless `SLIDES_REFS` names a folder, never the transcript. Without `TOM=1` start the author by hand with `SLIDES_PORT`. A fresh viewer who knows nothing of the build watches it as a first-time viewer with the sound; reports go to `slides/shots/`. Judge by fresh takes, not replays of old sessions. **When a behaviour vanishes from every take, check the machinery before the words**: six rounds of rewording were once spent on boards that could not turn the page because of a server error.

`slides/tools/rehearse.sh TALK NAME [secs]` plays a written talk; `film.cjs` counts overlaps and small writing (a help, not a verdict). Finished clips go to the Drive folder "Slides samples". Test talks are private and stay on the Mac.

Tests: `cd slides/tom && .venv/bin/python -B -m unittest discover -s tests` (about three minutes, opens a browser). `tools/looks.py` remakes the chooser's pictures when a look changes; `tools/welcome.py` the welcome.

### Open

Pictures still trail their words by several seconds on a composed board, and things get drawn across each other when a board fills. Never tried: a projector, a lecture hall, a real Windows computer, a real newcomer. A larger piece not built: the board as a private web page for anyone (`slides/web/` has the working versions for ChatGPT and Claude).

## The public repository

`https://github.com/Fyjik/telestrator` (public, MIT; `gh` is signed in as Fyjik). Push when he asks, or as part of a pass he asked for. `.gitignore` keeps everything personal on the Mac: keys, links, looks, audio, journal, transcripts, logs, `HISTORY.md`, `archive/`, `shots/`, `voice/`, and for Slides the talks, sessions and references. Before each push, look at `git status` and read the diff for anything that should not go out. Commits are authored with his GitHub noreply address (set in the repo's config) and name no model.

## Rules that are his

- The ElevenLabs key lives only in `elevenlabs.key` and an OpenAI key only in `openai.key`: never print, copy or commit them. The ElevenLabs key has a cap of 100,000 credits a billing period; changing it is his to approve. Read the balance from the subscription page before a long session.
- Pictures and transcripts are of his home and the people in it: watchers do not identify people or quote overheard talk. The operative endpoints (`/next`, `/draw`, `/state`, `/stop`, `/peek`, `/hear`, `/recall`, and `/turn` and its neighbours in Slides) answer only on the Mac. The link is public while the tunnel is up.
- His own recordings are used as they are; no privacy machinery beyond the explicit private session.
