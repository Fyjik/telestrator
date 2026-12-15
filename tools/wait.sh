#!/bin/sh
# tools/wait.sh NAME [seconds]  -> waits for the next look from the glasses and prints it as JSON ({"none":true} if nothing came, {"stop":true} to finish).
# NAME is this watcher's own name (A, B, ...): each watcher has its own numbered pictures, so give the same name every time.
# If the server is still starting, it tries again for a few seconds.
exec curl -s -m 600 --retry 8 --retry-connrefused --retry-delay 1 "http://127.0.0.1:${TELE_PORT:-8822}/next?who=${1:-solo}&stream=1&wait=${2:-165}"
