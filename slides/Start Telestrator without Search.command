#!/bin/zsh
cd -- "${0:A:h}" || exit 1
exec "./Start Telestrator.command" --no-search "$@"
