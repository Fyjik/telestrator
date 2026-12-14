# Telestrator Slides in Claude · experimental

Open your own private board. If you want to use your Claude allowance for drawing, choose **Allow use of Claude** when asked. When **start** lights up, press it and allow the microphone. Say “Tom, draw a sun.” If the board offers typing, enter that sentence and press **Enter**. Try “Now put a cloud beside it.”

To show the board on a TV, choose **Cast** or **AirPlay**. The Artifact runs in one tab, so the whole tab or phone screen can be visible. Select **Hide controls** while speaking. Tap the board to bring them back.

This needs an account that can create a private, multi-file, AI-powered Artifact. A regular Claude chat may lack those tools. If so, try Claude Code or Cowork with Artifact tools, or [use the computer version](../../../START.md). Sharing a preview with a friend does not guarantee that their account can use Claude inside it. [Claude’s sharing guide](https://support.claude.com/en/articles/9547008-share-artifacts) explains the limits.

## For the assistant setting it up

1. Verify that you can create a private Artifact containing a whole folder, with access to Claude (sample) and preferably dictation. If you cannot, explain that and offer the computer version.
2. Get a fresh copy of [Telestrator](https://github.com/Fyjik/telestrator). Use Node 24 or newer in the repository root. Choose a new output folder. No packages are needed.

   ```sh
   node slides/web/claude/build.mjs /tmp/telestrator-artifact
   ```

3. Use Claude’s Artifact tools to put the **contents** of that folder in a private Artifact called Telestrator Slides. Keep index.html at the root and preserve subfolders. Enable `sample` and, when available, `dictation`. Leave public sharing off. No API key or external server is needed.
4. Give the owner the private link. Explain the account permission before testing. Once authorized, check **type instead** or **start** if it offers typing. Verify the two requests above on the actual page. The prerecorded example can run even when the live model is unavailable. Say which steps you verified.

## What runs here

The drawing surface, pen, styles and presenter come from desktop Slides. The state and drawing commands use the same JavaScript as the ChatGPT Site. Claude receives the words, the drawing brief and information about the board, then streams instructions back. There is no additional browser package download. The current talk lives in one tab. Reloading clears it. Use the [computer version](../../../START.md) for a separate audience window, direct audio, maps, crowds, handouts and local private sessions.

To test with a stand-in for Claude and dictation, install Playwright for Python with Chromium and run `python3 slides/web/claude/smoke.py` from the repository root. Set `CHROME_CHANNEL=chrome` for an installed Chrome. This test does not check your account or use the microphone.
