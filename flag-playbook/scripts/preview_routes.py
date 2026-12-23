#!/usr/bin/env python3
"""
preview_routes.py - Render one PNG per position group (WR/TE/RB) showing every
route's path drawn from a common starting dot, labelled. Saved to
docs/route-previews/. A quick visual check that the shapes look right.

Coordinate system (see CLAUDE.md): +y downfield, +x toward the receiver's own
sideline. Previews are drawn with +y UP and +x RIGHT.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "docs" / "route-previews"

COLORS = {"drawing": "#1f77b4", "inferred": "#d62728"}


def render_group(group, routes):
    rs = [r for r in routes if r["source_sheet"] == group]
    n = len(rs)
    cols = 5
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 2.6, rows * 2.8))
    axes = axes.flatten() if n > 1 else [axes]
    for ax in axes[n:]:
        ax.axis("off")
    for ax, r in zip(axes, rs):
        xs = [p["x"] for p in r["path"]]
        ys = [p["y"] for p in r["path"]]
        color = COLORS[r["path_source"]]
        ax.plot(xs, ys, "-", color=color, lw=2, zorder=2)
        # arrow on the last segment to show direction
        if len(xs) >= 2:
            ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]),
                        arrowprops=dict(arrowstyle="-|>", color=color, lw=2), zorder=3)
        # start dot (receiver spot) at origin
        ax.plot(0, 0, "o", color="#222", ms=7, zorder=4)
        # mark the break vertex
        bi = r.get("break_index")
        if bi is not None and 0 <= bi < len(xs):
            ax.plot(xs[bi], ys[bi], "s", color=color, ms=4, mfc="white", zorder=4)
        # line of scrimmage
        ax.axhline(0, color="#bbb", lw=0.8, ls="--", zorder=1)
        ax.set_title(f"{r['name']}\n{r['path_source']} · {r['default_depth_yards']}yd",
                     fontsize=8)
        span = max(12, max([abs(v) for v in xs] + [abs(v) for v in ys] + [1]) * 1.15)
        ax.set_xlim(-span, span)
        ax.set_ylim(-span * 0.25, span * 1.6)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=5)
        ax.grid(True, color="#eee", lw=0.5)
    fig.suptitle(f"Routes from the {group} source sheet (usable by any position)  ·  "
                 f"blue = from drawing, red = inferred from text   "
                 f"⬤ = start   □ = break   dashed = LOS",
                 fontsize=10, y=0.998)
    fig.tight_layout(rect=(0, 0, 1, 0.99))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{group}-routes.png"
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def main():
    routes = json.loads((DATA / "routes.json").read_text(encoding="utf-8"))["routes"]
    for group in ("WR", "TE", "RB"):
        p = render_group(group, routes)
        print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
