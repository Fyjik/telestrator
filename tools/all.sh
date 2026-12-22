#!/bin/bash
# tools/all.sh [NAME ...] -> every browser suite, one at a time, with one line for each and the full output kept in shots/suite-NAME.log.
# Against a server started from this folder first: python3 server.py 8824. TELE_DIR and PORT choose another copy.
# They share tools/harness.cjs, which finds Playwright and the emulated headset (IWER). A suite that fails is run once more by itself before it counts,
# and the last line names it. None uses credits. Never run it while a rehearsal watcher is answering, or against the live server while he is using it.
HERE="$(cd "$(dirname "$0")/.." && pwd)"
export TELE_DIR="${TELE_DIR:-$HERE}" PORT="${PORT:-8824}" SHOTS="${SHOTS:-0}"
# The first four need a server that no watcher has called in the last two minutes and with no question queued.
ALL="opening wake walk stream props drawn blocks flow play company tutorial sound room instrument unasked offer coach followup notes pinches quiet barge xr handswap lineup lag depth encode moving voice handsfree"
[ $# -gt 0 ] && ALL="$*"
curl -s -m 3 "127.0.0.1:$PORT/state" > /dev/null || { echo "no server on port $PORT"; exit 2; }
mkdir -p "$TELE_DIR/shots"; bad=""; twice=""; t00=$(date +%s)
for n in $ALL; do
  [ -f "$HERE/tools/$n.cjs" ] || { echo "?    $n (no such suite)"; bad="$bad $n"; continue; }
  log="$TELE_DIR/shots/suite-$n.log"; t0=$(date +%s); again=""
  node "$HERE/tools/$n.cjs" > "$log" 2>&1; good=$?
  if [ $good != 0 ]; then cp "$log" "$log.first"; sleep 4; node "$HERE/tools/$n.cjs" > "$log" 2>&1; good=$?; again=" (second try)"; twice="$twice $n"; fi
  if [ $good = 0 ]; then printf 'ok   %-10s %3d checks  %3ds%s\n' "$n" "$(grep -c '^ok ' "$log")" "$(( $(date +%s) - t0 ))" "$again"
  else printf 'FAIL %-10s %3d failed of %d  (%s)\n' "$n" "$(grep -c '^FAIL' "$log")" "$(grep -c '^ok \|^FAIL' "$log")" "$log"; grep '^FAIL' "$log" | head -6 | cut -c1-220 | sed 's/^/       /'; bad="$bad $n"; fi
done
[ -z "$bad" ] && end="all suites passed" || end="FAILED:$bad"
echo "$(( ($(date +%s) - t00) / 60 )) min. $end${twice:+. Needed a second try:$twice}"
[ -z "$bad" ]
