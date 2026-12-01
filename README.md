# Espresso Machine Parts Compatibility & Dimensions

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24708484.svg)](https://doi.org/10.5281/zenodo.24708484)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

Machine-to-part fitment for **aftermarket** espresso replacement parts, published by
[PartFixLab](https://partfixlab.com).

> **35 machine series** (34 with real model codes) · **34 parts** · **304** rows (part × machine series × model code)
> Dimensions in millimetres · USD prices · snapshot date in `as_of`

This dataset exists because the same question gets answered wrong everywhere:
*"Will this 54 mm gasket fit my Breville?"* — where "54 mm" is the group head size,
not the gasket size, and where De'Longhi's three 51 mm platforms use three
different seals. Everything here is **declared by the seller**, not inferred.

## Files

| File | Rows | What it is |
|---|---|---|
| `data/compatibility-long.csv` | 304 | **Start here.** One row per part × machine series × model code |
| `data/parts.csv` | 34 | One row per part, with dimensions and raw specification text |
| `data/machines.csv` | 35 | One row per machine series, with model codes and part count |
| `data/compatibility.json` | — | The upstream payload, verbatim (nested `machines` / `parts` / `fits`) |

## Key fields

**`compatibility-long.csv`**

| Field | Meaning |
|---|---|
| `part_slug`, `part_name`, `part_type` | Part identity; `part_slug` matches the product URL |
| `machine_brand`, `machine_series`, `family` | Machine identity (`family` is `breville` / `delonghi` / `e61` / `other`) |
| `model_code` | The code stamped on the machine (e.g. `BES870`, `EC680`). **Check this, not the brand** |
| `placeholder` | `true` when the machine row carries no real model code (`Contact Support`) — exclude these from analysis |
| `universal_fit` | `true` for barista tools not tied to one machine (WDT tools, mats, trays) |
| `fits_declared_by` | Always `seller`. No third-party verification is implied |
| `dim_outer_mm` / `dim_inner_mm` / `dim_thickness_mm` / `dim_height_mm` | Verified dimensions, blank when not confidently parseable |
| `dim_source_key` | Which specification key the numbers came from, for auditing |
| `specs_json` | The original specification text, untouched — use this when in doubt |
| `not_compatible_with` | Exclusions **explicitly stated by the seller**. Absence means "not declared", not "guaranteed" |
| `price_usd`, `product_url`, `machine_url`, `as_of` | Snapshot price (not live), product page, machine page, snapshot date |

## Data policy (please read before using the numbers)

1. **Nothing is inferred or merged.** A machine appears only if the part's
   `compatible_models` field lists it. Missing machine ≠ incompatible machine.
2. **Dimensions are extracted conservatively.** A value is published only when the
   specification key is a recognised linear dimension *and* the value starts with
   `<number> mm`. Cells stay empty otherwise — inches, needle counts, package
   sizes and cut-out diameters are deliberately dropped rather than guessed.
3. **Soft parts vary.** Silicone gaskets and moulded parts are hand-measured and
   can differ by **1–2 mm**. Allow for that tolerance.
4. **Aftermarket, not OEM.** Brand and model names are trademarks of their owners
   and appear only to indicate compatibility. PartFixLab is not affiliated with,
   or endorsed by, any machine manufacturer. **No OEM part numbers are published**
   because none have been cross-verified.
5. `placeholder = true` rows exist only so the site's machine pages do not 404.
   Drop them from any statistics.

## Citation

If you use this dataset, please cite it as:

> PartFixLab. (2026). *Espresso Machine Parts Compatibility & Dimensions*
> (v1.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24708484

BibTeX:

```bibtex
@dataset{partfixlab_compat_2026,
  author    = {{PartFixLab}},
  title     = {Espresso Machine Parts Compatibility \& Dimensions},
  year      = {2026},
  version   = {1.0.0},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.24708484},
  url       = {https://doi.org/10.5281/zenodo.24708484}
}
```

`10.5281/zenodo.24708484` is the **concept DOI** — it always resolves to the
latest version. The v1.0.0 snapshot itself carries the version DOI
`10.5281/zenodo.24708485`; use that one only if you need to pin the exact data
this documentation was generated against.

## Attribution requirement

Licensed **CC BY 4.0**. Commercial use is allowed. Please attribute with a
clickable link:

```
Source: PartFixLab — Espresso Machine Parts Compatibility & Dimensions
https://partfixlab.com/compatibility
```

## Updates

Regenerated from the live catalogue roughly monthly:

```bash
python scripts/build_dataset.py            # uses the local proxy by default
python scripts/build_dataset.py --no-proxy # if you have direct internet access
```

`as_of` in each row records the snapshot date, so mixed vintage rows are visible.

## Corrections

Found a wrong dimension or a machine we list wrongly? Open an issue — corrections
come from the seller's own measurements and are applied to the source database,
then regenerated here. There is no separate patch layer.
