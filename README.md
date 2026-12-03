# Telestrator

A telestrator for everyday life. You wear AR glasses, pinch at something, and Claude draws on the real room in three dimensions and explains it aloud: a ring of light round the thing, heat radiating from a fireplace toward you, a sketch that builds up on the wall beside it.

![The start page](docs/start-page.png)

While it thinks, it writes short notes in the air in a hand-drawn script, with doodles:

![Waiting notes](docs/waiting-notes.png)

Every answer is drawn as lines of light, in one of six pens:

![The six pens](docs/pens.png)

This is a personal prototype, built in a few days of conversation between Hemanth and Claude Code. It runs on one person's Mac and one pair of glasses (XReal Aura, Android XR, Chrome). It is shared as it is.

## How it works

- `index.html` (with `scribe.js`, `kit.js`, `three.min.js`) is a WebXR page that runs in the glasses' browser. A pinch takes a picture, with the pose of the head, and posts it to the server. Answers come back as drawing commands, which the page places in the room (using depth sensing where the glasses grant it) and plays with a voice.
- `server.py` is a small Python server with no dependencies. It queues the pictures, hands them to the watchers, checks their answers, makes the voice (ElevenLabs, or the Mac's own `say`), transcribes speech, and keeps a journal.
- The watchers are Claude sub-agents started from a Claude Code session. Each loops on `tools/wait.sh` (wait for a picture) and `tools/draw.sh` (answer it). `WATCHER.md` is their brief; `KIT.md` lists everything they can draw.
- `CLAUDE.md` describes the system for a Claude Code session working on it: how to boot it, how the parts fit, how to test.

Gestures: a quick pinch asks about what you are looking at; pinch and hold to ask aloud; hold and move to circle one thing; two quick pinches stop everything.

## Running it

You need Python 3, [cloudflared](https://github.com/cloudflare/cloudflared) (for a public https link the glasses can open), Claude Code, and glasses or a headset whose browser supports WebXR `immersive-ar` with hand tracking. Without glasses the page also runs in an ordinary browser window using the webcam.

1. `./start.sh` starts the server on port 8822 and a tunnel, and prints the link.
2. In Claude Code, start two watcher sub-agents with the prompt in `CLAUDE.md` ("Booting it up").
3. Open the link on the glasses and press Start.

Optional: put an ElevenLabs API key in a file called `elevenlabs.key` next to `server.py` for the voice and for transcribing spoken questions. Without it the Mac's `say` voice is used and spoken questions are not understood.

The brief and some tools contain absolute paths from the machine this was built on (`/Users/hemanthasirvatham/Claude/telestrator`); change them to wherever you put the folder. The tests in `tools/*.cjs` expect Playwright, the IWER WebXR emulator and a `test/cam.y4m` camera file, which are not included.

## Privacy

The page sends pictures from the glasses' camera, and speech from the microphone while it is in use, to the server on your own computer, which keeps them. The link made by `start.sh` is public while the tunnel is running. Pictures, recordings, transcripts and keys are not part of this repository.

## Credits

[three.js](https://threejs.org) (MIT). The tutorial's hand is the WebXR Input Profiles generic hand model (MIT), fetched at run time. Barlow Condensed (SIL Open Font License) for the start page. The handwriting and doodles in `scribe.js` were drawn for this project.
