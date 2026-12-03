# Telestrator

Claude watches through Hemanth's AR glasses (XReal Aura, Android XR, Chrome, WebXR) and, when he pinches, draws on the real room in three dimensions and explains aloud. Started 1 Dec 2026. His brief, taste and verdicts are in the memory note `live-telestrator-glasses`; the full history of runs and passes, with his words, is in `HISTORY.md` (read the last few sections before changing anything he has commented on).

## Booting it up (when he says "boot up the telestrator" or similar)

Do all of this in ONE message, side by side, and nothing else first:

1. Bash: `/Users/hemanthasirvatham/Claude/telestrator/start.sh` (about 4 s; prints the link, also in `link.txt`; it leaves a running tunnel alone, so the link survives restarts of the server).
2. and 3. Two Agent calls (general-purpose, model `opus`, in the background), named with the next two unused letters, each with this prompt:

   > Your NAME is A. First, in ONE message, Read both /Users/hemanthasirvatham/Claude/telestrator/WATCHER.md and /Users/hemanthasirvatham/Claude/telestrator/KIT.md. Then do exactly what WATCHER.md says, starting the loop at once. This is the live run: Hemanth is about to put his glasses on, and the pictures will be of his real surroundings. Another Claude is watching alongside you and takes some of the looks; each look goes to only one of you, and the `earlier` field tells you what the other said. Run the wait command in the foreground with a Bash timeout of 600000. Stop when the file's Ending section says to. In your final report (two lines; start with RELAY if you stopped after twelve looks) say how many looks you answered, any warnings draw.sh printed, and anything that looked odd in the pictures.

4. Bash in the background: `tools/doorbell.sh`. It ends with `RING: ...` when the glasses want a watcher and none is there: start two fresh watchers and run it again. It ends with `SERVER STOPPED` when the server goes: run it again after the next start.

Then give him the link in one line. While it runs: a watcher whose report starts with RELAY needs a replacement; watchers also leave by themselves after about two idle hours. `./stop.sh` shuts everything (and the link) down. `curl -s 127.0.0.1:8822/state` shows `watcher_waiting` and `page_seen_s_ago`.

Watchers stay on Opus: a test on four of his own looks (3 Dec) found Sonnet 3.5 s faster but thinner and wrong about the subject once in four; hurrying Opus halved the wait and had the same fault.

## How it works

- **`index.html`** (with `scribe.js`, `kit.js`, `three.min.js`) is the page on the glasses. A pinch takes a picture with the head's pose and posts it to `/look`. The page polls `/feed` for answers, turns picture positions and a distance into points in the room (depth sensing where granted), draws them and plays the voice.
- **`server.py`** (port 8822, behind a cloudflared quick tunnel) queues looks, hands them to watchers, checks and converts their answers, makes the voice (ElevenLabs `eleven_v4_turbo`, five voices in `VOICES`; the Mac's `say` for test looks and as fallback), transcribes sound (ElevenLabs `scribe_v1`), and keeps the records.
- **Watchers** are Claude sub-agents looping on `tools/wait.sh NAME` and `tools/draw.sh LOOK_ID`, briefed by `WATCHER.md` (how to answer) and `KIT.md` (everything they can draw). They can also `peek.sh` (a picture now or up to a minute ago), `hear.sh` (transcribe sound still on the glasses) and `recall.sh` (search the journal).
- **Gestures.** Quick pinch: a look. Hold: speak a question. Hold and move: draw a mark (circle to ask). Two quick pinches: stop everything. A pinch while an answer is under way waits its turn (`behind`); the watcher may skip it, queue it or let it cut in (`now`).
- **The seam between parts.** A watcher may send a long answer in two replies. If the first is too thin to last until the second arrives (under about eleven seconds of speech), the server keeps it back for up to five seconds (`kept_back`, `release`, `SEAM_GAP`, `SEAM_HOLD`) and tells the watcher; it goes out the moment the rest arrives. His steer: no pause after the first line, "even if it means adding a bit of latency before the first line". The length nudge (`LENGTHS`) suggests nothing under three beats: he found the short answers too short.
- **Unasked remarks** (on by default): when he has settled on something new and nothing is going on, a `glance` look goes to a watcher, who mostly stays silent.
- **Sound.** The microphone is recorded in ten-second pieces on the glasses. Round a pinch the relevant pieces go with the look. While the glasses are in use (a pinch within 90 s or an answer under way) every piece with speech is sent and transcribed as it happens (`/talk`). Otherwise nothing leaves the glasses.
- **Waiting.** While it thinks, wakes Claude, or has lost the connection, the page writes short notes in a hand-drawn script with doodles (`scribe.js`, `penNote`, `tickThink`).
- **Onboarding.** The start page's main button begins the tutorial. If Claude is still waking it waits under the waking notes; then an opening ("telestrator"), a real short example on whatever he is facing (an `intro` look, no pinch needed), and practice of the three gestures, which only moves on when each is done right: a quick pinch and then the hand down (after a good tap it waits for the hand to drop rather than asking again), hold and speak ("a little louder" when the voice is faint), and a ring drawn round an apple that hangs there.
- **Depth.** Depth sensing halves the frame rate on the Aura while it runs (36 against 72), so it rests between looks: a pinch wakes it, and so does an unasked look about a second before it is taken. Nothing else may keep it on.

## Records (never trimmed unless noted)

- `looks/ID.jpg|json|draws.jsonl|cloud.json`: every picture, what came with it, every reply. `looks/w-*.jpg` are copies handed to watchers; the server sweeps old ones at start.
- `events.log`: one line per event on the server. `crumbs.log`: what the page reports about itself (emptied by `start.sh`: copy it first if a run matters). `access.log`: requests through the tunnel.
- `journal.jsonl`: everything asked and answered, one line per reply (`recall.sh` searches it). `heard.jsonl`: talk written down while in use. `told.json`: how the last 80 answers began, with pen and tools (the short memory handed with each look).
- `audio/`: every spoken line. `cal.json`: camera line-up and measured camera delay.
- `archive/`: old versions of every file, old screenshots, retired tools, the first-day camera test page.

## Working on it

- **Never edit the live files while he may be using it.** Work in `stage/` (a copy of the page, server and brief with its own `looks/`), run its server with `cd stage && python3 server.py 8824`, test, then copy `stage/index.html`, `scribe.js`, `server.py`, `WATCHER.md`, `KIT.md` over the live ones when `/state` shows he is off the page. Stop the old watchers first (`curl 127.0.0.1:8822/stop`, once each) if the brief changed; restart the server by killing the process on port 8822 and then, in a separate command, running `./start.sh`.
- **Tests** (headless Chrome, the IWER WebXR emulator; none uses credits): `TELE_DIR=$PWD/stage PORT=8824 node tools/NAME.cjs` for `unasked notes xr pinches handswap second lineup tutorial depth lag wake opening`, one at a time, and `TELE_DIR=$PWD/stage TELE_PORT=8824 python3 tools/seam.py` for the seam hold. `depth` can fail its "measured distance" check when run straight after another suite (a leftover look); run it again alone. `wake` and `opening` may wait two minutes for an earlier stand-in watcher to count as gone. The window tests do not cover the glasses' path: anything that takes a picture or reads hands needs a check in `xr` or `opening` too (the tutorial's example look failed on the glasses for a whole run while the window test passed). `tools/rehearse.py LOOK[:words] ...` (with `TELE_PORT`) replays stored pictures to a watcher, for trying a change to the brief.
- **After every edit to the page**: extract the last `<script>` block and run `node --check` on it. The lines are very long, and a `//` comment added inside one swallows the code after it; that has caused five bugs. Use `/* */` inside lines.
- In the glasses three.js also calls the animation loop on the window's own frames, which have no camera and no pose; the loop ignores them (`if (!frame) return`). Do not remove that.
- A test server on another port cannot ring the doorbell. `?test=1` pages are voiced by the Mac, are not transcribed, stay out of the journal and keep unasked remarks off unless `?glance=1`.
- Things only the glasses can tell: brightness and weight of the lines, text size, frame rate (the `frames` crumb every 20 s), whether hands are tracked when it matters. Nothing is "done" until he has seen it; say so.

## The public repository

`https://github.com/Fyjik/telestrator` (public, MIT, created 3 Dec 2026 at his request; `gh` is installed and signed in as Fyjik). This folder is the working copy: `git add -A && git commit && git push` after a change has been deployed and he asks, or as part of a pass he asked for. `.gitignore` keeps everything personal on the Mac: the ElevenLabs key, the live link, `looks/`, `audio/`, the journal and transcripts, logs, `HISTORY.md` (he chose to keep it private), `stage/`, `archive/`, `shots/`, `test/`. Before each push, look at `git status` for anything new that should not go out. Commits are authored with his GitHub noreply address (set in this repo's config), and name no model.

## Rules that are his

- Privacy and credits: the ElevenLabs key lives only in `elevenlabs.key` (never print or commit it; it is limited to speech and transcription). Pictures and transcripts are of his home and the people in it; watchers do not identify people or quote overheard talk. `/next`, `/draw`, `/state`, `/stop`, `/peek`, `/hear`, `/recall` answer only on the Mac. The link is public while the tunnel is up.
- Taste: everything drawn is a line of light; hand-lettered words, never boxes; the joined-up script for short flourishes; nudges to the watchers, not prohibitions; keep it elegant and do not over-engineer; latency matters, but not at the cost of answering about the wrong thing.
