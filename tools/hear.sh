#!/bin/sh
# tools/hear.sh [seconds]  -> what was said near the glasses in the last so many seconds (default 20, up to 70), written down on request: {"said":"..."} or {"none":true,...}.
# While the glasses are in use, talk is already written down as it happens; this reaches the sound still on the glasses that was not.
exec curl -s -m 25 "http://127.0.0.1:${TELE_PORT:-8822}/hear?secs=${1:-20}"
