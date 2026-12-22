#!/bin/sh
# Stops the live slides: tells the author to stop, then ends the server and the public link.
curl -s -m 2 http://127.0.0.1:8830/stop > /dev/null
sleep 1
pkill -f "cloudflared tunnel --url http://127.0.0.1:8830"
lsof -ti tcp:8830 -sTCP:LISTEN 2> /dev/null | xargs kill 2> /dev/null   # this board only: another copy on another port is left alone
rm -f "$(dirname "$0")/link.txt"
echo stopped
