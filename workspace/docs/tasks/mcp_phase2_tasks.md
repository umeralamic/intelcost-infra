# F58 Phase 2: estimating writes (the command layer and the assembly service first)

**Status:** the first push is built on the api's `umer-dev` (2026-12-30): the command layer and the assembly service,
routes thin, no new behaviour, no new tool, no `mat_key`, no migration. **Committed as api `82b6165` (through
`gate-commit.sh api --owner D-1569`: ruff, ruff format, mypy, one alembic head, contract 20 tools at 1.0.0, all 0; pass
stamp `api-6129136679c0`) and pushed to `origin/umer-dev` at 16:52 UTC on the founder's word** (first the migration proof
`migration-proof.sh --owner D-1569`: scratch database to head `d1559f58a0c1`, `alembic check` clean, one head, the bench
at head, schema 6124 lines and 0 differ, stamp `migproof-6129136679c0`; then `gate-push.sh api`, which reused the
commit's gate pass). The bench serves this tree since the apply at 15:31 UTC.
**Owed: the founder's hand test of this push** (the 10 steps of the 2026-12-30 report: assemblies, sub-items and cost
components on his own test project, "zz MCP test (founder) - keep") **is still to be done, and must be done before any
staging promotion that includes api `82b6165`.** Every report reminds him until he says it is done.
MCP impact: none.

**The second piece, `mat_key` on assembly components and where-used (D-1571; plan §9.4 items 1 and 2), built
2026-12-30.** Migration `d1571a4e8b20` (schema only, additive: `assembly_component.mat_key`, `mat_manufacturer`,
`mat_locked`; `takeoff_item.applied_assembly_uuid` with an index) was applied first and run on the bench at 17:31 UTC
(founder fingerprint `575fb1ea471f2be8`, 18 projects, identical before and after); the api code followed at 17:40:52 UTC
(answering again 17:41:31), the app at 17:42:04. An assembly component keeps its price-list pick; the assembly editor's
material dialog offers the picker, narrowed to the assembly's classification node, worded "Priced where the assembly is
applied"; a pick is resolved by the server with no project (key, manufacturer, lock, and the workspace's price as the
frozen fallback); apply and Seed from… price a keyed component through the project's order with its basis and snapshot,
an unkeyed one exactly as before; apply keeps the template's uuid on the item; `GET …/assembly/{uuid}/usage` counts
where-used by project, exact by uuid and approximate by name for items placed before. Gates: api-apply checks passed
(`9faaaedadb0fb5c3c8d2` migration, `5f0c48f06589f8a99502` code), app-apply check `75613ea4ca5afc360566`; QT `QT_OWNER=D-1571 ./quantity-table.sh` exit 0, no failure lines, 47 sections right, stamp `qt-7a849d3ed3de`; **api
`b584ec5`, app `22633a7` on `umer-dev`, to go with the next push.** Smoke (guarded browser, 0 refusals, 17:33 to 17:48 UTC):
throwaway `fx.equip.20261230173344`, workspace `fx.mat.20261230173344` (`52cafef0`), a copy of the 3D test project
(`ae321272`); "Exterior Wall" (LF, node 09.01) saved as the assembly "D-1571 smoke wall" (`72ffbd1a`) and applied by the
old code to "Wall Type B" (name stored, no uuid); after the apply, Assemblies › Costs… › Material › the picker ("Narrowed
to 09.01, the nodes under it and above it"), search "aggregate", the IntelCost material "Aggregate base, delivered" (per
TON), Use this material, "Picked: Aggregate base, delivered. Priced where the assembly is applied.", Add: the template
component carries `mat_key` `aggregate_base`, unlocked, `unit_price` 26.77 (IntelCost's price with no project); Link
assembly on "Exterior Wall (2)" (sheet A101): toast "Linked D-1571 smoke wall · 3 sub-items added, rates copied.", the
item's component priced 27.5728 (26.77 × the project's location factor 1.02999, ZIP 10005), `price_source` intelcost,
`price_basis` "IntelCost price · Q4 2026 · grade A", release Q4 2026, `sell_unit` TON, the snapshot kept, the panel row
"Aggregate base, delivered 153.21 TON", history `assembly_linked`; `applied_assembly_uuid` set; usage before the link
items 1, approximate 1; after it items 2, projects 1, approximate 1. Not driven: a key the order cannot price (every
IntelCost key is priced), a manufacturer-locked pick (no price list in a fresh workspace), Seed from… (the same
`copy_host_components` path as apply). MCP impact: none.
The rest of Phase 2 (change sets, proposed assemblies, runner v0 and `worker-agent`, Review AI work, the
`founder-active.sh` fix as a diff first) follows in the plan's order after that.

**Plan:** [MCP_AI_APPS_PLAN.md](MCP_AI_APPS_PLAN.md) §8.4 (this push), §9 (the rest of Phase 2). **Decisions:** D-1557 as
D-1567 scoped it (the command layer first, as its own push), D-1568 (the assembly service comes first), D-1569 (change
sets may cover the whole project or several bid packages; plan only). **Phase 1's record:**
[mcp_phase1_tasks.md](mcp_phase1_tasks.md).

## Scope of the first push

- **`app/features/takeoff/commands.py` (new).** `update_item` (the fields a route lets a person change, the replay
  check of D-501 and the `EDITED` history row), `set_sub_items`, and the lookups and notices the routes shared:
  `uuid_of` (the request memo), `sheet_of`, `announce`, `tree_changed`, `code_folders` (D-59) and `crews_follow`. Each
  command does exactly what its route did on 2026-12-30, in the same order; the presence claim (D-32) is its first
  statement, so a later change-set accept meets the same rule.
- **`app/features/estimate/commands.py` (new).** `may_price` (the pricing gate, `PRICE_REFUSED`), `component_changed`,
  `add_component`, `update_component`, `delete_component` (both the plain delete and the last-material choice of
  `/remove`), `set_spread`, `delete_spread`. Two modules, one per feature, so takeoff never imports the estimate's
  internals (a deviation from §8.4's single-module wording, recorded there).
- **`app/features/assembly/service.py` (new).** Every function of the old `assembly/routes.py`, lifted as it was, with
  `(workspace, session, ...)` arguments: library, save-as, update, children, template costs, template components,
  equipment links, delete, starter, copy to mine, apply (announcing through `takeoff.commands.announce`, not the
  takeoff route's private helper; the `ASSEMBLY_LINKED` history row kept), copy costs, folders.
- **Routes.** `assembly/routes.py` is the router and thin calls (same paths, response models, docstrings and messages);
  `takeoff/routes.py` and `estimate/routes.py` call the commands, with `_uuid_of`, `_tree_changed`, `_announce`,
  `_may_price` and `_component_changed` kept as aliases so the other routes are unchanged.
- **Not in this push:** the geometry commands (they wait with AI takeoff, D-1567), any tool, any contract change (the
  contract gate reports 20 tools at 1.0.0), any migration.

## Checks (2026-12-30)

- **Local ruff** (0.17.4, the image's pin) format and check on the six files: clean.
- **`api-apply.sh check`** 15:27:50–15:30:55 UTC: founder quiet; ruff check 0, ruff format 0 (381 files already
  formatted), mypy 0 (357 source files), alembic heads 1 (`d1559f58a0c1`), imports 0 (main, the Celery app and 12
  included modules), contract 0 (20 tools at 1.0.0).
- **`api-apply.sh apply`** at 15:31:30 UTC: 6 files, 0 removals, applied 15:31:34; the api answered again (200) at
  15:32:16. **Reload window 15:31:34–15:32:16 UTC** (the two `KeyboardInterrupt` tracebacks in the api log at 15:31:37
  are the watchfiles restart interrupting an import mid-reload, as every reload does; the api came back on its own).
- **Quantity table:** `QT_OWNER=D-1569 ./quantity-table.sh` 16:01–16:06 UTC against the applied tree: exit 0, 0 FAIL
  lines, every row block "equal and right" (the MCP rows included: 143 items through the takeoff routes read back
  through `list_takeoff_items`), pass stamp `qt-7a849d3ed3de`.
- **Smoke in the guarded browser** (D-1467, D-1473; setup recorded per D-1321), api tree `881a1d2` plus the six files
  above, app `3e9c1f9`, bench database `d1559f58a0c1`:
  - Throwaway `fx.equip.20261230153311@bench.intelcost.io`, workspace `fx.cmd.20261230153311`
    (`fbce7da3-69fb-4ff6-8f47-7f30a34ed1a6`), the 3D test project copied in by `drives/copy-3d-test.py` at
    15:33:59–15:34:31 UTC (120 items, counts equal) as project `7cf20064-fe2d-40a6-a114-c32ec7e3f208`; sheet C-200
    (`e97452f4-cf2a-47a8-8879-d1e8fff430c9`, scale 1" = 30').
  - **Save as assembly:** MH-1 → "D-1569 smoke MH" (`6ea6751b-38ab-4635-875e-04a894e6b5b7`, count, EA, 0 sub-items,
    filed under DIV 33 › Sanitary Sewer). Passed.
  - **Assembly editor:** Add sub-items… "Frame and cover", `PARENT * 1`, EA (children 1); Costs… Material "Precast
    riser" at $250 (template component), Unit Labor Hrs 0.5 and Per Hour Wage 40 (template costs). Passed.
  - **Apply:** "Use on sheet" with the assembly armed, one click on C-200 → item "D-1569 smoke MH"
    (`0bcf9de1-c62e-48ac-9a4b-aa269cc118ac`, 1 EA) with `applied_assembly` set, sub-item "Frame and cover"
    (`25489657-8714-4ff1-b71c-b11b95d21d6e`) and the "Precast riser" component copied (`14fb2518-…`). Passed. (Link
    assembly on MH-2 was refused `409`: a utility structure is not an estimate line, D-746, the same refusal the old
    route gave; the Link dialog stays open with no message, as before this push.)
  - **Undo:** a second count mark (2 EA, 2 shapes), Undo in the toolbar (1 EA, 1 shape), Stop. Passed.
  - **Item fields (`update_item`):** Properties, name → "D-1569 smoke MH edited". Passed; history row `edited` with
    before and after.
  - **Sub-items (`set_sub_items`):** Manage sub-items: "Frame and cover (edited)" `PARENT * 2` (2 EA), added "Grade
    rings" `PARENT * 3` EA (3 EA; `3d9aa02a-9652-43fb-99fd-3e6533cd26c8`). Passed.
  - **Cost components:** Add cost component › Labor "Set crew", 1 Laborer at $35, production 2 units/hr → total $17.50
    (`4a2a5bcb-be5d-4ef6-aca0-62adef48eae0`; `add_component`); edit its wage to $38 → $19.00 (`update_component`);
    Delete "Precast riser" from Properties › Cost Components, the last-material choice "Clear rates" (`/remove`,
    `delete_component`): the component gone, `unit_material_cost` null, Total Item Cost $19.00. Passed.
  - **Spread:** Add cost component › Equipment (From library) shows "Production on this item"; Production per work day 8
    → spread `prod_per_day 8, EA, user_edited` (`set_spread`); cleared → spread gone (`delete_spread`); 6 → back
    (`set_spread`); Cancel. Passed.
  - **Item history dialog:** Created, Assembly linked (assembly, sub items added 1), Edited (shape added count),
    Edited (shapes removed 1), Edited (name). Passed.
  - **Assembly folders and delete:** New folder "D-1569 smoke folder" (created), Delete folder (gone), Delete assembly
    (library empty). Passed.
  - The api log for the window: no 5xx, no traceback but the reload's; the only 4xx were the two D-746 refusals above
    and this session's own wrong-path probes.
  - The throwaway was purged by name at the end (`drives/purge-bench-accounts.py --only …`).

## Deviations from the plan

- §8.4 named one module, `takeoff/commands.py`, for the component and spread commands too; they live in
  `estimate/commands.py` so takeoff does not import the estimate's internals (recorded in §8.4).
- `update_item`'s replay check (D-501) and `set_sub_items`'s crew follow moved into the commands with everything else,
  so the routes hold no logic; §8.4 listed only history and realtime.

## Left (Phase 2, in the plan's order, after the founder's "push")

1. `mat_key`, `mat_manufacturer`, `mat_locked` on `assembly_component` (nullable, additive migration), carried on save-as
   and apply; where-used (`GET …/assembly/{uuid}/usage`).
2. Change sets (D-1551, D-1569): tables, `propose_estimate_changes`, the accept path through the commands.
3. Proposed assemblies (D-1568): pending rows, `propose_assembly`, `get_assembly`, `list_assemblies` with sub-items.
4. Runner v0 and `worker-agent`: `get_estimate_summary`, `preview_estimate_changes`, `run_calculate`.
5. Review AI work (the app), "View and suggest changes" on consent, the owner's switch wired.
6. The `founder-active.sh` fix (D-1565: any `/mcp` request counts as founder activity), shown as a diff first (D-1563).
7. A tester release-notes line for assemblies pricing from price lists; a draft note for Abdullah on the two new staging
   containers (`worker-agent`, `takeoff-runner`), not sent.
