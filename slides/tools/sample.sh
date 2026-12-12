#!/bin/bash
# tools/sample.sh NAME [PORT] : one sample video of the board drawing itself to a real recording.
# Needs voice/samples/NAME.m4a and NAME.words.json (tools/timed.py's input). Starts a clean board server on PORT (8836),
# records the board (tools/record.cjs) while tools/timed.py plays the words in real time, then lays the recording's own audio
# under it, t=0 on t=0, into voice/samples/out/NAME.mp4 (H.264, AAC, 1080p, faststart). The board trails the voice by the hands'
# thinking time, as it does live; nothing is shifted to hide that. CAPTION=1 adds a quiet line for the last second. CAP=1 shows the heard words along the foot
# (off by default, as on the live page; for synthetic-voice reruns only).
# The hand is started by whoever runs this (see CLAUDE.md, "Starting it", with SLIDES_PORT=PORT), and this waits for it. Or TOM=1 brings its own:
# the streaming author (tom/tom.py), on TOM_MODEL if given (gpt-6.2-sol unless said; gpt-6.2-astra), with public look-ups unless TOM_SEARCH=0.
cd "$(dirname "$0")/.." || exit 1
NAME="$1"; PORT="${2:-8836}"; S=${SAMPLES:-../voice/samples}; OUT=$S/out
[ -n "$NAME" ] && [ -f "$S/$NAME.m4a" ] && [ -f "$S/$NAME.words.json" ] || { echo "usage: tools/sample.sh NAME [PORT]  (needs $S/NAME.m4a and NAME.words.json)"; exit 1; }
mkdir -p "$OUT"; T0="$OUT/.$NAME.t0"; VID="$OUT/.$NAME.board.mp4"; rm -f "$T0" "$VID"
lsof -ti tcp:"$PORT" -sTCP:LISTEN | xargs kill 2>/dev/null; perl -e 'select(undef,undef,undef,1)'
# blind by default, as a talk usually is: no references unless SLIDES_REFS names a folder of the speaker's own material (his slides, say). Never the talk's transcript: the board hears it only as it is said
if [ -n "$TOM" ]; then
  nohup python3 -Bu tom/tom.py --port "$PORT" --log "$(cd "$OUT" && pwd)/$NAME.tom.jsonl" ${TOM_MODEL:+--model "$TOM_MODEL"} ${TOM_LOOK:+--opening-look "$TOM_LOOK"} ${SLIDES_REFS:+--refs "$SLIDES_REFS"} $([ "$TOM_SEARCH" = 0 ] && echo --no-search) > "$OUT/$NAME.server.log" 2>&1 &
else
  [ -z "$SLIDES_REFS" ] && { SLIDES_REFS="$OUT/.norefs"; mkdir -p "$SLIDES_REFS"; }; export SLIDES_REFS
  SLIDES_PORT=$PORT nohup python3 server.py "$PORT" > "$OUT/$NAME.server.log" 2>&1 &
fi
SERVER=$!
stop_board() { lsof -ti tcp:"$PORT" -sTCP:LISTEN | xargs kill 2>/dev/null; perl -e 'select(undef,undef,undef,.6)'; kill $SERVER 2>/dev/null; }   # the board first: tom.py then closes its Codex session and leaves by itself
for i in $(seq 1 80); do curl -s "127.0.0.1:$PORT/state" >/dev/null && break; perl -e 'select(undef,undef,undef,.25)'; done
# PICK_APPROACH=formal|playful|pictures|motion|notes and/or PICK_LOOK=NAME: as if the speaker had picked that starting look in the chooser on the opening page (told to the author as their preference, not pinned)
if [ -n "$PICK_LOOK$PICK_APPROACH" ]; then
  python3 -c 'import json,sys; print(json.dumps(dict(look=sys.argv[1], approach=sys.argv[2])))' "$PICK_LOOK" "$PICK_APPROACH" |
    curl -fsS --data-binary @- "127.0.0.1:$PORT/note" >/dev/null
fi
[ -n "$TOM" ] && echo "board up on port $PORT with the streaming author." || echo "board up on port $PORT. WAITING FOR THE HAND: start the author now, with SLIDES_PORT=$PORT in its turn.sh commands."
T0FILE="$T0" node tools/record.cjs "$PORT" "$VID" > "$OUT/$NAME.record.log" 2>&1 &
REC=$!
T0FILE="$T0" python3 tools/timed.py "$PORT" "$NAME" || { kill $REC 2>/dev/null; stop_board; exit 1; }
wait $REC; cat "$OUT/$NAME.record.log"
[ -f "$VID" ] || { echo "no recording"; stop_board; exit 1; }
/opt/homebrew/bin/ffmpeg -v error -y -i "$VID" -i "$S/$NAME.m4a" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -movflags +faststart "$OUT/$NAME.mp4" && rm -f "$VID" "$T0"
[ -z "$KEEP_SERVER" ] && stop_board
echo "$(cd "$OUT" && pwd)/$NAME.mp4"
