# Flag Football Playbook Builder

## What this project is

An app for building flag-football playbooks. A **coach** picks a team size and a
field size, then designs plays — placing players and drawing/assigning routes.
**Players** get read-only access to the playbook.

Planned app functionality (from `MVP APP for Flag football.docx`, for context —
most of it is **not** built yet):

- Playbook creation driven by **field size + team size**.
- Play design (coach subscription): draw your own routes, add default routes, add
  route combinations, add defenses, and get suggested routes/combinations against
  a given defense and alignment.
- Routes: standard routes plus **hot routes** from audibles; default routes
  **adjust to the defender's alignment**; coaches can **adjust a route's depth
  and break angle** when building a play.
- Defensive formations (base + opponent).
- Export to PDF; cloud backup to the user's own Google Drive / shared drive.
- Team management with Individual / Team / Coach subscription tiers.

## Current state

Two parts live here:

1. **The data foundation** — structured route and field-size data extracted from
   the source spreadsheets, plus the scripts that generate it (`data/`,
   `scripts/`, `source-data/`).
2. **A v1 app** — `app/index.html`, a single-file play builder (team sizes
   4v4–12v12, field sizes from the data). Open it directly in a browser.

The app is **wired to the generated data**: `scripts/build_app.py` embeds the
route geometry from `data/routes.json` and the team/field sizes from
`data/formats.json` into `app/index.html`, between the `APP_DATA` markers. The
app can't `fetch` the JSON at runtime because it's opened straight from disk
(`file://`), so the data is baked in at build time instead. Re-run `build_app.py`
after `convert.py` whenever the source data changes.

## Coordinate system (used everywhere for routes)

- **Units: yards.**
- **Origin:** the receiver's starting spot (not the ball). Each route is stored
  **relative to where that receiver lines up**, so one definition can be mirrored
  to either side of the formation.
- **+y = downfield** (away from the line of scrimmage).
- **+x = toward the receiver's OWN sideline** — i.e. "outside". So an out-breaking
  route has a positive-x break and an in-breaking route negative-x, regardless of
  which side of the formation the receiver is on.

The ball/line-of-scrimmage origin (y = downfield, x = offense's right) is the
*field* frame; route paths use the *receiver-relative* frame above. The app maps
receiver-relative → field by placing the receiver and mirroring x for the left
side.

## Repository layout

```
app/           The v1 play builder (single-file app/index.html, no build step).
source-data/   The source spreadsheets (inputs). Treat as read-only source of truth.
scripts/       Python that turns source-data/ into data/. Re-runnable.
data/          GENERATED JSON. Do not hand-edit (see below).
docs/          Human docs: the coach review checklist, route previews, app snapshots.
.venv/         Local Python env (openpyxl + matplotlib).
```

## The v1 app (`app/index.html`)

A single self-contained HTML file (inline CSS + JS; only external dependency is
Google Fonts). Open it directly in a browser — no server. Its route shapes, team
sizes and field sizes are embedded from `data/` by `scripts/build_app.py` (see
above), in the `APP_DATA` block; edit the source data and re-run the script, not
that block by hand. Scope:

- Offense only. A **team-size picker** (4v4 … 12v12, from `formats.json`) sets
  how many players are on the field: Centre + QB + (N−2) receivers, labelled
  X, Y, Z, H, A, … each its own colour. 5v5 = C, QB, X, Y, Z.
- A **field-size picker**: the field-size variants for the chosen size (4v4 …
  9v9, each with several variants from youth/compact up to full-regulation) plus
  a **Custom** width *and* length (playing field, goal-to-goal). Each variant
  carries its **total length, playing-field length, end-zone depth and width in
  both yards and metres**; a **Yards / Meters units dropdown** by the "Team &
  field" heading (`state.units`, `unitSel`) switches the picker labels, the note,
  and the Custom inputs between units (values are stored in yards and converted
  for display), and the note breaks the field into "playing field + two end zones".
  The default per size is the representative "standard" variant
  (`DEFAULT_PRESET` in `convert.py`). 10v10–12v12 are **deferred** (to revisit
  later) and show Custom only, with a "pending" note. Picking a field redraws the
  top-down SVG field **to scale** with a **per-team-size px/yd** (`fieldScale()`):
  every field of a given size shares one scale — the size's widest variant fits
  the column and the rest draw proportionally — so a 40×80 always reads *larger*
  than a 30×70, never smaller (capped at `SCALE_MAX` so small sizes stay a
  comfortable size). Because every option of a size fits the column at that
  shared scale, none is shrunk differently by `max-width`, which was what made a
  narrow field look bigger than a wide one. The render scale is stored in
  `GEO.scale` (drag-math reads it); a debounced window-resize re-renders so the
  fit tracks the column. The view shows the backfield (`BEHIND_YD` below the
  LOS), the playing field up to the **downfield goal line** at
  `toGoal = max(18, round(g2g/2)+4)` yd, and the **end zone** (`end_zone_yards`,
  a shaded block past the goal line, labelled "END ZONE"). **8v8 and 9v9 draw
  hash marks** — two dashed columns set `hash_from_sideline` in from each sideline
  (dividing the width into thirds), ticked each yard (`currentHash()`; Custom
  8v8/9v9 default to thirds).
- **Formations are size-aware.** 4v4, 5v5, 6v6 and 7v7 each have an explicit
  catalogue of fixed player layouts (`FORMATIONS_4V4`, `FORMATIONS_5V5`,
  `FORMATIONS_6V6`, `FORMATIONS_7V7` in `app/index.html`, from the matching
  `source-data/*v* Formations.xlsx`); `EXPLICIT_FORMATIONS` maps size → catalogue
  and `TABLE_WIDTH` gives the field width each table's coords were authored for
  (4v4 = 20 yd, 5v5 = 25 yd, 6v6 = 28 yd, 7v7 = 40 yd — coords scale with the
  chosen field width). 5v5 has **11** (Spread Right/Left (2x1), Trips Right/Left,
  Bunch Right/Left, Stack Right/Left, Diamond, Deuce (1 RB), Heavy (2 RB)); 4v4
  has **9** (Spread, Twins R/L, Stack R/L, Bunch, Strong (1 RB), Split Backs,
  Goal Line); 6v6 has **13** (Spread 2x2, Pro Twins R/L, Trips R/L, Bunch R/L,
  Quads R/L, Double Stack, I-Form (2 RB), Split Backs (2 RB), Goal Line); 7v7 has
  **13** (Spread 2x2, Empty R/L, Trips R/L, Bunch R/L, Quads R/L, Double Stack,
  Trey, I-Form (2 RB), Goal Line) with X/Y/Z/H/**F** — this app keeps the 7v7
  sheet's own 5th label "F" (not the generic "A"). The source
  sheets are descriptive (names, categories, LOS diagrams, no coordinates), so
  the coordinate layouts are an interpretation of them; the sheets' defensive
  alignments and situational matrices are out of scope. Backfield looks swap a
  receiver for a route-eligible running back (`role: "rb"`, default Flat), and
  the QB moves for under-centre/I looks. All **other sizes** (8v8, 9v9+)
  use the two generalised **Spread left / Spread right** placements (X/Z on the
  wings, slot receivers between the Centre and the near wing). Picking a
  formation sets default routes (widest WR each side → Go,
  inner WRs → Slant, RBs → Flat, Centre → No route). Every size also offers a
  **Custom** formation: it seeds from the current look, then you **drag any
  player** to place it freely (routes follow, positions clamp to the field). In
  Custom you can also **edit the roster** — add or remove skill players and
  switch any of them between **receiver and back** (WR/RB toggle + × per row,
  plus "+ Receiver" / "+ Back"), capped at `players_per_side − 2` on the field.
  Custom layouts are stored per player (`state.customPlayers`) and save/reopen
  with the play.
- **Lock / unlock toggle** (`state.unlocked`, a sliding switch in the Formation
  card). When **unlocked** (new plays and team-size changes start here) you can
  **drag any player** in any formation and edit routes/formation; when **locked**
  the formation dropdown, route dropdowns, draw buttons and roster controls are
  disabled and dragging is off, so a finished play can't be changed by accident.
  Manual drags on a **named** formation are stored as per-label position
  overrides (`state.adjust`, label → {x,y}) layered over the computed layout;
  they clear when you switch formation or size, fold into the seed when you enter
  Custom, and save/reopen with the play. Reopened plays restore their saved lock
  state (older saved plays without it open **locked**).
- Route library — the **26 coach-defined predefined routes** (Slant, Quick slant,
  Hitch, Bubble, Slip/Tunnel screen, Out, Quick out, Go, Fade, In, Curl/Hook, Dig,
  Post, Comeback, Corner, Pivot, Seam, Drive/drag, Option/Choice, Wheel,
  Ghost/reverse, Spot/Snag, Sluggo, Post corner, Post out/Shake, Out n Up) plus
  **No route**, defined as polylines in `ROUTE_LIB` in `scripts/build_app.py` and
  embedded into the `APP_DATA` block. Each path is in the receiver-relative frame
  (+x = outside), so in-breaking routes use negative x and out-breaking positive x;
  the app mirrors x per side, so one definition flips for left vs right receivers.
  The route geometry is an **interpretation** of the coach's hand-drawn route
  diagrams (descriptive source, like the formation sheets) — depths are schematic.
  Running backs default to **Bubble** (there is no "Flat" in this list).
- Route dropdowns for the **Centre and every non-QB player** (receivers plus any
  running backs; the Centre defaults to "No route" and draws in white. The QB is
  the passer, no route). Routes drawn as coloured arrows (one colour each).
- **Hand-drawn routes.** Each player row has a **✎ Draw** button: click it, then
  click points on the field to trace that player's route (live dashed preview +
  vertex dots), and **double-click / Finish / Enter** to set it (**Esc**
  cancels). A drawn route
  is stored as literal field-frame offsets from the player in `state.drawnRoutes`
  (no left/right mirror — it's exactly what you drew) and shows as **"Drawn ✎"**
  in that player's dropdown; pick any library route to switch back. Drawn routes
  save/reopen with the play and work in any formation, Custom included.
- Name + save a play (stores size, field, formation, routes); playbook list
  (reopen / delete) in `localStorage` (try/catch wrapped). Print styles export the
  field + play name + route list to PDF.
- Light/dark mode, responsive to mobile, visible keyboard focus.

Deliberately **not** in it: defence, player accounts, in-app player view,
sharing. 4v4, 5v5, 6v6 and 7v7 have their own formation catalogues; the
remaining sizes (8v8, 9v9+) still share the two generalised Spread looks —
their size-specific formations aren't modelled yet.

## `data/` is generated — never hand-edit it

Everything in `data/` is produced by `scripts/convert.py` from `source-data/`.
**Do not edit `data/*.json` by hand** — your change would be wiped the next time
the script runs. To change the data, edit the **source spreadsheet** (or the
script's logic) and re-run. The coach-facing decisions live in
`docs/data-review.md`.

### `data/routes.json`
A **single flat, position-agnostic catalogue** of routes, **de-duplicated to one
route per name** (`position_agnostic: true` at the top). A route is just a route
— **any position can run any route**; the source sheet is kept only as
provenance. 51 routes, drawn from the WR, TE and RB sheets of
`WR route running1.xlsx`. Each route has: `id` (clean name slug), `name`,
`aliases`, `usable_by` (always `"any"`), `source_sheet` (`WR`/`TE`/`RB`,
provenance only — **not** a usage restriction), `cut_depth` (raw text + parsed
min/max/default yards), `cut_angle` (raw + parsed degrees/direction),
`route_instructions`, `technique_notes` keyed by defender alignment
(`outside` / `head_up` / `inside`, null where the source is blank — RB-sourced
routes have none), `break_direction`, `default_depth_yards`, `adjustable`
(depth/angle both true), `break_index` (which path point is the main cut),
`path_source`, `measured_break_angle_deg`, and `path` (ordered `{x, y}` points in
the receiver-relative yard frame above).

Four route names (Post, Corner, Wheel, Cross) appeared on two source sheets. The
converter keeps the WR/TE definition and drops the RB-sheet duplicate (priority
WR > TE > RB). The RB backfield-release detail still lives in the source
spreadsheet if it's ever wanted as a distinct, differently-named route — see
`docs/data-review.md`.

`path_source` is `"drawing"` when the break direction/angle were measured from
the Excel diagram, `"inferred"` when the shape came from the written description.
The Excel diagrams are schematic (not to depth-scale), so **depth always comes
from the text and the drawing only supplies the break shape.** Depth and angle
are adjustable — the `path` is the default rendering.

### `data/formats.json`
The nine team sizes (4v4 … 12v12), each with `players_per_side`, a `custom`
length/width option (always allowed), and either field-size `presets`
(4v4 / 5v5 / 6v6 / 7v7 / 8v8 / 9v9, one marked `is_default`) or
`field_status: "pending_review"` with no presets (10v10, 11v11, 12v12 — to be
revisited later). Each preset (variant) carries `width_yards`/`width_m`,
`goal_to_goal_yards`/`_m` (the playing field, goal line to goal line),
`end_zone_yards`/`_m`, `total_length_yards`/`_m`, `hash_used`
(`Yes`/`Optional`/`No`), `hash_from_sideline_yards` (parsed, null where none),
`context`, and `is_default`. The default per size is the representative
"standard" variant (`DEFAULT_PRESET` in `convert.py`; falls back to the first
variant listed). Presets come from the "All Field Variants (4v4-9v9)" sheet of
`flag_football_field_dimensions_v2.xlsx`, with hash-mark geometry detailed on its
"8v8 & 9v9 Hash Marks Detail" sheet.

## Scripts

Run from the repo root with the project venv:

```
.venv/Scripts/python.exe scripts/convert.py          # regenerate data/*.json
.venv/Scripts/python.exe scripts/validate.py          # check the generated data
.venv/Scripts/python.exe scripts/build_app.py         # embed data/*.json into app/index.html
.venv/Scripts/python.exe scripts/preview_routes.py    # regenerate docs/route-previews/*.png
```

`build_app.py` carries the app's route library inline as `ROUTE_LIB` (the 26
coach-defined routes + "No route", as receiver-relative polylines interpreted
from the route diagrams), embeds all nine team sizes and their field-size presets
from `formats.json`, and rewrites the `APP_DATA` block in `app/index.html`. It
sizes the downfield view to fit the deepest route. (It no longer pulls route
geometry from `routes.json`; to change a route, edit `ROUTE_LIB` and re-run.)
`routes.json` remains the broader generated route catalogue / data foundation.

`validate.py` checks: every route has a non-empty path, ids are unique, each
format with presets has exactly one default, and the pending formats are marked
`pending_review`. It exits non-zero on failure.

## Deliberately deferred (out of scope for now)

These are intentionally **not** handled yet — don't treat their absence as a bug:

- **Route combinations / concepts** (the `*Route_Concepts*` workbooks).
- **Defenses and matchups** (defensive schemes, suggested routes vs. a defense).
- **10v10–12v12 field sizes** — to be revisited later, so they stay Custom-only.
  (4v4 … 9v9 carry field-size variants from `flag_football_field_dimensions_v2.xlsx`.)

## Attribution

Routes and field sizes are the project owner's own source spreadsheets in
`source-data/`.
