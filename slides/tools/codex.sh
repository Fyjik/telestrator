#!/bin/sh
# tools/codex.sh NAME [author|proposer|scribe|artist] : puts an OpenAI Codex CLI agent at the board: as the author (how Slides runs), a proposer beside it, or one of the two hands (the scribe if no role is given).
# The server must be running (./start.sh). Codex reaches the web on its own, so it can look things up once it knows the subject.
#   CODEX=/path/to/codex   the binary, if it is not on the PATH      CODEX_MODEL=...   a model other than your default
#   CODEX_EFFORT=low|medium|high   (low unless said: the talk does not wait)      CODEX_TIER=ultrafast|priority   a faster serving tier where the model has one (ultrafast: about 2.5x faster replies on gpt-6.2-sol, at more of the plan's usage)
#      SLIDES_PORT=8831   a second board      SLIDES_NOTE="..."   a thought for this talk, added to the prompt (a look to try, say)
# The sandbox is given network access because tools/turn.sh talks to the server on 127.0.0.1. Nothing is edited.
D="$(cd "$(dirname "$0")/.." && pwd)"; N="${1:-CX}"; ROLE="${2:-scribe}"; PORT="${SLIDES_PORT:-8830}"
# The same streaming author as go.py, including on a board served to a phone.
# SLIDES_LOOP=1 selects the older shell loop for a comparison or special setup.
if [ "$ROLE" = author ] && [ "${SLIDES_LOOP:-0}" != 1 ]; then
  export TOM_MODEL="${CODEX_MODEL:-${TOM_MODEL:-auto}}" TOM_EFFORT="${CODEX_EFFORT:-${TOM_EFFORT:-low}}"
  export TOM_TIER="${CODEX_TIER:-${TOM_TIER:-}}"
  PY="$(cat "$D/.python" 2>/dev/null)"
  [ -x "$PY" ] || PY="$(command -v python3 || command -v python || echo python3)"
  exec "$PY" -Bu "$D/tom/tom.py" --port "$PORT" --attach "$N"
fi
if [ "$ROLE" = author ]; then
  READ="$D/AUTHOR.md, $D/BOARD.md and $D/LOOKS.md"; BRIEF="AUTHOR.md"; ARG=" author"
  EXTRA="tools/see.sh cannot run in your sandbox, but to see the board, put {\"op\":\"see\"} in a turn (or give see as the third argument to turn.sh): the server takes the picture in a fraction of a second and the reply's a_picture_of_the_board gives its path, which you open with your image viewer (view_image); it is the same picture a Claude hand gets, with the last minute of talk under it. The replies' board, free_room and look_again describe it in words too. You cannot be told of lines from tools/words.sh while you work, so take the words from your turns, and choose for yourself when to come back (a third argument to turn.sh: wait N, words N, pause, until PHRASE; none at all to come back at once). Think as long as a drawing deserves, then send. Since the words reach you only with your turns, pointing on time comes from cues: when you draw or show something whose parts he will name, arm a cue for each part in the same turn (BOARD.md, Pointing as he says it), and when a turn brings words that name something already on the board, send the mark first, in a short turn of its own if your composition will take a while."
elif [ "$ROLE" = proposer ]; then
  READ="$D/PROPOSER.md, $D/AUTHOR.md, $D/BOARD.md and $D/LOOKS.md"; BRIEF="PROPOSER.md"; ARG=" proposer"
  EXTRA="tools/see.sh cannot run in your sandbox, but to see the board, put {\"op\":\"see\"} in a turn (or give see as the third argument to turn.sh): the server takes the picture in a fraction of a second and the reply's a_picture_of_the_board gives its path, which you open with your image viewer (view_image); it is the same picture a Claude hand gets, with the last minute of talk under it. The replies' board, free_room and look_again describe it in words too. Take the words from your turns, and come back when you choose (a third argument to turn.sh: wait N, words N, pause, until PHRASE)."
elif [ "$ROLE" = artist ]; then
  READ="$D/ARTIST.md, $D/SCRIBE.md, $D/BOARD.md and $D/LOOKS.md"; BRIEF="ARTIST.md"; ARG=" artist"
  EXTRA="tools/see.sh cannot run in your sandbox, but to see the board, put {\"op\":\"see\"} in a turn (or give see as the third argument to turn.sh): the server takes the picture in a fraction of a second and the reply's a_picture_of_the_board gives its path, which you open with your image viewer (view_image); it is the same picture a Claude hand gets, with the last minute of talk under it. The replies' board, free_room and look_again describe it in words too."
else
  READ="$D/SCRIBE.md, $D/BOARD.md and $D/LOOKS.md"; BRIEF="SCRIBE.md"; ARG=""; EXTRA=""
fi
P="Your NAME is $N. You are the $ROLE for a live talk. First read these files in full: $READ. Then do exactly what $BRIEF says, starting its loop at once with an empty list. Run this shell command over and over, with your operations as a JSON list on stdin (a heredoc), allowing each call up to 300 seconds:

SLIDES_PORT=$PORT $D/tools/turn.sh $N$ARG <<'J'
[]
J

Each turn: read the JSON reply, decide, send the next command. Write nothing between turns. Do not edit any files. $EXTRA Stop when a reply has \"stop\": true, then give the three-line report $BRIEF asks for.${SLIDES_NOTE:+ A note for this talk from whoever started you, to take as a thought rather than a rule: $SLIDES_NOTE}"
APP=/Applications/Codex.app/Contents/Resources/codex-cli/bin/codex   # the Codex app's own copy, used when codex is not on the PATH
CX="${CODEX:-codex}"; [ -z "$CODEX" ] && ! command -v codex >/dev/null 2>&1 && [ -x "$APP" ] && CX="$APP"
command -v "$CX" >/dev/null 2>&1 || { echo "codex.sh: the Codex command-line tool is not on this Mac ($CX). Install it (npm install -g @openai/codex), sign in with: codex login, or set CODEX=/path/to/codex" >&2; exit 1; }
curl -s -m 3 127.0.0.1:$PORT/state >/dev/null || { echo "codex.sh: no board on port $PORT: start the server first (./start.sh, or python3 server.py $PORT)" >&2; exit 1; }
exec "$CX" exec --skip-git-repo-check -s workspace-write ${CODEX_MODEL:+-m "$CODEX_MODEL"} -c model_reasoning_effort="\"${CODEX_EFFORT:-low}\"" ${CODEX_TIER:+-c service_tier="\"$CODEX_TIER\""} -c web_search='"live"' -c sandbox_workspace_write.network_access=true -C "$D" "$P" < /dev/null
