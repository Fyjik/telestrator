#!/bin/bash
# tools/audio.sh NAME [SECONDS] : the last SECONDS (default 30) of the talk's own sound as one file, for a hand that chooses to listen; prints its path.
# From the page's recording (the board opened with ?keep=1) or, in a sample run, from the recording being played. Nothing leaves the Mac. SLIDES_PORT picks the board.
NAME="${1:-A}"; SECS="${2:-30}"; PORT="${SLIDES_PORT:-8830}"
D="$(cd "$(dirname "$0")/.." && pwd)/sessions/audio"; OUT="$D/last-$NAME.mp3"; FF=/opt/homebrew/bin/ffmpeg; [ -x $FF ] || FF=ffmpeg
if [ -f "$D/sample-$PORT.json" ]; then
  read SRC T0 < <(python3 -c "import json,sys; d=json.load(open('$D/sample-$PORT.json')); print(d['src'], d['t0'])")
  END=$(python3 -c "import time; print(max(0.0, time.time() - $T0))"); START=$(python3 -c "print(max(0.0, $END - $SECS))")
  $FF -v error -y -ss "$START" -to "$END" -i "$SRC" -ac 1 -b:a 64k "$OUT" && echo "$OUT" && exit 0
fi
LAST=$(ls -t "$D"/*.webm 2>/dev/null | head -1)
[ -z "$LAST" ] && { echo "no sound kept for this board: open it with ?keep=1 to keep the talk's sound on the Mac"; exit 1; }
$FF -v error -y -sseof -"$SECS" -i "$LAST" -ac 1 -b:a 64k "$OUT" 2>/dev/null || $FF -v error -y -i "$LAST" -ac 1 -b:a 64k "$OUT"
echo "$OUT"
