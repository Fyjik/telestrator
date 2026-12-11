#!/bin/bash
# tools/icon.sh "QUERY" [N] : icons and small pictograms for the board, from the public Iconify sets (line icons: Phosphor, Tabler, Lucide; pictures: Game Icons;
# colour pictograms: Fluent Emoji Flat, Twemoji, OpenMoji). Prints JSON: for each, its name, "style" (line | solid | colour), its viewBox, and "svg": the inside of the icon,
# ready to sit in your own art as <g transform='translate(X Y) scale(S)' stroke='sky' fill='none'>SVG</g> (line) or fill='coral' (solid). Colour pictograms keep their colours.
# The pen draws them stroke by stroke like anything else. Only these sets are searched; nothing is kept.
Q="$1"; N="${2:-6}"
[ -z "$Q" ] && { echo 'usage: tools/icon.sh "QUERY" [N]'; exit 1; }
. "$(dirname "$0")/py.sh"
"$PY" -I - "$Q" "$N" <<'PY'
import json, re, sys, urllib.request, urllib.parse
q, n = sys.argv[1], int(sys.argv[2])
SETS = 'ph,tabler,lucide,game-icons,fluent-emoji-flat,twemoji,openmoji'
get = lambda u: json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'slides-board/1'}), timeout=10).read())
try:
    names = get('https://api.iconify.design/search?' + urllib.parse.urlencode({'query': q, 'limit': 64, 'prefixes': SETS})).get('icons', [])
except Exception as e:
    print(json.dumps({'error': 'icon search failed: %s' % str(e)[:80]})); sys.exit()
seen, pick = set(), []
for nm in names:      # a spread across sets: at most two from one set
    pre = nm.split(':')[0]
    if sum(1 for p in pick if p.startswith(pre + ':')) < 2:
        pick.append(nm)
    if len(pick) >= n: break
out = []
by = {}
for nm in pick:
    by.setdefault(nm.split(':')[0], []).append(nm.split(':')[1])
for pre, ics in by.items():
    try:
        d = get('https://api.iconify.design/%s.json?icons=%s' % (pre, ','.join(ics)))
    except Exception:
        continue
    for ic in ics:
        v = d.get('icons', {}).get(ic)
        if not v: continue
        body = v['body']
        if '<defs' in body or 'url(#' in body or '<image' in body: continue
        colour = bool(re.search(r'fill="#|stroke="#', body))
        body = re.sub(r'\s(fill|stroke)="currentColor"', '', body).replace('"', "'")
        style = 'colour' if colour else ('line' if 'stroke' in body else 'solid')
        w, h = v.get('width', d.get('width', 24)), v.get('height', d.get('height', 24))
        out.append({'name': pre + ':' + ic, 'style': style, 'viewBox': '0 0 %s %s' % (w, h), 'svg': body if len(body) < 6000 else body[:0] + '(too long; skip)'})
print(json.dumps(out, ensure_ascii=False))
PY
