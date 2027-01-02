#!/usr/bin/env python3
"""
validate.py - Sanity-check the generated data/ files.

Checks:
  1. every route has a non-empty path (>= 2 points)
  2. route ids are unique
  3. every format that has presets has exactly one default
  4. formats without published sizes (10v10, 11v11, 12v12) are
     marked "pending_review" with no presets
  5. a few structural guards (expected counts, required fields)

Exits non-zero if anything fails, so it can gate a build / CI step.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EXPECTED_FORMATS = ["4v4", "5v5", "6v6", "7v7", "8v8", "9v9", "10v10", "11v11", "12v12"]
FORMATS_WITH_PRESETS = {"4v4", "5v5", "6v6", "7v7", "8v8", "9v9"}
REQUIRED_ROUTE_FIELDS = [
    "id", "name", "aliases", "usable_by", "source_sheet", "cut_depth", "cut_angle",
    "route_instructions", "technique_notes", "break_direction", "path_source",
    "path", "break_index", "adjustable",
]


def main():
    errors = []
    warnings = []

    routes = json.loads((DATA / "routes.json").read_text(encoding="utf-8"))["routes"]
    formats = json.loads((DATA / "formats.json").read_text(encoding="utf-8"))["formats"]

    # 1. non-empty paths
    for r in routes:
        path = r.get("path") or []
        if len(path) < 2:
            errors.append(f"route '{r.get('id')}' has an empty/too-short path ({len(path)} pts)")
        if not all("x" in p and "y" in p for p in path):
            errors.append(f"route '{r.get('id')}' has malformed path points")

    # 2. unique ids
    ids = [r.get("id") for r in routes]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        errors.append(f"duplicate route ids: {dupes}")

    # required fields + valid path_source
    for r in routes:
        missing = [f for f in REQUIRED_ROUTE_FIELDS if f not in r]
        if missing:
            errors.append(f"route '{r.get('id')}' missing fields: {missing}")
        if r.get("path_source") not in ("drawing", "inferred"):
            errors.append(f"route '{r.get('id')}' has bad path_source {r.get('path_source')!r}")

    # 3 & 4. formats
    seen = {f.get("format") for f in formats}
    for fmt in EXPECTED_FORMATS:
        if fmt not in seen:
            errors.append(f"missing format: {fmt}")
    for f in formats:
        fmt = f.get("format")
        presets = f.get("presets") or []
        if fmt in FORMATS_WITH_PRESETS:
            ndefault = sum(1 for p in presets if p.get("is_default"))
            if not presets:
                errors.append(f"format {fmt} should have presets but has none")
            if ndefault != 1:
                errors.append(f"format {fmt} must have exactly one default preset, found {ndefault}")
            if not f.get("custom_allowed"):
                errors.append(f"format {fmt} must allow a custom option")
        else:
            if f.get("field_status") != "pending_review":
                errors.append(f"format {fmt} must be 'pending_review' (is {f.get('field_status')!r})")
            if presets:
                errors.append(f"format {fmt} is pending but has {len(presets)} presets")
            if not f.get("custom_allowed"):
                errors.append(f"format {fmt} must allow a custom option")

    # 5. structural guards (non-fatal where reasonable)
    counts = {}
    for r in routes:
        counts[r["source_sheet"]] = counts.get(r["source_sheet"], 0) + 1
    # after de-duplication (RB Post/Corner/Wheel/Cross dropped in favour of WR/TE)
    if counts != {"WR": 28, "TE": 13, "RB": 10}:
        warnings.append(f"route counts changed: {counts} (expected WR 28, TE 13, RB 10 after de-dup)")
    # no duplicate route names
    names = [r["name"].strip().lower() for r in routes]
    dupe_names = sorted({n for n in names if names.count(n) > 1})
    if dupe_names:
        errors.append(f"duplicate route names remain: {dupe_names}")

    # report
    print(f"routes: {len(routes)}  |  formats: {len(formats)}")
    print(f"paths: drawing={sum(1 for r in routes if r['path_source']=='drawing')}, "
          f"inferred={sum(1 for r in routes if r['path_source']=='inferred')}")
    for w in warnings:
        print("WARN:", w)
    if errors:
        print(f"\nFAILED with {len(errors)} error(s):")
        for e in errors:
            print("  -", e)
        return 1
    print("\nOK: all checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
