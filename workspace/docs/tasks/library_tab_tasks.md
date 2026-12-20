# F56 — Library tab in the takeoff panel (spec, nothing built)

**Status:** proposed 2026-12-19 (D-1526), awaiting the founder's answers to §7. Nothing is built.
**Asked:** a third tab, `Takeoff | Assemblies | Library`, the one home for reusable building blocks:
labor (rates, crews), materials (workspace prices included), equipment and rentals, subcontract and other
items, and lists people make themselves.

---

## 1. What exists today, and where it lives

| Building block | What there is | Where a person sees it | Where it is stored |
|---|---|---|---|
| **Labor: craft rates** | The project's wage set from the Wage Calculator: national open-shop, wage determination, union, or "Your pay rates"; burden. Rates belong to a project, not to the workspace | Estimating › Wage Calculator; Settings › Wage Calculator (burden, crew settings) | `project_wage_set`, `project_craft_rate`, `project_crew_rate`, `workspace_burden_profile`, `union_agreement*`; national rates in the bucket's `wagecalc` area |
| **Labor: crews** | IntelCost crews (codes, makeups); the workspace's own crews (`W-` codes); crews hidden from suggestions; the crews each classification node suggests | Settings › Crews (`CrewSettings.tsx`); picked inside a Labor component (`CrewRows.tsx`, Add crew / Add craft) | `workspace_crew`, `workspace_crew_member`, `workspace_crew_hidden`, `workspace_crew_map_override`; IntelCost's crews in the bucket |
| **Materials: IntelCost prices** | The quarterly release × the material factor. **Never listed** (D-858 Q14): the api answers one key at a time, for the keys a project uses | Nowhere as a list; the price shows on a component. The admin edits releases in Platform › Material prices | Bucket `materials` area (`app/features/materials/library.py`) |
| **Materials: workspace prices** | A price per material key with supplier, quote ref and date, valid until, links, note | Settings › Material prices (`features/material-prices/PricesPanel.tsx`); "Save as workspace price" in Estimating | `mat_price` (no project), `mat_price_link` |
| **Materials: project prices** | The same, the estimate's own | Estimating › Material prices (the same `PricesPanel`) | `mat_price` (with project) |
| **Custom materials** | A material outside IntelCost's keys: name and sell unit (`custom:<uuid>`) | Made only through Import in Material prices (`ImportPrices.tsx`); then priced like any key | `mat_custom_item` |
| **Order-size tiers** | Order-size thresholds and factors | Material prices › Order tiers | `mat_tier_setting` |
| **Equipment** | 628 national size classes (rental, owned, operated, fuel, transport, production); company values over them; custom classes, activities and production rates; rental extras; earthwork production tiers | Settings › Equipment library (tabs Library, Settings, Earthwork production; `features/equipment-library/`); the Picker inside an Equipment component | Bucket `equipment` area; `eq_override`, `eq_custom_class`, `eq_custom_activity`, `eq_custom_production`, `eq_company_activity`, `eq_production_tier` |
| **My equipment** | The machines the company runs, first in suggestions. A visibility list, never a price | The Library page and the pickers (`MyEquipment.tsx`) | `eq_my_equipment` |
| **Shared machines on a project** | One rental shared by several lines | Estimating | `project_equipment_resource`, `project_equipment_usage` |
| **Subcontract** | Standing subcontractor packages: **a name only**, each tied to classification nodes; a project can override | Settings › Subcontractors (`SubcontractorsEditor.tsx`); Estimating › Packages | `workspace_subcontractor`, `workspace_subcontractor_scope`, `project_subcontractor_override` |
| **Subcontract items** | **None.** A Subcontract component is typed each time (quote amount, or unit rate × quantity) | `ComponentDialog.tsx` | only on the component |
| **Other items** | **None.** The kind Other (permits, testing, survey, freight, allowances; D-1494) is typed each time | `ComponentDialog.tsx` | only on the component |
| **Disposal** | Dump sites: materials taken, fee and unit, distance, hours | Settings › Dump sites (`DumpSitesPanel.tsx`); the project's disposal dialog | `dump_site`, `project_dump_site` |
| **Assemblies** | Templates with sub-items and cost components, folders; the Starter Pack | Takeoff panel › Assemblies (`features/assembly/`) | `assembly_template`, `assembly_child`, `assembly_component`, `assembly_folder` |
| **User-made lists** | **None** | — | — |

**How a component is filled today, by kind:**
- **Labor:** crew picked in the dialog.
- **Equipment:** machine picked in the dialog.
- **Material:** typed by hand. Only Calculate sets a material key.
- **Subcontract, Other:** typed by hand.
- **Disposal:** from the project's dump site.

Nothing is dragged onto an item today. The takeoff tree already drags items, sub-items and cost rows with its own
`dataTransfer` types (`ItemRow.tsx`), so a Library drag is one more type on the same mechanism.

**Already decided:**
- D-287 6 parked the old Library page; this spec replaces that parked idea once accepted.
- D-722 and the materials spec (§3.3) put the equipment and material pages each in one feature folder, so that "a later
  move under Lists" would be a route change. This is that move.

---

> **2026-12-20 (D-1527):** if F57 (material price lists, [material_lists_tasks.md](material_lists_tasks.md)) is accepted, the Materials category shows those lists, and workspace prices and custom materials move into the default list. §1 and §3's Materials rows then read "Price lists".

## 2. The Library tab

### 2.1 Layout (the takeoff panel's width, about 300 px)

```
Takeoff | Assemblies | Library
[ Search library…                    ]
[ All ▾ ]  ☐ Mine only                 ← category filter; "Mine only" = workspace's own and my lists
▸ Labor
    ▸ Crews            My crews · IntelCost crews by division
    ▸ Crafts           this project's rates (read only, from the Wage Calculator)
▸ Materials
    ▸ Workspace prices
    ▸ This project's prices
    ▸ Custom materials
    ▸ IntelCost catalog   names, sizes, units only (see Q1)
▸ Equipment
    ▸ My equipment
    ▸ Library          category › type › size
    ▸ Custom classes
▸ Subcontract
    ▸ Subcontractors   the packages
    ▸ Subcontract items   new (§2.4)
▸ Other items          new (§2.4)
▸ Disposal             dump sites (see Q3)
▸ My lists
    ▸ Pipe crew kit (shared)
    ▸ My testing items (only me)
    + New list…
```

- **Rows** use the takeoff and assembly panels' row style. Each row shows:
  - a kind icon and the name;
  - the unit and price on the right (the resolved price: project, then workspace, then IntelCost; "No price" when
    there is none, never $0);
  - a small source tag: Project, Workspace, IntelCost or Custom.
- **Search** covers every category: name, size, crew or class code, supplier, subcontractor. Hits show grouped under
  their category. The tree expands and collapses with the same "one level" buttons as the other two tabs.
- **A click** on a row opens a short read-only card under it: the makeup of a crew, a price's quote and links, a
  machine's rates. The card has **Edit…**, which opens the editor where that thing lives (§3).
- **Right-click** on a row gives:
  - Add to selected items
  - Add to assembly…
  - Save to list…
  - Edit…
  - Copy name
- New actions go into right-click menus and the existing dialogs, not new toolbar buttons (D-1425).

### 2.2 Adding a Library row to a takeoff item or an assembly, as a cost component

There are four ways in, and all of them make the same component.

1. **Drag onto a shape on the sheet.** The item under the pointer is highlighted while dragging, and the drop adds the
   component to it.
2. **Drag onto a row.** While dragging, hold over the words "Takeoff" or "Assemblies" for half a second and the panel
   switches to that tab.
   - Drop on an item, a sub-item or a folder. A folder gives every item in it the component, as one undo step.
   - In Assemblies, drop on an assembly or one of its sub-items. This makes an assembly component, and items already
     placed never change (today's rule).
3. **Add to selected items** (right-click, or the card's button). This adds to the items selected on the sheet or in
   the Takeoff tab, since the selection stays across the tab switch. It works without a mouse drag.
4. **From the item's own dialog.** In the measurement dialog's Cost Components section, Create component's kind
   picker gains **From library…**. It opens the same list as a picker. The assembly component editor gets the same.

**What a drop makes.** It makes the kind's cost component, built by one pure function
(`lib/estimate/libraryComponent.ts`: library entry + host → component draft; no React, no network, so a worker can
use it too). The quantity defaults to the host's quantity in its unit (F54's rule).

| Dropped | Component | Filled from the Library |
|---|---|---|
| Crew | Labor | Crew makeup at the project's rates. Production rate from a list row if it carries one |
| Craft | Labor | One craft at the project's rate |
| Material (any price level, custom, catalog) | Material | Material key, sell unit, the resolved price with its source and date (snapshot, as Calculate writes it), its wastage and purchase unit |
| Machine | Equipment | Library machine (class, period, mode), with its rental and mob as the library prices it. Hours from production when the item's activity is known |
| Subcontractor | Subcontract | The package's name; quote amount empty |
| Subcontract item | Subcontract | Unit rate × quantity, or the quote amount; the subcontractor |
| Other item | Other | Unit price × quantity |
| Dump site | Disposal | The site's fee and unit |
| List row | Its own kind | Everything the row holds (§2.3) |

**Done at once, or the dialog first (Q6).**
- When the component prices completely, it is created at once. A toast says "Added Pipe crew to 3 items" with Undo
  and Edit.
- When a figure needed to price is missing, the kind's dialog opens filled in, with that field in focus. Examples: a
  crew with no production rate, a material sold in tons on an SF item with no conversion, a subcontractor with no
  quote.
- Nothing is ever added at $0 without saying so.

**Who may do it.** Whoever may add cost components today. On a read-only plan or seat, the tab opens for browsing
only.

### 2.3 Lists people make ("My lists")

- **Create:** right-click My lists › New list…, or the "+ New list…" row. It asks for a name and who sees it:
  **Only me** or **Everyone in the workspace** (Q7). A list can be renamed, duplicated, made shared or private
  again, and deleted (to Trash, restorable like other workspace items).
- **A row is one of two things:**
  - **A link to a Library entry:** a crew, a material key, a machine, a subcontractor, a subcontract or other item,
    a dump site. It always shows that entry's current price. Change the workspace price and every list showing it
    follows, so a price lives in one place.
  - **A ready component:** a full cost component with its own figures and an optional quantity formula on the host
    (`QTY*1.1`, `Area/9`), for things like "Concrete testing allowance, $1,500 lump sum" or "Pipe crew at
    280 LF/day". It is made with the same component dialog, without a host.
- **Adding rows:**
  - drag any Library row into the list;
  - **Save to list…** on a Library row;
  - **Save to list…** on a cost component's right-click in the Takeoff tab;
  - **Add row…** in the list's menu (the kind picker and its dialog);
  - **Import CSV** (kind, name, unit, price, quantity formula).
- Rows can be dragged into order.
- **Using a list:** drop a whole list onto an item to add each of its rows as a component, as one undo step. Or drop
  rows one at a time.
- **Shared lists:**
  - Every member sees them and can use them.
  - Their creator and anyone who may manage the workspace library (`canManageWorkspaceLibrary`, as the equipment
    library already uses) may edit them (Q5).
  - Changes reach open tabs live, as other workspace data does (D-13).

### 2.4 The two new kinds of entry

**Subcontract items** and **Other items** are the workspace's own priced entries. Each has a name, unit, unit price
(or a lump sum), and an optional subcontractor (for subcontract items), supplier, quote ref and date, valid until,
links and a note. They are the same fields as a material price, so one editor and one expired-quote rule ("Quote
expired", in Needs attention) cover both. They are edited in the tab (Edit…) and in Settings › Library (§3).

---

## 3. What moves into the Library, and what stays

**The rule.**
- The Library tab is where a person finds and uses a building block.
- The full managers that need a wide page stay as pages: the equipment grid and its detail, crews by classification,
  imports. They are regrouped under one Settings group, **Library**, with exactly the tab's names.
- Each thing has one home and one name. Every other place opens that home.

| Today | After | Name everywhere |
|---|---|---|
| Settings › Crews | Settings › Library › **Labor** (the same page) | "Crews" |
| Settings › Wage Calculator, Estimating › Wage Calculator | **Stay.** Rates are the project's; the tab shows them read only under Labor › Crafts, with "Change in the Wage Calculator" | "Wage Calculator" |
| Settings › Material prices (prices, custom materials, order tiers, import) | Settings › Library › **Materials** (the same page). Custom materials also get a plain "Add custom material" (today only by import) | "Workspace prices", "Custom materials", "Order tiers" |
| Estimating › Material prices (the project's) | **Stays** as the same dialog, renamed to match the tab | "This project's prices" |
| Settings › Equipment library (Library, Settings, Earthwork production) | Settings › Library › **Equipment** (the same page and tabs) | "Equipment"; "My equipment" unchanged |
| Settings › Subcontractors | Settings › Library › **Subcontract** › Subcontractors (the same editor), plus Subcontract items | "Subcontractors", "Subcontract items" |
| (none) | Settings › Library › **Other items** | "Other items" |
| Settings › Dump sites | Settings › Library › **Disposal** (Q3) | "Dump sites" |
| (none) | Settings › Library › **My lists**, the same lists as the tab | "My lists" |
| Takeoff panel › Assemblies, the Starter Pack | **Stay.** An assembly is a takeoff template, not a cost building block. Library rows drop onto assemblies | "Assemblies" |
| Platform › Material prices (admin releases) | **Stays** (platform, not workspace) | unchanged |
| Burden, markups, wastage, sales tax, bid rates | **Stay** in Settings and Estimating: they are settings, not building blocks | unchanged |

- **Old addresses:** `/settings/crews`, `/settings/material-prices`, `/settings/equipment`, `/settings/subcontractors` and `/settings/dump-sites`
  redirect to their new places under `/settings/library/...`.
- **Text:** every help line and tooltip that names the old pages is updated in the same block.

---

## 4. Blocks

| Block | What | App | Api | Days |
|---|---|---|---|---|
| **L1** | The tab and browsing: the third tab word; the tree, search, category filter, cards; fed by today's endpoints (crews, workspace crews, prices, custom materials, equipment library and My equipment, subcontractors, dump sites, the project's craft rates); IntelCost catalog names if Q1 is yes | `features/assembly/PanelToggle.tsx` (`"library"`), `features/library/{LibraryPanel,LibraryTree,LibraryCard,api,hooks}.tsx`, `pages/ProjectTakeoff.tsx` (the third panel) | `features/materials/routes.py` + `library.py`: `GET /api/materials/catalog` (key, name, size, unit; no prices) only if Q1 is yes | 2.5 |
| **L2** | Adding: the drop on shapes and rows, the tab switch on hover, Add to selected, From library… in the kind picker and the assembly editor, the done-or-dialog rule, one undo step for many items | `lib/estimate/libraryComponent.ts` (pure), `features/library/dropTarget.ts`, `features/takeoff/components/ItemRow.tsx` (a library drag type), the canvas drop on a shape, `features/estimate/CostKindPicker.tsx`, `features/assembly/TemplateComponents.tsx` | today's component create (one call per item), plus a batch create if many items make it slow | 3 |
| **L3** | Subcontract and Other items: table, CRUD, the editor, "Quote expired" | `features/library/ItemEditor.tsx`, `pages/SettingsLibraryOther.tsx` | new `features/library/{models,schemas,service,routes}.py`; table `library_item` | 2 |
| **L4** | My lists: lists and rows, link or ready-component rows, Save to list… (Library rows and the Takeoff tab's cost rows), reorder, CSV import, sharing and edit rights, live updates | `features/library/{Lists,ListEditor,ImportList}.tsx`, the cost row's right-click in `ProjectTakeoff.tsx` | tables `library_list`, `library_list_row`; routes; realtime events | 3 |
| **L5** | Settings regroup and renames: the Library group, redirects, "This project's prices", "Add custom material", the help text | `App.tsx`, `pages/settings-pages.ts`, the settings pages' titles, `PricesPanel.tsx` | the custom-material create route exists already (today used by Import) | 1 |
| **L6** | Proof: gates, full QT plus new rows (a component made by a drop prices to the cent as the same component made in the dialog, for each kind), a smoke on a throwaway copy with each way in | infra QT rows | — | 1 |

**Total: about 12.5 working days (±25 %: 9.5 to 15.5).** Order: L1 → L2 → L3 → L4 → L5 → L6. L1 + L2 are usable on their
own (browse and drop what already exists) after about 5.5 days.

**Migration: yes, one file**, schema only:
- `library_item`: workspace, uuid, kind subcontract or other, name, unit, unit price or lump sum, subcontractor,
  supplier, quote fields, note, links as JSON.
- `library_list`: workspace, uuid, name, owner, shared, position.
- `library_list_row`: list, position, and either a link (kind and key) or a component payload (the cost component's
  fields as JSON), plus a quantity formula.

There are no reference rows and nothing in the bucket changes (hard rule 15). Existing tables are not altered; the
renames are labels and routes only.

**Not in this spec:** importing a list from a supplier's price file, list versions or history, per-project list
copies, and AI suggestions.

---

## 5. Risks

- **The panel's width.** Equipment's category › type › size tree is deep. The tab shows My equipment first and search
  across the library, and leaves the grid view to Settings.
- **Dropping on the sheet** needs the canvas hit test during a drag. The hover highlight already exists; the risk is
  frames while dragging over a large sheet. It will be checked in L2's smoke.
- **Q14** (the materials catalog list) protects the price dataset. Listing names only keeps prices one key at a time.

## 6. Proof plan

The proof follows the standing rules:
- the gates;
- the full QT, with L6's new rows: each kind's drop prices exactly as the dialog;
- one smoke on a throwaway copy, with its setup recorded: browse and search each category, the four ways in, a folder
  drop with one undo, an assembly drop that leaves placed items alone, a shared list seen from a second throwaway
  member, a viewer seat read only.

## 7. Questions for the founder

| # | Question | Recommendation |
|---|---|---|
| Q1 | May the tab list IntelCost's material catalog by name, size and unit (no prices; a price only for the row picked or dropped, one key at a time)? D-858 Q14 says defaults are never listed. | **Yes, names only.** Without it, a material can come only from the workspace's or project's own prices |
| Q2 | Regroup Settings into one **Library** group with the tab's names (Crews, Materials, Equipment, Subcontract, Other items, Disposal, My lists), old addresses redirected? | **Yes**, so nothing has two names |
| Q3 | Dump sites as a **Disposal** category in the Library? | **Yes**: it is a cost kind with a reusable entry |
| Q4 | Labor rates: show the project's craft rates read only, with the Wage Calculator staying their home? | **Yes**: rates are per project and the Wage Calculator owns them |
| Q5 | Who edits a shared list: its creator and library managers? | **Yes** |
| Q6 | A drop missing a figure needed to price opens the dialog filled in (rather than adding it marked "Missing")? | **Open the dialog** |
| Q7 | Lists both private (Only me) and shared? | **Both**, private by default |
