#!/bin/bash
# tools/sample.sh NAME [PORT] : one sample video of the board drawing itself to a real recording.
# Needs voice/samples/NAME.m4a and NAME.words.json (tools/timed.py's input). Starts a clean board server on PORT (8836),
# records the board (tools/record.cjs) while tools/timed.py plays the words in real time, then lays the recording's own audio
# under it, t=0 on t=0, into voice/samples/out/NAME.mp4 (H.264, AAC, 1080p, faststart). The board trails the voice by the hands'
# thinking time, as it does live; nothing is shifted to hide that. CAPTION=1 adds a quiet line for the last second. CAP=1 shows the heard words along the foot
# (off by default, as on the live page; for synthetic-voice reruns only).
# The two hands are started by whoever runs this (see CLAUDE.md, "Starting it", with SLIDES_PORT=PORT); it waits for both, or for one author alone.
cd "$(dirname "$0")/.." || exit 1
NAME="$1"; PORT="${2:-8836}"; S=${SAMPLES:-../voice/samples}; OUT=$S/out
[ -n "$NAME" ] && [ -f "$S/$NAME.m4a" ] && [ -f "$S/$NAME.words.json" ] || { echo "usage: tools/sample.sh NAME [PORT]  (needs $S/NAME.m4a and NAME.words.json)"; exit 1; }
mkdir -p "$OUT"; T0="$OUT/.$NAME.t0"; VID="$OUT/.$NAME.board.mp4"; rm -f "$T0" "$VID"
lsof -ti tcp:"$PORT" -sTCP:LISTEN | xargs kill 2>/dev/null; perl -e 'select(undef,undef,undef,1)'
# blind by default, as a talk usually is: no references unless SLIDES_REFS names a folder of the speaker's own material (his slides, say). Never the talk's transcript: the board hears it only as it is said
[ -z "$SLIDES_REFS" ] && { SLIDES_REFS="$OUT/.norefs"; mkdir -p "$SLIDES_REFS"; }; export SLIDES_REFS
SLIDES_PORT=$PORT nohup python3 server.py "$PORT" > "$OUT/$NAME.server.log" 2>&1 &
SERVER=$!
for i in $(seq 1 40); do curl -s "127.0.0.1:$PORT/state" >/dev/null && break; perl -e 'select(undef,undef,undef,.25)'; done
echo "board up on port $PORT. WAITING FOR THE HANDS: start the scribe and the artist (or one author) now, with SLIDES_PORT=$PORT in their turn.sh commands."
T0FILE="$T0" node tools/record.cjs "$PORT" "$VID" > "$OUT/$NAME.record.log" 2>&1 &
REC=$!
T0FILE="$T0" python3 tools/timed.py "$PORT" "$NAME" || { kill $REC $SERVER 2>/dev/null; exit 1; }
wait $REC; cat "$OUT/$NAME.record.log"
[ -f "$VID" ] || { echo "no recording"; kill $SERVER 2>/dev/null; exit 1; }
/opt/homebrew/bin/ffmpeg -v error -y -i "$VID" -i "$S/$NAME.m4a" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -movflags +faststart "$OUT/$NAME.mp4" && rm -f "$VID" "$T0"
[ -z "$KEEP_SERVER" ] && kill $SERVER 2>/dev/null
echo "$(cd "$OUT" && pwd)/$NAME.mp4"
