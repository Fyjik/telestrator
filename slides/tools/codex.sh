#!/bin/sh
# tools/codex.sh [NAME] : joins the running board as its streaming Codex author, the same one go.py starts (NAME is K unless given).
#   CODEX=/path/to/codex      the binary, if it is not found by itself      CODEX_MODEL=...   a model other than the default
#   CODEX_EFFORT=low|medium|high   (medium unless said; low is a little sooner to the first mark and letters more)      CODEX_TIER=ultrafast|priority   a faster serving tier, where the model has one
#   SLIDES_PORT=8831          a second board
D="$(cd "$(dirname "$0")/.." && pwd)"
case "${2:-author}" in author) ;; *) echo "codex.sh: this attaches the author. A proposer is any agent with a shell that follows $D/PROPOSER.md, looping on tools/turn.sh NAME proposer" >&2; exit 1 ;; esac
export TOM_MODEL="${CODEX_MODEL:-${TOM_MODEL:-auto}}" TOM_EFFORT="${CODEX_EFFORT:-${TOM_EFFORT:-medium}}" TOM_TIER="${CODEX_TIER:-${TOM_TIER:-}}"
PY="$(cat "$D/.python" 2>/dev/null)"
[ -x "$PY" ] || PY="$(command -v python3 || command -v python || echo python3)"
exec "$PY" -Bu "$D/tom/tom.py" --port "${SLIDES_PORT:-8830}" --attach "${1:-K}"
