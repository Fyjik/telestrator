#!/bin/sh
# Boots the Telestrator: the server on this Mac and a public link for the glasses. Prints the link and writes it to link.txt.
# Safe to run twice. The watchers are not started here: a Claude session starts those (see CLAUDE.md, "Booting it up").
cd "$(dirname "$0")" || exit 1
T="cloudflared tunnel --url http://127.0.0.1:8822"
pgrep -f "server.py 8822" > /dev/null || (nohup python3 server.py 8822 > server.log 2>&1 & P=$!; command -v caffeinate > /dev/null && exec nohup caffeinate -i -w $P > /dev/null 2>&1 &)   # the Mac stays awake for as long as the server runs
link() { grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' tunnel.log 2> /dev/null | head -1; }
if ! pgrep -f "$T" > /dev/null; then
  for i in 1 2 3 4 5; do
    : > tunnel.log
    (nohup $T > tunnel.log 2>&1 &)
    n=0; while [ $n -lt 40 ] && [ -z "$(link)" ] && pgrep -f "$T" > /dev/null; do sleep 0.5; n=$((n + 1)); done   # the link usually appears within five seconds
    if [ -n "$(link)" ]; then
      n=0; while [ $n -lt 20 ] && ! grep -q "Registered tunnel connection" tunnel.log; do sleep 0.5; n=$((n + 1)); done   # ...and works once the tunnel has registered
      break
    fi
    pkill -f "$T"   # quick links are sometimes refused for a while: wait and try again
    sleep $((i * 15))
  done
fi
U=$(link)
if [ -z "$U" ]; then echo "no link: the tunnel would not start (see tunnel.log)"; exit 1; fi
n=0; while [ $n -lt 20 ] && ! curl -s -m 2 http://127.0.0.1:8822/state > /dev/null; do sleep 0.5; n=$((n + 1)); done
echo "$U" > link.txt
: > crumbs.log
rm -f wake.flag
echo "$U"
V=$(sleep 2; curl -s -m 2 http://127.0.0.1:8822/state | python3 -c "import sys,json; print(json.load(sys.stdin).get('voice','ok'))" 2> /dev/null)
[ -z "$V" ] || [ "$V" = ok ] || echo "VOICE PROBLEM: $V"   # the ElevenLabs key is out of credit or refused: answers would be spoken in the Mac's voice. Tell him before he puts the glasses on.
