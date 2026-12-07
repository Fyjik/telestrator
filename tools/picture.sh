#!/bin/sh
# tools/picture.sh "a thing in a few words" [n]  -> up to n (default 2, at most 3) reference pictures of it: the lead picture of the best-matching Wikipedia articles (free licences).
# Prints {"pictures":[{"pic","file","title","about","credit"}]}. Read a file to look at it; show one with {"type":"picture","pic":"..."}. Only the words leave the Mac:
# name the thing, never a person, a place he lives or anything that identifies him.
exec curl -s -m 20 -G "http://127.0.0.1:${TELE_PORT:-8822}/picture" --data-urlencode "q=$1" --data-urlencode "n=${2:-2}"
