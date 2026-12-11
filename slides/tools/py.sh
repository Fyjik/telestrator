# Sourced by the author's tools: which Python to run with. The one that started the board when there is one (go.py notes it in
# slides/.python), because on Windows a bare "python3" can be the Store's placeholder and not a Python at all; else whichever the PATH has.
PY="$(cat "$(dirname "${BASH_SOURCE[0]}")/../.python" 2>/dev/null)"
{ [ -n "$PY" ] && [ -x "$PY" ]; } || PY="$(command -v python3 || command -v python || echo python3)"
