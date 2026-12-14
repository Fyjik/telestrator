#!/bin/sh
# tools/codex-watcher.sh NAME : an OpenAI Codex CLI agent as a watcher for the glasses (see WATCHER.md). The look's picture is sent to OpenAI.
#   CODEX=/path/to/codex   CODEX_MODEL=...   CODEX_EFFORT=low|medium|high   CODEX_TIER=priority (a faster serving tier, where the model has one)   TELE_PORT=8824 and TELE_DIR=.../stage for the staging copy
#   Tried on 12 Dec 2026: CODEX_MODEL=gpt-6.3-astra CODEX_TIER=priority tools/codex-watcher.sh CW   (first words 4 to 5 s after a look)
#   Claude and Codex watchers can wait side by side under different names; each look goes to one of them.
D="${TELE_DIR:-$(cd "$(dirname "$0")/.." && pwd)}"; T="$(cd "$(dirname "$0")" && pwd)"; N="${1:-CW}"; PORT="${TELE_PORT:-8822}"
P="Your NAME is $N. First read WATCHER.md and KIT.md here in full (KIT.md is long: read all of it, in parts if you must). Then do exactly what WATCHER.md says, starting the loop at once. Use this copy of the project for every tool, replacing the absolute paths in the brief. Run TELE_PORT=$PORT \"$T/wait.sh\" $N and TELE_PORT=$PORT \"$T/draw.sh\" LOOK_ID, allowing each wait up to 600 seconds. Each look names a picture file: open it with your image viewer before you answer, since the answer is drawn on what the picture shows. Do not edit any files. Stop when the brief's Ending section says to, then report in two lines: how many looks you answered, any warnings draw.sh printed, and anything in the brief or kit that was unclear."
APP=/Applications/Codex.app/Contents/Resources/codex-cli/bin/codex   # the Codex app's own copy, used when codex is not on the PATH
CX="${CODEX:-codex}"; [ -z "$CODEX" ] && ! command -v codex >/dev/null 2>&1 && [ -x "$APP" ] && CX="$APP"
command -v "$CX" >/dev/null 2>&1 || { echo "codex-watcher.sh: the Codex command-line tool is not on this Mac ($CX). Install it (npm install -g @openai/codex), sign in with: codex login, or set CODEX=/path/to/codex" >&2; exit 1; }
curl -fs -m 3 127.0.0.1:$PORT/state >/dev/null || { echo "codex-watcher.sh: no server on port $PORT: start it first (./start.sh, or python3 server.py $PORT)" >&2; exit 1; }
exec "$CX" exec --skip-git-repo-check -s workspace-write ${CODEX_MODEL:+-m "$CODEX_MODEL"} -c model_reasoning_effort="\"${CODEX_EFFORT:-low}\"" ${CODEX_TIER:+-c service_tier="\"$CODEX_TIER\""} -c web_search='"live"' -c sandbox_workspace_write.network_access=true -C "$D" "$P" < /dev/null
