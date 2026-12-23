#!/usr/bin/env python3
"""
build_app.py - Inject the generated route + field data into the v1 app.

The v1 app (app/index.html) is opened directly from disk (file://), so it can't
fetch JSON at runtime. Instead we EMBED the data: this script reads
data/routes.json and data/formats.json and rewrites the block between the
  /* APP_DATA_START */ ... /* APP_DATA_END */
markers in app/index.html.

Run it after scripts/convert.py whenever the source data changes:
    .venv/Scripts/python.exe scripts/convert.py
    .venv/Scripts/python.exe scripts/build_app.py
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
APP = ROOT / "app" / "index.html"

# The v1 app's fixed route library -> the route id in data/routes.json it uses.
ROUTE_MAP = {
    "Go": "go",
    "Hitch": "hitch",
    "Curl": "curl-hook",
    "Slant": "slant",
    "Out": "out",
    "In": "in",
    "Post": "post",
    "Corner": "corner",
    "Flat": "flat",
    "No route": None,
}

MARKER = re.compile(
    r"/\* APP_DATA_START \*/.*?/\* APP_DATA_END \*/", re.DOTALL)


def build_data():
    routes = {r["id"]: r for r in
              json.loads((DATA / "routes.json").read_text(encoding="utf-8"))["routes"]}
    formats = {f["format"]: f for f in
               json.loads((DATA / "formats.json").read_text(encoding="utf-8"))["formats"]}

    lib = {}
    missing = []
    max_y = 0.0
    for app_name, rid in ROUTE_MAP.items():
        if rid is None:
            lib[app_name] = []
            continue
        r = routes.get(rid)
        if r is None:
            missing.append((app_name, rid))
            lib[app_name] = []
            continue
        pts = [[round(p["x"], 2), round(p["y"], 2)] for p in r["path"]]
        lib[app_name] = pts
        max_y = max([max_y] + [p[1] for p in pts])
    if missing:
        raise SystemExit("ERROR: route ids not found in routes.json: " + str(missing))

    # Compact per-size field data for the app's team-size / field-size pickers.
    formats_out = []
    for f in formats.values():
        presets = [{
            "name": p["name"],
            "width_yards": p["width_yards"],
            "goal_to_goal_yards": p.get("goal_to_goal_yards"),
            "total_length_yards": p.get("total_length_yards"),
            "is_default": bool(p.get("is_default")),
        } for p in f.get("presets", [])]
        formats_out.append({
            "format": f["format"],
            "players_per_side": f["players_per_side"],
            "field_status": f.get("field_status"),
            "presets": presets,
        })

    # 5v5 field width from its default preset (fallback for the geometry default)
    width = 25.0
    for p in formats.get("5v5", {}).get("presets", []):
        if p.get("is_default") and p.get("width_yards"):
            width = p["width_yards"]
            break

    downfield = max(16, int(math.ceil(max_y)) + 2)  # leave room past the deepest route

    return {
        "generated_from": "data/routes.json + data/formats.json",
        "field_width_yards": width,
        "downfield_yards": downfield,
        "formats": formats_out,
        "routes": lib,
    }


def main():
    data = build_data()
    blob = "/* APP_DATA_START */\n  const APP_DATA = " + \
        json.dumps(data, indent=0).replace("\n", " ") + ";\n  /* APP_DATA_END */"
    html = APP.read_text(encoding="utf-8")
    if not MARKER.search(html):
        raise SystemExit("ERROR: APP_DATA markers not found in app/index.html")
    html = MARKER.sub(lambda _m: blob, html, count=1)
    APP.write_text(html, encoding="utf-8")
    print("app/index.html updated from data/.")
    print("  field width:", data["field_width_yards"], "yd | downfield view:",
          data["downfield_yards"], "yd")
    print("  routes wired:", ", ".join(
        f"{k}({len(v)}pt)" for k, v in data["routes"].items()))


if __name__ == "__main__":
    sys.exit(main())
