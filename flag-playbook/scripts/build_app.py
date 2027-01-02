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

# The v1 app's route library. These are the coach's own predefined routes,
# interpreted from the hand-drawn route diagrams (descriptive source, like the
# formation sheets) into ordered {x, y} polylines in the receiver-relative yard
# frame: +y = downfield, +x = toward the receiver's OWN sideline (OUTSIDE), so an
# in-breaking route uses negative x and an out-breaking route positive x. The app
# mirrors x per side, so one definition serves left- and right-side receivers.
# "No route" is the empty path (nothing drawn). Dropdown order = this order.
ROUTE_LIB = {
    "Slant": [[0, 0], [0, 1.5], [-4, 5.5]],
    "Quick slant": [[0, 0], [0, 0.7], [-3.5, 4.2]],
    "Hitch": [[0, 0], [0, 5.5], [-1.8, 2.8]],
    "Bubble": [[0, 0], [1.2, -0.8], [3.2, -0.6], [4.8, 0.6]],
    "Slip/Tunnel screen": [[0, 0], [0, 1], [-1.4, 0.2], [-1.4, 4.5]],
    "Out": [[0, 0], [0, 6], [4.5, 6]],
    "Quick out": [[0, 0], [0, 1.8], [2.5, 2.1], [4, 2.4]],
    "Go": [[0, 0], [0, 15]],
    "Fade": [[0, 0], [0, 4], [1.5, 9], [3, 14]],
    "In": [[0, 0], [0, 6], [-4.5, 6]],
    "Curl/Hook": [[0, 0], [0, 7], [-1.5, 6]],
    "Dig": [[0, 0], [0, 10], [-5, 10]],
    "Post": [[0, 0], [0, 9], [-4, 13]],
    "Comeback": [[0, 0], [0, 11], [2.2, 9.3]],
    "Corner": [[0, 0], [0, 9], [4, 13]],
    "Pivot": [[0, 0], [-1.6, 2], [-1.4, 2.1], [1.4, 2]],
    "Seam": [[0, 0], [0, 13]],
    "Drive/drag": [[0, 0], [0, 1.3], [-4, 2], [-6.5, 2.3]],
    "Option/Choice": [[0, 0], [0, 6.5], [-3, 6.5], [3, 6.5]],
    "Wheel": [[0, 0], [1.5, -0.3], [3.5, 0.5], [4.2, 4], [4, 10]],
    "Ghost/reverse": [[0, 0], [-2, -1], [-5, -1.3], [-7.5, -0.8]],
    "Spot/Snag": [[0, 0], [-2.5, 2.8]],
    "Sluggo": [[0, 0], [-1.8, 2.2], [-1.4, 2.6], [-1.2, 9]],
    "Post corner": [[0, 0], [0, 6], [-2.2, 8.5], [1, 12.5]],
    "Post out/Shake": [[0, 0], [0, 6], [-1.8, 8.8], [2.5, 8.8]],
    "Out n Up": [[0, 0], [0, 4.5], [3, 4.5], [3, 10.5]],
    "No route": [],
}

MARKER = re.compile(
    r"/\* APP_DATA_START \*/.*?/\* APP_DATA_END \*/", re.DOTALL)


def build_data():
    formats = {f["format"]: f for f in
               json.loads((DATA / "formats.json").read_text(encoding="utf-8"))["formats"]}

    lib = {}
    max_y = 0.0
    for app_name, pts in ROUTE_LIB.items():
        pts = [[round(p[0], 2), round(p[1], 2)] for p in pts]
        lib[app_name] = pts
        max_y = max([max_y] + [p[1] for p in pts])

    # Compact per-size field data for the app's team-size / field-size pickers.
    formats_out = []
    for f in formats.values():
        presets = [{
            "name": p["name"],
            "width_yards": p["width_yards"],
            "width_m": p.get("width_m"),
            "goal_to_goal_yards": p.get("goal_to_goal_yards"),
            "goal_to_goal_m": p.get("goal_to_goal_m"),
            "end_zone_yards": p.get("end_zone_yards"),
            "end_zone_m": p.get("end_zone_m"),
            "total_length_yards": p.get("total_length_yards"),
            "total_length_m": p.get("total_length_m"),
            "hash_used": p.get("hash_used"),
            "hash_from_sideline_yards": p.get("hash_from_sideline_yards"),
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
