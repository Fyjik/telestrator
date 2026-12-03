#!/bin/sh
# tools/zoom.sh LOOK_ID u v [width]  -> the same picture again, closer, round the spot [u, v] (the picture's own unit; width is how much of the picture's width to show, default 0.3).
# Prints {"picture": path, "shows": {"u":[..],"v":[..]}, "finer": true|false}: finer means it was cut from the camera's full-size frame and holds detail the first picture did not.
exec curl -s -m 15 "http://127.0.0.1:${TELE_PORT:-8822}/zoom?look=$1&u=$2&v=$3&w=${4:-0.3}"
