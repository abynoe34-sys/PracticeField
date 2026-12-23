# Route & field-size data review

A plain-English checklist for the coaches. Everything below was pulled straight
from the two source spreadsheets by `scripts/convert.py`. Nothing in the source
text was changed — where something looks wrong, it's listed here for you to
decide, not quietly "fixed".

Please tick each item once you've confirmed or corrected it. When you change a
decision, we update the source spreadsheet (or the script) and re-run — we never
hand-edit the files in `data/`.

Visual check: open the three images in `docs/route-previews/`
(`WR-routes.png`, `TE-routes.png`, `RB-routes.png`). Each shows every route drawn
from the starting dot. **Blue = shape read from the Excel diagram. Red = shape we
had to infer from the written description.**

---

## 1. How route shapes were built (read this first)

The Excel diagrams are **schematic sketches, not drawn to scale** — a 5-yard out
and a 15-yard out are drawn the same size. So for each route we take:

- **the shape** (which way it breaks, and the break angle) from the diagram, and
- **the depth** (how far downfield) from the written "Cut depth" text.

Depth and angle are stored as **adjustable settings** on every route, so in the
playbook builder you'll be able to slide a route deeper/shallower or change its
break angle and the drawn path updates. The numbers we loaded are sensible
starting defaults, not fixed values.

**➡️ Action:** skim the previews and tell us any route whose default depth or
break looks off. These are the quickest wins.

---

## 2. Routes whose shape was INFERRED (red in the previews)

These 23 routes had no clean diagram to read (screens, crossers, double-moves,
arcs), so their shape comes from the written description plus standard route
knowledge. **They most need a look.** (Grouped below by the source sheet they
came from — this is just where they live in the spreadsheet, **not** a position
restriction; see section 7.)

- **From WR sheet (12):** Bubble, Slip/Tunnel screen, Fade, Seam, Drive/drag,
  Wheel, Deep over/drag, Ghost/reverse, Sluggo, Post corner, Post out/Shake,
  Out n Up
- **From TE sheet (5):** Center, Cross Hash, Cross, Shallow cross, Arrow
- **From RB sheet (6):** Swing, Loop, Flat, Rub, Shoot, Dump

The other 28 routes (blue) had their break direction and angle measured from the
diagram.

**➡️ Action:** for each red route, confirm the drawn shape matches what you
coach, or tell us the correction.

---

## 3. Blank cells in the source (nothing to extract)

These are genuinely empty in the spreadsheet — not a loading error.

**Defender-alignment technique notes left blank:**
- **Bubble** — "head-up" and "inside" blank (only "outside" note: *"No
  instructions, should not be covered this close"*).
- **Slip/Tunnel screen** — "head-up" and "inside" blank (same single note).
- **HOT** (TE) — all three alignment notes blank.
- **All RB routes** — the RB sheet has **no defender-alignment columns at all**,
  so every RB route has empty technique notes. (Expected — flagging so it's a
  decision, not a surprise.)

**Cut-angle left blank:** most routes have no written cut angle (we used the
diagram-measured angle instead where possible). Fully blank angle *and* no
measurable diagram: the inferred routes in section 2.

**Other blanks:** GO (no depth or angle), Fade (no angle or instructions),
Slice / Look Out / RB Corner (no instructions), RB Wheel/Swing/Loop/Dump (no
angle or instructions).

**➡️ Action:** fill in any of these you want captured, especially RB
defender-alignment coaching if you want it per-alignment like WR/TE.

---

## 4. Likely source errors (wording that changes meaning)

**"Hard cut out" on in-breaking routes** — the instruction text for these three
in-breakers reads *"Hard cut **out** at the designed depth"*, which looks
copied from the Out route:

- [ ] **in** — breaks inward, text says "cut out"
- [ ] **Dig** — breaks inward, text says "cut out"
- [ ] **Post** — breaks inward toward the posts, text says "cut out"

We loaded the text **exactly as written** and set the break direction correctly
(inward) from the diagram, so the drawn shapes are right — but the written
coaching note still says "out". **➡️ Action:** confirm you want these reworded to
"cut in" in the source.

**Spelling that could confuse a player** (kept as-is; meaning is still clear):
- "Stright"/"stRAIGHT" → straight (several rows)
- "insside" (Quick slant), "jaming"/"jaming" → jamming, "Paralell" → parallel
  (Drive/drag), "Havbe" → have (TE Waggle), "frm" → from, "ans" → and,
  "aup" → up (Seam), "rout"/"yrds" (Comeback).

**➡️ Action:** optional clean-up pass on wording — none of these change a route's
shape, so low priority.

**Worth a sanity check (shape-level):**
- [ ] **Waggle** (TE) — we drew it as an in-breaker; confirm it isn't an
  out/boot route.
- [ ] **Bend** (RB) — drew as a flat in-cut; confirm the intended angle.
- [ ] **Dump** (RB) — drew as a short out; confirm it's a checkdown and its depth.

---

## 5. Field sizes

**Loaded (official presets) — please confirm the default we chose per format:**

| Format | Default we set | Other presets available |
|--------|----------------|-------------------------|
| 5v5 | **NFL FLAG (Option A)** — 50 goal-to-goal ×25 wide | IFAF, USA Football, NFL FLAG Option B (40×25) |
| 7v7 | **NFHS (Option 1)** — 80 ×40 | NFHS Opt 2/3/4, NIRSA, USA Flag 7's |
| 8v8 | **NIRSA Co-Rec** — 80 ×40 | iFlag 8v8, Sun Bowl 8v8 |

Every format (including these) also offers a **Custom** option where you enter
your own length and width.

- [ ] Confirm or change each default above.

**Still to be provided — no sizes loaded yet (marked "pending"):**

- [ ] **4v4** — field size to decide
- [ ] **6v6** — field size to decide
- [ ] **9v9** — field size to decide
- [ ] **10v10** — field size to decide
- [ ] **11v11** — field size to decide
- [ ] **12v12** — field size to decide

These formats exist in the data with no presets, ready for you to drop sizes in.
(The source sheet has a "4v4 & 6v6 Clusters" tab with modal/common footprints we
can turn into presets if you want a starting point.)

---

## 7. Routes are one shared list (any position)

The routes are stored as **one flat catalogue — any position can run any route.**
The WR / TE / RB grouping is only where each route came from in the spreadsheet,
not a restriction on who can run it.

**Duplicates removed.** Four route names appeared on two source sheets. We now
keep **one route per name**: the WR/TE definition wins (those are the primary
descriptions and carry the defender-alignment technique notes), and the RB-sheet
copy was **dropped**:

| Route kept | Dropped | What the dropped RB copy said |
|------------|---------|-------------------------------|
| Post (from WR) | RB Post | backfield release, second cut at 10 yd |
| Corner (from WR) | RB Corner | get 10 yd deep, cut to 15 outside |
| Wheel (from WR) | RB Wheel | more inside alignment |
| Cross (from TE) | RB Cross | get outside the tackle, then cut inside |

- [ ] If you ever want the RB-specific release captured, it's still in the source
  spreadsheet — tell us and we'll add it as a distinct, differently-named route
  (e.g. "RB Post"). Otherwise nothing to do; every route name is now unique.

---

## 8. Summary counts

- **Routes:** 51 total in one position-agnostic list, de-duplicated to one route
  per name (by source sheet: WR 28, TE 13, RB 10; 4 RB duplicates removed).
- **Shapes:** 28 read from diagrams, 23 inferred from text.
- **Formats:** 9 (4v4–12v12). Presets loaded for 5v5, 7v7, 8v8; the other six are
  pending your field sizes.
