"""Rebuild the bundled gazetteer from Natural Earth and US Census ZIPs (see LICENSES.md)."""

import csv
import gzip
import io
import json
from pathlib import Path
import re
import sys
import zipfile

import shapefile   # pyshp is only needed to regenerate the file

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scenes import city_key


def add(index, name, point):
    key = city_key(name)
    if index.setdefault(key, point) != point:
        index[key] = None  # never pick the first namesake


def census(source):
    with zipfile.ZipFile(source) as z, z.open(z.namelist()[0]) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig'), delimiter='|')


STATES = {
    'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona',
    'AR': 'Arkansas', 'CA': 'California', 'CO': 'Colorado',
    'CT': 'Connecticut', 'DE': 'Delaware', 'DC': 'District of Columbia', 'FL': 'Florida',
    'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho',
    'IL': 'Illinois', 'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas',
    'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
    'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi',
    'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada',
    'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
    'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma',
    'OR': 'Oregon', 'PA': 'Pennsylvania', 'PR': 'Puerto Rico', 'RI': 'Rhode Island',
    'SC': 'South Carolina', 'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas',
    'UT': 'Utah', 'VT': 'Vermont', 'VA': 'Virginia',
    'WA': 'Washington', 'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming',
}


def coordinates(row):
    return [round(float(row[k]), 4) for k in ('INTPTLONG', 'INTPTLAT')]


def us_places(places, subdivisions):
    index = {}
    for r in census(places):
        name = re.sub(r' (?:CDP|city and borough|city|town|village|municipality|borough|corporation|'
                      r'comunidad|zona urbana|urban county|(?:unified|consolidated|metropolitan|metro) government)'
                      r'(?: \(balance\))?$', '', r['NAME'])
        add(index, name + ' ' + r['USPS'], coordinates(r))
    # New England towns are county subdivisions. Prefer the town centre
    # listed in Places when both have the same name.
    for r in census(subdivisions):
        if r['USPS'] in ('CT', 'MA', 'ME', 'NH', 'RI', 'VT') and r['FUNCSTAT'] == 'A' and r['NAME'].endswith(' town'):
            key = city_key(r['NAME'][:-5] + ' ' + r['USPS'])
            index.setdefault(key, coordinates(r))
    for key, point in index.items():
        name, code = key.rsplit(' ', 1)
        yield name, code, STATES[code.upper()].lower(), point


def build(source, places, subdivisions):
    index = {}
    with shapefile.Reader(source) as earth:
        for r in earth.iterRecords():
            point = [round(r['longitude'], 4), round(r['latitude'], 4)]
            for name in {r['name'], r['nameascii']} - {''}:
                for suffix in {'', r['adm1name'], r['adm0name']}:
                    add(index, name + ' ' + suffix, point)
    # Only qualified US names. A town in Texas mustn't steal Paris from France.
    for name, code, state, point in us_places(places, subdivisions):
        chosen = index.setdefault(name + ' ' + state, point)
        index.setdefault(name + ' ' + code, chosen)
    return index


if __name__ == '__main__':
    data = json.dumps(build(*sys.argv[1:]), separators=(',', ':'), sort_keys=True).encode()
    with gzip.GzipFile(str(Path(__file__).with_name('cities.json.gz')), 'wb', mtime=0) as out:
        out.write(data)
