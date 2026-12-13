# Telestrator Slides on this Mac

The quickest way to run the board on one Mac: a presenter window, a projector window, and one streaming author. [The adapter](tom/tom.py) gives one signed-in Codex conversation a [short version of the author brief](tom/tom_brief.py) covering the operations it can use, and passes each drawing command to the board the moment it is complete. The looping authors in [the main guide](../CLAUDE.md) (a Claude sub-agent, or Codex through `tools/codex.sh`) work on the same board and the same operations.

## Start a live board

Open [Start Telestrator.command](<Start Telestrator.command>). Keep its Terminal window open. It warms a Codex session and opens Chrome. The listening page uses OpenAI Realtime when this Mac has an OpenAI key for it (`OPENAI_API_KEY`, or `openai.key` beside the project) and Chrome's own speech recognition, which needs no key, when it has none. The CLI prints the model and service tier the session actually received.

On a computer new to all this, `python3 go.py` (in `slides/`) does the same with nothing to choose: it checks what is installed, starts the board with this streaming author when Codex is signed in, and otherwise hands the author's seat to the assistant that ran it. [START.md](../START.md) is the page for that.

1. Choose **Settings → Check microphone** on the private page. Allow Chrome to use the microphone. Select your input and say a few words. This local level check stops after 15 seconds and sends no audio to the transcriber. Close it when the meter moves.
2. Choose **Settings → Open audience window**. Move that window to the audience display. Double-click the board or press **F** for full screen. Press **Esc** to leave full screen. In Zoom or Meet, share just **Telestrator — Audience**. Check the sharing preview before speaking. Keep your private presenter window open.
3. Click **Start** in the first window. Tell Tom what you want as you speak. Press **S** to check the microphone, recognized words and connection. If the signal disappears, choose a working input or reconnect from that panel. The drawings stay in place.
4. Try “Tom, can you show what that looks like from the side?” The drop of ink signals that the board heard its name. A reply may take a few seconds.
5. **Space** in the presenter window pauses the board's microphone. Your meeting has its own mute control. Pause both for a private aside. **T** lets you type a thought. **C** toggles private captions. **N** begins a fresh talk. Stop the local process with Control-C in Terminal.

Press **S → End presentation** when done. This stops the presenter's mic, releases the screen hold on both windows and leaves the last drawing in place. **Resume presentation** restores the display hold. Use **Space** when you want the mic back. Close the windows and stop Terminal with Control-C to shut down.

## In a room or on a call

- **Idle sleep.** The interactive Mac launcher asks macOS to keep the display and computer awake while presenting, including during a mic pause. A visible board also requests a browser screen wake lock. Check **S → Display**. The hold ends when you end the presentation, close the board windows, or stop the local server. A crashed tab expires after about a minute. System power settings stay unchanged. A closed lid, explicit Sleep, a screen lock or an organization policy can still interrupt the display.
- **After sleep.** Reopen the lid and unlock the Mac. Let the board reconnect. It checks the existing input and requests updates from the last board position. A paused mic stays paused. If a device disappeared, use **S** to choose it and retry. Press **F** in the projection if the browser left full screen. Words spoken during sleep cannot be recovered.
- **Network interruptions.** Keep the projector open. A brief drop can replay up to 30 seconds of unconfirmed mic audio. Longer outages can lose words. Check the last words and transcription service in **S**. If Chrome falls back to browser recognition on the default input, **Reconnect mic** retries Realtime. An explicitly chosen device pauses for retry instead of switching microphones. If the local server is gone for about 20 seconds after detection, the presenter stops listening. After restarting it, use **Space** to resume on the intended window. A restarted server cannot reconstruct an entire earlier talk.
- **Projector or meeting disconnects.** Choose **Audience window** again in the bottom bar. If it is still open, the button brings that window forward. Otherwise the new window catches up from the running server. Check the audience preview. If Zoom or Meet lost the share, select **Telestrator — Audience** again. Only the call app can resume sharing. Use **End** in the presenter to return from an earlier slide to the current one.
- **Sound.** Use a close mic. If the headset, USB, or Bluetooth route changes, verify the meter and last words before continuing. The optional `keep=1` local audio recorder follows the live mic. It stays off during the private mic test and stops when the mic pauses.

## Optional resources

To start on another surface, run `python3 -Bu tom.py --open --opening-look chalk` in `slides/tom`. Use `--help` to see all fourteen starting looks. Tom can switch again as the talk develops. Four additional starting points join the original ten. Porcelain pairs cobalt and copper with fine lines and watercolor. Cutout builds little scenes from paper silhouettes. Transit uses clear routes and bold type on yellow. Reef layers luminous colors on deep teal. They all support the same pens, materials, icons, diagrams, animation and original SVG. See [the style guide](LOOKS.md).

Tom decides when a short credit on the board would help. On a normal shutdown the launcher saves a private `.sources.txt` beside the session log when there are links to save. It separates image credits from background reading that Tom may have left unused. Check the originals and their license terms before distributing a recording.

Public lookups are on by default, including for blind rehearsals. Tom can search for cited information and compare images from Wikimedia Commons in the background. A helper sends short queries to OpenAI web search or Wikimedia. These services may receive subject terms. For confidential topics use [Start Telestrator without Search.command](<Start Telestrator without Search.command>) or pass `--no-search`. This disables public lookups. Speech and board content still go to OpenAI for transcription and drawing.

By default the author gets the current board and the speech that has already reached it. For a resource-assisted talk, run the following in `slides/tom`, substituting the path to a directory of relevant PNG or JPEG slides.

```sh
python3 -B tom.py --open --refs "/path/to/slides"
```

Only include things you want the model to see. Supply one image per page, with descriptive file names. Tom gets the first five images or a contact sheet for larger decks. It can request a closer look at any indexed page, including later pages. The server can also read short notes, and PDF decks if Poppler is installed. Edited resources are re-scanned. A slide may be projected, cropped, annotated, or redrawn in ink. The author decides when.

## What happens while Tom draws

Tom can act immediately when the idea is clear, and can listen for more detail when a premature label would have to change. A short history of recent operations gives him a sense of what viewers are still reading. Timing feedback includes recent transcription and first-command delays, how long the current board has been visible and whether a pen is still moving. Tom can animate a named part with a pulse, sway, bob, trip out and back, or a path through several positions. Tom can stagger a gesture across a group or move named parts separately, letting a parcel sail in an arc and the tray dip as it lands. A projector that joins later sees the result. There is no automatic interval between updates.

For a small detail, try “Tom, spotlight the point where those lines cross.” A second spotlight shifts the same light. A close-up can return automatically after a few seconds. “Tom, zoom in on the junction for six seconds” is a good way to try it. To change a label, ask directly. The default is to leave a good paraphrase in place.

The microphone streams to OpenAI Realtime. Tom can start from an unfinished phrase. Ordinary speech accumulates for the next turn. A second local loop watches settled phrases during a drawing. It can interrupt the same GPT turn for an address, correction or likely drawing request. It never draws independently. If the speaker pauses, Tom can finish a thought or ask to wait. Three consecutive quiet continuations are the limit.

Completed marks stay visible when a new request comes in. A partial command and any unfinished draft are discarded. The adapter advances past the interruption only after a valid answer. A failed connection may still delay or repeat a change. Press **N** to reset the board, microphone buffers and GPT conversation. The selected resources and presenter brief stay available.

Tom stays in the same conversation through pauses and native Codex compaction. The private terminal reports startup. Each starting surface has a small illustration that yields to the first content. Chalk leaves a star and a dusty line. A page turns in the storybook. With reduced motion enabled, the illustration stays still. Append `&opening=off` to the projector URL to hide them. Later pauses leave the board in place, with any existing animations continuing. The projector never displays an error dialog for an author connection failure.

An incomplete answer can be retried on the same thread. Once a live turn starts, the adapter asks Codex to end that turn after 20 seconds with no progress. Reasoning and context compaction get 50 seconds between signs of progress. Long drawings can continue while the stream is active. Tom can choose to listen with the board still for as long as the room needs. If Codex confirms it, the same conversation continues. If the process dies, the pipe breaks, or the interruption gets no terminal event within three seconds, the next attempt can reconnect. It gets the current board, recent speech, missed request, presenter note and available resources. This cannot reconstruct everything Tom remembers. A full app or computer crash is different. Reopen the launcher and check the mic before presenting again.

## Implementation and limits

- A hand keeps listening via the original `/turn` protocol. Its JSON operations stream through the native quick path as each object completes. The native `check` holds the whole batch for a staleness check. `hold`, `reveal`, `cue`, `reply`, `plan` and `see` retain their native meaning. A new talk rejects operations from the former one.
- The author sees the board's boxes, warnings, recent speech, and screenshots from a second headless copy of the stage. Drawing operations can describe original vector art, motion, mathematical sequences and data. Web and image searches run through dedicated background operations. Microphone speech cannot execute shell commands. The local adapter uses prepared images and ink, with icons from eleven bundled sets in the looks' own styles (`packs/sets/`, credits in `packs/LICENSES.md`) and a [Lucide](https://github.com/lucide-icons/lucide) line catalog supplied via [Iconify](https://github.com/iconify/icon-sets/blob/master/json/lucide.json) with its bundled license; maps are drawn from Natural Earth outlines (`maps/LICENSES.md`). Lora is bundled from Google Fonts under the SIL Open Font License.
- Tom starts a separate conversation with the signed-in Codex account. `python3 go.py check` reports the connected model and speed on a running board. [START.md](../START.md) describes automatic selection. To request a particular model use `--model gpt-6.2-sol` or `--model gpt-6.2-astra`. `TOM_EFFORT` controls reasoning effort (normally low). `TOM_TIER` requests a specific speed (`default` for Standard, `fast` or `priority` for Fast, `ultrafast` for Ultrafast). Tom reports a rejected choice so you can decide what to try next.
- Default port 8830 is loopback only. A separate local browser for the author's view uses port 8930. Other ports can be chosen with `--port`. The app needs Python 3.9 or later (the one a Mac's command line tools provide is enough) and Chrome. Node is optional: with it and Playwright with Chromium, the author can also see pictures of its own board. The existing setup also has imageio-ffmpeg for contact sheets.
- **A private session** keeps nothing: `--private` on the launcher, or the **private session** switch on the first screen and in **S**. No event log or timeline is written, the source list is not saved, the `keep=1` recorder is refused, and pictures fetched for the talk are deleted when it ends. Off unless asked for. The main [README](../README.md) says what it does and does not cover.
- The original event logs and the streaming timeline remain in `sessions/` unless a separate timeline path is given. They can contain private speech, references and drawings. Session data, reference decks and screenshot caches are excluded from Git. The native page records microphone audio to disk only if you explicitly add its optional `keep=1` parameter.


## Check the installation

In `slides/tom`, run `python3 -B -m unittest discover -s tests`. The offline tests cover the board, the interruption protocol and browser speech recovery; the browser tests need Python Playwright with Chromium and are skipped without it (`python3 -m venv .venv && .venv/bin/pip install playwright pillow imageio-ffmpeg`, then run the tests with `.venv/bin/python`).
