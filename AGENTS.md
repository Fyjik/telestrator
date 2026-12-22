# For any agent picking this up

**For browser-only Slides, a ChatGPT Site or a Claude Artifact, follow [the web setup](slides/web/README.md).**

**If someone has just asked you to set up or start Telestrator Slides for them, read [START.md](START.md) and follow it; that is all you need.** The rest of this page is for an agent that wants to understand, adapt or extend the project.

This file is for an AI agent (Codex, ChatGPT's agent, Claude Code, or anything else that can read files and run shell commands) asked to run, adapt or extend this project. `README.md` says what the project is; `CLAUDE.md` is the working notebook of the session that built it: how the parts fit, how to test, what was tried and dropped.

There are two pieces, built the same way:

| | what the person sees | folder | server | who draws |
|---|---|---|---|---|
| **Telestrator** | drawings and a voice in the real room, through AR glasses | repository root | `server.py`, port 8822 | a **watcher**, or two |
| **Telestrator Slides** | a board on a screen that draws itself while they talk | `slides/` | `slides/server.py`, port 8830 | one **author** (the room calls the board Tom) |

## The one idea to keep

Each piece is a web page, a small Python server with no dependencies, and one or more **operatives**: language-model agents that do the looking, thinking and drawing. An operative is not called through an API. It is an agent session that loops on one shell command:

```
wait for something to answer   ->   think   ->   send words and drawing instructions   ->   wait again
```

So anything that can read a Markdown brief, run a shell command and write JSON can be an operative. Nothing in the servers knows or cares which model is on the other end. The briefs are written as situations and reasons, with very few rules, on purpose: the quality of what appears depends on the operative's judgement, and the page takes care of mechanics (placement, collisions, timing, sound levels).

**One mind, two places.** Both pieces begin from the same short page, `slides/COMPANION.md`: who the operative is, how it listens, what makes a picture worth drawing. They also share the client that talks to Codex (`slides/tom/fast_agent.py`), the reader that takes each drawing the moment it is written, the look-ups, the pens, the ready-made objects and the lettering. A lesson that holds for both goes into the shared part. The two full briefs, the way each decides when to speak or draw, and the two drawing engines stay apart, because a room you stand in and a board you share with a speaker ask for different judgment.

## Being an operative for Telestrator Slides

Start the server (`slides/start.sh`), open `http://127.0.0.1:8830` in Chrome, press start and talk (or play a recording or a written talk: see "Practising without a person"). Then start one operative, the **author**: it owns the board, words and pictures alike.

Read `slides/COMPANION.md` (who you are), `slides/AUTHOR.md` (what a live visual aid is for, and how to work at this board), then `slides/BOARD.md` (every operation) and `slides/LOOKS.md` (the nineteen looks). Then loop:

```bash
echo '[]' | slides/tools/turn.sh NAME author
```

Each call posts your operations (a JSON list on stdin; empty is fine) and comes back at once with what is new: the settled words (`new`), the half-heard sentence (`unfinished`), and the board's facts. Reply by running the same command again with your operations:

```bash
echo '[{"op":"add","kind":"text","id":"q","text":"Why is summer hot?","at":"top","size":"large"}]' | slides/tools/turn.sh NAME author
```

When to look at the talk again is yours: a third argument waits on a condition (`wait 8`, `words 12`, `pause`, `until "second" 60`); any wait comes back within about 12 s once there is new talk, and at once when someone speaks to the board. If your runner can tell you of each line a background command prints, also run `slides/tools/words.sh NAME`: it prints each settled phrase as it is said, and your turns then carry only what it has not given you. If it cannot (Codex cannot), take the words from your turns.

What else is worth knowing early:

- **Two speeds.** `slides/tools/quick.sh NAME highlight "AV node"` (or `ring`, `scribble`, `laser`, `note "TEXT"`, `label "TEXT"`, `icon NAME`, or any ops on stdin) puts a passing thing up at once, without waiting for your turn, and it leaves by itself. The composed board is built in turns, often off the board first (`"hold": "NAME"`, then `{"op":"reveal","id":"NAME"}`). A `cue` armed ahead (`{"op":"cue","when":["AV node"],"on":"heart.av"}`) points the instant the speaker says the words. `{"op":"check"}` first in a long-composed turn holds it as a draft if the talk has moved on, and tells you what was said.
- **Tom.** The room may speak to the board by name. A reply then carries `addressed_to_you` (or `perhaps_to_you` when it only might be for you); answer by doing what was asked, and if a word back suits, `{"op":"reply","text":"..."}` writes it in ink that sinks into the page.
- **The board.** A named part of a drawing is addressed as `"DRAWING.PART"` and can be moved, turned, reworded or erased on its own; the board is a frame on a wider canvas (`{"op":"view","go":"down","by":0.5}`); an `art` can name its materials in plain attributes (`stroke='pencil'`, `fill='water:coral'`, `shade='hatch 45'`). Real pictures come through `slides/tools/picture.sh "QUERY"` (add `0 commons` for all of Wikimedia Commons), which saves a file to look at before showing it. If the speaker left material in `slides/refs/`, the first reply lists it (`references`), each page with its text and picture.
- **Replies** say what the page moved or could not settle (`look_again`), how long this board has stood (`this_board`), what you hold off the board (`held`), and plainly when an operation could not be drawn and why (`warnings`). Stop when a reply contains `"stop": true`. If your list is not valid JSON, `turn.sh` passes it on and the server reads it more forgivingly.

**Proposers, if you want to experiment.** One or two agents briefed by `slides/PROPOSER.md` (loop on `turn.sh NAME proposer`) prepare options off the board beside the author, who reveals, adapts or ignores them. In comparisons on real talks the single author did best, and that is how it runs.

## Being an operative for Telestrator (the glasses)

For GPT-6.3 Astra Fast, run `python3 tools/astra.py --check` first. This asks the signed-in model to call the readiness tool and does not touch the live queue. If Fast is unavailable, offer `--tier default` for Standard. Apply it to both the check and the watcher. The speed applies to the watcher independently of the setup chat.

With the wearer's permission, start the server and tunnel (`./start.sh`). Run `python3 tools/astra.py` in a separate terminal. Wait until `curl -s 127.0.0.1:8822/state` includes Astra in `watchers_waiting`, then give the wearer the link. The list shows idle watchers. Use distinct names (`--name A2`) when mixing watchers. Use `--port` and `TELE_DIR` for a staging server. This watcher stops on server shutdown, Ctrl+C or after about two idle hours. It uses the same brief and drawing kit as Claude. It receives the camera image directly, with the existing speech transcript if available. What it writes is the answer (words are spoken, JSON lines are drawn), and it has tools for closer views, listening, journal recall, web look-ups and reference pictures.

Every watcher can request sight and sound as needed (see **Watch a moment** in `WATCHER.md`). The shell tool writes under `looks/moment-*` and prints local paths. Run from the checkout. On another server set `TELE_DIR` to its directory and `TELE_PORT` to its local port. In a mixed pair either watcher can take an ask. A faster one may take most of them. The `earlier` entries include `by` and `said`. A finite Astra rehearsal (`--limit 3`) prints RELAY at the limit.

With ffmpeg and an audio-capable model, Astra hears live speech directly by default, including questions asked with a pinch. It can act mid-sentence or listen. A likely pause arrives as a cue. The wearer can opt out in Settings. Shell watchers can follow developing words in browsers that support speech recognition. Keep the microphone open for corrections. For classic mode, `--senses` adds the lead-in to a gesture and allows direct audio for a clear pinch when only direct listeners are waiting.

For a shell watcher, open the printed link on the glasses. A watcher reads `WATCHER.md` and `KIT.md` (the kit is long: read it in two halves if your reader truncates files), then loops:

```bash
tools/wait.sh NAME            # waits for speech, a gesture or a new look; prints the look as JSON, with the path of a picture to read
tools/draw.sh LOOK_ID < lines # the answer: a line of words is spoken, a line of JSON is drawn, and a last line "done" ends it
```

A watcher must be able to **look at an image file**; everything else is text.

## Practising without a person

- Slides: start a fresh server for each talk, then `slides/tools/rehearse.sh TALK NAME [seconds]`: it waits for the author, clears the board, plays `slides/talks/TALK.txt` at speaking pace, lower-cased and unpunctuated as speech recognition delivers it, films the board until the talk is stopped (`slides/shots/NAME-sheet-N.png`; `SHOTS=12,40` keeps full frames) and counts overlaps and writing too small for a room. Start it in the background before the author, so that neither waits on the other. Write your own talk into `slides/talks/` (that folder is not in the repository: talks are the speaker's words).
- Slides, with a real recording: `slides/tools/sample.sh NAME [PORT]` plays `voice/samples/NAME.words.json` (each word with its time in the recording) to a clean board at the words' true moments, records the board at 1080p, and lays the recording's audio under it (`voice/samples/out/NAME.mp4`; sync checked to 0.03 s over four minutes). Start the author yourself with `SLIDES_PORT` set to that port. A take is blind by default: no reference material unless `SLIDES_REFS` names a folder, and never the talk's transcript. The recordings are not in the repository. Judge a take by watching it as a first-time viewer with the sound, a frame a second and four a second round every mark and motion, and have someone other than the take's director do it: a build is judged by a fresh take, not by replaying old sessions. `slides/tools/film.cjs` counts the mechanical faults (overlaps, lines through words, labels far from their parts, motion past its asked count, things out of the frame); it does not see lateness or meaning.
- Glasses: `tools/rehearse.py LOOK ...` replays stored looks to a watcher on a staging server; `tools/see.cjs LOOK` films the answer. Stored looks are private pictures and are not in the repository, so you will need to make your own by using the page once (it also runs in an ordinary browser window with a webcam).

## Running the operatives from a command line

The project was built with Claude Code, whose sessions start the operatives as background sub-agents (the prompts are in `CLAUDE.md`, "Booting it up", and from `python3 slides/go.py author-prompt`). Any agent runner works the same way: give it the prompt, let it run shell commands in the folder, and let it reach `127.0.0.1`.

## Things to change when you move it

- The briefs and a few tools contain the absolute path of the machine this was built on (`/Users/hemanthasirvatham/Claude/telestrator`). Replace it with your own.
- Voices need an ElevenLabs key in `elevenlabs.key` (never commit it). Without one the Mac's `say` is used. Slides needs no key: the browser does the listening. Its optional live transcription uses the same ElevenLabs key, or an OpenAI key in `openai.key` (both git-ignored); the server mints a short-lived token per session and never hands out a key.
- `/turn`, `/next`, `/draw`, `/state`, `/stop` and the other operative endpoints answer only to the machine the server runs on. Keep it that way: they are how the board and the room are drawn on. The two endpoints that spend credits (`/stt`, `/sttlive`) are local too unless switched on (`SLIDES_STT_ANYWHERE`, `SLIDES_STT_PUBLIC=1`).
- What is deliberately not in the repository: pictures, recordings, transcripts, talks, reference material, session records, the journal, the keys and the live link.

## Where to read next

- To change how operatives behave: the briefs (`WATCHER.md`, `KIT.md`; `slides/AUTHOR.md`, `slides/BOARD.md`, `slides/LOOKS.md`). Fold a new lesson into the paragraph it belongs to; do not append rules.
- To change what can be drawn: `index.html` and `kit.js`, `props.js` (glasses); `slides/board.js` (the board).
- To see why something is the way it is: `CLAUDE.md`.

## Tested with Codex

GPT-6.3 Astra on its fast tier is the way both pieces run live. For Slides, `slides/tools/codex.sh NAME author` puts it at an existing board, including one with a phone link (`SLIDES_PORT=8831` for a second board). For the glasses, `python3 tools/astra.py`, above. `CODEX=/path/to/codex` names a client outside the usual places, and `CODEX_MODEL` overrides the choice for both, `CODEX_EFFORT` and `CODEX_TIER` for Slides. Pictures and sound handled by a Codex operative go to OpenAI through the signed-in account.

Things to know when you run the shell loops from Codex yourself: the sandbox must have network access, because the tools talk to the server on 127.0.0.1; `slides/tools/see.sh` (a screenshot of the board) starts a browser and does not run inside the default sandbox, so judge the board from the replies (`board`, `free_room`, `look_again`); write powers as `x^2` or `x²`, both are set properly; a look's picture, or a page of the speaker's material, has to be opened with the agent's image viewer before it is used.
