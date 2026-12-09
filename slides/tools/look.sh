#!/bin/bash
# tools/look.sh SRC [x y w h] -> a picture (a file, pic/NAME or ref/DECK/N), or a region of it in fractions, enlarged with a grid labelled in fractions of the whole picture. Prints the path to Read. About two seconds.
cd "$(dirname "$0")/.." && node tools/look.cjs "$@"
