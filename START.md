# Start here: Telestrator Slides on your own computer

Telestrator Slides is a board that draws itself while you talk. You speak with no slides prepared, and an AI author that listens along sketches, writes and animates on the screen behind you. This page gets it running on a new computer, Mac or Windows. A person can follow it, but it is written so that your AI assistant can do all of it for you.

## If you are the person

You need one thing: **an AI assistant that can work on your computer**, signed in. That is the Claude desktop app (its Code tab) or the Codex app from ChatGPT. The board's author runs on your own plan. You do not need a GitHub account, and you do not need to know what Python is.

Open your assistant and say:

> Set up Telestrator Slides from https://github.com/Fyjik/telestrator and start a board for me.

It will ask your permission for a few steps as it goes, and may ask you to install Google Chrome if you have neither Chrome nor Edge. When the board opens, Tom (the board) introduces himself once; then click **start**, allow the microphone, and talk.

You can leave both choices to Tom. **Starting look** chooses the paper and pens. **How to tell it** gives an idea of how to tell the story. Try “Picture book” to lead with illustrations, or “Detailed notes” for a worked example. You can type a short note before you start or just say “Tom, make it more formal” as you go.

If the page says **Waiting for Tom**, ask the assistant to connect Tom to the open board. If the browser blocked the mic, allow microphone access in the site settings and press Space.

Next time, say “start Telestrator”. If you asked for a Codex shortcut, you can also double-click it on your Desktop.

While you present: **open projector** gives a clean window to share on a call or drag to the big screen; say "Tom, ..." to ask the board for something; **Space** pauses listening; **S** shows sound and status. `README.md`, "Presenting with it", has the rest.

## If you are the assistant

Someone has asked you to set this up or start it. They may never have used a terminal, so do the work yourself and tell them only what they need to do or decide. Everything runs through one script, `slides/go.py`, which uses Python's standard library and nothing else. What follows is the usual path and what is known; where their computer differs, use your judgment.

### What it needs, and what it does not

| | |
|---|---|
| **Python 3.9 or later** | The only thing the board itself needs. See "If Python is missing". |
| **Chrome or Edge** | For listening: their built-in speech recognition writes down what is said, free. Safari and Firefox show the board but cannot listen. |
| **An author** | The model that draws. Either Codex signed in on this computer (the board then runs its own streaming author) or you (see step 3). |
| Not needed | A GitHub account or login (the repository is public); git (there is a zip); Node; any API key; any browser extension; anything installed with pip or npm. |

### The steps

1. **Get the code**, unless you are already inside a copy. With git: `git clone --depth 1 https://github.com/Fyjik/telestrator ~/Telestrator`. Without git: download `https://github.com/Fyjik/telestrator/archive/refs/heads/main.zip` and unpack it (`curl -L -o t.zip URL` then `python3 -m zipfile -e t.zip .`, or on Windows `Expand-Archive t.zip .`; it unpacks to `telestrator-main`, and any folder name works). Neither asks for a login. About 80 MB. For someone who already has it, `git -C ~/Telestrator pull --ff-only` brings it up to date; without git, download the zip again and unpack it over the old folder.

2. **See what is there:** `python3 ~/Telestrator/slides/go.py check` (on Windows `python` or `py -3` in place of `python3`). It says in plain words whether Python and a listening browser are present and which author it will use.

3. **Start a board:** `python3 ~/Telestrator/slides/go.py`. It starts the board, opens it in Chrome or Edge, and picks the author:
   - **Codex signed in on this computer:** the board brings its own streaming author, on the best model that Codex account offers. Nothing more for you to do.
   - **Otherwise you provide the author, and the board draws nothing until you do.** The opening screen says “Waiting for Tom” until an author arrives. The command prints an `AUTHOR PROMPT`. If you can start a background sub-agent, start one on your most capable model with that prompt (in Claude Code: the Agent tool, general-purpose, model `opus`, in the background) and keep this conversation free for the person. If you cannot, take the seat yourself and do what the prompt says. `go.py check` then prints "its author, K, is at the board"; wait for that before telling the person it is ready.

4. **Tell the person** what the command printed under `FOR THE PERSON`, in a sentence or two. The microphone permission in the browser is theirs to give.

5. **Afterwards:** `python3 ~/Telestrator/slides/go.py stop` ends what the command started. If the streaming author was used, `python3 ~/Telestrator/slides/go.py shortcut` puts a Telestrator launcher on their Desktop for next time; offer it.

When they later say "start Telestrator", that is step 3 again.

### If Python is missing

- **Mac:** the first use of `python3` or `git` brings up a system dialog offering Apple's command line tools. Accepting it is the person's to do (a few minutes), and gives both. Homebrew or python.org work too.
- **Windows:** typing `python` may open the Microsoft Store or print nothing: that is a placeholder, not Python. `winget install -e --id Python.Python.3.12` installs the real one, and so does the installer from python.org (tick "Add python.exe to PATH"). A shell that was already open will not see it: start a new one, or call it by its full path (usually `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`) until the assistant's app is restarted.

Installing software on someone's computer is theirs to agree to: say what you are about to install and why.

### The author: which model

The author is what makes the board good, so use the best model the person has, on its fast setting where there is one.

- **With Codex**, the streaming author chooses by itself: the newest model the account lists, on its fast ("priority") tier. On 11 Dec 2026 that was GPT-6.3 Astra, which needs a recent Codex (0.177.1 or later; if the Codex app is old, updating it is worth suggesting). `go.py --model gpt-6.2-sol` picks the quicker, plainer one.
- **With Claude Code**, start the author sub-agent on the most capable model (`opus`). A lighter model keeps up with the words but draws noticeably worse. Fast mode is the person's own switch in their app and is billed differently, so mention it rather than turn it on.
- A Claude author needs **your session to stay open** for the length of the talk: the author lives in it.
- An author can also **look at its own board** when the computer has Node with Playwright. Without them it works from the board's listing in each reply, which is enough; nothing needs installing for it.
- A streaming author whose model takes audio (GPT-6.3 Astra) can ask to **hear the room** for a few seconds when the words are not enough. Nothing to set up; `README.md`, "An author that can hear", says what that sends where.

### On Windows

The board, the launcher and the streaming Codex author are plain Python and run as they do on a Mac. A Claude Code author uses a few small shell tools (`slides/tools/turn.sh`, `words.sh`, `quick.sh`); Claude Code on Windows runs its commands in Git Bash (it comes with Git for Windows, which Claude Code itself asks for), which is all they need, and the `AUTHOR PROMPT` the launcher prints is already worded for it (`bash .../turn.sh`). The tools use whichever Python started the board. If Codex is installed but the launcher does not find it, give its path: `CODEX=C:\path\to\codex.exe python slides\go.py`.

### Things the launcher looks after

- **Staying awake.** While someone is talking, the board keeps the computer from going to sleep (nobody touches the keyboard mid-lecture). A closed laptop lid still sleeps; on battery, suggest plugging in.
- **Which browser.** Chrome if present, else Edge, else the default browser, and `check` says when that one cannot listen.
- **Already running.** A second start opens the board that is already there.
- **The first launch.** Tom introduces himself for half a minute, once per browser; "what Tom does" on the opening page plays it again.

### Choices worth knowing

| They want | Do this |
|---|---|
| No record kept of the talk | `go.py --private`, or the **private session** switch on the board's first screen (see `README.md`, "A private session") |
| A particular surface to open on | `go.py --look chalk` (also paper, night, whiteboard, blueprint and nine more; the author may change it as the talk goes) |
| A confidential subject, with the streaming author | `go.py --no-search`: nothing is looked up on the public web |
| The board to know their own slides or notes | put PDFs, pictures or short notes in `slides/refs/` before starting |
| A different port | `go.py --port 8840` |

### If something is not working

- **The board stays empty, or says it is waiting for Tom:** no author is at the board. `go.py check` says who is there; start the author again from step 3.
- **Nothing appears when they talk:** press **S** on the board. It says whether the microphone is heard and when words last arrived. Listening needs Chrome or Edge, and a network connection (the browser's recogniser is a web service).
- **The command says a board is already running:** it opens that one. `go.py stop` first for a fresh start.
- **To check an installation end to end:** `python3 slides/tools/smoke.py` starts a board, draws on it through the author's own tools, checks a private session and stops, printing one line per check.

What has been tried: all of the above on a Mac, by fresh assistants following this page with nothing else to go on. On Windows the code was written and reviewed for it but had not been run when this was written, and no real newcomer has tried either yet. If a step fails there, `smoke.py` shows which.

## What runs where

The board and its record are on your computer. Your words go to two services you already use: the browser's speech recognition, to be written down, and your assistant's model (Claude or ChatGPT), which is the author. Nothing is sent to the people who made Telestrator. `AGENTS.md` describes how the pieces fit for an agent that wants to go further, and `CLAUDE.md` is the long working notebook of the build.
