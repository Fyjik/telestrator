#!/bin/bash
# tools/audio.sh NAME [SECONDS] : the last SECONDS (default 30) of the talk's own sound as one file, for a hand that chooses to listen; prints its path.
# From the page's recording (on by default on this computer) or, in a sample run, from the recording being played. Nothing leaves the Mac. SLIDES_PORT picks the board.
NAME="${1:-A}"; SECS="${2:-30}"; PORT="${SLIDES_PORT:-8830}"
D="$(cd "$(dirname "$0")/.." && pwd)/sessions/audio"; OUT="$D/last-$NAME.mp3"; FF=/opt/homebrew/bin/ffmpeg; [ -x $FF ] || FF=ffmpeg
if [ -f "$D/sample-$PORT.json" ]; then
  read SRC T0 < <(python3 -c "import json,sys; d=json.load(open('$D/sample-$PORT.json')); print(d['src'], d['t0'])")
  END=$(python3 -c "import time; print(max(0.0, time.time() - $T0))"); START=$(python3 -c "print(max(0.0, $END - $SECS))")
  $FF -v error -y -ss "$START" -to "$END" -i "$SRC" -ac 1 -b:a 64k "$OUT" && echo "$OUT" && exit 0
fi
# Match the current take only. Folder names can contain spaces and punctuation.
LAST=$(python3 - "$PORT" "$D" <<'PYTHON'
import json, pathlib, sys, urllib.request
with urllib.request.urlopen('http://127.0.0.1:%d/state' % int(sys.argv[1]), timeout=4) as board:
    sid = json.load(board)['talk']
talks = pathlib.Path(sys.argv[2]).parent / 'Talks'
files = [p for p in talks.glob('*/Recording *') if p.parent.name.endswith('[' + sid + ']')
         and p.suffix in ('.webm', '.m4a')]
if files:
    print(max(files, key=lambda p: p.stat().st_mtime))
PYTHON
)
[ -z "$LAST" ] && { echo "No recording yet. Check Microphone → Save mic audio on the start screen."; exit 1; }
OUT="$(dirname "$LAST")/Recording preview-${NAME//[^a-zA-Z0-9_-]/}.mp3"
$FF -v error -y -sseof -"$SECS" -i "$LAST" -ac 1 -b:a 64k "$OUT" 2>/dev/null || $FF -v error -y -i "$LAST" -ac 1 -b:a 64k "$OUT" || exit 1
echo "$OUT"
