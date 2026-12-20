# F57: Material price lists on the classification tree

**Status:** Phase 1 built 2026-12-20 (D-1528): A, B, D and G, the manufacturer and the Library tab. It is waiting
for the founder to use it. C (batch grid and CSV), E (each project's list order) and F (framing through price lists)
were built 2026-12-20 (D-1531), with "Priced from <list>". G is switched on for the bench by the flag `csi_template_v2` (D-1529, 2026-12-20); on staging it stays off
until his and Abdullah's yes. D-1529 also narrows a top level of another system to its CSI divisions and puts the
fittings allowance on the bought quantity. D-1530 (2026-12-20) lays out the takeoff panel's Library tab: the library
picker and +, one search (category too), the price lists; a list opens in a dialog with its category tree and items.
The founder's answers and his changes to this plan are D-1528, D-1529, D-1530 and D-1531.
Where they differ from the sections below, those decisions win:
- today's rows are extended, not copied (§4.2);
- no item markup (Q3);
- the manufacturer is a field on the item;
- the naming is Library, Materials (price lists) and price list.

**Reference:** `docs/reference/Material_Categories_by_Division.xlsx` (sheets "Categories", 157 rows over 25 divisions,
and "Item fields", 19 fields). It is read only. It stays out of git and the mirror (`intelcost-infra/.gitignore` line 35) and is not
uploaded anywhere.

**The goal.** A takeoff item already has a classification (for example DIV 09 › Ceilings › Acoustical Tile). When a
Material cost component is added to it, the material picker opens already narrowed to that node and its children
(2x2, 2x4, Tegular…), with **Show all** to widen. This works the same in the measurement dialog's Cost Components
(create), in Properties, and in the Estimating tab. An item with no classification starts the picker at the top of the
tree. **No new category tree:** the lists hang on the classification trees each workspace already has.

---

## 1. Lists are named price books

- **A list** is a named price book: "ABC Supply 2026 Q1", "Company standard". It holds a name, an optional supplier and
  note, a valid-until date for the whole list, its creator, and whether it is archived. Each workspace has exactly one
  **default list** ("Company standard" unless renamed).
- **An item** belongs to one list and is tagged to **one** classification node: the deepest node that fits. The tag
  is a node uuid in one system (the system the person was working in).
- **Across systems.** An item tagged in one system shows under the linked node in the other systems through the
  **existing crosswalk** (`wagecalc/scope.py`: a node maps to a CSI code by its own crosswalk row, or else its nearest
  parent's). The crew suggestions by node already use this rule. CSI is the hub:
  - A UniFormat, NRM or CESMM host node is turned into its CSI code.
  - An item tagged in any system is turned into its CSI code the same way.
  - The two are then compared on the CSI tree.
  - A node the crosswalk never reaches, even through its parents, matches only items tagged in its own system.
    "Show all" still finds everything.
- **Which items the picker shows** (Q1). The host node's own items and its children's come first. Next come items
  tagged directly on its **parents** (sub-scope, then scope, then division), nearest first. This is needed because the
  tree is built by **work** ("Building Concrete › Slab on Grade"), while many materials cross work nodes. Rebar, ready
  mix, framing lumber, conduit and copper pipe each fit no single work node (§7.2). Tagged at their scope or division,
  they show on every item under it, after the node's own materials.
- **User-added levels** need nothing special. A person's own node under Acoustical Tile is a child like any other, and
  it takes its parent's crosswalk link.

## 2. Item fields

These follow the "Item fields" sheet. Each field lists where it lives.

| Field | Stored | Notes |
|---|---|---|
| List | `mat_list_item.list_id` | Required |
| SKU / item code | `sku` | Optional |
| Description | `description` | Required. It becomes the component's name |
| Division, Category, Subcategory | **One node tag**, `classification_ref_id` | The division and levels come from the node, so there is no separate Category text. Import accepts a code (`09.05.01`) or a path ("09 › Ceilings › Acoustical Tile") |
| Size / spec | `size_spec` | Used for matching, including F55's lumber sizes (§5) |
| Buy unit | `buy_unit` | Required: SHEET, STICK, ROLL, BOX, CARTON, BAG, TON, CY, GAL, EA, LF, SF, MBF… |
| Coverage per buy unit | `coverage` | Takeoff units in one buy unit: 1 SHEET = 48 SF, 1 STICK = 20 LF, 1 TON = 0.7 CY. Required when the buy unit differs from the takeoff unit; otherwise 1 |
| Takeoff unit | `takeoff_unit` | Required: SF, LF, EA, CY, SY… |
| Round up to whole buy units | `round_whole`, default **yes** | Orders whole sheets, sticks and boxes |
| Cost per buy unit | `cost` | Blank shows "Missing price", never $0 |
| Markup % | `markup_pct` | Q3 |
| Waste % | `waste_pct` | Blank takes the node's default (§2.1) |
| Fittings allowance % | `fittings_pct` | Pipe and conduit nodes only. Blank takes the node's default |
| Supplier, Quote ref, Quote date, Valid until, Notes / link | as today's prices (`supplier`, `quote_ref`, `quote_date`, `valid_until`, `note`, links) | Past valid until shows "Quote expired" and keeps pricing (today's rule, D-858 Q20). Links reuse `mat_price_link`'s fields |
| Material key | `mat_key` | Not typed. It is the item's identity across lists (§4.2) |

### 2.1 Node defaults

A node's default **Waste %** and **Fittings allowance %** live in `mat_node_setting` (workspace, node). An item with
no value of its own reads them up the tree: its node, then the parent, and so on to the division. The workbook's "Waste
% guide" is offered as each node's starting value when the approved nodes are set up. It is a suggestion the company
edits. Fittings defaults go only on pipe and conduit nodes: 21.03, 22.02, 22.03, 22.07, 23.07, 26, 27.02, 33.01.01,
33.03.01 and .05, 33.05.01, 33.07.01.

## 3. Adding items

1. **New item.** A dialog with the fields above. The node is chosen with the existing `ClassificationPicker`, which
   searches every level and has "+ Add sub-scope" for whoever manages classification. The node defaults show
   greyed until a value is typed.
2. **Batch insert grid.** Paste from Excel into a grid whose columns are the item fields:
   - Each cell is checked as typed: a unit it does not know, a coverage needed but missing, a node code not found.
   - Bad cells are marked and the rest can still be saved.
   - The classification comes either from a column per row or once **for the whole batch** (one picker above the
     grid; a row's own column wins).
   - Saved as one batch, with one undo.
3. **CSV import with column mapping.** This extends today's `ImportPrices.tsx`:
   - Each CSV column maps to an item field, or is ignored. The mapping is remembered per list.
   - The classification comes from a column or is set for the whole batch, as in the grid.
   - Each row is matched to an existing material key (§4.2) with today's `materialMatch.ts` rules. Matches are
     shown for confirmation before saving.
   - "Replace this list's prices" or "Add to this list" is asked once.

## 4. Pricing order, and how today's prices fit

### 4.1 The order

1. **The project's own price**: today's `mat_price` rows with a project, unchanged.
2. **The project's chosen lists**, in the order chosen in project setup (Estimating › Material prices, "Price lists
   for this project"; new projects take the workspace's default choice).
3. **The workspace default list.**
4. **IntelCost's release** × the material factor, or the regional price (today's rule).

None of these found means "Missing price". `materials/service.py:resolve_many` keeps its signature and gains steps 2
and 3, so Calculate (`line_sync.py`), F55 framing and the app's preview all read the same order.

### 4.2 Lists become the home of today's prices

Lists replace today's workspace prices; they are not a second system alongside them.

- **Workspace prices move into the default list.** The migration copies each `mat_price` row with no project into the
  workspace's default list: same key, price, sell unit, supplier, quote fields and links. It then deletes the original
  rows. "Settings › Material prices" becomes "Settings › Price lists".
- **Custom materials move too.** Each `mat_custom_item` becomes an item of the default list, keeping its `custom:<uuid>`
  key, with no price until one is typed.
- **The material key stays the identity.** A list item prices one key. Two suppliers' items for "5/8 in Type X 4 ft x
  12 ft" share one key, so the project's list order decides which price wins (Q5). A key comes from:
  - an IntelCost catalog key, when the item is one Calculate writes (pipe, stone, fill and so on, matched as
    `materialMatch.ts` does today);
  - a framing key, for lumber (§5);
  - otherwise a new workspace key, `item:<uuid>`, which a later supplier's list can match onto.
- **Project prices stay.** A project price stays a `mat_price` row on the project, at the top of the order (Q6).
- **Nothing a price reads changes meaning.** A component already priced keeps its snapshot. After the move, every key
  must resolve to the same price, source, date and links as before; this is proved on throwaway copies (§8).
- **"Save as workspace price"** (F55) becomes **"Save to list…"**, with the default list preselected.

## 5. Using a list item

**The picker.** Create component › Material opens it in the measurement dialog (create and Properties) and in the
Estimating tab. It has:
- the host's node and path at the top;
- a search box;
- the narrowed list from §1, grouped by node, each item with its list name, buy unit and price;
- **Show all**, which widens to the whole tree;
- a list filter ("This project's lists", "All lists").

If F56's Library tab is built, its Materials category shows these same lists, so there is one home, not two.

**What a pick makes.** One Material component, in the unit the item is sold in (F38's convention):

| Component field | From |
|---|---|
| `name` | description (and size / spec) |
| `mat_key`, `sell_unit` | the item's key and buy unit |
| `unit` | the buy unit |
| `qty_formula` | `QTY / coverage`, in the host's takeoff unit (`QTY` when coverage is 1) |
| `sell_factor` | coverage, as today's loose-CY rule stores a factor |
| `wastage_pct` | the item's waste %, else the node's |
| `round_to` | 1 (a whole buy unit) when round up is on |
| `unit_price` | cost per buy unit (with markup, Q3) |
| `price_source`, `price_basis`, `price_date`, `price_snapshot` | the list's name, quote and date: "ABC Supply 2026 Q1 · Quote 4471 · 2026-01-15", snapshotted. A later list change shows today's "Price changed: Update" |

**Rules for a pick:**
- **Unit mismatch.** When the item's takeoff unit is not the host's unit (an SF board item on an LF wall line), the
  component's dialog opens filled in and asks for the conversion (for example "height ft"). It is never guessed.
- **Fittings allowance.** On a pipe or conduit node with an allowance %, a second component, "Fittings allowance (10 %
  of pipe)", is added with today's `pct_of` link to the pipe component. It can be removed like any other. Lines that
  Calculate writes keep their own allowances (F38) and get no second one.
- **F55 framing.** A framing item's lumber resolves through the same order. In a list, a framing group matches an item
  when:
  - the item is tagged under the framing item's node, or 06.01 Rough Carpentry when the framing item has none;
  - its size / spec folds to the framing size (2x10);
  - and its buy unit fits the framing pricing: STICK or EA with coverage equal to the bought length for "piece"; LF
    for "lf"; MBF for "mbf".

  The first match in list order wins. Two matches in the same list show "Two list items fit 2x10 16 ft" in Needs
  attention. Today's exact `framing:` keys still resolve first, so nothing already priced moves.

## 6. What already exists and is reused

- **Classification:** the trees, the codes and the `ClassificationPicker` (search, browse, "+ Add"); the items'
  `classification_ref_id`; `masterformat.py`'s "add a node when first needed", which the approved gap nodes reuse.
- **Cross-system links:** the crosswalk and its nearest-parent rule (`wagecalc/scope.py`), as the crews per node use
  them (`CrewSettings.tsx`). This is lifted into one pure helper both features call.
- **Materials:** `mat_price` and `mat_price_link`, `resolve_many`, the snapshot and "Price changed: Update", "Quote
  expired", `ImportPrices.tsx`, `materialMatch.ts`, `OrderTiers.tsx`, `SaveWorkspacePrice`, the components'
  `sell_unit`, `sell_factor`, `round_to`, `wastage_pct` and `pct_of`.
- **Components:** F54's Cost Components section and kind picker, `ComponentDialog.tsx` and `useComponentEditor.tsx`,
  the Estimating tab's add-component path.

---

## 7. Gap check: the workbook's "Categories" against the existing CSI tree

Compared with the **default CSI template** every workspace is seeded with (`csi-default-v1.txt`: 29 divisions, 225
scopes, 1,106 sub-scopes, 473 level-4 nodes). A workspace that added nodes or ran "Move to MasterFormat" (D-1276 4b)
is checked again when the nodes are applied.

**Totals for the 157 rows:**
- **Map to existing nodes:** about 100 rows.
- **Fit no single work node:** about 25 rows (materials that cross work nodes; §7.2 says where they would be tagged).
- **Need new nodes:** the rest, for **10 new sub-scopes (plus 1 optional) and 25 new level-4 nodes**.
- **No new divisions or scopes.**

Codes are proposals: each takes the next free number in its parent when applied. **Nothing is added until approved.**

### 7.1 Proposed new nodes, by division

| Div | Proposed | Level | Under | For the workbook's |
|---|---|---|---|---|
| 01 | none | | | every row maps: fencing and barricades 01.05.01–02, protection 01.05.04, signs 01.08, temp lighting 01.03.02 |
| 03 | 03.03.08 Lintels & Sills | sub-scope | 03.03 Precast Concrete | Precast elements: lintels, sills |
| 04 | none | | | block 04.01, brick 04.02 (fire brick 04.05.02), stone 04.03 and 04.04; flashing and weeps are at 07.09.06 |
| 05 | 05.05.09 Fasteners & Anchors (**optional**, §7.2) | sub-scope | 05.05 Miscellaneous Metals | Fasteners & connectors |
| 06 | 06.03.02.05 LSL | level 4 | 06.03.02 Engineered Lumber | LSL (glulam, LVL, PSL and I-joists exist) |
| 06 | 06.04.01.05 Jambs | level 4 | 06.04.01 Interior Trim | Trim: jambs |
| 07 | 07.01.01.05 Drainage Board | level 4 | 07.01.01 Below-Grade | Below-grade: drainage board |
| 07 | 07.06.02.04 Fasteners & Plates | level 4 | 07.06.02 Roof Insulation | Roof insulation fasteners and plates |
| 08 | 08.01.03.03 Pre-Hung | level 4 | 08.01.03 Wood Doors | Pre-hung units |
| 08 | 08.05.01.05 Fiberglass | level 4 | 08.05.01 Windows | Fiberglass windows |
| 08 | 08.07.07 Glass Types, with .01 Insulated Units, .02 Tempered, .03 Laminated | sub-scope + 3 level 4 | 08.07 Glazing | Glass & mirrors (mirrors exist at 08.07.04) |
| 09 | 09.01.02.03 Resilient Channel | level 4 | 09.01.02 Furring | Studs & furring: resilient channel |
| 09 | 09.02.08 Exterior Gypsum Sheathing | sub-scope | 09.02 Gypsum Board | Wallboard: exterior sheathing |
| 09 | 09.04.07 Setting Materials, with .01 Thinset & Mortar, .02 Grout | sub-scope + 2 level 4 | 09.04 Tile | Setting materials (backer board, trim and membranes exist) |
| 09 | 09.05.09.01 Main Tees, .02 Cross Tees, .03 Wall Angle, .04 Hanger Wire | 4 level 4 | 09.05.09 Suspension Grid | Suspension grid |
| 09 | 09.06.02.04 Pad | level 4 | 09.06.02 Carpet | Carpet pad |
| 10–14 | none | | | all rows map (10.02–10.07, 11.01/11.04/11.05, 12.03/12.04/12.07, 13.01, 14.01–14.02) |
| 21 | 21.03.09 Riser Valves & Trim | sub-scope | 21.03 Sprinkler Systems | Alarm and check valves (FDC 21.02.03, backflow 21.02.02, flow and tamper 28.02.02 exist) |
| 21 | 21.03.10 Hangers & Bracing | sub-scope | 21.03 Sprinkler Systems | Hangers & supports, seismic bracing (Divisions 22 and 23 have theirs) |
| 22 | 22.02.04.05 Shutoff Valves, .06 Pressure-Reducing Valves | 2 level 4 | 22.02.04 Valves & Specialties | Ball, gate, check valves and PRVs (backflow and mixing valves exist) |
| 23 | none | | | duct 23.05.01 (Flex as level 4), insulation 23.05.04, devices 23.05.02, dampers 23.05.03, equipment 23.02–23.06, line sets 23.07.02, hydronic 23.07.01, controls 23.09 |
| 26 | 26.04.06 Boxes, Rings & Plates | sub-scope | 26.04 Branch Power & Devices | Device boxes, 4 in square, rings, cover plates (floor boxes exist at 26.04.04) |
| 26 | 26.02.03.03 Breakers | level 4 | 26.02.03 Panelboards | Breakers |
| 27 | 27.03.01.03 Coax | level 4 | 27.03.01 Horizontal Cabling | Coax (Cat6, Cat6A and fiber exist) |
| 28 | none | | | fire alarm 28.02, security 28.03–28.04 |
| 31 | 31.02.09 Check Dams | sub-scope | 31.02 Erosion & Sediment Control | Check dams |
| 31 | 31.07.02.03 Fly Ash | level 4 | 31.07.02 Stabilization | Fly ash (lime and cement exist) |
| 31 | 31.10.01.04 Timber | level 4 | 31.10.01 Driven Piles | Timber piles |
| 32 | 32.06.06 Precast Curb | sub-scope | 32.06 Paving Specialties | Precast curb (landscape edging exists at 32.12.06) |
| 33 | 33.01.10 Fittings | sub-scope | 33.01 Water Utilities | MJ fittings (valves, hydrants, tapping sleeves and restraints exist) |
| 33 | 33.05.02.05 Flared End Sections | level 4 | 33.05.02 Structures | Flared end sections |

**Count:** 11 sub-scopes (10 if 05.05.09 is left out) and 25 level-4 nodes.

### 7.2 Rows that cross work nodes: tagged at a scope or division (Q2)

These are materials, not work, so they fit no single work node. Tagged as below, they show on every item under that
node through §1's parent rule. No new node is proposed.

| Workbook rows | Tag at |
|---|---|
| 03: ready-mix (structural mixes, fill and specialty mixes), rebar, welded wire and fibers, rebar accessories, form panels and lumber, form accessories, joints and waterstop | 03 Concrete |
| 03: curing | 03.01.16 Under-Slab Prep (vapor retarder exists at 03.01.16.02) |
| 04: mortar and masonry grout, veneer ties | 04 Masonry (joint reinforcing exists at 04.01.04) |
| 05: bolts, wedge anchors, welding rod, powder-actuated pins | 05 Metals, or the optional 05.05.09 |
| 06: framing lumber (studs, joists, plates) | 06.01 Rough Carpentry |
| 06: wood panels (plywood, OSB, subfloor) | 06.02 Sheathing |
| 09: paint and primers | 09.10 Painting & Coating |
| 21: sprinkler pipe and fittings | 21.03 Sprinkler Systems |
| 22: copper, PEX and CPVC pipe, fittings and joining materials | 22.02 Domestic Water |
| 22: PVC and ABS DWV pipe and fittings, cast iron soil pipe | 22.03 Sanitary Waste & Vent |
| 23: sheet-metal duct (rectangular, spiral) | 23.05.01 Ductwork |
| 26: conduit, conduit fittings and supports, building wire | 26 Electrical |
| 27: cable management, innerduct | 27.03.04 Racks & Cabinets, 27.02 Pathways & Backbone |
| 31: sand, #57 stone | 31.04 Excavation & Backfill, 31 Earthwork |
| 33: wyes, couplings | 33.03.02 Laterals |

### 7.3 Divisions that differ between the workbook and the tree

The tree's place is used; the workbook's division column is only a guide.

| Workbook rows | The tree has them at |
|---|---|
| 03 anchors and embeds | 05.05.02 Embeds & Anchors, 05.01.07 Base Plates & Anchor Bolts |
| 06 cabinets, countertops | 12.01 Casework, 12.02 Countertops (06.05.01 Custom Casework also exists) |
| 04 flashing and weeps | 07.09.06 Through-Wall Flashing |
| 31 pipe bedding | 33.11.02 Bedding & Backfill |

The tree also has PEMB twice (05.08 and 13.01, from legacy's template). Items should be tagged at 13.01. Cleaning up
the tree itself is not part of this plan.

---

## 8. Blocks, migration, time

| Block | What | Main files | Days |
|---|---|---|---|
| **A** | Data and the move. New tables `mat_list`, `mat_list_item`, `project_mat_list` and `mat_node_setting`; links point at an item. Move workspace prices and custom materials into each workspace's default list. `resolve_many` gains the list steps. **Proof:** on throwaway copies of priced projects, every key resolves byte-identical before and after, and the full QT passes. The move's effect on the founder's workspace is listed before it runs. | api `features/materials/{models,schemas,service,routes,lists}.py`, one migration | 3 |
| **B** | Price lists page. The lists (default first), and a list's items as a table of the §2 fields. New item with the `ClassificationPicker`, node defaults (waste %, fittings %), "Quote expired", archive a list. | app `features/material-prices/{ListsPage,ListTable,ItemDialog,NodeDefaults}.tsx`, `pages/SettingsMaterialPrices.tsx` (renamed Price lists) | 3 |
| **C** | Batch insert grid (paste, cell checks, classification per row or batch, one undo) and CSV import with column mapping (remembered per list, key matching, replace or add) | app `features/material-prices/{BatchGrid,ImportPrices}.tsx`, `lib/estimate/materialMatch.ts`; api batch route | 3 |
| **D** | The picker: narrowed by node (children, then parents), across systems through the crosswalk, Show all, search, list filter. Wired into the measurement dialog's Cost Components (create and Properties) and the Estimating tab. The pick becomes a component with the conversion, waste, round up, markup and snapshot; unit mismatch asks; fittings allowance component. The crosswalk rule is lifted into one pure helper. | app `features/material-prices/MaterialPicker.tsx`, `lib/estimate/listComponent.ts` (pure), `features/estimate/{CostKindPicker,ComponentDialog}.tsx`; api `features/classification/links.py` (from `wagecalc/scope.py`), a picker route by node | 3.5 |
| **E** | The project's chosen lists and their order (project setup and Estimating › Material prices); the order in reports ("Priced from ABC Supply 2026 Q1"); "Save to list…" | app `PricesPanel.tsx`, project setup; api `project_mat_list` routes | 1.5 |
| **F** | F55 framing through lists (size, length and pricing match; the "two items fit" notice) | api `features/takeoff/framing_sync.py`, `materials/service.py` | 1.5 |
| **G** | After approval: the gap nodes. They are added to the CSI template as a new template version in the bucket, and to existing workspaces when first needed, as `masterformat.py` does (a node a person already has with that code is kept). Node defaults are offered from the workbook's waste guide. | api `features/classification/{templates,masterformat}.py`; a bucket template release (the founder's yes on the pointer, hard rule 15) | 1 |
| **H** | Proof. Gates; full QT plus new rows (each conversion: `QTY / coverage`, waste, round up, allowance; the pricing order across project, two lists, the default list and IntelCost; the browser and the api equal); a smoke on a throwaway copy (each way in, Show all, a UniFormat project finding a CSI-tagged item, a paste of 50 rows, a mapped CSV, a framing item priced from a list) | infra QT rows | 1.5 |

**Total: about 18 working days (±25 %: 13.5 to 22.5).** Order: A, then B, then D, which makes the main goal usable
after about 9.5 days; then C, E, F, G and H.

**Phase 1 (D-1528 6), about 15 days ±25 %:**

| Part | Days |
|---|---|
| A | 3 |
| B | 3 |
| D | 3.5 |
| G | 1 |
| The manufacturer | 1 |
| The Library tab and the naming | 2 |
| Proof | 1.5 |

What remains after Phase 1:

| Block | Days |
|---|---|
| C | 3 |
| E | 1.5 |
| F | 1.5 |
| G's switch to v2 and "Add the new IntelCost nodes" | 0.5, after the founder's yes |

**Migration: yes, one file.** The four new tables, plus a rewrite of existing customer rows: workspace prices and
custom materials into the default lists, and links re-pointed. The downgrade puts them back. It carries no reference
rows (hard rule 15). The gap nodes are template data in the bucket, not in the migration.

**Not in this plan:** supplier price feeds, list versions or history, per-project copies of a list, tagging IntelCost's
own catalog items to nodes (a materials release, with Q4), and AI matching.

## 9. Questions for the founder

| # | Question | Recommendation |
|---|---|---|
| Q1 | Should the picker also show items tagged on the host node's parents (sub-scope, scope, division), after the node's own and its children's? Without it, rebar, ready mix, lumber and conduit never show on a work item. | **Yes** |
| Q2 | Tag the materials in §7.2 at a scope or division, rather than adding "materials" scopes beside the work scopes? Items are classified by work, so materials scopes would show on no item. | **Tag, no new scopes** |
| Q3 | Markup %: add it into the unit price at the pick, with the snapshot keeping cost and markup apart? The alternative is a new markup field on components. | **Into the price, shown in the snapshot** |
| Q4 | May IntelCost's catalog items show in the picker by name (no price until picked)? D-858 Q14 says defaults are never listed. This is the same question as F56 Q1. | **Yes, names only** |
| Q5 | The same material in two lists shares one key (matched on import, the person confirms), so the project's list order decides the price? | **Yes** |
| Q6 | Project prices stay as they are, at the top of the order, rather than becoming a "project list"? | **Yes** |
| Q7 | Approve the new nodes in §7.1, all or some, and whether to include the optional 05.05.09? | Your call. Nothing is added before it |

## 10. Risks

- **Work tree against material lists.** Q1 and Q2 are the answer. Without the parent rule, a third of the workbook's
  materials never show narrowed.
- **The crosswalk's reach.** It is keyed on the template's codes. Nodes a person added, and codes renumbered by "Move
  to MasterFormat", rely on the nearest-parent rule. To check in block D: on a moved workspace, crews by node still
  resolve today; the same must hold for the picker.
- **The move of workspace prices.** It rewrites customer rows in every workspace, the founder's included. Block A proves
  every key resolves the same on throwaway copies, and lists the founder's rows before it runs.
- **Matching across lists.** A wrong key match prices the wrong material. Every match is shown and confirmed on import,
  never silent.
- **Size.** A 5,000-row list must narrow by node quickly. Each item stores its node's CSI code path when saved, so the
  picker's filter is an indexed prefix match.
- **Two allowances.** A hand-picked pipe component gets its fittings allowance; a Calculate line keeps only its own.
  QT rows check that none is counted twice.
