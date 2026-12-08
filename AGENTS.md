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

Stop when a reply contains `"stop": true`.

**The artist** (slower and more careful: free-hand drawings, accurate diagrams, real figures and photographs, the look and composition of the whole board). Read `slides/ARTIST.md` and the same three files, then loop on `slides/tools/turn.sh NAME artist` in the same way. It can look at its own board (`slides/tools/see.sh NAME` saves a picture and prints its path) and fetch a real photograph (`slides/tools/picture.sh`).

The server does not restrict operations by role, so a single operative can run a short talk alone as the scribe, using every operation in `BOARD.md`; two are better because the fast one keeps up with the voice while the careful one draws.

## Being an operative for Telestrator (the glasses)

Start the server and tunnel (`./start.sh`), open the printed link on the glasses. A watcher reads `WATCHER.md` and `KIT.md` (the kit is long: read it in two halves if your reader truncates files), then loops:

```bash
tools/wait.sh NAME            # blocks until the wearer pinches; prints the look as JSON, with the path of a picture to read
echo '{...}' | tools/draw.sh LOOK_ID      # the answer: steps of things to draw in the room, each with words to speak
```

A watcher must be able to **look at an image file**; everything else is text.

## Practising without a person

- Slides: `slides/tools/rehearse.sh TALK NAME [seconds]` plays `slides/talks/TALK.txt` to the board at speaking pace, lower-cased and unpunctuated as speech recognition delivers it, films the board (`slides/shots/NAME-sheet-N.png`) and counts overlaps. Write your own talk into `slides/talks/` (that folder is not in the repository: talks are the speaker's words).
- Glasses: `tools/rehearse.py LOOK ...` replays stored looks to a watcher on a staging server; `tools/see.cjs LOOK` films the answer. Stored looks are private pictures and are not in the repository, so you will need to make your own by using the page once (it also runs in an ordinary browser window with a webcam).

## Running the operatives from a command line

The project was built with Claude Code, whose sessions start the operatives as background sub-agents (the exact prompts are in `CLAUDE.md`, "Booting it up" and "Starting it"). Any agent runner works the same way: give it the prompt, let it run shell commands in the folder, and let it reach `127.0.0.1`. See "Tested with Codex" at the end of this file for a command that has been tried.

## Things to change when you move it

- The briefs and a few tools contain the absolute path of the machine this was built on (`/Users/hemanthasirvatham/Claude/telestrator`). Replace it with your own.
- Voices need an ElevenLabs key in `elevenlabs.key` (never commit it). Without one the Mac's `say` is used. Slides needs no key: the browser does the listening.
- `/turn`, `/next`, `/draw`, `/state`, `/stop` and the other operative endpoints answer only to the machine the server runs on. Keep it that way: they are how the board and the room are drawn on.
- What is deliberately not in the repository: pictures, recordings, transcripts, talks, session records, the journal, the key and the live link.

## Where to read next

- To change how operatives behave: the briefs (`WATCHER.md`, `KIT.md`; `slides/SCRIBE.md`, `slides/ARTIST.md`, `slides/BOARD.md`, `slides/LOOKS.md`). Fold a new lesson into the paragraph it belongs to; do not append rules.
- To change what can be drawn: `index.html` and `kit.js`, `props.js` (glasses); `slides/board.js` (the board).
- To see why something is the way it is: `CLAUDE.md`.

## Tested with Codex

8 Dec 2026, on a Mac, with the Codex CLI at low reasoning effort. Two helper scripts put a Codex agent in an operative's seat with one command (set `CODEX=/path/to/codex` if it is not on the PATH):

```
slides/tools/codex.sh CS            # the Slides scribe        (SLIDES_PORT=8831 for a second board)
slides/tools/codex.sh CA artist     # the Slides artist, in another terminal
tools/codex-watcher.sh CW           # a watcher for the glasses (TELE_PORT, TELE_DIR for the staging copy)
```

What happened in three runs, each with a written talk or stored looks replayed at real pace:

- **Scribe alone** (a three-minute lesson on completing the square): 41 turns, median 3.5 s a turn, 30 operations, a clean and correct board with no overlaps. About 63,000 tokens.
- **Scribe and artist together** (a three-minute talk on the nerve impulse): the scribe took 51 turns at a median of 2.1 s, the artist 12 turns at 5.3 s; between them a labelled voltage trace, an animated axon with channels and a travelling impulse, and two spike trains. About 47,000 and 59,000 tokens. One pair of the scribe's own labels sat on each other; nothing else did.
- **Watcher** (two stored looks, each a photograph with a spoken question): first words went out 6.9 s and 4.9 s after the look, the rest by 19 s, three things drawn for each, no warnings from `draw.sh`. About 84,000 tokens, most of it reading the kit.

Things a Codex operative should know: the sandbox must have network access (the scripts switch it on), because the tools talk to the server on 127.0.0.1; `slides/tools/see.sh` (a screenshot of the board) starts a browser and does not run inside the default sandbox, so the artist works without it unless you run with a looser sandbox; write powers as `x^2` or `x²`, both are set properly; a look's picture has to be opened with the agent's image viewer before answering.
