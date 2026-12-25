# Changelog

## 0.1.2

- Added a Google Colab notebook: maps and data for any place, with nothing to install.
  No code changes.

## 0.1.1

- Added a logo, the author and links to the GitHub repository. No code changes.

## 0.1.0

First release.

- `basins()` loads HydroBASINS by region and level (1 to 12), with or without lakes.
- `rivers()` loads HydroRIVERS by region.
- Clip either one with `bbox` or your own polygon; `exact=True` cuts at the edge.
- Files download once and are checked against the server's checksum.
