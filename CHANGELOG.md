# Changelog

All notable changes to this dataset are documented here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/); the
version number tracks the published data snapshot, not the build script.

## [1.0.0] — 2026-12-01

### Added
- `data/compatibility-long.csv` — 304 rows (part × machine series × model code),
  including `universal_fit` and `placeholder` flags.
- `data/parts.csv` — 34 parts with `dim_outer_mm` / `dim_inner_mm` /
  `dim_thickness_mm` / `dim_height_mm`, the source specification key
  (`dim_source_key`) and the untouched specification text (`specs_json`).
- `data/machines.csv` — 35 machine series with model codes and part counts.
- `data/compatibility.json` — upstream payload, verbatim.
- `scripts/build_dataset.py` — generator (conservative dimension extraction;
  unreadable values are left blank on purpose).

### Notes
- 16 of 34 parts carry a confidently parsed outer diameter; the rest keep their
  numbers only in `specs_json`. This is intentional — a wrong number in a
  published dataset costs more than an empty cell.
- Silicone and moulded parts are hand-measured; allow ±1–2 mm.
- Aftermarket parts only. No OEM part numbers, no prices history, no ratings.
