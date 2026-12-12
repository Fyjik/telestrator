# Map data

`atlas.json.gz` holds the outlines the board's `map` draws from (see `scenes.py`), simplified and packed as hundredths of a degree.

| What | From | Licence |
|---|---|---|
| Countries (two levels of detail) | [Natural Earth](https://www.naturalearthdata.com/) 1:110m and 1:50m, by way of the [world-atlas](https://github.com/topojson/world-atlas) package | Natural Earth is in the public domain; world-atlas is ISC, © Michael Bostock |
| US states | US Census Bureau cartographic boundaries, by way of the [us-atlas](https://github.com/topojson/us-atlas) package | Census data is in the public domain; us-atlas is ISC, © Michael Bostock |
| Original cities | Natural Earth 1:110m populated places, with about forty added by hand | Public domain |
| Additional cities (`cities.json.gz`) | [Natural Earth 1:10m populated places, simple](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/), v5.1.2 | Public domain |

ISC licence, as it applies to the two packages: permission to use, copy, modify and distribute this software for any purpose with or without fee is granted, provided that the copyright notice and this permission notice appear in all copies. The software is provided "as is", without warranty of any kind.

## Rebuilding the city index

The board reads the bundled index with Python’s standard library. To regenerate it, download the [Natural Earth simple places ZIP](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_populated_places_simple.zip) and run these commands from the repository root in a development environment.

```sh
python -m pip install pyshp==3.1.14
python slides/maps/build_cities.py ne_10m_populated_places_simple.zip
```

The source ZIP for this build has SHA-256 `2963ee08f7743f13f37d5243acd77a2f7a510e26a36c7e04b920f1b381f2b251`. Each place can be found by name or qualified by state, province or country. The index marks ambiguous names so the board can ask for a more precise location. The original atlas takes precedence where it already made a choice.
