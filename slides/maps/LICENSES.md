# Map data

`atlas.json.gz` holds the outlines the board's `map` draws from (see `scenes.py`), simplified and packed as hundredths of a degree.

| What | From | Licence |
|---|---|---|
| Countries (two levels of detail) | [Natural Earth](https://www.naturalearthdata.com/) 1:110m and 1:50m, by way of the [world-atlas](https://github.com/topojson/world-atlas) package | Natural Earth is in the public domain; world-atlas is ISC, © Michael Bostock |
| US states | US Census Bureau cartographic boundaries, by way of the [us-atlas](https://github.com/topojson/us-atlas) package | Census data is in the public domain; us-atlas is ISC, © Michael Bostock |
| Original cities | Natural Earth 1:110m populated places, with about forty added by hand | Public domain |
| Additional cities (`cities.json.gz`) | [Natural Earth 1:10m populated places, simple](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/), v5.1.2 | Public domain |
| State-qualified US places and New England towns (same index) | [US Census Bureau Gazetteer, 2025](https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html), Places and County Subdivisions | Public domain |

ISC licence, as it applies to the two packages: permission to use, copy, modify and distribute this software for any purpose with or without fee is granted, provided that the copyright notice and this permission notice appear in all copies. The software is provided "as is", without warranty of any kind.

## Rebuilding the city index

The board reads the bundled index offline with Python’s standard library. To regenerate it, download these three ZIPs and run the commands below from the repository root in a development environment.

| Source | SHA-256 |
|---|---|
| [Natural Earth](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_populated_places_simple.zip) | `2963ee08f7743f13f37d5243acd77a2f7a510e26a36c7e04b920f1b381f2b251` |
| [Places](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_place_national.zip) | `49644173a453469d9bd77fb7a493b027f87567e209edaf2078aac7543ac2ee29` |
| [County subdivisions](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_cousubs_national.zip) | `5e498edbf27e2426ec6661415851ea42c6a635f3cc3a2b79eccc2c3c19b2892e` |

```sh
python -m pip install pyshp==3.1.14
python slides/maps/build_cities.py ne_10m_populated_places_simple.zip 2025_Gaz_place_national.zip 2025_Gaz_cousubs_national.zip
```

Natural Earth names can be qualified by state, province or country. Ambiguous names prompt for a more precise location. The original atlas takes precedence where it already made a choice. Census data supplements state-qualified lookups only, by full state name or postal abbreviation. These points locate modern communities, with no claim to pinpoint a historical event.
