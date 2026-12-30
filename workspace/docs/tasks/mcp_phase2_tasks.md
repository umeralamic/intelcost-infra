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

**The third piece, change sets (D-1572; D-1551, D-1569; plan §9.1, §9.6, §9.7), built 2026-12-30.** An AI app connected
with "View and suggest changes" proposes a set of changes to a project's estimate; nothing is applied until a person
accepts it in IntelCost, change by change, and an accepted change can be undone. Migration `d1572b7c3e90` (schema only:
`agent_change_set`, `agent_change`) was applied first and run on the bench 18:39:55–18:40:06 UTC (founder fingerprint
`575fb1ea471f2be8`, 18 projects, identical before and after); the api code followed in two applies, 19:41:18–19:42:04 UTC
(20 files; check `b45f42db7a6b72394667`) and 20:03:21–20:03:58 UTC (the app list route returns each set with its changes,
D-1572 5; check `86c1acac3592c6771dd4`: ruff 0, format 0, mypy 0, heads 1, imports 0, contract 0 with 23 tools at 1.1.0),
the api answering 200 after each; the app at 19:46:31 UTC (3 files; check `3e8465e723e7b37ee44b`, tsc 0, eslint 0).
Formatting and the contract rewrite ran once in a throwaway container of a scratch copy (19:33:37–19:36:15 UTC), never
on the host. Built: `app/features/agent/changes.py` (propose checks every change now: target, bid package against the
set's scope, formula, unit, references, the capability the accepter needs; accept through the command layer and the
assembly service; reject; undo from each change's before; `history.VIA` so the rows name the app, the grant, the set and
who proposed it); tools 24 `propose_estimate_changes`, 26 `list_change_sets` (no status lists every state, newest first)
and 27 `withdraw_change_set` on the `intelcost.write` scope (a View only grant lists none of them; `suggest_off` until the
owner's switch; 500 changes a set, 20 pending sets a project, 30 writes a minute; realtime `agent.change_set.changed`);
the routes `…/project/{p}/agent/change-set` (list, pending by default, a status or `all`, each set with its changes;
read; accept, reject, undo, all-or-nothing on the set when no changes are named); the consent page's Access choice (View
only first) and Settings › AI agents' "Allow suggested changes" switch; audit actions for the switch and the decisions;
guide topic `changes`; contract 1.1.0. **Drive `drives/qt-changes-d1572.py`** (its `quantity-table.sh` line waits for the
founder's yes, D-1563): run 1 at 19:57 UTC 37 checks, 2 wrong (the tool lists every state without a status, so the drive
now asks `pending` and checks the newest-first list; the app list route returned sets without their changes, fixed in
the second api apply); run 2 at 20:04:25–20:05:15 UTC **38 checks, 13 MCP calls, all right**; `drives/qt-mcp-d1550.py`
now expects the contract's read tools for a View only grant. QT `QT_OWNER=D-1572 ./quantity-table.sh` from 20:06 UTC
against the applied tree, without the new line: 20:06:39–20:28:19 UTC, exit 0, 0 failure lines, 51 sections right (the
MCP rows: 278 checks on 143 items, 124 MCP calls), pass stamp `qt-05e42c97d139`.
**Smoke by hand through Claude Code against the bench (hard rule 8, D-1550; the guarded browser, D-1467, D-1473; setup
recorded per D-1321; 20:06 to 20:21 UTC; 0 refusals):** api tree `b584ec5` plus the 20 files above, app `22633a7` plus
the 3 files, bench database `d1572b7c3e90`.
  - Throwaway `fx.equip.20261230200631@bench.intelcost.io`, workspace `fx.chg.20261230200631`
    (`ac89e88c-2c0d-4108-9a38-2e9df1f6a7e1`), project "zz change-set smoke D-1572" (`3a277a32-3cb6-4e7c-a565-0c0f61eed898`)
    with one blank 8.5 × 11 in page (`8621551f-1ca1-451e-b367-a3b114097a78`) at 0.1 ft per point and two SF rectangles of
    the drive's `RECT` (290.8224 SF each): "Slab on grade" (`d4fb774f-11b9-4376-86e8-e26a5796d521`) and "Paving"
    (`90b51434-8142-4b73-b2a8-4899518c0835`); CSI nodes 01 and 01.01 (seeded on first read).
  - Settings › AI agents: "Allow AI apps" through its dialog (20:12:57 UTC); "Allow suggested changes" left off; the
    connected app listed afterwards as "Claude Code · View and suggest changes". Passed.
  - Claude Code 2.1.358: `claude mcp add --transport http -s local intelcost-d1572 http://localhost:8000/mcp`, then
    `claude mcp login intelcost-d1572 --no-browser` in a node-pty (its own 5-minute limit: the first attempt timed out
    while the switches were being set; the second ran 20:13–20:14 UTC). The authorization URL asked `scope=intelcost.read`
    (the 401 challenge's scope); the consent page "Allow Claude Code?" showed the Access choice with View only selected,
    "View and suggest changes" picked, the workspace ticked, Allow → the CLI's callback on port 49077 → "Authenticated";
    `claude mcp list` Connected. Passed.
  - `claude -p … --tools "" --allowedTools mcp__intelcost-d1572`: `get_account` → access `suggest`, the workspace usable,
    `suggest_allowed` false, `writes_per_minute` 30, server 1.1.0 (20:15:27). `propose_estimate_changes` (classification
    01.01 on the slab; sub-items "Vapor barrier" `parent * 1.1` SF and "Edge form" `perimeter` LF with classification 01)
    → refused `suggest_off`, naming the owner and Settings › AI agents (20:15:45). The switch turned on in Settings
    (20:16:20); the same call → set `07a69371-8f14-43d0-9082-b2f893c32133` pending, 2 changes, bid package Base Bid,
    capability `canEditTakeoff`, no flags (20:16:55); the slab unchanged while pending (no classification, no sub-items,
    1 history row). Passed.
  - Accept through `POST …/agent/change-set/07a69371…/accept {}` from the page (the Review AI work screen is the next
    app piece; 20:17:31): accepted, done 2, skipped 0, kept_machines 0; the slab classified 01.01 with sub-items Vapor
    barrier 319.90464 SF and Edge form 68.4 LF (the perimeter of 18.36 × 15.84 ft); one new history row `edited` with
    `via` {app Claude Code, grant, change, change_set, proposed_by} (a sub-items save records no row on the hand path
    either, `takeoff/commands.py set_sub_items`). Passed.
  - A second set by the project's name on Paving (`882e5455-7f6f-450f-8949-bd10e583f762`, 20:17:45);
    `withdraw_change_set` twice → withdrawn, the second call the same answer (20:18:45). Undo through `POST …/undo {}`
    (20:18:56): undone, both changes undone by the member, the slab back to no classification and no sub-items, a new
    `via` row with the before and after swapped. `GET …/agent/change-set` (pending by default) → none;
    `list_change_sets(project)` → [882e5455 withdrawn, 07a69371 undone], total 2; `list_change_sets(change_set)` → the
    two changes `undone` with `decided_at`. The switch turned off in Settings → toast "Suggested changes are off in this
    workspace." (20:20:26). Passed.
  - Cleanup: `claude mcp remove intelcost-d1572 -s local` (from the scratch folder it was added in), the throwaway purged
    by name, the screenshots deleted.
**Commits:** api `f17dd91` (`gate-commit.sh api --owner D-1572`, 20:30:00–20:31:02 UTC: ruff, format, mypy, one head,
contract 23 tools at 1.1.0, all 0; pass stamp `api-07cd038bfe2c`), app `3926314` (`gate-commit.sh app`, 20:31:35 to
20:42 UTC: lint, typecheck, build all 0; pass stamp `app-6441831cc1a4`), both on `umer-dev`, **to go with the next push**;
before that push the day's migrations `d1571a4e8b20` and `d1572b7c3e90` are folded into one file (down_revision
`d1559f58a0c1`; the bench downgraded to the pushed head, then upgraded on the merged file; D-851) and
`migration-proof.sh` runs. MCP impact: new tool (3: `propose_estimate_changes`, `list_change_sets`,
`withdraw_change_set`); contract 1.1.0.
The rest of Phase 2 (proposed assemblies, runner v0 and `worker-agent`, Review AI work, the `founder-active.sh` fix as a
diff first) follows in the plan's order after that.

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

Done: `mat_key` and where-used (D-1571), change sets with the consent's access choice and the owner's switch (D-1572).

1. Proposed assemblies (D-1568): pending rows, `propose_assembly`, `get_assembly`, `list_assemblies` with sub-items.
2. Runner v0 and `worker-agent`: `get_estimate_summary`, `preview_estimate_changes`, `run_calculate`.
3. Review AI work (the app): the review screen over the change-set routes (list, read, accept, reject, undo), grouped by
   bid package (D-1569), the `via` shown in an item's history.
4. The `founder-active.sh` fix (D-1565: any `/mcp` request counts as founder activity), shown as a diff first (D-1563).
5. A tester release-notes line for assemblies pricing from price lists; a draft note for Abdullah on the two new staging
   containers (`worker-agent`, `takeoff-runner`), not sent.
6. The `quantity-table.sh` line for `drives/qt-changes-d1572.py`, once the founder has said yes to its diff (D-1563).
