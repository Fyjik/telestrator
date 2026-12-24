#!/bin/sh
# Starts the live slides: the server on this Mac (http://127.0.0.1:8830, the address to open on the laptop that presents).
#   ./start.sh          the server only
#   ./start.sh link     also a public link (for a phone, or a screen that is not this Mac); printed and kept in link.txt.
#                       With an ElevenLabs key on this Mac the link listens through ElevenLabs (about 1,400 credits an hour, at most two hours a day): a phone's
#                       own speech recognition drops words in a room full of people. SLIDES_STT_PUBLIC=0 ./start.sh link keeps to the phone's own.
# The author is not started here: go.py, tools/codex.sh or a Claude session does that (see CLAUDE.md in the folder above, "Telestrator Slides").
cd "$(dirname "$0")" || exit 1
[ "$1" = link ] && [ -s ../elevenlabs.key ] && export SLIDES_STT_PUBLIC="${SLIDES_STT_PUBLIC:-1}"
curl -s -m 2 http://127.0.0.1:8830/state > /dev/null || (nohup python3 "$PWD/server.py" > server.log 2>&1 &)
n=0; while [ $n -lt 20 ] && ! curl -s -m 2 http://127.0.0.1:8830/state > /dev/null; do sleep 0.5; n=$((n + 1)); done
echo "http://127.0.0.1:8830"
[ "$1" = link ] || exit 0
T="cloudflared tunnel --url http://127.0.0.1:8830"
link() { grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' tunnel.log 2> /dev/null | head -1; }
if ! pgrep -f "$T" > /dev/null; then
  for i in 1 2 3; do
    : > tunnel.log
    (nohup $T > tunnel.log 2>&1 &)
    n=0; while [ $n -lt 40 ] && [ -z "$(link)" ] && pgrep -f "$T" > /dev/null; do sleep 0.5; n=$((n + 1)); done
    if [ -n "$(link)" ]; then n=0; while [ $n -lt 20 ] && ! grep -q "Registered tunnel connection" tunnel.log; do sleep 0.5; n=$((n + 1)); done; break; fi
    pkill -f "$T"; sleep $((i * 15))
  done
fi
U=$(link); [ -n "$U" ] || { echo "no link: the tunnel would not start (see tunnel.log)"; exit 1; }
[ "$SLIDES_STT_PUBLIC" = 1 ] && U="$U/?stt=live"
echo "$U" > link.txt; echo "$U"
