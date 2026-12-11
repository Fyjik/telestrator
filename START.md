# Start here: Telestrator Slides on your own computer

Telestrator Slides is a board that draws itself while you talk. You speak with no slides prepared, and an AI author that listens along sketches, writes and animates on the screen behind you. This page gets it running on a new computer. A person can follow it, but it is written so that your AI assistant can do all of it for you.

## If you are the person

You need two things you probably already have:

- **An AI assistant that can work on your computer**, signed in: the Claude desktop app (its Code tab) or the Codex app from ChatGPT. The board's author runs on your own plan.
- **Google Chrome**, which does the listening.

Open your assistant and say:

> Set up Telestrator Slides from https://github.com/Fyjik/telestrator and start a board for me.

It will ask your permission for a few steps as it goes. When Chrome opens, click **start**, allow the microphone, and talk. After that first time, starting is one sentence, "start Telestrator", or with Codex a double-click on the Telestrator icon it leaves on your Desktop.

While you present: **open projector** gives a clean window to share on a call or drag to the big screen; say "Tom, ..." to ask the board for something; press **S** for sound and status. `README.md`, "Presenting with it", has the rest.

## If you are the assistant

Someone has asked you to set this up or start it. Everything is one script, `slides/go.py`, which needs only Python 3.9 or later and nothing installed.

1. **Get the code**, unless you are already inside a copy: `git clone --depth 1 https://github.com/Fyjik/telestrator ~/Telestrator`. Without git (on a Mac, the first use of `git` or `python3` may bring up a system dialog offering Apple's command line tools: accepting it is the person's to do, and gives both), download and unpack `https://github.com/Fyjik/telestrator/archive/refs/heads/main.zip`. For someone who already has it, `git -C ~/Telestrator pull --ff-only` brings it up to date.

2. **See what is there:** `python3 ~/Telestrator/slides/go.py check`. It says in plain words whether Python and a listening browser are present and which author it will use. If there is no Chrome or Edge, ask them to install Google Chrome.

3. **Start a board:** `python3 ~/Telestrator/slides/go.py`. It starts the board, opens it in Chrome, and picks the author:
   - **Codex signed in on this computer:** the board brings its own streaming author. Nothing more for you to do.
   - **Otherwise you provide the author, and the board draws nothing until you do.** It will look healthy and stay empty. The command prints an `AUTHOR PROMPT`. If you can start a background sub-agent, start one on your most capable model with that prompt (in Claude Code: the Agent tool, general-purpose, model `opus`, in the background) and keep this conversation free for the person. If you cannot, take the seat yourself and do what the prompt says. The author lives in this session, so the session stays open for the length of the talk. `go.py check` says whether the author has reached the board; wait for that before telling the person it is ready.

4. **Tell the person** what the command printed under `FOR THE PERSON`, in a sentence or two. The microphone permission in Chrome is theirs to give.

5. **Afterwards:** `python3 ~/Telestrator/slides/go.py stop` ends what the command started. If the streaming author was used, `python3 ~/Telestrator/slides/go.py shortcut` puts a Telestrator launcher on their Desktop for next time; offer it.

When they later say "start Telestrator", that is step 3 again.

### Choices worth knowing

| They want | Do this |
|---|---|
| No record kept of the talk | `go.py --private`, or the **private session** switch on the board's first screen (see `README.md`, "A private session") |
| A particular surface to open on | `go.py --look chalk` (also paper, night, whiteboard, blueprint and ten more; the author may change it as the talk goes) |
| A confidential subject, with the streaming author | `go.py --no-search`: nothing is looked up on the public web |
| The board to know their own slides or notes | put PDFs, pictures or short notes in `slides/refs/` before starting |
| A different port | `go.py --port 8840` |

### If something is not working

- **The board stays empty, or says it is waiting for Tom:** no author is at the board. `go.py check` says who is there; start the author again from step 3.
- **Nothing appears when they talk:** press **S** on the board. It says whether the microphone is heard and when words last arrived. Speech recognition needs Chrome or Edge; Safari and Firefox have none.
- **The command says a board is already running:** it opens that one. `go.py stop` first for a fresh start.

What has been tried: all of this on a Mac. The server and page are plain Python and a web page and should run anywhere; on Windows the author's tools (`slides/tools/*.sh`) want a POSIX shell such as Git Bash, and that has not been tried.

## What runs where

The board and its record are on your computer. Your words go to two services you already use: Chrome's speech recognition, to be written down, and your assistant's model (Claude or ChatGPT), which is the author. Nothing is sent to the people who made Telestrator. `AGENTS.md` describes how the pieces fit for an agent that wants to go further, and `CLAUDE.md` is the long working notebook of the build.
