#!/bin/bash
# tools/rehearse.sh TALK NAME [seconds] : waits for the scribe and the artist to be at the board, then plays talks/TALK.txt to it while filming the live page; stops the scribe at the end.
cd "$(dirname "$0")/.."
TALK="$1"; NAME="${2:-reh}"; SECS="${3:-200}"
# both hands must be there (NEED=1 for a scribe alone): the artist reads more before its first turn
for i in $(seq 1 180); do curl -s 127.0.0.1:${SLIDES_PORT:-8830}/state | python3 -c "import json,sys; s=json.load(sys.stdin); sys.exit(0 if s.get('scribe') and len(s.get('agents') or {})>=int('${NEED:-2}') else 1)" && break; perl -e 'select(undef,undef,undef,1)'; done
EVERY=${EVERY:-6} SHOTS="${SHOTS:-}" node tools/film.cjs live "$SECS" "$NAME" > shots/$NAME.log 2>&1 &
perl -e 'select(undef,undef,undef,3)'
python3 tools/replay.py talks/$TALK.txt ${WPM:-150} --new --raw
perl -e 'select(undef,undef,undef,'${TAIL:-25}')'
curl -s 127.0.0.1:${SLIDES_PORT:-8830}/state
curl -s 127.0.0.1:${SLIDES_PORT:-8830}/stop >/dev/null
wait
cat shots/$NAME.log | tail -4
