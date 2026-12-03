#!/bin/sh
# tools/draw.sh <look-id> < drawing.json   -> sends the drawing for that look to the glasses.
exec curl -s -m 40 -X POST --data-binary @- -H 'Content-Type: application/json' "http://127.0.0.1:${TELE_PORT:-8822}/draw?look=$1"
