#!/bin/sh
# Shuts the Telestrator down: tells any watchers to finish, then stops the server and the public link.
cd "$(dirname "$0")" || exit 1
for i in 1 2 3; do curl -s -m 3 http://127.0.0.1:8822/stop > /dev/null 2>&1; sleep 2; done
pkill -f "tools/live.cjs" 2> /dev/null
pkill -f "server.py 8822" 2> /dev/null
lsof -ti tcp:8822 2> /dev/null | xargs kill 2> /dev/null   # whatever else is serving the port, however it was started
pkill -f "cloudflared tunnel --url http://127.0.0.1:8822" 2> /dev/null
rm -f link.txt wake.flag
echo "stopped"
