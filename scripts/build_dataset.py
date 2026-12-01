#!/usr/bin/env python3
"""
Build the public dataset files for PartFixLab espresso parts compatibility.

Source of truth: https://partfixlab.com/compatibility.json
  (that endpoint is generated from the live product database — nothing here is
   inferred, merged or guessed; see the data_policy field in the payload)

Outputs (written next to this script's parent, into ./data/):
  compatibility.json       - upstream payload, verbatim (archival copy)
  compatibility-long.csv   - one row per (part, machine series, model code)
  machines.csv             - machine dimension table
  parts.csv                - part dimension table

Usage:
  python scripts/build_dataset.py
  python scripts/build_dataset.py --no-proxy     # if you don't route via a local proxy
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import urllib.request
from collections import Counter

SOURCE_URL = "https://partfixlab.com/compatibility.json"
UA = "partfixlab-dataset-builder/1.0 (+https://partfixlab.com)"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
SITE = "https://partfixlab.com"

PROXY_DEFAULT = "http://127.0.0.1:10802"


def fetch(url: str, use_proxy: bool) -> dict:
    handlers = []
    if use_proxy:
        proxy = os.environ.get("PFL_PROXY", PROXY_DEFAULT)
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    else:
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers)
    opener.addheaders = [("User-Agent", UA)]
    with opener.open(url, timeout=90) as r:
        return json.loads(r.read().decode("utf-8"))


# ---------------------------------------------------------------- dimensions

DIAM_RE = re.compile(r"(\d+(?:\.\d+)?)")

# ------------------------------------------------------------------
# Dimensional extraction policy
# The upstream `specifications` object is free text written by hand, so key
# names and value formats vary a lot:  "54 mm (about 2.12 in)",
# "53mm (Optimized for Breville 54mm portafilters)", "8 Pcs",
# "280 mm x 235 mm (Hopper Cutout: 110 mm)".
#
# Because this dataset is published under the brand name, a wrong number is far
# more expensive than an empty cell. So we only accept a value when BOTH hold:
#   1. the key is one we recognise as a linear dimension, AND
#   2. the value STARTS with `<number> mm`  (the mm figure always comes first
#      upstream; anything else — inches, counts, parentheticals — is skipped)
# ------------------------------------------------------------------
DIM_KEYS = [
    ("inner diameter", "inner"),
    ("outer diameter", "outer"),
    ("top diameter", "outer"),
    ("base diameter", "outer"),
    ("contact diameter", "outer"),
    ("body diameter", "outer"),
    ("thickness", "thickness"),
    ("depth", "height"),
    ("height", "height"),
    ("diameter", "outer"),      # bare "diameter" must be checked LAST
]
MM_HEAD = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*mm\b", re.I)


def pick_dims(specs: dict) -> tuple:
    """Return (outer, inner, thickness, height, sources) using the policy above."""
    out = {"outer": None, "inner": None, "thickness": None, "height": None}
    sources = []
    for key, val in specs.items():
        k = key.lower().strip()
        slot = None
        for token, name in DIM_KEYS:
            if token in k:
                slot = name
                break
        if slot is None or out[slot] is not None:
            continue
        m = MM_HEAD.match(str(val))
        if not m:
            continue
        out[slot] = float(m.group(1))
        sources.append(f"{slot}={key}")
    return out["outer"], out["inner"], out["thickness"], out["height"], "; ".join(sources)


def is_placeholder_code(code: str) -> bool:
    return "contact support" in str(code or "").lower()


# ---------------------------------------------------------------- main build

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-proxy", action="store_true", help="bypass the local proxy")
    ap.add_argument("--source", default=SOURCE_URL)
    args = ap.parse_args()

    payload = fetch(args.source, use_proxy=not args.no_proxy)
    machines = payload.get("machines") or []
    parts = payload.get("parts") or []
    as_of = (payload.get("generated_at") or "")[:10]
    version = payload.get("schema_version") or "1.0"

    spec_keys = Counter()
    for p in parts:
        for k in (p.get("specifications") or {}).keys():
            spec_keys[k] += 1

    long_rows: list[dict] = []
    part_rows: list[dict] = []

    for p in parts:
        specs = p.get("specifications") or {}
        outer, inner, thick, height, dim_src = pick_dims(specs)
        tags = p.get("tags") or []
        part_type = tags[0] if tags else ""
        not_compat = "; ".join(p.get("not_compatible_with") or [])
        fits = p.get("fits") or []
        common = {
            "part_slug": p.get("slug"),
            "part_name": p.get("name"),
            "part_type": part_type,
            "fits_declared_by": "seller",
            "dim_outer_mm": "" if outer is None else outer,
            "dim_inner_mm": "" if inner is None else inner,
            "dim_thickness_mm": "" if thick is None else thick,
            "dim_height_mm": "" if height is None else height,
            "dim_source_key": dim_src,
            "specs_json": json.dumps(specs, ensure_ascii=False) if specs else "",
            "not_compatible_with": not_compat,
            "price_usd": p.get("price_usd") if p.get("price_usd") is not None else "",
            "product_url": SITE + (p.get("url") or ""),
            "as_of": as_of,
        }

        if not fits:
            long_rows.append({
                **common,
                "machine_brand": "",
                "machine_series": "",
                "family": "",
                "model_code": "",
                "machine_url": "",
                "placeholder": "false",
                "universal_fit": "true",
            })
        for f in fits:
            codes = [c for c in (f.get("model_codes") or []) if c]
            real = [c for c in codes if not is_placeholder_code(c)]
            placeholder = "false" if real else "true"
            for code in (real or [""]):
                long_rows.append({
                    **common,
                    "machine_brand": f.get("brand") or "",
                    "machine_series": f.get("series") or "",
                    "family": f.get("family") or "",
                    "model_code": code,
                    "machine_url": (SITE + f["url"]) if f.get("url") else "",
                    "placeholder": placeholder,
                    "universal_fit": "false",
                })

        part_rows.append({
            "part_slug": p.get("slug"),
            "part_name": p.get("name"),
            "part_type": part_type,
            "dim_outer_mm": "" if outer is None else outer,
            "dim_inner_mm": "" if inner is None else inner,
            "dim_thickness_mm": "" if thick is None else thick,
            "dim_height_mm": "" if height is None else height,
            "dim_source_key": dim_src,
            "specs_json": json.dumps(specs, ensure_ascii=False) if specs else "",
            "price_usd": p.get("price_usd") if p.get("price_usd") is not None else "",
            "product_url": SITE + (p.get("url") or ""),
            "universal_fit": "true" if p.get("universal_fit") else "false",
            "as_of": as_of,
        })

    machine_rows = []
    for m in machines:
        codes = [c for c in (m.get("model_codes") or []) if c]
        real = [c for c in codes if not is_placeholder_code(c)]
        machine_rows.append({
            "series": m.get("series"),
            "family": m.get("family"),
            "brand": m.get("brand"),
            "model_codes": "; ".join(real),
            "model_codes_raw": "; ".join(codes),
            "part_count": len(m.get("part_slugs") or []),
            "machine_url": (SITE + m["url"]) if m.get("url") else "",
            "placeholder": "true" if not real else "false",
            "as_of": as_of,
        })

    os.makedirs(DATA_DIR, exist_ok=True)

    long_cols = ["part_slug", "part_name", "part_type", "machine_brand", "machine_series",
                 "family", "model_code", "placeholder", "universal_fit", "fits_declared_by",
                 "dim_outer_mm", "dim_inner_mm", "dim_thickness_mm", "dim_height_mm",
                 "dim_source_key", "specs_json", "not_compatible_with", "price_usd",
                 "product_url", "machine_url", "as_of"]
    part_cols = ["part_slug", "part_name", "part_type", "dim_outer_mm", "dim_inner_mm",
                 "dim_thickness_mm", "dim_height_mm", "dim_source_key", "specs_json",
                 "price_usd", "product_url", "universal_fit", "as_of"]
    machine_cols = ["series", "family", "brand", "model_codes", "model_codes_raw",
                    "part_count", "machine_url", "placeholder", "as_of"]

    def write_csv(name: str, cols: list, rows: list):
        path = os.path.join(DATA_DIR, name)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        return path

    write_csv("compatibility-long.csv", long_cols, long_rows)
    write_csv("parts.csv", part_cols, part_rows)
    write_csv("machines.csv", machine_cols, machine_rows)

    with open(os.path.join(DATA_DIR, "compatibility.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------ diagnostics
    with_dims = sum(1 for r in part_rows if r["dim_outer_mm"] != "")
    print("source            :", args.source)
    print("schema_version    :", version, " as_of:", as_of)
    print("machines          :", len(machine_rows),
          "(placeholder:", sum(1 for r in machine_rows if r["placeholder"] == "true"), ")")
    print("parts             :", len(part_rows),
          "| with outer dim:", with_dims, f"({with_dims * 100 // max(len(part_rows),1)}%)")
    print("long rows         :", len(long_rows),
          "| placeholder rows:", sum(1 for r in long_rows if r["placeholder"] == "true"))
    print("universal parts   :", sum(1 for r in part_rows if r["universal_fit"] == "true"))
    print("with exclusions   :", sum(1 for p in parts if p.get("not_compatible_with")))
    print("spec keys         :", dict(spec_keys.most_common(12)))
    print("written to        :", DATA_DIR)
    return 0


if __name__ == "__main__":
    sys.exit(main())
