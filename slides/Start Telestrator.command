#!/bin/zsh -l
cd -- "${0:A:h}/tom" || exit 1
exec python3 -B tom.py --open "$@"
