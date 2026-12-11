#!/bin/bash
# tools/picture.sh "what, by its proper name" [n] -> looks up a real picture (the lead picture of the best Wikipedia article; n = 1, 2.. for the next best article) and prints
# where it is kept, so that you can look at it (Read the "file") before you show it: {"found":true,"src":"pic/p-....jpg","file":"/.../pictures/p-....jpg","what":"article title","credit":"...","others":[...]}
# tools/picture.sh "QUERY" [n] commons  searches all of Wikimedia Commons instead (photographs, diagrams, maps, engravings, scans): wider, for when the article's lead picture is not the one you need.
# To show it: {"op":"add","kind":"image","id":"im","src":"pic/p-....jpg","credit":"...","caption":"..."}. Only the search words leave the Mac.
. "$(dirname "$0")/py.sh"
"$PY" - "$1" "${2:-0}" "${SLIDES_PORT:-8830}" "${3:-}" <<'PY'
import sys, json, urllib.request, urllib.parse
q, n, port, where = sys.argv[1:5]
print(urllib.request.urlopen('http://127.0.0.1:%s/picture?%s' % (port, urllib.parse.urlencode({'q': q, 'n': n, 'where': where})), timeout=20).read().decode())
PY
