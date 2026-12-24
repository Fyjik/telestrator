# Start here: Telestrator Slides on your own computer

Telestrator Slides is a board that draws itself while you talk. You speak with no slides prepared, and an AI author that listens along sketches, writes and animates on the screen behind you. This page gets it running on a new computer, Mac or Windows. A person can follow it, but it is written so that your AI assistant can do all of it for you.

## If you are the person

Paste this into ChatGPT, Codex or Claude Code. You can start on the web.

> Set up Telestrator Slides from https://github.com/Fyjik/telestrator on my computer, check for updates and verify Tom connects. If you can’t run commands on my computer, walk me through opening the right ChatGPT desktop app first.

**Want to stay in the browser?** [Try ChatGPT Work or a private Claude Artifact](slides/web/).

**Starting the computer version from the website?** For the simplest setup, run the board on the computer with your microphone. If the chat can only work in the cloud, open the [ChatGPT desktop app for Mac or Windows](https://chatgpt.com/download/), sign in and choose **Work** or **Codex**. Choose **This computer** or **Local** if asked where to work. Paste the same prompt in a new chat there.

**Already have the app?** A current Codex installation works, even if it still opens in Codex. If yours is old, check for updates. ChatGPT Classic and the new app can coexist. [OpenAI’s desktop guide](https://help.openai.com/en/articles/20001276-moving-to-the-new-chatgpt-desktop-app) explains how to tell them apart.

You can leave the model and speed alone. No GitHub account or API key is needed.

Your assistant may ask permission to install Python or a browser. Use Chrome or Edge for the microphone. When the board opens, click **Start**, allow the microphone and try “Tom, draw a sun.”

**If your Mac says an app “will damage your computer,” stop there.** Leave that copy closed and have IT or the app’s support team check it before trying again. Never bypass this warning. [Apple explains what it means](https://support.apple.com/en-us/102445).

You can skip **Choose a style**. Inside it, **Colors & fonts** changes the board’s appearance. **Presentation style** lets you try a formal talk, a picture book or detailed notes. You can simply say “Tom, use more pictures” at any point.

For a TV or projector, open Slides in desktop Chrome, click **Cast** and choose the display. Keep talking into your computer. Click **Stop casting** to disconnect. If the display is missing, check that it’s on the same Wi-Fi. You can also open the audience tab and cast that tab from Chrome’s ⋮ menu.

For a call, click **Audience window** and share just **Telestrator — Audience** in Zoom or Meet. **Full screen** enlarges whichever window you’re using. Press **F** to switch back. Move your mouse or tap to bring the controls back.

For a hint, hover over **Choose a style** or **Ultra privacy mode**, focus it with Tab, or press and hold on a touchscreen. The style picker opens below its button. Tap a sample or use the arrow keys and Enter. Esc closes it.

**Microphone** lets you test the input, skip the mic or turn off **Save mic audio**. The default saves your mic audio, transcript and drawings on this computer. **Ultra privacy mode** starts off. Leave it on at **End** to discard this talk. Switch it off before ending to keep the whole talk. Speech and AI services still process the talk.

**If it feels slow**, press **C** in the presenter window to see the words Tom hears. Say “Tom, draw a triangle.” If the words arrive late, press **S** to check the microphone and connection. If they arrive promptly but the drawing lags, ask your assistant to check Tom. To write instead, choose **Type** or press **T**. Try “Tom, draw a square.” Choose **Send** or press **Enter**. The **×** or **Esc** closes the line. Press **S** to compare the two times from recognized words to the next mark.

If the page says **Waiting for Tom**, ask the assistant to connect Tom to the open board. If the browser blocked the mic, allow microphone access in the site settings and press Space.

Next time, say “start Telestrator”. If you asked for a Codex shortcut, you can also double-click it on your Desktop.

The start screen suggests something new to say every ten seconds. Click an example to see the next one. During a talk, say “Tom, …” to ask for a drawing. **Pause** turns off the board’s microphone and keeps the drawing in place. Use **Resume** to listen again. **Space** does both. **S** opens sound and status.

Choose **End** and confirm to return home. Closed the page or lost power instead? Nothing is lost: words and drawings are saved as they come, opening the page again offers **continue** while the board is running, and the PDF is made by itself a couple of minutes after you leave, or the next time the board starts. **Start** gives you a fresh board. **Resume** continues your latest talk, even after a restart. **All talks** includes earlier versions. **Open folder** shows the local files. On a work computer, update the same installation you used for the talk, then try **All talks**. Older versions sometimes saved a transcript and board even when Resume was missing.

## If you are the assistant

Someone has asked you to set this up or start it. They may never have used a terminal, so do the work yourself and tell them only what they need to do or decide. Everything runs through one script, `slides/go.py`, which uses Python's standard library and nothing else. What follows is the usual path and what is known; where their computer differs, use your judgment.

### First check where you can work

For a request to create a Site, a Claude Artifact or browser-only Slides, follow [the web instructions](slides/web/) instead. For the computer version, continue below.

Can you run a command **on the person’s computer** and open a browser there? A shell in a cloud workspace, access to GitHub, or a Work label alone does not establish that. A local board opened in a cloud container is out of reach of their microphone.

- **Web or cloud only.** Guide the person one step at a time. Ask Mac or Windows if you cannot tell. If they already have a local assistant, help them open it. Otherwise link to [OpenAI’s download page](https://chatgpt.com/download/) and guide them through installing or updating the desktop app. Have them sign in, choose Work or Codex, select This computer or Local if offered, and paste the same prompt into a new local chat. Give them that prompt to copy. Stop here until you have local access.
- **Connected computer.** An eligible [Work Cloud conversation started on desktop](https://learn.chatgpt.com/docs/get-started-with-work#continue-work-across-devices) can continue on the web. Confirm the connected computer is online and the tools actually target it before proceeding.
- **Local access.** Continue below. If macOS says an app “will damage your computer”, stop before running more commands through that app and refer the person to IT or the vendor.

### Can the presenter use another device?

Yes, with an explicit second-device setup. The presenting browser supplies the microphone. The computer running the board and its author must stay awake and connected. The normal `slides/go.py` streaming setup accepts local requests only.

For a phone or a second computer, the separate `./slides/start.sh link` workflow on a Mac uses `cloudflared` and needs a local agent attached to the board (see `CLAUDE.md`). Stop any local-only session first. Get permission before creating the public link. Anyone with it can control that board. With Codex signed in, run `./slides/tools/codex.sh K author` on the host in a second terminal. This connects the same streaming Tom to the running board. Wait for the model name, then test the microphone and ask for a drawing from the second device. Leave the terminal open during the talk. Run `./slides/stop.sh` when finished.

**Already have a remote computer with SSH access?** Run `python3 slides/go.py --no-open` on that computer, with Codex installed and signed in there. On the presenting computer run `ssh -N -L 127.0.0.1:8830:127.0.0.1:8830 user@host` with the correct login and host, then open `http://127.0.0.1:8830` in Chrome or Edge. Keep the connection open. No public link is needed. Both computers must stay awake. A web chat alone does not provide SSH access.

If Codex reports **SQLite 14**, it could not open its own state database. Check that Codex can run and write to its state directory on the host. In a restricted cloud workspace, switch to a working local installation. Keep the existing database and sign-in intact.

### What it needs, and what it does not

| | |
|---|---|
| **Python 3.9 or later** | The only thing the board itself needs. See "If Python is missing". |
| **Chrome or Edge** | For listening: their built-in speech recognition writes down what is said, free. Safari and Firefox show the board but cannot listen. |
| **An author** | The model that draws. Either Codex signed in on this computer (the board then runs its own streaming author) or you (see step 3). |
| Not needed | A GitHub account or login (the repository is public); git (there is a zip); Node; any API key; any browser extension; anything installed with pip or npm. |

### The steps

1. **Get the code**, unless you are already inside a copy. With git: `git clone --depth 1 https://github.com/Fyjik/telestrator ~/Telestrator`. Without git: download `https://github.com/Fyjik/telestrator/archive/refs/heads/main.zip` and unpack it (`curl -L -o t.zip URL` then `python3 -m zipfile -e t.zip .`, or on Windows `Expand-Archive t.zip .`; it unpacks to `telestrator-main`, and any folder name works). Neither asks for a login. About 80 MB. Keep the whole project together. Slides loads its fonts automatically from the top-level `fonts` folder. For someone who already has it, `git -C ~/Telestrator pull --ff-only` brings it up to date; without git, update the files in the same installation. Preserve `slides/sessions/`, `slides/pictures/` and `slides/refs/`. Keep the same port so the presenter sees their library.

2. **See what is there:** `python3 ~/Telestrator/slides/go.py check` (on Windows `python` or `py -3` in place of `python3`). Check Python, a listening browser, and which author it will use. For signed-in Codex, read the version and path of the client the launcher actually found. If it looks old, check for an update to that installation. A separate command-line copy can take precedence over the app. Ask before updating, then run the check again. A working setup can continue on its existing version. Never infer the version from an app name or model choice alone.

3. **Start a board:** `python3 ~/Telestrator/slides/go.py`. It starts the board, opens it in Chrome or Edge, and picks the author:
   - **Codex signed in on this computer:** the board brings its own streaming author, using that account. Wait for the launcher to report the model and speed Tom connected with.
   - **Otherwise you provide the author, and the board draws nothing until you do.** The opening screen says “Waiting for Tom” until an author arrives. The command prints an `AUTHOR PROMPT`. If you can start a background sub-agent, start one on your most capable model with that prompt (in Claude Code: the Agent tool, general-purpose, model `opus`, in the background) and keep this conversation free for the person. If you cannot, take the seat yourself and do what the prompt says. `go.py check` then prints "its author, K, is at the board"; wait for that before telling the person it is ready.

4. **Tell the person** what the command printed under `FOR THE PERSON`, in a sentence or two. The microphone permission in the browser is theirs to give.

5. **Afterwards:** `python3 ~/Telestrator/slides/go.py stop` ends what the command started. If the streaming author was used, `python3 ~/Telestrator/slides/go.py shortcut` puts a Telestrator launcher on their Desktop for next time; offer it.

When they later say "start Telestrator", that is step 3 again.

### If Python is missing

- **Mac:** the first use of `python3` or `git` brings up a system dialog offering Apple's command line tools. Accepting it is the person's to do (a few minutes), and gives both. Homebrew or python.org work too.
- **Windows:** typing `python` may open the Microsoft Store or print nothing: that is a placeholder, not Python. `winget install -e --id Python.Python.3.12` installs the real one, and so does the installer from python.org (tick "Add python.exe to PATH"). A shell that was already open will not see it: start a new one, or call it by its full path (usually `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`) until the assistant's app is restarted.

Installing software on someone's computer is theirs to agree to: say what you are about to install and why.

### The author: which model

Leave the model and speed on automatic unless the person asked for a particular one. A speed option missing from the setup chat is no reason to stop.

- **With Codex**, Tom starts a separate conversation. The setup chat’s model and speed do not tell you which ones Tom got. He prefers GPT-6.3 Astra, then GPT-6.2 Sol, then GPT-6.2 Astra, and chooses the fastest tier offered for the selected model. Faster tiers can use more of the plan. If Codex refuses an automatically selected speed, Tom tries Standard once. An explicit choice is respected. To request Standard explicitly, set `TOM_TIER=default` for the launch. To check a running board, run `python3 slides/go.py check` from this folder.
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
- **The first launch.** Choose **Watch an example** for a short introduction. It uses no microphone.

### Choices worth knowing

| They want | Do this |
|---|---|
| No record kept of the talk | `go.py --private`, or **Ultra privacy mode** (see `README.md`) |
| A particular surface to open on | `go.py --look chalk` (also paper, night, whiteboard, blueprint and fourteen more; the author may change it as the talk goes) |
| A confidential subject, with the streaming author | `go.py --no-search`: nothing is looked up on the public web |
| The board to know their own slides or notes | put PDFs, pictures or short notes in `slides/refs/` before starting |
| A different port | `go.py --port 8840` |

### If something is not working

- **Waiting for Tom.** Run `python3 slides/go.py check`. If there is no author, follow step 3. If the launch failed, read its error first. Never override a Mac security warning.
- **Fast was refused.** Check whether the message came from the chat or the board launcher. For a normal launch, leave `TOM_TIER` and `TOM_MODEL` unset and omit `--model`. Ask before relaxing a speed or model the person specifically requested.
- **Slow drawing.** Ask when the words appeared with **C** and whether typing a similar request with **T** helped. Run `python3 slides/go.py check` while the board is open. Report the author, the model and speed if shown, and whether words arrived. After a direct “Tom, …” request, **S** and `check` show how long it took from the first recognized address to the next mark. Try “Tom, draw a circle” aloud and “Tom, draw a square” by typing. Wait for each drawing before the next request. The times exclude the wait for speech recognition before the address and the animation after the mark. A drawing already in progress can also be the next mark. A few seconds of thought can be normal. You do not need the talk or a full log.
- **Nothing appears when they talk?** In desktop Chrome, choose **Microphone → Check microphone** before starting. Say a few words. If the bar stays still, select another input. During a talk, press **S** to check the level, see the last words or reconnect. If the level moves but no words appear, check your internet connection. Chrome uses a speech service.
- **Already running.** Starting again opens the existing board with its original settings. To change the model or speed, wait until the person is finished before stopping and restarting it.
- **To test the installation** with no talk in progress, run `python3 slides/tools/smoke.py` in a fresh copy. It starts the server, draws through the assistant’s tools, checks a private session and stops. This runs on macOS, Windows and Linux in [GitHub Actions](https://github.com/Fyjik/telestrator/actions/workflows/smoke.yml). Check the actual microphone and signed-in model separately.

## What runs where

The board runs on this computer. Listening uses a speech recognition service. The author’s model receives the words and, on supported setups, can request short audio clips. The private session switch controls the board’s local records. [The README](README.md) explains the choices and which services are involved.
