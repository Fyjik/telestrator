# For any agent picking this up

This file is for an AI agent (Codex, ChatGPT's agent, Claude Code, or anything else that can read files and run shell commands) asked to run, adapt or extend this project. `README.md` says what the project is; `CLAUDE.md` is the long working notebook of the Claude Code session that built it, and holds the reasons behind most choices.

There are two pieces, built the same way:

| | what the person sees | folder | server | who draws |
|---|---|---|---|---|
| **Telestrator** | drawings and a voice in the real room, through AR glasses | repository root | `server.py`, port 8822 | one or two **watchers** |
| **Telestrator Slides** | a board on a screen that draws itself while they talk | `slides/` | `slides/server.py`, port 8830 | a **scribe** and an **artist** |

## The one idea to keep

Each piece is a web page, a small Python server with no dependencies, and one or more **operatives**: language-model agents that do the looking, thinking and drawing. An operative is not called through an API. It is an agent session that loops on one shell command:

```
wait for something to answer   ->   think   ->   send drawing instructions as JSON   ->   wait again
```

So anything that can read a Markdown brief, run a shell command and write JSON can be an operative. Nothing in the servers knows or cares which model is on the other end. The briefs are written as situations and reasons, with very few rules, on purpose: the quality of what appears depends on the operative's judgement, and the page takes care of mechanics (placement, collisions, timing, sound levels).

## Being an operative for Telestrator Slides

Start the server (`slides/start.sh`), open `http://127.0.0.1:8830` in Chrome, press start and talk (or play a written talk: `slides/tools/rehearse.sh`, see below). Then start two operatives.

**The scribe** (fast: it should answer in about two seconds a turn). Read `slides/SCRIBE.md`, `slides/BOARD.md` and `slides/LOOKS.md`, then loop:

```bash
echo '[]' | slides/tools/turn.sh NAME
```

The command waits until the speaker has said something new, then prints JSON: the new words, what is on the board, what the page can see is wrong. Reply by running the same command again with your operations on stdin:

```bash
echo '[{"op":"add","kind":"text","id":"t1","text":"longitude is time","at":"centre","size":"large"}]' | slides/tools/turn.sh NAME
```

Stop when a reply contains `"stop": true`. Besides the words, a reply may carry thoughts to weigh: what the other agent has just drawn (`drawn_by_others`, compact: a drawing's named parts and labels, not its SVG), what it is about to draw and the room it is keeping (`the_artist_is_drawing` or `the_scribe_is_drawing`, `the_scribe_has_begun`), what of yours has stood longest (`yours_standing_longest`) and a heading the talk has left behind (`the_heading_has_stood`), where the view is on the canvas (`view`), free room, overlaps the page can see (`look_again`), and, before anyone speaks, `no_talk_yet`; the words already inside the other operative's pictures (`the_other_hands_pictures_say`), that the artist is still composing (`the_artist_is_composing`), a tucked thing the talk has just named again with the op that brings it back (`the_talk_names_something_on_the_shelf`), too many loose lines (`many_loose_lines`), a silent room (`the_room_is_quiet`), one of your own motions that has run a while (`still_moving`; `{"op":"calm","id":...}` stills it), a board still empty after the speaker has talked a while (`the_board_is_still_empty`), and the region in view (`in_view`). A `view` sent within 8 s of the other operative's view or slide, or straight back within 15 s, is held with a note unless `"sure": true`. Warnings say plainly when an operation could not be drawn and why. An erase, tuck or move aimed at what the other operative put up in the last half minute, or at the picture it has leading the board, is declined with a note; add `"sure": true` when you mean it. If your list is not valid JSON (a stray quotation mark or newline inside a text), `turn.sh` passes it on and the server reads it more forgivingly, saying where it broke if it still cannot.

**The artist** (slower and more careful: free-hand drawings, accurate diagrams, real figures and photographs, the look and composition of the whole board). Read `slides/ARTIST.md` and the same three files, then loop on `slides/tools/turn.sh NAME artist` in the same way. It can look at its own board (`slides/tools/see.sh NAME` saves a picture and prints its path) and fetch a real photograph (`slides/tools/picture.sh`). Before a big drawing it can say what is coming and where (`{"op":"next","what":...,"at":"right","w":70,"labels":[...]}`): the board keeps that room clear for about forty seconds and the scribe is told.

**Or one author** (`slides/AUTHOR.md`, which says what it is to teach at a board; read it, then `BOARD.md` and `LOOKS.md`, and loop on `slides/tools/turn.sh NAME author`): one operative owns words and pictures alike, is given everything either hand would get, and is told nothing about another hand. In comparisons on two talks it made the better board, at the cost of a little latency. Whoever draws can keep a running plan with `{"op":"plan","text":...}`; it comes back at the top of every reply as `the_plan`.

The server does not restrict operations by role, so a single operative can run a short talk alone as the scribe, using every operation in `BOARD.md`; two are better because the fast one keeps up with the voice while the careful one draws. Five things in `BOARD.md` are worth knowing early: a named part of a drawing (any element or group with an id, words or not) is addressed as `"DRAWING.PART"` and can be moved, turned, reworded or erased on its own; `{"op":"shed","older":60}` rubs out your own writing that has stood a minute; the board is a frame on a wider canvas, and `{"op":"view","go":"down","by":0.5}` glides it to fresh room (`"to":"home"` back, `"to":"all"` to see every region); and if the speaker left material in `slides/refs/`, the first reply lists it (`references`), each page with its text and the path of its picture, and `turn.sh NAME ROLE refs` lists it again; and an `art` can name its materials in plain attributes (`stroke='pencil'`, `fill='water:coral'`, `shade='hatch 45'`, `<paint on='body' .../>` in a later layer), be laid `"on"` a photograph in its pixel coordinates, and carry `<part name='orient'/>`, a key to what is shown, from where and which way is up (`slides/tools/look.sh` enlarges a region of a picture so you can read it first).

## Being an operative for Telestrator (the glasses)

Start the server and tunnel (`./start.sh`), open the printed link on the glasses. A watcher reads `WATCHER.md` and `KIT.md` (the kit is long: read it in two halves if your reader truncates files), then loops:

```bash
tools/wait.sh NAME            # blocks until the wearer pinches; prints the look as JSON, with the path of a picture to read
echo '{...}' | tools/draw.sh LOOK_ID      # the answer: steps of things to draw in the room, each with words to speak
```

A watcher must be able to **look at an image file**; everything else is text.

## Practising without a person

- Slides: start a fresh server for each talk, then `slides/tools/rehearse.sh TALK NAME [seconds]`: it waits for both operatives, clears the board, plays `slides/talks/TALK.txt` at speaking pace, lower-cased and unpunctuated as speech recognition delivers it, films the board until the talk is stopped (`slides/shots/NAME-sheet-N.png`; `SHOTS=12,40` keeps full frames) and counts overlaps and writing too small for a room. Start it in the background before the operatives, so that neither waits on the other. Write your own talk into `slides/talks/` (that folder is not in the repository: talks are the speaker's words).
- Slides, with a real recording: `slides/tools/sample.sh NAME [PORT]` plays `voice/samples/NAME.words.json` (each word with its time in the recording) to a clean board at the words' true moments, records the board at 1080p, and lays the recording's audio under it (`voice/samples/out/NAME.mp4`; sync checked to 0.03 s over four minutes). Start the two operatives yourself with `SLIDES_PORT` set to that port. The recordings are not in the repository. Judge a take by watching it as a first-time viewer with the sound, a frame a second and four a second round every mark and motion, and have someone other than the take's director do it: a build is judged by a fresh take, not by replaying old sessions. `slides/tools/film.cjs` counts the mechanical faults (overlaps, lines through words, labels far from their parts, motion past its asked count, things out of the frame); it does not see lateness or meaning.
- Glasses: `tools/rehearse.py LOOK ...` replays stored looks to a watcher on a staging server; `tools/see.cjs LOOK` films the answer. Stored looks are private pictures and are not in the repository, so you will need to make your own by using the page once (it also runs in an ordinary browser window with a webcam).

## Running the operatives from a command line

The project was built with Claude Code, whose sessions start the operatives as background sub-agents (the exact prompts are in `CLAUDE.md`, "Booting it up" and "Starting it"). Any agent runner works the same way: give it the prompt, let it run shell commands in the folder, and let it reach `127.0.0.1`. See "Tested with Codex" at the end of this file for a command that has been tried.

## Things to change when you move it

- The briefs and a few tools contain the absolute path of the machine this was built on (`/Users/hemanthasirvatham/Claude/telestrator`). Replace it with your own.
- Voices need an ElevenLabs key in `elevenlabs.key` (never commit it). Without one the Mac's `say` is used. Slides needs no key: the browser does the listening. Its optional live transcription uses the same ElevenLabs key, or an OpenAI key in `openai.key` (both git-ignored); the server mints a short-lived token per session and never hands out a key.
- `/turn`, `/next`, `/draw`, `/state`, `/stop` and the other operative endpoints answer only to the machine the server runs on. Keep it that way: they are how the board and the room are drawn on. The two endpoints that spend credits (`/stt`, `/sttlive`) are local too unless switched on (`SLIDES_STT_ANYWHERE`, `SLIDES_STT_PUBLIC=1`).
- What is deliberately not in the repository: pictures, recordings, transcripts, talks, reference material, session records, the journal, the keys and the live link.

## Where to read next

- To change how operatives behave: the briefs (`WATCHER.md`, `KIT.md`; `slides/SCRIBE.md`, `slides/ARTIST.md`, `slides/BOARD.md`, `slides/LOOKS.md`). Fold a new lesson into the paragraph it belongs to; do not append rules.
- To change what can be drawn: `index.html` and `kit.js`, `props.js` (glasses); `slides/board.js` (the board).
- To see why something is the way it is: `CLAUDE.md`.

## Tested with Codex

8 Dec 2026, on a Mac, with the Codex CLI at low reasoning effort. Two helper scripts put a Codex agent in an operative's seat with one command. They use `codex` from the PATH, or else the copy inside the Codex app (`/Applications/Codex.app/Contents/Resources/codex-cli/bin/codex`); `CODEX=/path/to/codex` overrides both, `CODEX_MODEL` and `CODEX_EFFORT` choose the model and effort, and each script stops with a plain message if the tool or the server is missing:

```
slides/tools/codex.sh CS            # the Slides scribe        (SLIDES_PORT=8831 for a second board)
slides/tools/codex.sh CA artist     # the Slides artist, in another terminal
tools/codex-watcher.sh CW           # a watcher for the glasses (TELE_PORT, TELE_DIR for the staging copy)
```

What happened in three runs, each with a written talk or stored looks replayed at real pace (the first three were before the changes of 8 Dec afternoon):

- **Scribe alone** (a three-minute lesson on completing the square): 41 turns, median 3.5 s a turn, 30 operations, a clean and correct board with no overlaps. About 63,000 tokens.
- **Scribe and artist together** (a three-minute talk on the nerve impulse): the scribe took 51 turns at a median of 2.1 s, the artist 12 turns at 5.3 s; between them a labelled voltage trace, an animated axon with channels and a travelling impulse, and two spike trains. About 47,000 and 59,000 tokens. One pair of the scribe's own labels sat on each other; nothing else did.
- **Scribe and artist on the fixed code** (8 Dec afternoon, a short test talk): both finished cleanly, medians 1.65 s for the scribe and 4.65 s for the artist, about 102,000 tokens together. Both used the newer tools without being told (the artist announced a drawing with its place and labels, the scribe marked the artist's named parts, parts were redrawn in place). The board was correct but thin: the talk's central trace was erased after a clash and never came back.
- **Watcher** (two stored looks, each a photograph with a spoken question): first words went out 6.9 s and 4.9 s after the look, the rest by 19 s, three things drawn for each, no warnings from `draw.sh`. About 84,000 tokens, most of it reading the kit.

Things a Codex operative should know: the sandbox must have network access (the scripts switch it on), because the tools talk to the server on 127.0.0.1; `slides/tools/see.sh` (a screenshot of the board) starts a browser and does not run inside the default sandbox, so a Codex artist is told to skip it and judge the board from the replies (`board`, `free_room`, `look_again`), which carry everything a hand needs; write powers as `x^2` or `x²`, both are set properly; a look's picture, or a page of the speaker's material, has to be opened with the agent's image viewer before it is used.
