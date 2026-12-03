#!/bin/sh
# tools/recall.sh "words"  -> what has been asked and answered before that matches those words, from the permanent journal (newest and best matches first).
# With no words: the latest exchanges. Use it to build on an earlier lesson or to avoid repeating one.
exec curl -s -m 10 -G --data-urlencode "q=$1" "http://127.0.0.1:${TELE_PORT:-8822}/recall"
