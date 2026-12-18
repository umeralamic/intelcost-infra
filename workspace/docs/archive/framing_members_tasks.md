# F55 — Framing members

Status: **Phase 1 ✅ Live** (built 2026-12-17, blocks A to H, D-1503, D-1504, D-1505; the founder's answers D-1503). Estimate:
**Phase 1 about 33 h** with the checks; **Phase 2 about 18 h** (§7), not started.

**Out of scope:** ridges, hips and valleys. A sloped roof is drawn as one section per roof plane.

## Problem

An estimator pricing a floor, ceiling or roof needs the pieces, not the area. Today they draw an Area, then work out
by hand how many joists, rafters, trusses or steel joists fit at the spacing, how long each one is once slope,
overhang, bearing and the stock lengths it is bought in are counted, and what the rim, headers and trimmers add. The
result is typed in as cost components, and it goes stale when the area or the spacing changes.

## Solution

**Framing members** is a mode on the Area button's caret (beside Point to Point, Box, Ellipse). It draws the same
polygon and adds framing settings. The app draws the members inside the polygon with their lengths. The api works out
the pieces and writes them as **Material cost components** on the measurement, one per length group, plus rim,
headers and trimmers. Those components regenerate when the shape or a setting changes, and a price the estimator
typed is kept. **No sub-items.** Members are never stored: they are computed from the polygon, its openings and the
settings, the same way in the browser and in the api (hard rule 2, invariant 3).

---

## 1. What we reuse

| Need | Reuse | Where |
|---|---|---|
| The polygon, Box, closing, editing vertices | The Area tool and its draw modes; the item stays type SF | `lib/takeoff/engine/draw.ts` (`AREA_MODES`), `features/takeoff/components/Toolbar.tsx` (`ModeCaret`), `pages/ProjectTakeoff.tsx` (`areaMode`) |
| Openings | **Deducts**: a geometry with `role = "subtract"` and `owner_geometry_id` on a section of the same item. On a framing item every deduct is an opening. It already reduces the SF and travels with the section (move, copy, undo) | api `features/takeoff/service.py` (deduct create, around line 1895); app deduct tool |
| Pitch x/12 | The item's `pitch_mode` / `pitch_entry` / `pitch_factor` and the api's rise/run parser (one notation here: rise/run) | api `features/takeoff/pitch.py`; app `lib/takeoff/dimensions/pitch.ts` |
| Output components | F54's components on the measurement, with F38's regeneration fields: `auto_key` (what generated it), `user_fields` (what a person set, kept), `auto_qty` / `auto_gone` (an edited quantity, a row no longer produced), the dismissed tombstone (`takeoff_component_dismissed`) | api `features/estimate/models.py` (`TakeoffCostComponent`), `features/materials/line_sync.py` (the upsert pattern), `features/estimate/components.py` |
| Prices | F38's resolution, field by field: project price → workspace price → IntelCost's release × the material factor; `mat_key`, price snapshot and source; **"Missing price"**, never $0; Needs attention ("2 materials without a price"); the line and bid summary read "Incomplete" | api `features/materials/service.py` (`resolve_many`, `resolve_one`, custom materials) |
| Other costs on the measurement | F54's Cost Components section, kind picker and dialogs, unchanged | `features/estimate/{CostKindPicker,ComponentDialog,useComponentEditor}.tsx`, `MeasurementDialog.tsx` |
| Formula values | F54's shared Insert menu (Values, Derived, Dimensions, Variables) and the formula primitives (`AREA_SF`, `PERIM_FT` …) in both engines | app `features/takeoff/items/FormulaInsert.tsx`, `lib/takeoff/subItems/env.ts`; api `features/takeoff/formula.py` (`_PRIMITIVES`) |
| Proof | The shared quantity table: one cases file, both engines, hand-worked answers | infra `browser/lib/*-cases.mjs`, `quantity-table.sh`, api `drives/quantity-table.py` |

**New code:** one pure framing module per engine (`lib/takeoff/framing/` in the app, `app/features/takeoff/framing.py`
in the api), the dialog section, the canvas member layer, the regeneration service, and the BF and MBF units.

## 2. Migration: yes, one, schema only

- `takeoff_item.framing JSONB NULL`: the item's framing settings (§3.2). Null: not a framing item.
- **Direction lives on each section**, in the section's `shape_meta` (`framing_dir`: angle in real-world degrees, and how
  it was set). Two bays of one item can run different ways. `shape_meta` already travels with `vertices_json` in one
  call (invariant 2), so it needs no column.
- **No new component columns:** `auto_key`, `user_fields`, `auto_qty`, `auto_gone`, `mat_key`, `unit`, `price_*`
  cover it.
- **No reference rows.** BF and MBF are unit constants in both registries (engineering constants, not data, rule 15).
  The library has **no lumber, trusses or steel joists today**, so every framing price starts as "Missing price" until
  a project or workspace price is typed. A lumber release in `intelcost-data` is a later feature, not this one.
- Order (hard rule 12): the migration runs on the bench first, then the code that reads the column.

## 3. Phase 1 behaviour

### 3.1 The tool

- The Area caret gains a divider and **Framing members**. Picking it arms Area in framing mode; the shape is still
  drawn Point to Point or as a Box (Ellipse is not offered for framing).
- Closing the first shape opens "Name this Framing Measurement": the usual name, colour and opacity, a **Framing**
  section, Cost Components, and **no** Sub-items section.
- The sheet must have a scale (or the polygon must sit in a viewport with one), as for Area.

### 3.2 The Framing section (create and Properties)

**Since D-1510:** the main fields are Description, Size, Direction, Spacing, Waste %, Sloped (Pitch and Overhang) and
Rim; the rest sit under **More options** (closed, remembered on the device). Start is gone from the dialog. Direction's
first choice reads "Click points (draw a member)"; Spacing is a list (12", 16", 19.2", 24", 32", 48", Other…); Round
lengths' default reads "Auto (next 2 ft for lumber, exact otherwise)". Unticking Sloped clears the slope factor.

| Field | Values | Default | Notes |
|---|---|---|---|
| Description | typed | — | e.g. "2x10 #2 SYP joist", "Roof truss", "18K5 steel joist" |
| Size | typed | — | Reads as **nominal lumber** when it is `T x W` with both from 1 to 16 (`2x10`, `2 x 10`, `2×10`): board feet = T × W ÷ 12 per LF. Anything else (`18K5`, `TJI 230 11-7/8"`): no board feet |
| Sloped | checkbox | off | Shows Pitch (rise/12) and Overhang, and the note "Draw each roof plane as its own section (one per slope)." Ridges, hips and valleys are not worked out |
| Pitch | rise/12 | — | Stored in the item's pitch fields; the slope factor √(1 + (rise/12)²) applies along the member direction only |
| Overhang | ft-in | 0 | Plan (horizontal) distance past the polygon at one end of each member; × the slope factor |
| Spacing O.C. | 12, 16, 19.2, 24, 32, or typed (in) | 16 | |
| Direction | draw a member · horizontal · vertical · along the longest side (D-1508; was two clicks · horizontal · vertical · parallel to a picked side · first segment) | draw a member (an item from before D-1508: first segment) | Per section: a drawn member or a Members run pick on the section wins; re-oriented later by the handle (§3.4) |
| Start | at edge · offset (in) | at edge | Where the first member sits, from the start edge |
| Length rounding | none · up to the next ft · up to the next 2 ft | next 2 ft when Size reads as lumber, else none | Always up (Q1). The default follows Size until the person picks one |
| Bearing / extra per end | in | 0 | Added to **both** ends |
| Min length | ft-in | none | A shorter piece is bought at the minimum (Q5) |
| Cut-from stock length | ft | none | Each component then counts **stock pieces to buy**: ⌊stock ÷ length⌋ cut pieces a stock piece, within one length group (16 @ 7' from 14' stock = 8 EA @ 14'), named with the stock length. The sheet's labels still show the cut length. A member longer than the stock is bought at its own length. The optimiser across groups is Phase 2 |
| Rim / band from perimeter | on · off | off | See §3.3 and Q2 |
| Waste % | number | 0 | Rounds **up to whole pieces** in every pricing mode; LF and BF follow the pieces |
| Component name | template with [Description] [Length] [Count] | `[Description] [Length]` | e.g. "2x10 #2 SYP joist 14'". Rows are matched by `auto_key`, never by name, so [Count] can change freely |
| Show labels | on · off | on | Length labels on the sheet |
| Pricing | per piece · per LF · per MBF | per piece | Per MBF is offered only when Size reads as lumber |
| Header / trimmer doubling | none · single · double · triple | double | For openings |

A change to any field regenerates the components on Save (create: on Create).

### 3.3 The members (the rule both engines implement)

All in real-world feet, in the section's own frame: **u** along the members (the direction), **v** across them.

1. **Stations.** v₀ = the polygon's least v (+ the Start offset). Members at v₀, v₀ + S, v₀ + 2S … while below the
   polygon's greatest v, **plus one at the greatest v**. For a rectangle W across at spacing S that is ⌈W ÷ S⌉ + 1
   (W ÷ S + 1 when it divides).
   **With a drawn member (D-1508):** the members' angle is the line's and v₀ is the line's station; members at
   v₀ + kS for every whole k strictly inside the polygon (more than EPS from both edges), plus one at the least and one
   at the greatest v. The Start setting does not apply. A line on the least v gives exactly the rule above.
   **Close stations (D-1510):** a station closer than 4" to the first or last member is dropped; those two stay.
2. **Pieces.** Each station line is clipped by the polygon minus its openings. Each inside run is one piece (an L or
   a notch gives two runs on one station). Plan length P.
   **Split lines (D-1510, `shape_meta.framing_splits`):** a run crossed by a split line is cut there; each piece is its
   own P (steps 3 to 4 per piece: bearing at both ends, minimum, rounding). Only the last piece (greatest u) takes the
   overhang. Members and trimmers (D-1511: they run with the members); headers and rim are not split. A cleared section
   (`framing_cleared`) has no stations at all until a member is drawn; it keeps its split lines (D-1511).
3. **Length.** L = (P + overhang) × slope factor + 2 × bearing. Then Min length (Q5), then rounding.
4. **Groups.** Pieces of equal rounded length are one group: **one Material component**, `auto_key`
   `framing:member:<length in inches>`.
5. **Rim / band (when on).** The perimeter edges the members end on, meaning every edge not parallel to u (within 1°).
   One piece per edge, rounded, split at the stock length when longer. `framing:rim:<length>`. Edges parallel to u
   carry the first and last member and add no rim (Q2).
6. **Openings.** A member crossing an opening is cut there (its runs become shorter pieces, step 2). Per opening:
   **two trimmers**, one at each side of the opening that is parallel to u, full member length across the section;
   **two headers**, one at each side across u, length = the opening's width across u. Each × the doubling's plies.
   They are components `framing:trimmer:<length>` and `framing:header:<length>`. Trimmers are **added** to the
   regular members (Q3).
7. **Quantity in the pricing mode.** pieces = ⌈n × (1 + waste)⌉. With a stock length K ≥ L: bought = ⌈pieces ÷
   ⌊K ÷ L⌋⌉ at length K; otherwise bought = pieces at length L. Per piece: bought EA. Per LF: bought × its length, in
   LF. Per MBF: bought × its length × T × W ÷ 12 ÷ 1000, in MBF.

### 3.4 On the sheet

- Each framing section draws its members as thin lines in the item's colour, clipped to the polygon minus its
  openings, with the length label on each piece (Show labels). Trimmers and headers are drawn doubled as set.
- A **direction handle** at the section's centre (an arrow along u). Dragging it turns the members, snapping to the
  section's edges and to horizontal and vertical. Releasing writes `framing_dir` (one history step, regeneration with
  it). The right-click menu repeats the four Direction picks.
- Openings are drawn with the existing deduct tool on a framing item ("Add opening" in its right-click menu names
  it). An opening outside its section is refused, as a deduct is.
- Above `HEAVY_SHAPES` the member lines draw once per landing, as markups do (D-654).

### 3.5 The components

- **Regenerated by the api** whenever the item's framing, pitch or geometry changes, in the same transaction and the
  same history step (Undo brings back the shape and the components together).
- **The person's edits are kept,** using F38's table: a typed price is kept and the quantity updates; an edited
  quantity is kept and shows "Framing now has 18 EA: Apply"; a deleted generated row is not recreated (Restore offers
  it back); a group no longer produced is removed when untouched, kept and marked "No longer in framing" when edited.
- **Price lookup:** `mat_key` = `framing:<description, folded to lower case, spaces collapsed>:<size>` plus
  `:<length ft>` in per-piece mode, `:lf` per LF, `:mbf` per MBF (D-1504: a price is never read in another unit). Resolved project → workspace → IntelCost's release. **Exact match only**, no fuzzy
  matching. No match: "Missing price", counted in Needs attention, the line "Incomplete". A typed 0 is a price
  ("Confirm none").
- **"Save as workspace price"** on each framing component reading "Missing price" (and on one whose price was typed
  on it): it saves the price, typed there or in its small form, as the workspace's price for that key, so the same
  description, size and length resolves on the next project. Saving it fills every project waiting on the key
  (D-927's fill). It needs the workspace library capability, as Settings › Material prices does; without it the
  button is not shown.
- **The Takeoff panel row** of a framing item shows the pieces as a second line under its SF, e.g. "16 EA · 224 LF"
  (all pieces, waste and stock included, and their LF).
- **Other components** (Labor, Equipment … F54) are added by hand as usual and never touched by regeneration
  (`auto_key` null).
- **Formula values** in the Insert menu's Values, a "Framing" group: `MEMBERS_EA` (all pieces, waste included),
  `FRAMING_LF_FT`, `FRAMING_BF` (lumber only; refused otherwise, naming why), `SPACING_IN`, `PITCH` (the rise per 12).
  Added as primitives in both formula engines.

## 4. Blocks (Phase 1)

| Block | What | Files | Done when | Est. |
|---|---|---|---|---|
| A | Decision logged; the migration; the settings schema; copies and snapshots carry it | api: alembic (one file), `features/takeoff/models.py` (`framing`), `schemas.py` (`FramingSettings`, validated: spacing > 0, doubling enum, MBF only for lumber), `service.py` create/update, `snapshot.py`, duplicate and paste paths | A framing item round-trips its settings; Duplicate, Paste as new item and Undo keep them; a non-framing item is unchanged | 3 h |
| B | The framing engine, twice | app: `lib/takeoff/framing/{members,lumber,groups}.ts` (pure, no React); api: `features/takeoff/framing.py` | Both engines give the same pieces for every §6 row, to 1/1000 ft | 6 h |
| C | Units and the quantity-table rows | app `lib/takeoff/units/registry.ts`, api `features/takeoff/units.py` (BF, MBF); infra `browser/lib/framing-cases.mjs`, `quantity-table.sh`, api `drives/quantity-table.py framing` | The §6 rows pass in both engines against the hand-worked answers | 2 h |
| D | Regeneration and pricing | api: `features/takeoff/framing_sync.py` (new; F38's `line_sync` pattern), called from the item and geometry write paths; `features/materials/service.py` resolution; Needs attention count | Changing spacing rewrites the groups; a typed price survives; a deleted group stays deleted; no match reads "Missing price" and is counted; "Save as workspace price" prices the key in another project of the workspace | 6 h |
| E | The tool, the dialog, the panel row | app: `draw.ts` / `Toolbar.tsx` (the caret entry), `MeasurementDialog.tsx` (Framing section; Sub-items hidden; the roof-plane note), `ProjectTakeoff.tsx` (create path, Properties), the Takeoff panel row | Framing members draws a polygon, the dialog saves every field, Properties edits them, Sloped shows Pitch, Overhang and the note, MBF hidden and rounding none for `18K5`; the panel row reads "16 EA · 224 LF" under its SF | 6 h |
| F | The sheet | app: a framing layer in `features/takeoff/components/SheetCanvas.tsx` (or its markup layer), the direction handle, the right-click picks, "Add opening" | Members and labels match the components; dragging the handle turns them and regenerates; an opening cuts members and adds headers and trimmers | 6 h |
| G | Formula values | app `FormulaInsert.tsx`, `lib/takeoff/subItems/env.ts`; api `features/takeoff/formula.py` | A Labor component's formula `MEMBERS_EA * 0.25` prices the same in the dialog and the Estimating tab | 2 h |
| H | Browser checks and close-out | — | §5 passes on a throwaway; FEATURES, MANAGER, the mirror | 2 h |

After each block: the gates, the quantity table, one browser check on a throwaway (D-1321 setup recorded).

## 5. Browser checks (Phase 1)

- The 20' × 14' floor (§6 row 1) drawn as a Box: 16 members labelled 14', one component "… 14'" 16 EA.
- Spacing to 24": the component becomes 11 EA with no duplicate row; a typed $25.00 survives the change.
- An opening drawn inside: the members cut, headers and trimmers appear on the sheet and as components.
- The direction handle turned 90°: the members run the other way and the components follow; Undo puts both back.
- Delete the measurement: no component is left in the Estimating tab; Undo restores all of them.
- An unpriced group: "Missing price" on the row, Needs attention counts it, the bid summary reads "Incomplete".
- "Save as workspace price" on it: the row is priced, and a framing item of the same description, size and length in a
  second project of the workspace is priced from it.
- A stock length of 14' on 7' members: the component reads 8 EA @ 14', the sheet's labels 7'.
- The Takeoff panel row: "16 EA · 224 LF" under the SF.
- A second user and a view-only seat: the framing section is read-only, as Properties is today.

## 6. Quantity-table rows (worked by hand)

Conventions: Start at edge; bearing 0; waste 0; rim off; Min length none, unless the row says otherwise.
"Across" is the direction the members are spaced in.

| # | Case | Hand-worked answer |
|---|---|---|
| 1 | 20' × 14' rectangle, members 14' long (spaced across 20'), 16" O.C., rounding next 2 ft | Stations 0, 16 … 224 in (15) + one at 240 in → **16 pieces @ 14'**; 224 LF |
| 1r | Row 1 with rim on | **+ 2 rim @ 20'** (the two 20' edges; the 14' edges carry the end members) |
| 2 | Sloped 6/12, overhang 1'-0", plan run 12' along the members, 20' across at 24" O.C., rounding next 2 ft | Factor √1.25 = 1.118034; (12 + 1) × 1.118034 = 14.534' → **11 pieces @ 16'** (raw 14.534'); 0..216 in (10) + 240 in |
| 2n | Row 2, rounding none | **11 @ 14.534'** |
| 3 | "Roof truss", no size, 30' span, 40' across at 24" O.C., rounding left at its default, per piece at $185.00 | No size reads as lumber, so the default is **none** (D-1503 2). 0..456 in (20) + 480 in → **21 @ 30.00'**; 21 × $185.00 = **$3,885.00** |
| 4 | "18K5 steel joist", size 18K5, 25' span, bearing 4" each end, 48' across at 48" (typed) O.C., rounding left at its default, per LF at $14.50 | 18K5 is not lumber: rounding **none**. L = 25' + 8" = 25.6667'; 0..528 in (12) + 576 in → **13 pieces**; 13 × 25.6667 = 333.667 LF × $14.50 = **$4,838.17**. MBF not offered |
| 5 | L-shape: [0,20] × [0,10] ∪ [0,10] × [10,20] ft, members vertical, 16" O.C., rounding next 2 ft | Stations 0..112 in (8) span 20'; 128..224 in (7) + 240 in span 10' → **8 @ 20' and 8 @ 10'**, two components; 240 LF |
| 6 | Row 1 with a 3' × 10' opening: 3' across (x 84 to 120 in), 10' along (y 2' to 12'), doubling double | Stations 96 and 112 in cross it → each cut into 2' + 2'. **14 @ 14'** (members), **4 @ 2'** (the tails, their own group), **trimmers 4 @ 14'** (2 sides × 2 plies), **headers 4 @ 4'** (2 sides × 2 plies; 3' rounded to the next 2 ft) |
| 7 | Row 1, "2x10 #2 SYP joist", size 2x10, waste 10 %, per piece at $25.00 vs per MBF at $900.00 | Pieces ⌈16 × 1.10⌉ = 18. Per piece: 18 × $25.00 = **$450.00**. Per MBF: 18 × 14' = 252 LF × 2 × 10 ÷ 12 = 420 BF = 0.420 MBF × $900.00 = **$378.00** |
| 8 | Row 1 with no price at any level | The component reads **"Missing price"** (total null, never $0.00); Needs attention counts 1; the line reads "Incomplete" |
| 9 | 20' × 7' rectangle, size 2x8, members 7' long (spaced across 20'), 16" O.C., rounding next ft, stock 14', per piece at $16.00 | 16 cut pieces @ 7'; ⌊14 ÷ 7⌋ = 2 a stock piece → **8 EA @ 14'** (labels 7'); 8 × $16.00 = **$128.00**; per LF it would be 112 LF |

Rows 1 to 6 and 9 run through both engines (pieces and lengths). Rows 3, 4, 7, 8 and 9 also run through the api's
costing (totals to the cent).

## 7. Phase 2 (estimate only, not specced)

| Part | What | Est. |
|---|---|---|
| Blocking / bridging | Rows of blocking at a typed interval along u (or at mid-span), pieces = the gaps between members, its own group | 4 h |
| Hangers | One hanger per member end that lands on a header, a rim or a beam edge flagged as flush; a component in EA by hanger type | 3 h |
| Cut-from-stock optimiser | First-fit decreasing across every group and the rim, headers and trimmers; the offcuts reported | 5 h |
| Per-member override | Right-click a member: set its length, or delete it. Stored by station (the member's distance along v from the start edge) in the section's `shape_meta`, so regeneration keeps it; a station no longer produced is dropped and named | 6 h |

## 8. The founder's answers (D-1503)

| Q | Question | Answer |
|---|---|---|
| Q1 | "Nearest 2 ft": round to the nearest even foot, or up to the next? | **Up** |
| Q2 | Rim: only the edges the members end on, or the whole perimeter? | **The edges they end on** |
| Q3 | Trimmers: added beside the regular members, or replacing the members at the opening's sides? | **Added** |
| Q4 | Overhang: measured horizontally (then × slope) or along the slope? | **Horizontally** |
| Q5 | Min length: a shorter piece bought at the minimum, or dropped? | **Bought at the minimum** |
| Q6 | The no-price wording | **"Missing price"** |
| Q7 | A member at a re-entrant corner of an L | **Not in Phase 1** |

The five changes with the answers: cut-from stock counts stock pieces (row 9); rounding defaults to "next 2 ft" only
for lumber; the roof-plane note and ridges, hips and valleys out of scope; "Save as workspace price"; the Takeoff
panel's second line.

## 9. Risks

1. **Two engines must agree exactly.** A station that falls exactly on a vertex or an opening's edge is where they
   split. Both use one tolerance (1e-6 ft) and the same "a station on an edge belongs to the run after it" rule,
   and the quantity table pins every such case.
2. **Real-world angles on a normalised page.** Geometry is stored 0..1 of the page box, which is not square, so
   directions and spacing must be worked in feet (the sheet's scale, or a viewport's own scale, D-1412), never in
   normalised units. A section that crosses two viewports is refused, as Area is.
3. **Regeneration against the person's edits.** It is the riskiest part, and it is why the F38 machinery is reused
   rather than written again. One history step per change, or Undo leaves components behind.
4. **Canvas load.** A large floor at 12" O.C. is hundreds of lines and labels a section; many sections on one sheet
   approach the heavy-sheet path. Labels are culled below a size on screen.
5. **No framing prices in the library.** Every group reads "Missing price" until priced. That is correct behaviour,
   but the first impression is a page of flags. Workspace prices (Settings › Material prices) are the way in; a
   lumber release in the data bucket is a separate feature.
6. **Exact-match price lookup.** "2x10 #2 SYP joist" and "2X10 #2 SYP Joist" match after folding; "2x10 SYP #2" does
   not. The price basis shows the key it looked for, so a near miss is visible.
7. **The item's own quantity stays SF** (slope-adjusted when sloped, openings deducted). The pieces are components,
   so reports that read only the item's quantity show the area, not the count.
