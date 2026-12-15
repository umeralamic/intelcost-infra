# F54 — Cost components in the measurement dialog

Decision: D-1494 (the founder, 2026-12-15). Estimate: about 16 h with the checks.

## Problem

A measurement's cost components can be added only after the item exists, from the Estimating tab or the Takeoff
panel's right-click menu. The measurement dialog (Linear, Segment, Area, Count) has Sub-items but no costs, and a
component's formula cannot insert the measurement's named dimensions or This measurement values, or make a variable.

## Solution

A Cost Components section under Sub-items in "Name this … Measurement" and Properties. Create component opens a kind
picker (Labor, Material, Equipment, Subcontract, Disposal, Other); the pick opens that kind's own dialog, one
component per dialog. In create mode the components are drafts written when Create makes the item.

## Blocks

| Block | What | Where | Done when |
|---|---|---|---|
| A | One shared Insert menu (Values, Derived, Dimensions, Variables) and New variable… for the sub-items editor and the component formula field | app: `features/takeoff/items/SubItemsDialog.tsx` (InsertMenu, New variable form) moved to a shared module; `features/estimate/CostFormulaField.tsx` uses it | A component formula inserts `{Wall Height}` (stored `{dim:dN}`) and a variable made from the menu; the sub-items editor unchanged |
| B | The kind Other: quantity × unit price | api: `features/estimate/schemas.py` kind Literal; app: `lib/estimate/components.ts` kinds, labels, modes; `componentDraft.ts` glyph; ComponentDialog body; reports, summaries, Excel export, assembly templates | An Other component prices qty × unit price in the Estimating tab, its report and the Excel workbook |
| C | The Cost Components section and the kind picker; edit in Properties | app: `MeasurementDialog.tsx`, new `features/estimate/CostKindPicker.tsx`, `ProjectTakeoff.tsx` (componentEditor wiring) | Properties lists, adds, edits and deletes an item's components |
| D | Drafts in create mode, QTY default in the measurement's unit, the equipment note | app: the measurement draft type; the four create paths in `ProjectTakeoff.tsx` (first shape, `makeUnmarkedItem`, `createManualItem`, Auto Count); the discard guard | Drafts land on the new item once, on every path; Cancel discards them |
| E | Copies keep the components | app and api: the toolbar Copy (paste), Duplicate item, every item duplicate path | A copied measurement carries its components as new records |
| F | A dimension a component formula uses cannot be deleted | api: `features/takeoff/dimensions.py` usage, its callers | The api refuses, naming the component |
| G | Quantity table rows | infra: `quantity-table.sh` inputs | Four tools: the section total equals the Estimating tab's for the item, a dimension formula and a new-variable formula included |

After each block: the gates, the quantity table, then one browser check on a throwaway copy (D-1321 setup recorded).

## Browser checks the feature must pass (besides each block's own)

- **Delete leaves no orphans:** a measurement with components deleted; the Estimating tab shows none of its component
  rows, lines or totals (nothing left under another host or ungrouped). The api already cascades
  `takeoff_cost_component` from the item.
- **Undo brings them back:** Undo after that delete restores the measurement with every component (same kinds, names,
  formulas, quantities, totals) and the Estimating tab's total returns to its value before the delete. The item
  snapshot (`features/takeoff/snapshot.py`, D-73) already captures `takeoff_cost_component`; the check proves it,
  including components made as drafts on Create.

## Out of scope

Cost components on each draft sub-item (sub-items keep theirs in the sub-items editor). Kinds beyond the six.
