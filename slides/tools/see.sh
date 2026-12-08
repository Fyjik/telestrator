#!/bin/bash
# tools/see.sh [NAME] -> prints the path of a picture of the board as it stands now (Read it to look). About two seconds.
cd "$(dirname "$0")/.." && node tools/see.cjs "${1:-now}"
