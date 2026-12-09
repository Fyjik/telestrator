#!/bin/bash
# tools/all.sh [NAME ...] -> every test suite, one at a time, with one line for each and the full output kept in shots/suite-NAME.log.
# By default against staging (stage/, port 8824), which must be running: cd stage && python3 server.py 8824. TELE_DIR and PORT choose another.
# A suite that fails is run once more by itself before it counts (depth and tutorial are known to fail only straight after another suite).
# None uses credits. Never run it while a rehearsal watcher is answering, or against the live server while he is using it.
HERE="$(cd "$(dirname "$0")/.." && pwd)"
export TELE_DIR="${TELE_DIR:-$HERE/stage}" PORT="${PORT:-8824}" SHOTS="${SHOTS:-0}"
ALL="props blocks flow hands play pause tutorial sound unasked room near offer coach followup notes xr pinches handswap second lineup lag depth wake opening company tales quiet moving"
[ $# -gt 0 ] && ALL="$*"
curl -s -m 3 "127.0.0.1:$PORT/state" > /dev/null || { echo "no server on port $PORT"; exit 2; }
mkdir -p "$TELE_DIR/shots"; bad=""; t00=$(date +%s)
for n in $ALL; do
  [ -f "$HERE/tools/$n.cjs" ] || { echo "?    $n (no such suite)"; continue; }
  log="$TELE_DIR/shots/suite-$n.log"; t0=$(date +%s)
  node "$HERE/tools/$n.cjs" > "$log" 2>&1; again=""
  if ! tail -3 "$log" | grep -q "all passed"; then cp "$log" "$log.first"; perl -e 'select(undef,undef,undef,4)'; node "$HERE/tools/$n.cjs" > "$log" 2>&1; again=" (second try)"; fi
  if tail -3 "$log" | grep -q "all passed"; then printf 'ok   %-10s %3d checks  %3ds%s\n' "$n" "$(grep -c '^ok ' "$log")" "$(( $(date +%s) - t0 ))" "$again"
  else printf 'FAIL %-10s %3d failed of %d  (%s)\n' "$n" "$(grep -c '^FAIL' "$log")" "$(grep -c '^ok \|^FAIL' "$log")" "$log"; grep '^FAIL\|^ERRORS' "$log" | head -6 | cut -c1-220 | sed 's/^/       /'; bad="$bad $n"; fi
done
echo "$(( ($(date +%s) - t00) / 60 )) min. ${bad:+FAILED:$bad}${bad:-all suites passed}"
[ -z "$bad" ]
