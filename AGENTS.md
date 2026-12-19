# For any agent picking this up

**For browser-only Slides, a ChatGPT Site or a Claude Artifact, follow [the web setup](slides/web/README.md).**

**If someone has just asked you to set up or start Telestrator Slides for them, read [START.md](START.md) and follow it; that is all you need.** The rest of this page is for an agent that wants to understand, adapt or extend the project.

This file is for an AI agent (Codex, ChatGPT's agent, Claude Code, or anything else that can read files and run shell commands) asked to run, adapt or extend this project. `README.md` says what the project is; `CLAUDE.md` is the long working notebook of the Claude Code session that built it, and holds the reasons behind most choices.

There are two pieces, built the same way:

| | what the person sees | folder | server | who draws |
|---|---|---|---|---|
| **Telestrator** | drawings and a voice in the real room, through AR glasses | repository root | `server.py`, port 8822 | one or two **watchers** |
| **Telestrator Slides** | a board on a screen that draws itself while they talk | `slides/` | `slides/server.py`, port 8830 | one **author** (the room calls the board Tom) |

## The one idea to keep

Each piece is a web page, a small Python server with no dependencies, and one or more **operatives**: language-model agents that do the looking, thinking and drawing. An operative is not called through an API. It is an agent session that loops on one shell command:

```
wait for something to answer   ->   think   ->   send drawing instructions as JSON   ->   wait again
```

So anything that can read a Markdown brief, run a shell command and write JSON can be an operative. Nothing in the servers knows or cares which model is on the other end. The briefs are written as situations and reasons, with very few rules, on purpose: the quality of what appears depends on the operative's judgement, and the page takes care of mechanics (placement, collisions, timing, sound levels).

## Being an operative for Telestrator Slides

Start the server (`slides/start.sh`), open `http://127.0.0.1:8830` in Chrome, press start and talk (or play a recording or a written talk: see "Practising without a person"). Then start one operative, the **author**: it owns the board, words and pictures alike.

Read `slides/AUTHOR.md` (what a live visual aid is for, and how to work at this board), then `slides/BOARD.md` (every operation) and `slides/LOOKS.md` (the nineteen looks). Then loop:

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

**Alternatives, kept working.** Two operatives can share the board instead: a fast **scribe** (`slides/SCRIBE.md`, loop on `turn.sh NAME`) that keeps the frame in words, and a careful **artist** (`slides/ARTIST.md`, `turn.sh NAME artist`) that draws the pictures and holds the plan; with two, replies also tell each what the other has drawn and is about to draw, and an erase or move aimed at the other's fresh work is declined unless `"sure": true`. Or one or two **proposers** (`slides/PROPOSER.md`, `turn.sh NAME proposer`) prepare options off the board beside the author, who reveals, adapts or ignores them. In comparisons on real talks the single author did best, and that is how it runs.

## Being an operative for Telestrator (the glasses)

For GPT-6.3 Astra Fast, run `python3 tools/astra.py --check` first. This asks the signed-in model to call the readiness tool and does not touch the live queue. If Fast is unavailable, offer `--tier default` for Standard. Apply it to both the check and the watcher. The speed applies to the watcher independently of the setup chat.

With the wearer's permission, start the server and tunnel (`./start.sh`). Run `python3 tools/astra.py` in a separate terminal. Wait until `curl -s 127.0.0.1:8822/state` includes Astra in `watchers_waiting`, then give the wearer the link. The list shows idle watchers. Use distinct names (`--name A2`) when mixing watchers. Use `--port` and `TELE_DIR` for a staging server. This watcher stops on server shutdown, Ctrl+C or after about two idle hours. It uses the same brief and drawing kit as Claude. It receives the camera image directly, with the existing speech transcript if available. It has tools for drawing, closer views, listening, journal recall and reference pictures.

Every watcher can request sight and sound as needed (see **Watch a moment** in `WATCHER.md`). The shell tool writes under `looks/moment-*` and prints local paths. Run from the checkout. On another server set `TELE_DIR` to its directory and `TELE_PORT` to its local port. In a mixed pair either watcher can take an ask. A faster one may take most of them. The `earlier` entries include `by` and `said`. A finite Astra rehearsal (`--limit 3`) prints RELAY at the limit.

With ffmpeg and an audio-capable model, Astra hears live speech directly by default, including questions asked with a pinch. It can act mid-sentence or listen. A likely pause arrives as a cue. The wearer can opt out in Settings. Shell watchers can follow developing words in browsers that support speech recognition. Keep the microphone open for corrections. For classic mode, `--senses` adds the lead-in to a gesture and allows direct audio for a clear pinch when only direct listeners are waiting.

For a shell watcher, open the printed link on the glasses. A watcher reads `WATCHER.md` and `KIT.md` (the kit is long: read it in two halves if your reader truncates files), then loops:

```bash
tools/wait.sh NAME            # waits for speech, a gesture or a new look; prints the look as JSON, with the path of a picture to read
echo '{...}' | tools/draw.sh LOOK_ID      # the answer: steps of things to draw in the room, each with words to speak
```

A watcher must be able to **look at an image file**; everything else is text.

## Practising without a person

- Slides: start a fresh server for each talk, then `slides/tools/rehearse.sh TALK NAME [seconds]`: it waits for the author, clears the board, plays `slides/talks/TALK.txt` at speaking pace, lower-cased and unpunctuated as speech recognition delivers it, films the board until the talk is stopped (`slides/shots/NAME-sheet-N.png`; `SHOTS=12,40` keeps full frames) and counts overlaps and writing too small for a room. Start it in the background before the author, so that neither waits on the other. Write your own talk into `slides/talks/` (that folder is not in the repository: talks are the speaker's words).
- Slides, with a real recording: `slides/tools/sample.sh NAME [PORT]` plays `voice/samples/NAME.words.json` (each word with its time in the recording) to a clean board at the words' true moments, records the board at 1080p, and lays the recording's audio under it (`voice/samples/out/NAME.mp4`; sync checked to 0.03 s over four minutes). Start the author yourself with `SLIDES_PORT` set to that port. A take is blind by default: no reference material unless `SLIDES_REFS` names a folder, and never the talk's transcript. The recordings are not in the repository. Judge a take by watching it as a first-time viewer with the sound, a frame a second and four a second round every mark and motion, and have someone other than the take's director do it: a build is judged by a fresh take, not by replaying old sessions. `slides/tools/film.cjs` counts the mechanical faults (overlaps, lines through words, labels far from their parts, motion past its asked count, things out of the frame); it does not see lateness or meaning.
- Glasses: `tools/rehearse.py LOOK ...` replays stored looks to a watcher on a staging server; `tools/see.cjs LOOK` films the answer. Stored looks are private pictures and are not in the repository, so you will need to make your own by using the page once (it also runs in an ordinary browser window with a webcam).

## Running the operatives from a command line

The project was built with Claude Code, whose sessions start the operatives as background sub-agents (the exact prompts are in `CLAUDE.md`, "Booting it up" and "Starting it"). Any agent runner works the same way: give it the prompt, let it run shell commands in the folder, and let it reach `127.0.0.1`. See "Tested with Codex" at the end of this file for a command that has been tried.

## Things to change when you move it

- The briefs and a few tools contain the absolute path of the machine this was built on (`/Users/hemanthasirvatham/Claude/telestrator`). Replace it with your own.
- Voices need an ElevenLabs key in `elevenlabs.key` (never commit it). Without one the Mac's `say` is used. Slides needs no key: the browser does the listening. Its optional live transcription uses the same ElevenLabs key, or an OpenAI key in `openai.key` (both git-ignored); the server mints a short-lived token per session and never hands out a key.
- `/turn`, `/next`, `/draw`, `/state`, `/stop` and the other operative endpoints answer only to the machine the server runs on. Keep it that way: they are how the board and the room are drawn on. The two endpoints that spend credits (`/stt`, `/sttlive`) are local too unless switched on (`SLIDES_STT_ANYWHERE`, `SLIDES_STT_PUBLIC=1`).
- What is deliberately not in the repository: pictures, recordings, transcripts, talks, reference material, session records, the journal, the keys and the live link.

## Where to read next

- To change how operatives behave: the briefs (`WATCHER.md`, `KIT.md`; `slides/AUTHOR.md`, `slides/BOARD.md`, `slides/LOOKS.md`, and for the alternatives `slides/SCRIBE.md`, `slides/ARTIST.md`, `slides/PROPOSER.md`). Fold a new lesson into the paragraph it belongs to; do not append rules.
- To change what can be drawn: `index.html` and `kit.js`, `props.js` (glasses); `slides/board.js` (the board).
- To see why something is the way it is: `CLAUDE.md`.

## Tested with Codex

8 Dec 2026, on a Mac, with the Codex CLI at low reasoning effort (the runs below were with the two-hand set-up; since 9 Dec a Codex author is `slides/tools/codex.sh NAME author`, kept up live with `CODEX_MODEL=gpt-6.2-sol CODEX_EFFORT=medium`, and `CODEX_TIER=ultrafast` cuts its turns to a few seconds). Two helper scripts put a Codex agent in an operative's seat with one command. They use `codex` from the PATH, or else the copy inside the Codex app (`/Applications/Codex.app/Contents/Resources/codex-cli/bin/codex`); `CODEX=/path/to/codex` overrides both, `CODEX_MODEL` and `CODEX_EFFORT` choose the model and effort, and each script stops with a plain message if the tool or the server is missing:

```
slides/tools/codex.sh CK author     # streaming Tom on an existing board, including a phone link (SLIDES_PORT=8831 for a second board)
slides/tools/codex.sh CS            # or the two hands: the scribe,
slides/tools/codex.sh CA artist     # and the artist, in another terminal
tools/codex-watcher.sh CW           # a watcher for the glasses (TELE_PORT, TELE_DIR for the staging copy)
```

For the glasses with Codex, use a Mac with Cloudflare’s `cloudflared` installed and Codex signed in. Run `./start.sh` to start the server and its public tunnel. Launch the watcher below in the background. For two watchers give each a different name. Give the wearer the link once `curl -s 127.0.0.1:8822/state` shows `watcher_waiting` above 0.

```
CODEX_MODEL=gpt-6.3-astra CODEX_TIER=priority tools/codex-watcher.sh CW
```

Claude and Codex watchers can wait together. Each look goes to one watcher. The field `earlier` carries the conversation forward. The shell watcher leaves by itself after twelve looks or two idle hours (its report then starts with RELAY). Start another under a new name. `./stop.sh` ends everything. Pictures handled by a Codex watcher go to OpenAI through the signed-in Codex account.

What happened in three runs, each with a written talk or stored looks replayed at real pace (the first three were before the changes of 8 Dec afternoon):

- **Scribe alone** (a three-minute lesson on completing the square): 41 turns, median 3.5 s a turn, 30 operations, a clean and correct board with no overlaps. About 63,000 tokens.
- **Scribe and artist together** (a three-minute talk on the nerve impulse): the scribe took 51 turns at a median of 2.1 s, the artist 12 turns at 5.3 s; between them a labelled voltage trace, an animated axon with channels and a travelling impulse, and two spike trains. About 47,000 and 59,000 tokens. One pair of the scribe's own labels sat on each other; nothing else did.
- **Scribe and artist on the fixed code** (8 Dec afternoon, a short test talk): both finished cleanly, medians 1.65 s for the scribe and 4.65 s for the artist, about 102,000 tokens together. Both used the newer tools without being told (the artist announced a drawing with its place and labels, the scribe marked the artist's named parts, parts were redrawn in place). The board was correct but thin: the talk's central trace was erased after a clash and never came back.
- **Watcher** (two stored looks, each a photograph with a spoken question): first words went out 6.9 s and 4.9 s after the look, the rest by 19 s, three things drawn for each, no warnings from `draw.sh`. About 84,000 tokens, most of it reading the kit.
- **Watcher on GPT-6.3 Astra, priority tier** (12 Dec, three stored looks from a walk, each a photograph with a spoken question): first words 4, 5 and 5 s after the look, a second piece at 8 to 11 s, the last by 16 s; a pipe traced and water sent down it, a twig model held close to ask about its leaves, a car built part by part in the empty spot it was asked for. No warnings. About 70,000 tokens. Not yet tried on the glasses.

Things a Codex operative should know: the sandbox must have network access (the scripts switch it on), because the tools talk to the server on 127.0.0.1; `slides/tools/see.sh` (a screenshot of the board) starts a browser and does not run inside the default sandbox, so a Codex author or artist is told to skip it and judge the board from the replies (`board`, `free_room`, `look_again`), which carry everything a hand needs; write powers as `x^2` or `x²`, both are set properly; a look's picture, or a page of the speaker's material, has to be opened with the agent's image viewer before it is used.
