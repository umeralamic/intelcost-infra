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
**The fourth piece, proposed assemblies (D-1573; D-1568; plan §9.4 items 3 to 6), built 2026-12-30.** `propose_assembly`
(forms `new`, `edit`, `from_item`) makes a pending `assembly_template` row linked to its change: out of the library, of
`list_assemblies`, of Apply and of where-used until a person accepts it through the change-set routes, in the editor if
they like (the editor's writes take a pending row); accept makes it live (an edit replaces the live assembly's content and
keeps its uuid and a kept sub-item's), undo deletes it or restores the content, reject and withdraw delete the row.
Migration `d1573c4a9f10` (schema only: `assembly_template.ai_state`, `ai_change_id`, `proposed_for_id`) was applied
first and run on the bench 21:08:02–21:08:07 UTC (founder fingerprint `575fb1ea471f2be8`, 18 projects, identical before
and after); the api code followed in two applies, 21:33:37–21:34:13 UTC (16 files; check `0494a71215a10a1e4e65`: ruff 0,
format 0, mypy 0, heads 1, imports 0, contract 0 with 25 tools at 1.2.0) and 22:23:03–22:23:52 UTC (17 files; check
`17bb4d8294b0e981f716`, the same gates 0), the api answering 200 after each. Formatting and the contract rewrite ran in a
throwaway container of a scratch copy (the last run 22:12:11–22:15:28 UTC), never on the host. Built:
`app/features/agent/assemblies.py` (the specs, the draft with every check, accept, undo, discard), `agent/checks.py` (the
checks `changes.py` and `assemblies.py` share), `agent/tools/assemblies.py` (tools 21 `propose_assembly` on
`intelcost.write` and 25 `get_assembly` on `intelcost.read`), `list_assemblies` with each assembly's `sub_items` and each
component's `sub_item`, `GET …/assembly/{uuid}` (own, starter or pending; `AssemblyRead.pending`, `proposed_for`),
`assembly/service.py` (`get_template(pending_ok)`, the library filter, `snapshot`, `restore`, `replace_from`, `promote`,
`discard`), `ChangeRead.assembly` (form, name, pending and live uuids), guide topic `assemblies`; contract 1.2.0. **Found in
the smoke and fixed in the second apply:** the guide's formula sentence named `PERIM`, `COUNT` and unit-suffixed numbers,
which the engine does not have, and a component formula reading `QTY` (its host's net quantity, which the app's component
env defines) was refused as an unknown identifier. Now `takeoff/formula.py`'s `FormulaEnv` has `qty` as the browser's
`env.qty` (set only by a component's env; a sub-item's formula still refuses `QTY`), `checks.formula_reads(component=True)`
reads an assembly's component formulas and the formulas a `cost_components` change gives (`changes._formulas_read`; D-1572
read none of a component's), and topics `changes` and `assemblies` share one formula list, the plan §9.4's.
**Drive `drives/qt-changes-d1572.py`** (its `quantity-table.sh` line still waits for the founder's yes, D-1563): the
assembly rows, run 1 at 21:42:54–21:43:47 UTC **73 checks, 28 MCP calls, all right**; the QTY rows added (a component
`ceil(QTY / 8)` pending with the formula kept, `QTY *` refused in an assembly and in a `cost_components` change, `QTY` in a
sub-item refused), run 2 against the fixed api at 22:24:23–22:25:18 UTC **78 checks, 33 MCP calls, all right**. QT
`QT_OWNER=D-1573 ./quantity-table.sh` against the first apply: 21:44:41–22:06:21 UTC, exit 0, 0 failure lines, the
headline `quantity table: 344 rows … passed`, the MCP rows 278 checks on 143 items with 124 MCP calls, pass stamp
`qt-3254557cbb54`; against the fixed api and the extended drive: 22:25:38–22:47:10 UTC, exit 0, 0 failure lines, the
same headline, the MCP rows 278 checks with 146 MCP calls, pass stamp `qt-5225b0386d90`.
**Smoke by hand through Claude Code against the bench (hard rule 8, D-1550; the guarded browser, D-1467, D-1473; setup
recorded per D-1321; 21:46 to 22:28 UTC; 0 refusals):** api tree `f17dd91` plus the files above, app `3926314` (unchanged
in this piece), bench database `d1573c4a9f10`.
  - Throwaway `fx.equip.20261230214849@bench.intelcost.io`, workspace `fx.asm.20261230214922`
    (`61a21243-5f8c-496d-9f8e-8de8e4dc1ee4`), project "zz assembly smoke D-1573" (`7a111d00-ec61-4199-b903-6f2db663b11f`)
    with one blank 8.5 × 11 in page (`b3ec3a7a-c779-4b27-b311-74909819bf3e`) at 0.1 ft per point and two SF rectangles of
    the drive's `RECT` (290.8224 SF each): "Slab on grade" (`abb1b76c-4da4-4030-8e32-ac2557bfb12d`, sub-item "Vapor
    barrier" `parent * 1.1` SF, material component "CMU block" `parent * 1.125` EA picked from the price list) and "Paving"
    (`a0283c6a-03aa-419e-8b36-219fdf4d4275`); price list item "Smoke CMU block" (`56c218f3-70da-4a9e-975c-cb66006ad014`,
    `mat_key fx-smoke-cmu-20261230214922`, 3.25 an EA); CSI nodes 01 and 01.01 (`ea13f511-bbba-4235-80d2-4d5172661b0c`).
  - Settings › AI agents: "Allow AI apps" through its dialog and "Allow suggested changes" on (21:50:45 UTC). Claude Code
    2.1.358: `claude mcp add --transport http -s local intelcost-d1573 http://localhost:8000/mcp`, `claude mcp login
    intelcost-d1573 --no-browser` in a node-pty; the consent page "Allow Claude Code?" with View only selected, "View and
    suggest changes" picked, the workspace ticked, Allow → the CLI's callback → "Authenticated" (21:51:17); `claude mcp
    list` Connected. Passed.
  - Run 1 (21:52:17–21:53:02): `get_account` access `suggest`, `suggest_allowed` true, server 1.2.0; `get_guide
    assemblies`; `propose_assembly` new "Smoke CMU wall D-1573" (sf, classification 01.01, tags, sub-items Block
    `parent * 1.125` EA and Mortar `parent * 0.02` CY, components CMU block with the pick on Block, Mortar mix without a
    price on Mortar, Masons labour without a crew) → set `ec689060-9ff4-41d2-a3b2-7efb4af6d2a3`, pending row
    `d62a0c8c-89b4-4300-855f-08c33e51580b`, flags `missing_price` and `no_crew`, pricing CMU block 3.25;
    `list_assemblies` → none; `get_assembly` by its name → `not_found`. From the page: the pending row reads in full
    (`pending` true, 2 sub-items, 3 components, the `mat_key`), the library empty, `/usage` and `/apply` 404, a `PATCH` of
    its notes 200 (the reviewer's editor write), the app's pending list shows the set with `can_accept` true, the assembly
    brief and the flags; accept → accepted, the row live (`pending` false), the library lists it. Passed.
  - Run 2 (21:55:22–21:56:42): `get_assembly` reads it in full (sub-items with uuids, components with `sub_item` and the
    pick); `list_assemblies` 1 with `sub_items`; `propose_assembly` edit (a new name, sub-items Block, Mortar and Rebar
    `parent * 0.5` LF, components CMU block and Rebar #4 0.85) → set `3011b874-9fb0-48a3-8903-30c4a792af1f`, pending
    `f0d3b7a3-f025-42a1-a784-9c7292594b21`, no flags; `from_item` on the slab "Smoke slab assembly D-1573" → set
    `591a5b9d-8814-42c7-bed2-e221e5bd8ce4`, `priced` true; a sub-item `{ref:abc} * 2` → `invalid_arguments` naming the
    rough measurement; a new count assembly → set `1dd0275f…`, `withdraw_change_set` → withdrawn; `list_change_sets` → 4
    sets newest first. From the page (21:57:22): the pending edit reads with `proposed_for` the live uuid while the live
    assembly is untouched; the withdrawn row 404; accept the edit → the live row renamed with Block's uuid kept, the
    pending row 404; undo → the original name and parts back; accept `from_item` → "Smoke slab assembly D-1573" live with
    Vapor barrier and the keyed CMU block; the library 2; pending sets none. Passed.
  - Run 3a (21:57:55–21:58:13): a new count assembly "Smoke rejected D-1573" → pending; from the page: reject → rejected,
    the row 404; `?status=all` lists rejected, withdrawn, accepted, undone and accepted. The takeoff panel's Assemblies
    tab lists "Smoke CMU wall D-1573" under 01.01 and "Smoke slab assembly D-1573" under Unclassified (21:59:30). Passed.
  - Run 3b (22:08:15–22:08:34), "Allow suggested changes" switched off (22:06:42): `get_account` `suggest_allowed` false;
    `propose_assembly` → `suggest_off` naming the owner and Settings › AI agents. Passed.
  - Run 4 (22:26:31–22:27:26), after the fix, a fresh sign-in (22:26:05) and the switch on again: `get_guide assemblies`
    carries the engine's names and `QTY`; `propose_assembly` with a component `ceil(QTY / 8)` picked from the list →
    pending `e3aefb4c-786a-48f5-a9ca-666ede3d7a99`, priced 3.25, no flags; a component `QTY *` → `invalid_arguments`
    "Unexpected end of formula"; a sub-item `QTY * 2` → `invalid_arguments` "Unknown identifier QTY";
    `propose_estimate_changes` with a `cost_components` add of `QTY *` → `invalid_arguments` on `fields.qty_formula`, and
    of `ceil(QTY / 8)` → pending (flagged `missing_price`, no pick); both sets withdrawn. From the page (22:27:57): the
    withdrawn pending row 404, the library still the two accepted assemblies, no pending set, the slab's components
    unchanged. Passed.
  - Cleanup: `claude mcp remove intelcost-d1573 -s local` (from the scratch folder it was added in), the throwaway purged
    by name after the QT, the screenshots deleted.
**Commits:** api `da15efb` (`gate-commit.sh api --owner D-1573`, 22:47:34–22:48:19 UTC: ruff, format, mypy, one head,
contract 25 tools at 1.2.0, all 0; pass stamp `api-3e0fd78650ce`) on `umer-dev`, **to go with the next push**; the app is
unchanged in this piece; infra: the drive and the mirror in their own commit. Before that push the day's migrations
`d1571a4e8b20`, `d1572b7c3e90` and `d1573c4a9f10` are folded into one file (down_revision `d1559f58a0c1`; the bench
downgraded to the pushed head, then upgraded on the merged file; D-851) and `migration-proof.sh` runs. MCP impact: new tool (`propose_assembly`, `get_assembly`); changed tool (`list_assemblies`,
`list_change_sets`, `withdraw_change_set`: wording and additive output); contract 1.2.0, 25 tools.
The rest of Phase 2 (Review AI work, the `founder-active.sh` fix as a diff first) follows in the plan's order after that.

**The fifth piece, runner v0 and `worker-agent` (D-1574; plan §8.3, §9.5, §9.7, §12.5), built 2026-12-30 and
2026-12-31.** The app's estimate engine runs in Node as the bench service `takeoff-runner`; the api sends it one bundle of
the stored inputs and gets the totals, every line's computed cost and the Needs attention list back, so an AI app reads
the figures the Estimating screen shows. No migration. Built: app `src/runner/` (`server.ts` the `node:http` server, one
request at a time, `GET /health`, `POST /estimate`, `POST /earthwork/recheck`; `estimate.ts` the port of the screen's
pricing sequence; `attention.ts`; `wire.ts` the bundle's wire shapes; `earthwork.ts` the recheck), `tsconfig.runner.json`,
`tsconfig.json`, `tsconfig.app.json`, `vite.config.ts` (one config, the browser build and `npm run build:runner`),
`package.json`, `Dockerfile` (stages `runner-build` and `runner`); infra `docker-compose.yml` (`takeoff-runner` built from
the app repo at target `runner`, `mem_limit 1g`, port 8700 inside the network only, a health check; `worker-agent`
extending `worker` with `-Q agent -n agent@%h`, concurrency 1; `AGENT_RUNNER_URL` on the api and `worker-agent`;
`worker-clone` also takes `agent`); api `app/features/agent/runner.py` (the httpx client, the health probe cached 60 s),
`bundle.py` (the bundle from the same services and readers the routes use; the project's classification system's nodes,
as the screen), `preview.py` (a savepoint the api rolls back, the outbox list restored, the figures as an AI app reads
them), `tools/pricing.py` (tools 28 `get_estimate_summary`, 29 `preview_estimate_changes`, 30 `run_calculate`),
`tools/estimate.py` (`list_estimate_lines` with each line's computed figures, `check_estimate` with the Needs attention
categories and the totals, or `computed_note` when the runner cannot answer), `tools/account.py` (`get_job` names the
Calculate check), `limits.py` (`agent_rate_runner_per_minute`, 12 a grant), `guide.py` (topics `estimate`, `changes`,
`limits`, `start`), `registry.py` and `contract.json` (1.3.0, 28 tools), `worker/tasks/agent.py` (`run_calculate`, the
recheck job: the kept inputs rebuilt, cut, fill and net, `matches_stored`, `stale`, `behind_engine`, `written` false),
`worker/celery_app.py` (the `agent` queue), `main.py` (`/health` carries `runner` and `runner_app_commit` outside the
status), `config.py` (`agent_runner_url`, `agent_runner_timeout`, `agent_rate_runner_per_minute`).
**Saves and windows (UTC, 2026-12-31):** the app through `app-apply.sh` (check passed, tsc 0, eslint 0; applied 00:08:37,
the dev server restarted 00:08:38–00:08:46); the runner image built alone (the fx stack stopped) and `takeoff-runner` and
`worker-agent` started about 00:30, healthy; the api through `api-apply.sh` (formatting and the contract rewrite in a
throwaway container of a scratch copy, never on the host; check `7b7a95713fd6da9c10c9`: ruff 0, format 0, mypy 0, one
head, imports 0, contract 0 with 28 tools at 1.3.0; applied 00:52:07, answering 00:52:57), then the api recreated for
`AGENT_RUNNER_URL` (00:53:27–00:54:03; `/health` `runner: ok`, `runner_app_commit 3926314-dirty`); the fix below applied
through `api-apply.sh` (check `97268f84683a6ecf2295`, every gate 0; applied 01:27:46, answering 01:28:25; `worker-agent`
ready 01:28:17). Founder-active answered quiet before every gated call; `Dockerfile` and `docker-compose.yml` are outside
D-1507's list and were saved with the editor (D-1574 3).
**Proofs (UTC, 2026-12-31).**
- The runner against the grid, by hand (`drives/runner-compare-d1574.py`, new, read-only: the runner's figures for a
  project and its saved Calculates rechecked). On the quantity table project "zz MyEq project" (`6855fea3`, rules 2) at
  01:04: direct cost 714,921.51, bid total 936,954.06 (project rates), 141 items, 118 lines, 11 parents, 280 components,
  45 shared resources; its C-200 Calculate (`v7u2`, 2026-11-04) rebuilt to the stored cut 11,630.0072 and fill 9,613.3815
  CY, `matches_stored` true, not stale, `behind_engine` true (engine 11), 7 regions, 4 warnings. Its grid cannot be opened
  by a session (the owner is a throwaway with no sign-in, D-1473), so the comparison ran on a fresh copy: throwaway
  `fx.equip.20261231010839` (guarded browser, guard pass, 0 refusals), workspace `fx.runner.20261231010937`
  (`5fe823ab-f48b-4f91-87d5-584e8d1f97ec`, AI apps and suggested changes allowed by its owner), the 3D test project
  (`4df73dc7`, the guard list's copy source) copied twice by `drives/copy-3d-test.py` (D-995: `8bef026f` at 01:11 to seed
  the tree, `95dd935a` "BENCH DUP 2026-12-31 01:13 — delete me" measured; 1,882 files and 1,613 takeoff rows each, the
  source's counts equal before and after, 45/45 site machines, 58/58 spreads). The drive on the copy at 01:16: direct cost
  765,194.38, bid total 1,030,434.08, 147 items, 124 lines; by division DIV 31 Earthwork 490,799.72, DIV 32 Exterior
  Improvements 162,174.18, DIV 33 Utilities 111,496.37, DIV 03 Concrete 6.91, unclassified 717.20; its C-200 Calculate a
  match as above. The copy's Estimating tab in the guarded browser at 01:19: Direct cost $765,194.38, Sales tax 7.5%
  $26,270.52, Equipment rental tax 7.5% $15,516.48, Overhead 10% $80,698.14, Markup on Materials 10% $35,027.36, Profit
  10% $92,270.69, Bond 1.5% $15,456.51, Bid total $1,030,434.08 (34.7% over direct): every figure equal to the runner's
  to the cent. (The 780,813.14 of earlier release proofs was the same project's grid on 2026-12-20; the source's prices
  and rental tax moved since.)
- **Drive `drives/qt-changes-d1572.py`,** the §9.7 rows added (its `quantity-table.sh` line still waits for the founder's
  yes, D-1563; run by hand, founder-active first). Run 1 at 01:17: 94 checks, 12 wrong: `preview_estimate_changes`
  answered `internal_error` (`MissingGreenlet`: the savepoint's rollback expired the project row, which the tool read
  afterwards, D-1574 11) and five expectations of the drive's were wrong (the attention texts, `not_checked`, the hand
  figure). The fix applied at 01:27 (above); run 2 at 01:29: 94 checks, 3 wrong, the hand figure 8,192.47 against the
  engine's 7,913.28: the applied assembly's crew has no wage in a workspace with no wage set (D-747), so its labour is
  flagged and prices nothing, the drive's assumption, not the engine's; run 3 at 01:36: 95 checks, 2 wrong, the flag's
  wording ("Labor: missing data: wage for Boilermaker"); **run 4 at 01:41: 95 checks, 41 MCP calls, all right.** The rows:
  `get_estimate_summary` (rules 2, totals); the five priced changes previewed as drafts move the direct cost by 7,913.28
  (materials 7,634.09: Mortar 29.08224 SF, Brick and Assembly brick 290.8224 SF each at 12.5, SF wastage 0; the Masons'
  crew 279.19: 290.8224 / 50 h × 48 × 1 head) and the twin by the same, nothing landed; `list_estimate_lines` and
  `check_estimate` carry the same total and the twin's figures and attention; `run_calculate` on the page → `no_calculate`;
  before the accept, `include_pending` names the set with 6 changes and the preview on the pending set reads before equal
  to the summary and after equal to the summary with the set applied; after the accept the summary equals that after,
  bid total included; nothing landed from either preview.
- **Smoke through Claude Code** (`claude mcp add … intelcost-d1574 http://localhost:8000/mcp` in the scratch folder, the
  login in a pseudo-terminal with `--no-browser`, its URL opened in the guarded browser as the throwaway, "View and
  suggest changes" for the one workspace, Allow, "Authentication successful" at 01:12:39). Run 5 (reads, 342 s): `get_guide
  estimate`; `get_estimate_summary` on the copy → direct 765,194.38, bid 1,030,434.08, groups by division, attention
  (23 "Materials without a price" reasons, …), counts; `list_estimate_lines` limit 3 → each line's `computed` (a 15 LF line
  at 6.91, a 3,642.5342 BCY line at 11,772.24 with 9,142.59 shared equipment) and `computed.direct_cost` 765,194.38;
  `check_estimate` → findings, attention, totals, `not_checked` (6 lines), `app_commit`; `group_by scope` with
  `include_pending` → "No change set awaits review on this project." Run 6 (54 s): a draft `cost_components` add on
  "Heavy Duty Asphalt Pavement" → refused "A Site Feature is not an estimate line: Estimating prices the lines its
  Calculate writes" (conflict, as the app refuses it, D-746); an unknown `change_set` → `not_found`; `run_calculate` on
  C-200 → job `c7ddee2e` queued and started; `get_job` → running ×3, then done: cut 11,630.0072, fill 9,613.3815, net
  −2,016.6257 CY, strip 3,642.53 CY, 7 regions, 4 warnings (`partial_coverage` 94%, `flat_closed_contour` …),
  `matches_stored` true, `stale` false, `behind_engine` true, `written` false; `run_calculate` on "A-101" → `not_found`
  (no such sheet). Run 7 (41 s): a draft `cost_components` add on "Wall Type B" (723.8298 LF, `parent * 0.5` at 2.00) →
  direct 765,194.38 → 765,918.21 (+723.83), bid 1,030,434.08 → 1,031,470.77 (+1,036.69), `lines_changed` 1, the line's
  before (cost 0, "No rate: its Item Cost is 0") and after (723.83, unit cost 1.00), group Base Bid +723.83, status "not
  proposed", `applied` false, `skipped` [], `flags` {}; `list_sheets`; `run_calculate` on "E101" → `invalid_arguments`
  "Several sheets match; give the uuid" (two sheets E101); `get_job` on an unknown id → `not_found`. Passed.
**The quantity table, the commits and the cleanup (2026-12-31):** the full quantity table ran after the last drive edit
(the drive saved 01:35:51 UTC; the run 01:36:06 to 02:01:27 UTC): 344 rows, both engines equal to 1e-9 on 340; 37 worked
answers right; 97 cost rows right to the cent; 391 earthwork rows right; 424 utility rows right; the MCP rows (143 items
stored through the takeoff routes and read back through the tools) equal on both engines and right; 195 equipment rows
right; passed; pass stamp `qt-1f5ae24f3676`, 0 failure lines (`qt-changes-d1572.py` is not in the table until the founder
says yes to its line, D-1563; it was run by hand, above). Commits on `umer-dev`: app `1886dcf` (lint 0, typecheck 0,
build 0; pass stamp `app-3a0d08ca637c`; 02:15:20 UTC); api `474e954` (ruff 0, format 0, mypy 0, one head `d1573c4a9f10`,
contract ok 28 tools at 1.3.0; pass stamp `api-0eb5479239de`; 02:20:08 UTC); the infra commit (the compose file, the two
drives, the workspace mirror with this record) follows this record. The runner image was rebuilt with the app commit
(`RUNNER_APP_COMMIT=1886dcf`, a cached build, 02:15:50 to 02:15:56 UTC) and the service recreated **02:16:39 to 02:16:43
UTC** (healthy at 02:16:51; `/health` reads `runner_app_commit` `1886dcf`); no other service was touched. Nothing pushed:
api `474e954`, app `1886dcf` and the infra commits since `6fae629` wait for the founder's push (the three migrations
`d1571a4e8b20`, `d1572b7c3e90` and `d1573c4a9f10` fold into one before the api push, D-851; this piece adds none).
Cleanup: Claude Code's server entry removed; the Claude Code runs' logs and prompts, the typecheck scratch and the
formatting script deleted; the two stage folders cleared; the browser's `.playwright-mcp` folder empty; the throwaway
`fx.equip.20261231010839` purged 02:21:50 to 02:22:25 UTC with its one workspace `fx.runner.20261231010937` (both
bench copies of the 3D test project in it; `--only`, 1 account and 1 workspace deleted, 0 refused, 0 kept); the founder's
test account, the quantity table's `fx.equip.202611040642` and its project untouched.

**The sixth piece, Review AI work (D-1575; plan §9.6, §9.4 step 4), built 2026-12-31.** Api: `features/agent/review.py`
(new: `sets_by_project` for Settings › AI agents, every project an AI app has proposed to with its sets in all, the ones
awaiting review and their changes still to decide, pending first; `set_effect`, a pending set's price effect: the pending
changes applied in a savepoint the api rolls back, the runner's totals before and after, the lines that would move, the
changes not counted and why; `runner_unavailable` with no runner, `not_pending` once decided), `app_routes.py`
(`GET /workspace/{w}/agent/review`, `GET …/change-set/{set}/effect`), `changes.py` (the one-set read carries each pending
change's target as it is now, `current`, per kind, and on a classification change in any state the nodes it names as
code and name, `labels`), `schemas.py` (`ChangeRead.current`, `EffectRead`, `ReviewProjectRead`). App:
`features/agent/ReviewAiWork.tsx` (new: the panel), `features/agent/realtime.ts` (new: `useAgentRealtime` on
`agent.change_set.changed`; a set the event says has closed is marked so before the refetch), `features/agent/api.ts` (the
change-set reads and decisions, the keys, the labels), `features/assembly/api.ts` (`assemblyApi.one`, `usage`, a pending
row's fields), `pages/ProjectTakeoff.tsx` (`?review=ai`, the status-line notice, the panel mounted after the history
dialog, the assembly dialogs opened on a pending row), `features/estimate/EstimatingView.tsx` (the Needs attention row),
`features/takeoff/items/ItemHistoryDialog.tsx` (the `via` line), `pages/SettingsAiAgents.tsx` ("Suggested changes"). No
tool, contract or migration change (28 tools, contract 1.3.0); the runner image needs no rebuild (no engine or runner
module touched).

Smoke, in the guarded browser as throwaway `fx.equip.20261231030838` (workspace `fx.review.20261231030901`, both switches
on; project `12442aad-fc88-4957-aab3-a897c88d0559` "BENCH DUP 2026-12-31 03:10 — delete me", a copy of the 3D test project
made 03:09:33–03:10:42 UTC through `copy-3d-test.py`, 1,613 takeoff rows, 45 machines and 58 spreads equal to the source;
two pier items moved to Alternate for the grouping), four sets proposed through Claude Code (`propose_estimate_changes`
three times, `propose_assembly` once; a first attempt on two HDPE utility runs was refused as D-746 says, correctly): the
status-line notice "2 AI change sets to review" without a reload; the panel's tabs and the sets with their app, counts and
scope; set `6babec6b` effect "Direct cost 765,194.38 → 766,129.38 (+935.00) · Bid total 1,030,434.08 → 1,031,773.22
(+1,339.14); 5 lines would move; 4 changes counted", Base Bid +935.00 and Alternate +0.00 with their own Accept all and
Reject all; Accept one (a rebar cage on a pier) → "1 change accepted.", the effect refetched; Reject one (the
classification) → Rejected; Accept all on the Alternate package; Undo one behind its confirm → "1 change put back.";
Accept all on the set → the set in Decided as partly accepted and the rafters item carrying the new sub-item; the
Estimating tab's row "1 AI change set to review"; Settings › AI agents "2 change sets, 2 changes awaiting review ·
Review" opening the project with the panel (the param dropped from the URL); realtime across two tabs (2 → 1 within a
second of the other tab's Accept all); the proposed assembly's block ("Smoke trench backfill D-1575 · LF", 1 sub-item,
2 components, "No crew found"; effect "1 change not counted (library only)"), its Costs and Properties dialogs on the
pending row, Accept all → in the library, Undo all behind its confirm → gone again; the history dialog's line "via
Claude Code, an AI change set" on the classified pier (the Modified by column). After the last round: the Settings list
reading "3 change sets, all decided · Open", the panel opening on Decided (Awaiting review's empty state "Nothing awaits
review"), a fourth set → "1 change set, 1 change awaiting review; 3 decided · Review", its row's details (the three
sub-items it would replace → the proposed one), Reject → "1 change rejected. Nothing was applied.", Decided 4. Found in
the smoke and fixed in the piece: no way back to a project whose sets were all decided (the Settings list named pending
ones only and the panel opened on an empty Awaiting review); a classification shown as uuids (the api labels the nodes
now); a decided row showing the whole stored row (narrowed to the proposal's fields); a rejected row showing nothing of
what was proposed; the effect box keeping stale figures while the runner recomputed ("Updating after the last
decision…"); the effect asked again for a set the decision had just closed (a 409 in the console: the effect is
refetched only while the set still awaits review, and a tab hearing a set close marks it so before its refetch).
Pre-existing, for the founder: the sub-item and cost-component commands write no item history rows (`takeoff/history.py`
is written by `update_item`, the assembly service and some routes), so `via` shows on item-field changes (a
classification) only and an accepted sub-item or component leaves no history row on its item. Also seen, not this
piece's: a second browser tab signing in rotates the refresh token and signs the first tab out (the bench harness, twice).

Windows (UTC, 2026-12-31; the founder quiet before each): api reloads 03:05:05–03:05:53, 03:45:00–03:45:41 and
04:13:08–04:13:47 (api and workers); app dev-server reloads 03:06:20, 03:46:04, 04:14:10 and the last apply (below).
Gates: api check `2ad0e9fe83dabf93567e` (ruff, format, mypy, one head, imports, contract 1.3.0 at 28 tools); app check
`1125b6429aee61c5001e` (tsc 0, eslint 0 errors, the 3 pre-existing `utilMarkupsReadOn` warnings in `ProjectTakeoff.tsx`).

Quantity table (full): `QT_OWNER=D-1575 ./quantity-table.sh` 04:20:21–04:43:32 UTC, exit 0, 344 rows (both engines equal
to 1e-9 on 340, 37 worked answers right, 97 cost rows to the cent, the MCP rows' 143 items equal on both engines and the
hand answers), no failure lines, stamp `qt-1f5ae24f3676` (the same inputs as D-1574's run, so the same stamp). One
app-only change landed after it (a rejected row's details and the effect refetch rule, in `ReviewAiWork.tsx` and
`realtime.ts`; no engine or runner module touched): app check `1125b6429aee61c5001e` 04:30:46–04:35:35 UTC, applied
04:44:09 UTC, verified in the browser (the rejected rows' details, a fifth set closed without a 409, a fresh load with no
console error; a hooks-order warning seen once was Fast Refresh re-rendering the open page after `useAgentRealtime`
gained a hook, absent on the fresh load). Commits on `umer-dev`, to go with the next push: api `4ca0799`
(`gate-commit.sh api --owner D-1575`: ruff, format, mypy, one head, contract 28 tools at 1.3.0, all 0; pass
`api-1a1def3ee11b`; 04:48:34–04:49:16 UTC), app `4d474ae` (`gate-commit.sh app --owner D-1575`: lint, typecheck, build,
all 0; pass `app-b12708172d52`; 04:49:37–05:00:28 UTC); the workspace mirror in the infra commit that follows. Nothing
pushed (app, api and infra each 5 commits ahead of `origin/umer-dev` before the mirror commit; the three migrations fold
into one before the api push, D-851; this piece adds none). Cleanup: Claude Code's server entry removed (added again for
the last check and removed again), the runs' logs and prompts deleted, the stage folders cleared, the browser's
`.playwright-mcp` folder empty (two screenshots taken for the record and deleted), the throwaway
`fx.equip.20261231030838` purged 04:47:37–04:48:03 UTC with its workspace `fx.review.20261231030901` and the project
(`--only`, 1 account and 1 workspace deleted, 0 refused, 0 kept); the founder's test account, the quantity table's
`fx.equip.202611040642` and its project untouched.

**The seventh and last piece, the `founder-active.sh` fix (D-1565 3; plan §9.8), built 2026-12-31 on the founder's yes
(D-1563; the edit variant).** Any request to `/mcp` in the bench api log (a JSON-RPC POST, the event stream's GET, the
DELETE that ends a session; `/mcp/…` and `/mcp?…` too) counts as a founder edit for the whole window under the label
"an AI app on /mcp", whoever makes it; the OAuth and discovery routes do not count. The diff (25 lines: the header's
D-1565 note, the `MCP` match and its branch before the workspace match in the node script, the quiet and ACTIVE wordings)
was shown to him in full and saved as shown at 10:10:50 UTC, LF endings, mode unchanged.

Confirmed before the save, the three points he asked for: (1) no OAuth or discovery route sits under `/mcp/`: the
endpoint is `/mcp` itself (`features/agent/mcp.py` 224, 400, 401), OAuth is `/oauth/authorize`, `/oauth/token`,
`/oauth/register` and `/oauth/revoke` (`oauth_routes.py`), discovery is `/.well-known/oauth-protected-resource`,
`/.well-known/oauth-protected-resource/mcp` and `/.well-known/oauth-authorization-server` (they begin with `/.well-known`,
so the match, which needs `/mcp` right after the method, skips them), the consent api is under `/api/oauth/…`
(`app_routes.py`, prefix `/api`), and no router carries a `/mcp` prefix (the string `/mcp` appears nowhere else in the
api but config, CORS and docstrings); (2) the window is applied before the loop: line 42 reads `docker compose logs api
--since <minutes>m --timestamps`, so a line older than the window never reaches node, and the 5-minute presence rule
(`quietSince`) is the only time check inside it; (3) neither the runner nor `worker-agent` calls `/mcp` on a timer: the
runner's only timer is its 5 s shutdown (`src/runner/server.ts`) and its Dockerfile healthcheck fetches its own `/health`
every 30 s; the api reaches the runner at `AGENT_RUNNER_URL` (`features/agent/runner.py`); `worker-agent` serves the
`agent` queue, and the worker's only other HTTP client is the fuel task's EIA fetch (`worker/tasks/fuel.py`); the compose
file has no healthcheck on `/mcp`. The bench's `/mcp` callers over HTTP are the founder's AI app and the session's Claude
Code and Inspector smokes. Found after the commit: the quantity table's MCP rows do not count, because their drives
(`drives/qt-mcp-d1550.py`, `drives/qt-changes-d1572.py`) call the app in-process through `httpx.ASGITransport(app=app)`,
so uvicorn writes no access line for them: 0 `/mcp` lines in the api log during the 10:11–10:33 UTC run, and the live run
at 10:36:00 UTC answered quiet. The script's header comment, which named the quantity table's rows among the callers,
was shown to the founder as a diff and corrected on his yes later the same day (a comment only, its own infra commit; the
script ran quiet after it).

Shown after the save: the real run at 10:13:15 UTC answered `quiet (no founder edit or MCP call in the last 10 min, no
founder request but the heartbeat in the last 5)`, exit 0; the deliberate attempt at 10:13:18 UTC, a 360-minute window
with the stamp redirected to scratch, answered `ACTIVE an AI app on /mcp: 6 MCP calls, the last 04:44:38 UTC (D-1565)`
and `Tell the founder and wait instead of saving or restarting (D-1252, D-1254).`, exit 1: the new refusal. Cost to the
session: after a Claude Code or Inspector smoke, api and app saves wait up to 10 minutes; plan gated saves before a
smoke, not right after. Correction to plan §9.8: the pass stamps are keyed on `gate-commit.sh`, `gate-push.sh`, `qt-key.sh`,
`lock.sh`, `migration-proof.sh` and the live hooks (`qt-key.sh --gates`), not on `founder-active.sh`, which is no QT input
either, so the change voids no stamp; the quantity table ran with it all the same: `QT_OWNER=D-1565 ./quantity-table.sh`
10:11:23–10:32:59 UTC, exit 0, 0 failure lines, "quantity table: 344 rows, both engines equal to 1e-9 on 340; 37 worked
answers right; 97 cost rows right to the cent; … passed", "MCP rows (D-1550, this side): 278 checks on 143 items … 124
MCP calls, all right", stamp `qt-1f5ae24f3676` (the same inputs as D-1575's run). No api or app change, no reload window.
D-1576 opened at his request (open, nothing built): the api logs each `/mcp` call's JSON-RPC method so a client's
reconnects and pings stop counting. **Infra commit:** the script, this record and the mirror (DECISIONS D-1565 amended
and D-1576, FEATURES, MANAGER, plan §9.8, SINCE_ARCHIVE) in one commit, `git commit -F`, not pushed. MCP impact: none
(a bench script). Phase 2 is complete.

**The push preparation (2026-12-31, on the founder's word: Phase 2 is pushed before Phase 3 begins; pushed only on his
"push", nothing pushed yet).** His conditions first: the quantity table's change-set line (D-1563; the diff shown and
saved on his yes with his two conditions, that the summary prints the drive's counts and that SKIPPED on the bench fails
the table) in `quantity-table.sh` and `browser/quantity-table.mjs`; the two D-1574 plan amendments confirmed (§8.3, reads
call the runner from the api process; §9.5, `run_calculate` v0 rechecks and writes nothing: its title "Check a Calculate",
its description "Nothing is written; the Calculate itself runs in IntelCost. A sheet with no saved Calculate is refused
(no_calculate)", its job result `written: false` with `matches_stored`, `stale` and `engine_version`,
`worker/tasks/agent.py`); D-1577 opened for the v1 write; the D-1574 status sentence in DECISIONS read "items 5 and 7" and
was corrected to "7 and 9" at his note. The drive `drives/qt-changes-d1572.py` calls the app in-process
(`httpx.ASGITransport`, lines 292–293), so the `founder-active.sh` header comment needed no second change.

The fold (D-851): a full dump first, `.private/dumps/bench-before-fold-20261231-110459.dump` (6.3 MB, `pg_dump -Fc`,
11:04:59–11:05:03 UTC, the bench at `d1573c4a9f10`; kept, never deleted), and the answer he asked for before any
downgrade: every column the downgrade drops was empty (`assembly_component` 0 rows, so `mat_key`, `mat_manufacturer` and
`mat_locked` carry nothing; 0 `takeoff_item` rows with `applied_assembly_uuid`; 0 `takeoff_item_event` rows with `via`;
0 `assembly_template` rows with `ai_state`, `ai_change_id` or `proposed_for_id`; `agent_change_set` and `agent_change` 0
rows), and the upgrade recreates the columns nullable (`mat_locked` default false), the tables empty, the indexes and the
foreign keys, restoring no values (there were none to restore). The three files
`d1571a4e8b20_assembly_mat_key_where_used.py`, `d1572b7c3e90_agent_change_sets.py` and
`d1573c4a9f10_assembly_proposals.py` became `d1573c4a9f10_f58_phase2_estimating_writes.py` (revision `d1573c4a9f10`,
down_revision `d1559f58a0c1`; each step's code unchanged under `_upgrade_d1571`/`_downgrade_d1571`,
`_upgrade_d1572`/`_downgrade_d1572` with the helpers `_d1572_ids` and `_d1572_user`, `_upgrade_d1573`/`_downgrade_d1573`;
`upgrade()` runs them in order, `downgrade()` in reverse), staged in `.private/stage/fold-d1573` with the three removals:
`api-apply.sh check` passed (`d9886f8eaa04631a98d4`; ruff, format, mypy, one head, imports, contract all 0), `apply` at
11:11:17 UTC after a quiet, the api answering 200 at 11:11:23 UTC; api commit `e938dfd` (`gate-commit.sh api --owner
D-851`, pass `api-6f2e8ae7db84`, every gate 0, contract 28 tools at 1.3.0). **No reload happened:** `alembic/` is not a
watched path (uvicorn reloads on `/srv/app` and `/srv/main.py`), the api log has no startup or shutdown line after 04:13
UTC, and the only line in the 11:11 window is the apply script's own `GET /docs` probe at 11:11:23; the six seconds between
"applied" and "answers again" are the script's fixed 5 s sleep before its first probe, plus the probe (`api-apply.sh`
prints "the api and workers reload now" whatever was copied; a wording fix is a gate-script edit, D-1563, offered to him).
The bench itself was not downgraded and upgraded (his call: it already named the folded id and the columns held nothing;
recorded under D-851). In its place: `./migration-proof.sh --owner D-851` at 11:12 UTC ("staging 17109108df7d merged;
upgrade=0 check=0 heads_exit=0 bench_at_head=0 heads=1; schema 6228 lines, 0 differ; stamp `migproof-6f2e8ae7db84`"), and
a round trip on a scratch database after the table (founder-active quiet at 11:38:39 UTC; one exec into the api container,
11:39:17–11:40:28 UTC): empty → `upgrade head` (at `d1573c4a9f10`) → `downgrade d1559f58a0c1` (at `d1559f58a0c1`) →
`upgrade head` (at `d1573c4a9f10`) → `alembic check` ("No new upgrade operations detected"), every exit 0; its
`pg_dump --schema-only`, normalised as `migration-proof.sh` does, equal to the bench's (6228 lines each, 0 differ); the
scratch database dropped (0 left), the bench at `d1573c4a9f10`.

The quantity table with the new line: `QT_OWNER=D-1572 ./quantity-table.sh` 11:14:44–11:38:17 UTC, exit 0, 0 failure
lines, "quantity table: 344 rows, both engines equal to 1e-9 on 340; 37 worked answers right; 97 cost rows right to the
cent; … passed", "MCP rows (D-1550, this side): 278 checks on 143 items … 124 MCP calls, all right", **"change-set rows
(D-1572, D-1573, D-1574): 95 checks, 41 MCP calls in the api's process (a set proposed, accepted, undone; proposed
assemblies; the computed figures), all right"** (the drive's own line: "Change sets, proposed assemblies and computed
figures (D-1572, D-1573, D-1574, this side): 95 checks, 41 MCP calls, all right"), stamp `qt-3dce8f732bdd`. **Infra
commit:** the two quantity-table files, this record and the mirror (DECISIONS D-851 amended, D-1574 corrected, D-1577;
FEATURES; MANAGER; plan §8.3, §9.5; SINCE_ARCHIVE), `git commit -F`, not pushed. **What waits on his "push":**
`gate-push.sh api`, `app` and `infra --owner D-NNNN` (the api's push gate takes the proof stamp on the exact tree,
`migproof-6f2e8ae7db84`, for 24 h from 11:14 UTC, so the api tree stays as it is until then); his hand test of `82b6165`
still precedes any staging promotion that includes it; D-1576 stays open until after the push.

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

Done: `mat_key` and where-used (D-1571), change sets with the consent's access choice and the owner's switch (D-1572),
proposed assemblies with `propose_assembly`, `get_assembly` and `list_assemblies` with sub-items (D-1573), runner v0 and
`worker-agent` with `get_estimate_summary`, `preview_estimate_changes` and `run_calculate` (D-1574), Review AI work in the
app with the Settings list and the history's `via` (D-1575), the `founder-active.sh` fix (D-1565 3, saved on his yes
2026-12-31; D-1576 opened for the JSON-RPC method on `/mcp` lines), the tester
release-notes line for assemblies pricing from price lists (`docs/RELEASE_NOTES.md`, "For the next tester candidate"),
the draft note for Abdullah on the two new staging containers (`mcp_staging_note_abdullah.md` §7, not sent), the quantity
table's change-set line (D-1563, on his yes 2026-12-31; stamp `qt-3dce8f732bdd`), the two D-1574 amendments confirmed
(D-1577 opened), and the three migrations folded into `d1573c4a9f10_f58_phase2_estimating_writes.py` (D-851, api
`e938dfd`; proof and scratch round trip equal to the bench, the bench not downgraded on his word, the dump kept). **Phase 2
is complete and ready to push; Phase 3 (AI Workflows and Runs, plan §10) is next.**

1. ~~The push~~ **Pushed on his "Push" (2026-12-31):** `gate-push.sh api --owner D-851` 11:56:48–11:57:07 UTC (the gate
   pass `api-6f2e8ae7db84` and the proof stamp reused; `82b6165..e938dfd`), `gate-push.sh app --owner D-851`
   11:57:15–11:57:26 UTC (pass `app-b12708172d52` reused; `3e9c1f9..4d474ae`), `gate-push.sh infra --owner D-851`
   11:57:40–11:59:25 UTC (every infra gate run fresh and 0: 66 shell, 448 script and 72 python files clean, names 0 hits,
   no private file, the QT pass `qt-3dce8f732bdd` on the touched inputs; `6fae629..e0fbec7`). All three on
   `origin/umer-dev`. His hand test of `82b6165` still precedes any staging promotion that includes it.
2. Runner v1 (D-1574 5, 9): the pricing sequence lifted into `src/lib/estimate/compute.ts` for the screen and the runner
   both; `run_calculate` writing the lines through `earthwork/lines.py` once the button's orchestration is a pure module.
3. D-1576 (open, after the push): the api logs each `/mcp` call's JSON-RPC method and `founder-active.sh` skips a client's
   reconnects and pings; built on the founder's word on its open points, the script side as a diff first (D-1563).
4. D-1577 (open): `run_calculate` v1 writes the Calculate as the button writes it, once the orchestration is a pure module.
