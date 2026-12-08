#!/bin/sh
# Stops the live slides: tells any scribe to stop, then ends the server and the public link.
curl -s -m 2 http://127.0.0.1:8830/stop > /dev/null
sleep 1
pkill -f "cloudflared tunnel --url http://127.0.0.1:8830"
pkill -f "slides/server.py"
rm -f "$(dirname "$0")/link.txt"
echo stopped
