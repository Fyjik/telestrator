#!/bin/sh
# tools/draw.sh LOOK < lines   -> what you write happens for that look: a line of words is spoken, a line of JSON is drawn. A last line "done" closes the answer.
exec python3 "$(dirname "$0")/lines.py" "$1"
