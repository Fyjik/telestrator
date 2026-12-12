"""Rebuild the bundled city index from Natural Earth's populated places (see LICENSES.md)."""

import gzip
import json
from pathlib import Path
import sys

import shapefile   # pyshp is only needed to regenerate the file

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scenes import city_key


def build(source):
    index = {}
    with shapefile.Reader(source) as places:
        for r in places.iterRecords():
            point = [round(r['longitude'], 4), round(r['latitude'], 4)]
            for name in {r['name'], r['nameascii']} - {''}:
                for suffix in {'', r['adm1name'], r['adm0name']}:
                    key = city_key(name + ' ' + suffix)
                    if index.setdefault(key, point) != point:
                        index[key] = None  # keep the ambiguity, never pick the first namesake
    return index


if __name__ == '__main__':
    data = json.dumps(build(sys.argv[1]), separators=(',', ':'), sort_keys=True).encode()
    with gzip.GzipFile(str(Path(__file__).with_name('cities.json.gz')), 'wb', mtime=0) as out:
        out.write(data)
