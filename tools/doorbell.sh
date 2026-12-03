#!/bin/sh
# tools/doorbell.sh -> waits until the glasses ring for a watcher (wake.flag appears) or the server stops, then says which and ends.
# A Claude session runs this in the background while the server is up; when it ends, the session starts fresh watchers and runs it again.
cd "$(dirname "$0")/.." || exit 1
while :; do
  if [ -f wake.flag ]; then echo "RING: $(cat wake.flag)"; exit 0; fi
  if ! pgrep -f "server.py 8822" > /dev/null; then echo "SERVER STOPPED"; exit 0; fi
  sleep 2
done
