# Telestrator Slides in ChatGPT Work

For a talk in a browser, with your own account. The Site uses the desktop Slides page, pen, style picker and audience window. Your browser turns speech into words. A Work chat reads them and draws back through the Site’s plugin. No separate API key or running laptop server is needed.

### Set it up once

On [ChatGPT web](https://chatgpt.com/), choose **Work**. Pick **Sites** with @ if needed. Paste this.

> Use @Sites to make my own private Telestrator Slides Site from https://github.com/Fyjik/telestrator following slides/web/chatgpt/README.md. Connect and verify its plugin, then give me the link and help me start.

You need access to [Sites](https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites) and permission to [create and use a Site plugin](https://help.openai.com/en/articles/20001547-hosting-a-plugin-with-chatgpt-sites). If asked, approve the install and connection for your own Site. A personal Site link by itself won’t give a friend the drawing tool. Send them the prompt above. Within a Business or Enterprise workspace, eligible colleagues need both Site access and a separate plugin invitation and connection. Each signed-in account gets its own board.

### Give a talk

1. Open your Site in Chrome. You can go straight to **Start**. For a preview, choose **Watch an example**. **Choose a style** opens **Colors & fonts** first. The second tab, **Presentation style**, changes how Tom illustrates your talk.
2. Press **start**. If prompted, copy the prompt into a Work chat with your plugin enabled. Leave that chat running.
3. When Tom connects, press **start** again and allow the microphone. Try “What would happen if the Moon stopped moving sideways?” For typing, choose **Start without a mic**, press **T**, type a line and press Enter. Use **Esc** to return.
4. For a video call, choose **Open audience window** before starting or **Audience window** while speaking and share **Telestrator — Audience**. Keep the first window open. For a big screen, double-click the drawing or press **F**. Move the mouse or tap to bring the controls back. Space pauses the microphone. **S** opens sound and status. Choose **Captions** to see what Tom hears. Choose **End → End presentation** to return to the start screen.

For a TV, click **Cast → Open audience tab**. Use Chrome’s **⋮ → Cast, save, and share → Cast** in that tab, then return to the first tab to speak. This keeps the board signed in. On phones, follow the mirroring steps under **Cast** or **AirPlay**.

There’s no one-minute timer. The drawing chat counts toward your own Work usage. Work takes turns, so drawing may lag and a chat can pause, hit usage limits or finish. If Tom goes quiet, check Work. If the chat ended, use **Status → Connect Tom** and paste the prompt into a fresh Work chat. Run one illustrator per talk. Press **Start** to resume the saved board. **New talk** clears the saved words and drawings for that account on this Site. The Work chat has its own history.

The first drawing turn receives the teaching and drawing sections of the desktop Tom brief. The Site can render SVG, icons, charts, timed sequences and short replies. The desktop atlas, crowd simulation and speech-triggered cues need the computer version.

The Site keeps a rolling window of recent words and pages to reconnect. Very old pages can drop out on reload. Browser speech recognition can use the browser vendor’s service. The Site sends finalized text to Work. For direct audio, dedicated listening options, local private sessions, photo search, PDF handouts or an important long lecture, use the [computer version](../../../START.md).

### For the Work agent doing the setup

1. Use Sites for an owner-only, server-backed **Vinext** Site with D1 and a hosted plugin. Check that this account supports the required tools. If unavailable, explain which step needs access and offer the computer version. A cloud localhost URL cannot reach the presenter’s mic.
2. Read the current public repo in a separate directory. Prepare a fresh dedicated Vinext starter with the Sites tools. Run the installer below from the repo using the absolute path of that starter. For an update, open the owner’s existing Telestrator Site source with Sites first. Preserve its ID and audience. Never paste the whole repository into a Site.
   ```sh
   node slides/web/chatgpt/install.mjs /absolute/path/to/site
   ```
3. The installer assembles the actual desktop assets and adds the browser adapter, schema, migration, authenticated board endpoint and MCP route. It sets D1 to DB and enables mcp. Keep the starter’s managed dependencies, authentication and build process. For local preview only, build first and apply the included SQL once to the local D1 database using the starter’s local migration instructions. Sites applies pending migrations separately on publication. If a newer starter differs, review the layout before adapting it. Never point this installer at another project.
4. Build and publish privately via Sites. Verify publication, then use the Site’s own generated plugin. If needed, guide the owner through **Plugins → Personal → Created by you → Install / Connect**. Try a new Work chat if the tool is missing. If the owner sees no plugin on web, check permissions and try completing setup of the same Site in the latest ChatGPT desktop app. Call `board_turn` with `{"probe":true}` and expect `connected:true`. This checks the plugin and database without entering or drawing on the talk. Report any unverified step plainly.
5. Return the private URL and the short start instructions above. Do not invite anyone, make the Site public, or install a local server for this web path.

For development, run `node --test slides/web/chatgpt/test.mjs` with Node 24. The computer version keeps its Python-only startup.
