# General requirements from the job's duration, a Bid Form tab and a Schedule tab (plan)

Dated 2026-12-31, **revised the same evening** after the founder's plan revision. **Plan only.** Nothing here is built,
no migration exists, nothing from it is pushed. The founder's prompt of 2026-12-31 (sections A to G), his addition of
the same day (section H, the Schedule tab, which replaces A6 and the "no schedule summary" line) and his **plan
revision** (answers to P-1 to P-26, 19 fixes, two read-only jobs, the hours restated, and section F, the general
requirements list) are the brief. The two workbooks and the reference in `.private/reference/bid-form/` were read as
what the firm does today, not as the design; reference 1.6 and 2.4 list what this plan does not copy (§12).

**[P] marks a figure that is not kept in any repo** (D-1619): the firm's percents and prices, the sample bid's
quantities and amounts, and everything worked out from them. The plan with every figure, its section 7 (the starter
data drafts), section 13 (the workbooks' check) and appendices A and B (the rule tables) is
`.private/reference/bid-form/PLAN_full_2027-01-02.md`. The quantity table's rows use invented figures.

**Where the answers stand.** P-1 to P-7, P-9 to P-11, P-13 to P-18, P-20 and P-22 to P-26 are answered yes as
recommended; P-8 is yes on one condition (the audit in §19 is read before the migration is written); P-12 is yes with
fix 7; **P-19 stays open** until the founder reads §20 (the trial) and the proposals in §5.2 and §5.3; P-21's order is
changed (§14). The answers become `D-NNNN` entries when piece A1 starts, not before. **§18 lists every section this
revision changed**, §19 is the sheet audit (D1), §20 the schedule trial (D2).

**How the facts were taken.** The api and the app were read at their working trees on 2026-12-31 (api `umer-dev`
8c719f8, app 084df64), by three read-only surveys plus spot checks of every line number cited. Paths are relative to
each repo: api `intelcost-app-fastapi/`, app `intelcost-app-react/`. The reference's numbers were recomputed from the
workbooks' cells with an independent script (§13); all of them reproduce. Market figures in §7 come from the web
on 2026-12-31 and carry a grade each.

**Client data.** The sample workbook carries a project name, a person's name and a street address. None of them is
in this file, and none goes into code, docs, tests, fixtures, commits or reports.

**Features.** Proposed as three rows in FEATURES.md when the founder answers: **F59 General requirements from the
job's duration** (A), **F60 Bid Form** (B to G) and **F61 Schedule tab** (H). One spec file each under `docs/tasks/`
when a piece is picked up.

---

## 0. In short (one page, for a non-coder)

**What the firm does today.** General requirements (supervision, toilets, the site office, permits, mobilization,
final cleaning) are priced as a percent of the job's cost from a table of 19 rows by job type and size. The bid form
is a sheet that adds estimate lines by a typed bid item number, with one cell that switches between six ways of
showing markups and general requirements. Both work, and both have the faults the reference lists: a job gets
cheaper the moment it crosses a size band, a line with no bid item number silently disappears, alternates pick up
base bid numbers, nothing is rounded, and an item with no lines shows $0 with no warning.

**What this plan builds, in plain words.**

1. **General requirements built up from time.** The estimator types how long the job takes (field weeks, start-up,
   close-out) or, later, lets the Schedule tab work it out. Each general requirement line has a driver: *time*
   (a superintendent at so much a week for so many weeks; two toilets for 14 weeks), *one time* (mobilization),
   *percent of cost* (the permit), *a quantity* (final cleaning by the building area, blueprints by the sheet count)
   or *a typed amount*. Every line is an ordinary estimate line with cost components, so it takes the estimate's
   normal markups and shows in every total, column, export and AI tool like any other line. The firm's percent table
   stays as the **check** (each line beside what the table would give, flagged when more than 20% apart), as the
   **fallback** (a project or a line can still be priced by percent) and as the source of the permit and insurance
   rates. A workspace edits its own copy of the table and its own staff rates and monthly prices.
2. **A Bid Form tab**, first in Estimating. It holds the owner's form: sections (base bid, each alternate, unit
   prices, allowances, the firm's own "on the plans but not on the form"), bid items with the owner's numbers,
   units and quantities. Every estimate line gets a **Bid item** field. Lines with no bid item are never dropped:
   general requirement lines are spread over all base sections' items by cost, and every other unlinked line must be
   linked, spread or left out with a reason before the form calls itself finished. The estimator picks one switch
   (markups inside each price or as bottom lines per section), the form computes unit prices from the takeoff
   quantities, rounds them to cents, multiplies by the owner's quantities, and shows a tie-out from the estimate
   total to the bid form total: quantity differences, rounding, typed prices and what was left out. Import from
   Excel, CSV, paste or a PDF; a revised form keeps the links; export an owner's copy and a working copy.
3. **A Schedule tab** (third in Estimating, after Estimate and Wage Calculator). The estimate's lines roll up to
   activities by division and stage (electrical rough-in and electrical trim are two activities): working days
   from the crews and production the estimate already holds, stages in build order from a rule table by scope,
   trades inside a stage in parallel, stages overlapping, procurement and cure time and inspections as time with no
   crew hours, by-others gates for work the estimate does not hold. It covers the whole job or only the part the
   estimate holds, and then gives weeks on site and the number of visits. The critical path is computed and named.
   The tab shows shortest, baseline and longest, and the baseline fills the general requirements' duration fields.
   A Gantt drawn by the app, print or PDF, and an Excel export in the firm's layout.
4. **Through the user's AI app (F58):** the AI reads the bid form, the general requirements and the schedule, and
   proposes changes as change sets a person accepts in Review AI work. Three built-in AI Workflows: "Set up the bid
   form", "Check the bid form", "Build the schedule".

**Order and size (the founder's order, P-21).** D-1577 first (already promised); then general requirements step 1
(typed duration) with its read tool; then the Bid Form together with paste and Excel import, Suggest links, its read
tool and link kinds; then the Bid Form export; then the Schedule tab with its read tool; then the schedule outputs;
then the rest of import; then the workflows; then the overhead and profit suggestion. About 266 builder hours, which
at the pace F58 was built is about 95 to 120 session hours (§14). Step 1 and the Bid Form never wait for the
Schedule tab.

**What still needs the founder's answer.** The sheet audit (§19) before P-8's migration is written; the schedule
model (§5.2 crews, §5.3 overlaps, read with the trial in §20) for P-19; the general requirements line list and the
four proposed nodes (§7.5); the staffing shares against what the percent table buys (§7.1).

---

## PART 1. What exists today

Short answers with paths. "EV" is `src/features/estimate/EstimatingView.tsx` in the app.

### 1. The Estimating tab bar: how bid package tabs are made and where a new first tab would go

- A bid package is a main `takeoff_layer` (api `app/features/takeoff/models.py:70`, `TakeoffLayer`: `parent_id`,
  `multiplier`, `position`, `is_default`). Sub-layers are group rows inside the package's table, not tabs.
- The tabs are `layerTabs()` (app `src/lib/estimate/lines.ts:436`): one per main layer that has lines. The strip
  is inline JSX in EV around :4781 to :4847 (`tabs`, `activeTab`, `layerTab`). It hides when there is no tab, when
  the sidebar's "Show Layers as a Tab" (EV:4451, D-786) is off, and under Group by Cost components.
- Estimating itself is one of the sub-tabs of the project page (`src/pages/ProjectTakeoff.tsx:12708` renders
  `<EstimatingView>`; Wage Calculator is its sibling). **A fixed "Bid Form" tab goes before `tabs.map` in the same
  strip** (B1), and **a "Schedule" sub-tab goes beside Estimate and Wage Calculator** on the project page (H1).
  Neither is a new toolbar button.

### 2. The line model: line, sub-item, cost component, manual line, pay item

| Thing | Where | What matters here |
|---|---|---|
| Line | `TakeoffItem`, api `takeoff/models.py:141` | `layer_id` (:195), `parent_item_id` (:198, a sub-item), `classification_ref_id` (:266), `unit` (:208), `calculated_quantity` (:218), `manual_quantity_override` (:221), `effective_quantity` (:223). **`sheet_id` is NOT NULL (:180-185):** every line today belongs to a drawing sheet |
| Priced line | `EstimateLineItem`, api `estimate/models.py:46` | at most one per item; `wastage_pct_override` (:99), `unit_man_hours` (:100). It also allows a null `takeoff_item_id` with `manual_quantity` (:58-90); the app never uses that path |
| Cost component | `TakeoffCostComponent`, api `estimate/models.py:214` | host `takeoff_item_id` NOT NULL (:225); `kind` labor, material, equipment, subcontract, disposal, other; `qty_formula`, `pricing_mode`, `crew` JSON rows (role, decimal `count`, `hourly_wage`, `craft_code`, `rate_source`; `estimate/schemas.py:200-234`), `production_rate`, `production_basis` (units per hour or per crew day), `crew_day_hours`, `equip_rate`, `equip_basis` (hr, day, wk, mo, each), `duration_formula`, `mob_demob`, `sub_calc`, `quote_amount`, `unit_rate` (:228-256) |
| Item-level production | `EstimateItemSpread`, api `estimate/models.py:458` | `prod_per_day`, `crew_prod_per_day`, `hours_per_day` (:472-485) |
| Manual line (the app's "Insert row") | `src/pages/ProjectTakeoff.tsx:9625-9660`; `src/features/estimate/RowDialogs.tsx` | a count item with no geometry plus `manual_quantity_override` with reason "Manual line"; needs an anchor row and a sheet |
| Pay item | `EstimatePayItem`, api `app/features/payitem/models.py:11` (`estimate_pay_item`) | description, unit, `owner_quantity`, `owner_unit_price`, `link_role` (dewatering only), position; added after profit and before bond. A small precedent for "owner's quantity × price", not a bid form |
| Custom text columns | `EstimateCustomColumn`, api `estimate/models.py:153` | the pattern for a per-line text field the grid edits |

**Levels:** line = `TakeoffItem`; sub-item = a `TakeoffItem` with `parent_item_id`; component = a row under its host.
The Bid item field belongs at the item level (§4.2, B4).

### 3. Direct cost, markups, tax, bond and bid total: the order and where it is computed

- **Per line:** `computeLineCost` (app `src/lib/estimate/costing.ts:169`): quantity × (1 + wastage) × multiplier;
  wastage on material only under rules 2; components replace typed rates (`applyComponents`, :281-398); shared
  equipment last; `asShown` rounds per cost type (:465-470).
- **Per bid:** `computeBid` (app `src/lib/estimate/bidSummary.ts:190`): direct cost → overtime premium → sales tax
  (material) → rental tax → overhead → extra markups (ticks per cost type) → profit (markup or margin) → pay items →
  bond = subtotal ÷ (1 − bond%) − subtotal → total, each step rounded to the cent; `spreadCents` (:178) is the
  largest-remainder spread of cents over shares.
- **Rates:** `EstimateBidRates` (api `estimate/models.py:501`: `tax_pct`, `overhead_pct`, `profit_pct`,
  `bond_pct`, `extra` JSON ≤ 20, `tax_ticks`, `profit_mode`, `bond_public_pct`, `rental_tax_pct`; the row with a
  null `project_id` is the workspace default; routes `estimate/routes.py:857-890`, `estimate/bid_routes.py`). The
  dialog is `BidDialog` in `src/features/estimate/BidSummary.tsx`; totals show in `BidSummaryPanel` (same file,
  :174; EV:4524) and `src/features/estimate/EstimateSidebar.tsx:94-116`.
- **Where:** totals are computed **only in the browser** from every line (`deriveLines` EV:1285, `sumCosts` EV:3713,
  then `computeBid`). The Python api holds no totals. The Node runner (`src/runner/estimate.ts`) ports the same
  sequence for the AI side and the quantity table; the planned `src/lib/estimate/compute.ts` does not exist yet.

### 4. What marks a general requirement line today, and where GR scopes sit in each classification template

- **No flag exists.** Not on the classification node (`classification/models.py:39-64`), the work scope
  (:103-123) or the item. The only marker is which node the line is classified to, and a workspace can rename or
  delete nodes, so a code is not a safe key. "General conditions" appears only in docstrings.
- **Templates** are text files in the bucket under `classification/` (`csi-default-v1.txt`, `-v2.txt`,
  `uniformat-`, `nrm1-`, `nrm2-`, `cesmm-default-v1.txt`), read by `classification/templates.py:20-33,101-105`
  through `app/core/reference.py`, then seeded as `workspace_classification` rows per workspace.
- **Where the GR nodes sit**, read from the **live templates** (copied out of the api's reference cache on
  2026-12-31; F22). CSI v1 Division `01 General Requirements` has 14 level-2 nodes, each with level-3 (and some
  level-4) children: `01.01` Project Management & Supervision (Project Manager, Superintendent, Assistant
  Superintendent, Project Engineer, Project Coordinator, Safety Manager, Scheduling, Travel: Airfare, Lodging, Per
  Diem, Mileage); `01.02` Temporary Facilities (Field Office: Trailer, Furniture & Equipment, Supplies; Storage
  Containers; Temporary Toilets; Drinking Water & Ice; First Aid & Safety Supplies); `01.03` Temporary Utilities
  (Power, Lighting, Water, Heat & Ventilation, Telecom & Internet); `01.04` Construction Aids & Equipment (Aerial
  Lifts: Scissor, Boom; Forklift / Telehandler; Scaffolding; Cranes & Hoists; Small Tools & Consumables); `01.05`
  Temporary Barriers & Protection (Temporary Fencing, Barricades, Dust & ICRA Barriers, Floor & Finish Protection,
  Weather Enclosures, Tree Protection); `01.06` Temporary Controls (SWPPP, Dust Control, Noise & Vibration
  Monitoring); `01.07` Access, Traffic & Parking (Maintenance of Traffic, Flaggers, Construction Entrance, Haul
  Roads, Temporary Parking); `01.08` Project Identification (Project Sign, Temporary Signage); `01.09` Survey &
  Layout (Construction Staking, Building Layout, As-Built Survey, Elevation Certificates); `01.10` Quality Control &
  Testing (Special Inspections, Concrete Testing, Soils & Compaction Testing, Third-Party Inspections, Mockups);
  `01.11` Cleaning & Waste (Progressive Cleaning, Final Clean, Window Cleaning, Pressure Washing, Dumpsters &
  Hauling, Recycling / Diversion); `01.12` Closeout & Commissioning (Punch List, O&M Manuals & As-Builts,
  Warranties, Commissioning, Owner Training, Attic Stock); `01.13` Permits, Fees, Bonds & Insurance (Permits:
  Building, Trade, Right-of-Way; Fees: Impact, Utility, Plan Review; Insurance: Builder's Risk, General Liability;
  Bonds: Bid, Payment & Performance); `01.14` Seasonal Conditions (Winter Heat & Protection, Snow Removal,
  Hot-Weather Measures, Hurricane Preparedness). **CSI v2 is v1 plus 35 material nodes elsewhere; its Division 01 is
  identical.** UniFormat `Z10` (`Z1010` Administration: Project Management, Superintendent, Project Engineer,
  Scheduling, Travel & Per Diem; `Z1020` Quality Requirements: Special Inspections, Materials Testing, Survey &
  Layout, Mockups; `Z1030` Temporary Facilities: Field Office, Temporary Utilities, Temporary Toilets, Temporary
  Fencing & Barriers, Construction Aids & Equipment, SWPPP, Traffic Control; `Z1040` Project Closeout: Final Clean,
  Punch List, O&M & As-Builts, Commissioning, Warranties; `Z1050` Permits, Insurance & Bonds; `Z1060` Fee is
  overhead and profit, not GR; `Z90` Allowances & Contingencies). NRM 1 `9` Main Contractor's Preliminaries (`9.1`
  Employer's Requirements: Site Accommodation, Security, Hoarding, Welfare, Insurances; `9.2` Main Contractor's
  Cost Items: Management & Staff, Site Establishment, Temporary Services, Plant & Equipment, Scaffolding, Cleaning,
  Setting Out, Testing & Commissioning, Traffic Management); NRM 2 `1` Preliminaries (`[P]` Management & Staff,
  `[P]` Site Establishment: Offices, Welfare, Stores, `[P]` Temporary Services: Power, Water, Telecoms, `[P]`
  Security, `[P]` Hoarding & Temporary Fencing, `[P]` Scaffolding, `[P]` Plant & Equipment, `[P]` Temporary
  Works, `[P]` Cleaning: Progress, Final, `[P]` Setting Out, `[P]` Testing & Commissioning, `[P]` Traffic
  Management, `[P]` Insurances, Bonds & Fees); CESMM `A` General Items (`A.01` Performance Bond & Insurances,
  `A.02` Engineer's Accommodation & Services, `A.03` Testing, `A.04` Temporary Works, `A.05` Traffic Management,
  `A.06` Method-Related Charges: Site Establishment, Plant, Supervision & Labour, `A.07` Setting Out, `A.08`
  Provisional Sums, `A.09` Prime Cost Items). **Not in any template:** mobilization and demobilization, job photos,
  document reproduction (blueprints), a supervision vehicle; the punch list is `01.12.01`. The proposed nodes are in
  §7.5.
- **Work scopes touching Division 01:** `site.temporary` → `01.05.01` and `field_engineering` → `01.09.01`
  (`classification/work_scopes.py:109,381,395`); default scope mappings ship for CSI only.

### 5. Project type: what it is and who reads it

- `Project.project_type`, a nullable Postgres enum: residential, commercial, public (`project/models.py:165`).
  Read by the crew table (residential, else commercial; `wage_calculator/scope.py:174-177`, `wagecalc/rates.py:
  90-93`), the default wage set and percentile (`rates.py:54-63,649,693`), the bond default on public jobs
  (`estimate/bid.py:89-91`) and the rental sales tax job type (`equipment/service.py:160-175`). Production rates
  read `equipment_scale_applied`, not the type.
- **Do not extend the enum:** `rates.py:54-63` indexes dicts by the three values and raises on any other. Related
  fields already there: `work_type` (building, site_civil, roads, residential, mixed; `project/models.py:176`),
  `trade_scope` (general or specialty; :[P]), `project_role` (gc or sub; :179-181, unused by the app),
  `construction_type` (:166), `gross_sf` (:185, no input in the app).

### 6. Mobilization and supervision already inside direct cost

- **Equipment mob and demob:** a haul per machine (minimum or $/mile × miles, permits, escorts, load and unload;
  demob = one way × a factor; `src/lib/estimate/equipment/mob.ts:1-53`), applied in `machineCost`
  (`equipment/cost.ts:342-378`): a typed quote wins, operated machines carry it in the hourly rate, drives-in
  machines are 0. Held on components (`mob_demob`, `eq_include_mob`, `estimate/models.py:252,316`), shared
  machines (:394) and settings (`mob_distance_mi`, `permit_states`, `demob_factor`). One pool per job for
  excavators, dozers, loaders, backhoes, skid steers, graders and rollers pays one delivery (`equipment/pool.py`).
  Small machines ride with the crew (`cost.ts:177-182`). **No priced line exists for job-level mobilization**
  (trailer set-up, temporary utilities hook-up, crew travel).
- **Foreman and pickup:** a crew row flag `foreman` plus `foreman_premium` (`estimate/schemas.py:223-227`), paid
  the highest craft + 10% or the wage determination's foreman line (`wage_calculator/labor.py:30-32,259-325`);
  earthwork and utility production crews carry [P] to 0.5 of a foreman (`equipment/production.py:595-620`). The
  pickup is a machine in the production tiers (`TRK-PU-8808`, 29 tier rows), kept because "the foreman drives it".
- **Also already priced:** temporary chain link in Site Features (`src/lib/takeoff/earthwork/siteItems.ts:51,
  156-158`, filed under `site.temporary`); construction staking (`field_engineering`).

### 7. Columns, filters and Group by in the package tabs

- Columns (EV:178-218): Item No., Layer, Takeoff Ref., Details Ref., Classification, SCOPE, Sub-scope, Level 4,
  Assembly, Feature, Qty, Unit, Color, Wastage, Qty with Wastage, Multiplier, Total Qty, Unit and Total Man Hours,
  Per Hour Wage, Unit and Total Labor, Equipment, Material, Disposal, Other, Subcontract, Unit and Total Item Cost,
  Created by, Modified by, Comments, plus custom text columns.
- Filters: Subcontractor, Division, Scope, Sheet, Layer, User, Search, Assigned to me, Needs attention. Cost type is
  a Report (`src/features/estimate/reports.ts:8-19`).
- Group by: Classification, Custom Folder, Assembly, Scope, Subcontractor, Sheet, User, Cost components
  (`lines.ts:166-179`, EV:4390-4399). There is no Group by package (the tabs are the packages).

### 8. Exports and print in Estimating

- Excel through `xlsx-js-style` (`src/lib/estimate/workbook.ts`, `buildWorkbook` :430): one sheet per main
  layer or "All layers" or "Cost components", a "Bid Summary" sheet (:504), an "Equipment basis" sheet. No formulas
  across sheets. Cell fills and fonts are supported (needed for the Gantt export's coloured week cells).
- **Estimating has no print.** The only print path is the takeoff's `printSheets.ts:550-575` (`#takeoff-print-root`
  and `window.print()`, CSS at `src/index.css:926-939`). `jspdf` (package.json) is used for the earthwork section
  and report PDFs (`earthwork/geotech/sectionPdf.ts`, `earthwork/report/reportPdf.ts`).

### 9. Importers that could be reused

- **Price lists:** `src/features/material-prices/BatchDialog.tsx` with `src/lib/estimate/batchRows.ts`: paste,
  .csv, .xlsx and .xls; `guessMapping` (:271) by regular expressions per field; a Column → Field mapping table; an
  editable grid as the preview; `rowProblems`; first sheet only, row 1 as the heading. Api
  `materials/routes.py:191` (import setting), `:201` POST /batch (JSON rows, at most [P], add or replace), `:223`
  undo. Reusable helpers `pasteCells` (:82), `numberOf`, `dateOf`, `knownUnit`. Field lists are hard-coded to price
  items, so the mapping table needs a field list parameter.
- **Equipment rates:** `ImportDialog.tsx` with `rateWorkbook.ts` (regular-expression columns, no picker).
- **CSV:** `wage-calculator/csv.ts`. The api has `csv`, `pypdf` and PyMuPDF but no Excel reader: Excel stays in the
  browser.

### 10. The AI apps side (F58) as it stands

- 34 MCP tools (contract 1.8.0, `app/features/agent/contract.json:151`), 9 prompts, write scope on change sets,
  `propose_assembly` and `run_calculate`. Change kinds (`agent/changes.py:81`): sub_items, cost_components,
  apply_assembly, price_pick, price_list_item, classification, crew_production, workspace_crew, assembly new, edit
  and from-item. **No kind for bid items, markups, duration, general requirements or a schedule.** Limits: 500
  changes a set, 20 pending sets. Workflow front matter: `id, version, title, use_when, folder, defaults,
  returns, tools`. The contract gate refuses a removed or renamed tool, a newly required input, a narrowed type, a
  missing title, annotation or description, and any change without a version bump.
- "Use AI apps" is `Capability.USE_AI_APPS` (`agent/access.py:215`, `agent/consent.py:335`); AI apps are on
  `professional` only. The quantity table's MCP rows are in `drives/qt-changes-d1572.py` (`check(id, got, want)`).
- In-app AI: `ai/routes.py:366` /read, `:397` /ask, `ai/schedule.py:123` /schedule (Extract Schedule: a crop plus
  at most [P] characters of text → columns, rows, quantities, confidence; at most 40 columns and 500 rows; the
  review grid is `ExtractScheduleDialog.tsx`). Credits = provider tokens × list price ÷ (retail per credit × (1 −
  margin)), minimum [P] (`ai/meter.py`; group "schedule": output cap [P] tokens, typical [P]). A new tool
  touches `OUTPUT_CAP`, `TYPICAL_OUTPUT`, `TOOL_GROUP`, the `Tool` literal, `ai/usage.py` and `AiTool` in
  `src/features/ai/api.ts:7`; reusing group "schedule" avoids a migration (check constraint `ai/models.py:134`).
  `require_ai` (`core/dependencies.py:318`) refuses Essentials.

### 11. What the app knows about time

- Per labor component: crew rows with decimal counts, `production_rate`, `production_basis`, `crew_day_hours`;
  crew hours and man hours are computed in the browser (`laborFigures`, `src/lib/estimate/components.ts:251-263`),
  and `unit_man_hours` is stored per line. Per item: `EstimateItemSpread.prod_per_day`, `crew_prod_per_day`,
  `hours_per_day`. Equipment: `duration_formula`, `equip_basis`, `eq_hours_*`.
- Hours a day: the equipment library's `hours_per_work_day` (default 8; workspace or project override, `EqOverride`
  `equipment/models.py:38`). Work week: `ProjectWageSet.days_per_week` (default 5, `wage_calculator/models.py:244`),
  else `ProjectWeather.work_days_per_week` (`weather/models.py:48`; the wage set wins). Start date:
  `ProjectWeather.work_start` (:46). Lost weather days per month by start date (D-1347, the weather feature).
- **No job duration, finish date, phase, stage, sequence or schedule model exists.** "WBS" in the app is the
  folders tree (`TakeoffFolder`, `takeoff/models.py:89`) plus the classification. Formula variables
  (`TakeoffVariable`, `takeoff/models.py:561`; `FormulaEnv.vars`, `takeoff/formula.py:43-77`; app
  `src/lib/takeoff/subItems/formula.ts:55`) have no built-in duration, area or sheet count. `sheet_count` is on the
  project detail (`project/routes.py:239`); `gross_sf` is stored but never entered.

### 12. Supervision roles as crafts

- **None.** The 71 reference crafts (`ref_craft`, bucket area `wagecalc`) hold no project manager, superintendent
  or project engineer, and no foreman craft. `WorkspaceCrew` members accept only known craft codes with whole-number
  counts (`wage_calculator/crew_settings.py:260-262`), so "25% of a project manager" does not fit a workspace crew.
- **What works today:** a component crew row with a free-text role, a decimal count, `rate_source = manual` and a
  typed hourly wage. Wages are hourly only; there is no weekly salary field. Saved company rates
  (`UnionAgreement`, "Your pay rates" `OwnRates.tsx`) are per craft. So supervision needs its own rate rows (§3.6).

### 13. Price lists and the equipment library for site office, toilets, power, dumpsters

From the library's release 1 rows (history; check the live release): site office `OFF-8x20` 350, `OFF-10x40` 500,
`OFF-12x60` [P], `OFF-24x60` [P] per 4 weeks, each with [P] delivery and [P] pickup; storage `CONT-STORAGE` [P];
fence `FENCE-CHAIN-LF` [P] per LF; generators `GEN-5_5` to `GEN-3000` (`GEN-25` [P]; several unrated); light
towers `LT-4x1000` [P]; `SITE-RESTROOM` exists **with no rate**; **no dumpster, power pole or distribution panel
class**. The "Site & temporary facilities" category had 29 classes, 17 unrated (`docs/tasks/
equipment_library_improvements.md:98`). Material prices: temporary fence keys only (`temp_chainlink_rental_lf_month`
[P], `_lf_term` [P], in `docs/reference/Materials research/fence_erosion_site_prices_national_2026-09.csv`). Users
add machines through `EqCustomClass` (`equipment/models.py:80`). Settings patterns to follow: bid defaults
(`EstimateBidRates`, one row, workspace default with a null project), field overrides (`EqOverride`, national →
workspace → project), lists with defaults and hidden rows (`WorkspaceCrew`, `WorkspaceCrewHidden`,
`WorkspaceCrewMapOverride`; page `SettingsCrews.tsx`), company percentages (`WorkspaceBurdenProfile`, null = the
reference default). Settings pages register in `src/pages/settings-pages.ts`.

### 14. What a schedule can build on

- **Phases:** none exist (§11). The folders tree and the bid packages are the only groupings a phase could start
  from; §5.4 proposes schedule phases as their own rows that may point at a package or a folder.
- **Stage or sequence data on scopes:** none. `work_scopes.py` maps scope → classification node with no order;
  `src/lib/takeoff/earthwork/trades.ts` names the site trades with no sequence. The stage lists and the
  scope-to-stage maps are new data (§5.3).
- **Chart or timeline component:** none. The app has no chart library (package.json: `@tanstack/react-virtual`,
  `jspdf`, `xlsx-js-style`; no recharts, d3 or visx). Every drawing is hand-written SVG or canvas in the takeoff
  (`FramingLayer.tsx`, `DraftLayer.tsx`, `ActionGlyphs.tsx` and others), styled with tokens.
- **Print and Excel:** the takeoff print root and `window.print()`; `jspdf` for PDFs; `buildWorkbook` for Excel
  (§8). A Gantt printed through the print root prints as vector; a PDF through `jspdf` needs the SVG drawn again
  into the PDF (`jspdf` draws rectangles, lines and text natively, which is all a Gantt needs).

### 15. How to draw the Gantt: our own drawing or a library

**Recommendation: our own SVG** (P-17). Reasons: the axis is in weeks from notice to proceed with dates only when
given (every library below is date-based and would need fake dates), tokens and dark mode by CSS variables, no
wording from any product in code or UI, vector print through the existing print root, and the list beside the bars
is the app's own virtualised table. Size: about 600 to 900 lines of TypeScript (bars, links, critical path, passive
bars, milestones, drag to move or resize, zoom weeks or months); roughly 2.5 builder days inside piece 5's estimate.

Libraries considered (npm package names; they would appear nowhere in code or UI if we draw our own):

| Package | Licence | Size | Print quality | Fit |
|---|---|---|---|---|
| `frappe-gantt` | MIT | about 46 KB minified, 14 KB gzipped, no dependencies (DepScope, version 1.2.2) | SVG, prints as vector; its own CSS to override | Date-based axis; day is the unit; no weeks-from-start mode |
| `gantt-task-react` | MIT (its package.json) | not verified on 2026-12-31 | SVG | React, date-based, fewer features than the first |
| `vis-timeline` | Apache-2.0 OR MIT (dual) | large (standalone build several hundred KB; not measured) | DOM elements, poor print | A timeline, not a CPM Gantt |

Sources: npm and DepScope listings for `frappe-gantt`; the `gantt-task-react` package.json on jsDelivr; the
`vis-timeline` README. Commercial Gantt components were not considered (licence cost and product wording).

---

## PART 2. The plan

## 1. Shape of the build

Three features, one engine rule: **every calculation lives in a pure module under `src/lib/` (data in, data out,
no React, no network), runs in the browser grid and in the Node runner, and the quantity table compares the two.**

| Feature | Pure module (app) | Api package | Where it shows |
|---|---|---|---|
| F59 General requirements | `src/lib/estimate/generalRequirements.ts` (drivers → quantities and components) | `app/features/genreq/` | a "General requirements" group in the package tab, the Duration panel, the check panel, Workspace settings |
| F60 Bid Form | `src/lib/estimate/bidForm.ts` (links and line prices → items, unit prices, totals, tie-out) | `app/features/bidform/` | the Bid Form tab, the Bid item column, the summary |
| F61 Schedule | `src/lib/schedule/{rollup,cpm,calendar}.ts` (lines and rules → activities, links, critical path, the three cases) | `app/features/schedule/` (the roll-up job runs here through the runner) | the Schedule sub-tab |

General requirement lines are **ordinary estimate lines**. That one choice (P-8) is what keeps columns, filters,
groups, exports, markups, change sets, the runner and the Bid Form working without a second path.

## 2. Data model and migrations

Every table is workspace-scoped (`ModelMixin`, `WorkspaceScopedMixin`). Existing projects are untouched: every new
column has a default, every new table starts empty, and a project with no `project_gr_settings` row has general
requirements off. One folded migration per piece (D-851), run on the bench before the code that needs it.

### 2.1 General requirements (piece A1)

| Table or column | Fields | Notes |
|---|---|---|
| `takeoff_item.origin` (new, text, default `drawing`) | `drawing`, `manual`, `general_requirement`, `bid_item` | what made the line; `manual` for today's Insert row from now on (existing rows stay `drawing`) |
| `takeoff_item.sheet_id` (made **nullable**, P-8: only after the founder has read §19) | check `sheet_id IS NOT NULL OR origin <> 'drawing'` | a general requirement or bid-item line belongs to no sheet. The Sheet filter and Group by Sheet show them under "No sheet"; the canvas never draws them (no geometry). §19 lists every reader of an item's sheet and the six api places that must change in the same piece as the migration (`_item_read`, `_sheet_of_item`, `sheet_of`, `announce`, `snapshot.restore`, `item_details_json`) |
| `takeoff_layer.bid_role` (new, text, default `base`) | `base`, `alternate`, `unit_price`, `allowance`, `excluded` | set in the package's existing rename dialog. Drives A4 (which packages share the base bid's duration) and later seeds the Bid Form's sections |
| `takeoff_layer.alternate_kind` (new, text, nullable) | `additive`, `deductive`, `in_lieu` | fix 19. A **deductive** alternate's package holds copies of the base-bid lines it removes with the package `multiplier` −1 (the field exists today, Part 1 §1), so its total is negative and its GR delta is negative weeks; an **in-lieu-of** alternate's package holds the removed lines at −1 and the added lines at +1, so its total is the difference. The Bid Form shows the section as "Deduct" or "In lieu of" with the net amount (§4.4) |
| `project.gross_sf` (exists, never entered) | the building area | fix 19: entered in the Duration panel ("Building area, gross SF") and in the Estimate settings dialog; the quantity drivers (final cleaning, floor protection) read it, and a line that needs it says "needs the building area" until it is typed |
| `workspace_classification.general_requirements` (new, boolean, default false) | set true on the GR roots at seed (`01`, `Z10`, NRM 1 `9`, NRM 2 `1`, CESMM `A`); inherited down the tree; editable per workspace | the A12 marker: a line is a general requirement when its node or an ancestor carries the flag, or when its `origin` is `general_requirement` |
| `gr_line_template` | `key`, `node_id` (the workspace's classification node the line sits on; the line's name is the node's, F22), `driver_kind`, `default_params` JSON, `cost_kind`, `check_line` (one of the seven table lines or `none`, fix 6), `on_for` JSON (the job types and size bands the line is on for by default, §7.5), `off_reason` (the warning shown when a starter is off because direct cost usually holds it), `position`, `is_seed`, `hidden` | the §7.5 list seeded onto the workspace's nodes by code and title, plus the workspace's own lines; no `group` column: the panel groups by the classification. Pattern `WorkspaceCrew` with hidden rows |
| `workspace_gr_rate` | `job_type`, `band_low`, `band_high` (null = open), the seven line percents, `oh_profit_labor_pct`, `oh_profit_material_pct` | the check table; null rows fall back to the built-in release (pattern `WorkspaceBurdenProfile`) |
| `workspace_gr_price` | `key` (staff role or site item), `unit` (`week`, `4_weeks`, `month`, `each`, `per_sheet`, `per_sf`, `per_labor_hour`, `per_haul`), `rate`, `source`, `grade` | the starter prices and staff weekly costs with the workspace's edits |
| `project_gr_settings` | `enabled`, `mode` (`built_up`, `percent_of_cost`), `job_type` (`gc_all_trades`, `site_utilities`, `residential`, `mep_single`, `other_single`; null = suggested), `check_tolerance_pct` (20), `home_layer_id` (the package the base bid's GR lines live in), `oh_profit_suggestion_accepted_at` | one row per project; absent = off |
| `project_duration` | `field_weeks`, `startup_weeks`, `closeout_weeks`, `float_weeks`, `contract_time_weeks` (the owner's, nullable), `source` (`typed`, `schedule`), `schedule_id` (nullable), `weeks_on_site`, `visits` (part of a job, from the schedule), `days_per_week`, `hours_per_day` | one row per project: the base bid's duration. The wage set's `days_per_week` and the library's `hours_per_work_day` are the defaults |
| `layer_duration_delta` | `layer_id` (an alternate), `weeks_added` (may be 0 or negative), `source` | per alternate |
| `gr_line_driver` | `takeoff_item_id` (unique), `template_key`, `driver_kind` (`time`, `one_time`, `percent`, `quantity`, `amount`), `time_scope` (`base` or an alternate layer id), `params` JSON (rate, unit, count, staff rows with role, share and weekly cost, percent and basis, quantity basis and factor, typed amount), `state` (`on`, `off`), `typed_over` (bool), `computed` JSON (the last result: quantity, components, amount), `updated_by` | the line's driver; the line itself holds the priced result |

**Downgrade:** drop the new tables; `takeoff_layer.bid_role`, the node flag and `takeoff_item.origin` drop; lines
with a null `sheet_id` are anchored to their project's first sheet so the NOT NULL can return (they stay manual
lines), and a project with no sheet has them deleted after the downgrade prints their count. A downgrade is never
run on a bench holding founder data without his yes.

### 2.2 Bid Form (piece B)

| Table | Fields | Notes |
|---|---|---|
| `bid_form` | `project_id` (unique), `markups_mode` (`inside`, `bottom`), `qty_rule` (`a`, `b`), `rounding` (`cents`, `dollars`, `none`), `qty_tolerance_pct` (5), `revision` (int), `notes` | one per project |
| `bid_form_section` | `bid_form_id`, `kind` (`base`, `alternate`, `unit_price`, `allowance`, `custom`), `alternate_kind` (`additive`, `deductive`, `in_lieu`, from the package; fix 19), `name`, `position`, `adds_to_total` (false for unit prices and every alternate) | a new form seeds one section per top-level package, named after it, kind from `bid_role` |
| `takeoff_layer.bid_section_id` (new, nullable) | the package's home section | B6: a package's unlinked lines belong to its home section |
| `bid_item` | `section_id`, `number` (text, unique per section, case-insensitive, trimmed), `description`, `unit`, `owner_qty` (nullable on a heading), `is_heading`, `remarks`, `position`, `fixed_amount` (allowances: typed, no spread, no markup), `takes_spread` (default true), `qty_rule_override`, `takeoff_qty_mode` (`auto`, `factor`, `typed`), `conversion_factor`, `typed_takeoff_qty`, `typed_unit_price` (nullable; D6), `pay_item_id` (nullable, one to one with `estimate_pay_item`; fix 8), `source` (`typed`, `import`, `ai`) | `1`, `2A`, `6A.1` are text exactly as printed |
| `bid_line_link` | `takeoff_item_id` (unique), `bid_item_id` (nullable), `counts_in_qty` (bool; true by default for the one top-level candidate in the item's unit, null = "choose the measuring lines" while several candidates wait for the user, fix 1), `disposition` (`linked`, `spread`, `left_out`, null = undecided), `pin_section_id` (nullable; a spread line pinned to one section, fix 7), `reason` (text for left out), `set_by` | a side table, so the [P]-row item table does not widen and an old project has no rows. Sub-items with no row follow their parent and never measure; components follow their host |
| `bid_form_import` | `bid_form_id`, `kind` (`xlsx`, `csv`, `paste`, `pdf`), `mapping` JSON, `rows` JSON, `applied_at`, `diff` JSON (for a revision) | the preview and the addendum diff; kept for undo of the last import |

**Downgrade:** drop the five tables and the column. Nothing else changes.

### 2.3 Schedule (piece H1)

| Table | Fields | Notes |
|---|---|---|
| `project_schedule` | `project_id`, `status` (`current`, `stale`, `computing`), `computed_at`, `runner_build`, `days_per_week`, `hours_per_day`, `start_date` (nullable), `completion_date` (nullable; back-schedules), `float_weeks` (2 to 3, the commitment line), `absorb_pct` (85 to 90), `scope` JSON (the divisions and packages scheduled; H4), `summary` JSON (the three cases and the key durations) | one per project |
| `schedule_phase` | `schedule_id`, `name`, `position`, `overlap_weeks` (default 2), `source_kind` (`all`, `layer`, `folder`), `source_id` | H8: one phase by default; more by package or folder |
| `schedule_activity` | `schedule_id`, `phase_id`, `division_node_id`, `stage_key`, `trade`, `name`, `kind` (`work`, `procurement`, `passive`, `inspection`, `gate`, `milestone`, `closeout`), `duration_days`, `duration_source` (`production`, `hours`, `typed`, `default`, `override`), `typed_days`, `crew_count` (per trade), `es`, `ef`, `ls`, `lf`, `float_days`, `is_critical`, `coverage` JSON (lines, hours, cost covered and not), `position` | the roll-up result |
| `schedule_activity_line` | `activity_id`, `takeoff_item_id`, `days` | "open an activity to see its lines" |
| `schedule_link` | `predecessor_id`, `successor_id`, `type` (`FS`, `SS`), `lag_days` (negative = overlap), `source` (`rule`, `user`) | the network |
| `schedule_driver` | `schedule_id`, `kind` (`owner_calendar`, `long_lead`, `by_others`, `weather`, `other`), `name`, `weeks`, `source` | the longest case (H9) |
| `schedule_override` | `schedule_id`, `target` (activity or link id), `field`, `value`, `set_by` | every typed-over duration, start, lag or crew count, so a recompute keeps them and "Reset" removes one |
| `workspace_stage_rule` | `node_id`, `stage_key`, `follows_stage`, `alongside` (list), `overlap_days`, `lead_time_weeks`, `passive_days`, `inspection_days`, `source` (`release`, `user`) | the H6 rule table seeded per workspace from the release (§5.3) |
| `workspace_stage_list` | `list_key` (`building`, `site`), `stage_key`, `name`, `position`, `default_follows`, `default_overlap_days` | the stage order per list, editable |

**Downgrade:** drop the nine tables. The duration row keeps its last values with `source = typed`.

## 3. General requirements: every calculation

Notation: `W_field`, `W_start`, `W_close`, `W_float` are weeks typed or taken from the schedule; `W = W_field +
W_start + W_close` (float is shown, not priced, unless the user ticks "price the float"). `D = days_per_week` (5),
`H = hours_per_day` (8). `C_direct` = the group's direct cost without general requirements (the base bid's packages
together, or one alternate's package). Money is rounded to the cent where stated; the engine's `asShown` rounding
per cost type stays as it is.

### 3.1 The drivers

| Driver | Quantity of the line | Components written | Example (the founder's test) |
|---|---|---|---|
| **Time** | `W_line` = `W` for the base bid, **`weeks_added` alone** for an alternate's own lines (fix 5: §3.5 was right and this row was wrong), or the typed weeks; unit `WK`. **With no duration typed and no schedule, a time line shows "needs a duration" and prices nothing: never a priced $0** (fix 14) | staff: one labor component, crew rows (role, `count` = share, `hourly_wage` = weekly cost ÷ (D × H), `burdened: true`, fix 4), `production_basis` units per hour = `1 / (D × H)` so one week of quantity = D × H crew hours; site items: one equipment (rental) component, `equip_basis` `wk` or `4 weeks`, `equip_rate` = the price, `duration_formula` = `W_line`, count in `qty_formula` | the founder's **check-figure inputs** ([P], [P] and [P] are test inputs, not starters; fix 16): superintendent [P] ÷ 40 = [P] an hour at count [P]; project manager [P] ÷ 40 = [P] an hour at count [P]; 14 WK × 40 = [P] crew hours; [P] × ([P] × 60 + [P] × 80) = [P] + [P] = **[P]**. Toilets: 2 × [P] per 4 weeks × 14 ÷ 4 = **[P]**. At the starters (§7.2: [P], [P], [P]) the same 14 weeks give [P] + [P] = [P] and toilets [P] |
| **One time** | 1 `LS` | the cost kind the template says: mobilization as `labor` + `other` with `quote_amount`; job sign as `material` + `labor` | **the mobilization line's starter amount, before anyone types (fix 18):** set-up and take-down labor of 2 workers × 2 days in and 2 days out = 64 labor hours at the project's laborer rate, plus the rentals' delivery and return fees that are not on their own lines (site office [P], each container [P]), times the number of visits (1 unless the schedule says more, §5.7); at [P] an hour with one office: [P] + [P] = **[P]**. The table's [P]% × [P] = [P] shows beside it as the check, compared like with like (§3.2) |
| **Percent of cost** | 1 `LS` | `other` with `quote_amount = pct × C_direct`, recomputed in pass 2 (§3.3) | permit [P]% × [P] = [P] |
| **A quantity** | `q` from the basis × factor, in the basis unit (`EA` sheets, `SF` area, `HR` labor hours) | `material` or `subcontract` at a unit rate; blueprints: `sheet_count × sets × rate`; final cleaning: `gross_sf × $/SF`; signage: `hardscape_sf × factor`; drinking water: `labor_hours × $/hour` | [P] sheets × 3 sets × [P] = [P] |
| **A typed amount** | 1 `LS` | `other` with the amount | casualty insurance [P] |

The driver writes the line's `manual_quantity_override` (reason "General requirement: <driver>") and its
components; `computeLineCost` and `applyComponents` price them as any line. The cost kind carries its normal markups
(labor overhead on staff, rental tax on rentals, sales tax on material, none on `other` unless the bid's extra
markups tick it). **Nothing is stored as fake labor hours**: only the staff lines carry hours, and they are
supervision hours (A11).

### 3.2 The check against the table (A7)

For the group (base bid, or the whole job when P-4 says so):

- `band` = the first row of the workspace's table whose `job_type` matches and `band_low ≤ C_direct < band_high`
  (an amount exactly on an edge belongs to the **higher** band, as the reference's check figure assumes; the
  workbook never said).
- `table_total` = `Σ pct_i × C_direct` over the seven calculated lines, each rounded to the cent.
- **Like with like (fix 6).** Every line of the list in §7.5 counts under exactly one of the seven table lines, or
  under "not in the table", by the `check_line` of its template row (a workspace's own line inherits its node's):
  **permit fee** = permits and plan review (01.13.01, 01.13.02.03); **utilities during construction** = temporary
  water, telecom, heat and lighting (01.03.02 to 01.03.05); **portable toilets** = 01.02.03 with hand-wash;
  **temporary power** = 01.03.01; **mobilization / demobilization (temporary control and facilities)** = mobilization
  and demobilization **plus** the field office, storage containers, temporary fence, barriers and temporary controls
  (01.02.01, 01.02.02, 01.05, 01.06, 01.07 and the proposed 01.15), because that is what the workbook's line covers;
  **final cleaning** = 01.11.02 to 01.11.04; **project management and supervision** = every staff line under 01.01.
  Not in the table: testing, first aid, small tools, dumpsters and progressive cleaning, scaffolding and hoisting,
  survey, close-out documents, insurance, bonds, travel, seasonal conditions. `built_total` is shown as **two
  numbers**: the **seven-line subtotal**, compared with `table_total`, and the **grand total** of every GR line, never
  compared, because the table has no line for the rest (the sketch in §6.4).
- Per line and for the seven-line subtotal: `ratio = built / table − 1`; **flag** when `|ratio| > tolerance` (20%
  to start).
- Check figures: general contractor at [P]: permit [P], utilities [P], toilets [P], power
  [P], mobilization [P], cleaning [P], supervision [P], total [P] ([P]%).
  Supervision built [P] vs [P] = **+[P]%, flagged**; toilets [P] vs [P] = **−[P]%, not
  flagged**. Site and utilities at [P]: [P], [P], [P], [P], [P] = [P]. Edge:
  [P] → [P]; [P] → [P]. A [P] alternate at a [P] base bid's band ([P]%):
  [P], not [P] (P-4).
- **The job type** for the row: typed, else suggested from the divisions the estimate holds (H10): every trade
  group with cost (structure, envelope, interiors, services, site) → "general contractor, all trades"; only site
  and utilities divisions → "site and utilities"; only the services divisions → "MEP, fire alarm, communications";
  `project_type` residential → "residential"; else "other single trade". The suggestion is shown and accepted or
  changed.

### 3.3 Where the percent basis comes from: a two-pass engine

`deriveLines` prices lines in one pass today. Percent-of-cost drivers and the check need `C_direct`, so the pure
module adds a second pass: pass 1 prices every line that is not a general requirement (by the A12 marker); pass 2
prices the general requirement lines with `C_direct` per group in hand. No circularity: a general requirement
never feeds `C_direct`. The runner does the same (`src/runner/estimate.ts`), and the quantity table compares.

### 3.4 Fallback (A7): percent of cost

`mode = percent_of_cost` on the project sets every calculated template line's driver to `percent` with the band's
rate; a single line can also be set to "percent of cost" on its own. Switching back restores the drivers the lines
had (kept in `gr_line_driver.params.previous`).

### 3.5 Duration step 1 (A5) and the alternates (A4)

- **Typed:** `W_field`, `W_start`, `W_close`, optional `W_float`, optional `contract_time_weeks`. `W` prices the
  time lines. When `contract_time_weeks` is given and `W + W_float > contract_time_weeks`, the panel flags "Your
  duration (18 weeks) is longer than the contract time (16 weeks)". Nothing else changes (P-2).
- **Alternates:** each alternate package (`bid_role = alternate`) has `weeks_added` (0 by default). Its own GR lines
  (if any) are priced on `weeks_added` alone (§3.1 now says the same; fix 5); the base bid's time lines never
  include an alternate's weeks. A deductive alternate may carry negative weeks; its GR lines then show negative
  amounts, as a deduct should.
- **Where the lines live (A4; P-12 with fix 7):** the base bid's GR lines live in one package, `home_layer_id`, by
  default the first `base` package by position, shown in the panel ("General requirements live in <package> ·
  Move"). An alternate's GR lines live in that alternate's package. With one package, nothing to choose. **Living in
  one package does not make them that package's cost on the Bid Form:** the spread goes over **all base sections by
  cost** (§4.2) unless the user pins a line to one section.
- **The schedule never moves money by itself (fix 3).** When the Duration source is "From the schedule" and the
  baseline changes (a line's hours, a crew, a rule, a gate), the Duration panel shows the change and its money
  effect: "Schedule baseline 14 → 16 weeks: +[P] on 4 time lines [Accept 16] [Keep 14]". The time lines keep
  the accepted weeks until the click; the estimate total, the bid total and the Bid Form never move without it. The
  same line shows on the Schedule tab's summary. An AI change set that proposes the accept is still accepted by a
  person in Review AI work.

### 3.6 Supervision as a crew (A3, A10)

- A supervision crew is staff rows on the labor component: role (free text from the starter list: project manager,
  superintendent, assistant superintendent, project engineer, safety manager, office staff), `share` ([P] = a
  quarter of the time), weekly cost (from `workspace_gr_price` or typed), `rate_source = manual`. The starter
  staffing by job size (§7.1) fills the rows; the user edits any of them. Under F22 each role is its own line on its
  node (01.01.01 Project Manager, 01.01.02 Superintendent, and so on); the check sums them as "supervision".
- **Burden once (fix 4).** The starter weekly costs already include burden (§7.2: wage × 40 × [P]). Today a crew row
  with no `craft_code` takes the fallback burden fraction (`crewBurdenFraction`, app `src/lib/estimate/components.ts:
  212-225`), so a manual-rate staff row **would** be burdened again. The staff rows therefore carry `burdened: true`
  on the crew row (`estimate/schemas.py:200-234` gains the field) and `crewBurdenFraction` returns 0 for such a row
  in both engines; the driver dialog shows "weekly cost includes burden" under the rate. The **overtime premium
  never applies to staff rows:** `overtimePremium` (app `src/lib/estimate/overtime.ts:31`, applied over total labor
  in EV:3842) takes the straight labor of production rows only, and the same flag keeps staff labor out of its base.
  Quantity-table row `gr-burden-once`: a [P] weekly superintendent for 10 weeks prices exactly [P] under a
  40% burden profile with overtime on.
- **Not in the crew:** foremen (in the production crews already), pickups (in the production tiers), operators.
  The panel says so under the crew.
- **The mobilization line** covers job-level set-up: delivering and setting the site office and containers only when
  the user unticks "delivery on each rental line", temporary fence install, job sign install, utility hook-ups,
  crew travel and the demobilization of the same. It never includes machine hauls (equipment mob and demob, pooled
  deliveries, drives-in machines are priced in direct cost). A note on the line lists what direct cost already
  holds (§Part 1.6), and a warning shows when Site Features already prices temporary fence in the same project.

### 3.7 Double counting, hours and existing projects (A10, A11, A13)

- **Hours:** the Total Man Hours column and its footer split "Production hours" and "Supervision hours" (lines with
  the A12 marker). The schedule's roll-up excludes supervision hours.
- **Existing projects:** no `project_gr_settings` row → off: no lines, no panel, nothing changes. "Turn on general
  requirements" in the existing Estimate settings dialog (no toolbar button). New projects get a row with
  `enabled = true` (P-1). When the chosen package already holds lines under a GR-marked node, the panel asks first:
  "This package has 4 general requirement lines already. Add the starter lines beside them, or keep only yours?"
- **Resetting:** each line's driver has "Reset to starter" (the template's defaults and the workspace's rates);
  each state (calculated, typed over, off) is visible (§6.1).

### 3.8 Overhead and profit suggestion (A14, optional)

From `workspace_gr_rate.oh_profit_*` by the whole job's band: "The table suggests overhead and profit: labor [P]%,
material [P]% for a job this size. Apply to this bid?" in the existing Bid dialog. Accepting writes the bid rates.
About 4 builder hours. Recommended for a later piece (P-22).

## 4. Bid Form: every calculation, in order

All amounts are computed from the engine's line costs at takeoff quantities. `S` is a section; `I` an item;
`L` a line. Rounding is half away from zero (what Excel's ROUND does and what estimators expect).

### 4.1 Allocation of the bid's markups to lines (the "inside" switch, C1)

`computeBid` gives the bid's markups as totals, each rounded to the cent. To put them inside each price, each
markup layer is spread over the lines in proportion to the base it is computed on, with `spreadCents` (largest
remainder), so the cents add exactly:

1. sales tax → lines by material cost; rental tax → by rental cost;
2. overhead → by direct cost (or by the cost types its ticks name); extra markups → by their ticked cost types;
3. profit → by the subtotal so far per line; pay items stay their own lines;
4. bond → by the subtotal before bond per line.

`price_inside(L)` = cost(L) + its shares. `Σ price_inside(L)` over every line = the bid total, to the cent (C4).
With the founder's sample (all labor, overhead and profit [P]%, bond [P]%): [P] → [P].

### 4.2 Item prices (B4 to B8, C2)

- `lines(I)` = lines linked to `I` (a sub-item with no link follows its parent; components follow their host).
- `item_cost(I)` = Σ cost(L); `item_price(I)` = Σ price_inside(L) under `inside`, Σ cost(L) under `bottom`.
- **Spread (C2, fix 7):** the base bid's spread pool = Σ over unlinked lines with `disposition = spread` in **every
  base package** (general requirement lines by default, any other line the user sets). It is spread over the items
  with `takes_spread` of **all base sections together**, in proportion to `item_price(I)`, by `spreadCents`, so a
  job with several base packages (building and site, or phases) shares its general requirements by cost, not by
  which package holds them. A line can be **pinned** to one section (`bid_line_link.pin_section_id`) and then
  spreads inside that section only; an alternate's own unlinked lines spread inside that alternate's section. An
  item with no cost gets nothing and is flagged (B7). Fixed items never take spread (B8). `item_total_price(I)` =
  `item_price(I)` + its share.
- **Pay items (fix 8):** today's pay items (`estimate_pay_item`: owner quantity × owner unit price, added after
  profit and before bond, D-1331) are **bid items already**. On the Bid Form each pay item is an item in the section
  of its kind (base by default; `bid_item.pay_item_id` links them one to one), with `typed_unit_price` = the owner's
  price, `owner_qty` = its quantity, no lines and no spread; the dewatering `link_role` keeps working. In the tie-out
  they are their own line, "of which pay items (owner's prices)", inside "on the bid form at takeoff quantities",
  and the bond is computed on items plus pay items as `computeBid` does today. A pay item deleted on the Bid Form is
  deleted in the estimate, with the same confirmation.
- Sample: Mobilization [P] (with markups) spread over six items: factor [P] ÷ [P] = [P];
  item 1: [P] → [P]; item 4: [P] → [P] (before unit pricing).
- **Left out (B6):** `disposition = left_out` lines are summed per section as "Left out of this bid" with their
  reasons. Undecided lines block "finished".

### 4.3 Takeoff quantity (D2)

`takeoff_qty(I)` = Σ `effective_quantity` before wastage of the item's **measuring lines**, × `conversion_factor`
when set, or `typed_takeoff_qty`. `LS` → 1. The measuring lines (fix 1): **a parent line counts and its sub-items
never do** (a sidewalk's prep and cure sub-items in SF are not more sidewalk); among the item's top-level lines,
those whose unit equals the item's unit are candidates. **One candidate:** it measures, `counts_in_qty` true by
default. **Two or more candidates:** nothing is summed; the item is flagged "choose the measuring lines" and the
form is not finished until the user ticks which lines measure (one, several or all): three [P] SF lines for the
sidewalk, its prep and its cure must never become [P] SF. **No candidate:** unit mismatch, flagged (D4). A
confirmed choice is kept in `bid_line_link.counts_in_qty` and survives a revised import.

### 4.4 Unit price, total and rules (D3, D5, D6)

- rule **(a)** "price per unit from my takeoff" (default, P-5): `unit_raw = item_total_price ÷ takeoff_qty`;
- rule **(b)** "keep my total": `unit_raw = item_total_price ÷ owner_qty`;
- `unit = round(unit_raw, rounding)` (cents by default; whole dollars; none); a `typed_unit_price` replaces it and
  is marked "typed price", with "Reset to calculated";
- `total(I) = owner_qty × unit`; a heading has none; a fixed item's total is its amount;
- `section_items_total(S)` = Σ total(I); under `bottom`, the section adds its bottom lines (4.5);
- **difference** (D1, D4): `qty_diff = owner_qty − takeoff_qty`; `money_diff = qty_diff × unit`; flagged when
  `|qty_diff| > tolerance × takeoff_qty` (5% to start).
- **Deductive and in-lieu-of alternates (fix 19):** a deductive alternate's section is labelled "Deduct"; its items'
  unit prices show positive and the section total negative (the package's lines carry multiplier −1, §2.1); the
  owner's copy writes it the way the owner's sheet shows it, usually "(deduct) [P]". An in-lieu-of section
  shows its net ("In lieu of: +[P]" or "−[P]"), with the removed and the added lines visible when an item
  is opened. Neither adds to the base bid total; both are their own sections in the tie-out.

**Two bonds (fix 2).** The workbook's bond is [P]% × the subtotal ([P] on [P] → [P]). The app's
`computeBid` grosses the bond up: bond = subtotal ÷ (1 − [P]%) − subtotal = [P] → **[P]** (D-933, app
`src/lib/estimate/bidSummary.ts:244-248`). The Bid Form uses the app's bond, and the quantity table can only
reproduce the app's figures, so §17's rows carry the app's column below; the reference's figures stay as the
workbook's column. Both columns were computed by the same script (largest-remainder spread per markup layer,
overhead and profit by cost, bond by line subtotal), and the difference is the [P] of bond:

| Check (the sample's six linked items, markups inside, cents) | Workbook bond ([P]% × subtotal) | App bond (gross-up) |
|---|---|---|
| Bid total at takeoff quantities | [P] | [P] |
| Mobilization with markups; the linked items at takeoff | [P]; [P] | [P]; [P] |
| Rule (a), Mobilization spread: owner's total | **[P]** (qty diff [P], rounding [P]) | **[P]** (qty diff [P], rounding [P]) |
| Rule (a) unit prices: 1; 2A, 2B, 3, 5; 4 | [P]; [P] each; [P] | [P]; [P], [P], [P], [P]; [P] |
| Rule (b): owner's total; 2B, 4, 5 | **[P]** (rounding [P]); [P], [P], [P] | **[P]** (rounding [P]); [P], [P], [P] |
| Mobilization as its own lump-sum item: owner's total | [P] (diff [P], rounding 23.70; the item [P]) | [P] (diff [P], rounding [P]; the item [P]) |
| Mobilization left out: takeoff; left out; owner's | [P]; [P]; [P] | [P]; [P]; [P] |
| Bottom lines, owner's: items + overhead and profit + bond | [P] + [P] + [P] = [P] | [P] + [P] + [P] = **[P]** |
| Bottom lines, takeoff | [P] + [P] + [P] = [P] | [P] + [P] + [P] = [P] |

### 4.5 Bottom lines (C5)

Under `bottom`, each section shows the bid's markups as dollar lines after its items: tax, overhead and profit (and
each extra markup), bond, **each = its dollars at takeoff quantities × (section items total at owner's quantities ÷
section items total at takeoff quantities)**, rounded to the cent; bond is recomputed on items plus the lines above
it. Check (workbook bond): items [P] + overhead and profit [P] + bond [P] = **[P]**; at
takeoff quantities [P] + [P] + [P] = [P]. With the app's bond: [P] and [P];
[P] and [P] (the table in §4.4).

### 4.6 The tie-out (D7) and the summary (D8)

```
Estimate total (the bid total, the app's bond)         [P]
  − left out of this bid (with reasons)                       [P]
  = on the bid form at takeoff quantities               [P]
      of which pay items (owner's prices)                     [P]
  + quantity differences (owner's minus takeoff)        +[P]
  + rounding of unit prices                                +[P]
  + typed prices (typed minus calculated)                     [P]
  = Bid form total                                      [P]
```

(With the workbook's bond the lines read [P], +[P], +[P] and [P]; §4.4.)

Sections that add to the total are summed; a unit-price section adds nothing. `BidSummaryPanel` and
`EstimateSidebar` show two lines: "Estimate total" (today's) and "Bid form total (owner's quantities)", the second
opening the tie-out. An unfinished form (undecided lines, items with no cost, unit mismatch) shows "Not finished:
3 lines ([P]) need a choice" in both places.

### 4.7 What the six options become (C3, help text)

"The old form's option 1 or 2 is this form with every general requirement line linked to a bid item; 3 or 4 with
none linked (all spread); 5 or 6 with some linked. Odd numbers are markups inside each price; even numbers are
markups as bottom lines." Options 4 and 6 are read as general requirements inside the items (P-6).

## 5. The Schedule tab: the model in plain words

### 5.1 What an activity is (H3, H4)

An activity is **one division, one stage, one trade, in one phase** (fix 10): "26 Electrical: rough-in
(Electrical)", "03 Concrete: structure (Concrete)", "31 Earthwork: earthwork (Sitework)". Its lines are the phase's
lines whose scope (level 2) maps to that stage through the rule table (§5.3), split by the trade the node carries
(the template's trade tag, today's `trade` column); two trades in one division and stage are **two activities that
run in parallel** (a plumbing and a fire-protection rough-in both under Division 22 are two crews, not one). Under
the division the tab lists the activity's scopes with their days. The user picks which divisions and packages to
schedule (H4); work the estimate does not hold is added as a **by-others gate** with typed weeks ("Drywall
complete, by others: 6 weeks") or left out.

**General requirement lines (fix 9).** Staff lines and every time-driven line (toilets, office, power, dumpsters,
cleaning by the week) are **never activities**: their duration comes from the schedule, not the other way round. A
general requirement line **is** an activity only when its scope has a stage in the rule table and it is field work
with hours: temporary fencing and barriers (01.05, stage "mobilize and protect"), temporary controls and erosion
control (01.06, "mobilize and protect" then "site preparation"), traffic control (01.07, alongside the stage it
protects), survey and layout (01.09, "site preparation" and "structure"), punch list and close-out (01.12, "punch"
and "close-out"), and the proposed mobilization node (01.15, "mobilize and protect"). Appendix A and B carry these
rows; a 01 node with no row is unscheduled and not counted in coverage.

### 5.2 Durations (H5)

For a line with a labor component: `days = quantity ÷ production_per_day` when the component or the item spread
has production (`production_rate` × H for units per hour; `crew_prod_per_day`), else `days = labor_hours ÷
crew_size ÷ H`, where `crew_size` = Σ `count` of the component's crew rows, else the default crew mapped for the
scope (`WorkspaceCrew`), else 1 with the flag "crew assumed 1". A line with hours but no crew and no production
uses that rule; a line with no hours gets typed days or is left out. **Coverage** = direct cost of lines with a
duration ÷ direct cost scheduled, shown as "based on 62% of direct cost". Activity days with `n` crews =
max(longest single line's days, Σ line days ÷ `n`). Every duration carries its source (production, hours, typed,
default, override) and can be typed over, marked and reset.

**Crews per activity (C20, proposed; P-19 stays open until the founder reads this and §20).** One crew per trade
makes the duration linear in the job's size: [P] labor hours of electrical rough-in at a crew of 4 is [P]
working days, which no electrical contractor would staff that way. Proposed sizing rule, applied in this order,
every result shown and typed over per activity:

1. **Cap on any one activity:** `crews = max(1, ceil(Σ line days ÷ 30))`, so no activity runs more than 30 working
   days (6 weeks) on one crew; the crews split the activity's lines (or one long line's quantity) between them.
2. **Fit the target:** when a target duration exists, the **critical** activities add crews, the one with the most
   days first, until the field duration fits the target or every critical activity is at its cap. The target is the
   **contract time** less start-up and close-out when it is typed, else the **typical field duration for the job's
   size** (by direct cost, for building and site jobs; the draft's weeks are kept with section 7; grade D, read off the Census Bureau's construction-spending
   duration series and rounded), editable in Workspace settings › Schedule rules.
3. **Cap per activity:** 4 crews unless the user types more; the tab says "4 crews (cap): type more" on an activity
   that wanted more.

The tab shows the crews of every activity and the **peak headcount by week** (Σ crew size × crews over the
activities active that week, a small bar row under the Gantt), which also sizes the toilets (1 per 20, §7.3) and the
drinking water. The founder's example: [P] h at a crew of 4 → [P] days → rule 1 wants 9 crews → the cap gives 4 →
62.5 days, 12.5 weeks, headcount 16. The trial (§20) shows the rule on real lines: the site job's earthwork
activity goes from 78 days on one crew to 26 on three, and the field duration from 20 weeks to 9; the small
building (7 field weeks, no activity over 30 days) adds no crew.

### 5.3 Sequence from the rule table (H6)

Each scope row gives: **stage**, **follows** (a stage), **alongside** (stages it may run with), **overlap** (the
default negative lag in working days when it follows), and for procurement the **lead time** in weeks, plus
**passive** and **inspection** days. Activities in the same stage run in parallel; an activity follows the last
activity of the stage it follows with the row's overlap; a user link or lag replaces the rule. The draft for our
CSI template is Appendix A (building list) and Appendix B (site list); it states for every one of the 227 scopes
where it goes.

**Through the classification, not codes:** at a workspace's first Schedule open, the release rows are matched
into the workspace's own tree by code and title (the `work_scopes.py` pattern) and stored as
`workspace_stage_rule` rows keyed by **node id**. From then on the node can be renamed; a node with no row inherits
its parent's; a node with none up the tree reads "No stage: set one" and its lines are unscheduled (counted in
coverage). Workspace settings › Schedule rules edits the rows. **Other systems:** one rule table per template, by the same pattern; the drafts are kept with
appendix A.

**Default lags (P-19, open):** the first plan had a stage that follows overlap by a fixed −5 working days. **The
founder's point stands: 5 days is near end-to-end on a large job** (8% of a 60-day predecessor) and too much on a
small one. **Proposed (C21):** `overlap = −clamp(round([P] × predecessor's days), 5, 15)` working days: a quarter
of the predecessor's duration, at least the rule's 5 days, at most 3 weeks; a rule of 0 stays 0 (rough-in →
drywall after the inspection gate, trim after paint). Why a quarter: the following trade can start in the area the
first quarter of the predecessor has released (framing on the first slab pour, drywall hanging behind the first
rough-in inspection), and more than that puts two full crews in one area. **The lag applied = overlap + the
predecessor's passive days** (a 7-day cure before loading a slab is never overlapped away). When the stage an
activity follows has no activity on this job, it follows the **nearest earlier stage** in the list that has one
(both trial projects needed this: a site job has no "structure"). Procurement is a lead time before its install
stage; phases overlap 2 weeks (§5.4); start-up 1 week, close-out 3 weeks. On the founder's worked example (§5.8) a
50-day structure gives an overlap of 13 days instead of 5: framing ends on day 62, 13 weeks instead of 14; both
figures are quantity-table rows until P-19 is answered.

### 5.4 Phases (H8)

One phase by default (the whole scheduled scope). The user adds phases from a package or a custom folder or by
name, and assigns lines by package, folder or filter; each phase repeats the stage sequence; **phase `n + 1`
starts 2 weeks (10 working days) before phase `n`'s last field activity finishes** (fix 11: an FS link from the end
of phase `n` with lag −10; the first plan's "2 weeks after the first stage starts" was wrong and is withdrawn), so
two 14-week phases take 26 weeks, not 16 or 28. An **alternate** package is its own group of activities, shown with "+3 weeks" or "−1 week": the
difference between the critical path with and without it; that value fills `layer_duration_delta` (H10).

### 5.5 Time with no crew hours (H7)

| Kind | Where it comes from | Default (to approve) |
|---|---|---|
| Procurement | per scope `lead_time_weeks` (Appendix A column); a bar "Procure: <scope>" from notice to proceed through submittal review (2 weeks) and approval to the lead time, gating the install activity. **Coarse by design (fix 13):** the lead time is by scope, so any line under 26.05 Service & Distribution carries 26 weeks whether it is a switchgear line or a panelboard; every procurement bar is **removed in one click** (right-click › Remove procurement, or the × on the bar) and the removal is kept as an override; when a procurement bar is on the critical path the summary **says so by name**: "Driven by procurement: 26.05 switchgear (26 weeks)". In the trial (§20) procurement drove the small building's critical path | the draft's lead times are kept with appendix A |
| Cure | passive bar under the structure activity; `passive_days` | 7 days before loading slabs, 3 days before stripping forms |
| Inspections | `inspection_days` after rough-in and before cover | 2 days |
| By others | a milestone gate with typed weeks (H4) | none |
| Commissioning | an activity after MEP trim, days from lines in 23.10, 25, 28.02 or a default | 5 days |
| Close-out | a `closeout` activity after punch | 15 working days (3 weeks) |

### 5.6 The network, the critical path and the three cases (H6, H9)

Standard forward and backward passes over activities and links (FS and SS with lags) in working days from notice
to proceed; float = `ls − es`; critical = float 0; the chain is named ("03 Concrete: structure → 06 Wood: framing
→ 09 Finishes: drywall → … → Close-out"). Working days → weeks: `ceil(days ÷ D)`, plus the allowance for weather
and holidays (§5.7). Calendar dates only with `start_date` (forward) or `completion_date` (backward, the same
passes from the end). The three cases:

- **Baseline:** the traceable network as computed, with the user's overrides.
- **Shortest:** the baseline with passive and inspection waits at their minimums, submittal review at 1 week, no
  weather or holiday allowance, by-others gates on their promised dates, **overlaps at their largest** (the C21
  cap of 15 days, or the typed maximum) **and lead times at the low end of their range** (each lead-time row
  carries low, typical and high weeks; the baseline uses typical) (fix 12).
- **Longest:** baseline + `absorb × Σ drivers`, `absorb` [P] by default (the founder's [P]% to [P]%); drivers are
  named rows with weeks: owner calendar limits, long-lead slip (default 2 weeks on the longest procurement chain),
  by-others gates missed (1 week per gate), weather (the allowance's 90th-percentile year minus its mean, or 1
  week), other typed.

The firm's summary: the schedule components in build order with shortest, baseline and longest; then notice to
proceed → substantial completion, → final completion (after close-out), and the field duration (first to last
field activity). **The commitment line (fix 15) = baseline NTP → substantial completion + `float_weeks` (2 to 3)**,
the same quantity §6.13 prints; the field duration is never the commitment. When procurement drives the critical
path the summary names it (§5.5).

### 5.7 Weeks on site, visits, weather (H10, A6f)

- **Weather and holidays:** with a start date, lost days per month from the project's weather table (D-1347) over
  the field months, else a flat 1 lost day per 4 field weeks, plus US federal holidays that fall in the window
  (about 1 per 5 weeks). Shown as its own row, never hidden in a bar.
- **Part of a job:** `weeks_on_site` = the number of weeks in which any own activity (not a gate, not procurement)
  is active; `visits` = the number of runs of consecutive on-site weeks separated by at least one full week off.
  The general requirements' time lines take `weeks_on_site`; the mobilization one-time line takes `visits` as its
  count. Check: rough-in 15 days (weeks 1 to 3), a 6-week by-others gate (weeks 4 to 9), trim 10 days (weeks 10 to
  11): elapsed 11 weeks, on site 5 weeks, 2 visits.

### 5.8 Worked example, end to end (the founder's test inputs)

Lines: 1 (960 labor hours, crew 4 → 30 days) and 2 (320 hours, crew 2 → 20 days) in trade A, scope 03.01 Building
Concrete (stage: structure); line 3 ([P] hours, crew 5 → 25 days) in trade B, scope 06.01 Rough Carpentry
(stage: framing, follows structure, overlap −5). One phase, 5-day week, 8-hour day, crews per trade 1.

1. Activities: "03 Concrete: structure" = 30 + 20 = 50 days (one crew, lines in sequence); "06 Wood: framing" = 25
   days.
2. Rule: framing follows structure, lag −5 → starts day 45, ends day 70. Critical path: line 1 → line 2 → line 3,
   70 working days = **14 weeks** (the check's second case). Both trades in one stage would be 50 days = 10 weeks,
   critical path lines 1 and 2 (the first case); framing with no overlap, 75 days = 15 weeks (the third).
3. General requirements at the founder's **check-figure inputs** ([P], [P], [P]): field 14 + start-up 1 +
   close-out 3 = **18 weeks**; superintendent [P]% × [P] × 18 = [P]; project manager [P]% × [P] × 18 =
   [P]; supervision **[P]**; two toilets 2 × [P] × 18 ÷ 4 = [P]. At the **starters** (§7.2: [P],
   [P], [P]): [P] + [P] = [P]; toilets [P].
4. Check against the table at [P] of direct cost: supervision [P] vs [P] = +[P]%, flagged (at
   the starters +[P]%).
5. Longest: drivers weather 1 week (no start date), long-lead slip 2 weeks, no gates → 14 + [P] × 3 = 16.6 →
   **17 field weeks**; shortest 14 (nothing passive in the example; under C21 the overlap would be 13 days and the
   baseline 13 weeks, §5.3). NTP → substantial completion = start-up 1 + field 14 = 15 weeks; → final = 18.
   **Commitment (fix 15): 15 + 2 weeks float = 17 weeks**, never the field duration.
6. Parallel rule check: three rough-in activities of 15, 20 and 10 days in one stage = 20 days (the longest);
   one after another = 45.

**What it cannot see:** crew availability across jobs, a subcontractor's own sequence, access and laydown limits,
permits and utility company dates not typed as gates, overtime or shift work, learning curves, and any line with
no hours (coverage says how much).

## 6. Screens (text sketches)

No new toolbar button anywhere. General requirement settings sit in the existing Estimate settings dialog and on
the panel; the Bid Form and Schedule are tabs.

### 6.1 The general requirements group in the package tab

```
▼ 01 General Requirements (base bid · 18 weeks: 14 field + 1 start-up + 3 close-out)   Duration ▸  Check ▸  Settings ▸
  Item  Line                                   Driver                    Qty  Unit  Labor      Equipment  Other     Total      State
  ▼ 01.01 Project Management & Supervision
  G1    Project Manager                        Time · share [P]         18   WK    [P]                       [P]  calculated
  G2    Superintendent                         Time · share [P]         18   WK    [P]                       [P]  calculated
  ▼ 01.02 Temporary Facilities
  G3    Field Office (8×20)                    Time · [P]/4 wk        18   WK               [P]              [P]  calculated
  G4    Temporary Toilets (2)                  Time · [P]/4 wk        18   WK               [P]              [P]  calculated
  G5    Printing & Reproduction                Qty · [P] sheets × 3 × [P]     EA                           [P]  [P]  calculated
  ▼ 01.04 Construction Aids & Equipment
  G6    Supervision Vehicles & Fuel            off                                                                              off · Reset
  ▼ 01.11 Cleaning & Waste
  G7    Final Clean                            Qty · [P] SF × [P]         SF                             [P]  [P]  calculated
  ▼ 01.13 Permits, Fees, Bonds & Insurance
  G8    Permits                                Percent · [P]%           1    LS                             [P]  [P]  calculated
  ▼ 01.15 Mobilization & Demobilization (proposed node)
  G9    Mobilization & Demobilization          One time · 1 visit        1    LS    [P]              [P]  [P]  starter · Reset
  …     (about 50 starter lines on their nodes; off ones under "Show 28 more")         Supervision hours [P] · Production hours [P]
```

The group is the classification's own Division 01 tree (F22): a line sits on its node and takes its name; the
panel groups as the tree does, and a workspace on UniFormat, NRM or CESMM sees its own GR section (§7.5). A
right-click on a line: Change driver, Type an amount, Turn off, Reset to starter, Move to package.

### 6.2 The driver dialog (one line)

```
Supervision staff (01.01)                                           Driver: ● Time  ○ One time  ○ Percent  ○ Quantity  ○ Amount
Weeks: 18 (from the duration: 14 field + 1 + 3)   Scope: ● Base bid  ○ Alternate 1 (+3 weeks)
Staff              Share   Weekly cost   Source                                          Weeks   Cost
Superintendent     [P]    [P]      Starter: BLS OEWS 2025 p75 × [P] burden          18   [P]
Project manager    [P]    [P]      Starter: BLS OEWS 2025 median × [P] burden       18   [P]
Project engineer   [P]    [P]      Starter                                           18        [P]
+ Add a role                                                                                    [P]
Weekly costs include burden: no burden is added again and the overtime premium never applies to staff.
Not in this crew: foremen and pickups are in the production crews already.
Check: the table gives [P] for a [P] general contractor job (+[P]%) ⚠
[Reset to starter]                                                              [Cancel] [Save]
```

The dialog edits the staff rows of every 01.01 line at once (each role is its own line on its node, F22); opened
from one role's line it scrolls to that row.

### 6.3 The Duration panel (step 1; step 2 adds the "From the schedule" source)

```
Duration of the base bid                      Source: ● Typed   ○ From the schedule (baseline 14 weeks · open Schedule)
Field weeks   14     Start-up   1     Close-out   3     Float   2 (shown, not priced)     Total priced: 18 weeks
Contract time (owner)   16 weeks   ⚠ Your duration with float (20) is longer than the contract time (16).
Building area (gross SF)   [P]     Work week 5 days · 8 hours a day (from the rate set and the equipment library)
Alternates:  Alternate 1  +3 weeks    Alternate 2  0 weeks    Deduct 1  −1 week    In lieu of 1  0 weeks
Part of a job: weeks on site 5 · visits 2 (from the schedule)                                   [Recalculate] [Save]
```

With no duration typed and no schedule the panel reads "Field weeks: needs a duration" and every time line shows
"needs a duration" in its Total column, priced at nothing (fix 14). With the source "From the schedule", a changed
baseline shows under the fields until the user acts (fix 3): "Schedule baseline 14 → 16 weeks: +[P] on 4 time
lines [Accept 16] [Keep 14]".

### 6.4 The check against the table

```
Check against the percent table   Job type: General contractor, all trades (suggested from 9 divisions) ▾   Band: [band]
Direct cost without general requirements: [P] (base bid)          Tolerance ± [P]%     14 weeks (check-figure inputs)
Table line (what counts under it)                          Built up      Table       Diff
Permit fee (permits, plan review)                           [P]    [P]      [P]%
Utilities during construction (water, telecom, heat, light) [P]    [P]      [P]%
Portable toilets (toilets, hand-wash)                       [P]    [P]     −[P]%
Temporary power                                             [P]    [P]      [P]%
Mobilization / demob. (+ field office, storage, fence,      [P]   [P]    −[P]% ⚠   mobilization [P] + field office [P]
  barriers, temporary controls)
Final cleaning (final, windows, pressure wash)              [P]    [P]    +[P]% ⚠
Project management and supervision (all 01.01 staff)       [P]   [P]    +[P]% ⚠
Seven-line subtotal                                        [P]   [P]    +[P]%
Not in the table (printing, dumpsters, daily clean, sign…)  [P]         —         —
Grand total, general requirements                          [P]         —         —      [Price this project by percent instead]  [Edit the table]
```

Like with like (fix 6): each built line counts under one table line by its template's `check_line`; the subtotal of
the seven is the only total compared; the grand total is shown but never compared, because the table has no row
for the rest.

### 6.5 The Bid Form tab, empty

```
[ Bid Form ] [ Base Bid ] [ Alternate 1 ] [ Alternate 2 ]
Bid Form · not started
Sections made from your packages: Base Bid (base), Alternate 1 (alternate), Alternate 2 (alternate).
[Import the owner's form]  [Build from my estimate]  [Add a bid item]       Markups: ● inside each price  ○ bottom lines
```

### 6.6 Filled

```
Bid Form · Not finished: 3 lines ([P]) need a choice · Bid form total [P] · Estimate total [P] · Tie-out ▸
Markups ● inside ○ bottom   Quantities ● price per unit from my takeoff ○ keep my total   Rounding: cents ▾   Tolerance 5%
── Base Bid ─────────────────────────────────────────────────────────────────────────────────── Section total [P]
No.   Description                      Unit  Owner qty   Takeoff qty   Diff        Unit price   Total         Lines  Flags
1     Mobilization                     LS    1           1             0           [P]    [P]     1
2A    Second item                      SF    1           1             0           [P]         [P]          1
2B    Third item                       SF    [P]       [P]      +[P] ⚠   [P]         [P]      1      qty +[P]%
3     Fourth item                      SF    [P]      [P]        0           [P]         [P]     1
4     Fifth item                       SF    [P]      [P]        +[P] ⚠      [P]        [P]    1      qty +[P]%
5     Sixth item                       SF    [P]       [P]      +[P]       [P]         [P]      1
6     Casework                         LS    1           —             —           —            [P]          0      ⚠ no cost
   Spread into this section: Mobilization / demobilization [P] (general requirement, not linked)
── Items on the plans but not on the bid form (custom) ───────────────────────────────────── Section total [P]
── Alternate 1 ─────────────────────────────────────────────────────────────────────────────── Section total [P]
── Unit prices (adds nothing to the total) ──────────────────────────────────────────────────
── Allowances ──────────────────────────────────────────────────────────────────────────────── Section total [P]
[+ Section] [+ Bid item] [Import] [Suggest links] [Not on the bid form (3)] [Export ▾ owner's copy · working copy]
```

### 6.7 An item opened

```
Bid item 4 · Fifth item · SF · owner [P] · Base Bid                                   [Edit] [Delete]
Lines (1)                              Package    Qty      Unit  Cost         With markups   Counts in qty
Fifth item                             Base Bid   [P]   SF    [P]   [P]     ☑
Spread share (Mobilization)                                                    [P]
Item price [P] · takeoff qty [P] → unit [P] → [P] (cents) · total [P] × [P] = [P]
Rule for this item: ● form default (price per unit from my takeoff) ○ keep my total     Typed unit price: [      ]
Takeoff qty: ● from the lines that count  ○ × factor [   ]  ○ typed [      ]           ☐ this item takes no spread
[+ Add lines from a package] [+ Add a cost line (not on the plans)] [Type a unit price]
```

### 6.8 "Not on the bid form"

```
Lines with no bid item · 3 lines · [P] at cost ([P] with markups)
Line                           Package   Section (home)   Cost      Choice
Temporary fence [P] LF         Base Bid  Base Bid         [P]    ● Link to … ▾  ○ Spread over the section  ○ Leave out: reason [        ]
Dumpster hauls (4)             Base Bid  Base Bid         [P]    ○ Link  ● Spread  ○ Leave out
Survey stakes                  Alt 1     Alternate 1      [P]    ○ Link  ○ Spread  ● Leave out: "by owner per addendum 2"
General requirement lines are spread by default (6 lines, [P]). [Apply]  Filter the grid: "No bid item"
```

### 6.9 The tie-out

```
Tie-out                                              Base Bid     Alternate 1   Allowances   Total
Estimate total (bid total)                           [P]   [P]     [P]    [P]
− left out of this bid                                    [P]       [P]          [P]        [P]
= on the form at takeoff quantities                  [P]   [P]     [P]    [P]
+ quantity differences                                [P]       [P]          [P]     [P]
+ rounding of unit prices                                [P]       [P]          [P]        [P]
+ typed prices                                             [P]       [P]          [P]          [P]
= Bid form total                                     [P]   [P]     [P]    [P]
Unit-price section: 3 items priced, adds nothing.
```

### 6.10 Import preview (E1)

```
Import the owner's bid form · Sheet: "Bid Form" ▾ · First row with items: 12 ▾ · 41 rows found
Column   Heading in file      Field                     Sample
A        ITEM                 Bid item number ▾         1, 2A, 2B, 3
B        DESCRIPTION          Description ▾             Mobilization
C        UNIT                 Unit ▾                    LS
D        EST. QTY             Owner's quantity ▾        1
E        UNIT PRICE           (skip) ▾
F        —                    Remarks ▾
Sections found: "BASE BID" (row 11), "ALTERNATE NO. 1" (row 31), "UNIT PRICES" (row 40) · Heading rows: 6 (no unit, no qty) · Sub-numbers: 6A.1, 6A.2 under 6A
Preview (edit cells, then Confirm)  …grid…            ⚠ Row 27: quantity "TBD" is not a number
[Back] [Confirm 41 items into 3 sections]
```

### 6.11 Workspace settings › General requirements and Schedule rules

```
General requirements   Starter lines (about 50) · your lines (2) · hidden (4)   Staff rates   Site prices   Percent table   Staffing by job size
Staff rates          Weekly cost   Source                                       Grade
Superintendent       [P]      Starter: BLS OEWS 2025 p75 × [P] burden     A wage, B burden   [edit]
Project manager      [P]      Starter: BLS OEWS 2025 median × [P] burden  A wage, B burden   [edit]
…
Percent table        Job type ▾ General contractor, all trades   (19 rows; your edits in bold; Reset row)
Schedule rules       Stage list: Building ▾ Site ▾   Scope rules: 227 rows (Division ▾ filter): stage, follows, alongside, overlap, lead time, passive
```

### 6.12 The Schedule tab

```
[ Estimate ] [ Wage Calculator ] [ Schedule ]
Schedule · baseline 14 weeks field · NTP → substantial 17 · → final 20 · Shortest 14 · Longest 17 · Coverage 62% of direct cost · Peak headcount 11
Scope: ☑ all divisions ▾  ☑ Base Bid ☐ Alternate 1  · Phases: 1 ▾ · Work week 5 × 8 · Start date [ none ] · Completion [ none ]  [Recalculate]
Driven by procurement: 05.01 structural steel (10 weeks)  · Estimate duration: typed 14 weeks = baseline (nothing to accept)
ID   Activity                                 Days  Source        Crews  Start wk  End wk   Float   │ w1 w2 w3 w4 w5 w6 w7 w8 w9 w10 w11 w12 w13 w14 w15 w16 w17
     Procurement
P1   Procure: 05.01 Structural steel (10 wk)  50    lead time     —      0         10       0       │ ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░
     Mobilize and protect
M1   01 Mobilize (typed)                      5     typed         —      0         1        0       │ ██
     Structure
A3   03 Concrete: structure                   50    hours (2 lines) 1    1         11       0  ★    │    ████████████████████████████████████
     ↳ 03.01 Building Concrete 50 d · cure 7 d (passive)                                              │                       ░░░░
     Framing and blocking
A6   06 Wood: framing                         25    hours (1 line)  1    10        15       0  ★    │                                     ████████████████
     MEP rough-in
A22  22 Plumbing: rough-in                    15    production      1    14        17       5       │                                                  ██████████
A23  23 HVAC: rough-in                        20    hours           1    14        18       0  ★    │                                                  ████████████
A26  26 Electrical: rough-in                  10    hours           1    14        16       10      │                                                  ██████
     Gates
G1   Drywall complete, by others (6 wk)       —     gate           —     18        24       —  ◆    │
Headcount by week:  4  4  7  7  7  7  7  7  7  7  11 11 11 11  6  6  2
Critical path: P1 → A3 → A6 → A23 → … → Close-out (named chain below the chart)   Legend: ██ work  ░░ passive/procure  ◆ gate  ★ critical (red)
Drag a bar to move or resize; right-click: predecessor and lag, run in parallel with…, crews, type days, remove procurement, reset.
```

### 6.13 The firm's summary (on the tab and on sheet 2 of the export)

```
Schedule component            Shortest   Baseline   Longest   Drives the longest
Procurement (steel)            8          10         12        long-lead slip +2 wk
Mobilize and protect           1          1          1
Structure                      9          10         11        weather +1 wk
Framing and blocking           4          5          5
MEP rough-in                   3          4          5         by-others gate (drywall) +1 wk
…
Key durations (weeks)          Shortest   Baseline   Longest
NTP → substantial completion   15         17         20
NTP → final completion         18         20         23
Field duration                 13         14         17
Commitment: client-facing substantial completion = NTP → substantial completion 17 + 2 weeks float = week 19. Drivers absorb at [P]%.
Driven by procurement: structural steel (10 weeks) is on the critical path.
```

## 7. Starter data draft (A9), for approval before anything is loaded

Kept privately (D-1619): the starter data drafts are data (hard rule 15): staffing, weekly staff cost, site prices, schedule defaults and the line list. They live in the founder's bench workspace. See `.private/reference/bid-form/PLAN_full_2027-01-02.md`.

## 8. The data rule (hard rule 15): options and the ask

Everything in §7, the §7.5 starter lines with their drivers, the 19-row percent table, the stage lists, the 227-row
scope rules and the other systems' maps are **data**. Options:

1. **Recommended (P-3, P-18):** two bucket areas, `genreq/` and `schedule/`, published with `app/core/publish.py`
   as gzipped CSV chunks (`lines`, `check-table`, `staffing`, `staff-rates`, `site-prices`; `stage-list-building`,
   `stage-list-site`, `scope-stage-csi-v1` and one per other system, `lead-times`, `passive-defaults`), a manifest
   and `current.json` on the founder's yes. Read through `app/core/reference.py` (`rows(area, name)`); **seeded into
   per-workspace rows** at first use (`gr_line_template`, `workspace_gr_rate`, `workspace_gr_price`,
   `workspace_stage_rule`, `workspace_stage_list`), matched into the workspace's tree by code and title, so a later
   release never overwrites a workspace's edits (a "Reset to starter" reads the release again). This is the
   classification-template pattern.
2. Read at runtime with per-workspace overrides only (`EqOverride` pattern): smaller tables, but a renamed node
   cannot be matched later and every read joins the release.
3. Platform-admin-edited rows in Postgres (D-1436 b 3): the check table and prices would be configuration, edited
   on an admin page. It is reference data shared by every workspace, so the rule says the bucket.

Nothing goes into a repo file, a migration or a table on my own call. The seed path in the migration carries schema
only; the release is uploaded by the session with the local-access-account key (D-1444) after the founder's yes.

## 9. Import and export

### 9.1 Import (E)

E1 and E3 ship **inside the Bid Form piece** (P-21 as changed): a form nobody can paste into is not usable on bid
day. E2, E4 and E5 follow as "the rest of E" after the Schedule outputs.

- **E1 Excel, CSV, paste:** the price-list batch dialog's parts (`pasteCells`, the Column → Field mapping table,
  the editable preview grid, `rowProblems`) with a bid-form field list: number, description, unit, owner's
  quantity, remarks, unit price (skipped by default), section. Section headings are rows with text and no unit and
  no quantity whose text matches base, alternate, unit price, allowance or a typed name; heading rows are rows with
  a description and no unit; sub-numbers nest under their parent by prefix (`6A.1` under `6A`). Multi-sheet
  workbooks offer a sheet picker (the batch dialog reads the first sheet only today).
- **E2 PDF or image:** through the existing Extract Schedule route with a "bid form" prompt variant (group
  `schedule`, no migration): the user crops the form on a project sheet, or uploads the owner's PDF as a project
  document; the same review grid, then E1's preview. **Credits:** the same meter as Extract Schedule (typical output
  [P] tokens, cap [P]); the admin's AI prices page gives the credit figure per run. **Accuracy:** a vector PDF
  form with ruled columns should read almost every cell right; a scanned or photographed form depends on the OCR
  and needs the preview; every import is reviewed before it lands.
- **E3 Suggest links:** plain matching, no credits: unit equal, then words shared between the item's description
  and the line's name, scope and sub-scope, then the bid item's section matching the line's package. Each
  suggestion shows its reason and is applied only when the user ticks it.
- **E4 Revised form (addendum):** import again; match by section kind and item number; show added, removed and
  changed (quantity, unit, description); keep every link whose item survives; removed items' lines return to "Not on
  the bid form"; the form's `revision` increments and the diff is kept.
- **E5 Build from my estimate:** one item per division, scope or assembly of the estimate (a picker), numbered 1..n,
  linked to their lines, quantities from the takeoff, unit from the lines.

### 9.2 Export (G, H11)

- **Bid Form, owner's copy:** the sections and items only: number, description, unit, owner's quantity, unit price,
  total; bottom lines when the switch is bottom; section totals; nothing of the takeoff. **Working copy:** adds
  takeoff quantity, difference, lines, spread, flags and the tie-out sheet. Both through `buildWorkbook`'s sheet
  builders. **Print:** Estimating has no print today; the owner's copy prints through a print root like the
  takeoff's (about 6 hours) in piece G, or Excel only at first (P-24).
- **Schedule:** sheet 1 the Gantt (ID, task, start week, end week, duration, then one column per week with filled
  cells: work in the division's colour, passive lighter, critical red, gates as a diamond character); sheet 2
  assumptions and notes (basis and coverage, the critical path chain, gates, by-others dependencies, open items,
  the commitment line). Print or PDF: the SVG Gantt through the print root (vector), and a PDF through `jspdf`
  (rectangles, lines and text), landscape, weeks across pages.

## 10. Through the user's AI app (F, H12)

| Piece | MCP impact | Detail |
|---|---|---|
| A1 | **new tool, changed kind list** | `get_general_requirements` (read: lines with driver, rate, state, duration and basis, the check); change kind `general_requirement` (set driver, rate, staff shares, state, typed amount, the typed duration). Contract 1.8.0 → 1.9.0 |
| B | **new tool** | `get_bid_form` (sections, items, links, dispositions, totals, tie-out, unfinished reasons); change kinds `bid_item` (create, edit), `bid_link` (link lines, set disposition and reason, counts in quantity). Contract minor bump |
| G | none | |
| H1 | **new tool** | `get_schedule` (activities with division, stage, trade, days, source, links, critical path, coverage, the three cases, gates); change kind `schedule` (typed days, crew count, predecessor and lag, gate weeks, drivers). Contract minor bump |
| E | none | import is in-app; "Suggest links" is not AI |
| F | **workflow update** | three built-in AI Workflows, each a prompt by slug through piece 5's `prompts/list`; the skill zip picks them up; contract bump for the prompts list |

**Each feature's read tool ships with its piece (P-21 as changed):** `get_general_requirements` and the
`general_requirement` change kind in A1; `get_bid_form`, the `bid_item` and `bid_link` kinds (the link kinds:
link, spread, left out with reason, measuring lines) in B; `get_schedule` and the `schedule` kind in H1. Piece F
then holds only the workflows, their prompts and the QT MCP rows' final pass. The contract gate takes one minor
bump per piece. A change set that accepts a schedule baseline into the duration (fix 3) is a `general_requirement`
change ("set duration source and weeks") and is accepted by a person like every other.

Every write is a change set accepted in Review AI work; there is no accept tool. The quantity table's MCP rows
(`drives/qt-changes-d1572.py` pattern, a new drive per piece) store the check figures' shapes on a throwaway and
read them back through the three read tools after the real sign-in. "Use AI apps" gates every tool; the plan rule
(`professional`) stays.

### 10.1 Workflow drafts (for the founder's review)

```
---
id: set-up-the-bid-form
version: 1
title: Set up the bid form
use_when: the owner's bid form is imported or typed and the estimate's lines are not linked yet
folder: estimating
defaults: {"tolerance_pct": 5}
returns: summary, changes_table, issues
tools: get_project, get_estimate, get_bid_form, propose_changes
---
1. Read the bid form and the estimate. List every bid item with its unit and owner's quantity, and every line with
   no bid item.
2. For each unlinked line, find the one bid item it belongs to: same unit, the item's words in the line's name,
   scope or sub-scope, the item's section matching the line's package. Never link a general requirement line
   unless an item names it (mobilization, supervision, permits).
3. Propose the links as one change set (kind bid_link). Lines you cannot place stay unlinked; list them under
   issues with the nearest item and why you did not choose it.
4. Where an item's takeoff quantity differs from the owner's by more than the tolerance, or the units do not
   match, say so under issues. Do not change quantities.
5. End with the summary: items linked, lines placed, lines left, the amount not yet on the form.
```

```
---
id: check-the-bid-form
version: 1
title: Check the bid form
use_when: the bid form says it is finished, before the bid goes out
folder: estimating
defaults: {"tolerance_pct": 5}
returns: summary, issues
tools: get_project, get_estimate, get_bid_form, get_general_requirements
---
1. Read the bid form with its tie-out. Confirm sections plus left-out lines equal the estimate at takeoff
   quantities to the cent; if not, say which section is off and by how much.
2. List every item with no cost, every unit mismatch, every quantity difference over the tolerance, every typed
   unit price and every line left out with its reason. Flag a left-out reason that is empty or says only "n/a".
3. Read the general requirements: say which are linked, which are spread and which are off; flag a spread that
   lands on an item marked "takes no spread".
4. Compare each section's unit prices with the same items in other sections (an alternate repeating a base bid
   item should price the same way).
5. Propose nothing. End with the summary and the list of issues in the order an estimator would fix them.
```

```
---
id: build-the-schedule
version: 1
title: Build the schedule
use_when: the estimate is priced and the Schedule tab is empty or stale
folder: estimating
defaults: {"days_per_week": 5, "hours_per_day": 8, "closeout_weeks": 3}
returns: summary, changes_table, issues
tools: get_project, get_estimate, get_schedule, propose_changes
---
1. Read the schedule as the app computed it: activities by division and stage, durations with their sources,
   links, coverage and the three cases. Read the estimate for the lines with no duration.
2. For lines with hours but no crew, propose a crew count from the workspace's default crews; for lines with no
   hours, propose typed days only when a production rate is common knowledge for that scope, and say the basis.
3. Check the sequence against the rules: rough-ins together after framing; trim after paint; site finishes
   alongside interiors; framing following structure with an overlap. Propose a link or lag change only where an
   activity's rule is missing, never to shorten the job.
4. Add by-others gates for work the estimate does not hold that the scheduled work waits on, with typed weeks and
   a note; add procurement bars for scopes with a lead time and no bar.
5. Propose the changes as one change set (kind schedule). End with the summary: field weeks, substantial and final
   completion in weeks, the critical path chain, coverage, and what you could not place.
```

## 11. Speed, sharing, live updates, undo, read-only seats

### 11.1 Speed on the 20,000-item test project

- **General requirements:** pass 2 prices a few dozen lines; the check sums totals already computed. No visible
  change to the open time.
- **Bid Form:** one more read, `bid_line_link` ([P] small rows, about [P] KB gzipped, loaded like `/spreads`);
  the allocation is four `spreadCents` passes over [P] lines (about 20 to 40 ms in the browser); item sums and
  the tie-out are one pass. "Set bid item" on a large selection goes in batches of [P] (the materials batch limit)
  in one transaction each, one realtime event per batch. The pick list searches the form's items (hundreds), not
  the lines.
- **Schedule (the roll-up runs on the server, H):** `worker-agent` runs the runner over the project (the same pass
  the AI side uses for totals and hours), groups lines by phase, division and stage (at most a few hundred
  activities), runs the passes and writes the rows. **Expected first open on the [P]-item project: 5 to 10
  seconds** (runner pass 3 to 6 s by my estimate from the AI side's runs, grouping and passes under 1 s, writes
  under 1 s), shown as "Computing the schedule…" with the last result still on screen; later opens read the stored
  rows in under a second. An estimate change marks the schedule stale (`estimate.lines.changed`) and a debounced
  recompute runs 30 s after the last change. To be measured in piece H1 and recorded with the smoke.

### 11.2 Sharing and guests

- Members: read for every role that can open Estimating; writes need `canEditEstimates` (`mayPrice`) in the app and
  `EstimateWriteWorkspace` + `may_price` in the api, the same as line pricing; Workspace settings pages need
  `MANAGE_WORKSPACE`.
- Guests (share token): the pricing-hidden allowlist (`share/guest_session.py:45-58`) stays closed to the Bid Form
  routes in v1 (P-15); the Schedule has no prices, so a share may include it behind one allowlist entry, off by
  default.
- Live updates: three new events, `estimate.genreq.changed`, `estimate.bidform.changed`,
  `estimate.schedule.changed`, heard where `estimate.lines.changed` is (`features/estimate/realtime.ts`).

### 11.3 Undo and read-only

- Grid edits (the Bid item cell, a driver change, a typed duration) go through the browser history stack
  (`useEstimateHistory.ts`, `history.record`) like other cell edits; a bulk "Set bid item", an import and a
  "Suggest links" apply are server batches with an Undo of the last one (the materials batch pattern); a schedule
  override has "Reset" per field and "Reset all overrides" per schedule. AI change sets undo as they do today.
- Read-only seats see every tab and panel with the controls disabled and the reason shown, as Estimating does.

## 12. Not copied from the workbooks (reference 1.6 and 2.4)

| Workbook fault | This plan |
|---|---|
| 1.6-1 cliffs at band edges | the table is a check and a fallback; the check shows the band and its edge; no priced line jumps with a band unless the user chose percent mode |
| 1.6-2 the answer depends on the tab split | one basis per group (the base bid's packages together); alternates on their own weeks |
| 1.6-3 small alternates at the small-job rate | the check uses the whole job's band (P-4); an alternate's GR is its own weeks |
| 1.6-4 two bases under one label | one basis, direct cost without general requirements, named on the panel |
| 1.6-5 notes that disagree with formulas | no notes: the rule is the driver and it is shown |
| 1.6-6 header defaults that disagree | the bid's rates are the estimate's, once |
| 1.6-7 a total slightly wrong | `spreadCents` and one rounding order, tied out to the cent |
| 1.6-8 made-up labor hours | only staff lines carry hours, shown as supervision hours |
| 2.4-1, 2 lines dropped silently | "Not on the bid form" blocks "finished"; the tie-out shows left-out amounts |
| 2.4-3 one sheet read | every package's lines through the home section |
| 2.4-4 alternates reading base bid numbers | numbers are unique inside a section only; links are ids, not typed text |
| 2.4-5 $0 items | flagged "no cost"; never silent |
| 2.4-6 typed links nothing checks | a pick list, no free typing; unknown numbers offer "Create bid item" |
| 2.4-7 delete the cost to leave it out | "Leave out of this bid" with a reason; the estimate keeps the number |
| 2.4-8 no markup rows in bottom mode | bottom lines per section, by ratio |
| 2.4-9 a check cell that is not pass or fail | the tie-out and "Not finished" |
| 2.4-10 takeoff quantities typed and stale | takeoff quantity from the linked lines, live |
| 2.4-11 unrounded unit prices | rounding is a setting, cents by default, shown in the tie-out |
| 2.4-12 labels against formulas | one switch and one rule, with help text for the six options |
| 2.4-13, 14, 15, 16 wrong labels, broken references, a missing image, a duplicated template | items not on the plans are cost lines added from the item (origin `bid_item`), no second template |

## 13. The reference checked against the workbooks

Kept privately (D-1619): the reference's numbers recomputed from the workbooks. See `.private/reference/bid-form/PLAN_full_2027-01-02.md`.

## 14. Pieces, order and hours

Two columns: **builder hours** (the first plan's unit: a person building it, excluding the founder's review waits
and the data publish waits) and **session hours** (what it would take me at the pace F58 was built, the yardstick
below). Each piece ends with the gates, the quantity table (new rows below), a smoke on a throwaway and a report
with its MCP impact line. The order is the founder's (P-21 as changed).

| # | Piece | Contents | Builder h | Session h | MCP impact |
|---|---|---|---|---|---|
| 0 | D-1577 | `run_calculate` v1 as a change set (already promised; separate from this plan and may go ahead) | 4 | 2 | changed tool |
| 1 | **A1 General requirements, step 1** | migration 2.1 after the founder has read §19 (P-8); the pure driver module and the two-pass engine in the grid and the runner; api `genreq/`; the GR group on the Division 01 tree, driver dialog, Duration panel (typed; building area), check panel (like with like), settings page; the §7.5 starter release loaded after approval; **its read tool and change kind**; QT rows; smoke | 44 | 18 | new tool `get_general_requirements`, kind `general_requirement` |
| 2 | **B Bid Form core with paste and Excel import (E1), Suggest links (E3), its read tool and link kinds** | migration 2.2; the pure bid-form module in the grid and the runner (measuring lines, spread over all base sections, pay items, deductive and in-lieu sections); api `bidform/`; the tab (sections, items, item opened, Not on the bid form, tie-out); the Bid item column, pick list, Set bid item, filter, Group by bid item; summary lines; E1 paste, CSV and Excel with the mapping and preview; E3 Suggest links; QT rows; smoke | 84 | 32 | new tool `get_bid_form`, kinds `bid_item`, `bid_link` |
| 3 | **G Export** | owner's copy, working copy, tie-out sheet; print of the owner's copy through a print root if P-24 says so | 12 | 5 | none |
| 4 | **H1 Schedule tab with its read tool** | migration 2.3; the rule releases seeded per workspace (after approval); the pure roll-up, crews, passes and calendar in `src/lib/schedule/`; the server job through the runner; the tab: scope picker, list, the SVG Gantt with drag, crews and headcount row, overrides, gates, phases, drivers, procurement bars removable, the three cases and the firm's summary; feeds the Duration panel through Accept (never silently); QT rows; the [P]-item timing; smoke | 70 | 30 | new tool `get_schedule`, kind `schedule` |
| 5 | **H2 Schedule outputs** | print or PDF, the two-sheet Excel layout | 12 | 5 | none |
| 6 | **The rest of E** | E4 revised form 8, E5 build from my estimate 4, E2 PDF or image 8 (E2 last) | 20 | 8 | none |
| 7 | **The rest of F (H12)** | the three workflows and their prompts, the prompts list bump, the QT MCP rows' final pass, Inspector smoke | 16 | 7 | workflow update |
| 8 | A14 Overhead and profit suggestion | optional | 4 | 2 | none |
| | **Total** | | **266** (about 33 builder days) | **about 109** (95 to 120) | |

**The yardstick: F58 as planned against F58 as built** (times CST, from the commits and the plan's §16.1):

| F58 | Planned (builder) | Built (session) | Ratio |
|---|---|---|---|
| Phase 1 (server, sign-in, endpoint, first tools) | 9 to 13 days (72 to 104 h) | about 13 h, ending 2026-12-30 03:00 (commit 665dc9b) | 5.5 to 8 |
| Phase 2 (estimating writes: command layer, assembly service, change sets, seven pieces) | 7 to 10 days (56 to 80 h) | about 13 to 19 h: 2026-12-30 06:31 (D-1562) to 23:00 (D-1575), plus the fold and push early 12-31 | 3 to 6 |
| Phase 3 pieces 1 to 5 (workflows, prompts, skill zip, Download for Claude, the founder's review items D-1576 to D-1582) | 2 to 3 days (16 to 24 h) | about 13 h: 2026-12-31 07:11 (e34d65e) to 20:28 (084df64); piece 5 alone about 3 h | 1.2 to 1.8 |

New server and engine work compressed most (Phase 1); UI work with the founder's review loops compressed least
(Phase 3, which also grew five review items while it ran). This plan is mostly engine plus new screens, with the
Gantt the most UI-heavy piece, so the session column uses about 2.5 for the engine and api pieces and about 2 for
the screen-heavy ones, and rounds up. It excludes the waits this plan has more of than F58: the founder's answers
(P-19, §19, §7.5, §7.1), the starter release's approval and publish, and the rule table's review. Those, not the
typing, set the calendar.

**Order (P-21, the founder's):** D-1577; A1; B together with E1, E3 and the Bid Form's read tool and link kinds;
G; H1; H2; the rest of E; the rest of F; A14. Step 1 and the Bid Form never wait for the Schedule tab. Each
feature's read tool ships with its piece (§10).

**Where it sits.** Phase 3 piece 5 is built and committed (not pushed). D-1577 is separate and may go ahead now.
Phase 4 (listings) waits on the marketing deploy and is not touched. At the session pace this plan is about three
working weeks of building plus its waits; it would be the main line of work after D-1577 while Phase 4's external
waits run.

## 15. Decisions needed (proposals, with a recommendation each) and the founder's answers

**Answered 2026-12-31 (evening):** yes as recommended on P-1 to P-7, P-9 to P-11, P-13 to P-18, P-20 and P-22 to
P-26. **P-8:** yes on one condition, the audit in §19 comes first and he reads it before the migration is written.
**P-12:** yes, with fix 7 (the lines live in one package but spread over all base sections by cost). **P-19:** not
yet; the proposals C20 (§5.2) and C21 (§5.3) and the trial (§20) are what he decides on. **P-21:** changed to the
order in §14. The answers are logged as `D-NNNN` entries when piece A1 starts, not before; the table keeps the
original wording with the answer in the last column.

| # | Question | Recommendation | If not | Answer |
|---|---|---|---|---|
| P-1 | A13: general requirements on for new projects, off for existing | yes | a workspace switch with "on for new" off by default | yes |
| P-2 | A5: my typed duration prices; the contract time is a limit with a flag | yes | price on the shorter of the two | yes |
| P-3 | A9: the starter data loads only after the founder's approval | yes; this plan's §7 is the draft | load §7 as is, graded | yes |
| P-4 | A7: the check row by the whole job's size (alternates at the base bid's band) | yes | each package at its own band (the workbook's way, 1.6-3) | yes |
| P-5 | D3: rule (a) as the form's default, (b) per item | yes | (b) default | yes |
| P-6 | options 4 and 6 read as general requirements inside the items | yes | as the note says (without) | yes |
| P-7 | the firm's percent table ships as the built-in check table for every workspace | yes, as "Starter table" in the release, editable, within the published ranges of reference 1.8 | ship no table; each workspace types its own | yes |
| P-8 | GR lines are ordinary takeoff items with a driver row, `sheet_id` made nullable with `origin` | yes (one engine) | a separate `gr_line` table and a second totals path | **yes, on condition:** the audit (§19) first, read by him before the migration is written |
| P-9 | alternates marked by `takeoff_layer.bid_role` in the package's rename dialog | yes | infer from the package's name | yes |
| P-10 | the A12 marker is a flag on the classification node, seeded on the GR roots, inherited | yes | match codes at read time (fragile) | yes |
| P-11 | supervision priced as a labor component with staff rows, weekly cost converted to hourly | yes | a new cost kind "staff" (touches every total) | yes |
| P-12 | base bid GR lines live in one chosen package, default the first base package | yes | a hidden "General requirements" package of its own | **yes, with fix 7:** spread over all base sections by cost unless pinned |
| P-13 | tolerances and rounding: check 20%, quantity 5%, unit prices to cents, half away from zero | yes | state others | yes |
| P-14 | bottom lines by ratio (C5) as §4.5 defines | yes | recompute each markup on its own base per section | yes |
| P-15 | the Bid Form closed to guests in v1; the Schedule behind one allowlist entry, off by default | yes | open the owner's copy when pricing is shown | yes |
| P-16 | E2 PDF import through Extract Schedule's route and meter (group `schedule`) | yes | a new AI tool and group (migration) | yes |
| P-17 | the Gantt drawn by the app in SVG | yes | `frappe-gantt` (MIT) with fake dates | yes |
| P-18 | stage lists and scope rules as bucket releases seeded per workspace by node id | yes | runtime reads with overrides | yes |
| P-19 | default lags: stage overlap −5 working days, rough-in → drywall 0, trim after paint 0, phase overlap 2 weeks, start-up 1, close-out 3, absorb [P], float 2 | yes | state others | **open:** C20 crews (§5.2) and C21 overlaps (§5.3) proposed; the trial is §20; phases corrected (§5.4) |
| P-20 | weather: the project's weather table when a start date exists, else 1 lost day per 4 field weeks plus holidays | yes | none until typed | yes |
| P-21 | order: D-1577, A1, B, G, H1, H2, E, F, A14 | yes | the Schedule after import | **changed:** D-1577; A1; B with E1, E3, its read tool and link kinds; G; H1; H2; the rest of E; the rest of F; A14; each read tool with its piece |
| P-22 | A14 built as the last piece | yes (4 h) | drop it | yes |
| P-23 | features F59, F60, F61 with one spec file each; decisions logged as `D-NNNN` on his answers | yes | one feature row | yes |
| P-24 | Bid Form print: Excel only in v1 (Estimating has no print) | yes | a print root for the owner's copy (+6 h) | yes |
| P-25 | H4 default scope: every division and every `base` package; alternates off | yes | everything on | yes |
| P-26 | job type for the check suggested from the divisions the estimate holds (§3.2), confirmed by the user | yes | typed only | yes |

## 16. Risks, and what to leave out of version 1

**Risks**

1. **`sheet_id` nullable** (P-8) touches every reader of an item's sheet. **The audit is done and is §19:** six api
   places assert a sheet and would return 500 for the whole project on the first null row, undo would return 409,
   and one publisher would announce the text "None"; the app has no crash but five places to change. The migration
   is written only after the founder has read §19 and made the five choices it ends with.
2. **The two-pass engine** changes `deriveLines`'s order; the runner must match to the cent or the quantity table
   fails. The QT rows in §17 are the guard.
3. **The rule table is mine until reviewed.** A wrong stage or lag gives a plausible wrong schedule. Every
   duration and link shows its source; coverage is always on screen; the founder reviews Appendix A before it is
   published.
4. **Back-scheduling and calendar dates** with weather months: dates are shown only when given; the passes run in
   working days and dates are a projection on top.
5. **Import of messy forms:** merged cells, numbers as text, sections by indentation. The preview grid is the
   safety; E2's scans depend on OCR.
6. **Wording.** Labels stay plain: calculated price, typed price, left out of this bid, takes no spread, critical
   path, weeks from notice to proceed. No product's term is reused.
7. **Staff rates are national.** A workspace's own rates replace them; the panel names the source of every rate.

**Out of version 1 (H13 and others), with the cheap ones named**

| Item | Verdict | Cost later |
|---|---|---|
| Progress updates against a baseline (percent complete, a status week) | out | medium, about 10 h |
| Resource levelling | out | large |
| Crew loading by week (a histogram from the activities' crews) | out, **cheap** | about 4 h |
| Cost by month (activity cost spread over its weeks, needs a start date) | out, **cheap** | about 6 h |
| Several work calendars | out | medium, about 8 h |
| Reading or writing other scheduling file formats | out (and names products) | large |
| Bid Form print | out unless P-24 | 6 h |
| A14 overhead and profit suggestion | last piece | 4 h |
| Insurance lines from a typed rate on the bid (casualty, liability) | in, as percent drivers typed by the user | — |

## 17. Quantity-table rows (the check figures as rows)

A new drive per piece (`drives/qt-genreq-<D>.py`, `qt-bidform-<D>.py`, `qt-schedule-<D>.py`) builds the shapes on
a throwaway project through the api, reads the browser engine and the runner, and checks:

The Bid Form rows carry **the app's bond** (gross-up, §4.4, fix 2): the drive types the sample's six items, the
[P]% bond and the check-figure inputs, so the engine's figures are what the rows want; the workbook's figures
([P] and the rest) stay in §4.4's left column as the reference's and are not rows.

| Row id | Want |
|---|---|
| gr-gc-450k-{permit, utilities, toilets, power, mobilization, cleaning, supervision, total} | [P]; [P]; [P]; [P]; [P]; [P]; [P]; [P] |
| gr-site-450k-total | [P] |
| gr-edge-499999, gr-edge-500000 | [P]; [P] |
| gr-alt-40k-at-2m-band, gr-alt-40k-own-band | [P]; [P] |
| gr-typed-14w-{super, pm, supervision, toilets} (check-figure inputs [P], [P], [P]) | [P]; [P]; [P]; [P] |
| gr-starter-14w-{super, pm, supervision, toilets} (starters [P], [P], [P]) | [P]; [P]; [P]; [P] |
| gr-check-{supervision, toilets} | +[P]% flagged; −[P]% not flagged |
| gr-check-likewise-{mobilization, seven, grand} (§6.4: mobilization [P] + office [P] at 14 weeks) | [P] vs [P] −[P]%; [P] vs [P] +[P]%; [P] not compared |
| gr-burden-once ([P] × 10 weeks under a [P]% burden profile, overtime on) | [P] |
| gr-needs-duration (new project, nothing typed) | time lines "needs a duration", GR total of time lines 0 and the state not "calculated" |
| gr-alt-weeks-added (alternate with weeks_added 3, base 14) | alternate's superintendent 3 × [P] = [P], base unchanged |
| gr-mobilization-starter (laborer [P], one office) | [P] |
| bf-inside-spread-a-{takeoff, owner, qtydiff, rounding, unit1, unit2A, unit4} | [P]; [P]; [P]; [P]; [P]; [P]; [P] |
| bf-inside-spread-b-{owner, unit2B, unit4, unit5} | [P]; [P]; [P]; [P] |
| bf-inside-mobitem-a-{owner, qtydiff, rounding, mob} | [P]; [P]; [P]; [P] |
| bf-inside-leftout-a-{takeoff, leftout, owner} | [P]; [P]; [P] |
| bf-bottom-spread-a-{items, oandp, bond, total, unit1, unit4} | [P]; [P]; [P]; [P]; [P]; [P] |
| bf-measuring-lines (sidewalk [P] SF with prep and cure sub-items [P] SF each, item in SF) | takeoff qty [P], never [P]; three top-level [P] SF lines → "choose the measuring lines", not finished |
| bf-spread-two-base (two base packages [P] and [P] direct, one GR line [P] in the first) | spread [P] and [P] by cost; pinned → [P] in the first |
| bf-pay-item (one pay item 10 × [P] after profit) | its own item at the owner's price; tie-out "of which pay items" [P]; bond on items plus pay items |
| bf-deduct (a deductive alternate removing [P] of base lines) | section "Deduct" −[P] × markups; base total unchanged |
| sch-parallel-{days, weeks, cp} | 50; 10; "1,2" |
| sch-overlap5-{days, weeks, cp} (fixed −5 rule, the founder's check) | 70; 14; "1,2,3" |
| sch-overlap-share-{days, weeks} (C21: a quarter of 50 = 13 days; only if P-19 adopts it) | 62; 13 |
| sch-sequential-{days, weeks} | 75; 15 |
| sch-18w-{super, pm, supervision} (check-figure inputs) | [P]; [P]; [P] |
| sch-18w-starter-{super, pm, supervision} | [P]; [P]; [P] |
| sch-parallel-rule-{together, sequence} | 20; 45 |
| sch-two-trades-one-stage (two trades under one division and stage, 15 and 20 days) | two activities, 20 days together |
| sch-crews-8000h-{one, cap} (C20; [P] h, crew 4) | [P] days; 4 crews 62.5 days, headcount 16 |
| sch-phases-two-14w (fix 11) | 26 weeks, not 16 or 28 |
| sch-part-{elapsed, onsite, visits} | 11; 5; 2 |
| sch-accept-never-silent (baseline 14 → 16 with source "From the schedule") | estimate total unchanged until Accept; after Accept +[P] on 4 lines at the starters |

The MCP rows read the same shapes back through `get_general_requirements`, `get_bid_form` and `get_schedule`.

## 18. What the revision of 2026-12-31 (evening) changed

| Section | Change | From the founder's |
|---|---|---|
| Header, §0 | revision note; where the answers stand; the founder's order and the session hours; what still needs his answer | A, E |
| Part 1 §4 | the live templates replace the git-history reading: every Division 01 node of CSI v1 (v2 identical), UniFormat Z10, NRM 1 9, NRM 2 1, CESMM A; what no template has | F22 |
| §2.1 | `sheet_id` nullable only after §19 is read; `alternate_kind` (additive, deductive, in lieu) with the −1 multiplier; `project.gross_sf` entered on the Duration panel; `gr_line_template` keyed by node with `check_line`, `on_for`, `off_reason` | P-8, fix 19, fix 6, F22 |
| §2.2 | `bid_form_section.alternate_kind`; `bid_item.pay_item_id`; `bid_line_link.counts_in_qty` null while a choice waits, `pin_section_id` | fix 19, fix 8, fix 1, fix 7 |
| §3.1 | alternates on `weeks_added` alone; "needs a duration", never a priced $0; the founder's figures labelled check-figure inputs, the starters beside them; `burdened: true`; the mobilization line's starter amount | fix 5, fix 14, fix 16, fix 4, fix 18 |
| §3.2 | like with like: the seven table lines and what counts under each; seven-line subtotal compared, grand total shown | fix 6 |
| §3.5 | the schedule never moves money by itself (Accept / Keep); the home package does not decide the spread | fix 3, fix 7 |
| §3.6 | each role its own line; burden once; no overtime premium on staff; QT row | F22, fix 4 |
| §4.2 | spread over all base sections by cost, pinning; pay items as bid items with a tie-out line | fix 7, fix 8 |
| §4.3 | measuring lines: parents count, sub-items never, several candidates → "choose the measuring lines" | fix 1 |
| §4.4 | deductive and in-lieu-of sections; the two bonds side by side, the Bid Form and the QT on the app's | fix 19, fix 2 |
| §4.5, §4.6 | the bottom-line and tie-out figures with the app's bond; "of which pay items" | fix 2, fix 8 |
| §5.1 | the trade in the activity key; which GR lines are activities and which never are | fix 10, fix 9 |
| §5.2 | activity days with `n` crews; the C20 sizing rule (cap, target, 4-crew cap), peak headcount | C20 |
| §5.3 | the C21 overlap as a quarter of the predecessor (5 to 15 days); lag = overlap + passive; the nearest-earlier-stage fallback; P-19 open | C21 |
| §5.4 | phase `n + 1` starts 2 weeks before phase `n` finishes (the first wording withdrawn) | fix 11 |
| §5.5 | procurement bars coarse by design, removable in one click, named in the summary when critical | fix 13 |
| §5.6 | shortest case: overlaps at their largest, lead times at their low end; the commitment line from NTP → substantial | fix 12, fix 15 |
| §5.8 | check-figure inputs and starters side by side; the commitment restated | fix 16, fix 15 |
| §6.1 to §6.4, §6.11 to §6.13 | the sketches on the Division 01 tree at the starters; building area; Accept / Keep; the like-with-like check; headcount row; procurement named | F22, fix 16, fix 19, fix 3, fix 6, C20, fix 13 |
| §7.1 | not approved: the superintendent-weeks his table buys beside my shares, and what the comparison says | fix 17 |
| §7.2 | starters from the source: [P] and [P], rounding to the nearest 10; test inputs stay check figures | fix 16 |
| §7.3 | the mobilization starter; toilets 150 marked a check-figure input | fix 18, fix 16 |
| §7.4 | lead times as low / typical / high; the C20 and C21 defaults | fix 12, C20, C21 |
| **§7.5 (new)** | the general requirements line list on the classification's nodes, the 33 verdicts, the proposed nodes, the other systems' map | F22 to F26 |
| §8 | "33 starter lines" → the §7.5 list | F |
| §9.1 | E1 and E3 ship inside the Bid Form piece | P-21 |
| §10 | each read tool ships with its piece; the Accept is a change kind | P-21, fix 3 |
| §14 | the founder's order; session hours beside builder hours; the F58 yardstick | P-21, E |
| §15 | the answers recorded; P-8 conditional, P-12 with fix 7, P-19 open, P-21 changed | A |
| §16 | risk 1 points to §19 | D1 |
| §17 | the rows on the app's bond; rows for burden once, needs a duration, measuring lines, two base packages, pay items, deducts, two trades, crews, phases, Accept | fix 2 and the rest |
| **§19 (new)** | the sheet audit | D1 |
| **§20 (new)** | the schedule trial on two bench projects | D2 |

## 19. D1: every reader of an item's sheet, and what each does for a line with no sheet

Read-only, at api `8c719f8` and app `084df64` (nothing saved). Two sheet notions exist and only the first
changes: the **home sheet** (`takeoff_item.sheet_id`, `sheet_uuid` in the payloads) and the **sheets measured on**
(`takeoff_geometry.sheet_id`, `sheet_uuids` in `ItemRead`, already `[]` for a line with no shape). A general
requirement or bid-item line has no home sheet and no geometry. The lists below say what each reader does **today**
if such a row existed, and what changes **in the same piece as the migration** (P-8's condition is that the founder
reads this first).

**Api: breaks the whole project until changed.**

| Where | Today, for a null `sheet_id` | Change |
|---|---|---|
| `takeoff/routes.py:446-447` `_item_read` | asserts a sheet → 500 on `GET /item` for the **whole project list**, on create, duplicate, site feature, the bulk file and the guest `item_details` bundle (`:803-857`, `share/routes.py:390`) | `sheet_uuid: Uuid | None`, `sheet_uuids` stays `[]` |
| `takeoff/routes.py:1706-1713` `_sheet_of_item` | asserts → 500 on restore of a folder or layer (`:294`), batch shapes (`:1318`), delete shape (`:1453`), the deletes through `_carry_out` (`:1507`, `:1519`), approve delete (`:1644`): **the line could not be deleted** | return `None`; the realtime frame for a sheetless line is skipped (nothing is on screen for it) |
| `takeoff/routes.py:371-374` | folder rename from Unfiled asserts | same |
| `takeoff/routes.py:1364-1381` | `sheets[item.sheet_id]` → KeyError | guard |
| `takeoff/commands.py:50-54` `sheet_of` | asserts → 500 in `update_item` (`:180`) and `set_sub_items` (`:205`, `:208`): **no PATCH, no sub-items**; also `agent/changes.py:1663,1685,1922,1940` (accept and undo of AI changes) and `agent/preview.py:255` | return `None`; the publishers take an optional sheet |
| `takeoff/commands.py:57-80` `announce` | would publish the sheet as the text `"None"` | skip the sheet frame, keep the project frame |
| `takeoff/snapshot.py:138-142` `restore` | 409 "Its sheet has been deleted": **undo of any change to the line fails**; `structure.py:280-286` blocks a whole layer's undo when it holds one | restore with `sheet_id` null when the snapshot's is null |
| `takeoff/detail_json.py:169-173,267,293` `item_details_json` | KeyError → `GET /item/detail` fails for the **whole project** (the compact stream `:413,:511` LEFT JOINs and works) | LEFT JOIN, blank sheet fields |
| `drawing/routes.py:624-650` | the survivors' event after a sheet delete → KeyError | guard |
| `drawing/service.py:287,:328` | a manual quantity is filed under the key `None` | file under the project, not a sheet |
| `takeoff/service.py:2572-2595` `_measure` | LF, SF and CY lines with no home sheet are marked stale at 0 and **stay 0 after being drawn** (COUNT is fine) | measure over the geometry's sheets; a driver line is never measured (`origin`) |
| `takeoff/service.py:1896-1927` | adding a shape with no sheet in the payload → NOT NULL violation on geometry | the client always sends the sheet; a driver line refuses shapes |
| `takeoff/service.py:2476-2479` `set_sub_items` | a child copies the parent's null sheet (fine) but not `origin` | copy `origin` too |
| `takeoff/schemas.py:485` `ItemCreate.sheet_uuid`, `:609` `ItemRead.sheet_uuid` | required | optional; `GeometryCreate.sheet_uuid` (`:218`) already optional |
| `takeoff/models.py:180-185`; `schema.sql:5275`, FK `:16266-16270`, index `:12582` | NOT NULL, FK ON DELETE CASCADE | nullable; **keep the cascade** (a drawing line dies with its sheet); add `CHECK (origin <> 'drawing' OR sheet_id IS NOT NULL)`; `uq_takeoff_item_earthwork_line` unaffected |
| `project/duplicate.py:181,:563-584` `_prune` | copies by sheet map | add `("takeoff_item", "sheet_id")` to `PRUNED_WITH` so a null copies as null |
| `drawing/service.py:421-510` `delete_sheets` | a null-home line survives a sheet delete (wanted); but a null-home item whose only shapes were on the deleted sheet is deleted as "no shape left" | decide (choice 4 below) |
| `assembly/service.py:1364-1374` | announces only when a sheet is found: no live update for a sheetless host | announce on the project frame |
| `earthwork/utility_routes.py:89,:138` | INNER JOIN on the sheet | keep: a utility needs a sheet |
| `billing/caps.py:166-176` | the trial cap counts every item | decide (choice 5) |
| agent tools `tools/takeoff.py` (list, get, check by marks), `tools/estimate.py:668-682` | work; show the false "stale" from `_measure` | fixed by `_measure` |
| realtime | frames are the sheet on screen | no change |

**App: no crash found; five places to change.**

| Where | Today | Change |
|---|---|---|
| `types.ts:807` `TakeoffItem.sheet_uuid: Uuid`; `api.ts:293` `createItem` | the type is not nullable; create requires a sheet | `Uuid | null` plus `origin`; create without a sheet for `manual`, `general_requirement`, `bid_item` |
| `useLiveItems.ts:38,:95`; `useSessionHistory.ts`; `EstimatingView.tsx:2224`; `ProjectTakeoff.tsx:3143,:3202`; `subItemsUndo.ts:78` | type only; the undo paths hit the api's 409 | follow the api |
| `lines.ts:70,:327-328,:349,:269-271,:618`; export `:3008`; `GuestProject.tsx:207-218` | blank sheet references and cells | as is ("—") |
| `EstimatingView.tsx:2310,:2373-2377` Group by Sheet | already has "No sheet" (`sheet:none`) | as is |
| `EstimatingView.tsx:2295,:2389-2395,:2414-2418,:4301-4307` Sheet filter | hides sheetless lines whenever any sheet is picked | add "No sheet" (choice 1) |
| `EstimatingView.tsx:3414-3456` Go To Page | disabled for a sheetless line | as is |
| `EstimatingView.tsx:1400-1420` quantity explanation | says "measured" | say "Typed" or "From the schedule" by `origin` |
| `ProjectTakeoff.tsx:9627-9631` Insert row | anchored to a sheetless line, silently takes the open sheet or errors "The row it was anchored to is no longer loaded"; `:2522-2527,:2557-2565` | create with no sheet and `origin: manual` (choice 3) |
| `QuantityPanel.tsx`, `wbsTree.ts` | the lines **would appear in the Takeoff panel** | hide `general_requirement` and `bid_item` origins (choice 2) |
| `ItemRow.tsx:436,:536` Resume, `resumeItem :5279-5290` | Resume shows when there is no override; no crash | off for non-drawing origins (choice 3) |
| runner `wire.ts:65-66`, `runner/estimate.ts` | nullable already | as is |

**The risky list, in one place:** (1) the line can be created but not read, edited, deleted or restored unless
`_item_read`, `_sheet_of_item`, `sheet_of`, the Unfiled rename and the two KeyErrors change with the migration;
(2) one null row breaks `GET /item` and `GET /item/detail` for its whole project; (3) the required `sheet_uuid` in
the schemas; (4) undo 409; (5) the text `"None"` on the wire; (6) LF, SF and CY stale at 0; (7) the cascade for
existing Insert-row items that keep their sheet; (8) the deploy order: the api fixes must be live before the first
null row exists (the migration and the api code go in one `api-apply`, and the bench runs it before the app piece).
A side finding, unrelated to null sheets: in `drawing/service.py:440-487` a sub-item homed on a deleted sheet can
look deleted while its parent survives on another sheet.

**Five choices for the founder** (the plan assumes the first answer of each): (1) the Sheet filter gains a "No
sheet" entry — yes; (2) general requirement and bid-item lines are hidden from the Takeoff panel (they have no
marks) — yes; (3) nobody can draw marks on them (no Resume, no Insert-row anchor) — yes, a driver line is not a
measured line; (4) existing Insert-row items keep their sheet and cascade (no data change) — yes; (5) general
requirement lines do not count toward the trial's item cap — yes, by `origin`.

## 20. D2: the schedule model tried on two bench test projects

Read-only: the lines were read from the bench database and the crew book from the api's reference cache, the
roll-up and the passes ran in a scratch script, nothing was saved to the app or the api. The model as tried: a
line's days from its production (spread or component) else from its `unit_man_hours` and the crew book's default
crew for its node chain (flagged "crew assumed"), else unscheduled; the activity key division | stage | trade;
stage and links from Appendix A and B's rows; lag = overlap + the predecessor's passive days; the nearest earlier
stage with an activity when the named one is empty; procurement bars from the lead times; Punch 5 days after every
sink, Close-out 15; weather and holidays rounded from the field weeks; field weeks → the general requirements at
the starters ([P] and [P], toilets [P] per unit sized 1 per 20 of the peak headcount, office 350, dumpsters and
power on the building only, water [P] an hour, mobilization [P]) and the table at the job's band. **Run A**
is today's defaults (one crew per activity, a fixed −5); **Run B** the proposals (C20 crews, C21 overlaps).

### 20.1 A building: the office demo (12 lines, workspace "F5 Block A demo")

9 lines scheduled with 592 labor hours; 3 could not be (a 6" slab on grade of [P] SF, an insulated metal wall
panel and an overhead door have neither hours nor production); **coverage [P]%** of the priced cost read ([P] of
[P]). Run A and Run B are the same: the job is shorter than its size's typical duration (7 field weeks against
a 17-week target) and no activity is over the 30-day cap, so no crew was added.

| Activity | Lines | Labor h | Crew | Crews | Working days | Start wk | End wk | Float d | Critical |
|---|---|---|---|---|---|---|---|---|---|
| Procure: 26 MEP trim (6 wk) | | | | | 30 | 0.0 | 6.0 | 6 | |
| Procure: 08 doors (8 wk) | | | | | 40 | 0.0 | 8.0 | 0 | |
| Procure: 03 structure (2 wk) | | | | | 10 | 0.0 | 2.0 | 0 | ★ |
| 03 Concrete: structure (Concrete) | 5 | 323 | 3.0 | 1 | 13.5 + 7 passive | 2.0 | 4.7 | 0 | ★ |
| 09 Finishes: framing (Drywall & Ceilings) | 1 | 92 | 2.0 | 1 | 5.7 | 5.1 | 6.2 | 0 | ★ |
| 09 Finishes: drywall (Drywall & Ceilings) | 1 | 67 | 2.0 | 1 | 4.2 + 1 passive | 6.2 | 7.1 | 0 | ★ |
| 08 Openings: doors (Doors & Hardware) | 1 | 24 | 2.0 | 1 | 1.5 | 8.0 | 8.3 | 0 | |
| 26 Electrical: MEP trim (Electrical) | 1 | 85 | 2.0 | 1 | 5.3 | 7.3 | 8.3 | 0 | ★ |
| Punch | | | | | 5 | 8.3 | 9.3 | 0 | ★ |
| Close-out | | | | | 15 | 9.3 | 12.3 | 0 | ★ |

Field 31.7 working days = 7 weeks, weather and holidays +3 days → **7 field weeks**; NTP → substantial 10, → final
13; peak headcount 4. **Critical path:** Procure 03 structure → 03 structure → 09 framing → 09 drywall → 26 MEP trim
→ Punch → Close-out; **procurement drives it** (the doors' 8-week bar has zero float too). General requirements at
W = 11 (7 + 1 + 3): supervision [P] ([P] superintendent, [P] project manager per §7.1's [band] row),
toilets [P], office [P], dumpsters [P], power [P], water [P], mobilization [P] = **[P]**.
The table at general contractor [band] (direct [P]): supervision [P], toilets [P], power
[P], mobilization [P]; **supervision +[P]%** against the table.

### 20.2 A site job: the quantity-table project (141 lines, workspace "zz Quantity table")

50 lines scheduled with [P] labor hours; 62 could not be: the test project's concrete pier and rebar lines
(03.01.04) and its proof rolls, trench protection, utility runs, manholes and cleanouts (33.03, 33.05, 33.11) carry
no hours or production, its drywall and stud lines (09.01) have no stage in the site list, one cleanout has a crew
but no classification, and fifteen drawing helpers (pads, pavements, boundaries) have no classification; zero
quantities were skipped. Only labor cost could be read from the database for these lines (equipment and material
totals are computed in the browser), so **direct cost was taken as labor × 3 = [P]** for the table's band;
coverage is therefore not meaningful here.

Run A (one crew, fixed −5):

| Activity | Lines | Labor h | Crew | Crews | Working days | Start wk | End wk | Float d | Critical |
|---|---|---|---|---|---|---|---|---|---|
| Procure: 33 underground utilities (4 wk) | | | | | 20 | 0.0 | 4.0 | 56 | |
| 31 Earthwork: clearing (Sitework) | 1 | 65 | 1.3 | 1 | 6.5 | 0.0 | 1.3 | 0 | ★ |
| 31 Earthwork: earthwork (Sitework) | 42 | [P] | 5.5 | 1 | 78.3 + 1 passive | 0.3 | 16.0 | 0 | ★ |
| 33 Utilities: underground utilities (Utility) | 6 | 641 | 6.0 | 1 | 15.0 + 1 passive | 15.2 | 18.2 | 0 | ★ |
| 03 Concrete: site concrete (Concrete) | 1 | 0 | 2.0 | 1 | 0.0 + 3 passive | 17.4 | 17.4 | 0 | ★ |
| Punch | | | | | 5 | 17.4 | 18.4 | 0 | ★ |
| Close-out | | | | | 15 | 18.4 | 21.4 | 0 | ★ |

Field 90.9 days = 19 weeks + 9 → **20 field weeks**; substantial 21, final 24; peak headcount 11.5. General
requirements at W = 24: supervision [P] ([P] superintendent, [P] project manager, the single-trade row),
toilets [P], office [P], water [P], mobilization [P] = **[P]**; the table at site and
utilities ([P]): supervision [P], toilets [P], power [P], mobilization [P]; **supervision
+[P]%**.

Run B (C20 crews, C21 overlaps):

| Activity | Lines | Labor h | Crew | Crews | Working days | Start wk | End wk | Float d | Critical |
|---|---|---|---|---|---|---|---|---|---|
| Procure: 33 underground utilities (4 wk) | | | | | 20 | 0.0 | 4.0 | 2 | |
| 31 Earthwork: clearing (Sitework) | 1 | 65 | 1.3 | 1 | 6.5 | 0.0 | 1.3 | 0 | ★ |
| 31 Earthwork: earthwork (Sitework) | 42 | [P] | 5.5 | **3** | 26.1 + 1 passive | 0.3 | 5.5 | 0 | ★ |
| 33 Utilities: underground utilities (Utility) | 6 | 641 | 6.0 | 1 | 15.0 + 1 passive | 4.3 | 7.3 | 0 | ★ |
| 03 Concrete: site concrete (Concrete) | 1 | 0 | 2.0 | 1 | 0.0 + 3 passive | 6.5 | 6.5 | 0 | ★ |
| Punch | | | | | 5 | 6.5 | 7.5 | 0 | ★ |
| Close-out | | | | | 15 | 7.5 | 10.5 | 0 | ★ |

Field 36.6 days = 8 weeks + 4 → **9 field weeks**; substantial 9, final 12; peak headcount 22.4. The cap rule alone
added the crews (78.3 ÷ 30 → 3); the script printed a target of 21 weeks from the [band] row, which is the wrong
band for [P] (the right target is 17 × [P] ≈ 13 weeks) and changes nothing here because 9 weeks is under both.
General requirements at W = 13: supervision [P], toilets [P] (2 units at 22 people), office [P],
water [P], mobilization [P] = **[P]**; **supervision +[P]%** against the table.

### 20.3 What the trial says

1. **Coverage is the first thing the tab must show.** Half the office's priced cost and most of the site job's
   lines have no hours and no production, so the schedule is built on what has hours; the unscheduled list is the
   user's to-do (type days, or leave out), and its length on real projects decides whether the tab is useful.
2. **One crew per trade is wrong on a site job** (78 days of earthwork on one crew); the cap rule fixed it with no
   target needed. On the small building nothing changed. The founder's C20 point stands and the proposed rule is
   the one to adopt, with the typical-duration target as the second lever.
3. **C21 changed nothing here** because the chains were short; it matters on the founder's 50-day example (§5.3)
   and on large jobs. Its effect is bounded (5 to 15 days), which is the argument for it.
4. **Procurement drove the small building's critical path**, which is fix 13's case: the bars must be removable
   and named.
5. **The general requirements the schedule prices are far above the table on small jobs** (+100% and +154% to
   +370% on supervision) at §7.1's shares, which is §7.1's finding from the other side: the shares or the table
   give, and the founder decides which.
6. **The data the trial lacked:** crew sizes came from the crew book's default crews (the `production_rate` column
   of the crew book is empty in the live release: [P] scope-map rows, all null), so every "production" duration
   came from the lines' own spreads and components; the crew book cannot yet give a duration on its own.
7. **Test-data quirks, not model findings:** drywall lines on a site job, a cleanout with a crew and no
   classification, a site-concrete line with a crew and no hours, a 15-foot concrete line as a whole stage.

---

## Appendix A. Rule table draft: building jobs, our CSI template (for the founder's review)

Kept privately (D-1619): the building jobs' stage and lead-time rule table is data. See `.private/reference/bid-form/PLAN_full_2027-01-02.md`.

## Appendix B. Rule table draft: site jobs

Kept privately (D-1619): the site jobs' stage rule table is data. See `.private/reference/bid-form/PLAN_full_2027-01-02.md`.

