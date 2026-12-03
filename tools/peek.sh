#!/bin/sh
# tools/peek.sh NAME [seconds_ago]  -> a picture of what he is looking at right now (or, given a number up to 60, what he was looking at that many seconds ago),
# printed as a look (JSON), or {"none":true,...}. The picture is a view of its own with its own look id: positions read off it go with that id (draw.sh THAT_ID).
exec curl -s -m 20 "http://127.0.0.1:${TELE_PORT:-8822}/peek?who=${1:-solo}&ago=${2:-0}&wait=6"
