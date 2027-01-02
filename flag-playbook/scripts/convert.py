#!/usr/bin/env python3
"""
convert.py - Generate data/routes.json and data/formats.json from the source
workbooks in source-data/.

RE-RUNNABLE: reads only from source-data/, writes only to data/. Never edit the
files in data/ by hand - change this script and re-run it.

Routes come from "WR route running1.xlsx" (sheets WR, TE, RB).
Field sizes come from "flag_football_field_dimensions_v2.xlsx"
(sheet "All Field Variants (4v4-9v9)" — total/playing/end-zone/width in yards
and metres, plus hash-mark geometry).

Coordinate system for route paths (see CLAUDE.md):
  - yards; origin = receiver's starting spot.
  - +y = downfield, +x = toward the receiver's OWN sideline ("outside").
  A route is stored once and mirrored to either side of the formation.

The Excel diagrams are schematic (not drawn to depth-scale), so from each drawing
we take the SHAPE (break direction + angle) and take the DEPTH from the text.
"""
import json
import math
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source-data"
DATA = ROOT / "data"
WR_FILE = SRC / "WR route running1.xlsx"
FIELD_FILE = SRC / "flag_football_field_dimensions_v2.xlsx"

XDR = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
EMU = 914400.0  # EMUs per inch

# All nine team sizes the app supports. 4v4 .. 9v9 have field-size variants in
# the dimensions workbook; 10v10-12v12 are to be revisited later, so they stay
# custom-only.
FORMATS = [4, 5, 6, 7, 8, 9, 10, 11, 12]
FORMATS_WITH_PRESETS = {4, 5, 6, 7, 8, 9}

# The sensible "standard" variant to default to per format (most representative
# of typical play). Formats not listed fall back to the first variant listed.
DEFAULT_PRESET = {
    "4v4": "Standard Intramural (NIRSA / Rec)",
    "5v5": "Global Standard (IFAF / BAFA / NFL FLAG - Narrow)",
    "6v6": "Standard 6v6 (5v5 Footprint)",
    "7v7": "Standard Adult Rec 7v7",
    "8v8": "Standard Adult 8v8 (40-yd Wide)",
    "9v9": "Standard Adult 9v9 (80-yd Field)",
}

# ---------------------------------------------------------------------------
# Route metadata. Drives path DIRECTION + a nominal depth fallback + the shape
# family used when a drawing can't be read. break direction: "out" = toward the
# receiver's own sideline (+x), "in" = toward the middle (-x), "straight".
# family: how an inferred path is shaped (see build_inferred_path).
# key = (group, lowercased route name).
# ---------------------------------------------------------------------------
LINE_GEOMS = {"line", "straightConnector1", "straightConnector",
              "bentConnector2", "bentConnector3"}

# Families shaped as a single stem + break, so a drawing-measured break angle
# fully defines them. Everything else is template-driven (see build_inferred_path).
SIMPLE_FAMILIES = {"straight", "fade", "slant", "break", "post", "corner",
                   "hook", "comeback"}

META = {
    # ---- WR ----
    ("WR", "slant"): ("in", 3, "slant"),
    ("WR", "quick slant"): ("in", 2, "slant"),
    ("WR", "hitch"): ("straight", 6, "hook"),
    ("WR", "bubble"): ("out", 0, "screen"),
    ("WR", "slip/tunnel screen"): ("out", 0, "screen"),
    ("WR", "out"): ("out", 10, "break"),
    ("WR", "quick out"): ("out", 3, "break"),
    ("WR", "go"): ("straight", 18, "straight"),
    ("WR", "fade"): ("out", 18, "fade"),
    ("WR", "in"): ("in", 10, "break"),
    ("WR", "curl/hook"): ("straight", 12, "hook"),
    ("WR", "dig"): ("in", 14, "break"),
    ("WR", "post"): ("in", 14, "post"),
    ("WR", "comeback"): ("out", 16, "comeback"),
    ("WR", "corner"): ("out", 13, "corner"),
    ("WR", "pivot"): ("in", 4, "slant"),
    ("WR", "slice"): ("in", 5, "slant"),
    ("WR", "seam"): ("straight", 18, "straight"),
    ("WR", "drive/drag"): ("in", 4, "cross"),
    ("WR", "option/choice"): ("straight", 8, "break"),
    ("WR", "wheel"): ("out", 15, "wheel"),
    ("WR", "deep over/drag"): ("in", 12, "cross"),
    ("WR", "ghost/reverse"): ("in", 0, "screen"),
    ("WR", "spot/snag"): ("in", 5, "slant"),
    ("WR", "sluggo"): ("straight", 12, "slantgo"),
    ("WR", "post corner"): ("out", 14, "postcorner"),
    ("WR", "post out/shake"): ("out", 14, "postout"),
    ("WR", "out n up"): ("straight", 10, "outup"),
    # ---- TE ----
    ("TE", "pole"): ("straight", 16, "straight"),
    ("TE", "ram"): ("straight", 16, "comeback"),
    ("TE", "ram pump"): ("straight", 16, "straight"),
    ("TE", "waggle"): ("in", 14, "post"),
    ("TE", "seam out"): ("out", 12, "break"),
    ("TE", "hot"): ("in", 4, "slant"),
    ("TE", "center"): ("in", 6, "cross"),
    ("TE", "pull out"): ("out", 10, "break"),
    ("TE", "cross hash"): ("in", 8, "cross"),
    ("TE", "cross"): ("in", 8, "cross"),
    ("TE", "shallow cross"): ("in", 3, "cross"),
    ("TE", "arrow"): ("out", 2, "wheel"),
    ("TE", "look out"): ("out", 8, "break"),
    # ---- RB ----
    ("RB", "wheel"): ("out", 15, "wheel"),
    ("RB", "swing"): ("out", 1, "screen"),
    ("RB", "loop"): ("out", 2, "screen"),
    ("RB", "sneak"): ("straight", 6, "straight"),
    ("RB", "cross"): ("in", 6, "cross"),
    ("RB", "flat"): ("out", 2, "wheel"),
    ("RB", "rub"): ("in", 4, "cross"),
    ("RB", "post"): ("in", 12, "post"),
    ("RB", "shoot"): ("out", 1, "screen"),
    ("RB", "hook"): ("straight", 6, "hook"),
    ("RB", "option"): ("in", 6, "break"),
    ("RB", "bend"): ("in", 10, "post"),
    ("RB", "corner"): ("out", 12, "corner"),
    ("RB", "dump"): ("out", 0, "screen"),
}


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


# ---------------------------------------------------------------------------
# Text parsing
# ---------------------------------------------------------------------------
def parse_depth(raw):
    """Best-effort parse of cut-depth text into yards. Keeps raw verbatim."""
    out = {"raw": raw or None, "min_yards": None, "max_yards": None,
           "default_yards": None, "basis": None}
    if not raw:
        return out
    text = raw.lower()
    # explicit yard numbers (ranges "10-18", lists "5, 10, 12, 15")
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)]
    has_yd = "yard" in text or "yrd" in text or "yd" in text
    has_step = "step" in text
    if nums and (has_yd or "-" in text or "," in text) and not (has_step and not has_yd):
        out["min_yards"] = min(nums)
        out["max_yards"] = max(nums)
        out["default_yards"] = nums[len(nums) // 2] if len(nums) > 2 else sum(nums) / len(nums)
        out["basis"] = "yards"
    elif has_step and nums:
        out["basis"] = "steps"  # yards left null; path uses nominal depth
    elif nums:
        out["basis"] = "unclear"
    else:
        out["basis"] = "text"
    return out


def parse_angle(raw):
    """Parse cut-angle text into degrees + direction. Keeps raw verbatim."""
    out = {"raw": raw or None, "degrees": None, "direction": None}
    if not raw:
        return out
    text = raw.lower()
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)]
    if nums:
        out["degrees"] = sum(nums) / len(nums)  # midpoint of any range
    if "out" in text:
        out["direction"] = "out"
    elif "in" in text:
        out["direction"] = "in"
    elif "back to qb" in text or "to qb" in text:
        out["direction"] = "comeback"
    elif "parall" in text or "los" in text:
        out["direction"] = "lateral"
        out["degrees"] = out["degrees"] or 90.0
    return out


# ---------------------------------------------------------------------------
# Drawing extraction
# ---------------------------------------------------------------------------
def _xfrm(el):
    x = el.find("./" + XDR + "spPr/" + A + "xfrm")
    if x is None:
        x = el.find("./" + XDR + "grpSpPr/" + A + "xfrm")
    if x is None:
        return None
    off, ext = x.find(A + "off"), x.find(A + "ext")
    if off is None or ext is None:
        return None
    cho, che = x.find(A + "chOff"), x.find(A + "chExt")
    return dict(ox=int(off.get("x")), oy=int(off.get("y")),
               cx=int(ext.get("cx")), cy=int(ext.get("cy")),
               fh=x.get("flipH") == "1", fv=x.get("flipV") == "1",
               chx=int(cho.get("x")) if cho is not None else None,
               chy=int(cho.get("y")) if cho is not None else None,
               chcx=int(che.get("cx")) if che is not None else None,
               chcy=int(che.get("cy")) if che is not None else None)


def _map(px, py, g):
    rx = (px - g["chx"]) / g["chcx"] if g["chcx"] else 0
    ry = (py - g["chy"]) / g["chcy"] if g["chcy"] else 0
    if g["fh"]:
        rx = 1 - rx
    if g["fv"]:
        ry = 1 - ry
    return g["ox"] + rx * g["cx"], g["oy"] + ry * g["cy"]


def _leaf(el, stack):
    g = _xfrm(el)
    if g is None:
        return None
    x0, y0 = g["ox"], g["oy"]
    x1, y1 = g["ox"] + g["cx"], g["oy"] + g["cy"]
    if g["fh"]:
        x0, x1 = x1, x0
    if g["fv"]:
        y0, y1 = y1, y0
    pts = []
    for (px, py) in [(x0, y0), (x1, y1)]:
        for grp in reversed(stack):
            px, py = _map(px, py, grp)
        pts.append((px / EMU, py / EMU))
    geom = el.find("./" + XDR + "spPr/" + A + "prstGeom")
    prst = geom.get("prst") if geom is not None else "?"
    arrow = el.find(".//" + A + "tailEnd") is not None
    return (pts[0], pts[1], prst, arrow)


def _walk(el, stack, segs):
    for child in el:
        if child.tag == XDR + "grpSp":
            g = _xfrm(child)
            _walk(child, stack + ([g] if g else []), segs)
        elif child.tag in (XDR + "cxnSp", XDR + "sp"):
            s = _leaf(child, stack)
            if s:
                segs.append(s)
        else:
            _walk(child, stack, segs)


def segments_by_row(xlsx_path, drawing_name):
    """Return {0-based drawing row: [segments]} for one drawing sheet."""
    z = zipfile.ZipFile(xlsx_path)
    try:
        root = ET.fromstring(z.read("xl/drawings/" + drawing_name))
    except KeyError:
        return {}
    byrow = {}
    for a in root.findall(XDR + "twoCellAnchor"):
        r = int(a.find(XDR + "from/" + XDR + "row").text)
        segs = []
        _walk(a, [], segs)
        byrow.setdefault(r, []).extend(segs)
    return byrow


def measure_break_angle(segs):
    """The hand-drawn Excel copies are too noisy to chain into clean polylines,
    but each copy's ARROW segment reliably gives the primary break vector. We
    measure the break angle (degrees from the straight-downfield axis, 0=straight
    up, 90=flat/lateral, >90=coming back toward the LOS) as the median across all
    plausible arrows in the row. Returns (angle_deg, n_arrows) or (None, 0)."""
    lines = [s for s in segs if s[2] in LINE_GEOMS]
    angles = []
    for (p0, p1, prst, arrow) in lines:
        if not arrow:
            continue
        dx = p1[0] - p0[0]
        dy_down = p0[1] - p1[1]  # drawing-y decreases downfield -> flip
        length = math.hypot(dx, p1[1] - p0[1])
        if length < 0.3:  # skip tiny decoration arrows
            continue
        angles.append(math.degrees(math.atan2(abs(dx), dy_down)))
    if not angles:
        return None, 0
    angles.sort()
    med = angles[len(angles) // 2]
    return med, len(angles)


# ---------------------------------------------------------------------------
# Inferred (text/semantics) path templates
# ---------------------------------------------------------------------------
def build_inferred_path(family, direction, depth, angle_deg):
    """Parametric fallback path from route family + depth + angle + direction."""
    sign = 1 if direction == "out" else (-1 if direction == "in" else 0)
    d = max(depth, 0.5)
    bl = min(max(d * 0.6, 3), 8)  # break length

    def brk(px, py, theta_from_vertical, s, length):
        th = math.radians(theta_from_vertical)
        return (round(px + s * length * math.sin(th), 2),
                round(py + length * math.cos(th), 2))

    if family == "straight":
        return [(0.0, 0.0), (0.0, round(d, 2))], 1
    if family == "fade":
        return [(0.0, 0.0), (round(0.15 * d, 2), round(d, 2))], 1
    if family == "slant":
        theta = angle_deg or 55
        stem = round(min(d * 0.4, 1.5), 2)
        p1 = (0.0, stem)
        p2 = brk(0.0, stem, theta, sign or -1, d)
        return [(0.0, 0.0), p1, p2], 1
    if family == "break":
        theta = angle_deg or 90
        p1 = (0.0, round(d, 2))
        p2 = brk(0.0, d, theta, sign or 1, bl)
        return [(0.0, 0.0), p1, p2], 1
    if family == "post":
        theta = angle_deg or 40
        p1 = (0.0, round(d, 2))
        p2 = brk(0.0, d, theta, -1, bl + 2)
        return [(0.0, 0.0), p1, p2], 1
    if family == "corner":
        theta = angle_deg or 40
        p1 = (0.0, round(d, 2))
        p2 = brk(0.0, d, theta, 1, bl + 2)
        return [(0.0, 0.0), p1, p2], 1
    if family == "hook":  # to depth then settle back toward the QB
        p1 = (0.0, round(d, 2))
        p2 = (0.0, round(d - 1.5, 2))
        return [(0.0, 0.0), p1, p2], 1
    if family == "comeback":  # to depth then back toward the sideline and LOS
        p1 = (0.0, round(d, 2))
        p2 = (round(sign * 2.5 or 2.5, 2), round(d - 2.5, 2))
        return [(0.0, 0.0), p1, p2], 1
    if family == "wheel":  # short flat/out then turn upfield
        return [(0.0, 0.0), (round((sign or 1) * 3, 2), round(d * 0.25, 2)),
                (round((sign or 1) * 4, 2), round(d, 2))], 1
    if family == "cross":  # shallow diagonal across the field
        return [(0.0, 0.0), (0.0, round(min(d, 3), 2)),
                (round((sign or -1) * d, 2), round(min(d, 3) + 1, 2))], 1
    if family == "screen":  # behind / at the LOS, lateral
        return [(0.0, 0.0), (round((sign or 1) * 3, 2), round(max(d, 0.5), 2))], 1
    if family == "slantgo":  # slant then go (sluggo)
        return [(0.0, 0.0), (0.0, 1.5), (round(-2, 2), 3.5), (round(-1, 2), round(d, 2))], 1
    if family == "postcorner":
        return [(0.0, 0.0), (0.0, round(d * 0.7, 2)),
                (round(-2, 2), round(d * 0.9, 2)), (round(3, 2), round(d + 3, 2))], 1
    if family == "postout":
        return [(0.0, 0.0), (0.0, round(d * 0.7, 2)),
                (round(-2, 2), round(d * 0.9, 2)), (round(3, 2), round(d * 0.9, 2))], 1
    if family == "outup":
        return [(0.0, 0.0), (0.0, round(d, 2)),
                (round(3, 2), round(d, 2)), (round(3, 2), round(d + 6, 2))], 1
    # default
    return [(0.0, 0.0), (0.0, round(d, 2))], 1


# ---------------------------------------------------------------------------
# Route conversion
# ---------------------------------------------------------------------------
def convert_routes():
    wb = load_workbook(WR_FILE, data_only=True)
    drawings = {"WR": "drawing1.xml", "TE": "drawing2.xml", "RB": "drawing3.xml"}
    routes = []
    stats = {"drawing": 0, "inferred": 0}
    for group in ("WR", "TE", "RB"):
        ws = wb[group]
        rows = list(ws.iter_rows(values_only=True))
        header = [str(h).strip() if h is not None else "" for h in rows[0]]
        has_tech = len(header) > 5  # RB sheet has no defender-alignment columns
        segs_by_row = segments_by_row(WR_FILE, drawings[group])
        for ridx, row in enumerate(rows[1:], start=2):
            name = row[0]
            if name is None or not str(name).strip():
                continue
            name = str(name).strip()
            key = (group, name.lower())
            direction, nominal, family = META.get(key, ("straight", 10, "straight"))

            depth = parse_depth(str(row[2]).strip() if len(row) > 2 and row[2] else None)
            angle = parse_angle(str(row[3]).strip() if len(row) > 3 and row[3] else None)
            instructions = (str(row[4]).strip() if len(row) > 4 and row[4] else None) or None

            technique = {"outside": None, "head_up": None, "inside": None}
            if has_tech:
                # columns: 5 spacer / 6 outside instr / 7 spacer / 8 head-up /
                # 9 spacer / 10 inside
                def cell(i):
                    return (str(row[i]).strip() if len(row) > i and row[i] is not None
                            and str(row[i]).strip() else None)
                technique["outside"] = cell(6)
                technique["head_up"] = cell(8)
                technique["inside"] = cell(10)

            depth_default = depth["default_yards"] if depth["default_yards"] else nominal

            # drawing row index is 0-based; header is row 0, so sheet row r -> r-1
            segs = segs_by_row.get(ridx - 1, [])
            measured_angle, n_arrows = measure_break_angle(segs)

            # SIMPLE families are a single stem + break, so the drawing-measured
            # break angle fully defines the shape. COMPLEX families (double moves,
            # screens, crossers, wheels) are template-driven from semantics.
            if family in SIMPLE_FAMILIES and measured_angle is not None:
                use_angle = measured_angle
                path_source = "drawing"
                measured_angle_deg = round(measured_angle, 1)
            else:
                use_angle = angle["degrees"]
                path_source = "inferred"
                measured_angle_deg = round(measured_angle, 1) if measured_angle is not None else None
            path_pts, break_index = build_inferred_path(
                family, direction, depth_default, use_angle)
            stats[path_source] += 1

            routes.append({
                "id": slugify(name),
                "name": name,
                "aliases": [a.strip() for a in re.split(r"[/]", name) if a.strip()][1:],
                "usable_by": "any",      # routes are position-agnostic
                "source_sheet": group,   # provenance only (WR/TE/RB), not a restriction
                "cut_depth": depth,
                "cut_angle": angle,
                "route_instructions": instructions,
                "technique_notes": technique,
                "break_direction": direction,
                "default_depth_yards": round(depth_default, 2),
                "adjustable": {"depth": True, "angle": True},
                "break_index": break_index,
                "path_source": path_source,
                "measured_break_angle_deg": measured_angle_deg,
                "path": [{"x": x, "y": y} for (x, y) in path_pts],
            })

    # Routes are a single flat, position-agnostic catalogue with no duplicates.
    # A few route names appear on more than one source sheet (e.g. a WR Post and
    # an RB backfield Post). We keep ONE route per name, preferring the WR/TE
    # definition (those are the primary route descriptions and carry the
    # defender-alignment technique notes); the RB-sheet duplicate is dropped.
    # The RB-specific release detail still lives in the source spreadsheet if a
    # distinct, differently-named route is wanted later (see docs/data-review.md).
    priority = {"WR": 0, "TE": 1, "RB": 2}
    best = {}
    for r in routes:
        cur = best.get(r["id"])
        if cur is None or priority[r["source_sheet"]] < priority[cur["source_sheet"]]:
            best[r["id"]] = r
    removed = [r for r in routes if best.get(r["id"]) is not r]
    deduped = [r for r in routes if best.get(r["id"]) is r]
    stats["removed_duplicates"] = [
        {"name": r["name"], "source_sheet": r["source_sheet"]} for r in removed]
    # recompute path-source counts on the kept routes
    stats["drawing"] = sum(1 for r in deduped if r["path_source"] == "drawing")
    stats["inferred"] = sum(1 for r in deduped if r["path_source"] == "inferred")
    return deduped, stats


# ---------------------------------------------------------------------------
# Field size / formats conversion
# ---------------------------------------------------------------------------
def _num(v):
    if v is None:
        return None
    s = str(v).strip()
    m = re.findall(r"\d+(?:\.\d+)?", s)
    return float(m[0]) if m else None


def _parse_yd(text):
    """Pull the '<n> yd' value out of a hash-distance cell such as
    '40 ft / 13.33 yd (12.19 m)'. Returns None for 'N/A' cells."""
    if text is None:
        return None
    m = re.search(r"([\d.]+)\s*yd", str(text))
    return float(m.group(1)) if m else None


def convert_formats():
    wb = load_workbook(FIELD_FILE, data_only=True)
    ws = wb["All Field Variants (4v4-9v9)"]
    rows = list(ws.iter_rows(values_only=True))
    # find the header row (contains "Format")
    hidx = next(i for i, r in enumerate(rows)
                if r and any(str(c).strip() == "Format" for c in r if c))
    header = [str(c).strip() if c else "" for c in rows[hidx]]

    def col(label):
        for i, h in enumerate(header):
            if label.lower() in h.lower():
                return i
        return None

    c_fmt = col("Format")
    c_var = col("Variant")
    c_totyd, c_totm = col("Total Length (yd)"), col("Total Length (m)")
    c_plyyd, c_plym = col("Playing Field Length (yd)"), col("Playing Field Length (m)")
    c_ezyd, c_ezm = col("End Zone Depth - Each (yd)"), col("End Zone Depth - Each (m)")
    c_wyd, c_wm = col("Field Width (yd)"), col("Field Width (m)")
    c_hashuse = col("Hash Marks Used")
    c_hashdist = col("Hash Distance from Sideline")
    c_ctx = col("Typical League")

    def cell(r, c):
        return _num(r[c]) if c is not None else None

    presets_by_fmt = {}
    for r in rows[hidx + 1:]:
        if not r or c_fmt is None or not r[c_fmt]:
            continue
        fmt = str(r[c_fmt]).strip()
        if not re.match(r"^\d+v\d+$", fmt):
            continue
        n = int(fmt.split("v")[0])
        if n not in FORMATS_WITH_PRESETS:
            continue
        preset = {
            "name": str(r[c_var]).strip() if c_var is not None and r[c_var] else fmt,
            "width_yards": cell(r, c_wyd),
            "width_m": cell(r, c_wm),
            # goal_to_goal == the playing field length (between the goal lines)
            "goal_to_goal_yards": cell(r, c_plyyd),
            "goal_to_goal_m": cell(r, c_plym),
            "end_zone_yards": cell(r, c_ezyd),
            "end_zone_m": cell(r, c_ezm),
            "total_length_yards": cell(r, c_totyd),
            "total_length_m": cell(r, c_totm),
            "hash_used": str(r[c_hashuse]).strip() if c_hashuse is not None and r[c_hashuse] else "No",
            "hash_from_sideline_yards": _parse_yd(r[c_hashdist]) if c_hashdist is not None else None,
            "context": str(r[c_ctx]).strip() if c_ctx is not None and r[c_ctx] else None,
            "is_default": False,
        }
        presets_by_fmt.setdefault(fmt, []).append(preset)

    formats = []
    for n in FORMATS:
        fmt = f"{n}v{n}"
        entry = {
            "format": fmt,
            "players_per_side": n,
            "custom_allowed": True,  # user-entered length/width always available
            "custom_option": {"length_yards": None, "width_yards": None, "label": "Custom"},
        }
        if n in FORMATS_WITH_PRESETS and presets_by_fmt.get(fmt):
            presets = presets_by_fmt[fmt]
            default_name = DEFAULT_PRESET.get(fmt)
            chosen = False
            for p in presets:
                if default_name and p["name"] == default_name:
                    p["is_default"] = True
                    chosen = True
            if not chosen:  # fall back to first variant as default
                presets[0]["is_default"] = True
            entry["field_status"] = "official_presets"
            entry["presets"] = presets
        else:
            # 10v10, 11v11, 12v12 - to be revisited later
            entry["field_status"] = "pending_review"
            entry["presets"] = []
            entry["pending_note"] = (
                "No field size loaded yet (revisit later). Use custom_option meanwhile.")
        formats.append(entry)
    return formats


def main():
    DATA.mkdir(exist_ok=True)
    routes, stats = convert_routes()
    formats = convert_formats()
    (DATA / "routes.json").write_text(
        json.dumps({"schema": "routes/v2", "position_agnostic": True,
                    "routes": routes}, indent=2), encoding="utf-8")
    (DATA / "formats.json").write_text(
        json.dumps({"schema": "formats/v1", "formats": formats}, indent=2), encoding="utf-8")
    by_group = {}
    for r in routes:
        by_group[r["source_sheet"]] = by_group.get(r["source_sheet"], 0) + 1
    print("routes.json:", len(routes), "routes; by source sheet:", dict(by_group))
    if stats.get("removed_duplicates"):
        print("  dropped duplicates:",
              [f"{d['name']} ({d['source_sheet']})" for d in stats["removed_duplicates"]])
    print("  paths:", stats)
    print("formats.json:", len(formats), "formats",
          [f["format"] for f in formats])
    print("  with presets:",
          [f["format"] for f in formats if f["field_status"] == "official_presets"])


if __name__ == "__main__":
    sys.exit(main())
